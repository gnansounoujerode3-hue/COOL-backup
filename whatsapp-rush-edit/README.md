# Montage du rush « WhatsApp Video 2026-12-07 at 5.32.22 PM »

Livrable : **`montage-propre-9x16.mp4`** — 26,71 s · 1080×1920 · 25 fps · 12,63 Mo · audio AAC 48 kHz.

Source : `../WhatsApp Video 2026-12-07 at 5.32.22 PM.mp4` (30,84 s · 360×640 · 25 fps · 1 Mb/s · voix FR).

## Ce qui a été fait

| Étape | Détail |
|---|---|
| Découpage | 6 phrases conservées, silences ramenés à 0,45 s → 30,84 s devient **26,68 s** |
| Sous-titre incrusté | le « your offer » anglais sérigraphié dans la source est retiré par `delogo` ciblé, uniquement quand il apparaît (26,90 s en bas, 27,20 s au milieu) |
| Étalonnage | contraste +7 %, courbe `medium_contrast`, chaleur légère sur les hautes lumières, saturation +5 % |
| Mise au format | 360×640 → **1080×1920** en lanczos (×3), accentuation 0,50, grain fin pour éviter l'aspect plastique |
| Son | coupe-bas 85 Hz, coupe-haut 12,5 kHz, dé-bruitage `afftdn`, +1,8 dB à 3,2 kHz (présence), −1,6 dB à 6,8 kHz (sifflantes), compression douce, **−14 LUFS / −1,4 dBTP** (deux passes loudnorm) |
| Ajouts | **aucun** : pas de titre, pas de carton, pas de logo, pas de musique, pas de sous-titres — la voix porte seule (ta règle « rien par-dessus la vidéo sauf demande ») |

## Découpage retenu

| # | Source | Montage | Phrase |
|---|---|---|---|
| 1 | 0,00 → 5,30 | 0,00 → 5,30 | « Tu as un produit à vendre, mais tu as du mal à trouver des clients sur Internet… » |
| 2 | 5,96 → 7,45 | 5,30 → 6,79 | « Écoute bien ceci. » |
| 3 | 8,36 → 15,35 | 6,79 → 13,78 | « Première erreur… sans expliquer pourquoi ton produit mérite d'être acheté. » |
| 4 | 16,14 → 18,95 | 13,78 → 16,59 | « Deuxième conseil… rassure tes clients. » |
| 5 | 19,80 → 23,25 | 16,59 → 20,04 | « Les gens achètent plus facilement quand ils ont confiance en toi. » |
| 6 | 24,32 → 30,96 | 20,04 → 26,68 | « Montre le problème que tu résous… ce que ton client va réellement gagner. » |

Chaque coupe tombe dans un silence : aucun mot n'est tronqué ni chevauché.

## Relancer / ajuster

```bash
python3 whatsapp-rush-edit/build_montage.py
```

Tout est paramétrable en tête de `build_montage.py` : `SEGMENTS` (le découpage), `BREATH`
(la respiration gardée), `BAKED_TEXT` (la zone du texte anglais). Le script mesure lui-même
le loudness avant de rendre, donc un nouveau découpage reste calibré à −14 LUFS.

## Limites connues

- La source est du 360×640 à 1 Mb/s : la montée en 1080×1920 est un agrandissement, pas un
  gain de détail. Pour du 1080p net, il faut filmer ou exporter en 1080×1920.
- Le bruit de fond urbain est atténué, pas supprimé (pas de modèle de séparation de sources ici).
- Le texte anglais n'apparaît qu'à la fin : le nettoyage ne touche que la fin du montage.

---

# Version motion — `montage-motion-9x16.mp4`

26,48 s · 1080×1920 · 25 fps · **19,47 Mo** · −14 LUFS / −1,4 dBTP

Inspirée des références du dépôt (`REFERENCE 6.mp4`, `reference 7/8/9/11.mp4`) : c'est la
même construction qu'elles — visage plein cadre, une ligne de sous-titre mot à mot dont le
mot-clé change de couleur, et un mouvement de caméra qui ne s'arrête jamais.

