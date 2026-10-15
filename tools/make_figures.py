"""Cut the paper's figures out of annogram.pdf for the site. Run from the repo root:  python3 tools/make_figures.py

Needs pdftoppm (poppler) and Pillow. Writes images/<name>.webp (at most 2000 px wide).
Boxes are in PDF points (72 per inch) on a 612 x 792 page; white margins are trimmed afterwards.
"""
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
DPI = 600
# name: (page, x0, y0, x1, y1) in points
BOXES = {
    "fig1-recreated": (1, 163, 143.5, 335.5, 232.5),
}

# vertical extent of each stage panel in Figure 4, as fractions of its height (also used by the page)
FIG4_STAGES = [(0.0, 0.186), (0.205, 0.39), (0.414, 0.599), (0.621, 0.805), (0.834, 1.0)]

def trim(im, pad=6):
    bg = Image.new(im.mode, im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 18 else 0)
    box = diff.getbbox()
    if not box:
        return im
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))

def fit(im, max_w):
    if im.width <= max_w:
        return im
    return im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)

out = ROOT / "images"
out.mkdir(exist_ok=True)
sizes = {}
with tempfile.TemporaryDirectory() as tmp:
    pages = {}
    for page in sorted({b[0] for b in BOXES.values()}):
        stem = Path(tmp) / f"p{page}"
        subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(page), "-l", str(page), "-singlefile", "-png",
                        str(ROOT / "annogram.pdf"), str(stem)], check=True)
        pages[page] = Image.open(f"{stem}.png").convert("RGB")
    s = DPI / 72
    for name, (page, x0, y0, x1, y1) in BOXES.items():
        im = trim(pages[page].crop((round(x0 * s), round(y0 * s), round(x1 * s), round(y1 * s))))
        im = fit(im, 2000)
        im.save(out / f"{name}.webp", "WEBP", quality=90, method=6)
        sizes[name] = [im.width, im.height]
        if name == "fig4":
            # the five stages, one crop each, for narrow screens (fractions of the figure's height)
            for k, (t, b) in enumerate(FIG4_STAGES, 1):
                part = trim(im.crop((0, round(t * im.height), im.width, round(b * im.height))), pad=2)
                part.save(out / f"fig4-{k}.webp", "WEBP", quality=90, method=6)
                sizes[f"fig4-{k}"] = [part.width, part.height]

print(sizes)
