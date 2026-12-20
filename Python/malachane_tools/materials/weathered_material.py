# -*- coding: utf-8 -*-
"""
WEATHERED MASTER MATERIAL / MATERIAU MAITRE « OBJETS PATINES » — Unreal Engine 5
Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com

EN  Builds a master material for worn, lived-in props (bike, pots, tools…):
      - base color / metallic / roughness;
      - roughness variation from a grunge texture;
      - scratches / paint chips revealing a metal (or rust) layer underneath;
      - normal map (flat by default);
      - procedural DIRT from the ground up (DirtHeight, DirtOffsetZ, noise),
        computed in world space, which also flattens the normal where it's dirty.
    Every optional effect is NEUTRAL by default (intensity 0), so existing
    instances keep their look when you rebuild the material.
    Three example instances are created if missing: paint, chrome, rubber.
    If the material already exists, a backup copy is made first
    (M_Weathered_backup, _backup2…), then the graph is rebuilt:
    instances and assignments are kept.

FR  Construit un matériau maître pour des objets usés (vélo, pots, outils…) :
      - couleur / metallic / roughness ;
      - variation de roughness par une texture de grunge ;
      - rayures / éclats de peinture qui révèlent un métal (ou de la rouille) dessous ;
      - normal map (plate par défaut) ;
      - SALISSURE procédurale qui monte du sol (DirtHeight, DirtOffsetZ, bruit),
        calculée en coordonnées monde, qui aplatit aussi le relief là où c'est sale.
    Tous les effets optionnels sont NEUTRES par défaut (intensité 0) : les instances
    existantes ne changent pas d'aspect quand on reconstruit le matériau.
    Trois instances d'exemple sont créées si absentes : peinture, chrome, caoutchouc.
    Si le matériau existe déjà : sauvegarde (M_Weathered_backup, _backup2…), puis
    reconstruction du graphe ; instances et assignations conservées.

Usage: Malachane Tools menu > Materials, or Output Log: py "path/weathered_material.py"
Requires the "Python Editor Script Plugin". Close the material's editor tab first.
"""
import unreal

# Where to create the material (/Game = the project's Content folder).
# Où créer le matériau (/Game = dossier Content du projet).
FOLDER = "/Game/Materials/Weathered"
MAT_NAME = "M_Weathered"

AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

mat_path = FOLDER + "/" + MAT_NAME

# ---------------------------------------------------------------- preparation
if EAL.does_asset_exist(mat_path):
    i, backup = 1, MAT_NAME + "_backup"
    while EAL.does_asset_exist(FOLDER + "/" + backup):
        i += 1
        backup = MAT_NAME + "_backup" + str(i)
    EAL.duplicate_asset(mat_path, FOLDER + "/" + backup)
    unreal.log("Backup of the previous material / sauvegarde : " + backup)
    mat = EAL.load_asset(mat_path)
    try:
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_editors_for_asset(mat)
    except Exception:
        pass
    MEL.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset(MAT_NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())


