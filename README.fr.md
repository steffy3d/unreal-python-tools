# Malachane Tools pour Unreal Engine — animation et matériaux

*[English version](README.md)*

De petits outils Python pour Unreal Engine 5, développés pendant la réalisation de mon court-métrage d'animation [*Une enfance*](https://stephane-malachane.com) : trois outils d'**animation** pour donner vie aux personnages dans le **Sequencer**, et trois générateurs de **matériaux**.

Les outils de clignements et de micro-mouvements posent leurs clés dans une **couche additive** du Control Rig : ton animation n'est jamais modifiée, la couche se déplace, s'allonge ou se supprime d'un bloc, et **Ctrl+Z** annule tout.

| Outil | Ce qu'il fait |
|---|---|
| **Rig du visage depuis les morph targets** (`face_rig_from_morphs.py`) | Transforme les morph targets d'un Skeletal Mesh (par exemple des shape keys Blender) en Control Rig du visage : un curseur 0-1 par expression, prêt à animer dans le Sequencer. |
| **Clignements des yeux** (`blink.py`) | Des clignements naturels à intervalles irréguliers, avec parfois un double clignement. Fermeture rapide, courte tenue, ouverture plus lente. |
| **Micro-mouvements** (`moving_hold.py`) | De tout petits mouvements lents du corps et la respiration, pour qu'un personnage immobile ne paraisse jamais figé. |
| **Matériau maître patiné** (`weathered_material.py`) | Construit `M_Weathered` : salissure procédurale qui monte du sol, rayures qui révèlent le métal, variation de roughness. |
| **Matériau verre** (`glass_material.py`) | Construit `M_Glass` : traces de doigts sur la roughness et l'opacité, bords Fresnel, réfraction IOR. |
| **Reflet des yeux** (`catchlight_function.py`) | Construit la material function `MF_Catchlight` : un reflet procédural dans l'œil qui reste en place quel que soit l'angle de vue. |

## Prérequis

- Unreal Engine 5 (développé sous UE 5.8)
- Plugin activé : **Python Editor Script Plugin** (tous les outils)
- Outils d'animation : plugins **Control Rig** et **Sequencer Scripting**, et un personnage animé avec un **Control Rig** dans une Level Sequence (le Control Rig modulaire convient très bien)

## Installation

1. Copie le dossier `Python` dans le dossier `Content` de ton projet, pour obtenir `<TonProjet>/Content/Python/init_unreal.py`.
2. Redémarre Unreal Engine.
3. Un menu **Malachane Tools** apparaît dans la barre de menus, avec une section *Animation* et une section *Materials*.

L'interface est en anglais par défaut. Pour la passer en français, mets `LANGUE = "fr"` en haut de `init_unreal.py`.

Tu peux aussi lancer un outil sans le menu, depuis l'**Output Log** (mode Cmd) :
```
py "C:/chemin/vers/Python/malachane_tools/animation/blink.py"
```

## Rig du visage depuis les morph targets

![Shape keys du visage dans Blender, pilotées par des courbes dans Unreal](docs/face_rig.jpg)

Sculpte tes expressions en **shape keys dans Blender**, exporte le personnage en FBX, importe-le dans Unreal en cochant **Import Morph Targets**, puis :

1. Sélectionne le **Skeletal Mesh** du personnage dans le Content Browser.
2. **Malachane Tools → Rig du visage depuis les morph targets**.
3. `CR_Face` est créé à côté du mesh, avec un **curseur (de 0 à 1)** par morph target, regroupés sous un null `Face`. Chaque curseur pilote la courbe du même nom (`Get Control Float → Set Curve Value`, enchaînés après *Forwards Solve*).
4. Dans le Sequencer, sur la piste du perso : **+ Control Rig → CR_Face** (en piste *Layered* si le corps a déjà son rig). Chaque expression devient une courbe à animer.

Les noms sont lus sur le mesh : aucune liste à tenir à jour. Tu as ajouté une shape key ? Réimporte et relance : le script crée `CR_Face_2` et n'écrase jamais un rig existant. Renseigne `EXCLUDE` en haut du script pour masquer certains morph targets, et `SHOW_SHAPES = True` si tu veux des gizmos dans le viewport.

## Clignements des yeux

![Clignements des yeux](docs/blink.gif)


