# -*- coding: utf-8 -*-
"""
MOVING HOLD / MICRO-MOUVEMENTS — Unreal Engine Sequencer + Control Rig
Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com

EN  Tiny, slow, natural movements on the body plus breathing, so that a
    character standing still never looks frozen.
    Keys go on an ADDITIVE layer of the character's Control Rig:
      - existing animation is untouched (added on top);
      - the layer can be moved / stretched / deleted as one block; Ctrl+Z undoes;
      - re-running with "Replace previous attempt" replaces the last layer.
    Which controls?
      - the controls SELECTED in the viewport (if "Use selected controls");
      - otherwise the "upper body" preset: pelvis, spine, chest, neck, head,
        shoulders, arms, hands, fingers. Legs and feet are excluded
        (otherwise the feet would slide).
    The motion:
      - smooth, slow noise, different for each control (nothing moves in sync);
      - a shared "whole body" part (the body sways as one);
      - fingers move a bit more (multiplier);
      - breathing: faster inhale (40 %) than exhale (60 %), the neck compensates
        so the head stays steady;
      - fade in / fade out.

FR  De tout petits mouvements lents et naturels sur le corps, plus la respiration,
    pour qu'un personnage immobile ne paraisse jamais figé.
    Les clés vont dans une COUCHE ADDITIVE du Control Rig du perso :
      - l'animation existante n'est pas touchée (ça s'ajoute par-dessus) ;
      - la couche se déplace / s'allonge / se supprime d'un bloc ; Ctrl+Z annule ;
      - relancer avec « Remplacer l'essai précédent » remplace la dernière couche.
    Contrôles visés : la sélection du viewport, sinon le préréglage « haut du corps »
    (jambes et pieds exclus, sinon les pieds glisseraient).

Usage / Utilisation:
  1. Open the shot's Level Sequence, playhead at the start of the range.
  2. (Optional) Select controls in the viewport.
  3. Run the script (Malachane Tools menu, or Output Log: py "path/moving_hold.py"), adjust, OK.

If Python cannot create the additive layer in your version: in Sequencer, add a section to
the Control Rig track (right-click > add section / layer), set it to Additive, SELECT IT,
then run again: the script will write into it.
"""
import builtins
import math
import random
import unreal

# Interface language: "fr" or "en" (the Malachane Tools menu can set it for all tools).
# Langue de l'interface : "fr" ou "en" (le menu Malachane Tools peut la régler pour tous les outils).
LANGUE = getattr(builtins, "anim_tools_langue", "en")

