"""Cut the cats out of the source photos and save desktop-pet sprites."""

from pathlib import Path

from PIL import Image, ImageFilter
from rembg import new_session, remove

SRC = Path(r"C:\Users\scott\Downloads\kitties")
OUT = Path(r"C:\Users\scott\cat-pets\assets")
OUT.mkdir(parents=True, exist_ok=True)

# name, file, max long side before cutout, target sprite height
JOBS = [
    ("d-walk-a", "IMG20261206011558.jpg", 1400, 260),
    ("d-walk-b", "IMG20261206011603.jpg", 1400, 260),
    ("d-loaf", "IMG20260917104654.jpg", 1400, 200),
    ("d-face", "d1.jpg", 1200, 200),
    ("deejay-sit", "FB_IMG_1790470613539.jpg", 1400, 240),
    ("deejay-look", "FB_IMG_1790736161756.jpg", 1400, 230),
    ("deejay-sleep", "FB_IMG_1791407794090.jpg", 1400, 180),
    ("deejay-doze", "FB_IMG_1791407784137.jpg", 1200, 180),
    ("lil-awake", "IMG20261124203300.jpg", 1400, 200),
    ("lil-sleep", "IMG_20261124_203332.jpg", 1400, 190),
    ("lil-stretch", "IMG20260924143719.jpg", 1400, 200),
    ("lil-close", "lil1.jpg", 1200, 190),
]


def shrink(im: Image.Image, longest: int) -> Image.Image:
    im = im.convert("RGB")
    w, h = im.size
    scale = longest / max(w, h)
    if scale < 1:
        im = im.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    return im


def tighten(im: Image.Image, height: int) -> Image.Image:
    im = im.convert("RGBA")
    alpha = im.getchannel("A")
    # Soften a hard model edge, then drop the faint halo.
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=0.6))
    alpha = alpha.point(lambda p: 0 if p < 28 else min(255, int((p - 28) * 1.18)))
    im.putalpha(alpha)
    bbox = im.getbbox()
    if not bbox:
        raise RuntimeError("empty cutout")
    im = im.crop(bbox)
    w = max(1, int(im.width * height / im.height))
    return im.resize((w, height), Image.Resampling.LANCZOS)


def main() -> None:
    session = new_session("u2net")
    for name, filename, longest, height in JOBS:
        src = SRC / filename
        print(f"cutting {name} from {filename}", flush=True)
        photo = shrink(Image.open(src), longest)
        cut = remove(photo, session=session)
        sprite = tighten(cut, height)
        dest = OUT / f"{name}.png"
        sprite.save(dest)
        print(f"  {sprite.size} -> {dest.name}", flush=True)


if __name__ == "__main__":
    main()
