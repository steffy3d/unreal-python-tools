# -*- coding: utf-8 -*-
"""
CATCHLIGHT MATERIAL FUNCTION / FONCTION DE MATERIAU « CATCHLIGHT » — Unreal Engine 5
Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com

EN  Builds the Material Function MF_Catchlight: a fake eye highlight drawn
    procedurally, with no light and no texture. It is placed from the normal as
    seen by the camera, so it stays at the same spot in the eye (top left by
    default) whatever the viewing angle, and it is always visible, even in the
    shade. It does not light the face.
    Outputs:
      - Emissive: the coloured highlight (add it to the cornea's Emissive)
      - Mask:     0 to 1, the highlight shape (for a transparent cornea's Opacity)
    Parameters (group "Catchlight", adjustable in the material instance):
      PositionX / PositionY: highlight position (-1 to 1). Y > 0 = up, X < 0 = left
      Size:      highlight radius
      Stretch:   1 = round, > 1 = wider than tall (window shape)
      Softness:  edge softness
      Intensity, Color: strength and tint
    If MF_Catchlight already exists, a backup copy is made, then it is rebuilt.

FR  Crée la Material Function MF_Catchlight : un faux reflet dans l'œil, dessiné
    par calcul, sans lumière ni texture. Il se place à partir de la normale vue
    depuis la caméra : il reste au même endroit dans l'œil (en haut à gauche par
    défaut) quel que soit l'angle de vue, et il est toujours visible, même à
    l'ombre. Il n'éclaire pas le visage.
    Sorties : Emissive (le reflet coloré, à ajouter à l'Emissive de la cornée)
              et Mask (la forme du reflet, pour l'Opacity d'une cornée transparente).
    Paramètres (groupe « Catchlight ») : PositionX / PositionY (-1 à 1 ; Y > 0 = haut,
    X < 0 = gauche), Size (rayon), Stretch (1 = rond, > 1 = plus large que haut),
    Softness (douceur du bord), Intensity, Color.

Usage: Malachane Tools menu > Materials, or Output Log: py "path/catchlight_function.py"
Then, in your cornea material: add MF_Catchlight, plug Emissive into Emissive Color
(add it to the existing emissive if any), and Mask into Opacity for a transparent cornea.
"""
import unreal

FOLDER = "/Game/Materials/Eye"
MF_NAME = "MF_Catchlight"
GROUP = "Catchlight"

AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
path = FOLDER + "/" + MF_NAME

# ------------------------------------------------------------ preparation
if EAL.does_asset_exist(path):
    i, backup = 1, MF_NAME + "_backup"
    while EAL.does_asset_exist(FOLDER + "/" + backup):
        i += 1
        backup = MF_NAME + "_backup" + str(i)
    EAL.duplicate_asset(path, FOLDER + "/" + backup)
    unreal.log("Backup / sauvegarde : " + backup)
    mf = EAL.load_asset(path)
    try:
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_editors_for_asset(mf)
    except Exception:
        pass
    MEL.delete_all_material_expressions_in_function(mf)
else:
    mf = AT.create_asset(MF_NAME, FOLDER, unreal.MaterialFunction, unreal.MaterialFunctionFactoryNew())

for prop, val in (("expose_to_library", True),
                  ("description", "Procedural fake eye highlight (catchlight) for the cornea")):
    try:
        mf.set_editor_property(prop, val)
    except Exception:
        pass


# ------------------------------------------------------------ helpers
def node(cls, x, y):
    return MEL.create_material_expression_in_function(mf, cls, x, y)


def scalar(name, v, x, y):
    n = node(unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", v)
    n.set_editor_property("group", GROUP)
    return n


def connect(a, b, inputs, outputs=""):
    """Tries several input AND output names (they vary between engine versions)."""
    ins = inputs if isinstance(inputs, (list, tuple)) else [inputs]
    outs = outputs if isinstance(outputs, (list, tuple)) else [outputs]
    for o in outs:
        for i in ins:
            if MEL.connect_material_expressions(a, o, b, i):
                return True
    unreal.log_warning("Could not connect / liaison impossible : " + a.get_name() + " (" + "/".join(outs) + ") -> "
                       + b.get_name() + " (" + "/".join(ins) + "): connect it by hand / à relier à la main.")
    return False


def function_output(name, x, y, order):
    n = node(unreal.MaterialExpressionFunctionOutput, x, y)
    n.set_editor_property("output_name", name)
    try:
        n.set_editor_property("sort_priority", order)
    except Exception:
        pass
    return n


# ------------------------------------------------------------ parameters
p_x = scalar("PositionX", -0.30, -1400, -300)
p_y = scalar("PositionY", 0.35, -1400, -200)
p_size = scalar("Size", 0.12, -1100, 0)
p_soft = scalar("Softness", 0.04, -1100, 100)
p_stretch = scalar("Stretch", 1.3, -1100, 200)
p_int = scalar("Intensity", 4.0, -500, 250)

p_col = node(unreal.MaterialExpressionVectorParameter, -500, 100)
p_col.set_editor_property("parameter_name", "Color")
p_col.set_editor_property("default_value", unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
p_col.set_editor_property("group", GROUP)

# ------------------------------------------------------------ normal as seen from the camera
n_ws = node(unreal.MaterialExpressionVertexNormalWS, -1700, -500)
n_view = node(unreal.MaterialExpressionTransform, -1450, -500)
n_view.set_editor_property("transform_source_type",
                           unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
n_view.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_VIEW)
connect(n_ws, n_view, ["Input", ""])

pos = node(unreal.MaterialExpressionAppendVector, -1150, -250)
connect(p_x, pos, "A")
connect(p_y, pos, "B")

# ------------------------------------------------------------ highlight shape (HLSL)
custom = node(unreal.MaterialExpressionCustom, -800, -250)
custom.set_editor_property("description", "Catchlight shape")
custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
custom.set_editor_property("code", (
    "float2 p = N.xy - Pos;\n"
    "p.x /= max(Stretch, 0.01);\n"
    "float d = length(p);\n"
    "return saturate((Size - d) / max(Softness, 0.0001));"
))
inputs = []
for name in ("N", "Pos", "Size", "Softness", "Stretch"):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", name)
    inputs.append(ci)
custom.set_editor_property("inputs", inputs)

connect(n_view, custom, "N")
connect(pos, custom, "Pos")
connect(p_size, custom, "Size")
connect(p_soft, custom, "Softness")
connect(p_stretch, custom, "Stretch")

# ------------------------------------------------------------ colour x intensity
col = node(unreal.MaterialExpressionMultiply, -250, 0)
connect(custom, col, "A")
connect(p_col, col, "B", ["", "RGB"])
emis = node(unreal.MaterialExpressionMultiply, -50, 100)
connect(col, emis, "A")
connect(p_int, emis, "B")

# ------------------------------------------------------------ outputs
o_emis = function_output("Emissive", 250, 100, 0)
connect(emis, o_emis, ["", "Input"])
o_mask = function_output("Mask", 250, -250, 1)
connect(custom, o_mask, ["", "Input"])

MEL.update_material_function(mf)
EAL.save_loaded_asset(mf)

unreal.log(MF_NAME + " ready in / prêt dans " + FOLDER + ". Plug Emissive (and Mask into Opacity) "
           "in your cornea material.")
