#!/usr/bin/env python3
"""
Montage « beaucoup de motion design » de okok.mp4, calqué sur reference (2).mp4.

Recette de la référence, reprise intégralement :
  · sous-titres à trois couches (petite ligne / mot fort sur carton rouge / script penché) ;
  · cartons papier quadrillés, mot géant rouge en relief, fondu croisé ;
  · transitions franches, typographie qui entre en cascade.

Ajouts demandés (« beaucoup de motion design ») :
  · 9 cartons animés, un par idée, avec pictogrammes dessinés (coche, bulles,
    bouclier, calendrier, flèche, étincelles) ;
  · bandeau de progression rouge en bas ;
  · balayages rouges diagonaux entre les plans et les cartons ;
  · étincelles et flèches qui pointent la personne ;
  · zoom lent + punch à chaque coupe.

La bande de sous-titre incrustée dans le rush est supprimée par recadrage
(270x480 pris en haut de l'image, agrandi en 1080x1920).

Sortie : okok-motion-9x16.mp4
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import ref2_style as R

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "okok.mp4"
OUT = ROOT / "okok-motion-9x16.mp4"
AUDIO_TMP = Path("/tmp/okok_audio.wav")

FFMPEG = "/tmp/bin/ffmpeg" if Path("/tmp/bin/ffmpeg").exists() else "ffmpeg"
W, H = 1080, 1920
FPS = 24

# --- recadrage : on garde le haut de l'image, la bande rouge incrustée tombe hors champ
SRC_W, SRC_H = 360, 640
CROP_W, CROP_H = 270, 480
CROP_X, CROP_Y = 45, 0

# --- découpage : on raccourcit les silences sans toucher aux mots
SEGMENTS = [
    (0.00, 4.35),
    (4.80, 6.80),
    (7.74, 11.10),
    (11.88, 14.72),
    (15.16, 18.15),
    (18.30, 20.58),
    (21.24, 22.84),
    (23.32, 26.28),
    (26.30, 30.40),
]
OUT_STARTS = []
_acc = 0.0
for _a, _b in SEGMENTS:
    OUT_STARTS.append(_acc)
    _acc += _b - _a
TOTAL = _acc

CY_RATIO = 0.40
ZOOM = [(1.00, 1.07), (1.03, 1.10), (1.02, 1.09), (1.08, 1.01),
        (1.00, 1.08), (1.08, 1.02), (1.00, 1.07), (1.02, 1.09), (1.06, 1.00)]
PUNCH = 0.03
PUNCH_S = 0.28


def out_cubic(x):
    return R.out_cubic(x)


def in_out(x):
    x = R.c01(x)
    return 3 * x * x - 2 * x * x * x


def out_back(x, s=1.5):
    return R.out_back(x, s)


def to_out(t_src: float) -> float:
    for (a, b), o in zip(SEGMENTS, OUT_STARTS):
        if a <= t_src <= b:
            return o + (t_src - a)
    for (a, b), o in zip(SEGMENTS, OUT_STARTS):
        if t_src < a:
            return o
    return TOTAL


def shot_index(t_out: float) -> int:
    for i, ((a, b), o) in enumerate(zip(SEGMENTS, OUT_STARTS)):
        if t_out < o + (b - a):
            return i
    return len(SEGMENTS) - 1


def zoom_at(t_out: float) -> float:
    i = shot_index(t_out)
    (a, b), o = SEGMENTS[i], OUT_STARTS[i]
    z0, z1 = ZOOM[i]
    p = min(1.0, max(0.0, (t_out - o) / (b - a)))
    z = z0 + (z1 - z0) * in_out(p)
    local = t_out - o
    if local < PUNCH_S:
        z += PUNCH * (1 - out_cubic(local / PUNCH_S))
    return z


# ==========================================================================
# SOUS-TITRES (mêmes couches que reference (2))
# ==========================================================================
@dataclass
class Word:
    text: str
    t0: float
    t1: float


@dataclass
class Page:
    words: list[Word]
    t0: float
    t1: float


# élisions coupées par le modèle : « n » + « 'arrives », « qu » + « 'il »…
ELISION = {"n", "qu", "c", "d", "l", "s", "j", "m", "t", "C", "Qu", "N", "D", "L"}


def load_words() -> list[Word]:
    data = json.loads(Path("/tmp/okok_transcript.json").read_text())
    raw_words: list[Word] = []
    for seg in data:
        for w in seg["words"]:
            raw = w["word"].strip()
            if not raw or raw in ("?", ".", ",", "!"):
                continue
            raw_words.append(Word(raw, w["t0"], w["t1"]))

    # recollage des élisions : le mot seul puis l'apostrophe sur le suivant
    merged: list[Word] = []
    i = 0
    while i < len(raw_words):
        cur = raw_words[i]
        nxt = raw_words[i + 1] if i + 1 < len(raw_words) else None
        if nxt and cur.text.lower() in {e.lower() for e in ELISION} and nxt.text.startswith("'"):
            merged.append(Word(cur.text + nxt.text, cur.t0, nxt.t1))
            i += 2
            continue
        if cur.text.startswith("'") and merged:
            merged[-1].text += cur.text
            merged[-1].t1 = cur.t1
            i += 1
            continue
        merged.append(cur)
        i += 1
    return merged


def build_pages(words: list[Word]) -> list[Page]:
    pages: list[Page] = []
    cur: list[Word] = []
    for w in words:
        gap = bool(cur) and (w.t0 - cur[-1].t1) > 0.5
        if gap and cur:
            pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))
            cur = []
        cand = cur + [w]
        too_long = bool(cur) and (len(cand) > 4 or len(" ".join(x.text for x in cand)) > 24)
        if too_long:
            pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))
            cur = [w]
        else:
            cur = cand
        if w.text.endswith((".", ",", "!", "?")):
            pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))
            cur = []
    if cur:
        pages.append(Page(cur, to_out(cur[0].t0), to_out(cur[-1].t1)))
    for p in pages:
        p.t0 = max(0.0, p.t0 - 0.05)
        p.t1 += 0.26
    for a, b in zip(pages, pages[1:]):
        a.t1 = min(a.t1, b.t0 - 0.03)
    pages[-1].t1 = min(TOTAL, pages[-1].t1 + 0.1)
    return pages


# ==========================================================================
# CARTONS
# ==========================================================================
@dataclass
class Card:
    t0: float
    t1: float
    kind: str
    title: str = ""
    above: str = ""
    below: str = ""


# Chaque carton est calé sur l'horodatage réel du mot qu'il illustre.
# (mot déclencheur, occurrence, temps de sortie mesuré sur la transcription)
SYNC = {
    "vendre": 0.78,          # « Tu veux vendre… »
    "internet": 1.32,        # « …sur internet… »
    "erreur": 6.35,          # « Première chose » (début du 1er conseil)
    "présenter": 8.55,       # « …de simplement présenter ton produit »
    "problème": 10.77,       # « Montre plutôt le problème… »
    "résoudre": 12.01,       # « …qu'il permet de résoudre »
    "preuves": 14.99,        # « …avec des preuves »
    "témoignages": 15.70,    # « des témoignages… »
    "résultats": 16.78,      # « …et des résultats concrets »
    "confiance": 17.96,      # « La confiance fait vendre »
    "régulier": 20.78,       # « …soit régulier… »
    "communication": 21.84,  # « …dans ta communication »
    "clientèle": 25.08,      # « …une clientèle fidèle »
    "fidèle": 25.64,
}

# Chaque carton démarre UNE image avant le mot qu'il illustre (jamais avant).
CARDS = [
    Card(0.12, 2.95, "hook", "TU VEUX VENDRE ?", "sur internet", "pas de clients"),
    Card(SYNC["erreur"] - 0.06, 8.30, "number", "01", "première chose", "arrête de présenter"),
    Card(8.50, 9.62, "strike", "PRÉSENTER", "arrête de simplement", "montre autre chose"),
    Card(SYNC["problème"] - 0.06, 12.50, "arrow", "PROBLÈME",
         "montre plutôt le", "que ton produit résout"),
    Card(SYNC["preuves"] - 0.06, 17.40, "proof", "PREUVES",
         "rassure avec", "témoignages + résultats"),
    Card(SYNC["confiance"] - 0.06, 19.72, "shield", "CONFIANCE", "la", "fait vendre"),
    Card(SYNC["régulier"] - 0.06, 22.16, "calendar", "RÉGULARITÉ",
         "sois régulier dans", "ta communication"),
    Card(SYNC["clientèle"] - 0.18, TOTAL - 0.10, "outro", "CLIENTÈLE",
         "c'est comme ça que tu construis", "fidèle"),
]
CARD_FADE = 0.16


def card_at(t: float) -> Card | None:
    for c in CARDS:
        if c.t0 <= t <= c.t1:
            return c
    return None


def next_card(t: float) -> Card | None:
    for c in CARDS:
        if c.t0 > t:
            return c
    return None


def _paper(t: float, seed: int = 1) -> Image.Image:
    return R.paper_background(t, seed)


def _grid(img: Image.Image, a: float) -> Image.Image:
    return R.draw_grid(img, a)


def _sparkle(d: ImageDraw.ImageDraw, x, y, r, color, alpha=255):
    d.line([(x - r, y), (x + r, y)], fill=color + (alpha,), width=max(1, int(r * 0.34)))
    d.line([(x, y - r), (x, y + r)], fill=color + (alpha,), width=max(1, int(r * 0.34)))


def _sparkles(img: Image.Image, local: float, n=14, seed=5) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(seed)
    for i in range(n):
        cx = rng.uniform(120, W - 120)
        cy = rng.uniform(200, H - 500)
        ph = rng.uniform(0, 6.28)
        r = rng.uniform(6, 13)
        tw = (math.sin(local * 4.5 + ph) + 1) / 2
        a = int(200 * tw * out_cubic(local / 0.3))
        if a > 5:
            _sparkle(d, cx, cy, r * (0.6 + 0.6 * tw), (255, 255, 255), a)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def _word_bar(img: Image.Image, text: str, cy: float, size: int, local: float,
              appear: float = 0.0, color=(193, 18, 28)) -> Image.Image:
    """Mot posé sur un carton de couleur, déployé horizontalement."""
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    f = R.f_inter(size, "800")
    tw = probe.textlength(text, font=f) + 56
    th = size * 1.42
    p = out_cubic((local - appear) / 0.18)
    if p <= 0:
        return img
    bw = max(4, int(tw * p))
    bar = Image.new("RGBA", (bw + 10, int(th) + 10), (0, 0, 0, 0))
    ImageDraw.Draw(bar).rectangle([5, 5, 5 + bw, 5 + th], fill=color + (255,))
    sh = Image.new("RGBA", bar.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 95), (0, 0), bar.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    base = img.convert("RGBA")
    bx, by = int(W / 2 - tw / 2) - 5, int(cy - th / 2) - 5
    base.alpha_composite(sh, (bx + 8, by + 16))
    base.alpha_composite(bar, (bx, by))
    img = base.convert("RGB")
    ta = out_cubic((local - appear) / 0.12)
    if ta > 0:
        d = ImageDraw.Draw(img)
        tx = (W - probe.textlength(text, font=f)) / 2
        d.text((tx, cy), text, font=f, fill=(255, 255, 255, int(255 * ta)), anchor="lm")
    return img


def _label(img, text, cy, size=42, color=(40, 40, 44), a=1.0, track=12):
    """Petites capitales espacées, centrées."""
    if a <= 0:
        return img
    d = ImageDraw.Draw(img)
    f = R.f_inter(size, "500")
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = (W - total) / 2
    col = tuple(int(c * a) for c in color)
    for ch, w in zip(text, widths):
        d.text((x, cy), ch, font=f, fill=col, anchor="ls")
        x += w + track
    return img


def card_frame(card: Card, local: float) -> Image.Image:
    img = _paper(local, seed=hash(card.kind) % 97)
    img = _grid(img, out_cubic(local / 0.28))
    cy = H * 0.50

    if card.kind == "hook":
        # titre sur « vendre » (0,78), mention sur « internet » (1,32)
        img = _label(img, "VENDRE EN LIGNE", H * 0.30, 40, (60, 60, 64),
                     out_cubic((local - 0.62) / 0.20))
        img = _word_bar(img, card.title, H * 0.42, 92, local, SYNC["vendre"] - card.t0)
        a = out_cubic((local - (SYNC["internet"] - card.t0)) / 0.20)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2, H * 0.57), "sur internet", font=R.f_inter(46, "500"),
                   anchor="mm", fill=(40, 40, 44, int(255 * a)))
        # soulignement rouge qui pousse sous le titre
        p = out_cubic((local - (SYNC["internet"] - card.t0)) / 0.5)
        if p > 0:
            d = ImageDraw.Draw(img)
            probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            tw = probe.textlength(card.title, font=R.f_inter(92, "800"))
            half = tw / 2 + 28
            d.rounded_rectangle([W / 2 - half * p, H * 0.42 + 74, W / 2 + half * p, H * 0.42 + 84],
                                radius=5, fill=(193, 18, 28))
        img = _sparkles(img, local, n=8, seed=3)

    elif card.kind == "number":
        img = _label(img, card.above.upper(), H * 0.31, 40, (60, 60, 64),
                     out_cubic((local - 0.04) / 0.2))
        p = out_back((local - 0.02) / 0.3)
        if p > 0.05:
            txt = R._gradient_text(card.title, R.f_anton(int(300 * p)),
                                   (86, 2, 8), (214, 26, 34), (104, 3, 10))
            sh = Image.new("RGBA", txt.size, (0, 0, 0, 0))
            sh.paste((60, 20, 20, 110), (0, 0), txt.split()[3])
            sh = sh.filter(ImageFilter.GaussianBlur(20))
            img = img.convert("RGBA")
            img.alpha_composite(sh, (int(W / 2 - txt.width / 2) + 10, int(cy - txt.height / 2) + 24))
            img.alpha_composite(txt, (int(W / 2 - txt.width / 2), int(cy - txt.height / 2)))
            img = img.convert("RGB")
        a = out_cubic((local - 0.18) / 0.2)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2, H * 0.70), card.below, font=R.f_inter(44, "500"),
                   anchor="mm", fill=(40, 40, 44, int(255 * a)))

    elif card.kind == "strike":
        img = _label(img, card.above.upper(), H * 0.36, 38, (70, 70, 74),
                     out_cubic((local - 0.02) / 0.2))
        img = _word_bar(img, card.title, H * 0.47, 104, local,
                        SYNC["présenter"] - card.t0)
        # trait rouge qui barre le mot
        p = out_cubic((local - 0.30) / 0.22)
        if p > 0:
            d = ImageDraw.Draw(img)
            probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            tw = probe.textlength(card.title, font=R.f_inter(104, "800"))
            x0, x1 = W / 2 - tw / 2 - 10, W / 2 + tw / 2 + 10
            xm = x0 + (x1 - x0) * p
            d.line([(x0, H * 0.47), (xm, H * 0.47)], fill=(20, 20, 22), width=12)
        a = out_cubic((local - 0.42) / 0.2)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2, H * 0.61), card.below, font=R.f_inter(44, "500"),
                   anchor="mm", fill=(40, 40, 44, int(255 * a)))

    elif card.kind == "arrow":
        img = _label(img, "PLUTÔT", H * 0.30, 40, (60, 60, 64),
                     out_cubic((local - 0.02) / 0.2))
        img = _word_bar(img, card.title, H * 0.44, 100, local,
                        SYNC["problème"] - card.t0)
        # flèche courbe qui descend vers le bas
        p = out_cubic((local - 0.26) / 0.34)
        if p > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            pts = []
            for i in range(41):
                k = i / 40
                if k > p:
                    break
                x = W / 2 + 330 - 40 * math.sin(k * math.pi)
                y = H * 0.50 + k * H * 0.22
                pts.append((x, y))
            if len(pts) > 1:
                d.line(pts, fill=(193, 18, 28, 235), width=12, joint="curve")
                if p > 0.95:
                    x, y = pts[-1]
                    d.polygon([(x - 26, y - 8), (x + 26, y - 8), (x, y + 34)],
                              fill=(193, 18, 28, 235))
            img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        a = out_cubic((local - 0.34) / 0.2)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2 - 40, H * 0.62), card.below, font=R.f_inter(42, "500"),
                   anchor="mm", fill=(40, 40, 44, int(255 * a)))

    elif card.kind == "proof":
        # titre sur « preuves » (14,99), puis les preuves citées une par une
        img = _label(img, "CE QUI RASSURÉ", H * 0.27, 38, (60, 60, 64),
                     out_cubic((local - 0.03) / 0.2))
        img = _word_bar(img, card.title, H * 0.37, 96, local, SYNC["preuves"] - card.t0)

        items = [
            ("témoignages", SYNC["témoignages"], "bubble"),
            ("résultats concrets", SYNC["résultats"], "check"),
        ]
        y = H * 0.53
        for i, (txt, t_word, kind) in enumerate(items):
            a = out_cubic((local - (t_word - card.t0)) / 0.22)
            if a <= 0:
                continue
            yy = y + i * 190
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            bx = 150
            p2 = out_back(a)
            if kind == "check":
                d.rounded_rectangle([bx, yy - 34, bx + 68 * p2, yy + 34], radius=14,
                                    outline=(193, 18, 28, int(255 * a)), width=6)
                if a > 0.6:
                    d.line([(bx + 14, yy), (bx + 30, yy + 16), (bx + 56, yy - 18)],
                           fill=(193, 18, 28, 255), width=8, joint="curve")
            else:
                bw = int(92 * p2)
                d.rounded_rectangle([bx, yy - 40, bx + bw, yy + 40], radius=20,
                                    fill=(255, 255, 255, int(245 * a)))
                d.polygon([(bx + 16, yy + 40), (bx + 44, yy + 40), (bx + 24, yy + 62)],
                          fill=(255, 255, 255, int(245 * a)))
                for k in range(3):
                    rr = 6 + 2 * math.sin(local * 6 + k)
                    d.ellipse([bx + 24 + k * 20 - rr, yy - rr,
                               bx + 24 + k * 20 + rr, yy + rr],
                              fill=(193, 18, 28, int(220 * a)))
            d.text((bx + 118, yy), txt, font=R.f_inter(44, "700"),
                   fill=(35, 35, 38, int(255 * a)), anchor="lm")
            img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        img = _sparkles(img, max(0.0, local - 0.9), n=8, seed=4)

    elif card.kind == "shield":
        img = _label(img, "LE DÉCLENCHEUR", H * 0.28, 38, (60, 60, 64),
                     out_cubic((local - 0.02) / 0.2))
        # bouclier dessiné au centre
        p = out_cubic((local - 0.10) / 0.34)
        if p > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            cx, cyy, s = W / 2, H * 0.42, 260
            pts = [(-0.42, -0.46), (0.42, -0.46), (0.42, 0.06), (0.0, 0.48), (-0.42, 0.06)]
            poly = [(cx + x * s, cyy + y * s) for x, y in pts]
            d.line(poly + [poly[0]], fill=(193, 18, 28, int(255 * min(1, p * 2))), width=14,
                   joint="curve")
            if p > 0.55:
                q = out_cubic((p - 0.55) / 0.45)
                d.line([(cx - 70, cyy - 6), (cx - 10, cyy + 58), (cx + 92 * q, cyy - 60 * q)],
                       fill=(193, 18, 28, 255), width=16, joint="curve")
            img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        img = _word_bar(img, card.title, H * 0.63, 84, local, 0.06)
        a = out_cubic((local - 0.40) / 0.2)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2, H * 0.74), card.below, font=R.f_inter(42, "500"),
                   anchor="mm", fill=(40, 40, 44, int(255 * a)))

    elif card.kind == "calendar":
        img = _label(img, "TOUS LES JOURS", H * 0.28, 38, (60, 60, 64),
                     out_cubic((local - 0.02) / 0.2))
        img = _word_bar(img, card.title, H * 0.38, 88, local, 0.05)
        # grille de jours qui se remplit
        cols, rows = 7, 3
        cell = 92
        x0 = (W - cols * cell) / 2 + 12
        y0 = H * 0.53
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for i in range(cols * rows):
            k = i / (cols * rows - 1)
            a = out_cubic((local - 0.22 - k * 0.5) / 0.12)
            if a <= 0:
                continue
            r, c = divmod(i, cols)
            cx = x0 + c * cell
            cyy = y0 + r * cell
            d.rounded_rectangle([cx, cyy, cx + cell - 18, cyy + cell - 18], radius=16,
                                fill=(193, 18, 28, int(240 * a)) if a > 0.6 else
                                     (255, 255, 255, 240))
            d.rounded_rectangle([cx, cyy, cx + cell - 18, cyy + cell - 18], radius=16,
                                outline=(193, 18, 28, 220), width=3)
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        a = out_cubic((local - 0.72) / 0.2)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2, H * 0.85), "la régularité construit la confiance",
                   font=R.f_inter(40, "500"), anchor="mm",
                   fill=(40, 40, 44, int(255 * a)))

    elif card.kind == "outro":
        img = _label(img, "AU FINAL", H * 0.27, 38, (60, 60, 64),
                     out_cubic((local - 0.02) / 0.2))
        p = out_back((local - 0.05) / 0.3)
        if p > 0.05:
            txt = R._gradient_text(card.title, R.f_anton(int(190 * p)),
                                   (86, 2, 8), (214, 26, 34), (104, 3, 10))
            img = img.convert("RGBA")
            img.alpha_composite(txt, (int(W / 2 - txt.width / 2), int(H * 0.36 - txt.height / 2)))
            img = img.convert("RGB")
        a = out_cubic((local - 0.22) / 0.24)
        if a > 0:
            d = ImageDraw.Draw(img)
            d.text((W / 2, H * 0.50), card.above, font=R.f_inter(44, "500"),
                   anchor="mm", fill=(60, 60, 64, int(255 * a)))
        p2 = out_back((local - 0.34) / 0.26)
        if p2 > 0.05:
            img = _word_bar(img, card.below.upper(), H * 0.605, 96, local,
                            SYNC["fidèle"] - card.t0)
        # cœurs / étincelles
        img = _sparkles(img, max(0.0, local - 0.4), n=16, seed=9)
    return img


def card_layer(t: float):
    c = card_at(t)
    if not c:
        return None
    local = t - c.t0
    enter = out_cubic(local / CARD_FADE)
    leave = 1 - out_cubic((t - (c.t1 - CARD_FADE)) / CARD_FADE)
    alpha = min(enter, max(0.0, leave))
    if alpha <= 0.004:
        return None
    return card_frame(c, local), alpha


# ==========================================================================
# HABILLAGE DES PLANS VISAGE
# ==========================================================================
def sparkles_on_frame(frame: Image.Image, t: float, seed: int) -> Image.Image:
    """Étincelles discrètes autour du visage, par intermittence."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(seed)
    for i in range(10):
        cx = rng.uniform(80, W - 80)
        cy = rng.uniform(160, H * 0.62)
        ph = rng.uniform(0, 6.28)
        speed = rng.uniform(2.0, 4.0)
        tw = (math.sin(t * speed + ph) + 1) / 2
        if tw < 0.55:
            continue
        r = rng.uniform(4, 10) * tw
        a = int(210 * (tw - 0.55) / 0.45)
        _sparkle(d, cx, cy, r, (255, 255, 255), a)
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")