1. Ouvre la séquence du plan et place la tête de lecture au début de la zone.
2. **Malachane Tools → Clignements des yeux**.
3. Saisis les noms de tes **contrôles de paupières** (une seule fois : ils sont mémorisés pendant la session), règle, puis **OK**.

| Réglage | Par défaut | Remarques |
|---|---|---|
| Contrôle paupière droite / gauche | `eyelid_R` / `eyelid_L` | Noms exacts des contrôles dans le Control Rig du visage (contrôles float, 0 = ouvert, 1 = fermé) |
| Durée | 240 images | |
| Intervalle mini / maxi | 2 s / 5 s | Une personne calme cligne toutes les 2 à 6 s environ |
| Chance de double clignement | 0,15 | Le second clignement est un peu moins appuyé |
| Fermeture / tenue / ouverture | 2 / 1 / 4 images | C'est l'ouverture lente qui rend le clignement naturel |
| Amplitude | 1,0 | À baisser si les yeux sont déjà plissés |
| Variante (graine) | 4 | Change-la pour obtenir un autre rythme |

**Astuce :** pour déplacer un clignement, bouge ses 4 clés dans la couche. Place un clignement juste *avant* un changement de regard ou un mouvement de tête : c'est ce que fait un vrai regard.

## Micro-mouvements (+ respiration)

![Réglages des micro-mouvements](docs/moving_hold.jpg)


1. Ouvre la séquence du plan et place la tête de lecture au début du passage immobile.
2. Si tu veux, sélectionne des contrôles dans le viewport. Sinon, le **préréglage haut du corps** est utilisé : bassin, colonne, poitrine, cou, tête, épaules, bras, mains et doigts. Les jambes et les pieds sont exclus pour que les pieds ne glissent jamais.
3. **Malachane Tools → Micro-mouvements**, règle, puis **OK**.

Comment le mouvement est construit :
- un bruit lisse et lent, différent pour chaque contrôle, pour que rien ne bouge en même temps ;
- une part « d'ensemble », pour que le corps se balance comme un tout ;
- les doigts bougent un peu plus, mais plus lentement, pour ne pas paraître « flottants » ;
- la respiration : l'inspiration est plus rapide que l'expiration, et le cou compense pour garder la tête stable ;
- un fondu d'entrée et de sortie aux deux extrémités.

| Réglage | Par défaut | Remarques |
|---|---|---|
| Amplitude rotation | 1,0° | 1 = subtil, 2 = visible, au-delà = tremblement |
| Amplitude position | 0,2 cm | |
| Vitesse | 0,4 osc/s | 0,3 = calme, 0,6 = vivant, 1,5 = nerveux |
| Part d'ensemble | 0,4 | 0 = contrôles indépendants, 1 = tout bouge ensemble |
| Multiplicateurs doigts / mains / bassin | 1,2 / 0,3 / 0,4 | Les poignets et le bassin amplifient vite le mouvement : garde-les faibles |
| Amplitude respiration | 1,2° | Négative si la poitrine part dans le mauvais sens |
| Respirations par minute | 20 | Adulte calme ~12-16, enfant ~20, après un effort ~30 |
| Axe de respiration | Roll | Dépend du rig : essaie Roll, puis Pitch |
| Clé toutes les N images | 3 | |

## Matériau maître patiné

![Salissure procédurale : pneu propre ou poussiéreux](docs/weathered.gif)

**Malachane Tools → Créer le matériau patiné**. Le script construit `/Game/Materials/Weathered/M_Weathered` et trois instances d'exemple : `MI_Weathered_Paint`, `MI_Weathered_Chrome`, `MI_Weathered_Rubber` (modifie `FOLDER` en haut du script pour les mettre ailleurs).

La **salissure** est calculée en coordonnées monde à partir du pivot de l'objet : elle monte du sol, irrégulière grâce à un bruit, assombrit et rend la surface plus mate, et aplatit la normal map là où c'est sale. Idéal pour les pneus, les pots, les pieds de table, tout ce qui touche le sol.

| Groupe | Paramètres |
|---|---|
| 1 - Base | `Color`, `Metallic`, `Roughness` |
| 2 - Dirt | `DirtColor`, `DirtHeight` (cm au-dessus du pivot), `DirtOffsetZ`, `DirtIntensity`, `DirtNoiseScale` |
| 3 - Textures | `T_Normal`, `T_Grunge`, `Tiling`, `GrungeIntensity` |
| 4 - Scratches | `T_Scratches`, `ScratchTiling`, `ScratchIntensity`, `UnderColor`, `UnderMetallic`, `UnderRoughness` |

