#!/usr/bin/env python3
"""
Style « reference (2).mp4 » : sous-titres à trois couches + cartons papier.

Sous-titre (sur les plans visage)
    · une petite ligne fine gris clair (Inter Medium)
    · le mot fort en blanc extra-gras (Inter ExtraBold) posé sur un CARTON ROUGE
    · un mot en script italique (Dancing Script Bold), légèrement incliné
    Les trois couches entrent en cascade (montée + fondu), carton compris.

Carton (plein cadre)
    · fond papier blanc, quadrillage fin qui apparaît
    · petite ligne au-dessus, mot géant rouge en relief (Anton), petite ligne en dessous
    · variante « sur carton rouge » pour les mots-clés
    Entrée et sortie en FONDU CROISÉ avec l'image (pas de noir).

Aucune image externe : tout est dessiné. Les polices sont dans fonts/.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONTS = Path(__file__).resolve().parent / "fonts"

RED = (193, 18, 28)
RED_DARK = (120, 4, 12)
PAPER = (246, 245, 243)
INK = (28, 28, 30)
GREY = (214, 214, 216)


# --- polices ---------------------------------------------------------------
_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def f_inter(size: int, weight: str = "800") -> ImageFont.FreeTypeFont:
    path = {"500": "Inter_500Medium.ttf", "700": "Inter_700Bold.ttf",
            "800": "Inter_800ExtraBold.ttf"}[weight]
    return _font(path, size)


def f_anton(size: int) -> ImageFont.FreeTypeFont:
    return _font("Anton_400Regular.ttf", size)


def f_script(size: int) -> ImageFont.FreeTypeFont:
    return _font("DancingScript_700Bold.ttf", size)


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    key = (name, int(size))
    if key not in _CACHE:
        _CACHE[key] = ImageFont.truetype(str(FONTS / name), max(6, int(size)))
    return _CACHE[key]


# --- easing ----------------------------------------------------------------
def c01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def out_cubic(x: float) -> float:
    x = c01(x)
    return 1 - (1 - x) ** 3


def out_back(x: float, s: float = 1.3) -> float:
    x = c01(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


# ==========================================================================
# 1. SOUS-TITRES
# ==========================================================================
STOPWORDS = {"tu", "as", "un", "une", "des", "les", "le", "la", "de", "du",
             "à", "au", "aux", "et", "que", "qui", "ce", "cette", "ton", "ta",
             "tes", "en", "sur", "pour", "mais", "ils", "on", "il", "elle",
             "ne", "pas", "plus", "d", "'être", "se", "sa", "son", "leur"}


@dataclass
class Layer:
    text: str
    font: str        # "big" | "small" | "script"


def split_line(words: list[str], page_t0: float = 0.0, page_t1: float = 0.0) -> dict[str, str | None]:
    """Répartit les mots d'une page sur les trois couches, comme la référence."""
    clean = [w for w in words if w]
    if not clean:
        return {"small": None, "big": None, "script": None}
    if len(clean) == 1:
        return {"small": None, "big": clean[0], "script": None}
    # pages très courtes (1 à 2 mots) : le petit mot reste en script dessous
    if page_t1 - page_t0 < 0.62 and len(clean) == 2:
        return {"small": None, "big": clean[0], "script": clean[1]}

    KEY = {"erreur", "conseil", "produit", "clients", "internet", "vendre",
           "expliquer", "confiance", "problème", "offre", "gagner", "avantages",
           "directement", "acheté", "résous", "facilement", "réellement"}

    def weight(w: str) -> float:
        base = len(w.strip(".,!?;:"))
        low = w.lower().strip(".,!?;:'")
        if low in KEY:
            return base * 3.0
        return base * (0.55 if low in STOPWORDS else 1.0)

    idx = max(range(len(clean)), key=lambda i: weight(clean[i]))
    before = " ".join(clean[:idx]) or None
    after = " ".join(clean[idx + 1:]) or None
    return {"small": before, "big": clean[idx], "script": after}


def _text_w(d: ImageDraw.ImageDraw, txt: str, font: ImageFont.FreeTypeFont) -> float:
    return d.textlength(txt, font=font)