TXT = {
    "fr": {
        "titre": "Micro-mouvements",
        "cat_info": "0 - Info", "cat_ctrl": "1 - Contrôles", "cat_zone": "2 - Zone",
        "cat_mvt": "3 - Mouvement", "cat_respi": "4 - Respiration", "cat_divers": "5 - Divers",
        "info": "Cible",
        "utiliser_selection": "Utiliser les contrôles sélectionnés",
        "aide_selection": "Décoché = préréglage haut du corps (sans jambes ni pieds)",
        "remplacer": "Remplacer l'essai précédent",
        "debut": "Début (image)", "duree": "Durée (images)", "fondu": "Fondu entrée / sortie (images)",
        "angle": "Amplitude rotation (degrés)",
        "aide_angle": "1 = subtil ; 2 = visible ; au-delà ça devient du tremblement",
        "position": "Amplitude position (cm)",
        "vitesse": "Vitesse (oscillations / seconde)", "aide_vitesse": "0,3 = calme ; 0,6 = vivant ; 1,5 = nerveux",
        "ensemble": "Part d'ensemble (0 à 1)",
        "aide_ensemble": "0 = chaque contrôle indépendant ; 1 = tout bouge ensemble",
        "doigts": "Multiplicateur doigts",
        "vitesse_doigts": "Vitesse doigts (x vitesse)",
        "aide_vitesse_doigts": "0,4 = les doigts bougent plus lentement que le corps (moins « flottant »)",
        "mains": "Multiplicateur mains / poignets", "aide_mains": "Faible : les poignets amplifient vite le mouvement",
        "bassin": "Multiplicateur bassin", "aide_bassin": "Faible : le bassin entraîne tout le haut du corps",
        "respiration": "Respiration", "aide_respiration": "Gonfle légèrement la cage thoracique (colonne / poitrine)",
        "respi_angle": "Amplitude respiration (degrés)",
        "aide_respi_angle": "Négatif si la poitrine part dans le mauvais sens",
        "respi_rythme": "Respirations par minute", "aide_respi_rythme": "Adulte calme ~12-16 ; enfant ~20 ; après un effort ~30",
        "respi_axe": "Axe (Roll / Pitch / Yaw)",
        "aide_respi_axe": "Axe de rotation qui bombe la poitrine : dépend du rig, essaie Roll puis Pitch",
        "pas": "Clé toutes les N images", "graine": "Variante (graine)",
        "err_seq": "Ouvre d'abord la séquence du plan dans le Sequencer.",
        "err_crsl": "ControlRigSequencerLibrary indisponible (plugin Control Rig actif ?).",
        "err_aucun_rig": "Aucun Control Rig dans cette séquence.",
        "info_sel": "%s : %d contrôle(s) sélectionné(s)",
        "err_panneau": "Panneau indisponible dans cette version d'Unreal.",
        "couche_sel": "Couche additive sélectionnée utilisée.",
        "err_additive": "Impossible de passer la section en Additive : crée la couche à la main "
                        "(voir l'aide en tête du script), sélectionne-la et relance.",
        "err_canaux_couche": "La couche créée par Python n'a pas de canaux dans cette version : crée-la "
                             "à la main (clic droit sur la piste du Control Rig), passe-la en Additive, "
                             "sélectionne-la et relance.",
        "err_cibles": "Aucun contrôle visé : sélectionne des contrôles dans le viewport.",
        "mode_sel": "sélection", "mode_preset": "préréglage haut du corps",
        "remplace": "Essai précédent remplacé.",
        "err_canaux": "Aucun canal reconnu. Exemples de noms de canaux : %s",
        "fini": "%s (%s) : %d contrôles, %d canaux, images %d à %d (rot %.1f°, pos %.2f cm, %.2f osc/s, respiration %s).",
        "respi_oui": "%.1f° %s, %d/min", "respi_non": "non",
        "manquants": "Contrôles sans canal reconnu : %s",
        "annule": "Annulé : rien n'a été modifié.",
    },
    "en": {
        "titre": "Moving hold",
        "cat_info": "0 - Info", "cat_ctrl": "1 - Controls", "cat_zone": "2 - Range",
        "cat_mvt": "3 - Motion", "cat_respi": "4 - Breathing", "cat_divers": "5 - Misc",
        "info": "Target",
        "utiliser_selection": "Use selected controls",
        "aide_selection": "Unchecked = upper body preset (no legs or feet)",
        "remplacer": "Replace previous attempt",
        "debut": "Start (frame)", "duree": "Duration (frames)", "fondu": "Fade in / out (frames)",
        "angle": "Rotation amplitude (degrees)",
        "aide_angle": "1 = subtle; 2 = visible; above that it becomes trembling",
        "position": "Position amplitude (cm)",
        "vitesse": "Speed (oscillations / second)", "aide_vitesse": "0.3 = calm; 0.6 = lively; 1.5 = nervous",
        "ensemble": "Whole-body share (0 to 1)",
        "aide_ensemble": "0 = each control independent; 1 = everything moves together",
        "doigts": "Finger multiplier",
        "vitesse_doigts": "Finger speed (x speed)",
        "aide_vitesse_doigts": "0.4 = fingers move slower than the body (less 'floaty')",
        "mains": "Hand / wrist multiplier", "aide_mains": "Keep it low: wrists amplify motion quickly",
        "bassin": "Pelvis multiplier", "aide_bassin": "Keep it low: the pelvis drives the whole upper body",
        "respiration": "Breathing", "aide_respiration": "Gently expands the rib cage (spine / chest)",
        "respi_angle": "Breathing amplitude (degrees)",
        "aide_respi_angle": "Negative if the chest moves the wrong way",
        "respi_rythme": "Breaths per minute", "aide_respi_rythme": "Calm adult ~12-16; child ~20; after effort ~30",
        "respi_axe": "Axis (Roll / Pitch / Yaw)",
        "aide_respi_axe": "Rotation axis that puffs the chest out: depends on the rig, try Roll then Pitch",
        "pas": "Key every N frames", "graine": "Variant (seed)",
        "err_seq": "Open the shot's Level Sequence in Sequencer first.",
        "err_crsl": "ControlRigSequencerLibrary unavailable (is the Control Rig plugin enabled?).",
        "err_aucun_rig": "No Control Rig in this sequence.",
        "info_sel": "%s: %d selected control(s)",
        "err_panneau": "Settings panel unavailable in this Unreal version.",
        "couche_sel": "Using the selected additive layer.",
        "err_additive": "Could not set the section to Additive: create the layer by hand "
                        "(see the help at the top of the script), select it and run again.",
        "err_canaux_couche": "The layer created by Python has no channels in this version: create it "
                             "by hand (right-click the Control Rig track), set it to Additive, "
                             "select it and run again.",
        "err_cibles": "No target controls: select controls in the viewport.",
        "mode_sel": "selection", "mode_preset": "upper body preset",
        "remplace": "Previous attempt replaced.",
        "err_canaux": "No channel recognised. Example channel names: %s",
        "fini": "%s (%s): %d controls, %d channels, frames %d to %d (rot %.1f°, pos %.2f cm, %.2f osc/s, breathing %s).",
        "respi_oui": "%.1f° %s, %d/min", "respi_non": "off",
        "manquants": "Controls with no recognised channel: %s",
        "annule": "Cancelled: nothing was changed.",
    },
}
T = TXT.get(LANGUE, TXT["en"])

