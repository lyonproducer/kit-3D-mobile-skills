"""Shared Blender kit for videos 2 and 3: realistic phone, widget slabs, studio, 3D type.

Units are centimetres. Every object faces +Z (towards the default camera), +Y is up.
Screens and widgets only ever show real captures from ../captura.
"""

from math import copysign, cos, pi, radians, sin
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

WORK = Path(__file__).resolve().parent.parent
CAPTURE = WORK / "captura"
FONT = WORK / "dolarify-motion-test/assets/fonts/space-grotesk-700.ttf"
ICON = WORK / "dolarify-motion-test/assets/dolarify-icon.png"


def srgb(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels) + (1,)


def reset(samples=96):
    """Empty file, Cycles on the GPU, transparent film, exact UI colours."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend = os.environ.get("KIT_3D_DEVICE", "METAL" if sys.platform == "darwin" else "OPTIX").upper()
    prefs.compute_device_type = backend
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == backend
    if not any(device.use for device in prefs.devices):
        raise RuntimeError(f"No {backend} GPU found. Check the driver and container GPU access.")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.world = bpy.data.worlds.new("Studio")
    return scene


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def empty(name, parent=None):
    return link(bpy.data.objects.new(name, None), parent)


# ---------------------------------------------------------------- materials

def principled(name, color, metallic=0.0, roughness=0.35, coat=0.0, specular=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    surface = mat.node_tree.nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value = srgb(color)
    surface.inputs["Metallic"].default_value = metallic
    surface.inputs["Roughness"].default_value = roughness
    surface.inputs["Coat Weight"].default_value = coat
    surface.inputs["Coat Roughness"].default_value = 0.04
    surface.inputs["Specular IOR Level"].default_value = specular
    return mat


def lit(name, color, glow, **surface):
    """Solid type that keeps its brand colour in both editions."""
    mat = principled(name, color, **surface)
    node = mat.node_tree.nodes["Principled BSDF"]
    node.inputs["Emission Color"].default_value = srgb(color)
    node.inputs["Emission Strength"].default_value = glow
    return mat


def picture(name, path, emission=1.0, roughness=0.07, specular=0.055):
    """Lit display: the capture is emitted with its own colours under a glossy glass layer."""
    mat = principled(name, "000000", roughness=roughness, specular=specular)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(path), check_existing=True)
    texture.extension = "EXTEND"
    texture.interpolation = "Cubic"
    surface = nodes["Principled BSDF"]
    links.new(texture.outputs["Color"], surface.inputs["Emission Color"])
    surface.inputs["Emission Strength"].default_value = emission
    return mat


def titanium(name="Natural titanium", color="77777E"):
    """Satin metal with fine brushing and the plastic antenna bands of a real frame."""
    mat = principled(name, color, metallic=1.0, roughness=0.3)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    surface = nodes["Principled BSDF"]
    coords = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (3, 3, 160)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 4
    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.22, 0.38
    links.new(coords.outputs["Object"], stretch.inputs["Vector"])
    links.new(stretch.outputs["Vector"], grain.inputs["Vector"])
    links.new(grain.outputs["Fac"], rough.inputs["Value"])
    links.new(rough.outputs["Result"], surface.inputs["Roughness"])

    axes = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], axes.inputs["Vector"])

    def math(operation, a, b, c=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (a, b, c)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs["Value"]

    along_y = math("COMPARE", math("ABSOLUTE", axes.outputs["Y"], 0), 5.95, 0.032)
    band = nodes.new("ShaderNodeMix")
    band.data_type = "RGBA"
    links.new(along_y, band.inputs["Factor"])
    band.inputs["A"].default_value = srgb(color)
    band.inputs["B"].default_value = srgb("46464C")
    links.new(band.outputs["Result"], surface.inputs["Base Color"])
    links.new(math("SUBTRACT", 1.0, along_y), surface.inputs["Metallic"])
    return mat


# ----------------------------------------------------------------- geometry

def outline(width, height, radius, power=2.3, steps=20):
    """Counter-clockwise rounded rectangle; power > 2 gives the continuous corners of real devices."""
    points = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for step in range(steps + 1):
            angle = radians(start + step * 90 / steps)
            c, s = cos(angle), sin(angle)
            x = copysign(abs(c) ** (2 / power), c) * radius
            y = copysign(abs(s) ** (2 / power), s) * radius
            points.append((sx * (width / 2 - radius) + x, sy * (height / 2 - radius) + y))
    return points


def plate(name, width, height, radius, depth, z, mat, bevel=0.0, segments=6, side=None, parent=None, power=2.3):
    """Slab whose front face sits at `z` and carries 0-1 UVs; `side` colours rim and back."""
    ring = outline(width, height, radius, power)
    n = len(ring)
    loops = [(0.0, 0.0)]
    if bevel:
        loops = [(bevel * (1 - sin(a)), -bevel * (1 - cos(a)))
                 for a in (pi / 2 * (1 - i / segments) for i in range(segments + 1))]
    layers = []
    for inset, dz in loops:
        kx, ky = (width - 2 * inset) / width, (height - 2 * inset) / height
        layers.append([(x * kx, y * ky, z + dz) for x, y in ring])
    # loops run from the flat front (inset = bevel side) to the widest section
    layers = sorted(layers, key=lambda layer: -layer[0][2])
    if depth:
        for layer in reversed([list(l) for l in layers]):
            layers.append([(x, y, 2 * z - depth - vz) for x, y, vz in layer])
    vertices = [v for layer in layers for v in layer]
    faces, materials = [tuple(range(n))], [0]
    for k in range(len(layers) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j))
            materials.append(1 if side else 0)
    if depth:
        last = (len(layers) - 1) * n
        faces.append(tuple(reversed(range(last, last + n))))
        materials.append(1 if side else 0)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    if side:
        mesh.materials.append(side)
    uv = mesh.uv_layers.new(name="Face")
    for polygon, slot in zip(mesh.polygons, materials):
        polygon.material_index = slot
        polygon.use_smooth = len(polygon.vertices) == 4
        for index in polygon.loop_indices:
            x, y, _ = mesh.vertices[mesh.loops[index].vertex_index].co
            uv.data[index].uv = (x / width + 0.5, y / height + 0.5)
    mesh.update()
    return link(bpy.data.objects.new(name, mesh), parent)


def disc(name, radius, depth, location, mat, parent=None, axis="Z"):
    obj = plate(name, radius * 2, radius * 2, radius, depth, 0, mat, bevel=min(radius, depth) * 0.2, segments=3, parent=parent, power=2)
    obj.location = location
    if axis == "Y":
        obj.rotation_euler = (radians(90), 0, 0)
    return obj


# -------------------------------------------------------------------- phone

SCREEN_W = 6.56


def phone(name, screen_path, aspect=2856 / 1280, frame=None, hole=True, emission=1.0, corner=0.8):
    """Modern flagship: titanium frame, 2.5D glass, thin even bezels, punch hole, buttons, rear camera bar."""
    rig = empty(name)
    sw, sh = SCREEN_W, SCREEN_W * aspect
    bw, bh = sw + 0.46, sh + 0.46
    frame = frame or bpy.data.materials.get("Natural titanium") or titanium()
    glass = bpy.data.materials.get("Black glass") or principled("Black glass", "050507", roughness=0.05, specular=0.5)
    rubber = bpy.data.materials.get("Gasket") or principled("Gasket", "08080A", roughness=0.7)
    back = bpy.data.materials.get("Frosted back") or principled("Frosted back", "3B3A45", metallic=0.2, roughness=0.42)
    lens = bpy.data.materials.get("Lens") or principled("Lens", "0B1026", roughness=0.03, coat=1.0)

    plate("Frame", bw, bh, corner + 0.25, 0.82, 0.41, frame, bevel=0.17, segments=10, parent=rig)
    plate("Gasket", bw - 0.085, bh - 0.085, corner + 0.21, 0.05, 0.418, rubber, bevel=0.01, segments=2, parent=rig)
    plate("Front glass", bw - 0.11, bh - 0.11, corner + 0.195, 0.07, 0.447, glass, bevel=0.045, segments=8, parent=rig)
    display = plate("Display", sw, sh, corner, 0, 0.4485, picture(f"{name} screen", screen_path, emission), parent=rig)
    plate("Earpiece", 1.15, 0.045, 0.022, 0.01, 0.4492, rubber, parent=rig).location.y = sh / 2 + 0.09
    if hole:
        y = sh / 2 - 0.25
        disc("Camera hole", 0.15, 0.004, (0, y, 0.4505), rubber, rig)
        disc("Front lens", 0.075, 0.004, (0, y, 0.4522), lens, rig)

    for label, y, length in (("Power", 2.05, 1.15), ("Volume", 4.35, 2.15)):
        key = plate(label, length, 0.23, 0.11, 0.16, 0.08, frame, bevel=0.045, segments=5, parent=rig)
        key.rotation_euler = (0, radians(90), 0)
        key.rotation_euler = (radians(90), 0, radians(90))
        key.location = (bw / 2, y, 0)

    plate("Back glass", bw - 0.11, bh - 0.11, corner + 0.195, 0.06, -0.395, back, bevel=0.03, segments=4, parent=rig)
    bar = plate("Camera bar", 6.1, 1.75, 0.87, 0.22, -0.4, frame, bevel=0.05, segments=5, parent=rig)
    bar.location.y = sh / 2 - 2.1
    for x in (-1.9, -0.35, 1.2):
        disc("Rear lens", 0.6, 0.04, (x, sh / 2 - 2.1, -0.6), lens, rig)

    port = plate("USB-C", 0.88, 0.27, 0.13, 0.02, 0, rubber, parent=rig)
    port.rotation_euler, port.location = (radians(90), 0, 0), (0, -bh / 2 - 0.001, 0)
    for side in (-1, 1):
        for i in range(5):
            disc("Speaker", 0.055, 0.02, (side * (1.2 + i * 0.22), -bh / 2 - 0.001, 0), rubber, rig, axis="Y")
    rig["screen"] = display.name
    return rig


def iphone(name, screen_path, emission=1.0):
    """440x956 pt iPhone: the display and its Dynamic Island match the user's screenshots."""
    rig = phone(name, screen_path, aspect=2868 / 1320, hole=False, emission=emission, corner=0.93)
    pt = SCREEN_W / 440
    black = bpy.data.materials.get("Island") or principled("Island", "000000", roughness=1.0, specular=0.0)
    island = plate("Dynamic Island", 126 * pt, 37 * pt, 18.4 * pt, 0.004, 0.4525, black, parent=rig, power=2)
    island.location.y = SCREEN_W * 2868 / 1320 / 2 - 32.5 * pt
    return rig


