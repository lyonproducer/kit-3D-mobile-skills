"""Phone screens for video 3: brand wallpaper + system clock. Widgets are never drawn here:
the Home Screen ones are separate slabs with real captures; the Lock Screen one is lifted from
the real capture (its white text is added over this wallpaper)."""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "captura/pantallas"
OUT.mkdir(parents=True, exist_ok=True)
SF = "/System/Library/Fonts/SFNS.ttf"


def sf(size, weight):
    font = ImageFont.truetype(SF, size)
    font.set_variation_by_name(weight)
    return font


def wallpaper(w, h):
    small = Image.new("RGB", (90, 200), "#171038")
    for box, color in (((-50, -60, 90, 70), "#3b2a8f"), ((20, 30, 150, 130), "#7c4bea"), ((-60, 90, 60, 190), "#4a2fb0"),
                       ((10, 140, 130, 250), "#f2a33a"), ((-30, 175, 50, 240), "#d9745a")):
        blob = Image.new("L", small.size, 0)
        ImageDraw.Draw(blob).ellipse(box, fill=230)
        small.paste(Image.new("RGB", small.size, color), mask=blob.filter(ImageFilter.GaussianBlur(20)))
    return small.filter(ImageFilter.GaussianBlur(9)).resize((w, h), Image.LANCZOS)


def ios_status(image, clock=True):
    pen = ImageDraw.Draw(image)
    if clock:
        pen.text((188, 96), "9:41", font=sf(51, "Semibold"), fill="white", anchor="mm")
    for i, bar in enumerate((12, 18, 25, 32)):  # signal, wifi, battery
        pen.rounded_rectangle((908 + i * 14, 112 - bar, 917 + i * 14, 112), 3, fill="white")
    pen.pieslice((976, 78, 1030, 132), 225, 315, fill="white")
    pen.rounded_rectangle((1046, 80, 1118, 114), 11, outline=(255, 255, 255), width=3)
    pen.rounded_rectangle((1051, 85, 1113, 109), 7, fill="white")
    pen.rounded_rectangle((1121, 91, 1125, 103), 2, fill="white")
    pen.rounded_rectangle((417, 42, 789, 153), 55, fill="black")  # Dynamic Island
    return image


ios_status(wallpaper(1206, 2622)).save(OUT / "ios-inicio.png")

lock = ios_status(wallpaper(1206, 2622), clock=False)
pen = ImageDraw.Draw(lock)
pen.text((603, 262), "miércoles, 2 de diciembre", font=sf(62, "Semibold"), fill=(255, 255, 255), anchor="mm")
pen.text((603, 470), "9:41", font=sf(330, "Semibold"), fill=(255, 255, 255), anchor="mm")
real = Image.open(ROOT / "captura/crudo/ios-bloqueo.png").convert("RGB").crop((110, 1740, 610, 1960))
ground = real.filter(ImageFilter.MinFilter(51)).filter(ImageFilter.GaussianBlur(14))
ink = ImageChops.subtract(real, ground).convert("L").point(lambda v: 0 if v < 14 else min(255, int(v * 1.35)))
ink = ink.resize((500 * 5 // 4, 220 * 5 // 4), Image.LANCZOS)
lock.paste(Image.new("RGB", ink.size, "white"), (603 - 235, 690), ink)
lock.save(OUT / "ios-bloqueo.png")

android = wallpaper(1280, 2856)
bar = Image.open(ROOT / "captura/calculadora/screen-100.png").convert("RGB").crop((0, 0, 1280, 66))
android.paste(ImageChops.add(android.crop((0, 0, 1280, 66)), ImageChops.subtract(bar, Image.new("RGB", bar.size, (30, 33, 44)))), (0, 0))
ImageDraw.Draw(android).rounded_rectangle((532, 2828, 748, 2836), 4, fill="white")
android.save(OUT / "android-inicio.png")
