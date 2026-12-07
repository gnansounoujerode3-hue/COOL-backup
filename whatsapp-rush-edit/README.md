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