def progress_bar(frame: Image.Image, t: float) -> Image.Image:
    d = ImageDraw.Draw(frame)
    w = int(W * min(1.0, t / TOTAL))
    d.rectangle([0, H - 14, W, H], fill=(20, 20, 22))
    d.rectangle([0, H - 14, w, H], fill=(193, 18, 28))
    return frame


def wipe_layer(t: float, starts: list[float]) -> tuple[float, float] | None:
    """Balayage rouge diagonal : renvoie (progression, sens) au temps t."""
    for s in starts:
        if s - 0.14 <= t <= s + 0.14:
            k = (t - (s - 0.14)) / 0.28
            return k, 1
    return None


def draw_wipe(frame: Image.Image, k: float) -> Image.Image:
    """Bande rouge diagonale qui traverse l'écran."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    span = W + H * 0.55
    edge = -0.25 * span + k * 1.5 * span
    band = 260
    d.polygon([(edge, 0), (edge + band, 0), (edge + band - H * 0.55, H), (edge - H * 0.55, H)],
              fill=(193, 18, 28, 235))
    d.polygon([(edge + band, 0), (edge + band + 26, 0),
               (edge + band + 26 - H * 0.55, H), (edge + band - H * 0.55, H)],
              fill=(255, 255, 255, 90))
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")


# ==========================================================================
# RENDU
# ==========================================================================
def duration(path: Path) -> float:
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True)
    import re
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def build_audio() -> None:
    parts, labels = [], []
    for i, (a, b) in enumerate(SEGMENTS):
        parts.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[a{i}]")
    parts.append("".join(labels) + f"concat=n={len(SEGMENTS)}:v=0:a=1[cat]")
    chain = ("highpass=f=90,lowpass=f=12500,afftdn=nr=8:nf=-36:tn=1,"
             "equalizer=f=3000:t=q:w=1.2:g=1.6,"
             "acompressor=threshold=-19dB:ratio=2.5:attack=8:release=180:makeup=1.2")
    p = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(SOURCE),
                        "-filter_complex", ";".join(parts) + f";[cat]{chain},"
                        "loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json[out]",
                        "-map", "[out]", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr.replace("\n", " "), re.S)
    d = json.loads(m.group(0))
    print("  loudness :", d["input_i"], "LUFS")
    ln = (f"loudnorm=I=-14:TP=-1.2:LRA=9:measured_I={d['input_i']}:"
          f"measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
          f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(SOURCE),
                    "-filter_complex", ";".join(parts) + f";[cat]{chain},{ln}[out]",
                    "-map", "[out]", "-ar", "48000", "-ac", "2", str(AUDIO_TMP)], check=True)


def render(pages: list[Page]) -> None:
    tmp = Path("/tmp/okok_frames.mp4")
    raw = subprocess.Popen(
        [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14",
         "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)

    grains = R.__dict__.get("_grains")
    rng = np.random.default_rng(21)
    grain = [rng.normal(0, 2.0, (H, W)).astype(np.float32) for _ in range(5)]
    done = 0
    wipes = [o for o in OUT_STARTS[1:]]

    for i, ((a, b), o) in enumerate(zip(SEGMENTS, OUT_STARTS)):
        n_out = int(round((b - a) * FPS))
        dec = subprocess.Popen(
            [FFMPEG, "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}",
             "-i", str(SOURCE), "-vf", f"fps={FPS}", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        fb = SRC_W * SRC_H * 3
        for k in range(n_out):
            buf = dec.stdout.read(fb)
            if not buf or len(buf) < fb:
                break
            t_out = o + k / FPS
            img = np.frombuffer(buf, np.uint8).reshape(SRC_H, SRC_W, 3)

            z = zoom_at(t_out)
            cw, ch = CROP_W / z, CROP_H / z
            # le zoom part du haut : le menton reste dans le cadre
            cx = CROP_X + CROP_W / 2
            cy = CROP_Y + ch / 2
            x0 = min(max(float(CROP_X), cx - cw / 2), CROP_X + CROP_W - cw)
            y0 = min(max(float(CROP_Y), cy - ch / 2), CROP_Y + CROP_H - ch)
            crop = Image.fromarray(img).crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
            big = crop.resize((W, H), Image.BILINEAR).filter(
                ImageFilter.UnsharpMask(radius=1.6, percent=62, threshold=2))

            arr = np.asarray(big).astype(np.float32)
            arr = np.clip((arr / 255.0 - 0.5) * 1.06 + 0.5, 0, 1) * 255
            arr = np.clip(arr + grain[done % len(grain)][..., None], 0, 255).astype(np.uint8)
            frame = Image.fromarray(arr)
            hsv_boost = Image.fromarray(arr).convert("HSV")
            frame = Image.fromarray(arr)

            # cartons plein cadre
            layer = card_layer(t_out)
            if layer:
                card, alpha = layer
                frame = Image.blend(frame, card, alpha)
            else:
                frame = sparkles_on_frame(frame, t_out, seed=1 if i % 2 == 0 else 7)
                # sous-titres
                page = None
                for p in pages:
                    if p.t0 - 0.02 <= t_out <= p.t1:
                        page = p
                        break
                if page:
                    layer2, bar_cy = R.subtitle_layer(
                        [w.text for w in page.words], t_out, page.t0, page.t1)
                    base = frame.convert("RGBA")
                    base.alpha_composite(layer2, (int((W - layer2.width) / 2),
                                                  int(1480 - bar_cy)))
                    frame = base.convert("RGB")

            # balayage diagonal sur les coupes
            w = wipe_layer(t_out, wipes)
            if w:
                frame = draw_wipe(frame, w[0])

            frame = progress_bar(frame, t_out)
            raw.stdin.write(frame.tobytes())
            done += 1
        dec.stdout.close()
        dec.wait()
        print(f"  plan {i + 1}/{len(SEGMENTS)} · {done} images", flush=True)

    raw.stdin.close()
    raw.wait()
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(tmp), "-i", str(AUDIO_TMP),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-profile:v", "high", "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    str(OUT)], check=True)


def main() -> None:
    print(f"source : {SOURCE.name} · {duration(SOURCE):.2f} s")
    words = load_words()
    pages = build_pages(words)
    print(f"{len(words)} mots · {len(pages)} pages · montage {TOTAL:.2f} s")
    print(f"{len(CARDS)} cartons")
    print("passe audio")
    build_audio()
    print("rendu")
    render(pages)
    print(f"✓ {OUT.name} · {OUT.stat().st_size / 1e6:.2f} Mo")


if __name__ == "__main__":
    main()
