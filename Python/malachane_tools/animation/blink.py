# -*- coding: utf-8 -*-
"""
BLINK / CLIGNEMENTS — Unreal Engine Sequencer + Control Rig
Copyright (c) 2026 Stéphane Malachane — MIT License — https://stephane-malachane.com

EN  Adds natural eye blinks (irregular intervals, occasional double blink) to the
    eyelid controls of a face Control Rig, on an ADDITIVE layer:
      - the existing facial animation is untouched (the blinks are added on top);
      - re-running with "Replace previous attempt" replaces the last layer;
      - Ctrl+Z undoes everything.
    Blink shape (adjustable): fast close (2 frames), hold (1), slower open (4).
    The slow opening is what makes it look natural.

FR  Pose des clignements naturels (intervalles irréguliers, parfois un double
    clignement) sur les contrôles de paupières d'un Control Rig de visage,
    dans une COUCHE ADDITIVE :
      - l'animation du visage n'est pas touchée (ça s'ajoute par-dessus) ;
      - relancer avec « Remplacer l'essai précédent » remplace la dernière couche ;
      - Ctrl+Z annule.
    Forme d'un clignement (réglable) : fermeture rapide (2 images), tenue (1),
    ouverture plus lente (4) : c'est l'ouverture lente qui le rend naturel.

Usage / Utilisation:
  1. Open the shot's Level Sequence, playhead at the start of the range.
     Ouvre la séquence du plan, tête de lecture au début de la zone.
  2. Run the script (Malachane Tools menu, or Output Log: py "path/blink.py"), adjust, OK.
     Lance le script (menu Malachane Tools, ou Output Log : py "chemin/blink.py"), règle, OK.
  3. To move one blink, move its 4 keys inside the layer.
     Pour déplacer un clignement précis : bouge ses 4 clés dans la couche.

Tip / Astuce: place a blink just BEFORE a change of gaze or a head turn, like a real look.
If Python cannot create the layer in your version: add a section to the face Control Rig
track, set it to Additive, select it and run again.
"""
import builtins
import random
import unreal

# Interface language: "fr" or "en" (the Malachane Tools menu can set it for all tools).
# Langue de l'interface : "fr" ou "en" (le menu Malachane Tools peut la régler pour tous les outils).
LANGUE = getattr(builtins, "anim_tools_langue", "en")

TXT = {
    "fr": {
        "titre": "Clignements des yeux",
        "cat_info": "0 - Info", "cat_ctrl": "1 - Contrôles", "cat_zone": "2 - Zone",
        "cat_rythme": "3 - Rythme", "cat_forme": "4 - Forme", "cat_divers": "5 - Divers",
        "info": "Cible",
        "controle_d": "Contrôle paupière droite", "controle_g": "Contrôle paupière gauche",
        "aide_controles": "Nom exact du contrôle dans le Control Rig du visage",
        "remplacer": "Remplacer l'essai précédent",
        "debut": "Début (image)", "duree": "Durée (images)",
        "intervalle_min": "Intervalle mini (secondes)", "intervalle_max": "Intervalle maxi (secondes)",
        "aide_intervalle": "Une personne calme cligne toutes les 2 à 6 s environ",
        "double": "Chance de double clignement (0 à 1)",
        "fermeture": "Fermeture (images)", "tenue": "Tenue fermée (images)", "ouverture": "Ouverture (images)",
        "amplitude": "Amplitude (1 = fermé)",
        "aide_amplitude": "Baisse si les yeux sont déjà plissés (évite de dépasser 1)",
        "graine": "Variante (graine)",
        "err_seq": "Ouvre d'abord la séquence du plan dans le Sequencer.",
        "err_crsl": "ControlRigSequencerLibrary indisponible (plugin Control Rig actif ?).",
        "err_rig": "Control Rig du visage introuvable dans cette séquence. Rigs présents : %s. "
                   "Vérifie les noms des contrôles de paupières.",
        "err_panneau": "Panneau indisponible dans cette version d'Unreal.",
        "couche_sel": "Couche additive sélectionnée utilisée.",
        "err_additive": "Impossible de passer la section en Additive : crée la couche à la main, "
                        "sélectionne-la et relance.",
        "err_canaux_couche": "La couche créée par Python n'a pas de canaux : crée-la à la main sur la "
                             "piste du Control Rig du visage, passe-la en Additive, sélectionne-la et relance.",
        "remplace": "Essai précédent remplacé.",
        "err_controles": "Contrôles de paupières introuvables. Canaux disponibles : %s",
        "manque": "Contrôle introuvable (ignoré) : %s",
        "fini": "%d clignements posés sur %d contrôle(s), images %d à %d.",
        "annule": "Annulé : rien n'a été modifié.",
    },
    "en": {
        "titre": "Eye blinks",
        "cat_info": "0 - Info", "cat_ctrl": "1 - Controls", "cat_zone": "2 - Range",
        "cat_rythme": "3 - Rhythm", "cat_forme": "4 - Shape", "cat_divers": "5 - Misc",
        "info": "Target",
        "controle_d": "Right eyelid control", "controle_g": "Left eyelid control",
        "aide_controles": "Exact control name in the face Control Rig",
        "remplacer": "Replace previous attempt",
        "debut": "Start (frame)", "duree": "Duration (frames)",
        "intervalle_min": "Min interval (seconds)", "intervalle_max": "Max interval (seconds)",
        "aide_intervalle": "A calm person blinks roughly every 2 to 6 s",
        "double": "Double blink chance (0 to 1)",
        "fermeture": "Close (frames)", "tenue": "Hold closed (frames)", "ouverture": "Open (frames)",
        "amplitude": "Amplitude (1 = closed)",
        "aide_amplitude": "Lower it if the eyes are already squinting (avoids going past 1)",
        "graine": "Variant (seed)",
        "err_seq": "Open the shot's Level Sequence in Sequencer first.",
        "err_crsl": "ControlRigSequencerLibrary unavailable (is the Control Rig plugin enabled?).",
        "err_rig": "Face Control Rig not found in this sequence. Rigs found: %s. "
                   "Check the eyelid control names.",
        "err_panneau": "Settings panel unavailable in this Unreal version.",
        "couche_sel": "Using the selected additive layer.",
        "err_additive": "Could not set the section to Additive: create the layer by hand, "
                        "select it and run again.",
        "err_canaux_couche": "The layer created by Python has no channels: create it by hand on the "
                             "face Control Rig track, set it to Additive, select it and run again.",
        "remplace": "Previous attempt replaced.",
        "err_controles": "Eyelid controls not found. Available channels: %s",
        "manque": "Control not found (skipped): %s",
        "fini": "%d blinks added on %d control(s), frames %d to %d.",
        "annule": "Cancelled: nothing was changed.",
    },
}
T = TXT.get(LANGUE, TXT["en"])