Tous les effets optionnels sont neutres par défaut : reconstruire le matériau ne change jamais l'aspect de tes instances. Si le matériau existe déjà, une copie de sauvegarde (`M_Weathered_backup`…) est faite avant la reconstruction.

## Matériau verre

**Malachane Tools → Créer le matériau verre**. Le script construit `/Game/Materials/Glass/M_Glass` (Default Lit, Translucent avec Colored Transmittance si disponible, two-sided, réfraction par indice) et une instance d'exemple `MI_Glass_Jar`.

| Groupe | Paramètres |
|---|---|
| 1 - Glass | `GlassTint`, `Specular` |
| 2 - Smudges | `T_Smudges` (texture de traces de doigts), `SmudgeTiling`, `CleanRoughness`, `SmudgeRoughness` |
| 3 - Opacity | `CleanOpacity`, `SmudgeOpacity`, `EdgeOpacity`, `FresnelExponent` |
| 4 - Refraction | `IOR` (1,33 = eau, ~1,5 = verre) |

Assigne une texture de traces de doigts à `T_Smudges` dans l'instance : les traces deviennent plus mates et un peu plus opaques, et les bords restent plus opaques grâce au Fresnel, comme un vrai verre. Ferme l'onglet du matériau avant de lancer le script.

## Reflet des yeux (catchlight)

**Malachane Tools → Créer la fonction de reflet des yeux**. Le script construit la material function `/Game/Materials/Eye/MF_Catchlight`.

Le catchlight, c'est le petit point de lumière qui rend le regard vivant. Celui-ci est dessiné par calcul, sans lumière ni texture : il est placé à partir de la normale vue depuis la caméra, donc il reste au même endroit dans l'œil quel que soit l'angle de vue, et il reste visible même à l'ombre, sans éclairer le visage.

Dans le matériau de ta cornée, ajoute `MF_Catchlight` et branche :
- **Emissive** sur *Emissive Color* (en l'additionnant à l'emissive existant s'il y en a un) ;
- **Mask** sur *Opacity* si ta cornée est transparente.

| Paramètre | Par défaut | Remarques |
|---|---|---|
| `PositionX` / `PositionY` | -0,30 / 0,35 | De -1 à 1. Y > 0 = haut, X < 0 = gauche |
| `Size` | 0,12 | Rayon du reflet |
| `Stretch` | 1,3 | 1 = rond, > 1 = plus large que haut, comme une fenêtre |
| `Softness` | 0,04 | Douceur du bord |
| `Intensity` / `Color` | 4,0 / blanc chaud | |

**Astuce :** garde la même position sur les deux yeux, comme s'ils reflétaient la même fenêtre.

## En cas de problème

- **« La couche créée par Python n'a pas de canaux »** : selon les versions, Python ne peut pas créer la couche additive. Dans le Sequencer, fais un clic droit sur la piste du Control Rig, ajoute une section ou un calque, passe-le en **Additive**, **sélectionne-le**, puis relance l'outil : il écrira dans la couche sélectionnée.
- Matériaux : si une liaison ou un réglage n'est pas possible dans ta version du moteur, l'Output Log indique lequel, pour que tu le fasses à la main.
- Rig du visage : si un lien ne peut pas être fait automatiquement, l'Output Log (filtre `CR_Face`) indique exactement lequel faire à la main ; les curseurs, eux, sont toujours créés.
- **« Contrôles de paupières introuvables »** : l'Output Log affiche la liste des canaux disponibles. Recopie les noms exacts dans les réglages.
- Les contrôles sont reconnus par des mots-clés issus des noms du Mannequin d'Unreal (`spine`, `neck`, `hand`, `index`…). Si ton rig utilise d'autres noms, sélectionne plutôt les contrôles dans le viewport.

## Licence

[MIT](LICENSE) : libre d'utilisation, de modification et de partage, y compris dans des projets commerciaux. Une mention est appréciée.

Réalisé par **Stéphane Malachane**, formateur et artiste 3D temps réel à Grenoble — [stephane-malachane.com](https://stephane-malachane.com)
