"""iPhone screens (1320x2868) for videos 2 and 3, built from real pixels.

- Calculator: real web build (captura/calculadora-ios) + keyboard and status bar taken from the
  user's own iPhone screenshots (IMG_8811 light, IMG_8812 dark).
- Home and Lock Screen: the user's wallpaper and clock, without personal data (dock and badges),
  without the widgets (they are separate 3D pieces) and without the editor controls.

Needs opencv-python-headless, numpy and pillow. Output: captura/pantallas/
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
REAL = ROOT / "captura/iphone-real"
APP = ROOT / "captura/calculadora-ios"
OUT = ROOT / "captura/pantallas"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1320, 2868


def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.float32)


def save(array, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(array, 0, 255).astype(np.uint8)).save(path)


def rounded(x0, y0, x1, y1, radius, feather=1.2):
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), radius, fill=255)
    return cv2.GaussianBlur(np.asarray(mask).astype(np.float32) / 255, (0, 0), feather)[..., None]


def blend(base, top, mask):
    return base * (1 - mask) + top * mask


def sf(size, weight="Semibold"):
    font = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", size)
    font.set_variation_by_name(weight)
    return font


def ink(text, xy, font, anchor="mm"):
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text(xy, text, font=font, fill=255, anchor=anchor)
    return np.asarray(mask).astype(np.float32)[..., None] / 255


# ------------------------------------------------------------- status bar

dark_shot = load(REAL / "IMG_8812.png")
strip = dark_shot[40:150].mean(axis=2)
ground = cv2.GaussianBlur(cv2.erode(strip, np.ones((61, 61))), (0, 0), 12)
glyphs = np.zeros((H, W), np.float32)
glyphs[40:150] = np.clip((strip - ground - 6) / (250 - ground - 6), 0, 1)
glyphs[:, :900] = 0  # the clock is replaced, signal and Wi-Fi stay
glyphs[:, 1095:] = 0  # and the battery is drawn full
battery = rounded(1105, 74, 1190, 119, 15, 0.7)[..., 0]
nub = rounded(1193, 88, 1199, 105, 3, 0.7)[..., 0] * 0.5
STATUS = np.maximum.reduce([glyphs, battery, nub])[..., None]
STATUS = np.maximum(STATUS, ink("9:41", (250, 98), sf(54)))


def status(image, color):
    return blend(image, np.full_like(image, color), STATUS)


# ------------------------------------------------------------- calculator

KEYS = {"1": (15, 1977, 431, 2126), "0": (449, 2481, 866, 2630)}
BAR = (59, 1731, 1260, 1876, 73)
KEYBOARD = (0, 1906, W - 1, H + 200, 88)

for theme, shot in (("light", "IMG_8811"), ("dark", "IMG_8812")):
    user = load(REAL / f"{shot}.png")
    black = theme == "light"
    bar, board = rounded(*BAR), rounded(*KEYBOARD)
    pressed_tone = np.array([176, 179, 189] if black else [142, 142, 146], np.float32)

    def screen(state, key=None, caret=False, drop=0):
        base = load(APP / theme / f"{state}.png")
        base = status(base, 0 if black else 255)
        if caret:
            # right edge of the digits inside the USD field
            top, bottom = (1300, 1400) if not black else (1318, 1418)
            field = load(APP / theme / f"{'0' if state == '0' else '1'}.png")[top:bottom, 700:1240 if state == "0" else 1112]
            paper = np.median(field.reshape(-1, 3), axis=0)
            columns = np.where(np.abs(field - paper).max(axis=(0, 2)) > 30)[0]
            x = 700 + int(columns.max()) + 9
            base = blend(base, np.full_like(base, (74, 112, 236)), rounded(x, top + 4, x + 5, bottom - 2, 3, 0.6))
        keys = user.copy()
        if key:
            x0, y0, x1, y1 = KEYS[key]
            shade = rounded(x0, y0, x1, y1, 32, 1.0)
            tint = keys * 0.28 + pressed_tone * 0.72 if black else keys * 0.55 + pressed_tone * 0.6
            glyph = np.abs(keys - np.median(keys[y0 + 8:y0 + 26, x0 + 60:x1 - 60].reshape(-1, 3), axis=0)).max(axis=2, keepdims=True) > 70
            keys = np.where(glyph, keys, blend(keys, tint, shade))
        if drop:
            move = np.float32([[1, 0, 0], [0, 1, drop]])
            keys = cv2.warpAffine(keys, move, (W, H))
            masks = [cv2.warpAffine(m[..., 0], move, (W, H))[..., None] for m in (bar, board)]
        else:
            masks = [bar, board]
        for mask in masks:
            base = blend(base, keys, mask)
        return base

    folder = OUT / f"calc-{theme}"
    for state in ("0", "1", "10", "100"):
        save(screen(state, caret=True), folder / f"{state}-c.png")
        save(screen(state), folder / f"{state}.png")
    save(screen("1", "1", True), folder / "1-k.png")
    save(screen("10", "0", True), folder / "10-k.png")
    save(screen("100", "0", True), folder / "100-k.png")
    # the keyboard leaves when the amount is confirmed (12 frames, iOS-like ease)
    for i in range(1, 13):
        t = i / 12
        ease = 1 - (1 - t) ** 3
        save(screen("100-final", drop=int(ease * 1150)), folder / f"fin-{i:02d}.png")
    # option B of video 2: the rows that left the phone as cards leave an empty slot behind
    tops = ((978, 216), (1230, 244.5), (1510.5, 244.5), (1791, 244.5)) if not black else ((990, 222), (1248, 250.5), (1534.5, 250.5), (1821, 250.5))
    tone, edge = ((224, 226, 237), (208, 211, 226)) if black else ((9, 11, 21), (34, 37, 58))
    for path in sorted(folder.glob("*.png")):
        image = load(path)
        final = path.stem.startswith("fin")
        hidden = np.maximum(bar, board) if not final else None
        for n in (2, 4):
            out = image.copy()
            for top, height in tops[:n]:
                for grow, color in ((9, None), (0, edge), (-4, tone)):
                    mask = rounded(48 - grow, top - grow, 1272 + grow, top + height + grow, 40 + grow, 0.8)
                    if color is None:  # wipe the golden outline of the active row
                        color = np.median(out[int(top) - 20:int(top) - 12, 60:1260].reshape(-1, 3), axis=0)
                    if hidden is not None:
                        mask = mask * (1 - hidden)
                    out = blend(out, np.full_like(out, color), mask)
            if final and int(path.stem[4:]) < 12:  # the leaving keyboard stays on top
                t = 1 - (1 - int(path.stem[4:]) / 12) ** 3
                move = np.float32([[1, 0, 0], [0, 1, int(t * 1150)]])
                veil = np.maximum(*[cv2.warpAffine(m[..., 0], move, (W, H)) for m in (bar, board)])[..., None]
                out = blend(out, image, veil)
            save(out, OUT / f"calc-{theme}-huecos{n}" / path.name)


# -------------------------------------------------------- home and lock

def fill(image, hole, scale=6, grain=1.6):
    """Continue the wallpaper under `hole`: low-resolution inpainting, then the same fine grain."""
    small = cv2.resize(image, (W // scale, H // scale), interpolation=cv2.INTER_AREA)
    small_hole = (cv2.resize(hole.astype(np.uint8) * 255, (W // scale, H // scale), interpolation=cv2.INTER_AREA) > 0).astype(np.uint8)
    small_hole = cv2.dilate(small_hole, np.ones((3, 3)))
    done = cv2.inpaint(np.clip(small, 0, 255).astype(np.uint8), small_hole, 9, cv2.INPAINT_NS).astype(np.float32)
    done = cv2.GaussianBlur(done, (0, 0), 1.4)
    up = cv2.resize(done, (W, H), interpolation=cv2.INTER_CUBIC)
    up += np.random.default_rng(3).normal(0, grain, up.shape[:2])[..., None]
    soft = cv2.GaussianBlur(cv2.dilate(hole.astype(np.float32), np.ones((9, 9))), (0, 0), 3)[..., None]
    return blend(image, up, np.clip(soft, 0, 1))


def box(*rects, pad=0):
    mask = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in rects:
        mask[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = True
    return mask


def spread(image, known, sigmas=(14, 40, 120, 360, 900)):
    """Carry the known colours smoothly into the unknown area (normalised blur, fine to coarse)."""
    scale = 4
    size = (image.shape[1] // scale, image.shape[0] // scale)
    k = cv2.resize(known.astype(np.float32), size, interpolation=cv2.INTER_AREA)
    k = np.where(k > 0.98, 1, 0).astype(np.float32)
    small = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
    result, left = np.zeros_like(small), np.ones(k.shape, np.float32)
    for sigma in sigmas:
        weight = cv2.GaussianBlur(k, (0, 0), sigma / scale)
        value = cv2.GaussianBlur(small * k[..., None], (0, 0), sigma / scale) / np.maximum(weight, 1e-6)[..., None]
        take = left * np.clip(weight / 0.12, 0, 1)
        result += value * take[..., None]
        left -= take
    result += value * left[..., None]
    return cv2.resize(result, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_CUBIC)


# Home Screen: iOS "blurred wallpaper" of the user's own one, so the widgets stand alone.
home = load(REAL / "inicio.png")
HOME_WIDGETS = [(91, 280, 1224, 809), (91, 932, 1224, 1461), (91, 1584, 620, 2113), (695, 1584, 1224, 2113)]
hole = box(*HOME_WIDGETS, pad=14) | box((40, 2440, 1280, H), (520, 2270, 800, 2400), (180, 50, 460, 150), (920, 50, 1210, 150),
                                         (570, 820, 750, 875), (570, 1472, 750, 1528), (270, 2124, 440, 2180), (875, 2124, 1045, 2180))
paper = cv2.GaussianBlur(spread(home, ~hole), (0, 0), 46)
paper = np.clip((paper - 60) * 1.12 + 60, 0, 255) + np.random.default_rng(3).normal(0, 1.1, (H, W))[..., None]
home = status(paper, 255)
for x, y in ((658, 846), (658, 1498), (356, 2150), (960, 2150)):
    home = blend(home, np.full_like(home, 250), ink("Dolarify", (x, y), sf(36, "Medium")))
pill = rounded(544, 2292, 778, 2379, 43)
home = blend(home, home * 0.82 + 40, pill)
home = blend(home, np.full_like(home, 240), ink("Buscar", (661, 2335), sf(37, "Medium")))
save(home, OUT / "iphone-inicio.png")

# Lock Screen: the user's clock and wallpaper; the editor controls and everything the widget
# gallery was covering are continued leaf by leaf.
lock = load(REAL / "IMG_8717.png")
PLATES = {"usd": (105, 871, 627, 1096), "usdt": (693, 871, 1215, 1096)}
for name, (x0, y0, x1, y1) in PLATES.items():
    plate = lock[y0:y1, x0:x1].copy()
    known = np.ones(plate.shape[:2], bool)
    yy, xx = np.mgrid[:plate.shape[0], :plate.shape[1]]
    near = (xx - 2) ** 2 + (yy - 2) ** 2 < 46 ** 2
    text = plate.max(axis=2) > plate.max(axis=2)[20:-20, 2:14].mean() + 46
    known[near | (cv2.dilate(text.astype(np.uint8), np.ones((9, 9))) > 0)] = False
    known[:4] = False
    patch = spread(plate, known, (10, 30, 90))
    edge = near | (yy < 4)
    # keep the first letter: it starts right where the badge ends
    edge &= ~((xx > 22) & (yy > 34))
    soft = cv2.GaussianBlur(edge.astype(np.float32), (0, 0), 1.5)[..., None]
    save(blend(plate, patch, soft), ROOT / f"captura/widgets/ios-bloqueo-{name}.png")


def region(*points):
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([tuple(p) for p in points], fill=255)
    return np.asarray(mask) > 127


def curve(points, n=160):
    """Smooth line through the points (Catmull-Rom)."""
    p = [np.array(q, float) for q in [points[0], *points, points[-1]]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, n // len(points), endpoint=False):
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(q) for q in out] + [tuple(points[-1])]


teal_top = curve([(0, 906), (143, 946), (300, 1014), (444, 1099), (559, 1178), (645, 1250), (790, 1385), (930, 1560), (1030, 1770), (1070, 2010), (1040, 2290), (930, 2590), (760, H)])
blue_left = curve([(586, 0), (500, 180), (430, 390), (408, 520), (414, 690), (456, 867), (566, 1096), (695, 1254), (860, 1440), (1060, 1640), (W, 1840)])
blue_right = curve([(995, 0), (1120, 260), (1215, 560), (1256, 800), (1262, 900), (1250, 1180), (1225, 1400), (1170, 1640), (1100, 1800)])
teal = region(*teal_top, (0, H))
TIP = (1128, 1752)
blue = region(*[q for q in blue_left if q[1] < 1690], TIP, *reversed([q for q in blue_right if q[1] < 1690])) & ~teal
night = region((0, 0), *blue_left, (W, H), (0, H)) & ~teal & ~blue
right = ~(teal | blue | night)
chrome = box((56, 822, 1256, 1134), pad=4) | box((500, 186, 820, 272))
unknown = chrome | box((0, 1244, W, H), (0, 0, 120, 120), (1200, 0, W, 120))
digits = box((225, 340, 1085, 645))
result = lock.copy()
depth = np.clip((np.mgrid[:H, :W][0] - 1250) / 1500, 0, 1)[..., None].astype(np.float32)
for mask in (night, right, blue, teal):
    inner = cv2.erode(mask.astype(np.uint8), np.ones((15, 15))) > 0
    field = spread(lock, inner & ~unknown & ~digits) * (1 - 0.62 * depth)
    soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.3)
    hole = cv2.GaussianBlur(unknown.astype(np.float32), (0, 0), 4)
    result = blend(result, field + np.random.default_rng(7).normal(0, 2.2, (H, W))[..., None], (np.clip(soft * 1.0, 0, 1) * np.clip(hole * 1.6, 0, 1))[..., None])
line = Image.new("L", (W, H), 0)
pen = ImageDraw.Draw(line)
pen.line(teal_top, fill=200, width=5)
pen.line([*[q for q in blue_left if q[1] < 1690], TIP], fill=120, width=4)
pen.line([*[q for q in blue_right if q[1] < 1690], TIP], fill=110, width=4)
shine = cv2.GaussianBlur(np.asarray(line).astype(np.float32) / 255, (0, 0), 1.6) * cv2.GaussianBlur(unknown.astype(np.float32), (0, 0), 4)
result = blend(result, np.full_like(result, (196, 226, 240)), (shine * 0.6)[..., None] * (1 - 0.7 * depth))
result = blend(result, np.full_like(result, (214, 238, 255)), ink("Mar 1 dic", (660, 229), sf(64)))
save(result, OUT / "iphone-bloqueo.png")

# ------------------------------------------------------------- Android

yy, xx = np.mgrid[0:2856, 0:1280].astype(np.float32)
paper = np.zeros((2856, 1280, 3), np.float32) + np.array([13, 15, 28], np.float32)
for cx, cy, r, color in ((250, 250, 1100, (74, 58, 160)), (1250, 1500, 1200, (46, 42, 112)), (300, 2750, 1000, (52, 44, 120))):
    glow = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (r * 0.5) ** 2))[..., None]
    paper += glow * np.array(color, np.float32) * 0.75
paper += np.random.default_rng(5).normal(0, 1.2, paper.shape[:2])[..., None]
bar_shot = np.asarray(Image.open(ROOT / "captura/calculadora/screen-100.png").convert("RGB")).astype(np.float32)[:66]
matte = np.clip((bar_shot.mean(axis=2) - 20) / 230, 0, 1)[..., None]
paper[:66] = paper[:66] * (1 - matte) + 255 * matte
image = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8))
ImageDraw.Draw(image).rounded_rectangle((532, 2828, 748, 2836), 4, fill="white")
image.save(OUT / "android-inicio.png")
print("ok")
