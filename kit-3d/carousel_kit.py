"""Shared design tokens and rendering primitives for Dolarify 3:4 Instagram carousels.

Single source of truth for:
  - dolarify-carrusel-presupuesto/build.py
  - dolarify-carrusel-promedio/build.py
  - dolarify-carrusel-widgets/build.py
  - dolarify-carrusel-3.7.0-novedades/build.py
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Callable
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
KIT_DIR = ROOT / "kit-3d"
ASSETS_DIR = ROOT / "dolarify-motion-test" / "assets"
BRAND_DIR = ASSETS_DIR / "brand"
FONTS_DIR = ASSETS_DIR / "fonts"

FONT_DISPLAY = str(FONTS_DIR / "space-grotesk-700.ttf")
FONT_MEDIUM = str(FONTS_DIR / "dm-sans-500.ttf")
FONT_REGULAR = str(FONTS_DIR / "dm-sans-400.ttf")

W, H = 1500, 2000
TOTAL_SLIDES = 6
COVER_ICON_SIZE = 196
COVER_ICON_Y = 204

THEMES = {
    "oscura": {
        "stage": KIT_DIR / "stage-oscura.png",
        "title_1": "#f0f0f5",
        "title_2": "#f5b942",
        "accent_text": "#f5b942",
        "subtitle": "#b2b6ca",
        "muted": "#9ca1b8",
        "brand_text": "#f0f0f5",
        "recap_text": "#d7dae8",
        "accent_rgb": (245, 185, 66),
        "violet_rgb": (91, 55, 183),
        "dot_inactive": (255, 255, 255, 68),
        "swipe_color": (220, 223, 236, 228),
        "shadow_tint": (0, 0, 0),
        "shadow_wide": 0.56,
        "shadow_tight": 0.34,
        "glow_gold_strength": 0.42,
        "glow_violet_strength": 0.34,
        "ghost_phone_alpha": 0.15,
        "footer_bg": (33, 18, 60, 255),
        "footer_border": (130, 88, 210, 95),
    },
    "clara": {
        "stage": KIT_DIR / "stage-clara.png",
        "title_1": "#0f1221",
        "title_2": "#ba5f00",
        "accent_text": "#9e4d00",
        "subtitle": "#44495a",
        "muted": "#4a4f60",
        "brand_text": "#0f1221",
        "recap_text": "#2c3040",
        "accent_rgb": (186, 95, 0),
        "violet_rgb": (138, 110, 215),
        "dot_inactive": (15, 18, 33, 56),
        "swipe_color": (40, 44, 60, 232),
        "shadow_tint": (30, 22, 66),
        "shadow_wide": 0.28,
        "shadow_tight": 0.16,
        "glow_gold_strength": 0.24,
        "glow_violet_strength": 0.15,
        "ghost_phone_alpha": 0.09,
        "footer_bg": (231, 227, 245, 255),
        "footer_border": (120, 100, 180, 65),
    },
}


@lru_cache(maxsize=32)
def get_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


@lru_cache(maxsize=48)
def load_cropped(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    return im


def resize_alpha_safe(img: Image.Image, width: int | None = None, height: int | None = None) -> Image.Image:
    """Resize RGBA image in premultiplied alpha space to eliminate edge fringes."""
    ow, oh = img.size
    if width is not None and height is None:
        height = max(1, round(oh * width / ow))
    elif height is not None and width is None:
        width = max(1, round(ow * height / oh))
    elif width is None and height is None:
        return img.copy()
    return img.convert("RGBa").resize((width, height), Image.Resampling.LANCZOS).convert("RGBA")


def scale_opacity(img: Image.Image, factor: float) -> Image.Image:
    out = img.copy()
    alpha = out.getchannel("A").point(lambda a: round(a * factor))
    out.putalpha(alpha)
    return out


def fade_object_bottom(obj: Image.Image, obj_y0: int, fade_start_y: int, fade_end_y: int) -> Image.Image:
    """Smoothly fade an object's bottom alpha directly so the stage backdrop shows through cleanly."""
    ow, oh = obj.size
    a = obj.getchannel("A")
    strip = Image.new("L", (1, oh))
    curve = []
    span = max(1, fade_end_y - fade_start_y)
    for y in range(oh):
        cy = obj_y0 + y
        if cy <= fade_start_y:
            curve.append(255)
        elif cy >= fade_end_y:
            curve.append(0)
        else:
            t = (cy - fade_start_y) / span
            curve.append(round(255 * (1.0 - (t * t * (3.0 - 2.0 * t)))))
    strip.putdata(curve)
    mask = strip.resize((ow, oh), Image.Resampling.NEAREST)
    out = obj.copy()
    out.putalpha(ImageChops.multiply(a, mask))
    return out


