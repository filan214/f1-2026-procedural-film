import json
import math
import numpy as np
import bpy
from film_state import ROOT,Cycle,pass_at


def project(h,m):
    clip=h@m.T
    ndc=clip[:,:2]/clip[:,3,None]
    return (ndc*np.array([.5,-.5])+.5)*np.array([1080.,1920.])


def export(track,track2d):
    cy=Cycle()
    scene=bpy.context.scene
    pts={}
    for o in scene.objects:
        if not o.get("part_id"):
            continue
        a=np.empty(len(o.data.vertices)*3,dtype=np.float32)
        o.data.vertices.foreach_get("co",a)
        a=a.reshape(-1,3)
        # Include axial extrema in addition to a deterministic mesh subsample.
        p=np.vstack((a[::max(1,len(a)//384)],a[a.argmin(axis=0)],a[a.argmax(axis=0)]))
        pts[o.name]=np.c_[p,np.ones(len(p))]
    timeline,tracking={},{}
    for f in range(385):
        scene.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        c=scene.camera
        cm=np.array(c.matrix_world.inverted())
        m=np.array(c.calc_matrix_camera(graph,x=1080,y=1920))@cm
        sample=f%384
        record={"camera":c.name,"pass":pass_at(f),"frame":f,
                "sim":{key:series[sample].item() for key,series in cy.v.items()}}
        if f==384:
            record["sim"]=cy.end
        timeline[str(f)]=record
        if not track2d:
            continue
        parts={}
        for name,h in pts.items():
            o=scene.objects[name]
            wm=np.array(o.matrix_world)
            xy=project(h,m@wm)
            center=h.mean(axis=0)@wm.T
            depth=-(cm@center)[2]
            lo,hi=xy.min(axis=0),xy.max(axis=0)
            bounds=[*lo,*hi]
            anchor=project(center[None,:],m)[0]
            scan_point=None
            if pass_at(f)==1:
                world=h@wm.T
                delta=world[:,1]-cy.value("laser_y_m",f)
                candidate=np.where(delta<=.005)[0]
                if len(candidate):
                    k=candidate[delta[candidate].argmax()]
                    scan_point=(abs(delta[k]),world[k,1],xy[k])
            pid=o["part_id"]
            if pid not in parts:
                parts[pid]={"box":bounds,"depth":depth,"field":float(o["field_v"]),"onpath":int(o["onpath"]),
                            "scan_y":[center[1],center[1]],"anchor_total":anchor.copy(),"component_count":1}
            else:
                part=parts[pid]
                old=part["box"]
                part["box"]=[min(old[0],lo[0]),min(old[1],lo[1]),max(old[2],hi[0]),max(old[3],hi[1])]
                part["depth"]=min(part["depth"],depth)
                part["scan_y"]=[min(part["scan_y"][0],center[1]),max(part["scan_y"][1],center[1])]
                part["anchor_total"]+=anchor
                part["component_count"]+=1
                if o["onpath"]:
                    part["field"]=float(o["field_v"])
            if scan_point is not None and scan_point[0]<parts[pid].get("section_gap_m",1e8):
                parts[pid]["section_gap_m"]=round(float(scan_point[0]),5)
                parts[pid]["section_y"]=round(float(scan_point[1]),5)
                parts[pid]["section_anchor"]=scan_point[2].round(3).tolist()
        for p in parts.values():
            p["box"]=[round(float(v),3) for v in p["box"]]
            p["depth"]=round(float(p["depth"]),4)
            p["anchor"]=(p.pop("anchor_total")/p.pop("component_count")).round(3).tolist()
            p["reference_y_m"]=float(np.mean(p["scan_y"]))
        record2={"parts":parts,"camera":c.name,"pass":record["pass"]}
        if f in [0,1,382,383,384]:
            landmarks={}
            def landmark(name,world):
                landmarks[name]=project(np.array([world]),m)[0].tolist()
            for label,rig,p in [("nose","Chassis motion",(0,2.70,.22,1)),
                               ("rear flap","flap_rear",(0,-.07,0,1))]:
                landmark(label,np.array(scene.objects[rig].matrix_world)@p)
            for corner in ("fl","fr","rl","rr"):
                landmark("wheel "+corner,np.array(scene.objects["wheel_"+corner].matrix_world)@[0,.209,0,1])
            station=(cy.length if f>300 else 0)+.42*cy.spacing
            pos,head=cy.station(station)
            for side in [-1,1]:
                xy=pos+side*1.52*np.array([math.cos(head),math.sin(head)])
                landmark("strip "+str(side),np.array(scene.objects["Tunnel world"].matrix_world)@[*xy,.001,1])
            record2["seam"]=landmarks
        tracking[str(f)]=record2
    if track:
        (ROOT/"board/track.json").write_text(json.dumps(timeline,separators=(",",":")))
    if track2d:
        (ROOT/"board/track2d.json").write_text(json.dumps(tracking,separators=(",",":")))
    scene.frame_set(0)
