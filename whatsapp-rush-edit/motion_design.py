#!/usr/bin/env python3
"""
Couche de motion design pour le montage du rush WhatsApp.

Deux familles d'éléments, inspirées des références du dépôt :

  · des CARTONS plein cadre (fond bleu nuit, formes qui se dessinent) aux moments
    où elle annonce une erreur, un conseil, une liste ou un résultat — c'est le
    procédé de `REFERENCE 6.mp4` et `reference 9.mp4` ;
  · des PICTOGRAMMES posés dans le ciel, à droite du visage, qui apparaissent
    sur le mot qu'ils illustrent puis s'effacent (tag, globe, onde, panier,
    bouclier, étoiles, pièce de puzzle, graphique).

Tout est dessiné à la volée avec Pillow : aucune image externe, donc rien à
télécharger et un rendu net à n'importe quelle taille.

Chaque élément a une entrée (scale + montée), une vie (léger flottement) et une
sortie (fondu + montée). Un seul élément à la fois : la méthodologie du dépôt
impose un point focal unique par écran.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
AMBER = (255, 194, 75)
WHITE = (248, 250, 252)
NAVY = (13, 21, 34)
NAVY_LIGHT = (24, 38, 58)
BLUE = (96, 132, 178)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# --- minutage (secondes du montage) ---------------------------------------
STICKERS = [
    (0.30, 1.80, "tag", 902, 350),        # « un produit à vendre »
    (3.25, 4.70, "globe", 902, 338),      # « des clients sur Internet »
    (5.45, 6.55, "wave", 902, 386),       # « Écoute bien ceci »
    (9.15, 10.30, "cart", 902, 362),      # « vouloir vendre directement »
    (10.55, 11.80, "question", 902, 354),  # « sans expliquer »
    (15.55, 16.55, "shield", 902, 352),   # « rassure tes clients »
    (18.55, 19.90, "stars", 902, 350),    # « confiance en toi »
    (20.35, 21.55, "puzzle", 830, 360),   # « le problème que tu résous »
]

# cartons plein cadre : (début, fin, type)
CARDS = [
    (6.86, 7.78, "01"),      # « Première erreur »
    (13.86, 14.78, "02"),    # « Deuxième conseil »
    (22.36, 23.34, "list"),  # « les avantages de ton offre »
    (24.86, 25.88, "chart"),  # « … ce que ton client va gagner »
]
FADE = 0.16  # entrée / sortie des cartons


# --- easing ----------------------------------------------------------------
def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def out_cubic(x: float) -> float:
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def out_back(x: float, s: float = 1.6) -> float:
    x = clamp01(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def in_out(x: float) -> float:
    x = clamp01(x)
    return 3 * x * x - 2 * x * x * x


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, max(8, int(size)))


# --- pictogrammes ----------------------------------------------------------
def _tag(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    """Étiquette de prix, légèrement oscillante."""
    a = math.radians(-18 + math.sin(t * 3.2) * 3)
    pts = [(-0.62, -0.34), (0.30, -0.34), (0.62, 0.0), (0.30, 0.34), (-0.62, 0.34)]
    rot = [(cx + (x * math.cos(a) - y * math.sin(a)) * s,
            cy + (x * math.sin(a) + y * math.cos(a)) * s) for x, y in pts]
    d.polygon(rot, fill=AMBER)
    # trou
    hx = cx + (-0.40 * math.cos(a) - 0 * math.sin(a)) * s
    hy = cy + (-0.40 * math.sin(a) + 0 * math.cos(a)) * s
    d.ellipse([hx - 0.085 * s, hy - 0.085 * s, hx + 0.085 * s, hy + 0.085 * s], fill=NAVY)
    # signe
    d.line([(cx - 0.02 * s, cy - 0.12 * s), (cx - 0.02 * s, cy + 0.12 * s)], fill=NAVY, width=int(s * 0.075))
    d.line([(cx + 0.30 * s, cy - 0.12 * s), (cx + 0.30 * s, cy + 0.12 * s)], fill=NAVY, width=int(s * 0.075))


def _globe(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    r = 0.52 * s
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=WHITE, width=int(s * 0.055))
    d.ellipse([cx - r, cy - r * 0.52, cx + r, cy + r * 0.52], outline=WHITE, width=int(s * 0.038))
    d.arc([cx - r * 0.42, cy - r, cx + r * 0.42, cy + r], 0, 360, fill=WHITE, width=int(s * 0.038))
    for k in range(3):
        ang = t * 2.2 + k * 2.1
        px = cx + math.cos(ang) * r * 0.86
        py = cy + math.sin(ang * 1.3) * r * 0.55
        rr = 0.055 * s
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=AMBER)


def _wave(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    for i in range(5):
        h = 0.18 + 0.34 * abs(math.sin(t * 6.5 + i * 0.85))
        x = cx + (i - 2) * 0.20 * s
        d.rounded_rectangle([x - 0.055 * s, cy - h * s, x + 0.055 * s, cy + h * s],
                            radius=int(0.055 * s), fill=AMBER if i % 2 == 0 else WHITE)


def _cart(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    # filet d'achat qui tombe dans le panier
    drop = (t * 0.9) % 1.0
    dy = cy - 0.62 * s + drop * 0.42 * s
    d.line([(cx + 0.12 * s, dy - 0.10 * s), (cx + 0.12 * s, dy)], fill=AMBER, width=int(s * 0.05))
    d.polygon([(cx + 0.06 * s, dy - 0.06 * s), (cx + 0.18 * s, dy - 0.06 * s),
               (cx + 0.12 * s, dy + 0.03 * s)], fill=AMBER)
    # panier
    d.line([(cx - 0.46 * s, cy - 0.20 * s), (cx - 0.30 * s, cy - 0.20 * s)],
           fill=WHITE, width=int(s * 0.055))
    d.polygon([(cx - 0.30 * s, cy - 0.20 * s), (cx + 0.42 * s, cy - 0.20 * s),
               (cx + 0.30 * s, cy + 0.18 * s), (cx - 0.22 * s, cy + 0.18 * s)],
              outline=WHITE, width=max(2, int(s * 0.05)))
    for wx in (-0.20, 0.26):
        d.ellipse([cx + wx * s - 0.055 * s, cy + 0.24 * s - 0.055 * s,
                   cx + wx * s + 0.055 * s, cy + 0.24 * s + 0.055 * s], fill=AMBER)


def _question(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    bob = math.sin(t * 4) * 0.02 * s
    d.rounded_rectangle([cx - 0.30 * s, cy - 0.36 * s + bob, cx + 0.30 * s, cy + 0.20 * s + bob],
                        radius=int(0.11 * s), fill=WHITE)
    d.polygon([(cx - 0.04 * s, cy + 0.18 * s + bob), (cx + 0.12 * s, cy + 0.18 * s + bob),
               (cx + 0.02 * s, cy + 0.38 * s + bob)], fill=WHITE)
    d.text((cx, cy - 0.06 * s + bob), "?", font=font(0.46 * s), fill=NAVY, anchor="mm")


def _shield(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    pts = [(-0.42, -0.46), (0.42, -0.46), (0.42, 0.06), (0.0, 0.48), (-0.42, 0.06)]
    poly = [(cx + x * s, cy + y * s) for x, y in pts]
    d.polygon(poly, outline=WHITE, width=max(2, int(s * 0.06)))
    # coche qui se dessine
    p = out_cubic((t % 1.6) / 0.55)
    if p > 0:
        pts2 = [(-0.20, 0.00), (-0.04, 0.17), (0.24, -0.16)]
        drawn = []
        seg1 = math.hypot(pts2[1][0] - pts2[0][0], pts2[1][1] - pts2[0][1])
        seg2 = math.hypot(pts2[2][0] - pts2[1][0], pts2[2][1] - pts2[1][1])
        total = seg1 + seg2
        target = p * total
        drawn.append(pts2[0])
        if target <= seg1:
            k = target / seg1
            drawn.append((pts2[0][0] + (pts2[1][0] - pts2[0][0]) * k,
                          pts2[0][1] + (pts2[1][1] - pts2[0][1]) * k))
        else:
            drawn.append(pts2[1])
            k = (target - seg1) / seg2
            drawn.append((pts2[1][0] + (pts2[2][0] - pts2[1][0]) * k,
                          pts2[1][1] + (pts2[2][1] - pts2[1][1]) * k))
        d.line([(cx + x * s, cy + y * s) for x, y in drawn], fill=AMBER,
               width=max(3, int(s * 0.075)), joint="curve")


def _stars(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    for i in range(5):
        filled = clamp01((t - 0.15 - i * 0.16) / 0.22)
        x = cx + (i - 2) * 0.21 * s
        r = 0.10 * s * max(0.001, out_back(filled))
        _star(d, x, cy, r, AMBER if filled > 0.05 else (70, 84, 104))


def _star(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color) -> None:
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    d.polygon(pts, fill=color)


def _puzzle(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    r = 0.40 * s
    d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=int(0.07 * s),
                        outline=WHITE, width=max(2, int(s * 0.055)))
    d.ellipse([cx + r - 0.13 * s, cy - 0.13 * s, cx + r + 0.13 * s, cy + 0.13 * s],
              fill=AMBER)
    # pièce qui vient s'emboîter
    p = out_back((t * 0.8) % 1.0)
    px = cx - 0.10 * s + (1 - p) * -0.55 * s
    d.rounded_rectangle([px - 0.16 * s, cy - 0.16 * s, px + 0.16 * s, cy + 0.16 * s],
                        radius=int(0.04 * s), fill=AMBER)


def _chart(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, t: float) -> None:
    base = cy + 0.42 * s
    for i, h in enumerate((0.22, 0.34, 0.48, 0.66)):
        g = out_cubic((t * 0.55 + i * 0.10) % 1.0)
        hh = h * s * g
        x = cx + (i - 1.5) * 0.22 * s
        d.rounded_rectangle([x - 0.075 * s, base - hh, x + 0.075 * s, base],
                            radius=int(0.035 * s), fill=AMBER if i == 3 else BLUE)
    # flèche
    p = out_cubic((t * 0.55) % 1.0)
    ax0, ay0 = cx - 0.34 * s, cy + 0.20 * s
    ax1, ay1 = cx + 0.30 * s, cy - 0.28 * s
    d.line([(ax0, ay0), (ax0 + (ax1 - ax0) * p, ay0 + (ay1 - ay0) * p)],
           fill=WHITE, width=max(3, int(s * 0.05)))
    if p > 0.9:
        d.polygon([(ax1, ay1), (ax1 - 0.16 * s, ay1 + 0.02 * s), (ax1 - 0.03 * s, ay1 + 0.15 * s)],
                  fill=WHITE)


ICONS = {"tag": _tag, "globe": _globe, "wave": _wave, "cart": _cart,
         "question": _question, "shield": _shield, "stars": _stars,
         "puzzle": _puzzle, "chart": _chart}


def _sticker_frame(kind: str, size: int, t: float, alpha: float) -> Image.Image:
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # pastille de fond
    d.ellipse([size * 0.02, size * 0.02, size * 0.98, size * 0.98],
              fill=(11, 18, 30, int(150 * alpha)))
    d.ellipse([size * 0.02, size * 0.02, size * 0.98, size * 0.98],
              outline=(255, 255, 255, int(34 * alpha)), width=max(1, size // 70))
    ICONS[kind](d, size / 2, size / 2, size * 0.62, t)
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
    return layer


def draw_stickers(frame: Image.Image, t: float) -> Image.Image:
    for t0, t1, kind, x, y in STICKERS:
        if not (t0 - 0.05 <= t <= t1 + 0.30):
            continue
        enter = out_back(clamp01((t - t0) / 0.22))
        exit_ = 1.0 - out_cubic(clamp01((t - (t1 - 0.02)) / 0.28))
        alpha = min(1.0, exit_)
        if alpha <= 0.01:
            continue
        bob = math.sin((t - t0) * 2.4) * 9
        size = int(176 * max(0.05, enter) * (0.94 + 0.06 * clamp01((t - t0) / 0.5)))
        if size < 8:
            continue
        layer = _sticker_frame(kind, size, t - t0, alpha)
        # ombre portée
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 90), (0, 0), layer.split()[3])
        sh = sh.filter(ImageFilter.GaussianBlur(12))
        px = int(x - size / 2)
        py = int(y - size / 2 + bob)
        base = frame.convert("RGBA")
        base.alpha_composite(sh, (px + 4, py + 10))
        base.alpha_composite(layer, (px, py))
        frame = base.convert("RGB")
    return frame


# --- cartons plein cadre ---------------------------------------------------
def _card_bg(t: float, local: float) -> Image.Image:
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    # halo qui respire
    glow = Image.new("RGB", (W, H), NAVY)
    gd = ImageDraw.Draw(glow)
    r = 520 + 40 * math.sin(local * 1.8)
    gd.ellipse([W / 2 - r, H * 0.44 - r, W / 2 + r, H * 0.44 + r], fill=NAVY_LIGHT)
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    img = Image.blend(img, glow, 0.9)
    d = ImageDraw.Draw(img)
    # trame de points discrète
    for gy in range(120, H, 84):
        for gx in range(90, W, 84):
            d.ellipse([gx, gy, gx + 3, gy + 3], fill=(38, 54, 78))
    return img


def _card_panel(img: Image.Image, local: float, dur: float) -> Image.Image:
    """Animation d'entrée / sortie du contenu (montée douce + apparition)."""
    return img


