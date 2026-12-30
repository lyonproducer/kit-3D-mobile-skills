"""Render one small frame with the same GPU selection as the kit."""
import importlib.util
from pathlib import Path

import bpy

root = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("kit", root / "kit-3d" / "kit.py")
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)
scene = kit.reset(samples=8)
prefs = bpy.context.preferences.addons["cycles"].preferences
print("GPU_SELECTED:", ", ".join(f"{device.name} ({device.type})" for device in prefs.devices if device.use))
scene.render.resolution_x = scene.render.resolution_y = 128
bpy.ops.mesh.primitive_cube_add()
bpy.ops.object.camera_add(location=(4, -4, 3), rotation=(1.1, 0, 0.78))
scene.camera = bpy.context.object
bpy.ops.object.light_add(type="AREA", location=(2, -3, 5))
bpy.context.object.data.energy = 500
output = root / "output" / "gpu-smoke.png"
output.parent.mkdir(exist_ok=True)
scene.render.filepath = str(output)
bpy.ops.render.render(write_still=True)
assert output.is_file() and output.stat().st_size > 0
print(f"GPU_SMOKE_OK: {output}")
