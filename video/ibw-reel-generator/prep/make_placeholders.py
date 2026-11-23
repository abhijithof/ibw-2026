"""Top up every tier with numbered placeholder logos (2025 counts; 10 for bronze)."""
import io
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "generator"))
import engine  # noqa: E402

COUNTS = {"title": 2, "platinum": 5, "gold": 8, "silver": 18, "bronze": 10}


def placeholder(n):
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Jost.ttf"), 220)
    font.set_variation_by_axes([600])
    text = f"LOGO {n:02d}"
    l, t, r, b = font.getbbox(text)
    icon = 260
    W, H = icon + 70 + (r - l), max(icon, b - t)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y0 = (H - icon) // 2
    d.rounded_rectangle([0, y0, icon, y0 + icon], radius=60, fill=(255, 255, 255, 255))
    c = icon // 2
    d.polygon([(c, y0 + 55), (icon - 55, y0 + c), (c, y0 + icon - 55), (55, y0 + c)], fill=(0, 0, 0, 0))
    d.text((icon + 70 - l, (H - (b - t)) // 2 - t), text, font=font, fill=(255, 255, 255, 255))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def main():
    m = engine.load_manifest()
    k = 1 + sum(len(m["tiers"][t]) for t in engine.TIER_ORDER)
    for tier in engine.TIER_ORDER:
        for _ in range(COUNTS[tier] - len(m["tiers"][tier])):
            lg = engine.process_upload(placeholder(k), f"Placeholder {k:02d}.png")
            m["tiers"][tier].append(lg)
            k += 1
    engine.save_manifest(m)
    print("added", k - 1, "placeholders")


if __name__ == "__main__":
    main()
