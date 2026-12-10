"""Turn the green-screen 3D renders into transparent sprites."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from rembg import new_session, remove

SRC = Path(r"C:\Users\scott\.grok\agent-host-daemon\projects\unrooted-6bfa58b5-b700-47fe-a18a-6efac24a813c\assets")
OUT = Path(r"C:\Users\scott\cat-pets\assets\3d")

JOBS = [
    ("lil-walk-a", "lil-walk-a-v2.jpg"),
    ("lil-walk-b", "lil-walk-b-v2.jpg"),
    ("lil-sit", "lil-sit-v2.jpg"),
    ("lil-sleep", "lil-sleep-v2.jpg"),
    ("dj-walk-a", "dj-walk-a-v2.jpg"),
    ("dj-walk-b", "dj-walk-b-v2.jpg"),
    ("dj-sit", "dj-sit-v2.jpg"),
    ("dj-sleep", "dj-sleep-v2.jpg"),
    ("d-walk-a", "d-walk-a-v2.jpg"),
    ("d-walk-b", "d-walk-b-v2.jpg"),
    ("d-sit", "d-sit-v2.jpg"),
    ("d-sleep", "d-sleep-v2.jpg"),
]


def despill(image: Image.Image) -> Image.Image:
    arr = np.array(image.convert("RGBA")).astype(np.int16)
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    edge = (a > 0) & (a < 245)
    cap = np.maximum(r, b)
    # Pull the green rim off pale fur. Leave a saturated green collar alone.
    pale = cap > 145
    g = np.where(edge & pale, np.minimum(g, cap + 6), g)
    g = np.where(edge & ~pale, np.minimum(g, cap + 18), g)
    arr[:, :, 1] = g
    alpha = a.astype(np.float32)
    alpha = np.where(a < 18, 0, alpha)
    arr[:, :, 3] = alpha
    out = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
    soft = out.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.4))
    out.putalpha(soft)
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    session = new_session("u2net")
    for name, filename in JOBS:
        print(f"cutting {name}", flush=True)
        photo = Image.open(SRC / filename).convert("RGB")
        long_side = max(photo.size)
        if long_side > 1200:
            scale = 1200 / long_side
            photo = photo.resize((int(photo.width * scale), int(photo.height * scale)), Image.Resampling.LANCZOS)
        cut = remove(photo, session=session).convert("RGBA")
        sprite = despill(cut)
        dest = OUT / f"{name}.png"
        sprite.save(dest)
        print(f"  {sprite.size}", flush=True)


if __name__ == "__main__":
    main()
