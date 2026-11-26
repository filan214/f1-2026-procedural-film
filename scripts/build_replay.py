"""Bake the simulation, cameras and physical tunnel into the portable film scene."""
import sys
from pathlib import Path
import json
import numpy as np
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from film_state import Cycle
from animation import drive,cameras
import tunnel


def build():
    scene=bpy.context.scene
    cy=Cycle()
    if abs(float(cy.v["strip_phase_m"][20])-cy.value("s_m",20)%cy.spacing)>1e-5:
        raise ValueError("Export the revised strip spacing in cycle.npz before baking.")
    class CachedCar:
        pass
    car=CachedCar()
    car.hinges=json.loads((ROOT/"board/asset.json").read_text())["hinges"]
    car.objects=[o for o in scene.objects if o.get("part_id")]
    for obj in car.objects:
        obj.data.materials.clear()
    bpy.data.orphans_purge(do_recursive=True)
    from materials import make_materials
    mats=make_materials()
    for obj in car.objects:
        obj.data.materials.append(mats[obj["material_id"]])
    car.rigs={o.name:o for o in scene.objects if o.type=="EMPTY"}
    car.rigs["chassis"]=car.rigs["Chassis motion"]
    cloud=[]
    for obj in car.objects:
        mesh=obj.data
        co=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get("co",co)
        pts=co.reshape(-1,3)
        cloud.append(pts[::max(1,len(pts)//160)].copy())
        cloud.append(pts[np.r_[np.argmin(pts,axis=0),np.argmax(pts,axis=0)]].copy())
    world=tunnel.build(cy)
    drive(car,world,cy)
    cameras(np.vstack(cloud))
    scene.render.engine="CYCLES"
    scene.render.resolution_x,scene.render.resolution_y=1080,1920
    scene.render.resolution_percentage=100
    scene.render.fps=30
    scene.render.fps_base=1.
    scene.frame_start,scene.frame_end=0,383
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.color_depth="16"
    scene.render.image_settings.compression=24
    scene.render.use_motion_blur=True
    scene.render.motion_blur_shutter=.50
    scene.cycles.device="GPU"
    scene.cycles.samples=128
    scene.cycles.adaptive_threshold=.03
    scene.cycles.use_denoising=True
    scene.cycles.denoiser="OPTIX"
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.max_bounces=8
    scene.cycles.transparent_max_bounces=64
    scene.cycles.seed=1624
    scene.cycles.use_animated_seed=False
    scene.view_settings.view_transform="Khronos PBR Neutral"
    scene.view_settings.exposure=-1
    scene.render.filepath="//../renders/raw/"
    scene.frame_set(0)
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
    bpy.context.preferences.filepaths.save_version=0
    scene["strip_spacing_m"]=cy.spacing
    scene["strip_spacing_to_maximum_advance"]=cy.ratio
    scene["paired_stations_per_sector"]=cy.strips
    scene["simulation_seconds_per_film_second"]=cy.k
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"deliver/Mode Switch.blend"),compress=True)
    print(f"Saved replay: {len(car.objects)} meshes, {cy.strips} strips/sector, {cy.spacing:.5f} m, ratio {cy.ratio:.5f}")


if __name__=="__main__":
    build()
