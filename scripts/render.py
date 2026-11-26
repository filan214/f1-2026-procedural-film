"""Serial GPU renderer. Each image can be regenerated from a frame and the baked scene."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))


def render():
    parser=argparse.ArgumentParser()
    parser.add_argument("--stage",choices=["lookdev","contact","extremes","production","stills","probe"])
    parser.add_argument("--track",action="store_true")
    parser.add_argument("--track2d",action="store_true")
    parser.add_argument("--frames",type=int,nargs="+")
    parser.add_argument("--force",action="store_true",help="Replace already rendered frames in this stage.")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.track or args.track2d:
        from track import export
        export(args.track,args.track2d)
    if not args.stage:
        return
    p=bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type="OPTIX"
    p.get_devices()
    for dev in p.devices:
        dev.use=dev.type=="OPTIX"
    if not any(d.use for d in p.devices):
        raise RuntimeError("The OptiX GPU is unavailable.")
    scene=bpy.context.scene
    scene.render.use_persistent_data=True
    scene.render.dither_intensity=0
    log=ROOT/"board/render-times.jsonl"
    def image(path,frame,pct,samples,threshold,force=False):
        path.parent.mkdir(parents=True,exist_ok=True)
        current=path.exists() and path.stat().st_mtime_ns>=Path(bpy.data.filepath).stat().st_mtime_ns
        if current and not (force or args.force):
            return
        scene.render.resolution_percentage=pct
        scene.cycles.samples=samples
        scene.cycles.adaptive_threshold=threshold
        tmp=path.with_suffix(".partial.png")
        scene.render.filepath=str(tmp)
        start=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        tmp.replace(path)
        duration=time.perf_counter()-start
        with log.open("a",encoding="utf-8") as f:
            f.write(json.dumps({"stage":args.stage,"file":str(path.relative_to(ROOT)),"frame":frame,"pct":pct,
                                "samples":samples,"threshold":threshold,"seconds":duration})+"\n")
        print(f"{path.name} {duration:.2f} s",flush=True)
    if args.stage=="lookdev":
        flags,values=scene.objects["Replay pass"],scene.objects["Simulation"]
        for marker in list(scene.timeline_markers):
            scene.timeline_markers.remove(marker)
        a1,a2=flags.animation_data.action,values.animation_data.action
        for mode,frame in [("straight",40),("corner",204)]:
            flags.animation_data.action=a1
            values.animation_data.action=a2
            scene.frame_set(frame)
            saved={key:values[key] for key in values.keys()}
            flags.animation_data.action=None
            values.animation_data.action=None
            for key,x in saved.items():
                values[key]=x
            values["laser_y"],values["laser_alpha"]=-.38,1.
            for view,camera in [("plan","Plan · hook"),("front","Front · actuation"),("rear","Rear · power")]:
                scene.camera=scene.objects[camera]
                for st,label in enumerate(("solid","section","field")):
                    flags["st"]=float(st)
                    flags.update_tag()
                    values.update_tag()
                    bpy.context.view_layer.update()
                    image(ROOT/f"renders/lookdev/{mode}_{view}_{label}.png",frame,50,128,.03)
        return
    frames={"contact":range(0,384,6),"extremes":[0,48,90,150,210,252,370],
            "production":range(385),"stills":[0,48,90,210,370],"probe":[0,40,90,150,210,252,370]}[args.stage]
    for f in args.frames or frames:
        scene.frame_set(f)
        hook=f%384<24
        samples,threshold=(512,.01) if hook else (128,.03)
        pct=100
        if args.stage=="production":
            path=ROOT/("renders/check" if f==384 else "renders/raw")/f"{f:04d}.png"
        elif args.stage=="stills":
            scene.render.resolution_x,scene.render.resolution_y=2160,3840
            path=ROOT/"renders/stills"/f"{f:04d}.png"
            samples,threshold=512,.01
        else:
            path=ROOT/"renders"/args.stage/f"{f:04d}.png"
            pct={"contact":20,"extremes":50,"probe":100}[args.stage]
            if args.stage=="contact":
                samples,threshold=20,.08
        image(path,f,pct,samples,threshold)


if __name__=="__main__":
    render()
