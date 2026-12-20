# -*- coding: utf-8 -*-
"""
FACE CONTROL RIG FROM MORPH TARGETS / CONTROL RIG DU VISAGE DEPUIS LES MORPH TARGETS
Unreal Engine 5 — Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com

EN  Builds the Control Rig CR_Face: one slider (Float 0-1) per morph target of
    the selected Skeletal Mesh, so you can animate facial expressions in the
    Sequencer just like shape keys in Blender.
    The names are read directly from the Skeletal Mesh: no list to maintain.
    If you add a shape key later, reimport the mesh and run the script again
    (it creates CR_Face_2: an existing rig is never overwritten).
    For each morph target the graph contains:
        Get Control Float (slider) -> Set Curve Value (curve with the same name)
    chained after "Forwards Solve".

FR  Crée le Control Rig CR_Face : un curseur (Float 0-1) par morph target du
    Skeletal Mesh sélectionné, pour animer les expressions dans le Sequencer
    comme des shape keys Blender.
    Les noms sont lus directement sur le Skeletal Mesh : pas de liste à tenir à jour.
    Si tu ajoutes une shape key plus tard, réimporte puis relance le script (il crée
    CR_Face_2 : un rig existant n'est jamais écrasé).
    Pour chaque morph target, le graphe contient :
        Get Control Float (curseur) -> Set Curve Value (courbe du même nom)
    enchaînés à la suite de « Forwards Solve ».

Usage / Utilisation:
  1. In the Content Browser, select the character's Skeletal Mesh (imported with
     Import Morph Targets checked).
     Dans le Content Browser, sélectionne le Skeletal Mesh du perso (importé avec
     Import Morph Targets coché).
  2. Malachane Tools menu > Animation > Face rig from morph targets
     (or Output Log: py "path/face_rig_from_morphs.py").
  3. The Control Rig is created next to the mesh. In the Sequencer, on the
     character's track: + Control Rig > CR_Face (as a "Layered" track if the body
     already has its own rig). Each expression appears as a curve to key.
     Le Control Rig est créé à côté du mesh. Dans le Sequencer, sur la piste du
     perso : + Control Rig > CR_Face (en piste « Layered » si le corps a déjà son rig).

If something goes wrong, the Output Log (filter "CR_Face") says exactly which link
to make by hand: the sliders themselves are always created.
"""
import unreal

NAME = "CR_Face"
EXCLUDE = []            # morph targets not to expose, e.g. ["head_006"] / morphs à ne pas exposer
SHOW_SHAPES = False     # False = no gizmo in the viewport, you animate in the Sequencer

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
links_ok, links_ko = 0, 0


def log(t):
    unreal.log("[CR_Face] " + t)


def warn(t):
    unreal.log_warning("[CR_Face] " + t)


# ------------------------------------------------------------ mesh and morph targets
mesh = None
for a in unreal.EditorUtilityLibrary.get_selected_assets():
    if isinstance(a, unreal.SkeletalMesh):
        mesh = a
        break
if not mesh:
    raise RuntimeError("Select the character's Skeletal Mesh in the Content Browser. / "
                       "Sélectionne le Skeletal Mesh du perso dans le Content Browser.")

morphs = []
try:
    morphs = [str(n) for n in mesh.get_all_morph_target_names()]
except Exception:
    try:
        morphs = [m.get_name() for m in mesh.get_editor_property("morph_targets")]
    except Exception:
        pass
morphs = [m for m in morphs if m not in EXCLUDE]
if not morphs:
    raise RuntimeError("No morph target on this mesh: reimport it with Import Morph Targets checked. / "
                       "Aucun morph target : réimporte le mesh avec Import Morph Targets coché.")
log("%d morph targets: %s" % (len(morphs), ", ".join(morphs)))

mesh_path = mesh.get_path_name().split(".")[0]
folder = mesh_path.rsplit("/", 1)[0]

# ------------------------------------------------------------ asset creation
name, i = NAME, 1
while EAL.does_asset_exist(folder + "/" + name):
    i += 1
    name = "%s_%d" % (NAME, i)

cr = None
try:
    cr = unreal.ControlRigBlueprintFactory.create_new_control_rig_asset(folder + "/" + name)
except Exception:
    pass
if not cr:
    cr = AT.create_asset(name, folder, unreal.ControlRigBlueprint, unreal.ControlRigBlueprintFactory())
if not cr:
    raise RuntimeError("Could not create the Control Rig (is the Control Rig plugin enabled?). / "
                       "Impossible de créer le Control Rig (plugin Control Rig activé ?).")
log("Asset created: " + folder + "/" + name)

try:
    cr.set_preview_mesh(mesh)
except Exception:
    warn("Preview mesh not set (doesn't matter for the Sequencer).")

hc = cr.get_hierarchy_controller()


def control_name(m):
    """Slider name without spaces or dots (the curve keeps the exact morph name)."""
    return "".join(c if (c.isalnum() or c == "_") else "_" for c in m)


