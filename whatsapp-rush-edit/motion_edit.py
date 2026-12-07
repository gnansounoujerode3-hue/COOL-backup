#!/usr/bin/env python3
"""
Montage motion du rush WhatsApp — version inspirée des références du dépôt
(`REFERENCE 6.mp4`, `reference 7/8/9/11.mp4`) :

  · sous-titres mot à mot, 1 ligne, mot-clé en ambre, apparition élastique ;
  · zooms lents alternés (push sur une phase, pull sur la suivante) ;
  · micro punch à chaque coupe pour marquer le rythme ;
  · numérotation « 01 / 02 » quand il annonce une erreur ou un conseil ;
  · étalonnage chaud, 1080x1920, son -14 LUFS.

Le texte affiché est celui réellement prononcé (transcription Whisper), corrigé à la
main là où le modèle a mal entendu. Rien d'autre n'est ajouté à l'image.

Usage : python3 motion_edit.py
Sortie : montage-motion-9x16.mp4
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import motion_design as md
import ref2_style as r2
import os

STYLE = os.environ.get("STYLE", "design")   # design | ref2

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "WhatsApp Video 2026-12-07 at 5.32.22 PM.mp4"
OUT = ROOT / ("montage-ref2-9x16.mp4" if STYLE == "ref2" else "montage-motion-design-9x16.mp4")
AUDIO_TMP = Path("/tmp/wb_motion_audio.wav")

FFMPEG = "/tmp/bin/ffmpeg" if Path("/tmp/bin/ffmpeg").exists() else "ffmpeg"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SRC_W, SRC_H = 360, 640
OUT_W, OUT_H = 1080, 1920
FPS = 25

# --- découpage (identique au montage propre) ------------------------------
SEGMENTS = [
    (0.00, 5.30),
    (5.96, 7.45),
    (8.36, 15.35),
    (16.14, 18.95),
    (19.80, 23.25),
    (24.32, 30.80),
]
OUT_STARTS = []
_acc = 0.0
for _s0, _s1 in SEGMENTS:
    OUT_STARTS.append(_acc)
    _acc += _s1 - _s0
TOTAL = _acc

# --- mot de mouvement par plan --------------------------------------------
# (zoom de départ, zoom d'arrivée) — alternance push / pull comme les références
CY_RATIO = 0.455

SHOT_ZOOM = [
    (1.00, 1.10),   # 1 · push lent
    (1.02, 1.16),   # 2 · push franc (relance)
    (1.13, 1.01),   # 3 · pull (dézoom)
    (1.00, 1.09),   # 4 · push
    (1.10, 1.02),   # 5 · pull
    (1.01, 1.12),   # 6 · push lent jusqu'à la fin
]
PUNCH = 0.035        # bonus de zoom au premier quart de seconde après une coupe
PUNCH_MS = 0.32

# --- texte réellement prononcé, corrigé à la main -------------------------
# (index du segment, index du mot dans la transcription) -> texte | None (mot masqué)
CORRECTIONS = {
    (0, 17): None,          # « A »   (le modèle entend « A » là où il dit « hein »)
    (0, 18): None,          # « ? »   (ponctuation seule)
    (2, 2): None,           # « thym, »  (bruit de transcription)
    (3, 2): None,           # « d »
    (3, 3): None,           # « 'amin, » (bruit de transcription)
}
# mots mis en ambre (le mot porteur du sens)
KEYWORDS = {
    "produit", "vend", "vendre", "clients", "internet", "erreur", "directement",
    "expliquer", "acheté", "conseil", "confiance", "problème", "résous",
    "avantages", "offre", "gagner", "facilement",
}

# sous-titre anglais incrusté par l'app source : (x, y, w, h, apparition)
BAKED = [
    (108, 566, 166, 62, 26.88),   # ligne basse « your offer »
    (110, 356, 166, 44, 27.18),   # ligne haute
]

# badges « 01 » / « 02 » : (temps de sortie, texte)
BADGES = [(6.79, "01"), (13.78, "02")]


@dataclass
class Word:
    text: str
    t0: float          # temps source
    t1: float
    keyword: bool = False


def load_words() -> list[Word]:
    data = json.loads(Path("/tmp/wb_transcript.json").read_text())
    words: list[Word] = []
    for si, seg in enumerate(data):
        for wi, w in enumerate(seg["words"]):
            raw = w["word"].strip()
            if (si, wi) in CORRECTIONS:
                raw = CORRECTIONS[(si, wi)]
            if not raw:
                continue
            text = raw
            # recoller les élisions : « d » + « 'être » -> « d'être »
            if text.startswith("'") and words:
                words[-1].text += text
                words[-1].t1 = w["t1"]
                continue
            clean = text.strip(".,!?;:").lower()
            words.append(Word(text, w["t0"], w["t1"], clean in KEYWORDS))
    return words


def to_out(t_src: float) -> float:
    for (s0, s1), o0 in zip(SEGMENTS, OUT_STARTS):
        if s0 <= t_src <= s1:
            return o0 + (t_src - s0)
    # hors segment : on borne au plus proche
    for (s0, s1), o0 in zip(SEGMENTS, OUT_STARTS):
        if t_src < s0:
            return o0
    return TOTAL


@dataclass
class Page:
    words: list[Word]
    t0: float          # sortie
    t1: float
    badge: str | None = None


def build_pages(words: list[Word]) -> list[Page]:
    """Pages de 3 mots / 16 caractères, coupées aussi à chaque fin de phrase."""
    pages: list[Page] = []
    cur: list[Word] = []
    for w in words:
        cand = cur + [w]
        gap = bool(cur) and (w.t0 - cur[-1].t1) > 0.55      # respiration = fin de phrase
        if gap and cur:
            pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))
            cur = []
            cand = [w]
        too_long = cur and (len(cand) > 3 or len(" ".join(x.text for x in cand)) > 16)
        # un mot qui commence une phrase ouvre une nouvelle page
        new_sentence = bool(cur) and not cur[-1].text.endswith((".", ",", "?")) and False
        if too_long:
            pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))
            cur = [w]
        else:
            cur = cand
        if w.text.endswith((".", "?", "!")):
            pages.append(Page(cur, to_out(cur[0].t0), to_out(w.t1)))
            cur = []
    if cur:
        pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))

    # calage : petite avance à l'apparition, tenue après le dernier mot
    for p in pages:
        p.t0 = max(0.0, p.t0 - 0.06)
        p.t1 = p.t1 + 0.26
    for a, b in zip(pages, pages[1:]):
        a.t1 = min(a.t1, b.t0 - 0.02)
    pages[-1].t1 = min(TOTAL, pages[-1].t1 + 0.10)

    # badges : uniquement la page qui démarre sur le temps donné
    for t_out, label in BADGES:
        best = min(pages, key=lambda q: abs(q.t0 - t_out))
        if abs(best.t0 - t_out) < 0.45:
            best.badge = label
    return pages


# --------------------------------------------------------------------------
# rendu
# --------------------------------------------------------------------------
def ease_out_cubic(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 3 * x * x - 2 * x * x * x


def ease_out_back(x: float, s: float = 1.24) -> float:
    x = min(1.0, max(0.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def shot_index(t_out: float) -> int:
    for i, ((s0, s1), o0) in enumerate(zip(SEGMENTS, OUT_STARTS)):
        if t_out < o0 + (s1 - s0):
            return i
    return len(SEGMENTS) - 1


def zoom_at(t_out: float) -> float:
    i = shot_index(t_out)
    (s0, s1), o0 = SEGMENTS[i], OUT_STARTS[i]
    span = s1 - s0
    p = min(1.0, max(0.0, (t_out - o0) / span))
    z0, z1 = SHOT_ZOOM[i]
    z = z0 + (z1 - z0) * ease_in_out(p)
    # punch d'entrée de plan
    local = t_out - o0
    if local < PUNCH_MS:
        z += PUNCH * (1 - ease_out_cubic(local / PUNCH_MS))
    return z


def make_grain(n: int = 6) -> list[np.ndarray]:
    rng = np.random.default_rng(11)
    return [rng.normal(0, 2.0, (OUT_H, OUT_W)).astype(np.float32) for _ in range(n)]


def grade(img: np.ndarray, grain: np.ndarray) -> np.ndarray:
    """Étalonnage chaud + contraste doux + grain fin (sur uint8)."""
    x = img.astype(np.float32) / 255.0
    x = np.clip((x - 0.5) * 1.07 + 0.5 + 0.004, 0, 1)
    lum = x @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    x = np.clip(lum[..., None] + (x - lum[..., None]) * 1.06, 0, 1)
    x[..., 0] *= 1.014
    x[..., 2] *= 0.988
    out = np.clip(x * 255.0 + grain[..., None], 0, 255)
    return out.astype(np.uint8)


FONT_CACHE: dict[int, ImageFont.FreeTypeFont] = {}


def font(size: int) -> ImageFont.FreeTypeFont:
    if size not in FONT_CACHE:
        FONT_CACHE[size] = ImageFont.truetype(FONT_PATH, size)
    return FONT_CACHE[size]


def draw_captions(frame: Image.Image, t_out: float, pages: list[Page]) -> Image.Image:
    """Sous-titre mot à mot sur une couche RGBA, puis composition."""
    if STYLE == "ref2":
        if r2.card_at(t_out):
            return frame
        for p in pages:
            if p.t0 - 0.02 <= t_out <= p.t1:
                return r2.draw_subtitle(frame, [w.text for w in p.words], t_out, p.t0, p.t1)
        return frame

    if md.is_card(t_out):
        return frame          # le carton porte le message, pas de doublon en bas
    page = None
    for p in pages:
        if p.t0 - 0.02 <= t_out <= p.t1:
            page = p
            break
    if page is None:
        return frame

    # taille qui tient sur une seule ligne
    size = 86
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    while size > 42:
        f = font(size)
        w = sum(probe.textlength(x.text, font=f) for x in page.words) + 30 * (len(page.words) - 1)
        if w <= 930:
            break
        size -= 4
    f = font(size)
    widths = [probe.textlength(w.text, font=f) for w in page.words]
    SPACE = 30
    total = sum(widths) + SPACE * (len(page.words) - 1)

    pad = 34
    layer = Image.new("RGBA", (int(total) + pad * 2, int(size * 1.75) + pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    baseline = int(size * 1.28) + pad // 2
    x = pad
    for w, wd in zip(page.words, widths):
        active = _active(page, w, t_out)
        color = (255, 194, 75, 255) if w.keyword else (255, 255, 255, 232 if not active else 255)
        # ombre + contour
        d.text((x + 2, baseline + 4), w.text, font=f, fill=(6, 8, 12, 150), anchor="ls")
        d.text((x, baseline), w.text, font=f, fill=(0, 0, 0, 235), anchor="ls",
               stroke_width=9, stroke_fill=(0, 0, 0, 235))
        d.text((x, baseline), w.text, font=f, fill=color, anchor="ls")
        x += wd + SPACE

    # entrée : montée + échelle élastique (0,16 s)
    age = t_out - page.t0
    k = ease_out_back(max(0.0, age) / 0.17) if age < 0.17 else 1.0
    rise = int((1 - ease_out_cubic(age / 0.20)) * 26) if 0 <= age < 0.20 else 0
    if age < 0.30 and abs(k - 1.0) > 0.01:
        nw, nh = max(1, int(layer.width * k)), max(1, int(layer.height * k))
        layer = layer.resize((nw, nh), Image.LANCZOS)

    px = int((OUT_W - layer.width) / 2)
    py = int(1332 - layer.height / 2 + rise)
    base = frame.convert("RGBA")
    base.alpha_composite(layer, (px, py))

    if page.badge:
        base = draw_badge(base, page, t_out)
    return base.convert("RGB")


def _active(page: Page, w: Word, t_out: float) -> bool:
    """Le mot est-il en train d'être prononcé ?"""
    t0 = to_out(w.t0)
    t1 = to_out(w.t1)
    return t0 - 0.02 <= t_out <= max(t1, t0 + 0.10)


