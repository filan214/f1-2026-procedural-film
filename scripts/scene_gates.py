"""Measure tracking, cut, loop and rear-energy gates on the saved replay without rendering."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
CORNERS = ("fl","fr","rl","rr")
SEAM = ((382,383),(383,384),(384,0),(383,0),(0,1))
EDGE = ("left","top","right","bottom")
FRAME_COUNT = 384


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rounded(x):
    a=np.asarray(x,dtype=float)
    return float(np.round(a,6)) if a.ndim==0 else a.round(6).tolist()


def bands(frames):
    frames=np.asarray(frames,dtype=int)
    if not len(frames): return []
    return [[int(chunk[0]),int(chunk[-1])] for chunk in np.split(frames,np.flatnonzero(np.diff(frames)>1)+1)]


def mesh_snapshot(folder):
    import bpy
    scene=bpy.context.scene
    obj=sorted((o for o in scene.objects if o.get("part_id")),key=lambda o:o.name)
    meshes={}
    metadata=[]
    for i,o in enumerate(obj):
        pattributes={k:o[k] for k in ("part_id","rig","onpath","pathpos","material_id","grp","field_transparency")}
        pattributes.update(name=o.name,lift=list(o["lift"]),modifier_count=len(o.modifiers))
        metadata.append(pattributes)
        v=np.empty(len(o.data.vertices)*3,np.float32)
        o.data.vertices.foreach_get("co",v)
        meshes[str(i)]=v.reshape(-1,3)
    np.savez(folder/"geometry.npz",**meshes)
    del meshes
    def source_chain(socket,depth=0):
        if not socket.is_linked: return float(socket.default_value) if hasattr(socket,"default_value") and isinstance(socket.default_value,(float,int)) else None
        link=socket.links[0]
        node=link.from_node
        if node.type=="ATTRIBUTE": return {"object_attribute":node.attribute_name,"type":node.attribute_type}
        if node.type=="GROUP_INPUT": return {"group_input":link.from_socket.name}
        if node.type=="MATH" and depth<8:
            count=1 if node.operation in ("ABSOLUTE","EXPONENT") else 2
            return [node.operation,*[source_chain(p,depth+1) for p in list(node.inputs)[:count]]]
        return {"node":node.bl_idname,"label":node.label}
    group=bpy.data.node_groups["ModeSwitch"]
    mix=[n for n in group.nodes if n.type=="MIX_SHADER" and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.type=="ADD_SHADER"]
    thermal=bpy.data.materials["brake"].node_tree.nodes.get("Principled BSDF")
    nodes={m.name:next((n for n in m.node_tree.nodes if n.type=="GROUP" and n.node_tree==group),None)
           for m in bpy.data.materials if m.use_nodes}
    used=set(o["material_id"] for o in obj)
    shader={"shared_group":group.name,"materials_using_group":sorted(k for k in used if nodes.get(k)),
            "materials_without_group":sorted(k for k in used if not nodes.get(k)),
            "energy_factor":source_chain(mix[0].inputs[0]) if len(mix)==1 else None,
            "rubber_field_input":source_chain(nodes["rubber"].inputs["Field mask"]),
            "front_disc_emission_strength":source_chain(thermal.inputs["Emission Strength"]),
            "front_disc_emission_color":source_chain(thermal.inputs["Emission Color"]),
            "color_ramps":[[[float(e.position),list(e.color)] for e in n.color_ramp.elements] for n in group.nodes if n.type=="VALTORGB"]}
    render={"engine":scene.render.engine,"dimensions":[scene.render.resolution_x,scene.render.resolution_y],"fps":scene.render.fps,
            "fps_base":scene.render.fps_base,"range":[scene.frame_start,scene.frame_end],"motion_blur":scene.render.use_motion_blur,
            "shutter":scene.render.motion_blur_shutter,"image_format":scene.render.image_settings.file_format,
            "bit_depth":scene.render.image_settings.color_depth,"samples":scene.cycles.samples,"adaptive_threshold":scene.cycles.adaptive_threshold,
            "bounce_limit":scene.cycles.max_bounces,"transparent_bounces":scene.cycles.transparent_max_bounces,
            "denoiser":scene.cycles.denoiser,"animated_seed":scene.cycles.use_animated_seed,"seed":scene.cycles.seed,
            "view_transform":scene.view_settings.view_transform,"exposure":scene.view_settings.exposure}
    template={"objects":metadata,"render":render,"shader":shader,"markers":[[m.frame,m.camera.name] for m in scene.timeline_markers if m.camera]}
    (folder/"meta.json").write_text(json.dumps(template),encoding="utf-8")
    matrices=np.empty((385,len(obj),4,4),np.float32)
    cameras=np.empty((385,4,4))
    motion=np.empty((385,18))
    for f in range(385):
        scene.frame_set(f)
        c=scene.camera
        g=bpy.context.evaluated_depsgraph_get()
        cameras[f]=np.array(c.calc_matrix_camera(g,x=1080,y=1920))@np.array(c.matrix_world.inverted())
        matrices[f]=[np.array(o.matrix_world) for o in obj]
        rigs=scene.objects
        motion[f]=[*(rigs["wheel_"+key].rotation_euler.x for key in CORNERS),
                   *(rigs["steer_"+key].rotation_euler.z for key in CORNERS),
                   *(rigs[key].rotation_euler.x for key in ("flap_fl","flap_fr","flap_rear")),
                   rigs["Chassis motion"].rotation_euler.x,rigs["Chassis motion"].rotation_euler.y,rigs["Chassis motion"].location.z,
                   rigs["Replay pass"]["st"],rigs["Simulation"]["laser_y"],rigs["Simulation"]["laser_alpha"],rigs["Simulation"]["disc_c"]]
    np.savez(folder/"pose.npz",matrices=matrices,cameras=cameras,motion=motion)


def reduce_hull(points):
    from scipy.spatial import ConvexHull, QhullError
    if len(points)<8: return points
    try:
        return points[ConvexHull(points).vertices]
    except QhullError:
        # Thin planar sheets still have well-defined projections at every vertex.
        return points


def exact_bounds(folder,meta,pose):
    # Linear-fractional projected coordinates attain their extrema at hull vertices
    # as long as clip W stays positive. Group only identical transform trajectories.
    grouping={}
    coordinates={}
    anchors={}
    matrices=pose["matrices"]
    with np.load(folder/"geometry.npz") as data:
        for i,o in enumerate(meta["objects"]):
            arr=data[str(i)]
            coordinates[o["name"]]=np.r_[arr.min(axis=0),arr.max(axis=0)]
            pid=o["part_id"]
            key=(pid,hashlib.blake2b(np.ascontiguousarray(matrices[:,i]).tobytes(),digest_size=16).digest())
            if key not in grouping: grouping[key]=[i,[]]
            grouping[key][1].append(reduce_hull(arr))
            # Mirror the tracker anchor exactly to catch a stale camera bake before replacing its boxes.
            picked=np.vstack((arr[::max(1,len(arr)//384)],arr[arr.argmin(axis=0)],arr[arr.argmax(axis=0)]))
            centre=np.r_[picked.mean(axis=0,dtype=np.float64),1.]
            clip=(pose["cameras"]@matrices[:,i])@centre
            xy=(clip[:,:2]/clip[:,3,None]*[.5,-.5]+.5)*[1080,1920]
            anchors.setdefault(pid,[]).append(xy)
    assemblies={}
    for (pid,_),(i,parts) in grouping.items():
        v=parts[0] if len(parts)==1 else reduce_hull(np.vstack(parts))
        h=np.column_stack((v,np.ones(len(v))))
        mat=pose["cameras"]@matrices[:,i]
        boxes=[]
        for m in mat:
            clip=h@m.T
            if clip[:,3].min()<=0: raise ValueError("Car crosses the camera clipping plane")
            xy=(clip[:,:2]/clip[:,3,None]*[.5,-.5]+.5)*[1080,1920]
            boxes.append(np.r_[xy.min(axis=0),xy.max(axis=0)])
        assemblies.setdefault(pid,[]).append(boxes)
    assemblies={pid:union(np.asarray(groups).transpose(1,0,2)) for pid,groups in assemblies.items()}
    groups={o["part_id"]:o["grp"] for o in meta["objects"]}
    tyres={c.upper()+"11" for c in CORNERS}
    sets={"overall":list(assemblies),"shell":[p for p in assemblies if groups[p]=="shell"],
          "tyres":list(tyres),"without_tyres":[p for p in assemblies if p not in tyres]}
    out={name:union(np.stack([assemblies[p] for p in ids],axis=1)) for name,ids in sets.items()}
    xyz=np.asarray(list(coordinates.values()))
    nominal=np.r_[xyz[:,:3].min(axis=0),xyz[:,3:].max(axis=0)]
    anchors={pid:np.mean(values,axis=0) for pid,values in anchors.items()}
    return out,rounded(nominal),len(grouping),assemblies,anchors


def union(boxes):
    return np.concatenate((boxes[:,:,:2].min(axis=1),boxes[:,:,2:].max(axis=1)),axis=1)


def motion_stats(bounds,frames):
    result={}
    for n in (1,2):
        delta=np.diff(bounds,axis=0,n=n)
        at=frames[n:]
        index,axis=np.unravel_index(np.abs(delta).argmax(),delta.shape)
        shift=np.linalg.norm((delta[:,:2]+delta[:,2:])*.5,axis=1)
        exceed=np.max(np.abs(delta),axis=1)>2+1e-8
        result[("step","second_difference")[n-1]]={"max_edge_px":rounded(abs(delta[index,axis])),
            "edge":EDGE[axis],"ending_frame":int(at[index]),"max_centre_distance_px":rounded(np.max(shift)),
            "centre_peak_ending_frame":int(at[np.argmax(shift)]),"edge_over_2_end_frames":bands(at[exceed]),
            "centre_over_2_end_frames":bands(at[shift>2+1e-8])}
    return result


def camera_audit(t,register,full):
    frames=np.arange(FRAME_COUNT)
    cam=np.array([r["camera"] for r in t[:FRAME_COUNT]])
    markers=np.flatnonzero(cam[1:]!=cam[:-1])+1
    ids=list(register)
    part=np.array([[r["parts"][pid]["box"] for pid in ids] for r in t])
    shell=[i for i,pid in enumerate(ids) if register[pid]["grp"]=="shell"]
    sampled={"overall":union(part),"shell":union(part[:,shell])}
    sections={}
    last=np.r_[markers,FRAME_COUNT]
    for a,b in zip(np.r_[0,markers],last):
        f=frames[a:b]; entry={"frames":[int(a),int(b-1)]}
        for label,source in (("incoming_tracker_boxes",sampled),("all_mesh_vertices",full)):
            if source is None: continue
            entry[label]={k:motion_stats(v[f],f) for k,v in source.items()}
        sections[cam[a]]=entry
    cuts=[]
    for b in markers:
        a=b-1
        entry={"between":[int(a),int(b)],"from_camera":cam[a],"to_camera":cam[b]}
        table=full or sampled
        for k in ("overall","shell"):
            v=table[k]
            entry[k]={"from_box":rounded(v[a]),"to_box":rounded(v[b]),"signed_edge_delta_px":rounded(v[b]-v[a]),
                      "centre_distance_px":rounded(np.linalg.norm((v[b,:2]+v[b,2:]-v[a,:2]-v[a,2:])*.5))}
        entry["max_edge_over_2"]=max(np.max(np.abs(x["signed_edge_delta_px"])) for x in (entry["overall"],entry["shell"]))>2
        anchor_distance=np.array([np.linalg.norm(np.subtract(t[b]["parts"][pid]["anchor"],t[a]["parts"][pid]["anchor"])) for pid in ids])
        entry["median_assembly_anchor_step_px"]=rounded(np.median(anchor_distance))
        entry["largest_anchor_step"]={"part":ids[np.argmax(anchor_distance)],"pixels":rounded(np.max(anchor_distance))}
        cuts.append(entry)
    source=full or sampled
    return {"resolution":[1080,1920],"box_order":list(EDGE),
            "method":"Edge step is the largest absolute displacement of a box edge. The second difference is the change in that signed step. Screen-centre motion is the Euclidean displacement of the midpoint. Camera transitions are excluded from within-shot derivatives.",
            "within_shots":sections,"camera_transitions":cuts,
            "frames_outside_portrait":bands(frames[(np.min(source["overall"][:384,:2],axis=1)<0)|
                (source["overall"][:384,2]>1080)|(source["overall"][:384,3]>1920)]),
            "range_of_all_car_edges_px":[rounded(source["overall"][:384].min(axis=0)),rounded(source["overall"][:384].max(axis=0))],
            "incoming_tracker_box_methods":sorted({r.get("box_method","stride_subsample_plus_axis_extrema") for r in t}),
            "primary_box_method":"all_mesh_vertices_rigid_convex_hulls" if full is not None else "incoming_tracker_boxes",
            "maximum_incoming_tracker_edge_error_px":None if full is None else {k:rounded(np.abs(full[k]-sampled[k]).max()) for k in sampled}}


def seam_gate(t,s,d):
    projection={i:{k:np.asarray(v,float) for k,v in t[i]["seam"].items()} for i in (0,1,382,383,384)}
    scale=np.linalg.norm(projection[0]["strip 1"]-projection[0]["strip -1"])/3.04
    corners={}
    for key in CORNERS:
        phase=np.array([row["wheel_"+key+"_rad"] for row in s])
        turns=(phase[384]-phase[0])/(2*math.pi)
        angle=math.degrees(phase[384]-phase[383])
        corners[key]={"unwrapped_turns":rounded(turns),"integer_turns":round(turns),"endpoint_error_degrees":rounded(360*(turns-round(turns))),
                      "last_interval_degrees":rounded(angle),"nearest_10_spoke_residual_deg":rounded(math.remainder(angle,36)),
                      "rolling_radius_m":d["wheels"]["effective_rolling_radius_m"][key.upper()]}
    pairs=[]
    for a,b in SEAM:
        # The physical next sample for 383→0 is the unwrapped endpoint 384.
        b_time=384 if b==0 and a>=383 else b
        ds=s[b_time]["s_m"]-s[a]["s_m"]
        shift={}
        for name,p in projection[a].items():
            q=projection[b][name]
            delta=q-p
            value={"from":rounded(p),"to":rounded(q),"step_xy_px":rounded(delta),
                   "endpoints_in_frame":[bool(0<=v[0]<1080 and 0<=v[1]<1920) for v in (p,q)]}
            if name.startswith("strip"):
                pred=np.array([0,ds*scale])
                value.update(model_step_xy_px=rounded(pred),model_residual_px=rounded(np.linalg.norm(delta-pred)))
            if name.startswith("wheel"):
                key=name.split()[1]
                alpha=s[a]["wheel_"+key+"_rad"]; beta=s[b_time]["wheel_"+key+"_rad"]
                def spoke(f,phase):
                    steer=math.radians(s[f].get("steer_"+key+"_deg",0))
                    return -.209*scale*math.cos(phase)*np.array([math.sin(steer),math.cos(steer)])
                pred=spoke(b_time,beta)-spoke(a,alpha)
                matched=alpha+math.remainder(beta-alpha,2*math.pi/10)
                value.update(model_step_xy_px=rounded(pred),model_residual_px=rounded(np.linalg.norm(pred-delta)),
                    equivalent_spoke_projected_step_px=rounded(np.linalg.norm(spoke(b_time,matched)-spoke(a,alpha))),
                    angular_step_degrees=rounded(math.degrees(beta-alpha)),wheel_travel_m=rounded((beta-alpha)*corners[key]["rolling_radius_m"]))
            shift[name]=value
        pairs.append({"frames":[a,b],"forward_road_travel_m":rounded(ds),"landmarks":shift})
    return {"wheel_phase":corners,"landmark_pairs":pairs,"plan_scale_px_per_m":rounded(scale),
            "method":"The same physical spoke uses radius 0.209 m. Steering and unwrapped spin predict its orthographic chord. A second calculation matches the nearest of ten identical spokes. The straight road-mark displacement uses independent integrated road travel and the known 3.04 m mark separation.",
            "strip_visibility":"The selected pair is outside the picture at frames 382, 383, 384 and 0. Their numerical projections test continuity; those four frames cannot support a pixel match for these particular marks."}


def dynamics(t,s,reg,phy,d,meta=None,pose=None):
    expected={k for k,v in reg.items() if v["onpath"]}
    errors=[]; front_peak=0.; error=0.
    for f,record in enumerate(t):
        frame=f%384; power=s[frame]["ers_kw"]
        for pid,part in record["parts"].items():
            if bool(part["onpath"])!=(pid in expected): errors.append([f,pid,"path mask"])
            if pid.startswith(("FL","FR")): front_peak=max(front_peak,abs(part["field"]))
            frac=reg[pid]["pathpos"]
            lag=round(4*(frac if power>=0 else 1-frac))
            q=s[(frame-lag)%384]["ers_kw"]
            calc=q/350 if pid in expected and abs(power)>1e-6 and np.sign(q)==np.sign(power) else 0
            error=max(error,abs(calc-part["field"]))
    def first(key,cond): return next(i for i,row in enumerate(s) if cond(row[key]))
    checkpoints={str(f):{k:s[f][k] for k in ("mode","throttle","brake","ers_kw","speed_kph","front_flap_deg","rear_flap_deg","shell_lift_m","steer_center_deg")}
                 for f in (0,24,40,48,55,56,78,90,119,150,204,210,252,259,260,335,383,384)}
    corrections={}
    for cmd in (48,252):
        for key in ("front_flap_deg","rear_flap_deg"):
            vals=np.array([r[key] for r in s])
            region=np.flatnonzero(abs(np.diff(vals[cmd-1:cmd+14]))>1e-5)+cmd
            start,end=int(region.min()-1),int(region.max())
            corrections[f"{cmd}_{key}"]={"first_moving_interval":[start,start+1],"target_frame":end,
                                        "travel_interval_film_frames":end-start,"simulated_seconds":rounded((end-start)*phy["k"]/phy["fps"])}
    result={"registered_part_count":len(reg),"constant_part_sets":all(set(q["parts"])==set(reg) for q in t),
            "energy_path_ids":sorted(expected),"unexpected_path_flags":errors,"max_abs_field_front_axle":front_peak,
            "all_part_frames_max_abs_field_error":rounded(error),"simulation_frames":len(s)-1,"film_fps":phy["fps"],
            "simulated_duration_s":phy["sector_time_s"],"physical_seconds_per_film_second":phy["k"],
            "flap_strokes":corrections,"first_brake_frame":first("brake",lambda x:x>1e-6),"apex_frame":int(np.argmin([r["speed_mps"] for r in s])),
            "superclip_full_throttle_recovery_frames":bands([i for i in range(24,48) if s[i]["throttle"]>.999 and s[i]["ers_kw"]<0]),
            "checkpoints":checkpoints,"nominal":{"wheelbase_m":d["wheelbase_m"],"width_m":d["nominal_width_m"],"length_m":d["overall_length_m"],
              "extents_m":d["extents_m"]},"four_relative_suspension_deflection_ranges_m":{c:rounded([min(r["susp_"+c+"_m"] for r in s),max(r["susp_"+c+"_m"] for r in s)]) for c in CORNERS}}
    if meta:
        objs=meta["objects"]
        result["saved_scene"]={"objects":len(objs),"material_graph":meta["shader"],"render_settings":meta["render"],"timeline_camera_bindings":meta["markers"],
            "positive_path_front_objects":[o["name"] for o in objs if o["part_id"][:1]=="F" and o["onpath"]],
            "rear_hub_exceptions":[o["name"] for o in objs if reg[o["part_id"]]["onpath"] and not o["onpath"]],
            "moving_shell_ids":sorted({o["part_id"] for o in objs if any(o["lift"])}),
            "friction_blackbody_assigned_to_parts":sorted({o["part_id"] for o in objs if o["material_id"]=="brake"}),
            "mesh_modifier_count":sum(o["modifier_count"] for o in objs)}
        degrees=np.pi/180
        nominal=np.array([[-r["wheel_"+k+"_rad"] for k in CORNERS]+[r.get("steer_"+k+"_deg",0)*degrees for k in CORNERS]+
            [-(r["front_flap_deg"]-4)*degrees]*2+[-(r["rear_flap_deg"]-7)*degrees,r["pitch_deg"]*degrees,r["roll_deg"]*degrees,r["heave_m"],
              t[i]["pass"],r["laser_y_m"],r["laser_alpha"],r["brake_temp_c"]] for i,r in enumerate(s)])
        names=["wheel_"+k+"_rad" for k in CORNERS]+["steer_"+k+"_rad" for k in CORNERS]+["flap_fl_rad","flap_fr_rad","flap_rear_rad",
            "chassis_pitch_rad","chassis_roll_rad","chassis_heave_m","pass","laser_y_m","laser_alpha","brake_temp_c"]
        result["saved_scene"]["max_absolute_pose_error_vs_simulation"]=dict(zip(names,rounded(np.abs(pose["motion"]-nominal).max(axis=0))))
    return result


def replace_boxes(path,records,assemblies,anchor_error,original_digest):
    if anchor_error > .02:
        raise ValueError(f"Saved-scene anchors differ from the incoming tracker by {anchor_error:.4f} px. Refresh the Blender --track --track2d export before replacing boxes.")
    before=path.read_bytes()
    if hashlib.sha256(before).hexdigest()!=original_digest:
        raise ValueError("Tracking changed during mesh inspection. Run against the refreshed export.")
    for f,record in records.items():
        if set(record["parts"])!=set(assemblies):
            raise ValueError(f"Assembly set differs at frame {f}")
        for pid,part in record["parts"].items():
            part["box"]=assemblies[pid][int(f)].round(6).tolist()
        record["box_method"]="all_mesh_vertices_rigid_convex_hulls"
    payload=json.dumps(records,separators=(",",":"),allow_nan=False).encode("utf-8")
    temp=path.with_suffix(".exact.partial.json")
    temp.write_bytes(payload)
    temp.replace(path)
    return {"method":"all_mesh_vertices_rigid_convex_hulls","assemblies":len(assemblies),"frames":len(records),
            "updated_boxes":sum(len(r["parts"]) for r in records.values()),"input_sha256":original_digest,
            "output_sha256":hashlib.sha256(payload).hexdigest(),"retained_anchor_max_coordinate_error_px":rounded(anchor_error)}


def main(root,blender,tracking_only,write_exact):
    board=root/"board"
    original_tracking=(board/"track2d.json").read_bytes()
    incoming_digest=hashlib.sha256(original_tracking).hexdigest()
    t2=json.loads(original_tracking)
    timeline=read(board/"track.json")
    t=[t2[str(i)] for i in range(385)]
    s=[timeline[str(i)]["sim"] for i in range(385)]
    if not all(t[i]["camera"]==timeline[str(i)]["camera"] and t[i]["pass"]==timeline[str(i)]["pass"] for i in range(385)):
        raise ValueError("Camera/pass disagrees across the two tracker outputs")
    parts=read(board/"parts.json")
    dimensions=read(root/"sim/dimensions.json")
    physics=read(root/"sim/physics.json")
    asset=read(board/"asset.json")
    report={"schema":"mode-switch.scene-gates.v1","tracker_frames":len(t),"model_vertices":asset["vertices"],"model_polygons":asset["polygons"],
            "provenance":{}}
    scene=root/"deliver/Mode Switch.blend"
    paths=[board/"track2d.json",board/"track.json",board/"parts.json",root/"sim/dimensions.json",root/"sim/cycle.npz",scene]
    for path in paths:
        with path.open("rb") as f:
            report["provenance"][str(path.relative_to(root)).replace(chr(92),"/")]=hashlib.file_digest(f,"sha256").hexdigest()
    report["provenance"]["board/track2d.json"]=incoming_digest
    full=assemblies=None
    anchor_error=None
    meta=pose=None
    if not tracking_only:
        if not blender.is_file(): raise FileNotFoundError(f"Blender executable: {blender}")
        with tempfile.TemporaryDirectory(prefix="scene-gates-",dir=root/"renders/cache") as temp:
            folder=Path(temp)
            cmd=[str(blender),"-b",str(scene),"-t","1","--python-exit-code","1","--python",str(Path(__file__).resolve()),
                 "--","--mesh-snapshot",str(folder)]
            subprocess.run(cmd,check=True)
            meta=read(folder/"meta.json")
            with np.load(folder/"pose.npz") as f: pose={k:f[k] for k in f.files}
            full,extents,groups,assemblies,anchors=exact_bounds(folder,meta,pose)
            anchor_error=max(np.max(np.abs(values-np.array([r["parts"][pid]["anchor"] for r in t]))) for pid,values in anchors.items())
            report["full_mesh_extent_check"]={"method":"Convex hulls of every authored mesh are combined only across exactly identical sampled object matrices. All hull vertices are projected with the evaluated camera and rig matrices on all 385 samples. Boxes cover complete geometry before shader clipping, motion blur, reflections or occlusion.",
                "assembly_and_rigid_transform_groups":groups,"authored_mesh_extents_xyz_m":extents,"retained_anchor_max_coordinate_error_px":rounded(anchor_error),
                "minimum_nominal_difference_xyz_m":rounded(np.array(extents[:3])-dimensions["extents_m"]["min_xyz"]),
                "maximum_nominal_difference_xyz_m":rounded(np.array(extents[3:])-dimensions["extents_m"]["max_xyz"])}
    report["projection"]=camera_audit(t,parts,full)
    report["seam"]=seam_gate(t,s,dimensions)
    report["scene_and_scenario"]=dynamics(t,s,parts,physics,dimensions,meta,pose)
    records=board/"render-times.jsonl"
    if records.exists():
        logs=[json.loads(line) for line in records.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        report["renders_logged_at_audit"]={k:sorted({(r["pct"],r["samples"],r["threshold"]) for r in logs if r["stage"]==k})
            for k in sorted({r["stage"] for r in logs})}
        report["renders_tuple_format"]=["resolution_percent","sample_limit","adaptive_threshold"]
    report["scope"]=["All boxes describe projection of the geometry. The final cut silhouette, apparent wheel blur, section transparency, motion-blur shutter samples, temporal noise, strobing, and compression require rendered-image review.",
        "Each carrier keeps its static hub position. The sprung chassis supplies the relative wheel travel through heave, pitch and roll. The spherical rod ends and wishbones have no independent dynamic joint solves.",
        "The displayed simulation is an assumed sector. The nominal packaging, radii and operating curve are project inputs."]
    with np.load(root/"sim/cycle.npz",allow_pickle=False) as db:
        err={}
        for k in db.files:
            if db[k].dtype.kind in "fiu":
                err[k]=float(np.max(np.abs(db[k]-np.array([r[k] for r in s[:384]]))))
            elif not np.array_equal(db[k],[r[k] for r in s[:384]]):
                raise ValueError(f"Text-channel mismatch: {k}")
        report["max_track_sim_error"]=max(err.values())
    if write_exact:
        rpt=replace_boxes(board/"track2d.json",t2,assemblies,anchor_error,report["provenance"]["board/track2d.json"])
        report["exact_tracker_publication"]=rpt
        report["provenance"]["board/track2d.json"]=rpt["output_sha256"]
    out=board/"scene-gates.json"
    temp=out.with_suffix(".partial.json")
    temp.write_text(json.dumps(report,indent=2,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else list(x))+"\n",encoding="utf-8")
    temp.replace(out)
    print(f"Saved {out}",flush=True)
    for name,r in report["projection"]["within_shots"].items():
        k="all_mesh_vertices" if full else "incoming_tracker_boxes"
        a=r[k]["overall"]
        b=r[k]["shell"]
        print(name, "whole",a["step"]["max_edge_px"],a["second_difference"]["max_edge_px"],
              "shell",b["step"]["max_edge_px"],b["second_difference"]["max_edge_px"],flush=True)


if __name__=="__main__":
    if "--mesh-snapshot" in sys.argv:
        mesh_snapshot(Path(sys.argv[sys.argv.index("--mesh-snapshot")+1]))
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--root",type=Path,default=ROOT)
        parser.add_argument("--blender",type=Path,default=DEFAULT_BLENDER)
        parser.add_argument("--tracking-only",action="store_true",help="Skip independent saved-scene geometry and material inspection.")
        parser.add_argument("--write-exact-boxes",action="store_true",help="Replace the track2d assembly boxes with full-geometry projections, retaining anchors, fields, visibility and cameras.")
        args=parser.parse_args()
        if args.tracking_only and args.write_exact_boxes:
            parser.error("--write-exact-boxes requires saved-scene inspection")
        main(args.root.resolve(),args.blender,args.tracking_only,args.write_exact_boxes)