def _label(d: ImageDraw.ImageDraw, txt: str, cy: float, size: int, color, track: int = 10) -> None:
    """Texte en petites capitales espacées, centré."""
    f = font(size)
    widths = [d.textlength(ch, font=f) for ch in txt]
    total = sum(widths) + track * (len(txt) - 1)
    x = (W - total) / 2
    for ch, w in zip(txt, widths):
        d.text((x, cy), ch, font=f, fill=color, anchor="ls")
        x += w + track


def _draw_number_card(local: float, number: str, kind: str) -> Image.Image:
    img = _card_bg(0, local)
    d = ImageDraw.Draw(img)

    # anneau qui se trace
    p = out_cubic(local / 0.55)
    cx, cy, r = W / 2, H * 0.44, 330
    if p > 0.01:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * p,
              fill=(60, 84, 116), width=7)

    # chiffre
    pop = out_back(clamp01(local / 0.34))
    size = int(300 * max(0.05, pop))
    d.text((cx, cy - 30), number, font=font(size), fill=AMBER, anchor="mm")

    # icône : croix (erreur) ou coche (conseil)
    if local > 0.28:
        q = out_cubic((local - 0.28) / 0.30)
        icy = cy + 250
        if kind == "cross":
            L = 52 * q
            d.line([(cx - L, icy - L), (cx + L, icy + L)], fill=WHITE, width=14)
            d.line([(cx + L, icy - L), (cx - L, icy + L)], fill=WHITE, width=14)
        else:
            pts = [(-52, 0), (-14, 40), (54, -40)]
            seg1 = 56
            seg2 = 108
            target = q * (seg1 + seg2)
            drawn = [(cx + pts[0][0], icy + pts[0][1])]
            if target <= seg1:
                k = target / seg1
                drawn.append((cx + pts[0][0] + (pts[1][0] - pts[0][0]) * k,
                              icy + pts[0][1] + (pts[1][1] - pts[0][1]) * k))
            else:
                drawn.append((cx + pts[1][0], icy + pts[1][1]))
                k = (target - seg1) / seg2
                drawn.append((cx + pts[1][0] + (pts[2][0] - pts[1][0]) * k,
                              icy + pts[1][1] + (pts[2][1] - pts[1][1]) * k))
            d.line(drawn, fill=WHITE, width=16, joint="curve")

    # libellé
    if local > 0.42:
        a = clamp01((local - 0.42) / 0.25)
        col = tuple(int(c * a) for c in (150, 170, 196))
        _label(d, "ERREUR" if kind == "cross" else "CONSEIL", H * 0.68, 46, col)
    return img