def subtitle_layer(page_words: list[str], t: float, t0: float, page_t1: float = 99.0):
    """Compose le bloc de sous-titre complet (RGBA) pour une page."""
    parts = split_line(page_words, t0, page_t1)
    big = parts["big"] or ""
    small = parts["small"]
    script = parts["script"]

    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    size_big = 108
    while size_big > 58 and _text_w(probe, big, f_inter(size_big)) > 890:
        size_big -= 4
    f_big = f_inter(size_big, "800")
    f_small = f_inter(40, "500")
    f_scr = f_script(104)

    pad_x, pad_y = 26, 14
    big_w = _text_w(probe, big, f_big)
    bar_w = big_w + pad_x * 2
    bar_h = size_big * 1.34 + pad_y * 2

    small_w = _text_w(probe, small, f_small) if small else 0
    scr_w = _text_w(probe, script, f_scr) if script else 0

    width = int(max(bar_w, small_w, scr_w) + 70)
    top_pad = 92 if small else 26
    bot_pad = 152 if script else 26
    height = int(top_pad + bar_h + bot_pad)
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    cx = width / 2
    bar_cy = top_pad + bar_h / 2

    # --- petite ligne au-dessus du carton
    if small:
        a = out_cubic((t - t0) / 0.14)
        small_layer = Image.new("RGBA", (width, 80), (0, 0, 0, 0))
        sd = ImageDraw.Draw(small_layer)
        sx = (width - small_w) / 2
        sy = 10 + (1 - a) * 12
        sd.text((sx, sy), small, font=f_small,
                fill=(242, 242, 244, int(255 * a)),
                stroke_width=3, stroke_fill=(0, 0, 0, int(110 * a)))
        layer.alpha_composite(small_layer, (0, int(bar_cy - bar_h / 2 - 86)))

    # --- carton rouge : balayage horizontal
    wipe = out_cubic((t - t0 - 0.03) / 0.16)
    if wipe > 0:
        bw = max(4, int(bar_w * wipe))
        bh = int(bar_h)
        bar = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bar)

        # masque avec un dégradé vertical discret
        grad = Image.new("L", (1, bh + 8))
        for yy in range(bh + 8):
            k = min(1.0, max(0.0, (yy - 4) / max(1, bh)))
            grad.putpixel((0, yy), 255 - int(26 * abs(k - 0.5) * 2))
        mask = grad.resize((bw + 8, bh + 8))
        red = Image.new("RGBA", bar.size, RED + (255,))
        red.putalpha(mask)
        bar = Image.alpha_composite(bar, red)

        shadow = Image.new("RGBA", bar.size, (0, 0, 0, 0))
        shadow.paste((0, 0, 0, 100), (0, 0), bar.split()[3])
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))

        bx = int(cx - bw / 2)
        by = int(bar_cy - bh / 2)
        layer.alpha_composite(shadow, (bx - 4 + 10, by - 4 + 16))
        layer.alpha_composite(bar, (bx - 4, by - 4))

        # texte du carton
        ta = out_cubic((t - t0 - 0.13) / 0.13)
        if ta > 0:
            tlayer = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            td = ImageDraw.Draw(tlayer)
            tx = (width - big_w) / 2
            ty = bar_cy + size_big * 0.36
            td.text((tx, ty), big, font=f_big, anchor="ls",
                    fill=(255, 255, 255, int(255 * ta)))
            layer.alpha_composite(tlayer)

    # --- mot en script sous le carton
    if script:
        a = out_cubic((t - t0 - 0.10) / 0.16)
        if a > 0:
            sl = Image.new("RGBA", (width, 168), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sl)
            sx = (width - scr_w) / 2
            sy = 68 + (1 - a) * 16
            # ombre douce puis texte blanc
            sh = Image.new("RGBA", sl.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((sx + 3, sy + 5), script, font=f_scr,
                                    fill=(0, 0, 0, int(190 * a)),
                                    stroke_width=6, stroke_fill=(0, 0, 0, int(190 * a)))
            sh = sh.filter(ImageFilter.GaussianBlur(6))
            sl.alpha_composite(sh)
            sd.text((sx, sy), script, font=f_scr, fill=(255, 255, 255, int(255 * a)),
                    stroke_width=2, stroke_fill=(0, 0, 0, int(150 * a)))
            layer.alpha_composite(sl, (0, int(bar_cy + bar_h / 2 + 4)))

    # --- légère rotation du bloc (comme la référence) ; on suit le centre du
    #     carton rouge pour que le bloc reste à la même hauteur d'une page à l'autre
    ang = -1.2
    rot = layer.rotate(ang, resample=Image.BICUBIC, expand=True)
    a = math.radians(-ang)          # PIL tourne dans le sens inverse
    ca, sa = math.cos(a), math.sin(a)
    px = width / 2                       # centre du carton dans la couche d'origine
    py = bar_cy
    nx = (px - width / 2) * ca - (py - layer.height / 2) * sa + rot.width / 2
    ny = (px - width / 2) * sa + (py - layer.height / 2) * ca + rot.height / 2
    return rot, ny


SUBTITLE_Y = 1122     # centre du carton rouge (0,585 de la hauteur)


def draw_subtitle(frame: Image.Image, page_words: list[str], t: float, t0: float,
                  page_t1: float = 99.0) -> Image.Image:
    layer, bar_cy = subtitle_layer(page_words, t, t0, page_t1)
    base = frame.convert("RGBA")
    x = int((W - layer.width) / 2)
    y = int(SUBTITLE_Y - bar_cy)
    base.alpha_composite(layer, (x, y))
    return base.convert("RGB")


# ==========================================================================
# 2. CARTONS PAPIER
# ==========================================================================
def paper_background(t: float, seed: int = 3) -> Image.Image:
    img = Image.new("RGB", (W, H), PAPER)
    # vignette douce
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.35, -H * 0.25, W * 1.35, H * 1.25], fill=70)
    vig = vig.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGB", (W, H), (214, 212, 208))
    img = Image.composite(img, dark, vig)
    # grain
    rng = np.random.default_rng(seed)
    arr = np.asarray(img).astype(np.int16)
    arr += rng.normal(0, 2.4, (H, W, 1)).astype(np.int16)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_grid(img: Image.Image, alpha: float) -> Image.Image:
    if alpha <= 0:
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = 54
    a = int(58 * alpha)
    x0 = (W % step) // 2
    # on ne dessine le quadrillage que sur la bande centrale, comme la référence
    top, bottom = int(H * 0.26), int(H * 0.70)
    for x in range(x0, W, step):
        d.line([(x, top), (x, bottom)], fill=(120, 120, 120, a), width=1)
    for y in range(top, bottom + step, step):
        d.line([(0, y), (W, y)], fill=(120, 120, 120, a), width=1)
    # repères aux intersections
    for x in range(x0, W, step * 2):
        for y in range(top, bottom, step * 2):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(90, 90, 90, min(255, a * 2)))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def _gradient_text(txt: str, font: ImageFont.FreeTypeFont, top: tuple, mid: tuple,
                   bottom: tuple) -> Image.Image:
    """Texte 3D : dégradé vertical + reflet, comme le « 10K » de la référence."""
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    b = probe.textbbox((0, 0), txt, font=font)
    pad = 24
    img = Image.new("RGBA", (b[2] - b[0] + pad * 2, b[3] - b[1] + pad * 2), (0, 0, 0, 0))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text((pad - b[0], pad - b[1]), txt, font=font, fill=255)

    grad = Image.new("RGB", (1, img.height))
    gd = ImageDraw.Draw(grad)
    for y in range(img.height):
        k = y / max(1, img.height - 1)
        if k < 0.45:
            q = k / 0.45
            c = tuple(int(top[i] + (mid[i] - top[i]) * q) for i in range(3))
        else:
            q = (k - 0.45) / 0.55
            c = tuple(int(mid[i] + (bottom[i] - mid[i]) * q) for i in range(3))
        gd.line([(0, y), (1, y)], fill=c)
    grad = grad.resize(img.size)
    img.paste(grad, (0, 0), mask)
    return img


