import json
import zlib
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[1]


def empty(name,loc=(0,0,0)):
    obj=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=loc
    obj.empty_display_size=.1
    return obj


def poly_mesh(name,vertices,faces,smooth):
    vertices=np.ascontiguousarray(vertices,dtype=np.float32).reshape(-1,3)
    try:
        indices=np.asarray(faces,dtype=np.int32)
    except ValueError:
        indices=None
    if indices is not None and indices.ndim==2:
        starts=np.arange(len(indices),dtype=np.int32)*indices.shape[1]
        flat=indices.ravel()
    else:
        lengths=np.fromiter(map(len,faces),dtype=np.int32,count=len(faces))
        if lengths.min()<3:
            raise ValueError(f"Invalid face in {name}")
        starts=np.r_[np.int32(0),np.cumsum(lengths[:-1],dtype=np.int32)]
        flat=np.concatenate([np.asarray(face,dtype=np.int32) for face in faces])
    mesh=bpy.data.meshes.new(name)
    mesh.vertices.add(len(vertices))
    mesh.vertices.foreach_set("co",vertices.ravel())
    mesh.loops.add(len(flat))
    mesh.loops.foreach_set("vertex_index",flat)
    mesh.polygons.add(len(starts))
    mesh.polygons.foreach_set("loop_start",starts)
    if smooth:
        mesh.polygons.foreach_set("use_smooth",np.ones(len(starts),dtype=bool))
    mesh.update(calc_edges=True)
    return mesh


class Car:
    def __init__(self,mats):
        self.d=json.loads((ROOT/"sim/dimensions.json").read_text())
        self.parts=json.loads((ROOT/"board/parts.json").read_text())
        self.mats=mats
        self.hinges={}
        self.objects=[]
        self.rigs={"chassis":empty("Chassis motion")}
        self.cloud=[]

    def mesh(self,name,part_id,vertices,faces,material,rig="chassis",smooth=True,onpath=None):
        data=poly_mesh(name,vertices,faces,smooth)
        grp=self.parts[part_id]
        obj=bpy.data.objects.new(name,data)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(self.mats[material])
        for key,value in grp.items():
            obj[key]=value
        if onpath is not None:
            obj["onpath"]=int(onpath)
        obj["part_id"],obj["rig"],obj["material_id"]=part_id,rig,material
        obj["seed"]=zlib.crc32(name.encode()) & 0x7fffffff
        obj["st"]=0.
        obj["field_v"]=0.
        obj["laser_y"]=3.
        obj["laser_alpha"]=0.
        obj["disc_c"]=250.
        # Outer skins and the monocoque ghost in field view to expose the rear route.
        obj["field_transparency"]={ "B04":.52,"B05":.80,"B06":.83,"B07":.83,"B08":.90,
                                    "B09":.66,"B31":.64,"B46":.54,"B39":.37 }.get(part_id,.08)
        obj.cycles.use_deform_motion=False
        obj.cycles.motion_steps=4 if rig.startswith("wheel_") else 2
        arr=np.asarray(vertices).reshape(-1,3)
        self.cloud.append(arr[::max(1,len(arr)//140)].astype(float))
        self.objects.append(obj)
        return obj

    def rig(self):
        self.origins={"chassis":(0,0,0)}
        for label,pivot in self.hinges.items():
            self.rigs[label]=empty(label,pivot)
            self.rigs[label].parent=self.rigs["chassis"]
            self.origins[label]=pivot
        for corner in ("fl","fr","rl","rr"):
            axle="front" if corner[0]=="f" else "rear"
            w=self.d["wheels"][axle]
            x=w["wheel_centre_x_abs_m"]*(-1 if corner[1]=="l" else 1)
            pivot=(x,self.d[axle+"_axle_y_m"],w["wheel_centre_z_m"])
            carrier=empty("steer_"+corner,pivot)
            spinner=empty("wheel_"+corner)
            spinner.parent=carrier
            for label,obj in (("steer_"+corner,carrier),("wheel_"+corner,spinner)):
                self.rigs[label]=obj
                self.origins[label]=pivot
        for obj in self.objects:
            rig=obj["rig"]
            obj.parent=self.rigs[rig]
            obj.matrix_parent_inverse=Matrix.Translation(-np.array(self.origins[rig],dtype=float))
        return np.vstack(self.cloud)
