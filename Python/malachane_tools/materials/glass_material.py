# -*- coding: utf-8 -*-
"""
GLASS MATERIAL / MATERIAU VERRE — Unreal Engine 5
Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com

EN  Builds M_Glass + an example instance MI_Glass_Jar:
      - glass tint (near white), specular 0.5, metallic 0;
      - fingerprints / smudges (T_Smudges) driving roughness AND opacity;
      - Fresnel: edges more opaque, like real glass;
      - refraction (IOR) attenuated by Fresnel.
    Material settings: Default Lit, Translucent (Colored Transmittance when
    available), surface per-pixel lighting, two-sided, index of refraction.
    If M_Glass already exists, a backup copy is made, then it is rebuilt.

FR  Crée M_Glass + une instance d'exemple MI_Glass_Jar :
      - teinte du verre (proche du blanc), specular 0.5, metallic 0 ;
      - traces de doigts (T_Smudges) qui pilotent la roughness ET l'opacité ;
      - Fresnel : bords plus opaques, comme un vrai verre ;
      - réfraction (IOR) atténuée par le Fresnel.
    Réglages : Default Lit, Translucent (Colored Transmittance si dispo),
    éclairage par pixel, two-sided, réfraction par indice.
    Si M_Glass existe déjà : sauvegarde, puis reconstruction.

Usage: Malachane Tools menu > Materials, or Output Log: py "path/glass_material.py"
Close the material's editor tab first (the script also tries to close it).
Then assign your fingerprint texture to T_Smudges in MI_Glass_Jar.
"""
import unreal

FOLDER = "/Game/Materials/Glass"
MAT_NAME = "M_Glass"
INSTANCE_NAME = "MI_Glass_Jar"

AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
path = FOLDER + "/" + MAT_NAME

# ------------------------------------------------------------ preparation
if EAL.does_asset_exist(path):
    i, backup = 1, MAT_NAME + "_backup"
    while EAL.does_asset_exist(FOLDER + "/" + backup):
        i += 1
        backup = MAT_NAME + "_backup" + str(i)
    EAL.duplicate_asset(path, FOLDER + "/" + backup)
    unreal.log("Backup / sauvegarde : " + backup)
    mat = EAL.load_asset(path)
    try:
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_editors_for_asset(mat)
    except Exception:
        pass
    MEL.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset(MAT_NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())


def set_first(obj, prop, values):
    """Try several values / enums (names change between engine versions)."""
    for v in values:
        try:
            obj.set_editor_property(prop, v)
            return True
        except Exception:
            continue
    unreal.log_warning("Setting '" + prop + "' not applied: set it by hand / à régler à la main.")
    return False


def enum(class_name, *names):
    cls = getattr(unreal, class_name, None)
    out = []
    if cls:
        for n in names:
            if hasattr(cls, n):
                out.append(getattr(cls, n))
    return out


# ------------------------------------------------------------ material settings
set_first(mat, "shading_model", enum("MaterialShadingModel", "MSM_DEFAULT_LIT"))
set_first(mat, "blend_mode", enum("BlendMode",
                                  "BLEND_TRANSLUCENT_COLORED_TRANSMITTANCE",
                                  "BLEND_TRANSLUCENT"))
set_first(mat, "translucency_lighting_mode", enum("TranslucencyLightingMode",
                                                  "TLM_SURFACE_PER_PIXEL_LIGHTING"))
set_first(mat, "two_sided", [True])
for prop in ("refraction_method", "refraction_mode"):
    vals = enum("RefractionMode", "RM_INDEX_OF_REFRACTION")
    if vals:
        try:
            mat.set_editor_property(prop, vals[0])
            break
        except Exception:
            pass


