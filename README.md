# Malachane Tools for Unreal Engine — animation & materials

*[Version française](README.fr.md)*

Small Python tools for Unreal Engine 5, written while making my animated short film [*Une enfance* (A Childhood)](https://stephane-malachane.com): three **animation** tools that bring characters to life in the **Sequencer**, and three **material** builders.

The blink and moving-hold tools write their keys on an **additive layer** of the Control Rig: your existing animation is never touched, the layer can be moved, stretched or deleted as one block, and **Ctrl+Z** undoes everything.

| Tool | What it does |
|---|---|
| **Face rig from morph targets** (`face_rig_from_morphs.py`) | Turns the morph targets of a Skeletal Mesh (e.g. Blender shape keys) into a face Control Rig: one 0-1 slider per expression, ready to key in the Sequencer. |
| **Eye blinks** (`blink.py`) | Natural blinks at irregular intervals, with occasional double blinks. Fast close, short hold, slower open. |
| **Moving hold** (`moving_hold.py`) | Tiny, slow body movements plus breathing, so a character standing still never looks frozen. |
| **Weathered master material** (`weathered_material.py`) | Builds `M_Weathered`: procedural dirt rising from the ground, scratches revealing metal underneath, grunge roughness. |
| **Glass material** (`glass_material.py`) | Builds `M_Glass`: fingerprints driving roughness and opacity, Fresnel edges, IOR refraction. |
| **Eye catchlight** (`catchlight_function.py`) | Builds the material function `MF_Catchlight`: a procedural highlight in the eye that stays in place whatever the camera angle. |

## Requirements

- Unreal Engine 5 (made with UE 5.8)
- Plugin enabled: **Python Editor Script Plugin** (all tools)
- Animation tools: plugins **Control Rig** and **Sequencer Scripting**, and a character animated with a **Control Rig** in a Level Sequence (the Modular Control Rig works well)

## Installation

1. Copy the `Python` folder into your project's `Content` folder, so you get `<YourProject>/Content/Python/init_unreal.py`.
2. Restart Unreal Engine.
3. A **Malachane Tools** menu appears in the main menu bar, with an *Animation* and a *Materials* section.

The interface is in English by default. For French, set `LANGUE = "fr"` at the top of `init_unreal.py`.

You can also run a tool without the menu, from the **Output Log** (Cmd mode):
```
py "C:/path/to/Python/malachane_tools/animation/blink.py"
```

## Face rig from morph targets

![Facial shape keys in Blender, driven by curves in Unreal](docs/face_rig.jpg)

Sculpt your expressions as **shape keys in Blender**, export the character to FBX, import it in Unreal with **Import Morph Targets** checked, then:

1. Select the character's **Skeletal Mesh** in the Content Browser.
2. **Malachane Tools → Face rig from morph targets**.
3. `CR_Face` is created next to the mesh, with one **slider (0 to 1)** per morph target, grouped under a `Face` null. Each slider drives the curve of the same name (`Get Control Float → Set Curve Value`, chained after *Forwards Solve*).
4. In the Sequencer, on the character's track: **+ Control Rig → CR_Face** (as a *Layered* track if the body already has its own rig). Every expression becomes a curve you can key.

The names are read from the mesh, so there's no list to maintain. Added a shape key? Reimport and run it again: it creates `CR_Face_2` and never overwrites an existing rig. Set `EXCLUDE` at the top of the script to hide some morph targets, and `SHOW_SHAPES = True` if you want gizmos in the viewport.

## Eye blinks

![Eye blinks](docs/blink.gif)


1. Open the shot's Level Sequence and put the playhead where the blinks should start.
2. **Malachane Tools → Eye blinks**.
3. Enter the names of your **eyelid controls** (once; they are remembered during the session), adjust, **OK**.

| Setting | Default | Notes |
|---|---|---|
| Right / left eyelid control | `eyelid_R` / `eyelid_L` | Exact control names in your face Control Rig (float controls, 0 = open, 1 = closed) |
| Duration | 240 frames | |
| Min / max interval | 2 s / 5 s | A calm person blinks roughly every 2 to 6 s |
| Double blink chance | 0.15 | The second blink is slightly softer |
| Close / hold / open | 2 / 1 / 4 frames | The slow opening is what makes it natural |
| Amplitude | 1.0 | Lower it if the eyes are already squinting |
| Variant (seed) | 4 | Change it to get a different rhythm |

**Tip:** to move one blink, move its 4 keys in the layer. Place a blink just *before* a change of gaze or a head turn: that's what real eyes do.

## Moving hold (micro-movements + breathing)

![Moving hold settings](docs/moving_hold.jpg)


1. Open the shot's Level Sequence and put the playhead at the start of the hold.
2. Optionally, select some controls in the viewport. Otherwise the **upper body preset** is used: pelvis, spine, chest, neck, head, shoulders, arms, hands and fingers. Legs and feet are excluded so the feet never slide.
3. **Malachane Tools → Moving hold**, adjust, **OK**.

How the motion is built:
- smooth, slow noise, different for each control, so nothing moves in sync;
- a shared "whole body" part, so the body sways as one;
- fingers move a little more but more slowly, so they don't look floaty;
- breathing: the inhale is faster than the exhale, and the neck compensates to keep the head steady;
- fade in and fade out at both ends.

| Setting | Default | Notes |
|---|---|---|
| Rotation amplitude | 1.0° | 1 = subtle, 2 = visible, more = trembling |
| Position amplitude | 0.2 cm | |
| Speed | 0.4 osc/s | 0.3 = calm, 0.6 = lively, 1.5 = nervous |
| Whole-body share | 0.4 | 0 = independent controls, 1 = everything together |
| Finger / hand / pelvis multipliers | 1.2 / 0.3 / 0.4 | Wrists and pelvis amplify motion quickly: keep them low |
| Breathing amplitude | 1.2° | Negative if the chest moves the wrong way |
| Breaths per minute | 20 | Calm adult ~12-16, child ~20, after effort ~30 |
| Breathing axis | Roll | Depends on the rig: try Roll, then Pitch |
| Key every N frames | 3 | |

## Weathered master material

![Procedural dirt: clean vs. dusty tyre](docs/weathered.gif)

**Malachane Tools → Create weathered master material**. It builds `/Game/Materials/Weathered/M_Weathered` and three example instances: `MI_Weathered_Paint`, `MI_Weathered_Chrome`, `MI_Weathered_Rubber` (change `FOLDER` at the top of the script to put them elsewhere).

The **dirt** is computed in world space from the object's pivot: it rises from the ground, broken up by noise, darkens and roughens the surface, and flattens the normal map where it's dirty. Perfect for tyres, pots, table legs, anything that touches the ground.

| Group | Parameters |
|---|---|
| 1 - Base | `Color`, `Metallic`, `Roughness` |
| 2 - Dirt | `DirtColor`, `DirtHeight` (cm above the pivot), `DirtOffsetZ`, `DirtIntensity`, `DirtNoiseScale` |
| 3 - Textures | `T_Normal`, `T_Grunge`, `Tiling`, `GrungeIntensity` |
| 4 - Scratches | `T_Scratches`, `ScratchTiling`, `ScratchIntensity`, `UnderColor`, `UnderMetallic`, `UnderRoughness` |

All optional effects are neutral by default, so rebuilding the material never changes the look of your instances. If the material already exists, a backup copy (`M_Weathered_backup`…) is made before it is rebuilt.

## Glass material

**Malachane Tools → Create glass material**. It builds `/Game/Materials/Glass/M_Glass` (Default Lit, Translucent with Colored Transmittance when available, two-sided, index of refraction) and an example instance `MI_Glass_Jar`.

| Group | Parameters |
|---|---|
| 1 - Glass | `GlassTint`, `Specular` |
| 2 - Smudges | `T_Smudges` (fingerprint texture), `SmudgeTiling`, `CleanRoughness`, `SmudgeRoughness` |
| 3 - Opacity | `CleanOpacity`, `SmudgeOpacity`, `EdgeOpacity`, `FresnelExponent` |
| 4 - Refraction | `IOR` (1.33 = water, ~1.5 = glass) |

Assign a fingerprint / smudge texture to `T_Smudges` in the instance: smudges become rougher and slightly more opaque, and the edges stay more opaque thanks to the Fresnel, like real glass. Close the material's tab before running the script.

## Eye catchlight

**Malachane Tools → Create eye catchlight function**. It builds the material function `/Game/Materials/Eye/MF_Catchlight`.

A catchlight is the small highlight that makes a character's eyes look alive. This one is drawn procedurally, with no light and no texture: it is placed from the surface normal as seen by the camera, so it stays at the same spot in the eye whatever the viewing angle, and it remains visible even in the shade, without lighting the face.

In your cornea material, add `MF_Catchlight` and plug:
- **Emissive** into *Emissive Color* (add it to the existing emissive if there is one);
- **Mask** into *Opacity* if your cornea is transparent.

| Parameter | Default | Notes |
|---|---|---|
| `PositionX` / `PositionY` | -0.30 / 0.35 | -1 to 1. Y > 0 = up, X < 0 = left |
| `Size` | 0.12 | Highlight radius |
| `Stretch` | 1.3 | 1 = round, > 1 = wider than tall, like a window |
| `Softness` | 0.04 | Edge softness |
| `Intensity` / `Color` | 4.0 / warm white | |

**Tip:** keep the same position on both eyes, as if they reflected the same window.

## Troubleshooting

- **"The layer created by Python has no channels"**: in some versions Python can't create the additive layer. In Sequencer, right-click the Control Rig track, add a section/layer, set it to **Additive**, **select it**, and run the tool again: it writes into the selected layer.
- Materials: if a connection or a setting can't be made in your engine version, the Output Log says which one, so you can do it by hand.
- Face rig: if a link can't be made automatically, the Output Log (filter `CR_Face`) says exactly which one to make by hand; the sliders are always created.
- **"Eyelid controls not found"**: the Output Log lists the available channels. Copy the exact names into the settings.
- Control names are matched by keywords from the Unreal Mannequin naming (`spine`, `neck`, `hand`, `index`…). If your rig uses other names, select the controls in the viewport instead.

## License

[MIT](LICENSE): free to use, modify and share, including in commercial projects. A credit is appreciated.

Made by **Stéphane Malachane**, trainer and real-time 3D artist, Grenoble, France — [stephane-malachane.com](https://stephane-malachane.com)