def _draw_list_card(local: float) -> Image.Image:
    img = _card_bg(0, local)
    d = ImageDraw.Draw(img)
    _label(d, "TON OFFRE", H * 0.30, 44, (150, 170, 196))
    lines = ["Le problème résolu", "Les avantages", "Le gain client"]
    y0 = H * 0.38
    for i, txt in enumerate(lines):
        start = 0.14 + i * 0.13
        a = clamp01((local - start) / 0.26)
        if a <= 0:
            continue
        y = y0 + i * 132
        # case qui se dessine
        s = 46
        p = out_cubic(a)
        d.rounded_rectangle([150, y - s / 2, 150 + s, y + s / 2], radius=10,
                            outline=(70, 96, 130), width=4)
        if p > 0.5:
            d.line([(162, y + 2), (172, y + 13), (188, y - 12)], fill=AMBER, width=6,
                   joint="curve")
        # texte qui glisse depuis la droite
        v = int(232 * p + 96 * (1 - p))
        d.text((232 + (1 - p) * 40, y), txt, font=font(40), fill=(v, v, v + 6))
    return img


def _draw_chart_card(local: float) -> Image.Image:
    img = _card_bg(0, local)
    d = ImageDraw.Draw(img)
    _label(d, "LE GAIN", H * 0.30, 44, (150, 170, 196))
    base = H * 0.66
    for i, h in enumerate((0.16, 0.26, 0.38, 0.54, 0.70)):
        p = out_cubic(clamp01((local - 0.10 - i * 0.07) / 0.38))
        hh = H * 0.34 * h * p / 0.70
        x = W / 2 + (i - 2) * 108
        d.rounded_rectangle([x - 38, base - hh, x + 38, base], radius=16,
                            fill=AMBER if i == 4 else (58, 88, 126))
    # flèche montante
    p = out_cubic(clamp01((local - 0.35) / 0.40))
    if p > 0:
        x0, y0 = W / 2 - 258, H * 0.615
        x1, y1 = W / 2 + 258, H * 0.315
        x, y = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
        d.line([(x0, y0), (x, y)], fill=WHITE, width=8)
        if p > 0.92:
            d.polygon([(x1 + 32, y1 - 2), (x1 - 22, y1 - 2), (x1 + 4, y1 + 48)], fill=WHITE)
    # coche finale, sans chiffre inventé
    if local > 0.62:
        a = clamp01((local - 0.62) / 0.28)
        col = tuple(int(c * a) for c in AMBER)
        d.text((W / 2, H * 0.745), "GAGNÉ", font=font(84), fill=col, anchor="mm")
    return img