def on_screen(rect, width_px=1320, height_px=2868):
    """Centre and size, in the phone's own space, of a pixel rectangle (x0, y0, x1, y1) of its screen."""
    unit = SCREEN_W / width_px
    x0, y0, x1, y1 = rect
    return ((x0 + x1) / 2 * unit - SCREEN_W / 2, height_px * unit / 2 - (y0 + y1) / 2 * unit), ((x1 - x0) * unit, (y1 - y0) * unit)


def seated(name, path, rect, share, depth=0.2, emission=1.0, width_px=1320, height_px=2868):
    """Slab with the exact size and place of a widget on the screen; returns (object, resting x, y)."""
    (x, y), (w, h) = on_screen(rect, width_px, height_px)
    rim = bpy.data.materials.get("Slab rim") or principled("Slab rim", "1B1E30", metallic=0.55, roughness=0.16, coat=1.0)
    face = picture(name, path, emission, roughness=0.12, specular=0.06)
    return plate(name, w, h, h * share, depth, depth / 2, face, bevel=min(0.045, depth * 0.3), segments=6, side=rim, power=2.5), x, y


# ------------------------------------------------------------------ widgets

# file -> (width in cm, height in cm, corner radius as a share of the height)
IOS_PT = 6.25 / 338  # iPhone widget grid (338 pt wide) on the kit's screen
WIDGETS = {
    "ios-bcv": (158, 158, 0.2), "ios-usdt": (158, 158, 0.2), "ios-preset": (158, 158, 0.2),
    "ios-todas": (334, 158, 0.2), "ios-brecha": (334, 158, 0.2), "ios-bloqueo": (174, 88, 0.24),
    "android-bcv": (182.3, 231.7, 0.115), "android-usdt": (182.3, 231.7, 0.115),
    "android-todas": (380.7, 231.7, 0.115), "android-brecha": (380.7, 231.7, 0.115),
}


