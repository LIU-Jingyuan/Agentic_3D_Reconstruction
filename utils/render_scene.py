import os
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
source_path = Path(args[0]).resolve()
render_path = Path(args[1]).resolve()
width = int(args[2])
height = int(args[3])

render_path.parent.mkdir(parents=True, exist_ok=True)

# Each candidate is a complete reconstruction.
bpy.ops.wm.read_factory_settings(use_empty=True)

source = source_path.read_text(encoding="utf-8")
exec(compile(source, str(source_path), "exec"), {"__name__": "__main__"})

scene = bpy.context.scene
if scene.camera is None:
    raise RuntimeError("The scene program must create and assign a camera.")

scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.seed = 0

backend = os.environ.get("RENDER_DEVICE", "CPU")
scene.cycles.device = "CPU"

if backend != "CPU":
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = backend
    preferences.get_devices()

    matching_devices = [
        device for device in preferences.devices
        if device.type == backend
    ]
    if not matching_devices:
        raise RuntimeError(f"No Cycles device found for {backend}")

    for device in preferences.devices:
        device.use = device.type == backend

    scene.cycles.device = "GPU"

scene.render.resolution_x = width
scene.render.resolution_y = height
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False

scene.view_settings.view_transform = "Standard"
scene.render.filepath = str(render_path)

bpy.ops.render.render(write_still=True)

# Overwrite the scene without retaining .blend1 backup files.
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(render_path.parent / "scene.blend")
)