"""Bake sampled transforms into native, seekable Blender actions."""
import math
import bpy
import numpy as np
from mathutils import Vector
from asset import empty
from film_state import N,pass_at


def curves(obj,times,channels,interpolation="LINEAR"):
    anim=obj.animation_data_create()
    action=bpy.data.actions.new(f"{obj.name} · cycle")
    slot=action.slots.new(obj.id_type,obj.name)
    strip=action.layers.new("Frame table").strips.new(type="KEYFRAME")
    bag=strip.channelbags.new(slot)
    anim.action=action
    anim.action_slot=slot
    mode=bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[interpolation].value
    for path,values in channels.items():
        a=np.asarray(values,dtype=float).reshape(len(times),-1)
        for axis in range(a.shape[1]):
            fc=bag.fcurves.new(data_path=path,index=axis)
            fc.keyframe_points.add(len(times))
            coords=np.column_stack((times,a[:,axis])).astype(np.float32)
            fc.keyframe_points.foreach_set("co",coords.ravel())
            fc.keyframe_points.foreach_set("interpolation",np.full(len(times),mode,dtype=np.uint8))
            fc.update()


def bind(obj,prop,ctl,source):
    curve=obj.driver_add(f'["{prop}"]')
    driver=curve.driver
    driver.type="AVERAGE"
    var=driver.variables.new()
    var.type="SINGLE_PROP"
    var.targets[0].id=ctl
    var.targets[0].data_path=f'["{source}"]'


def drive(car,world,cy):
    # The outer keys include shutter windows on both sides of the virtual check frame.
    times=np.array([f+sub for f in range(-1,N+2) for sub in [-.25,0,.25]])
    sample=lambda key:np.array([cy.value(key,f) for f in times])
    zero=np.zeros(len(times))
    xyz=lambda x,y,z:np.column_stack((x,y,z))
    ctl=empty("Simulation")
    degrees=np.pi/180.
    props={"laser_y":sample("laser_y_m"),"laser_alpha":sample("laser_alpha"),"disc_c":sample("brake_temp_c")}
    for pos in sorted({float(o["pathpos"]) for o in car.objects if o["onpath"]}):
        props[f"path_{round(1000*pos)}"]=[cy.field(pos,f) for f in times]
    for name in props:
        ctl[name]=0.
    curves(ctl,times,{f'["{key}"]':v for key,v in props.items()})
    flags=empty("Replay pass")
    flags["st"]=0.
    flags_times=np.arange(-1,N+2)
    curves(flags,flags_times,{'["st"]':[pass_at(t) for t in flags_times]},"CONSTANT")
    curves(car.rigs["chassis"],times,{"location":xyz(zero,zero,sample("heave_m")),
        "rotation_euler":xyz(sample("pitch_deg")*degrees,sample("roll_deg")*degrees,zero)})
    for name in car.hinges:
        rear=name=="flap_rear"
        rotation=-(sample("rear_flap_deg" if rear else "front_flap_deg")-(7 if rear else 4))*degrees
        curves(car.rigs[name],times,{"rotation_euler":xyz(rotation,zero,zero)})
    for corner in ("fl","fr","rl","rr"):
        steer=sample("steer_"+corner+"_deg")*degrees if corner[0]=="f" else zero
        curves(car.rigs["steer_"+corner],times,{"rotation_euler":xyz(zero,zero,steer)})
        curves(car.rigs["wheel_"+corner],times,{"rotation_euler":xyz(-sample("wheel_"+corner+"_rad"),zero,zero)})
    lift=sample("shell_lift_m")/.062
    for o in car.objects:
        bind(o,"st",flags,"st")
        bind(o,"laser_y",ctl,"laser_y")
        bind(o,"laser_alpha",ctl,"laser_alpha")
        lowest_y=min(v[1] for v in o.bound_box)-.12
        hide=o.driver_add("hide_render").driver
        hide.type="SCRIPTED"
        for varname,owner,prop in (("st",flags,"st"),("alpha",ctl,"laser_alpha"),("plane",ctl,"laser_y")):
            var=hide.variables.new()
            var.name=varname
            var.type="SINGLE_PROP"
            var.targets[0].id=owner
            var.targets[0].data_path=f'["{prop}"]'
        hide.expression=f"st == 1 and alpha > 0.9999 and plane < {lowest_y:.6f}"
        if o["onpath"]:
            bind(o,"field_v",ctl,f"path_{round(1000*o['pathpos'])}")
        if o["material_id"]=="brake":
            bind(o,"disc_c",ctl,"disc_c")
        if any(o["lift"]):
            curves(o,times,{"location":lift[:,None]*np.array(o["lift"],float)})
    loc,rot=[],[]
    for f in times:
        p,heading=cy.track(f)
        c,s=math.cos(heading),math.sin(heading)
        loc.append((-c*p[0]-s*p[1],s*p[0]-c*p[1],0))
        rot.append((0,0,-heading))
    curves(world,times,{"location":loc,"rotation_euler":rot})
    return ctl


