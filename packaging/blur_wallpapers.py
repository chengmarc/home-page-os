"""Render the blurred wallpapers All Apps shows, from src/wallpapers/.

    pip install pillow
    python packaging/blur_wallpapers.py

Writes src/wallpapers/blurred/<name>.jpg for each wallpaper: the look the
launcher had as a live `filter: blur(36px) saturate(150%)` over the full
photo, drawn once. A blur this strong leaves nothing fine, so 160px wide is
enough: the browser stretches it to the screen and it looks the same, and
showing it costs no filter on any frame. The blur is sized for a screen
1440px wide, the layer the live filter was measured on; on other screens it
is as strong relative to the photo.

Run from anywhere.
"""
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src' / 'wallpapers'
OUT = SRC / 'blurred'
BLUR = 36          # px on the screen, as the CSS had it
SATURATE = 1.5     # saturate(150%)
SCREEN = (1440, 960)
WIDTH = 160


def saturate(s):
    """CSS saturate(s) as a colour matrix (Filter Effects, feColorMatrix)."""
    return (0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s, 0,
            0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s, 0,
            0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s, 0)


def main():
    OUT.mkdir(exist_ok=True)
    for path in sorted(SRC.glob('*.jpg')):
        im = Image.open(path).convert('RGB')
        cover = max(SCREEN[0] / im.width, SCREEN[1] / im.height)   # background-size: cover
        im = im.filter(ImageFilter.GaussianBlur(BLUR / cover)).convert('RGB', saturate(SATURATE))
        im = im.resize((WIDTH, round(WIDTH * im.height / im.width)), Image.LANCZOS)
        im.save(OUT / path.name, quality=90)
        print(f'wrote {(OUT / path.name).relative_to(ROOT).as_posix()}')


if __name__ == '__main__':
    main()
