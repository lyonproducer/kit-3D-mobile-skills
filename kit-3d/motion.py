"""Animation helpers: every shot is a pure function of the frame, baked to one key per frame."""
import sys
from math import cos, exp, pi, radians, sin
from pathlib import Path

import bpy


def clamp(t):
    return max(0.0, min(1.0, t))


EASE = {
    "lin": lambda t: t,
    "in": lambda t: t ** 3,
    "in2": lambda t: t ** 2,
    "out": lambda t: 1 - (1 - t) ** 3,
    "expo": lambda t: 1 if t >= 1 else 1 - 2 ** (-10 * t),
    "io": lambda t: 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2,
    "sine": lambda t: 0.5 - cos(pi * t) / 2,
    "back": lambda t: 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2,
    "spring": lambda t: 1 if t >= 1 else 1 - exp(-6.5 * t) * cos(11 * t),
}


def track(f, *keys):
    """keys: (frame, value[, ease into it]); value is a number or a tuple."""
    if f <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if f <= b[0]:
            t = EASE[b[2] if len(b) > 2 else "io"](clamp((f - a[0]) / (b[0] - a[0])))
            if isinstance(a[1], (tuple, list)):
                return tuple(p + (q - p) * t for p, q in zip(a[1], b[1]))
            return a[1] + (b[1] - a[1]) * t
    return keys[-1][1]


def sway(f, amplitude, period, phase=0.0):
    return amplitude * sin(2 * pi * f / period + phase)


def add(*vectors):
    return tuple(sum(v) for v in zip(*vectors))


def put(obj, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
    if rot is not None:
        obj.rotation_euler = tuple(map(radians, rot))
    if scale is not None:
        obj.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale


def bake(pose, objects, first, last):
    """Run pose(f) on every frame (plus one on each side for motion blur) and key what it moved."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for f in range(first - 1, last + 2):
        pose(f)
        for obj in objects:
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
            obj.keyframe_insert("scale", frame=f)


def visible(obj, *spans):
    """Render the object (and its children) only inside the given (first, last) frame spans."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
    for o in [obj, *obj.children_recursive]:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=-10)
        for first, last in spans:
            o.hide_render = False
            o.keyframe_insert("hide_render", frame=first)
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=last + 1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"


def lookat_camera(lens=105, fstop=None):
    data = bpy.data.cameras.new("Camera")
    data.lens, data.sensor_width, data.clip_end = lens, 36, 2000
    cam = bpy.data.objects.new("Camera", data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    focus = bpy.data.objects.new("Focus", None)
    bpy.context.scene.collection.objects.link(focus)
    if fstop:
        data.dof.use_dof = True
        data.dof.focus_object = focus
        data.dof.aperture_fstop = fstop
    return cam, focus


def spot(px, py, distance, lens=105):
    """World offset from the optical axis of a 1080x1920 pixel at `distance` from the camera."""
    unit = distance * 36 / lens / 1920
    return (px - 540) * unit, (960 - py) * unit, unit


def arguments():
    """blender -b --python shot.py -- <output folder> [preview] [first last] [extra=value]"""
    args = sys.argv[sys.argv.index("--") + 1:]
    extra = dict(a.split("=", 1) for a in args if "=" in a)
    plain = [a for a in args if "=" not in a]
    numbers = [int(a) for a in plain[1:] if a.lstrip("-").isdigit()]
    return Path(plain[0]), "preview" in plain, numbers, extra


def render_frames(folder, preview, first, last, samples=40, step=1, blur=0.5):
    scene = bpy.context.scene
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = blur > 0
    scene.render.motion_blur_shutter = max(blur, 0.01)
    scene.cycles.samples = 10 if preview else samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.denoising_use_gpu = True
    scene.cycles.max_bounces, scene.cycles.glossy_bounces, scene.cycles.diffuse_bounces = 5, 3, 2
    if preview:
        scene.render.resolution_percentage = 25
    for f in range(first, last + 1, step):
        path = folder / f"f-{f:04d}.png"
        if path.exists():
            continue
        scene.frame_set(f)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
    print("DONE", folder.name, flush=True)
