"""Place a transparent Blender frame on the light and dark stages of video 1 (test frames only)."""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = str(ROOT / "dolarify-motion-test/assets/fonts/space-grotesk-700.ttf")


def stage(edition):
    return Image.open(ROOT / f"kit-3d/stage-{edition}.png").convert("RGBA")


def text(image, lines, y, size, edition, note=None, note_x=540):
    """lines: [(text, accent?)] in the end card's type."""
    pen = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, size)
    for body, accent in lines:
        color = ("#f5b942" if accent else "#f0f0f5") if edition == "oscura" else ("#c96a04" if accent else "#0f1221")
        pen.text((540, y), body, font=font, fill=color, anchor="mm")
        y += int(size * 1.08)
    if note:
        pen.text((note_x, note), "Tasas de ejemplo", font=ImageFont.truetype(str(ROOT / "dolarify-motion-test/assets/fonts/dm-sans-500.ttf"), 28),
                 fill="#8b8fa3" if edition == "oscura" else "#5d6372", anchor="mm")
    return image


def over(frame, edition):
    """The soft shadow is a drop shadow of the alpha, as the composition will do it in CSS."""
    image, top = stage(edition), Image.open(frame).convert("RGBA")
    pad = 200  # keeps the shadow of whatever leaves the frame
    alpha = Image.new("L", (image.width + 2 * pad, image.height + 2 * pad))
    alpha.paste(top.getchannel("A"), (pad, pad))
    alpha.paste(top.getchannel("A").crop((0, 0, 1080, 1)).resize((1080, pad)), (pad, 0))
    for radius, dy, strength in ((60, 60, 0.30), (16, 16, 0.16)):
        tint = (30, 22, 66) if edition == "clara" else (0, 0, 0)
        soft = alpha.filter(ImageFilter.GaussianBlur(radius)).point(lambda a: int(a * strength))
        shade = Image.new("RGBA", image.size, tint + (0,))
        shade.putalpha(soft.crop((pad, pad - dy, pad + image.width, pad - dy + image.height)))
        image.alpha_composite(shade)
    image.alpha_composite(top)
    return image