LES = unreal.LevelSequenceEditorBlueprintLibrary
CRSL = getattr(unreal, "ControlRigSequencerLibrary", None)
DISPLAY = unreal.MovieSceneTimeUnit.DISPLAY_RATE
INTERP = unreal.MovieSceneKeyInterpolation.AUTO
MEMOIRE = "_anim_tools_moving_hold_memoire"

# Control-name keywords (Unreal Mannequin / Modular Control Rig naming).
HAUT_DU_CORPS = ("body_ctrl", "pelvis", "hips", "spine", "chest", "neck", "head",
                 "clavicle", "shoulder", "arm", "elbow", "hand", "wrist",
                 "finger", "thumb", "index", "middle", "ring", "pinky")
EXCLUS = ("global", "root", "offset", "foot", "leg", "toe", "knee", "ball", "heel", "world")
DOIGTS = ("finger", "thumb", "index", "middle", "ring", "pinky")
MAINS = ("hand", "wrist")
BASSIN = ("body_ctrl", "pelvis", "hips")
MOTS_VISAGE = ("visage", "face", "facial")
# breathing weight per area (the neck compensates to keep the head steady)
RESPI = (("chest", 1.0), ("spine", 0.5), ("clavicle", 0.4), ("shoulder", 0.4), ("neck", -0.6))
AXES = {"roll": "X", "pitch": "Y", "yaw": "Z", "x": "X", "y": "Y", "z": "Z"}


def log(t):
    unreal.log("[MovingHold] " + t)


def alerte(t):
    unreal.log_warning("[MovingHold] " + t)


def image_locale():
    for nom in ("get_local_time", "get_current_local_time"):
        f = getattr(LES, nom, None)
        if not f:
            continue
        try:
            v = f()
            if isinstance(v, int):
                return v
            return int(v.get_editor_property("frame").frame_number.value)
        except Exception:
            pass
    return int(LES.get_current_time())


def nom_canal(c):
    try:
        return str(c.get_editor_property("channel_name"))
    except Exception:
        try:
            return str(c.get_name())
        except Exception:
            return ""


