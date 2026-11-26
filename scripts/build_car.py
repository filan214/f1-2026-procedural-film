"""Assemble the procedural car through the dedicated Blender MCP session."""
import json
from pathlib import Path
import sys
import time
import traceback
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))


def build():
    import asset,body,mechanics,materials
    import importlib,mechanics_geometry
    for module in (mechanics_geometry,body,mechanics,materials,asset):
        importlib.reload(module)
    start=time.perf_counter()
    state=ROOT/"board/build-status.json"
    try:
        path=Path(bpy.data.filepath).resolve()
        if not path.is_relative_to(ROOT):
            raise RuntimeError("Build requires the dedicated project scene.")
        bpy.context.preferences.filepaths.save_version=0
        for obj in list(bpy.context.scene.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.orphans_purge(do_recursive=True)
        car=asset.Car(materials.make_materials())
        for module in (body,mechanics):
            state.write_text(json.dumps({"building":module.__name__}))
            module.build(car)
        car.rig()
        # Smooth the curved carbon skins, wing sections and tyre shoulders at the stills' resolution.
        total=sum(len(obj.data.vertices) for obj in car.objects)
        candidates=sorted((o for o in car.objects if o["material_id"] in ("carbon","rubber","helmet","visor","satin")
                          and len(o.data.vertices)>550),key=lambda o:-len(o.data.vertices))
        graph=bpy.context.evaluated_depsgraph_get()
        for o in candidates:
            if total>=4_050_000:
                break
            old=o.data
            sub=o.modifiers.new("Hero surface refinement","SUBSURF")
            sub.levels=sub.render_levels=1
            sub.boundary_smooth="PRESERVE_CORNERS"
            graph.update()
            refined=bpy.data.meshes.new_from_object(o.evaluated_get(graph),depsgraph=graph)
            o.modifiers.remove(sub)
            o.data=refined
            total+=len(refined.vertices)-len(old.vertices)
            if old.users==0:
                bpy.data.meshes.remove(old)
        (ROOT/"renders/cache").mkdir(exist_ok=True,parents=True)
        wanted=set(car.parts)
        found=set(obj["part_id"] for obj in car.objects)
        report={"mesh_objects":len(car.objects),"vertices":sum(len(obj.data.vertices) for obj in car.objects),
                "polygons":sum(len(obj.data.polygons) for obj in car.objects),"assembly_ids":sorted(found),
                "missing_assembly_ids":sorted(wanted-found),"hinges":{k:list(v) for k,v in car.hinges.items()}}
        (ROOT/"board/asset.json").write_text(json.dumps(report,indent=2))
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"renders/cache/car.blend"),compress=True)
        state.write_text(json.dumps({"complete":True,"seconds":time.perf_counter()-start,**report},indent=2))
    except Exception:
        state.write_text(json.dumps({"error":traceback.format_exc()},indent=2))
    return None


if __name__=="__main__":
    if bpy.app.background:
        build()
    else:
        (ROOT/"board/build-status.json").write_text('{"queued":true}')
        bpy.app.timers.register(build,first_interval=.25)
        print("Scheduled local procedural assembly.")