def set_prop(settings, prop, value):
    try:
        settings.set_editor_property(prop, value)
    except Exception:
        pass


# ------------------------------------------------------------ hierarchy: curves + sliders
root = None
try:
    root = hc.add_null("Face", unreal.RigElementKey(), unreal.Transform(), False)
except Exception:
    root = unreal.RigElementKey()

for m in morphs:
    try:
        hc.add_curve(m, 0.0, False)
    except Exception:
        warn("Curve '%s' not added (it will be read from the mesh)." % m)

    s = unreal.RigControlSettings()
    set_prop(s, "control_type", unreal.RigControlType.FLOAT)
    try:
        set_prop(s, "animation_type", unreal.RigControlAnimationType.ANIMATION_CONTROL)
    except Exception:
        pass
    set_prop(s, "display_name", control_name(m))
    set_prop(s, "shape_visible", SHOW_SHAPES)
    set_prop(s, "limit_enabled", [unreal.RigControlLimitEnabled(True, True)])
    set_prop(s, "minimum_value", unreal.RigHierarchy.make_control_value_from_float(0.0))
    set_prop(s, "maximum_value", unreal.RigHierarchy.make_control_value_from_float(1.0))
    hc.add_control(control_name(m), root, s, unreal.RigHierarchy.make_control_value_from_float(0.0), False)
log("%d sliders created under 'Face'." % len(morphs))

# ------------------------------------------------------------ graph
ctrl = None
for attempt in (lambda: cr.get_controller_by_name("RigVMModel"),
                lambda: cr.get_controller(cr.get_default_model()),
                lambda: cr.get_controller()):
    try:
        ctrl = attempt()
        if ctrl:
            break
    except Exception:
        pass
if not ctrl:
    raise RuntimeError("Graph controller not found: sliders created, build the graph by hand. / "
                       "Contrôleur du graphe introuvable : curseurs créés, graphe à faire à la main.")

EXEC = ("ExecuteContext", "ExecutePin", "Execute")


def node_name(n):
    """Name of a RigVM node (the method changes between Unreal versions)."""
    for m in ("get_node_name", "get_name", "get_node_path"):
        f = getattr(n, m, None)
        if f:
            try:
                return str(f())
            except Exception:
                pass
    return str(n)


def link(source_node, target_node, source_pins, target_pins, what):
    global links_ok, links_ko
    for ps in source_pins:
        for pt in target_pins:
            try:
                if ctrl.add_link("%s.%s" % (source_node, ps), "%s.%s" % (target_node, pt), False):
                    links_ok += 1
                    return True
            except Exception:
                pass
    links_ko += 1
    warn("Link to make by hand / lien à faire à la main: %s (%s -> %s)" % (what, source_node, target_node))
    return False


# "Forwards Solve" start node
start = None
for n in ctrl.get_graph().get_nodes():
    nn = node_name(n)
    if "BeginExecution" in nn or "Forward" in nn:
        start = nn
        break
if not start:
    try:
        start = ctrl.add_unit_node_from_struct_path(
            "/Script/ControlRig.RigUnit_BeginExecution", "Execute",
            unreal.Vector2D(-300, 0), "BeginExecution", False)
        start = node_name(start) if start else None
    except Exception:
        warn("Forwards Solve node not found.")

previous = start
for idx, m in enumerate(morphs):
    y = idx * 180
    get = ctrl.add_unit_node_from_struct_path(
        "/Script/ControlRig.RigUnit_GetControlFloat", "Execute",
        unreal.Vector2D(0, y), "Get_" + control_name(m), False)
    setc = ctrl.add_unit_node_from_struct_path(
        "/Script/ControlRig.RigUnit_SetCurveValue", "Execute",
        unreal.Vector2D(350, y), "Set_" + control_name(m), False)
    if not get or not setc:
        warn("Nodes not created for " + m)
        links_ko += 1
        continue
    g, sc = node_name(get), node_name(setc)
    try:
        ctrl.set_pin_default_value(g + ".Control", control_name(m), False)
        ctrl.set_pin_default_value(sc + ".Curve", m, False)
    except Exception:
        warn("Type the names by hand in %s / %s: %s" % (g, sc, m))
    link(g, sc, ("FloatValue", "Value"), ("Value",), "value " + m)
    if previous:
        link(previous, sc, EXEC, EXEC, "execution " + m)
    previous = sc

# ------------------------------------------------------------ compile and save
try:
    cr.recompile_vm()
except Exception:
    try:
        unreal.BlueprintEditorLibrary.compile_blueprint(cr)
    except Exception:
        pass
EAL.save_loaded_asset(cr)

if links_ko:
    warn("Done with %d link(s) to make by hand (see above). Links OK: %d." % (links_ko, links_ok))
else:
    log("Done: %d expressions ready, %d links OK. Open %s to check." % (len(morphs), links_ok, name))
