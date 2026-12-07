#!/usr/bin/env python3
"""
Montage propre du rush « WhatsApp Video 2026-12-07 at 5.32.22 PM.mp4 ».

Ce que fait ce script, dans l'ordre :
  1. coupe les temps morts entre les phrases (on garde une respiration) ;
  2. retire le sous-titre anglais incrusté « your offer » (delogo ciblé) ;
  3. étalonne (contraste doux, chaleur légère, saturation maîtrisée) ;
  4. remonte en 1080x1920 (lanczos + accentuation mesurée + grain fin) ;
  5. nettoie et normalise le son (highpass, dé-bruitage, compression, -14 LUFS).

Aucun texte, carton, logo ni musique n'est ajouté : le rush parle seul.

Le fichier de sortie est écrit à côté de ce script (montage-propre-9x16.mp4).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "WhatsApp Video 2026-12-07 at 5.32.22 PM.mp4"
OUT = ROOT / "montage-propre-9x16.mp4"

FFMPEG = "/tmp/bin/ffmpeg" if Path("/tmp/bin/ffmpeg").exists() else "ffmpeg"
FFPROBE = "/tmp/bin/ffprobe" if Path("/tmp/bin/ffprobe").exists() else "ffprobe"

# --------------------------------------------------------------------------
# 1. Découpage : on garde toutes les phrases, on raccourcit les silences.
#    (start, end, silence coupé juste après ce segment)
#    Mesures relevées sur la piste voix : les phrases commencent à 0.14,
#    5.96, 8.36, 16.14, 19.80, 24.32 et se terminent à 5.14, 7.30, 15.20,
#    18.92, 23.22, 30.66.
# --------------------------------------------------------------------------
BREATH = 0.45          # respiration gardée entre deux phrases (s)
TAIL = 0.30            # fin après le dernier mot
LEAD = 0.00            # le premier mot tombe à 0.14 s : rien à couper

SEGMENTS = [
    (0.00, 5.30),      # « Tu as un produit à vendre… sur Internet, hein ? »
    (5.96, 7.45),      # « Écoute bien ceci. »
    (8.36, 15.35),     # « Première erreur… mérite d'être acheté. »
    (16.14, 18.95),    # « Deuxième conseil… rassure tes clients. »
    (19.80, 23.25),    # « Les gens achètent plus facilement… »
    (24.32, 30.66 + TAIL),   # « Montre le problème que tu résous… »
]

# Sous-titre anglais incrusté par l'app source (coordonnées du 360x640).
# Il n'apparaît que sur la fin : 26.9 s pour la ligne basse, 27.2 s pour la ligne haute.
BAKED_TEXT = [
    (110, 568, 162, 60, 26.90),   # (x, y, w, h, apparition dans la source)
    (112, 358, 162, 42, 27.20),
]


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kw)


def duration(path: Path) -> float:
    """Durée du fichier. ffprobe peut manquer dans le bac à sable (le binaire
    imageio ne fournit que ffmpeg) : on retombe alors sur l'entête de ffmpeg."""
    if Path(FFPROBE).exists() and Path(FFPROBE).resolve() != Path(FFMPEG).resolve():
        p = run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
        return float(p.stdout.strip())
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True)  # code 1 normal : pas de sortie
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        raise RuntimeError(f"durée illisible pour {path}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def to_output_time(t_src: float) -> float:
    """Convertit un instant de la source en instant du montage."""
    out = 0.0
    for s0, s1 in SEGMENTS:
        if t_src <= s1:
            return out + max(0.0, t_src - s0)
        out += s1 - s0
    return out


def build_filter() -> tuple[str, str, float]:
    parts: list[str] = []
    concat_inputs = []
    for i, (s0, s1) in enumerate(SEGMENTS):
        parts.append(f"[0:v]trim=start={s0:.3f}:end={s1:.3f},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS[a{i}]")
        concat_inputs.append(f"[v{i}][a{i}]")
    n = len(SEGMENTS)
    parts.append("".join(concat_inputs) + f"concat=n={n}:v=1:a=1[cv][ca]")

    # --- image -----------------------------------------------------------
    chain = []
    for x, y, w, h, t_src in BAKED_TEXT:
        t_out = to_output_time(t_src)
        chain.append(f"delogo=x={x}:y={y}:w={w}:h={h}:show=0:enable='gte(t,{t_out:.2f})'")
    # étalonnage : contraste doux + courbe en S légère + chaleur
    chain += [
        "eq=contrast=1.07:brightness=0.008:saturation=1.05:gamma=1.01",
        "curves=preset=medium_contrast",
        "colorbalance=rs=0.018:gs=0.006:bs=-0.020:rh=0.010:bh=-0.012",
        # 360x640 -> 1080x1920 (3x, lanczos) puis accentuation discrète
        "scale=1080:1920:flags=lanczos",
        "unsharp=5:5:0.50:5:5:0.00",
        # grain fin : casse l'aspect « lissé par l'agrandissement »
        "noise=alls=3:allf=t+u",
        "format=yuv420p",
    ]
    parts.append("[cv]" + ",".join(chain) + "[vout]")

    # --- son -------------------------------------------------------------
    audio = [
        "highpass=f=85",
        "lowpass=f=12500",
        "afftdn=nr=9:nf=-38:tn=1",
        "equalizer=f=3200:t=q:w=1.2:g=1.8",     # présence
        "equalizer=f=6800:t=q:w=1.4:g=-1.6",    # dureté / sifflantes
        "acompressor=threshold=-19dB:ratio=2.6:attack=8:release=180:makeup=1.2",
    ]
    # loudnorm mesuré (deux passes) : renseigné par l'appelant
    if len(sys.argv) > 1 and sys.argv[1].startswith("loudnorm="):
        audio.append(sys.argv[1])
    else:
        audio.append("loudnorm=I=-14:TP=-1.2:LRA=9")
    parts.append("[ca]" + ",".join(audio) + "[aout]")

    return ";".join(parts), "[vout]", "[aout]"


def measure_loudness() -> str:
    """Passe 1 : mesure le loudness de la voix montée (sans réencodage vidéo)."""
    parts: list[str] = []
    concat_inputs = []
    for i, (s0, s1) in enumerate(SEGMENTS):
        parts.append(f"[0:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS[a{i}]")
        concat_inputs.append(f"[a{i}]")
    parts.append("".join(concat_inputs) + f"concat=n={len(SEGMENTS)}:v=0:a=1,"
                 "highpass=f=85,lowpass=f=12500,afftdn=nr=9:nf=-38:tn=1,"
                 "equalizer=f=3200:t=q:w=1.2:g=1.8,"
                 "equalizer=f=6800:t=q:w=1.4:g=-1.6,"
                 "acompressor=threshold=-19dB:ratio=2.6:attack=8:release=180:makeup=1.2,"
                 "loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json[out]")
    p = run([FFMPEG, "-hide_banner", "-nostats", "-i", str(SOURCE),
             "-filter_complex", ";".join(parts), "-map", "[out]", "-f", "null", "-"],
            capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr.replace("\n", " "), re.S)
    if not m:
        return "loudnorm=I=-14:TP=-1.2:LRA=9"
    d = json.loads(m.group(0))
    print(f"  mesure : I={d['input_i']} LUFS · TP={d['input_tp']} dBTP · "
          f"LRA={d['input_lra']} · seuil={d['input_thresh']}")
    return (f"loudnorm=I=-14:TP=-1.2:LRA=9:measured_I={d['input_i']}:"
            f"measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
            f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")


def main() -> None:
    if not SOURCE.exists():
        sys.exit(f"rush introuvable : {SOURCE}")
    print(f"source : {SOURCE.name} · {duration(SOURCE):.2f} s")
    print("passe 1 · mesure du loudness")
    ln = measure_loudness()

    sys.argv = [sys.argv[0], ln]
    fc, vmap, amap = build_filter()
    total = sum(s1 - s0 for s0, s1 in SEGMENTS)
    print(f"montage : {len(SEGMENTS)} plans · {total:.2f} s")

    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "warning", "-stats",
           "-i", str(SOURCE), "-filter_complex", fc,
           "-map", vmap, "-map", amap,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-profile:v", "high", "-level", "4.2",
           "-pix_fmt", "yuv420p", "-r", "25", "-g", "50",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart",
           str(OUT)]
    run(cmd)

    d = duration(OUT)
    size = OUT.stat().st_size
    print(f"\n✓ {OUT.name} · {d:.2f} s · {size / 1e6:.2f} Mo · 1080x1920")


if __name__ == "__main__":
    main()