def make_stage(edition: str) -> Image.Image:
    theme = THEMES[edition]
    src = Image.open(theme["stage"]).convert("RGB")
    sw, sh = src.size
    scale = max(W / sw, H / sh)
    nw, nh = round(sw * scale), round(sh * scale)
    scaled = src.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - W) // 2
    top = (nh - H) // 2
    cropped = scaled.crop((left, top, left + W, top + H))
    smoothed = cropped.filter(ImageFilter.GaussianBlur(8))
    return smoothed.convert("RGBA")


def add_radial_glow(
    canvas: Image.Image,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    color_rgb: tuple[int, int, int],
    strength: float,
) -> None:
    """Composite a smooth elliptical radial glow using pure Pillow."""
    gw, gh = 180, 240
    alpha = Image.new("L", (gw, gh))
    scx, scy = cx * gw / W, cy * gh / H
    srx, sry = max(1.0, rx * gw / W), max(1.0, ry * gh / H)
    px = []
    for y in range(gh):
        dy = (y - scy) / sry
        dy2 = dy * dy
        for x in range(gw):
            dx = (x - scx) / srx
            d = dx * dx + dy2
            if d >= 1.0:
                px.append(0)
            else:
                falloff = (1.0 - d) ** 2.4
                px.append(round(255 * strength * falloff))
    alpha.putdata(px)
    mask = alpha.resize((W, H), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    layer = Image.new("RGBA", (W, H), color_rgb + (0,))
    layer.putalpha(mask)
    canvas.alpha_composite(layer)


def composite_with_shadow(
    canvas: Image.Image,
    obj: Image.Image,
    cx: float,
    cy: float,
    theme: dict,
    shadow_scale: float = 1.0,
    top_aligned: bool = False,
) -> tuple[int, int, int, int]:
    """Composite RGBA object with dual-pass soft studio shadow. Returns (x0, y0, w, h)."""
    ow, oh = obj.size
    x0 = round(cx - ow / 2)
    y0 = round(cy) if top_aligned else round(cy - oh / 2)

    if shadow_scale > 0:
        down = 4
        sw, sh = max(1, ow // down), max(1, oh // down)
        pad = 36
        base_a = obj.getchannel("A").resize((sw, sh), Image.Resampling.BILINEAR)
        tint = theme["shadow_tint"]

        # Pass 1: wide ambient shadow
        a_wide = Image.new("L", (sw + pad * 2, sh + pad * 2))
        a_wide.paste(base_a, (pad, pad))
        blur_wide = max(2, round(12 * shadow_scale))
        strength_wide = theme["shadow_wide"] * min(1.25, shadow_scale)
        m_wide = a_wide.filter(ImageFilter.GaussianBlur(blur_wide)).point(lambda p: round(min(255, p * strength_wide)))
        sh_wide = Image.new("RGBA", (ow + pad * 2 * down, oh + pad * 2 * down), tint + (0,))
        sh_wide.putalpha(m_wide.resize(sh_wide.size, Image.Resampling.BILINEAR))
        canvas.alpha_composite(sh_wide, (x0 - pad * down, y0 - pad * down + round(34 * shadow_scale)))

        # Pass 2: tighter contact shadow
        a_tight = Image.new("L", (sw + pad * 2, sh + pad * 2))
        a_tight.paste(base_a, (pad, pad))
        blur_tight = max(1, round(4 * shadow_scale))
        strength_tight = theme["shadow_tight"] * min(1.25, shadow_scale)
        m_tight = a_tight.filter(ImageFilter.GaussianBlur(blur_tight)).point(lambda p: round(min(255, p * strength_tight)))
        sh_tight = Image.new("RGBA", (ow + pad * 2 * down, oh + pad * 2 * down), tint + (0,))
        sh_tight.putalpha(m_tight.resize(sh_tight.size, Image.Resampling.BILINEAR))
        canvas.alpha_composite(sh_tight, (x0 - pad * down, y0 - pad * down + round(12 * shadow_scale)))

    canvas.alpha_composite(obj, (x0, y0))
    return (x0, y0, ow, oh)


def draw_vector_arrow(
    canvas: Image.Image,
    x: int,
    cy: int,
    color: tuple[int, int, int, int],
    length: int = 28,
    height: int = 20,
) -> None:
    """Draw an anti-aliased vector right arrow (avoids missing Unicode glyphs)."""
    s = 3
    w, h = length + 10, height + 10
    hi = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    mid_y = (h * s) / 2
    x_start = 4 * s
    x_end = (4 + length) * s
    sw = round(3.0 * s)
    d.line([(x_start, mid_y), (x_end - 2 * s, mid_y)], fill=color, width=sw)
    half_h = (height * s) / 2 - 2
    d.line(
        [(x_end - half_h * 0.95, mid_y - half_h), (x_end, mid_y), (x_end - half_h * 0.95, mid_y + half_h)],
        fill=color,
        width=sw,
        joint="curve",
    )
    arrow = hi.resize((w, h), Image.Resampling.LANCZOS)
    canvas.alpha_composite(arrow, (x - 4, cy - h // 2))


def draw_cover_icon(canvas: Image.Image, theme: dict) -> None:
    """Unified Slide 1 hero Dolarify icon so all 4 covers align identically on Instagram's grid."""
    add_radial_glow(canvas, 750, COVER_ICON_Y + 8, 430, 300, theme["violet_rgb"], theme["glow_violet_strength"] * 0.85)
    add_radial_glow(canvas, 750, COVER_ICON_Y, 270, 220, theme["accent_rgb"], theme["glow_gold_strength"] * 0.62)
    icon = resize_alpha_safe(load_cropped(ASSETS_DIR / "dolarify-icon.png"), width=COVER_ICON_SIZE)
    composite_with_shadow(canvas, icon, 750, COVER_ICON_Y, theme, shadow_scale=0.65)


def draw_header(canvas: Image.Image, theme: dict) -> None:
    """Clean top-left brand anchor only — keeps top-right clear for Instagram's 1/6 counter badge."""
    y = 96
    icon = resize_alpha_safe(load_cropped(ASSETS_DIR / "dolarify-icon.png"), width=74)
    composite_with_shadow(canvas, icon, 105 + 37, y, theme, shadow_scale=0.35)
    draw = ImageDraw.Draw(canvas)
    draw.text((196, y), "Dolarify", font=get_font(FONT_DISPLAY, 36), fill=theme["brand_text"], anchor="lm")


def draw_dots(canvas: Image.Image, active_index: int, cy: int, theme: dict) -> None:
    s = 2
    active_w, inactive_w, h, gap = 52, 14, 14, 16
    total_w = active_w + (TOTAL_SLIDES - 1) * inactive_w + (TOTAL_SLIDES - 1) * gap
    hi = Image.new("RGBA", ((total_w + 8) * s, (h + 8) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    x = 4 * s
    y0 = 4 * s
    y1 = (4 + h) * s
    accent = theme["accent_rgb"] + (255,)
    inactive = theme["dot_inactive"]
    for i in range(TOTAL_SLIDES):
        w = (active_w if i == active_index else inactive_w) * s
        d.rounded_rectangle((x, y0, x + w, y1), radius=(h * s) // 2, fill=accent if i == active_index else inactive)
        x += w + gap * s
    dots = hi.resize((total_w + 8, h + 8), Image.Resampling.LANCZOS)
    canvas.alpha_composite(dots, (round(W / 2 - (total_w + 8) / 2), round(cy - (h + 8) / 2)))


def draw_footer_nav(canvas: Image.Image, active_index: int, theme: dict, show_swipe: bool = True) -> None:
    cy = 1905
    draw_dots(canvas, active_index, cy, theme)
    if show_swipe:
        draw = ImageDraw.Draw(canvas)
        font = get_font(FONT_MEDIUM, 31)
        arrow_len = 28
        arrow_gap = 12
        text_right = 1395 - arrow_len - arrow_gap
        draw.text((text_right, cy - 1), "Desliza", font=font, fill=theme["swipe_color"], anchor="rm")
        draw_vector_arrow(canvas, text_right + arrow_gap, cy, theme["swipe_color"], length=arrow_len, height=19)


def draw_headline(
    canvas: Image.Image,
    theme: dict,
    line1: str,
    line2: str,
    size: int,
    y1: int,
    step: int,
    subtitle: str | None = None,
    sub_y: int | None = None,
    sub_size: int = 36,
) -> None:
    draw = ImageDraw.Draw(canvas)
    font = get_font(FONT_DISPLAY, size)
    while max(font.getlength(line1), font.getlength(line2)) > 1320 and size > 48:
        size -= 2
        font = get_font(FONT_DISPLAY, size)
    draw.text((W // 2, y1), line1, font=font, fill=theme["title_1"], anchor="mm")
    draw.text((W // 2, y1 + step), line2, font=font, fill=theme["title_2"], anchor="mm")
    if subtitle and sub_y is not None:
        sfont = get_font(FONT_MEDIUM, sub_size)
        draw.text((W // 2, sub_y), subtitle, font=sfont, fill=theme["subtitle"], anchor="mm")


def draw_vertical_note(canvas: Image.Image, theme: dict, text: str, x: int = 40, cy: int = 1190) -> None:
    font = get_font(FONT_MEDIUM, 32)
    tw = round(font.getlength(text)) + 32
    th = 54
    strip = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(strip).text((tw // 2, th // 2), text, font=font, fill=theme["muted"], anchor="mm")
    rot = strip.rotate(90, expand=True)
    canvas.alpha_composite(rot, (x - rot.width // 2, cy - rot.height // 2))


def draw_tap_ring(canvas: Image.Image, cx: float, cy: float, color_rgb: tuple[int, int, int]) -> None:
    """Subtle concentric highlight rings centered on an active toggle switch."""
    s = 2
    size = 240
    hi = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    mid = (size * s) // 2
    for radius, width, alpha in ((62, 4, 215), (84, 3, 112), (104, 2, 48)):
        r = radius * s
        d.ellipse((mid - r, mid - r, mid + r, mid + r), outline=color_rgb + (alpha,), width=width * s)
    ring = hi.resize((size, size), Image.Resampling.LANCZOS)
    canvas.alpha_composite(ring, (round(cx - size / 2), round(cy - size / 2)))


def draw_recap_line(canvas: Image.Image, theme: dict, items: list[str], cy: int) -> None:
    """Editorial centered recap row separated by subtle accent dots (no pill boxes)."""
    size = 32
    sep_gap = 26
    dot_d = 8
    font = get_font(FONT_MEDIUM, size)
    while True:
        widths = [font.getlength(t) for t in items]
        total_w = sum(widths) + (len(items) - 1) * (sep_gap * 2 + dot_d)
        if total_w <= 1320 or size <= 24:
            break
        size -= 2
        font = get_font(FONT_MEDIUM, size)

    draw = ImageDraw.Draw(canvas)
    x = (W - total_w) / 2
    dot_color = theme["accent_rgb"] + (225,)
    for i, (label, lw) in enumerate(zip(items, widths)):
        draw.text((x, cy), label, font=font, fill=theme["recap_text"], anchor="lm")
        x += lw
        if i < len(items) - 1:
            x += sep_gap
            s = 3
            ds = dot_d + 4
            hi = Image.new("RGBA", (ds * s, ds * s), (0, 0, 0, 0))
            hd = ImageDraw.Draw(hi)
            r = (dot_d * s) / 2
            mid = (ds * s) / 2
            hd.ellipse((mid - r, mid - r, mid + r, mid + r), fill=dot_color)
            dot_img = hi.resize((ds, ds), Image.Resampling.LANCZOS)
            canvas.alpha_composite(dot_img, (round(x - 2), round(cy - ds / 2 + 1)))
            x += dot_d + sep_gap


def build_cta_slide(edition: str, features: list[str]) -> Image.Image:
    """Unified Slide 6 end card shared across all 4 carousels."""
    theme = THEMES[edition]
    canvas = make_stage(edition)
    add_radial_glow(canvas, 750, 420, 460, 400, theme["violet_rgb"], theme["glow_violet_strength"] * 0.95)
    add_radial_glow(canvas, 750, 415, 300, 270, theme["accent_rgb"], theme["glow_gold_strength"] * 0.9)
    add_radial_glow(canvas, 750, 1020, 560, 240, theme["accent_rgb"], theme["glow_gold_strength"] * 0.34)

    icon = resize_alpha_safe(load_cropped(ASSETS_DIR / "dolarify-icon.png"), width=290)
    composite_with_shadow(canvas, icon, 750, 418, theme, shadow_scale=0.95)

    draw_headline(canvas, theme, "Empieza a", "convertir hoy.", size=122, y1=722, step=128)
    draw = ImageDraw.Draw(canvas)
    draw.text((W // 2, 1026), "¡Descargala ya!", font=get_font(FONT_DISPLAY, 72), fill=theme["title_2"], anchor="mm")

    draw_recap_line(canvas, theme, features, cy=1215)
    draw_dots(canvas, 5, 1468, theme)

    bar_y = 1620
    bar = Image.new("RGBA", (W, H - bar_y), theme["footer_bg"])
    ImageDraw.Draw(bar).rectangle((0, 0, W, 2), fill=theme["footer_border"])
    canvas.alpha_composite(bar, (0, bar_y))

    badge_h = 132
    gp = resize_alpha_safe(load_cropped(BRAND_DIR / "badge-google-play-es.png"), height=badge_h)
    aps = resize_alpha_safe(load_cropped(BRAND_DIR / "badge-app-store-es.png"), height=badge_h)
    badge_gap = 44
    total_bw = gp.width + badge_gap + aps.width
    start_x = (W - total_bw) / 2
    by = 1810
    b_shadow = 0.30 if edition == "clara" else 0.42
    composite_with_shadow(canvas, gp, start_x + gp.width / 2, by, theme, shadow_scale=b_shadow)
    composite_with_shadow(canvas, aps, start_x + gp.width + badge_gap + aps.width / 2, by, theme, shadow_scale=b_shadow)

    return canvas.convert("RGB")


def build_carousel(out_root: Path, builders: list[tuple[str, Callable[[str], Image.Image]]]) -> None:
    """Render both oscura and clara editions plus 3x2 contact sheets."""
    for edition in ("oscura", "clara"):
        out_dir = out_root / edition
        out_dir.mkdir(parents=True, exist_ok=True)
        slides: list[Image.Image] = []
        for filename, fn in builders:
            img = fn(edition)
            assert img.size == (W, H), f"Unexpected size {img.size} for {edition}/{filename}"
            img.save(out_dir / filename, "PNG", optimize=True)
            slides.append(img)
            print(f"wrote {out_root.name}/{edition}/{filename} ({img.width}x{img.height})")

        tw, th = 500, 667
        pad = 16
        sheet_bg = (16, 15, 28) if edition == "oscura" else (228, 224, 236)
        sheet = Image.new("RGB", (3 * tw + 4 * pad, 2 * th + 3 * pad), sheet_bg)
        for idx, img in enumerate(slides):
            col = idx % 3
            row = idx // 3
            x = pad + col * (tw + pad)
            y = pad + row * (th + pad)
            sheet.paste(img.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        preview_path = out_root / f"preview-{edition}.jpg"
        sheet.save(preview_path, "JPEG", quality=92)
        print(f"wrote {out_root.name}/{preview_path.name} ({sheet.width}x{sheet.height})")
