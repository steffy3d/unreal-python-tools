# -*- coding: utf-8 -*-
"""
Malachane Tools — adds a "Malachane Tools" menu to the Unreal Editor main menu bar.
Ajoute un menu « Malachane Tools » dans la barre de menus d'Unreal.

Unreal runs every init_unreal.py found in a Python path at editor startup,
for example <YourProject>/Content/Python/init_unreal.py.

Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com
"""
import builtins
import os
import unreal

# Interface language for all tools: "fr" or "en".
# Langue de l'interface pour tous les outils : "fr" ou "en".
LANGUE = "en"
builtins.anim_tools_langue = LANGUE

MENU_LABEL = "Malachane Tools"
RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "malachane_tools").replace("\\", "/")

OUTILS = (
    # (section, file, English label, French label, English tooltip, French tooltip)
    ("Animation", "animation/face_rig_from_morphs.py", "Face rig from morph targets (Blender shape keys)",
     "Rig du visage depuis les morph targets (shape keys Blender)",
     "Select a Skeletal Mesh: builds CR_Face with one 0-1 slider per morph target, ready to key in the Sequencer",
     "Sélectionne un Skeletal Mesh : construit CR_Face, un curseur 0-1 par morph target, prêt à animer dans le Sequencer"),
    ("Animation", "animation/blink.py", "Eye blinks", "Clignements des yeux",
     "Natural eye blinks on an additive layer of the face Control Rig",
     "Clignements naturels sur une couche additive du Control Rig du visage"),
    ("Animation", "animation/moving_hold.py", "Moving hold (micro-movements + breathing)",
     "Micro-mouvements (+ respiration)",
     "Subtle body motion and breathing on an additive layer, so a still character never looks frozen",
     "Mouvements subtils et respiration sur une couche additive, pour qu'un perso immobile ne soit jamais figé"),
    ("Materials", "materials/weathered_material.py", "Create weathered master material (dirt, scratches)",
     "Créer le matériau patiné (salissure, rayures)",
     "Builds M_Weathered: procedural ground dirt, scratches, grunge + 3 example instances",
     "Construit M_Weathered : salissure procédurale depuis le sol, rayures, grunge + 3 instances d'exemple"),
    ("Materials", "materials/glass_material.py", "Create glass material (smudges, Fresnel, refraction)",
     "Créer le matériau verre (traces, Fresnel, réfraction)",
     "Builds M_Glass: fingerprints driving roughness and opacity, Fresnel edges, IOR refraction",
     "Construit M_Glass : traces de doigts sur roughness et opacité, bords Fresnel, réfraction IOR"),
    ("Materials", "materials/catchlight_function.py", "Create eye catchlight function",
     "Créer la fonction de reflet des yeux (catchlight)",
     "Builds MF_Catchlight: a procedural highlight in the eye that stays put whatever the camera angle",
     "Construit MF_Catchlight : un reflet procédural dans l'œil qui reste en place quel que soit l'angle de vue"),
)


def creer_menu():
    menus = unreal.ToolMenus.get()
    principal = menus.find_menu("LevelEditor.MainMenu")
    if not principal:
        unreal.log_warning("[%s] Main menu not found / menu principal introuvable." % MENU_LABEL)
        return
    sous_menu = principal.add_sub_menu(principal.get_name(), "MalachaneTools", "MalachaneTools", MENU_LABEL)
    fr = LANGUE == "fr"
    sections = []
    for section, fichier, label_en, label_fr, aide_en, aide_fr in OUTILS:
        if section not in sections:
            sous_menu.add_section(section, section)
            sections.append(section)
        chemin = RACINE + "/" + fichier
        nom = "MalachaneTools_" + os.path.splitext(os.path.basename(fichier))[0]
        entree = unreal.ToolMenuEntry(name=nom, type=unreal.MultiBlockType.MENU_ENTRY)
        entree.set_label(label_fr if fr else label_en)
        entree.set_tool_tip(aide_fr if fr else aide_en)
        entree.set_string_command(unreal.ToolMenuStringCommandType.COMMAND, "", 'py "%s"' % chemin)
        sous_menu.add_menu_entry(section, entree)
    menus.refresh_all_widgets()
    unreal.log("[%s] Menu ready / menu prêt (%s)." % (MENU_LABEL, RACINE))


try:
    creer_menu()
except Exception as erreur:
    unreal.log_warning("[%s] Could not create the menu / impossible de créer le menu : %s" % (MENU_LABEL, erreur))