def card_image(kind: str, t: float, local: float) -> Image.Image:
    """Construit un carton papier plein cadre."""
    img = paper_background(local)
    grid_a = out_cubic(local / 0.30)
    img = draw_grid(img, grid_a)

    d = ImageDraw.Draw(img)
    cy = H * 0.50

    if kind in ("01", "02"):
        above = "l'erreur n°" if kind == "01" else "le conseil n°"
        below = "à ne pas faire" if kind == "01" else "à appliquer tout de suite"
        big = kind
    elif kind == "offre":
        above, below, big = "montre", "en entier", "OFFRE"
    else:  # gain
        above, below, big = "ce que le client", "va vraiment", "GAGNER"

    a1 = out_cubic((local - 0.06) / 0.22)
    if a1 > 0:
        d.text((W / 2, cy - 230 + (1 - a1) * 18), above, font=f_inter(44, "500"),
               anchor="ms", fill=(30, 30, 32, int(255 * a1)))

    # mot géant en relief
    af = out_back((local - 0.02) / 0.34)
    size = int(300 * max(0.12, af))
    if size > 10:
        font = f_anton(size)
        txt = _gradient_text(big, font, (86, 2, 8), (214, 26, 34), (104, 3, 10))
        # ombre
        sh = Image.new("RGBA", txt.size, (0, 0, 0, 0))
        sh.paste((60, 20, 20, 110), (0, 0), txt.split()[3])
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        px = int(W / 2 - txt.width / 2)
        py = int(cy - txt.height / 2)
        img = img.convert("RGBA")
        img.alpha_composite(sh, (px + 10, py + 26))
        img.alpha_composite(txt, (px, py))
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)

    a2 = out_cubic((local - 0.16) / 0.22)
    if a2 > 0:
        d.text((W / 2, cy + 230 + (1 - a2) * 18), below, font=f_inter(44, "500"),
               anchor="ma", fill=(30, 30, 32, int(255 * a2)))
    return img


