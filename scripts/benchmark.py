"""Run serial Cycles probes in a background Blender process."""
from pathlib import Path
import json
import time
import bpy

ROOT = Path(__file__).resolve().parents[1]
scene = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
devices = [d.name for d in prefs.devices if d.use]
if not devices:
    raise RuntimeError("No OptiX device")
out = ROOT / "renders/preflight"
results = {"device": devices, "proxy_faces": 200000, "view": scene.view_settings.view_transform, "times_s": {}}
for name, pct, samples, threshold in [
        ("cube",50,128,.03),("proxy",50,128,.03),("proxy_full",100,128,.03),
        ("proxy_hook",100,512,.01)]:
    scene.objects["Cube benchmark"].hide_render = name != "cube"
    for obj in scene.objects:
        if obj.get("probe"):
            obj.hide_render = name == "cube"
    scene.render.resolution_percentage = pct
    scene.cycles.samples, scene.cycles.adaptive_threshold = samples, threshold
    scene.render.filepath = str(out / (name+".png"))
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    results["times_s"][name] = round(time.perf_counter()-start,3)
    if name == "proxy_hook":
        times = results["times_s"]
        results["proxy_sequence_hours"] = (360*times["proxy_full"] + 24*times[name])/3600
    (ROOT / "board/benchmark.json").write_text(json.dumps(results, indent=2))
    print(name,results["times_s"][name], flush=True)