# ------------------------------------------------------------ settings panel
def P(typ, cle, cat, aide=None, mini=None, maxi=None):
    meta = {"DisplayName": T[cle], "Category": T[cat]}
    if aide:
        meta["ToolTip"] = T[aide]
    if mini is not None:
        meta.update({"ClampMin": str(mini), "UIMin": str(mini)})
    if maxi is not None:
        meta.update({"UIMax": str(maxi)})
    return unreal.uproperty(typ, meta=meta)


CLASSE = "_AnimToolsMovingHoldSettings_" + LANGUE
if not hasattr(builtins, CLASSE):
    @unreal.uclass()
    class AnimToolsMovingHoldSettings(unreal.Object):
        info = P(str, "info", "cat_info")
        utiliser_selection = P(bool, "utiliser_selection", "cat_ctrl", "aide_selection")
        remplacer = P(bool, "remplacer", "cat_ctrl")
        debut = P(int, "debut", "cat_zone")
        duree = P(int, "duree", "cat_zone", None, 12, 480)
        fondu = P(int, "fondu", "cat_zone", None, 0, 48)
        angle = P(float, "angle", "cat_mvt", "aide_angle", 0.0, 5.0)
        position = P(float, "position", "cat_mvt", None, 0.0, 2.0)
        vitesse = P(float, "vitesse", "cat_mvt", "aide_vitesse", 0.05, 3.0)
        ensemble = P(float, "ensemble", "cat_mvt", "aide_ensemble", 0.0, 1.0)
        doigts = P(float, "doigts", "cat_mvt", None, 0.0, 4.0)
        vitesse_doigts = P(float, "vitesse_doigts", "cat_mvt", "aide_vitesse_doigts", 0.05, 2.0)
        mains = P(float, "mains", "cat_mvt", "aide_mains", 0.0, 2.0)
        bassin = P(float, "bassin", "cat_mvt", "aide_bassin", 0.0, 2.0)
        respiration = P(bool, "respiration", "cat_respi", "aide_respiration")
        respi_angle = P(float, "respi_angle", "cat_respi", "aide_respi_angle", -5.0, 5.0)
        respi_rythme = P(float, "respi_rythme", "cat_respi", "aide_respi_rythme", 6.0, 60.0)
        respi_axe = P(str, "respi_axe", "cat_respi", "aide_respi_axe")
        pas = P(int, "pas", "cat_divers", None, 1, 12)
        graine = P(int, "graine", "cat_divers", None, 0, 99)

    setattr(builtins, CLASSE, AnimToolsMovingHoldSettings)

DEFAUTS = dict(utiliser_selection=True, remplacer=True, duree=96, fondu=8, angle=1.0,
               position=0.2, vitesse=0.4, ensemble=0.4, doigts=1.2, vitesse_doigts=0.4, mains=0.3,
               bassin=0.4, pas=3, graine=5,
               respiration=True, respi_angle=1.2, respi_rythme=20.0, respi_axe="Roll")
memoire = getattr(builtins, MEMOIRE, {"valeurs": dict(DEFAUTS), "essai": None})
for _k, _v in DEFAUTS.items():
    memoire["valeurs"].setdefault(_k, _v)

# ------------------------------------------------------------ sequence and rig
seq = (getattr(LES, "get_focused_level_sequence", LES.get_current_level_sequence)()
       or LES.get_current_level_sequence())
if not seq:
    raise RuntimeError(T["err_seq"])
if CRSL is None:
    raise RuntimeError(T["err_crsl"])

proxies = list(CRSL.get_control_rigs(seq))
if not proxies:
    raise RuntimeError(T["err_aucun_rig"])


def selection_de(rig):
    try:
        return [str(n) for n in rig.current_control_selection()]
    except Exception:
        return []


def controles_de(rig):
    try:
        return [str(k.name) for k in rig.get_hierarchy().get_controls()]
    except Exception:
        return []


def est_visage(p):
    return any(m in p.control_rig.get_name().lower() for m in MOTS_VISAGE)


choix = None
for p in proxies:                       # 1) the rig that has selected controls
    if selection_de(p.control_rig):
        choix = p
        break
