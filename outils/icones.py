#!/usr/bin/env python3
"""Génère toutes les icônes (web et Android) à partir de outils/logo-source.png.
Nécessite Pillow et numpy :  python3 outils/icones.py
Le logo source est un carré arrondi sur fond blanc : le blanc extérieur est retiré."""
from pathlib import Path
import numpy as np
from collections import deque
from PIL import Image, ImageFilter

RACINE = Path(__file__).resolve().parent.parent
src = Image.open(RACINE / "outils" / "logo-source.png").convert("RGB")
a = np.asarray(src).astype(int)

# 1. blanc extérieur : zone claire reliée aux bords de l'image
clair = a.min(axis=2) > 200
h, w = clair.shape
dehors = np.zeros_like(clair)
file = deque([(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)] + [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)] + [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)])
while file:
    y, x = file.popleft()
    if 0 <= y < h and 0 <= x < w and clair[y, x] and not dehors[y, x]:
        dehors[y, x] = True
        file.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
alpha = Image.fromarray(((~dehors) * 255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
rgba = src.copy(); rgba.putalpha(alpha)
x0, y0, x1, y1 = alpha.point(lambda v: 255 if v > 128 else 0).getbbox()
carre = rgba.crop((x0, y0, x1, y1)).resize((1024, 1024), Image.LANCZOS)   # carré arrondi, coins transparents

# 2. dégradé du fond : couleur par ligne, mesurée près du bord gauche du carré
c = np.asarray(carre.convert("RGB")).astype(int)
# bande étroite près du bord (hors bloc-notes), puis ajustement lisse par canal
bande = np.array([np.median(c[y, 25:45], axis=0) for y in range(1024)])
ys = np.arange(150, 874)
lignes = np.stack([np.polyval(np.polyfit(ys, bande[150:874, k], 2), np.arange(1024)) for k in range(3)], axis=1).clip(0, 255)

def fond(taille):
    g = np.repeat(np.array(Image.fromarray(lignes.astype("uint8")[:, None, :]).resize((1, taille), Image.BILINEAR)), taille, axis=1)
    return Image.fromarray(g.astype("uint8")).convert("RGBA")

def sur_fond(taille, echelle):
    im = fond(taille); t = int(taille * echelle)
    im.alpha_composite(carre.resize((t, t), Image.LANCZOS), ((taille - t) // 2, (taille - t) // 2)); return im

def premier_plan(taille, echelle):
    im = Image.new("RGBA", (taille, taille), (0, 0, 0, 0)); t = int(taille * echelle)
    im.alpha_composite(carre.resize((t, t), Image.LANCZOS), ((taille - t) // 2, (taille - t) // 2)); return im

ic = RACINE / "docs" / "icons"
carre.resize((192, 192), Image.LANCZOS).save(ic / "icone-192.png")
carre.resize((512, 512), Image.LANCZOS).save(ic / "icone-512.png")
sur_fond(512, 0.78).save(ic / "icone-maskable-512.png")
# iOS applique son propre arrondi : on coupe les coins transparents du logo (6,5 % de chaque côté)
m = int(1024 * 0.065)
plein = fond(1024); plein.alpha_composite(carre)
plein.crop((m, m, 1024 - m, 1024 - m)).convert("RGB").resize((180, 180), Image.LANCZOS).save(ic / "apple-touch-icon.png")

res = RACINE / "android" / "app" / "src" / "main" / "res"
for dpi, px in [("mdpi", 108), ("hdpi", 162), ("xhdpi", 216), ("xxhdpi", 324), ("xxxhdpi", 432)]:
    d = res / f"mipmap-{dpi}"; d.mkdir(parents=True, exist_ok=True)
    premier_plan(px, 0.66).save(d / "ic_launcher_foreground.png")
    fond(px).convert("RGB").save(d / "ic_launcher_background.png")
print("icônes générées")