CARDS_DRAW = {
    "01": lambda local: _draw_number_card(local, "01", "cross"),
    "02": lambda local: _draw_number_card(local, "02", "check"),
    "list": _draw_list_card,
    "chart": _draw_chart_card,
}


def is_card(t: float) -> bool:
    return any(t0 <= t <= t1 for t0, t1, _ in CARDS)


def draw_card(frame: Image.Image, t: float) -> Image.Image:
    for t0, t1, kind in CARDS:
        if not (t0 <= t <= t1):
            continue
        local = t - t0
        card = CARDS_DRAW[kind](local)
        # transition : montée depuis le bas + fondu
        enter = out_cubic(clamp01(local / FADE))
        exit_ = 1.0 - in_out(clamp01((t - (t1 - FADE)) / FADE))
        alpha = min(enter, max(0.0, exit_))
        dy = int((1 - enter) * 90 - (1 - max(0.0, exit_)) * 60)
        layer = card.convert("RGBA")
        if alpha < 1:
            a = layer.getchannel("A").point(lambda v: int(v * alpha))
            layer.putalpha(a)
        base = frame.convert("RGBA")
        base.alpha_composite(layer, (0, dy))
        return base.convert("RGB")
    return frame


def apply(frame: Image.Image, t: float):
    """Applique carton puis pictogramme. Renvoie (image, carton_actif)."""
    card = is_card(t)
    if card:
        frame = draw_card(frame, t)
    else:
        frame = draw_stickers(frame, t)
    return frame, card