LES = unreal.LevelSequenceEditorBlueprintLibrary
CRSL = getattr(unreal, "ControlRigSequencerLibrary", None)
DISPLAY = unreal.MovieSceneTimeUnit.DISPLAY_RATE
INTERP = unreal.MovieSceneKeyInterpolation.AUTO
MEMOIRE = "_anim_tools_blink_memoire"
MOTS_VISAGE = ("visage", "face", "facial", "head")


def log(t):
    unreal.log("[Blink] " + t)


def alerte(t):
    unreal.log_warning("[Blink] " + t)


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


def P(typ, cle, cat, aide=None, mini=None, maxi=None):
    meta = {"DisplayName": T[cle], "Category": T[cat]}
    if aide:
        meta["ToolTip"] = T[aide]
    if mini is not None:
        meta.update({"ClampMin": str(mini), "UIMin": str(mini)})
    if maxi is not None:
        meta.update({"UIMax": str(maxi)})
    return unreal.uproperty(typ, meta=meta)


# The settings class is created once per editor session and per language.
CLASSE = "_AnimToolsBlinkSettings_" + LANGUE
if not hasattr(builtins, CLASSE):
    @unreal.uclass()
    class AnimToolsBlinkSettings(unreal.Object):
        info = P(str, "info", "cat_info")
        controle_d = P(str, "controle_d", "cat_ctrl", "aide_controles")
        controle_g = P(str, "controle_g", "cat_ctrl", "aide_controles")
        remplacer = P(bool, "remplacer", "cat_ctrl")
        debut = P(int, "debut", "cat_zone")
        duree = P(int, "duree", "cat_zone", None, 12, 2000)
        intervalle_min = P(float, "intervalle_min", "cat_rythme", None, 0.5, 10.0)
        intervalle_max = P(float, "intervalle_max", "cat_rythme", "aide_intervalle", 0.5, 15.0)
        double = P(float, "double", "cat_rythme", None, 0.0, 1.0)
        fermeture = P(int, "fermeture", "cat_forme", None, 1, 6)
        tenue = P(int, "tenue", "cat_forme", None, 0, 6)
        ouverture = P(int, "ouverture", "cat_forme", None, 1, 10)
        amplitude = P(float, "amplitude", "cat_forme", "aide_amplitude", 0.0, 1.0)
        graine = P(int, "graine", "cat_divers", None, 0, 99)

    setattr(builtins, CLASSE, AnimToolsBlinkSettings)

