# Three vertical sample frames of Jax, built only from cutouts of the creator's own character sheets.
# Run: python frames.py <parts_dir> <out_dir> <marker_font.ttf>
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

parts, out, font_path = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
W, H = 1080, 1920
PAPER, INK = (244, 234, 214), (30, 25, 20)


def fit_text(d, text, size, y, fill=INK):
    """Centred lines of marker lettering; returns the y below them."""
    font = ImageFont.truetype(font_path, size)
    for line in text.split("\n"):
        box = d.textbbox((0, 0), line, font=font)
        d.text(((W - (box[2] - box[0])) / 2, y), line, font=font, fill=fill)
        y += int(size * 1.22)
    return y


def frame(name, art, art_w, art_y, lines):
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    for text, size, y, fill in lines:
        fit_text(d, text, size, y, fill)
    a = Image.open(parts / f"{art}.png").convert("RGBA")
    a = a.crop(a.getbbox())
    a = a.resize((art_w, round(a.height * art_w / a.width)), Image.LANCZOS)
    im.paste(a, ((W - art_w) // 2, art_y), a)
    im.save(out / f"{name}.png")
    return im


RED = (200, 66, 60)
frames = [
    frame("frame_1", "shrug", 650, 480, [("WHAT IF", 150, 110, INK), ("you could read minds?", 74, 300, INK)]),
    frame("frame_2", "smug", 900, 620, [("DAY 1:", 120, 170, INK), ("easy money.", 96, 340, INK)]),
    frame("frame_3", "furious", 960, 700, [("DAY 2:", 120, 120, INK), ("you hear what your\nfriends really think\nof you.", 74, 280, RED)]),
]
sheet = Image.new("RGB", (W * 3 + 80, H + 40), (40, 40, 40))
for i, f in enumerate(frames):
    sheet.paste(f, (20 + i * (W + 20), 20))
sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save(out / "contact_sheet.jpg", quality=90)