| Élément | Réglage |
|---|---|
| Sous-titres | 3 mots max, 16 caractères max, une seule ligne, bas de buste (y≈1332) |
| Couleur | mot-clé en **ambre** (`#FFC24B`), reste en blanc ; contour noir 9 px + ombre |
| Entrée | montée de 26 px + échelle élastique sur 0,17 s à chaque page |
| Synchronisation | le mot passe en ambre pendant qu'il est prononcé (timestamps Whisper) |
| Zooms | alternance **push / pull** d'un plan à l'autre : +10 %, +14 %→−13 %, +9 %, −8 %, +11 % |
| Punch | +3,5 % de zoom pendant 0,32 s à chaque coupe, pour marquer le rythme |
| Badges | « 01 » / « 02 » quand elle annonce l'erreur et le conseil, apparition élastique 1,5 s |
| Texte anglais | retiré par `delogo` dans le dernier plan (mêmes zones que le montage propre) |
| Image | 1080×1920 lanczos, accentuation 55 %, grain fin, chaleur légère |
| Son | identique au montage propre (−14 LUFS, −1,4 dBTP) |

Le texte affiché est la transcription réelle, corrigée à la main : les bruits de
transcription (« thym », « amin », le « A » final) sont retirés, « d » + « 'être » recollés
en « d'être ». **Rien d'autre n'est ajouté** : pas de musique, pas de carton, pas de titre.

```bash
python3 whatsapp-rush-edit/motion_edit.py
```

Pour changer le rythme : `SHOT_ZOOM` (le sens des zooms par plan), `PUNCH` (le punch de
coupe), `SPACE`/taille de police dans `draw_captions`, `KEYWORDS` (les mots en ambre).

---

# Version motion design — `montage-motion-design-9x16.mp4`

26,48 s · 1080×1920 · 25 fps · **18,58 Mo** · −14 LUFS / −1,4 dBTP

C'est la version précédente **plus une couche de motion design** dessinée à la volée
(Pillow, donc aucun asset à télécharger) :

| Élément | Quand | Détail |
|---|---|---|
| Carton **01** | 6,86 → 7,78 s | fond bleu nuit, anneau qui se trace, « 01 » qui surgit, croix qui se dessine, libellé ERREUR |
| Carton **02** | 13,86 → 14,78 s | même grammaire, coche tracée, libellé CONSEIL |
| Carton **liste** | 22,36 → 23,34 s | « TON OFFRE » + 3 lignes cochées qui glissent (problème / avantages / gain) |
| Carton **gain** | 24,86 → 25,88 s | barres qui montent, flèche tracée, « GAGNÉ » |
| Pictos | 8 passages | étiquette-prix, globe, onde, panier, point d'interrogation, bouclier, étoiles (sur « confiance ») |
| Entrées | chaque carton | montée de 90 px + fondu 0,16 s ; sortie symétrique |
| Fondus | chaque picto | scale élastique 0,22 s, léger flottement, fondu de sortie |

Règles respectées : **un seul point focal par écran** (méthodologie `MOTION-DESIGN.md`),
pas de sous-titre en bas quand un carton occupe l'écran (pas de doublon), aucun chiffre
inventé (le carton « gain » ne porte que « GAGNÉ »).

Réglages : `STICKERS` (minutage, type, position) et `CARDS` (minutage, type) en tête de
`motion_design.py`.

```bash
python3 whatsapp-rush-edit/motion_edit.py   # produit montage-motion-design-9x16.mp4
```

---

# Version « reference (2) » — `montage-ref2-9x16.mp4`

26,48 s · 1080×1920 · 25 fps · **20,28 Mo** · −14 LUFS / −1,4 dBTP

Reproduction du style de `reference (2).mp4` (repéré image par image), à la française.

## Sous-titres (sur les plans visage)

Trois couches empilées, exactement comme la référence :