# Default eyelid control names: change them to match your rig (they are remembered
# during the editor session). / Noms par défaut des contrôles de paupières : adapte-les
# à ton rig (ils sont mémorisés pendant la session).
DEFAUTS = dict(controle_d="eyelid_R", controle_g="eyelid_L", remplacer=True, duree=240,
               intervalle_min=2.0, intervalle_max=5.0, double=0.15,
               fermeture=2, tenue=1, ouverture=4, amplitude=1.0, graine=4)
memoire = getattr(builtins, MEMOIRE, {"valeurs": dict(DEFAUTS), "essai": None})
for _k, _v in DEFAUTS.items():
    memoire["valeurs"].setdefault(_k, _v)

# ------------------------------------------------------------ sequence and face rig
seq = (getattr(LES, "get_focused_level_sequence", LES.get_current_level_sequence)()
       or LES.get_current_level_sequence())
if not seq:
    raise RuntimeError(T["err_seq"])
if CRSL is None:
    raise RuntimeError(T["err_crsl"])
proxies = list(CRSL.get_control_rigs(seq))


def controles_de(rig):
    try:
        return [str(k.name) for k in rig.get_hierarchy().get_controls()]
    except Exception:
        return []


def selection_de(rig):
    try:
        return [str(n) for n in rig.current_control_selection()]
    except Exception:
        return []


# 1) the rig that has the eyelid controls, 2) a rig with selected controls,
# 3) a rig whose name looks like a face rig.
choix = None
cibles = (memoire["valeurs"]["controle_d"], memoire["valeurs"]["controle_g"])
for p in proxies:
    if any(c in controles_de(p.control_rig) for c in cibles):
        choix = p
        break
if choix is None:
    for p in proxies:
        if selection_de(p.control_rig):
            choix = p
            break
if choix is None:
    for p in proxies:
        if any(m in p.control_rig.get_name().lower() for m in MOTS_VISAGE):
            choix = p
            break
if choix is None:
    raise RuntimeError(T["err_rig"] % ", ".join(p.control_rig.get_name() for p in proxies))
rig, piste = choix.control_rig, choix.track

r = getattr(builtins, CLASSE)()
for k, v in memoire["valeurs"].items():
    try:
        r.set_editor_property(k, v)
    except Exception:
        pass
r.set_editor_property("debut", image_locale())
r.set_editor_property("info", rig.get_name())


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
    debut, fin = V["debut"], V["debut"] + V["duree"]
    rate = seq.get_display_rate()
    ips = rate.numerator / float(rate.denominator)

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

        canaux = []
        noms = []
        trouves = set()
        for c in section.get_all_channels():
            n = nom_canal(c).replace(" ", "")
            noms.append(n)
            for cible in (V["controle_d"], V["controle_g"]):
                if n == cible or n.startswith(cible + "."):
                    canaux.append(c)
                    trouves.add(cible)
        if not canaux:
            if creee:
                piste.remove_section(section)
            raise RuntimeError(T["err_controles"] % ", ".join(noms[:15]))
        for cible in (V["controle_d"], V["controle_g"]):
            if cible not in trouves:
                alerte(T["manque"] % cible)

        rnd = random.Random(V["graine"])
        a = V["amplitude"]
        fe, te, ou = V["fermeture"], V["tenue"], V["ouverture"]
        longueur = fe + te + ou
        f = debut + int(rnd.uniform(0.3, 1.0) * V["intervalle_min"] * ips)
        nb = 0

        def clignement(f0, amp):
            for c in canaux:
                for fr, v in ((f0, 0.0), (f0 + fe, amp), (f0 + fe + te, amp), (f0 + longueur, 0.0)):
                    c.add_key(unreal.FrameNumber(int(fr)), float(v), 0.0, DISPLAY, INTERP)

        for c in canaux:
            c.add_key(unreal.FrameNumber(int(debut)), 0.0, 0.0, DISPLAY, INTERP)
        while f + longueur <= fin:
            clignement(f, a)
            nb += 1
            suivant = f + longueur
            if rnd.random() < V["double"] and suivant + 2 + longueur <= fin:
                clignement(suivant + 2, a * 0.85)        # double blink, slightly softer
                nb += 1
                suivant += 2 + longueur
            lo, hi = sorted((V["intervalle_min"], V["intervalle_max"]))
            f = suivant + int(rnd.uniform(lo, hi) * ips)
        for c in canaux:
            c.add_key(unreal.FrameNumber(int(fin)), 0.0, 0.0, DISPLAY, INTERP)

    try:
        LES.refresh_current_level_sequence()
    except Exception:
        pass
    log(T["fini"] % (nb, len(canaux), debut, fin))


if ouvrir_panneau(r):
    appliquer()
else:
    log(T["annule"])
