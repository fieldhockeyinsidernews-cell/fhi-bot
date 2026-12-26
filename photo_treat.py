"""FHI photo treatment: makes any photo look on-brand.

Usage:
  python photo_treat.py IN.jpg OUT.jpg [--style duo|wash] [--size ig|wide|story|keep] [--credit "Photo: Jane Smith"]

Styles
  duo   Navy and lime duotone. Shadows go navy, highlights go lime. Strong and graphic,
        great for covers and when the photo quality is mixed.
  wash  Natural colour, gently toned, with a navy fade at the bottom and a lime bar.
        Best for good-quality action shots where the real colours matter.

Sizes: ig = 1080x1350 (Instagram portrait), wide = 1200x630 (website feature),
story = 1080x1920, keep = original size. Crops from the centre.
The photographer credit is always added when --credit is given. Always credit photographers.
"""
import argparse, pathlib
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance

INK = (10, 15, 28)
NAVY = (17, 26, 46)
BALL = (212, 255, 63)
SIZES = {"ig": (1080, 1350), "wide": (1200, 630), "story": (1080, 1920)}
FONTS = pathlib.Path(__file__).resolve().parent / "fonts"


def _font(size):
    for name in ("inter-latin-700-normal.woff2", "inter-latin-800-normal.woff2", "inter-latin-600-normal.woff2"):
        p = FONTS / name
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                pass
    return ImageFont.load_default(size)


def fit(img, size):
    if size == "keep":
        return img
    return ImageOps.fit(img, SIZES[size], Image.LANCZOS, centering=(0.5, 0.45))


def duo(img, dark=NAVY, light=BALL):
    g = ImageOps.grayscale(img)
    g = ImageOps.autocontrast(g, cutoff=1)
    g = ImageEnhance.Contrast(g).enhance(1.1)
    return ImageOps.colorize(g, black=dark, white=light, mid=(70, 110, 120)).convert("RGB")


def wash(img):
    img = ImageEnhance.Color(img).enhance(0.85)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    w, h = img.size
    tint = Image.new("RGB", (w, h), NAVY)
    img = Image.blend(img, tint, 0.12)
    grad = Image.new("L", (1, 256))
    for y in range(256):
        t = max(0.0, (y / 255 - 0.45) / 0.55)
        grad.putpixel((0, y), int(225 * t ** 1.4))
    mask = grad.resize((w, h))
    img = Image.composite(Image.new("RGB", (w, h), INK), img, mask)
    d = ImageDraw.Draw(img)
    d.rectangle([0, h - max(6, h // 160), w, h], fill=BALL)
    return img


def add_credit(img, credit, on_duo):
    if not credit:
        return img
    w, h = img.size
    d = ImageDraw.Draw(img)
    f = _font(max(16, w // 54))
    tw = d.textlength(credit, font=f)
    pad = max(10, w // 90)
    x, y = w - tw - pad * 3, h - pad * 2 - f.size - max(6, h // 160)
    d.rounded_rectangle([x - pad, y - pad // 2, x + tw + pad, y + f.size + pad // 2 + 4], radius=pad, fill=INK)
    d.text((x, y), credit, font=f, fill=(255, 255, 255))
    return img


def treat(src, dst, style="duo", size="keep", credit=None):
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    img = fit(img, size)
    img = duo(img) if style == "duo" else wash(img)
    img = add_credit(img, credit, style == "duo")
    img.save(dst, quality=90)
    return dst


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--style", choices=["duo", "wash"], default="duo")
    ap.add_argument("--size", choices=["ig", "wide", "story", "keep"], default="keep")
    ap.add_argument("--credit")
    a = ap.parse_args()
    print(treat(a.src, a.dst, a.style, a.size, a.credit))