if choix is None:                       # 2) the body rig (not the face rig)
    for p in proxies:
        noms = controles_de(p.control_rig)
        if "body_ctrl" in noms or any("spine" in n for n in noms):
            choix = p
            break
if choix is None:                       # 3) any rig that is not a face rig
    corps = [p for p in proxies if not est_visage(p)]
    choix = corps[0] if corps else proxies[0]

rig, piste = choix.control_rig, choix.track
selection = selection_de(rig)
tous = controles_de(rig)

r = getattr(builtins, CLASSE)()
for k, v in memoire["valeurs"].items():
    try:
        r.set_editor_property(k, v)
    except Exception:
        pass
r.set_editor_property("debut", image_locale())
r.set_editor_property("info", T["info_sel"] % (rig.get_name(), len(selection)))


def ouvrir_panneau(objet):
    dlg = getattr(unreal, "EditorDialog", None) or getattr(unreal, "EditorDialogLibrary", None)
    if dlg is None or not hasattr(dlg, "show_object_details_view"):
        raise RuntimeError(T["err_panneau"])
    options = None
    try:
        options = unreal.EditorDialogLibraryObjectDetailsViewOptions()
        for prop, val in (("show_object_name", False), ("allow_search", False),
                          ("min_width", 460), ("min_height", 520)):
            try:
                options.set_editor_property(prop, val)
            except Exception:
                pass
    except Exception:
        pass
    return dlg.show_object_details_view(T["titre"], objet, options) if options else \
        dlg.show_object_details_view(T["titre"], objet)


# ------------------------------------------------------------ additive layer
def couche_additive(debut, fin):
    """Additive section: the one selected by the user, otherwise a new one."""
    try:
        for s in LES.get_selected_sections():
            if s in piste.get_sections() and s.get_blend_type() == unreal.MovieSceneBlendType.ADDITIVE:
                log(T["couche_sel"])
                return s, False
    except Exception:
        pass
    nb = len(piste.get_sections())
    s = piste.add_section()
    try:
        s.set_blend_type(unreal.MovieSceneBlendType.ADDITIVE)
    except Exception:
        piste.remove_section(s)
        raise RuntimeError(T["err_additive"])
    s.set_range(debut, fin + 1)
    try:
        s.set_row_index(nb)
    except Exception:
        pass
    if not list(s.get_all_channels()):
        piste.remove_section(s)
        raise RuntimeError(T["err_canaux_couche"])
    return s, True


