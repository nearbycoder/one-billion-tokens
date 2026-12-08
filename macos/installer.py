# /// script
# requires-python = ">=3.10"
# dependencies = ["dmgbuild==1.6.7", "Pillow>=11,<13"]
# ///
"""Build the Mac disk image: a Finder window that says to drag the game into Applications."""

import argparse
import plistlib
import tempfile
from pathlib import Path

import dmgbuild
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
WINDOW = (680, 430)
GAME_ICON = (184, 281)
FOLDER_ICON = (496, 281)
SCALE = 2
LANCZOS = Image.Resampling.LANCZOS
GOLD = (255, 202, 58)
INK = (26, 19, 38)


def scaled(pair):
    return tuple(value * SCALE for value in pair)


def background(directory):
    with Image.open(ROOT / "site/img/hero.jpg") as hero:
        canvas = ImageOps.fit(hero.convert("RGB"), scaled(WINDOW), method=LANCZOS, centering=(0.5, 0.55))
    canvas = canvas.filter(ImageFilter.GaussianBlur(3 * SCALE)).convert("RGBA")

    # Darken towards the bottom so the panel and text stand out from the coins.
    shade = Image.new("L", (1, canvas.height))
    for y in range(canvas.height):
        shade.putpixel((0, y), int(120 + 90 * y / canvas.height))
    canvas.alpha_composite(Image.merge("RGBA", (*[Image.new("L", canvas.size, 8)] * 3,
                                                shade.resize(canvas.size))))

    with Image.open(ROOT / "art/logo/logo.png") as logo:
        logo = logo.convert("RGBA")
    logo.thumbnail(scaled((280, 128)), LANCZOS)
    glow = Image.new("RGBA", canvas.size)
    glow.alpha_composite(logo, ((canvas.width - logo.width) // 2, 12 * SCALE))
    shadow = Image.merge("RGBA", (*[Image.new("L", canvas.size, 0)] * 3, glow.getchannel("A")))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6 * SCALE)))
    canvas.alpha_composite(glow)

    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(ROOT / "game/Assets/Resources/Fonts/LilitaOne.ttf"), 25 * SCALE)
    draw.text(scaled((340, 166)), "Drag the game into Applications", font=font, anchor="mm",
              fill=GOLD, stroke_width=2 * SCALE, stroke_fill=INK)

    # Light cards behind both icons: Finder draws the icon labels in black.
    for x, y in (GAME_ICON, FOLDER_ICON):
        box = (*scaled((x - 84, y - 66)), *scaled((x + 84, y + 78)))
        draw.rounded_rectangle(box, radius=18 * SCALE, fill=(255, 244, 214, 240),
                               outline=(*GOLD, 255), width=3 * SCALE)

    # Arrow from the game to the Applications folder.
    left, right, y = GAME_ICON[0] + 100, FOLDER_ICON[0] - 100, GAME_ICON[1] - 6
    for offset, color in ((3, INK), (0, GOLD)):
        shaft = (*scaled((left, y - 7 + offset)), *scaled((right - 26, y + 7 + offset)))
        draw.rounded_rectangle(shaft, radius=6 * SCALE, fill=color)
        head = [scaled((right - 34, y - 22 + offset)), scaled((right, y + offset)),
                scaled((right - 34, y + 22 + offset))]
        draw.polygon(head, fill=color)

    image = canvas.convert("RGB")
    base = directory / "installer.png"
    image.resize(WINDOW, LANCZOS).save(base, dpi=(72, 72))
    image.save(directory / "installer@2x.png", dpi=(144, 144))
    return base


def build(app, output):
    with (app / "Contents/Info.plist").open("rb") as file:
        icon = plistlib.load(file)["CFBundleIconFile"]
    with tempfile.TemporaryDirectory() as temporary:
        settings = {
            "format": "UDZO",
            "filesystem": "HFS+",
            "files": [str(app)],
            "symlinks": {"Applications": "/Applications"},
            "icon": str(app / "Contents/Resources" / icon),
            "icon_locations": {app.name: GAME_ICON, "Applications": FOLDER_ICON},
            "window_rect": ((180, 120), WINDOW),
            "background": str(background(Path(temporary))),
            "default_view": "icon-view",
            "icon_size": 96,
            "text_size": 14,
            "show_toolbar": False,
            "show_sidebar": False,
        }
        dmgbuild.build_dmg(str(output), "One Billion Tokens", settings=settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview", type=Path, help="only write the background picture to this folder")
    args = parser.parse_args()
    if args.preview:
        args.preview.mkdir(parents=True, exist_ok=True)
        print(background(args.preview))
    else:
        build(args.app.resolve(), args.output.resolve())