1. **petite ligne** au-dessus, Inter Medium 40, blanc cassé avec un contour noir léger ;
2. **mot fort** en Inter ExtraBold ~108 px, blanc, posé sur un **carton rouge** (#C1121C)
   qui se déploie horizontalement (0,16 s) puis révèle le texte ;
3. **mot en script** en dessous, Dancing Script Bold 104 px, légèrement incliné ;

Le bloc entier est incliné de −1,2°, comme la référence, et son carton rouge est calé à
y = 1122 px (58 % de la hauteur) pour ne jamais passer devant la bouche.

## Cartons papier (plein cadre)

Fond papier blanc grainé + **quadrillage fin** qui apparaît en 0,30 s, transition en
**fondu croisé** (jamais de noir).

| Carton | Moment | Contenu |
|---|---|---|
| 01 | 6,80 → 7,80 s | « l'erreur n° » / **01** en relief rouge / « à ne pas faire » |
| 02 | 13,80 → 14,80 s | « le conseil n° » / **02** / « à appliquer tout de suite » |
| problème | 20,95 → 21,95 s | « montre » / **LE PROBLÈME** sur carton / « que tu résous » |
| avantages | 22,35 → 23,35 s | « puis » / **LES AVANTAGES** / « de ton offre » |
| gain | 25,30 → 26,42 s | « et enfin » / **LE GAIN** / « pour ton client » |

Le grand chiffre est un dégradé rouge à trois arrêts avec reflet et ombre, comme le « 10K »
de la référence ; les mots sur carton reprennent le principe du « $15,000 ».

## Polices

`fonts/` : Anton (chiffres géants), Inter Medium/Bold/ExtraBold (texte et cartons),
Dancing Script Bold (script). Récupérées depuis npm (`@expo-google-fonts/*`), donc
disponibles hors ligne et versionnées avec le projet.

```bash
STYLE=ref2 python3 whatsapp-rush-edit/motion_edit.py
```

---

# Rush 2 — `okok-motion-9x16.mp4`

26,46 s · 1080×1920 · 24 fps · **25,12 Mo** · −14 LUFS / −1,1 dBTP

Source : `okok.mp4` (30,55 s · 360×640 · 24 fps). Autre profil que le premier rush.

## Ce qui a été fait

| Étape | Détail |
|---|---|
| Transcription | Whisper small, français, horodatage par mot (9 phrases, 66 mots) |
| Découpage | silences ramenés à ~0,45 s → 30,55 s devient **26,46 s**, aucun mot coupé |
| Sous-titre incrusté | la bande rouge d'origine est **sortie du cadre** : recadrage 270×480 pris en haut de l'image, sans `delogo` (qui bavait) |
| Cadrage | 270×480 → 1080×1920, zoom lent alterné + punch de 3 % à chaque coupe |
| Étalonnage | contraste +6 %, grain fin, accentuation 62 % |

## Motion design synchronisé sur la voix

Chaque carton démarre **une image avant le mot qu'il illustre**, jamais avant, et s'efface
avant que la personne n'enchaîne sur l'idée suivante. Minutage relevé sur la transcription
(horodatage par mot) :

| Carton | Plage | Mot déclencheur | Contenu animé |
|---|---|---|---|
| hook | 0,12 → 2,95 s | « vendre » 0,78 · « internet » 1,32 | titre + « sur internet » + soulignement |
| 01 | 6,29 → 8,30 s | « Première chose » 6,35 | chiffre en relief, libellé « arrête de présenter » |
| strike | 8,50 → 9,62 s | « présenter » 8,55 | mot sur carton + trait qui le barre |
| arrow | 10,71 → 12,50 s | « problème » 10,77 · « résoudre » 12,01 | mot + flèche courbe |
| proof | 14,93 → 17,40 s | « preuves » 14,99 · « témoignages » 15,70 · « résultats » 16,78 | chaque preuve s'ajoute **au moment où elle est dite** |
| shield | 17,90 → 19,72 s | « confiance » 17,96 | bouclier qui se dessine + coche |
| calendar | 20,72 → 22,16 s | « régulier » 20,78 · « communication » 21,84 | grille de jours qui se remplit |
| outro | 24,90 → 26,38 s | « clientèle » 25,08 · « fidèle » 25,64 | titre + pastille « FIDÈLE » |

Vérifié image par image sur le rendu final : les cartons apparaissent à 6,4 / 8,6 / 10,8 /
15,0 / 18,0 / 20,8 / 25,0 s, soit exactement sur les mots correspondants.

> Correction apportée : la première version posait « RÉGULARITÉ » à 19,55 s alors que le mot
> n'arrive qu'à 20,78 s, et « PREUVES » à 12,65 s alors que le mot est à 14,99 s. Tout est
> maintenant piloté par la table `SYNC` en tête de `okok_edit.py`.

## Habillage

- **sous-titres** à trois couches (petite ligne / mot fort sur carton rouge / script penché),
  posés à y = 1480 pour ne jamais passer devant la bouche ;
- **balayage rouge diagonal** de 0,28 s sur chaque coupe de plan ;
- **étincelles** qui scintillent autour du visage sur les plans visage ;
- **barre de progression** rouge en bas de l'image ;
- son nettoyé (dé-bruitage, présence 3 kHz, compression) et normalisé à −14 LUFS.

```bash
python3 whatsapp-rush-edit/okok_edit.py
```