def aim_vector(direction):
    if abs(direction[0])+abs(direction[1])<.000001:
        return (0.,0.,0.)
    return tuple((-Vector(direction)).to_track_quat("-Z","Y").to_euler())


class CameraFit:
    def __init__(self,points):
        self.points=points
        self.center=np.array([0.,.245,.40])

    def make(self,name,start,end,direction,finish=None,plan=False,push=0):
        cam=bpy.data.cameras.new(name)
        obj=bpy.data.objects.new(name,cam)
        bpy.context.scene.collection.objects.link(obj)
        cam.type="ORTHO" if plan else "PERSP"
        cam.sensor_fit="VERTICAL"
        cam.sensor_height=36.
        cam.lens=42.
        cam.clip_end=1800
        cam.clip_start=.035
        aspect=1080/1920
        aim=self.center.copy()
        src=np.asarray(direction,dtype=float)
        def orientation(d):
            d=d/np.linalg.norm(d)
            right=np.array([1.,0,0]) if abs(d[2])>.999999 else np.cross([0,0,1],d)/np.linalg.norm(np.cross([0,0,1],d))
            return np.vstack([right,np.cross(d,right),d])
        m=orientation(src)
        if plan:
            aim[:2]=.5*(np.max(self.points[:,:2],axis=0)+np.min(self.points[:,:2],axis=0))
            # Ortho scale in VERTICAL fit is the vertical aperture.
            cam.ortho_scale=max(np.ptp(self.points[:,1])/.80,np.ptp(self.points[:,0])/(aspect*.91))
            cam.shift_y=-70/1920
            dist=9.
        else:
            dist=6.
            for _ in range(6):
                projected=(self.points-aim)@m.T
                uv=projected[:,:2]*cam.lens/(cam.sensor_height*(dist-projected[:,2,None]))
                mid=(uv.max(axis=0)+uv.min(axis=0))*.5
                aim+=m[:2].T@(mid*cam.sensor_height*dist/cam.lens)
                scale=max(np.ptp(uv[:,0])/(aspect*.90),np.ptp(uv[:,1])/.79)
                dist*=1+(scale-1)*.70
            cam.shift_y=-70/1920
        times=np.arange(start-1.,end+1.5,.25)
        locations,angles,scales=[],[],[]
        prev=None
        for t in times:
            u=np.clip((t-start)/max(1,end-start),0,1)
            u=u*u*(3-2*u)
            d=src if finish is None else (1-u)*src+u*np.asarray(finish)
            d=d/np.linalg.norm(d)
            locations.append(aim+d*dist*(1+u*push if not plan else 1))
            rot=list(aim_vector(d))
            if prev is not None:
                for j in range(3):
                    rot[j]=prev[j]+math.remainder(rot[j]-prev[j],math.tau)
            angles.append(rot)
            prev=rot
            factor=(1+push*u)/(1+push) if name=="Plan · exit" else 1+push*u
            scales.append(cam.ortho_scale*factor)
        curves(obj,times,{"location":locations,"rotation_euler":angles})
        if plan and push:
            curves(cam,times,{"ortho_scale":scales})
        return obj


def cameras(points):
    fit=CameraFit(points)
    make=fit.make
    cams=[
          (0,make("Plan · hook",0,24,(0,0,1),plan=True)),
          (24,make("Plan · superclip",24,48,(0,0,1),plan=True,push=-.038)),
          (48,make("Front · actuation",48,60,(.42,1,.29))),
          (60,make("Front · section track",60,120,(.48,1,.34),finish=(.60,.87,.36),push=.07)),
          (120,make("Plan · apex",120,180,(0,0,1),plan=True)),
          (180,make("Rear · power",180,252,(.43,-1,.33),push=-.025)),
          (252,make("Rear · actuation",252,276,(-.36,-1,.26))),
          (276,make("Plan · exit",276,336,(0,0,1),plan=True,push=.045)),
          (336,make("Plan · clean",336,385,(0,0,1),plan=True))]
    scene=bpy.context.scene
    for f,cam in cams:
        scene.timeline_markers.new(cam.name,frame=f).camera=cam
    scene.camera=cams[0][1]
    return cams