def appliquer():
    V = {k: r.get_editor_property(k) for k in DEFAUTS}
    V["debut"] = int(r.debut)
    memoire["valeurs"] = {k: V[k] for k in DEFAUTS}
    setattr(builtins, MEMOIRE, memoire)

    # --- target controls
    if V["utiliser_selection"] and selection:
        cibles = list(selection)
        mode = T["mode_sel"]
    else:
        cibles = [n for n in tous
                  if any(m in n.lower() for m in HAUT_DU_CORPS)
                  and not any(x in n.lower() for x in EXCLUS)]
        mode = T["mode_preset"]
    if not cibles:
        raise RuntimeError(T["err_cibles"])

    debut = V["debut"]
    fin = debut + V["duree"]

    with unreal.ScopedEditorTransaction(T["titre"]):
        essai = memoire.get("essai")
        if V["remplacer"] and essai and essai.get("piste") == piste and essai.get("creee"):
            try:
                if essai["section"] in piste.get_sections():
                    piste.remove_section(essai["section"])
                    log(T["remplace"])
            except Exception:
                pass
        section, creee = couche_additive(debut, fin)
        memoire["essai"] = {"piste": piste, "section": section, "creee": creee}

        canaux = list(section.get_all_channels())
        noms_canaux = [nom_canal(c) for c in canaux]

        rate = seq.get_display_rate()
        ips = rate.numerator / float(rate.denominator)
        rnd = random.Random(V["graine"])
        # shared noise (whole-body sway): one per axis type
        commun = {ax: [rnd.uniform(0, 2 * math.pi) for _ in range(2)] for ax in "XYZ"}

        def bruit(phases, t, vit=1.0, harm=0.5):
            f = V["vitesse"] * vit
            return (math.sin(2 * math.pi * f * t + phases[0])
                    + harm * math.sin(2 * math.pi * f * 2.31 * t + phases[1])) / (1.0 + harm)

        def souffle(t):
            """Inhale faster (40 %) than exhale (60 %), centred on 0."""
            ph = (t * V["respi_rythme"] / 60.0) % 1.0
            if ph < 0.4:
                x = 0.5 - 0.5 * math.cos(math.pi * ph / 0.4)
            else:
                x = 0.5 + 0.5 * math.cos(math.pi * (ph - 0.4) / 0.6)
            return x - 0.5

        axe_respi = AXES.get(str(V["respi_axe"]).strip().lower(), "X")
        F = max(1, V["fondu"])

        def env(fr):
            e = min(1.0, (fr - debut) / float(F), (fin - fr) / float(F)) if V["fondu"] else 1.0
            e = max(0.0, e)
            return e * e * (3 - 2 * e)

        touches, ctrl_ok = 0, set()
        for c, nom in zip(canaux, noms_canaux):
            n = nom.replace(" ", "")
            ctrl = None
            for cible in cibles:
                if n.startswith(cible + "."):
                    ctrl = cible
                    break
            if ctrl is None:
                continue
            reste = n[len(ctrl) + 1:].lower()
            if "scale" in reste:
                continue
            if "rotation" in reste or reste.endswith(("roll", "pitch", "yaw")):
                amp = V["angle"]
            elif "location" in reste or "translation" in reste:
                amp = V["position"]
            else:
                continue
            bas = ctrl.lower()
            doigt = any(m in bas for m in DOIGTS)
            vit, harm = (V["vitesse_doigts"], 0.15) if doigt else (1.0, 0.5)
            if doigt:
                amp *= V["doigts"]
            elif any(m in bas for m in MAINS):
                amp *= V["mains"]
            if any(m in bas for m in BASSIN):
                amp *= V["bassin"]
            fin_nom = reste.split(".")[-1]
            axe = AXES.get(fin_nom, "X")
            poids_respi = 0.0
            if V["respiration"] and ("rotation" in reste or fin_nom in ("roll", "pitch", "yaw")) \
                    and axe == axe_respi:
                for mot, w in RESPI:
                    if mot in bas:
                        poids_respi = w
                        break
            if amp <= 0 and poids_respi == 0:
                continue
            propre = [rnd.uniform(0, 2 * math.pi) for _ in range(2)]
            k = V["ensemble"]
            fr = debut
            while fr <= fin:
                t = (fr - debut) / ips
                v = amp * env(fr) * (k * bruit(commun[axe], t, vit, harm) + (1 - k) * bruit(propre, t, vit, harm))
                if poids_respi:
                    v += V["respi_angle"] * poids_respi * env(fr) * souffle(t)
                c.add_key(unreal.FrameNumber(int(fr)), float(v), 0.0, DISPLAY, INTERP)
                fr += max(1, V["pas"])
            c.add_key(unreal.FrameNumber(int(fin)), 0.0, 0.0, DISPLAY, INTERP)
            touches += 1
            ctrl_ok.add(ctrl)

        if touches == 0:
            alerte(T["err_canaux"] % ", ".join(noms_canaux[:8]))
            if creee:
                piste.remove_section(section)
            return

    try:
        LES.refresh_current_level_sequence()
    except Exception:
        pass
    respi = (T["respi_oui"] % (V["respi_angle"], axe_respi, V["respi_rythme"])) if V["respiration"] else T["respi_non"]
    log(T["fini"] % (rig.get_name(), mode, len(ctrl_ok), touches, debut, fin,
                     V["angle"], V["position"], V["vitesse"], respi))
    manquants = [c for c in cibles if c not in ctrl_ok]
    if manquants and mode == T["mode_sel"]:
        alerte(T["manquants"] % ", ".join(manquants[:10]))


if ouvrir_panneau(r):
    appliquer()
else:
    log(T["annule"])