def card_bar_image(kind: str, t: float, local: float) -> Image.Image:
    """Carton papier avec un mot-clé posé sur un carton rouge."""
    img = paper_background(local + 5)
    img = draw_grid(img, out_cubic(local / 0.30))
    d = ImageDraw.Draw(img)

    if kind == "problème":
        above, big, script = "montre", "LE PROBLÈME", "que tu résous"
    elif kind == "avantages":
        above, big, script = "puis", "LES AVANTAGES", "de ton offre"
    elif kind == "gain":
        above, big, script = "et enfin", "LE GAIN", "pour ton client"
    else:
        above, big, script = "", "TON OFFRE", ""

    cy = H * 0.50
    size = 96
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while size > 54 and probe.textlength(big, font=f_inter(size, "800")) > 860:
        size -= 4
    fb = f_inter(size, "800")

    a1 = out_cubic((local - 0.04) / 0.20)
    if above and a1 > 0:
        d.text((W / 2, cy - 150 + (1 - a1) * 14), above, font=f_inter(44, "500"),
               anchor="ms", fill=(30, 30, 32, int(255 * a1)))

    wipe = out_cubic((local - 0.02) / 0.18)
    if wipe > 0:
        tw = probe.textlength(big, font=fb) + 52
        bh = size * 1.4
        bw = tw * wipe
        bar = Image.new("RGBA", (int(tw) + 10, int(bh) + 10), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bar)
        bd.rectangle([5, 5, 5 + bw, 5 + bh], fill=RED + (255,))
        shadow = Image.new("RGBA", bar.size, (0, 0, 0, 0))
        shadow.paste((0, 0, 0, 90), (0, 0), bar.split()[3])
        shadow = shadow.filter(ImageFilter.GaussianBlur(18))
        img = img.convert("RGBA")
        img.alpha_composite(shadow, (int(W / 2 - tw / 2) + 8, int(cy - bh / 2) + 18))
        img.alpha_composite(bar, (int(W / 2 - tw / 2) - 5, int(cy - bh / 2) - 5))
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)
        ta = out_cubic((local - 0.08) / 0.16)
        if ta > 0:
            d.text((W / 2, cy), big, font=fb, anchor="mm",
                   fill=(255, 255, 255, int(255 * ta)))

    a3 = out_cubic((local - 0.16) / 0.20)
    if script and a3 > 0:
        d.text((W / 2, cy + 120 + (1 - a3) * 18), script, font=f_script(82),
               anchor="ms", fill=(28, 28, 30, int(255 * a3)))
    return img


# ==========================================================================
# 3. MINUTAGE
# ==========================================================================
# cartons : (début, fin, type, dessin)
CARDS = [
    (6.80, 7.80, "01", "number"),        # « Première erreur »
    (13.80, 14.80, "02", "number"),      # « Deuxième conseil »
    (20.95, 21.95, "problème", "bar"),   # « le problème que tu résous »
    (22.35, 23.35, "avantages", "bar"),  # « les avantages de ton offre »
    (25.30, 26.42, "gain", "bar"),       # « ce que ton client va gagner »
]
CARD_FADE = 0.20


def card_at(t: float):
    for t0, t1, kind, mode in CARDS:
        if t0 <= t <= t1:
            return t0, t1, kind, mode
    return None


def card_frame(kind: str, mode: str, t: float, local: float) -> Image.Image:
    return card_image(kind, t, local) if mode == "number" else card_bar_image(kind, t, local)


def card_layer(t: float):
    """Renvoie (image, opacité) du carton au temps t, ou None."""
    hit = card_at(t)
    if not hit:
        return None
    t0, t1, kind, mode = hit
    local = t - t0
    enter = out_cubic(local / CARD_FADE)
    leave = 1 - out_cubic((t - (t1 - CARD_FADE)) / CARD_FADE)
    alpha = min(enter, max(0.0, leave))
    if alpha <= 0.003:
        return None
    return card_frame(kind, mode, t, local), alpha


def composite_card(film: Image.Image, t: float) -> Image.Image:
    """Fondu croisé entre l'image et le carton (pas de passage au noir)."""
    layer = card_layer(t)
    if layer is None:
        return film
    card, alpha = layer
    return Image.blend(film, card, alpha)