def widget(name, depth=0.5, scale=1.0, emission=1.0, rim=None, path=None, size=None):
    """Thick polished slab with the real widget capture on its face."""
    width, height, share = size or WIDGETS[name]
    w, h = width * IOS_PT * scale, height * IOS_PT * scale
    rim = rim or bpy.data.materials.get("Slab rim") or principled("Slab rim", "1B1E30", metallic=0.55, roughness=0.16, coat=1.0)
    face = picture(name, path or CAPTURE / f"widgets/{name}.png", emission, roughness=0.12, specular=0.06)
    return plate(name, w, h, h * share, depth, depth / 2, face, bevel=min(0.07 * scale, depth * 0.3), segments=8, side=rim, power=2.5)


def icon(size=2.6, depth=0.55):
    """The real app icon (1024 px, 26 % corners) as a slab."""
    rim = principled("Icon rim", "20242E", metallic=0.6, roughness=0.18, coat=1.0)
    face = picture("App icon", ICON, 1.0, roughness=0.14, specular=0.12)
    return plate("App icon", size, size, size * 0.268, depth, depth / 2, face, bevel=0.06, segments=8, side=rim, power=2.15)


# --------------------------------------------------------------- type, studio

def words(text, size, mat, extrude=0.22, bevel=0.025):
    """One object per glyph, laid out on the font's own metrics and centred on x = 0."""
    font = bpy.data.fonts.load(str(FONT), check_existing=True)

    def curve(body):
        data = bpy.data.curves.new(body, "FONT")
        data.body, data.font, data.size = body, font, size
        data.extrude, data.bevel_depth, data.bevel_resolution = extrude, bevel, 4
        data.resolution_u = 24
        data.materials.append(mat)
        return bpy.data.objects.new(body, data)

    def advance(body):
        probe = link(curve(body + "|"))
        bpy.context.view_layer.update()
        width = probe.dimensions.x
        bpy.data.objects.remove(probe)
        return width

    base = advance("")
    offsets = [advance(text[:i]) - base for i in range(len(text) + 1)]
    letters = []
    for i, glyph in enumerate(text):
        if glyph == " ":
            continue
        obj = link(curve(glyph))
        obj.location.x = offsets[i] - offsets[-1] / 2
        letters.append(obj)
    return letters