# ---------------------------------------------------------------- helpers
def node(cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def scalar(name, value, x, y, group=""):
    n = node(unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", value)
    if group:
        n.set_editor_property("group", group)
    return n


def color(name, r, g, b, x, y, group=""):
    n = node(unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(r, g, b, 1.0))
    if group:
        n.set_editor_property("group", group)
    return n


def load_texture(candidates):
    for c in candidates:
        t = unreal.load_asset(c)
        if t:
            return t
    unreal.log_warning("Default texture not found / texture introuvable : " + ", ".join(candidates))
    return None


def texture(name, default, sampler, x, y, group=""):
    n = node(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    n.set_editor_property("parameter_name", name)
    if default:
        n.set_editor_property("texture", default)
    n.set_editor_property("sampler_type", sampler)
    if group:
        n.set_editor_property("group", group)
    return n


def connect(a, b, inputs, output=""):
    names = inputs if isinstance(inputs, (list, tuple)) else [inputs]
    for name in names:
        if MEL.connect_material_expressions(a, output, b, name):
            return True
    unreal.log_warning("Could not connect / liaison impossible : " + a.get_name() + " -> " + b.get_name()
                       + " (" + "/".join(names) + "): connect it by hand / à relier à la main.")
    return False


def op(cls, a, b, x, y, out_a="", out_b=""):
    n = node(cls, x, y)
    connect(a, n, "A", out_a)
    connect(b, n, "B", out_b)
    return n


def lerp(a, b, alpha, x, y):
    n = node(unreal.MaterialExpressionLinearInterpolate, x, y)
    connect(a, n, "A")
    connect(b, n, "B")
    connect(alpha, n, "Alpha")
    return n


def single(cls, inp, x, y, output=""):
    n = node(cls, x, y)
    connect(inp, n, "", output)
    return n


def mask_z(x, y):
    m = node(unreal.MaterialExpressionComponentMask, x, y)
    for c, v in (("r", False), ("g", False), ("b", True), ("a", False)):
        m.set_editor_property(c, v)
    return m


def const(v, x, y):
    n = node(unreal.MaterialExpressionConstant, x, y)
    n.set_editor_property("r", v)
    return n


ST_COLOR = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
ST_NORMAL = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL

tex_normal = load_texture(["/Engine/EngineMaterials/DefaultNormal.DefaultNormal"])
tex_black = load_texture(["/Engine/EngineResources/Black.Black",
                          "/Engine/EngineResources/BlackSquareTexture.BlackSquareTexture"])
tex_grey = load_texture(["/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture",
                         "/Engine/EngineResources/Black.Black"])

G_BASE, G_DIRT, G_TEX, G_SCR = "1 - Base", "2 - Dirt", "3 - Textures", "4 - Scratches"

# ---------------------------------------------------------------- parameters
p_color = color("Color", 0.35, 0.55, 0.55, -1200, -900, G_BASE)
p_metal = scalar("Metallic", 0.0, -1200, -700, G_BASE)
p_rough = scalar("Roughness", 0.4, -1200, -600, G_BASE)

p_dirt = color("DirtColor", 0.25, 0.22, 0.18, -1200, -450, G_DIRT)
p_height = scalar("DirtHeight", 30.0, -1500, 550, G_DIRT)        # cm above the object's pivot
p_offset = scalar("DirtOffsetZ", 0.0, -1800, 550, G_DIRT)
p_intensity = scalar("DirtIntensity", 0.7, -900, 700, G_DIRT)
p_noise = scalar("DirtNoiseScale", 0.05, -1900, 850, G_DIRT)

p_tiling = scalar("Tiling", 1.0, -2600, -300, G_TEX)
p_grunge = scalar("GrungeIntensity", 0.0, -1700, -150, G_TEX)

p_scr_tiling = scalar("ScratchTiling", 1.0, -2600, 100, G_SCR)
p_scr = scalar("ScratchIntensity", 0.0, -1700, 150, G_SCR)
p_under = color("UnderColor", 0.15, 0.14, 0.13, -1200, -300, G_SCR)
p_under_metal = scalar("UnderMetallic", 0.8, -1200, -200, G_SCR)
p_under_rough = scalar("UnderRoughness", 0.5, -1200, -100, G_SCR)

# ---------------------------------------------------------------- UVs & textures
tc = node(unreal.MaterialExpressionTextureCoordinate, -2800, -200)
uv = op(unreal.MaterialExpressionMultiply, tc, p_tiling, -2400, -250)
uv_scr = op(unreal.MaterialExpressionMultiply, tc, p_scr_tiling, -2400, 50)

t_normal = texture("T_Normal", tex_normal, ST_NORMAL, -2100, -500, G_TEX)
connect(uv, t_normal, "UVs")
t_grunge = texture("T_Grunge", tex_grey, ST_COLOR, -2100, -250, G_TEX)
connect(uv, t_grunge, "UVs")
t_scr = texture("T_Scratches", tex_black, ST_COLOR, -2100, 50, G_SCR)
connect(uv_scr, t_scr, "UVs")

# scratch mask = saturate(T_Scratches.R * ScratchIntensity)
scr_mul = op(unreal.MaterialExpressionMultiply, t_scr, p_scr, -1500, 100, out_a="R")
m_scr = single(unreal.MaterialExpressionSaturate, scr_mul, -1300, 100)

# roughness + (grunge - 0.5) * GrungeIntensity
g_sub = node(unreal.MaterialExpressionSubtract, -1700, -250)
connect(t_grunge, g_sub, "A", "R")
g_sub.set_editor_property("const_b", 0.5)
g_mul = op(unreal.MaterialExpressionMultiply, g_sub, p_grunge, -1500, -220)
rough0 = op(unreal.MaterialExpressionAdd, p_rough, g_mul, -900, -560)

# ---------------------------------------------------------------- dirt mask (world space, from the ground up)
wp = node(unreal.MaterialExpressionWorldPosition, -2400, 350)
opos = node(unreal.MaterialExpressionObjectPositionWS, -2400, 500)
mwp = mask_z(-2150, 350)
mop = mask_z(-2150, 500)
connect(wp, mwp, "")
connect(opos, mop, "")
h = op(unreal.MaterialExpressionSubtract, mwp, mop, -1950, 400)
h2 = op(unreal.MaterialExpressionAdd, h, p_offset, -1700, 400)
h3 = op(unreal.MaterialExpressionDivide, h2, p_height, -1500, 400)
inv = single(unreal.MaterialExpressionOneMinus, h3, -1350, 400)
grad = single(unreal.MaterialExpressionSaturate, inv, -1200, 400)

wp2 = node(unreal.MaterialExpressionWorldPosition, -2400, 750)
noise_pos = op(unreal.MaterialExpressionMultiply, wp2, p_noise, -1700, 750)
noise = node(unreal.MaterialExpressionNoise, -1450, 750)
noise.set_editor_property("scale", 1.0)
noise.set_editor_property("levels", 4)
noise.set_editor_property("output_min", 0.4)
noise.set_editor_property("output_max", 1.4)
connect(noise_pos, noise, ["Position", "World Position", "WorldPosition", ""])

m1 = op(unreal.MaterialExpressionMultiply, grad, noise, -1000, 500)
m2 = op(unreal.MaterialExpressionMultiply, m1, p_intensity, -800, 550)
dirt_mask = single(unreal.MaterialExpressionSaturate, m2, -650, 550)

# ---------------------------------------------------------------- layer stack
# 1) scratches: paint -> metal / rust underneath
col1 = lerp(p_color, p_under, m_scr, -700, -850)
met1 = lerp(p_metal, p_under_metal, m_scr, -700, -650)
rough1 = lerp(rough0, p_under_rough, m_scr, -700, -450)

# 2) dirt on top
c_zero = const(0.0, -500, -600)
c_09 = const(0.9, -500, -350)
col2 = lerp(col1, p_dirt, dirt_mask, -300, -850)
met2 = lerp(met1, c_zero, dirt_mask, -300, -650)
rough2 = lerp(rough1, c_09, dirt_mask, -300, -450)

# normal: flattened where it's dirty
n_flat = node(unreal.MaterialExpressionConstant3Vector, -700, -1050)
n_flat.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
nrm = node(unreal.MaterialExpressionLinearInterpolate, -300, -1050)
connect(t_normal, nrm, "A", "RGB")
connect(n_flat, nrm, "B")
connect(dirt_mask, nrm, "Alpha")

MEL.connect_material_property(col2, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(met2, "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(rough2, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)

MEL.layout_material_expressions(mat)
MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)


# ---------------------------------------------------------------- example instances (only if missing)
def instance(name, scalars, colors):
    path = FOLDER + "/" + name
    if EAL.does_asset_exist(path):
        unreal.log(name + " already exists, kept as is / existe déjà, conservée.")
        return
    mi = AT.create_asset(name, FOLDER, unreal.MaterialInstanceConstant,
                         unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, mat)
    for k, v in scalars.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in colors.items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
    EAL.save_loaded_asset(mi)


instance("MI_Weathered_Paint", {"Metallic": 0.0, "Roughness": 0.4}, {"Color": (0.35, 0.55, 0.55)})
instance("MI_Weathered_Chrome", {"Metallic": 1.0, "Roughness": 0.3, "DirtIntensity": 0.5}, {"Color": (0.7, 0.7, 0.7)})
instance("MI_Weathered_Rubber", {"Metallic": 0.0, "Roughness": 0.85, "DirtIntensity": 1.0, "DirtHeight": 40.0},
         {"Color": (0.06, 0.06, 0.06)})

unreal.log(MAT_NAME + " ready in / prêt dans " + FOLDER)