def draw_badge(frame: Image.Image, page: Page, t_out: float) -> Image.Image:
    age = t_out - page.t0
    if age < 0 or age > 1.5:
        return frame
    k = max(0.05, ease_out_back(max(0.0, age) / 0.22)) if age < 0.22 else 1.0
    alpha = int(255 * min(1.0, (1.5 - age) / 0.45))
    layer = Image.new("RGBA", (200, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((18, 20), page.badge, font=font(max(8, int(62 * k))), anchor="ls",
           fill=(255, 194, 75, alpha), stroke_width=7,
           stroke_fill=(8, 10, 14, int(alpha * 0.9)))
    frame.alpha_composite(layer, (int(OUT_W / 2 - 46), 1132))
    return frame


def render_video(pages: list[Page]) -> None:
    """Décode chaque plan via ffmpeg, recadre au zoom exact, empile dans un tube ffmpeg.

    On décode plan par plan (au lieu de tout le rush d'un coup) : le décodeur ne
    dépasse jamais la fin du plan et le débit reste régulier.
    """
    TMP = Path("/tmp/wb_motion_frames.mp4")
    raw = subprocess.Popen(
        [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
         "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14",
         "-pix_fmt", "yuv420p", str(TMP)],
        stdin=subprocess.PIPE)

    grains = make_grain()
    done = 0
    for i, ((s0, s1), o0) in enumerate(zip(SEGMENTS, OUT_STARTS)):
        n_out = int(round((s1 - s0) * FPS))
        vf = []
        for bx, by, bw, bh, t_src in BAKED:
            rel = t_src - s0
            if rel < (s1 - s0):
                vf.append(f"delogo=x={bx}:y={by}:w={bw}:h={bh}:show=0:"
                          f"enable='gte(t,{max(0.0, rel):.2f})'")
        vf.append(f"fps={FPS}")
        decode = subprocess.Popen(
            [FFMPEG, "-v", "error", "-ss", f"{s0:.3f}", "-t", f"{s1 - s0:.3f}",
             "-i", str(SOURCE), "-vf", ",".join(vf), "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE)
        frame_bytes = SRC_W * SRC_H * 3
        for k in range(n_out):
            buf = decode.stdout.read(frame_bytes)
            if not buf or len(buf) < frame_bytes:
                break
            t_out = o0 + k / FPS
            img = np.frombuffer(buf, np.uint8).reshape(SRC_H, SRC_W, 3)

            z = zoom_at(t_out)
            cw, ch = SRC_W / z, SRC_H / z
            cx, cy = SRC_W / 2, SRC_H * CY_RATIO
            x0 = min(max(0.0, cx - cw / 2), SRC_W - cw)
            y0 = min(max(0.0, cy - ch / 2), SRC_H - ch)
            crop = Image.fromarray(img).crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
            big = crop.resize((OUT_W, OUT_H), Image.BILINEAR).filter(ImageFilterUnsharp())
            frame = Image.fromarray(grade(np.asarray(big), grains[done % len(grains)]))
            if STYLE == "ref2":
                frame = r2.composite_card(frame, t_out)
                frame = draw_captions(frame, t_out, pages)
            else:
                frame = draw_captions(frame, t_out, pages)
                frame, _ = md.apply(frame, t_out)
            raw.stdin.write(frame.tobytes())
            done += 1
        decode.stdout.close()
        decode.wait()
        print(f"  plan {i + 1}/{len(SEGMENTS)} · {done} images", flush=True)

    raw.stdin.close()
    raw.wait()
    if raw.returncode != 0:
        sys.exit("échec de l'encodage des images")

    # son + assemblage final
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(TMP), "-i", str(AUDIO_TMP),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-profile:v", "high", "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(OUT)], check=True)


def ImageFilterUnsharp():
    from PIL import ImageFilter
    return ImageFilter.UnsharpMask(radius=1.5, percent=55, threshold=2)


# --------------------------------------------------------------------------
# audio
# --------------------------------------------------------------------------
AUDIO_CHAIN = (
    "highpass=f=85,lowpass=f=12500,afftdn=nr=9:nf=-38:tn=1,"
    "equalizer=f=3200:t=q:w=1.2:g=1.8,"
    "equalizer=f=6800:t=q:w=1.4:g=-1.6,"
    "acompressor=threshold=-19dB:ratio=2.6:attack=8:release=180:makeup=1.2"
)


def build_audio() -> None:
    ins, labels = [], []
    parts = []
    for i, (s0, s1) in enumerate(SEGMENTS):
        parts.append(f"[0:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[a{i}]")
    parts.append("".join(labels) + f"concat=n={len(SEGMENTS)}:v=0:a=1[cat]")
    # mesure
    p = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(SOURCE),
                        "-filter_complex", ";".join(parts) + f";[cat]{AUDIO_CHAIN},"
                        "loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json[out]",
                        "-map", "[out]", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr.replace("\n", " "), re.S)
    if not m:
        sys.exit("mesure de loudness impossible")
    d = json.loads(m.group(0))
    print(f"  loudness mesuré : {d['input_i']} LUFS · crête {d['input_tp']} dBTP")
    ln = (f"loudnorm=I=-14:TP=-1.2:LRA=9:measured_I={d['input_i']}:"
          f"measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
          f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(SOURCE),
                    "-filter_complex", ";".join(parts) + f";[cat]{AUDIO_CHAIN},{ln}[out]",
                    "-map", "[out]", "-ar", "48000", "-ac", "2", str(AUDIO_TMP)], check=True)


def duration(path: Path) -> float:
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True)
    import re
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        raise RuntimeError("durée illisible")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main() -> None:
    global SOURCE_DURATION
    SOURCE_DURATION = duration(SOURCE)
    words = load_words()
    pages = build_pages(words)
    print(f"{len(words)} mots · {len(pages)} pages · {TOTAL:.2f} s de montage")
    print("passe audio")
    build_audio()
    print("rendu vidéo")
    render_video(pages)
    print(f"✓ {OUT.name} · {OUT.stat().st_size / 1e6:.2f} Mo")


if __name__ == "__main__":
    main()
