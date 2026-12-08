# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Makes the Android launcher icons from the square app icon (game/Assets/Art/AppIconSquare.png).

The adaptive icon's layers are 108 dp across, but the launcher shows only the middle 72 dp, cropped to the phone's
own shape. So the picture sits in the middle 70% of the back layer, over a blurred copy of itself that only shows
while the launcher animates the icon. The front layer is empty.

    uv run art/android/icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "game/Assets/Art"
OUT = ART / "Android"
S = 1024

square = Image.open(ART / "AppIconSquare.png").convert("RGBA")

back = square.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(S / 40))
back = ImageEnhance.Brightness(back).enhance(.7)
inner = square.resize((round(S * .7),) * 2, Image.LANCZOS)
o = (S - inner.width) // 2
back.paste(inner, (o, o))

round_icon = square.resize((S, S), Image.LANCZOS)
mask = Image.new("L", (S, S))
ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
round_icon.putalpha(mask)

OUT.mkdir(parents=True, exist_ok=True)
back.save(OUT / "IconBack.png")
Image.new("RGBA", (S, S)).save(OUT / "IconFore.png")
round_icon.save(OUT / "IconRound.png")
print("wrote", *sorted(p.name for p in OUT.glob("*.png")))