# ------------------------------------------------------------ graph helpers
def node(cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def scalar(name, v, x, y, group=""):
    n = node(unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", v)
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


def connect(a, b, inputs, output=""):
    names = inputs if isinstance(inputs, (list, tuple)) else [inputs]
    for name in names:
        if MEL.connect_material_expressions(a, output, b, name):
            return True
    unreal.log_warning("Could not connect / liaison impossible : " + a.get_name() + " -> " + b.get_name()
                       + " (" + "/".join(names) + "): connect it by hand / à relier à la main.")
    return False


def lerp(a, b, alpha, x, y, alpha_out=""):
    n = node(unreal.MaterialExpressionLinearInterpolate, x, y)
    connect(a, n, "A")
    connect(b, n, "B")
    connect(alpha, n, "Alpha", alpha_out)
    return n


def output(n, prop_names):
    for p in prop_names:
        mp = getattr(unreal.MaterialProperty, p, None)
        if mp is not None and MEL.connect_material_property(n, "", mp):
            return True
    unreal.log_warning("Output " + "/".join(prop_names) + " not connected: do it by hand / à brancher à la main.")
    return False


G_BASE, G_SMUDGE, G_OPA, G_REF = "1 - Glass", "2 - Smudges", "3 - Opacity", "4 - Refraction"

# ------------------------------------------------------------ parameters
p_tint = color("GlassTint", 0.97, 0.97, 1.0, -600, -500, G_BASE)
p_spec = scalar("Specular", 0.5, -600, -350, G_BASE)
p_metal = node(unreal.MaterialExpressionConstant, -600, -250)
p_metal.set_editor_property("r", 0.0)

p_rough_clean = scalar("CleanRoughness", 0.03, -900, -150, G_SMUDGE)
p_rough_smudge = scalar("SmudgeRoughness", 0.3, -900, -50, G_SMUDGE)
p_tiling = scalar("SmudgeTiling", 1.0, -1700, 100, G_SMUDGE)

p_opa_clean = scalar("CleanOpacity", 0.05, -900, 150, G_OPA)
p_opa_smudge = scalar("SmudgeOpacity", 0.25, -900, 250, G_OPA)
p_opa_edge = scalar("EdgeOpacity", 0.45, -600, 350, G_OPA)
p_fres_exp = scalar("FresnelExponent", 4.0, -1200, 450, G_OPA)

p_ior = scalar("IOR", 1.33, -900, 650, G_REF)

# ------------------------------------------------------------ smudge texture
tex_default = unreal.load_asset("/Engine/EngineResources/Black.Black")
tc = node(unreal.MaterialExpressionTextureCoordinate, -1900, 0)
uv = node(unreal.MaterialExpressionMultiply, -1500, 50)
connect(tc, uv, "A")
connect(p_tiling, uv, "B")
t_smudge = node(unreal.MaterialExpressionTextureSampleParameter2D, -1250, 50)
t_smudge.set_editor_property("parameter_name", "T_Smudges")
t_smudge.set_editor_property("group", G_SMUDGE)
if tex_default:
    t_smudge.set_editor_property("texture", tex_default)
t_smudge.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
connect(uv, t_smudge, "UVs")

# ------------------------------------------------------------ roughness & opacity
rough = lerp(p_rough_clean, p_rough_smudge, t_smudge, -500, -100, alpha_out="R")
opa1 = lerp(p_opa_clean, p_opa_smudge, t_smudge, -600, 200, alpha_out="R")

fres = node(unreal.MaterialExpressionFresnel, -900, 450)
connect(p_fres_exp, fres, ["ExponentIn", "Exponent"])
opa2 = lerp(opa1, p_opa_edge, fres, -300, 300)

# ------------------------------------------------------------ refraction
c_one = node(unreal.MaterialExpressionConstant, -900, 550)
c_one.set_editor_property("r", 1.0)
fres2 = node(unreal.MaterialExpressionFresnel, -900, 750)
refr = lerp(c_one, p_ior, fres2, -300, 600)

# ------------------------------------------------------------ outputs
output(p_tint, ["MP_BASE_COLOR"])
output(p_metal, ["MP_METALLIC"])
output(p_spec, ["MP_SPECULAR"])
output(rough, ["MP_ROUGHNESS"])
output(opa2, ["MP_OPACITY"])
output(refr, ["MP_REFRACTION"])

MEL.layout_material_expressions(mat)
MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)

# ------------------------------------------------------------ example instance
if not EAL.does_asset_exist(FOLDER + "/" + INSTANCE_NAME):
    mi = AT.create_asset(INSTANCE_NAME, FOLDER, unreal.MaterialInstanceConstant,
                         unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, mat)
    EAL.save_loaded_asset(mi)
else:
    unreal.log(INSTANCE_NAME + " already exists, kept / existe déjà, conservée.")

unreal.log(MAT_NAME + " ready in / prêt dans " + FOLDER
           + ". Assign your fingerprint texture to T_Smudges in " + INSTANCE_NAME + ".")