def softbox(location, target, size, power, color, camera_visible=False):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", *size
    data.energy, data.color = power, srgb(color)[:3]
    light = link(bpy.data.objects.new("Softbox", data))
    light.location = location
    light.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    light.visible_camera = camera_visible
    return light


def studio(world="B9B4D6", strength=0.35):
    """Neutral key, lavender and amber strips: the brand's purple and gold only live in the light."""
    background = bpy.context.scene.world.node_tree.nodes.get("Background") if bpy.context.scene.world.use_nodes else None
    if background is None:
        bpy.context.scene.world.use_nodes = True
        background = bpy.context.scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = srgb(world)
    background.inputs["Strength"].default_value = strength
    key = softbox((-16, 20, 20), (0, 0, 0), (16, 10), 4600, "FFFFFF")
    key.visible_glossy = False  # lights the shapes without washing out the app on the glass
    softbox((-9, 26, 9), (0, 4, 0), (7, 2.2), 420, "EDE8FF")  # thin streak that says "glass"
    softbox((-17, 0, 3), (0, 0, 0), (2.5, 24), 2600, "C9BBFF")
    softbox((17, 3, 2), (0, 0, 0), (2.5, 24), 2600, "FFF4E6")
    softbox((0, -20, 10), (0, 0, 0), (18, 4), 900, "E7DEFF")


def camera(location, target, lens=70, focus=None, fstop=4.0, roll=0.0):
    data = bpy.data.cameras.new("Camera")
    data.lens, data.sensor_width, data.sensor_fit = lens, 36, "AUTO"
    data.clip_end = 1000
    obj = link(bpy.data.objects.new("Camera", data))
    obj.location = location
    rotation = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y")
    obj.rotation_euler = rotation.to_euler()
    obj.rotation_euler.rotate_axis("Z", radians(roll))
    if focus is not None:
        data.dof.use_dof = True
        data.dof.focus_distance = (Vector(focus) - Vector(location)).length
        # centimetre scene: divide so the blur matches a real lens looking at a real phone
        data.dof.aperture_fstop = fstop
    bpy.context.scene.camera = obj
    return obj


def shadow_wall(z=-9.0):
    """Catches a soft shadow for the light edition; invisible on the dark one."""
    mat = principled("Shadow wall", "FFFFFF", roughness=1.0)
    wall = plate("Shadow wall", 200, 200, 1, 0, z, mat)
    wall.is_shadow_catcher = True
    return wall


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
