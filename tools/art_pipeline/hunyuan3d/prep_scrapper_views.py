"""Prepare clean reference views of the SLV-01 Scrapper for Hunyuan3D.

Cuts the four panels out of Terry's ortho sheet (concepts/ship_scavenger_mk1/ship_scavenger_ortho_sheet_v1.png,
1408x768, quadrants: front | back / left | right), removes the blueprint background with rembg, centres each
on a square transparent canvas, and also writes:
  front_mirrored.png - the sheet's front view puts the claw on the ship's starboard side, but the spec
                       (and the left view) put it on PORT; mirroring makes the views agree.
  hero.png           - the 3/4 hero render (ship_scavenger_hero_v1.png) for single-image generation.

Usage:  python prep_scrapper_views.py <repo_root> <out_dir>
"""
import sys
from pathlib import Path

from PIL import Image, ImageOps
from hy3dgen.rembg import BackgroundRemover


def square(im: Image.Image, size: int = 1024, fill: float = 0.86) -> Image.Image:
    box = im.getbbox()
    if box:
        im = im.crop(box)
    scale = (size * fill) / max(im.size)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    return canvas


def main() -> int:
    repo, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    sheet = Image.open(repo / "concepts/ship_scavenger_mk1/ship_scavenger_ortho_sheet_v1.png").convert("RGB")
    w, h = sheet.size
    qw, qh = w // 2, h // 2
    top, bottom, side = 34, 30, 10   # trim panel titles and the "MODEL:" footer
    panels = {
        "front": (side, top, qw - side, qh - 6),
        "back": (qw + side, top, w - side, qh - 6),
        "left": (side, qh + top, qw - side, h - bottom),
        "right": (qw + side, qh + top, w - side, h - bottom),
    }
    remover = BackgroundRemover()
    for name, box in panels.items():
        cut = remover(sheet.crop(box)).convert("RGBA")
        square(cut).save(out / f"{name}.png")
        print("wrote", name, cut.size)

    ImageOps.mirror(Image.open(out / "front.png")).save(out / "front_mirrored.png")
    print("wrote front_mirrored")

    hero = Image.open(repo / "concepts/ship_scavenger_mk1/ship_scavenger_hero_v1.png").convert("RGB")
    square(remover(hero).convert("RGBA")).save(out / "hero.png")
    print("wrote hero")
    return 0


if __name__ == "__main__":
    sys.exit(main())
