"""Measure the delivered loop, compression stress encode, and independently rendered seam."""

import argparse
import csv
import json
import math
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from finish import ROOT, Spec, verify


SAMPLES=(0,40,48,150,210,300)
SAFE=(54,250,1026,1500)
REF_W,REF_H=1080,1920
PICTURE_AREA=0.25
SRGB=np.arange(256,dtype=np.float32)/255
SRGB=np.where(SRGB<=.04045,SRGB/12.92,((SRGB+.055)/1.055)**2.4).astype(np.float32)


def rgb_frame(path):
    img=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    if img is None:
        raise FileNotFoundError(path)
    if img.dtype==np.uint16:
        img=((img.astype(np.uint32)+128)//257).astype(np.uint8)
    if img.ndim!=3 or img.shape[2]<3:
        raise ValueError(f"Expected RGB PNG {path}")
    return cv2.cvtColor(img[:,:,:3],cv2.COLOR_BGR2RGB)


def decoded(path,width,height):
    filt=("zscale=matrixin=709:transferin=709:primariesin=709:rangein=limited:"
          "matrix=gbr:transfer=iec61966-2-1:primaries=709:range=full,format=gbrp16le,format=rgb24")
    cmd=["ffmpeg","-hide_banner","-v","error","-nostdin","-threads","3","-filter_threads","2",
         "-i",str(path),"-map","0:v:0","-an","-vf",filt,"-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.DEVNULL)
    try:
        n=width*height*3
        while True:
            chunk=proc.stdout.read(n)
            if not chunk:
                break
            if len(chunk)!=n:
                raise IOError(f"Partial decoded frame from {path.name}")
            yield np.frombuffer(chunk,dtype=np.uint8).reshape(height,width,3)
        if proc.wait()!=0:
            raise RuntimeError(f"Decode failed: {path}")
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait()


def luminance(rgb):
    return .2126*SRGB[rgb[:,:,0]]+.7152*SRGB[rgb[:,:,1]]+.0722*SRGB[rgb[:,:,2]]


class FlashHistory:
    """Track opposite pixel excursions from extrema, including changes spread over multiple samples."""

    def __init__(self,y):
        self.lo=y.copy()
        self.hi=y.copy()
        self.direction=np.zeros(y.shape,dtype=np.int8)

    def advance(self,y):
        np.minimum(self.lo,y,out=self.lo)
        np.maximum(self.hi,y,out=self.hi)
        up=(self.direction<=0)&(y-self.lo>=.1)&(self.lo<.8)
        down=(self.direction>=0)&(self.hi-y>=.1)&(y<.8)
        self.direction[up]=1
        self.direction[down]=-1
        # Following a reversal the next change is measured from the new extremum.
        np.copyto(self.hi,y,where=up)
        np.copyto(self.lo,y,where=down)
        return up,down


def flash_audit(frame_factory,count,fps,on_frame=None):
    history=None
    # Warm up with one whole cycle: a long plateau can carry an extremum across frame zero.
    warm=0
    for rgb in frame_factory():
        y=luminance(rgb)
        if history is None:
            history=FlashHistory(y)
        else:
            history.advance(y)
        warm+=1
    if warm!=count:
        raise ValueError(f"Warm-up decoded {warm} frames, expected {count}")
    pixels=history.direction.size
    minimum=math.ceil(PICTURE_AREA*pixels)
    events=[]
    fractions=[]
    extrema=[0.,0.]
    frames=0
    for f,rgb in enumerate(frame_factory()):
        if on_frame:
            on_frame(f,rgb)
        up,down=history.advance(luminance(rgb))
        row={"frame":f}
        for k,(sign,mask) in enumerate(((1,up),(-1,down))):
            area=int(np.count_nonzero(mask))
            ratio=area/pixels
            extrema[k]=max(extrema[k],ratio)
            row["up" if sign==1 else "down"]=ratio
            if area>=minimum:
                events.append((f,sign,np.packbits(mask.ravel()),ratio))
        fractions.append(row)
        frames+=1
    if frames!=count:
        raise ValueError(f"Audit decoded {frames} frames, expected {count}")
    possible=[]
    bits=np.array([int(i).bit_count() for i in range(256)],dtype=np.uint8)
    for f,sign,mask,area in events:
        for g,other,back,_ in events:
            dt=(g-f)%count
            if other==sign or not 0<dt<fps:
                continue
            shared=int(bits[np.bitwise_and(mask,back)].sum())
            if shared>=minimum:
                possible.append({"first":f,"last":g,"span_frames":dt,"polarity":"up/down" if sign==1 else "down/up",
                                 "overlapping_pixel_fraction":shared/pixels})
    windows=[]
    for start in range(count):
        inside=[]
        for i,p in enumerate(possible):
            first=(p["first"]-start)%count
            end=first+p["span_frames"]
            if end<fps:
                inside.append((end,first,i))
        chosen=[]
        cursor=-1
        for end,first,index in sorted(inside):
            if first>cursor:
                chosen.append(index)
                cursor=end
        windows.append((len(chosen),start,chosen))
    worst=max(windows,key=lambda x:x[0])
    return {"passed":worst[0]<=3,"frames":frames,"pixel_count":pixels,"peak_opposing_pairs_in_one_second":worst[0],
            "worst_window":{"start":worst[1],"end_inclusive":(worst[1]+fps-1)%count,
                "pairs":[possible[i] for i in worst[2]]},
            "violation_window_starts":[w[1] for w in windows if w[0]>3],
            "maximum_single_rise_fraction":extrema[0],"maximum_single_fall_fraction":extrema[1],
            "half_event_frames":[{"frame":f,"sign":sign,"affected_fraction":a} for f,sign,_,a in events],
            "qualifying_opposing_pairs":possible,"per_frame_threshold_crossing_fraction":fractions,
            "method":"Decoded delivery pixels converted to linear sRGB luminance. A pixel's change from its directional extremum must reach 0.10 and the darker endpoint must be below 0.80. Each pair must cover at least 25% of the same frame pixels in both directions. Maximum number of nonoverlapping opposing pairs is evaluated at all circular 30-sample window positions, including the seam. No spatial downsampling.",
            "scope":"Production whole-picture general-flash screen; synchronous threshold crossings are assessed at frame resolution. Viewing-angle and saturated-red criteria require separate assessment.",
            "reference":"https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html"}


def _font(px):
    for path in ("C:/Windows/Fonts/consola.ttf","C:/Windows/Fonts/arial.ttf"):
        if Path(path).is_file():
            return ImageFont.truetype(path,px)
    return ImageFont.load_default(size=px)


def _dump(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    os.replace(tmp,path)


def _gray(img):
    return cv2.cvtColor(img,cv2.COLOR_RGB2GRAY)


def _psnr(a,b):
    mse=float(np.mean((a.astype(np.float32)-b.astype(np.float32))**2))
    return round(10*math.log10(255**2/mse),3) if mse else None


def _optical(a,b,p,q,angle=0):
    point=np.asarray(p,float)
    expected=np.asarray(q,float)
    h,w=a.shape
    radius,search=10,9
    border=radius+search+2
    if any(not(border<=v[0]<w-border and border<=v[1]<h-border) for v in (point,expected)):
        return {"status":"offscreen_or_border"}
    src=cv2.getRectSubPix(a,(2*radius+1,2*radius+1),tuple(point))
    src_std=float(np.std(src))
    if src_std<3.0:
        return {"status":"insufficient_local_texture","patch_sd_8bit":round(src_std,3)}
    view=cv2.getRectSubPix(b,(2*border+1,2*border+1),tuple(expected))
    options=[]
    for rotation in ({0.,round(angle,3)} if abs(angle)>2 else (0.,)):
        ref=src if rotation==0 else cv2.warpAffine(src,cv2.getRotationMatrix2D((radius,radius),rotation,1),
                                                    src.shape[::-1],borderMode=cv2.BORDER_REFLECT101)
        scores=cv2.matchTemplate(view,ref,cv2.TM_CCOEFF_NORMED)
        _,best,_,peak=cv2.minMaxLoc(scores)
        others=scores.copy()
        px,py=peak
        others[max(0,py-3):py+4,max(0,px-3):px+4]=-1
        options.append((float(best),float(best-others.max()),rotation,peak))
    best,margin,rotation,peak=max(options,key=lambda v:v[0])
    measured=expected+np.array(peak)-(border-radius)
    delta=measured-expected
    status="matched" if best>=.70 and margin>=.028 else "ambiguous_or_blurred"
    return {"status":status,"best_image_xy":measured.round(3).tolist(),"residual_px":round(float(np.linalg.norm(delta)),3),
            "ncc":round(best,4),"uniqueness":round(margin,4),"template_rotation_deg":rotation}


def _centre(box):
    return np.array([.5*(box[0]+box[2]),.5*(box[1]+box[3])])


def seam_audit(root,track,spec):
    last=spec.count
    imgs={f:rgb_frame(root/"renders"/("check" if f==last else "raw")/f"{f:04}.png")
          for f in (last-2,last-1,last,0)}
    grey={i:_gray(x) for i,x in imgs.items()}
    data=track.get("frames",track)
    pairs=[(last-2,last-1),(last-1,last),(last,0),(last-2,0),(last-1,0)]
    results=[]
    for i,j in pairs:
        left,right=data[str(i)],data[str(j)]
        common=left.get("seam",{}).keys()&right.get("seam",{}).keys()
        if not common:
            raise ValueError(f"No seam landmarks for {i} to {j}")
        marks={}
        for key in sorted(common):
            p,q=np.array(left["seam"][key],float),np.array(right["seam"][key],float)
            if p.shape!=(2,) or q.shape!=(2,) or not np.all(np.isfinite([p,q])):
                raise ValueError(f"Invalid projected landmark {key} for {i} to {j}")
            angle=0.
            corner=next((s for s in ("FL","FR","RL","RR") if s in key.upper()),None)
            if corner and ("SPOKE" in key.upper() or key.lower().startswith("wheel ")):
                hub_id=corner+"09"
                ca=left.get("parts",{}).get(hub_id,{}).get("box")
                cb=right.get("parts",{}).get(hub_id,{}).get("box")
                if ca is not None and cb is not None:
                    r0,r1=p-_centre(ca),q-_centre(cb)
                    angle=float(np.degrees(np.arctan2(r0[1],r0[0])-np.arctan2(r1[1],r1[0])))
            result=_optical(grey[i],grey[j],p,q,angle)
            marks[key]={"from_xy":p.round(3).tolist(),"to_xy":q.round(3).tolist(),
                        "projected_step_xy_px":(q-p).round(3).tolist(),"image_match":result}
        diff=cv2.absdiff(imgs[i],imgs[j])
        yd=np.abs(luminance(imgs[i])-luminance(imgs[j]))
        results.append({"frames":[i,j],"mae_display_rgb_8bit":round(float(diff.mean()),4),
                        "p99_linear_y_abs_error":round(float(np.quantile(yd,.99)),5),
                        "psnr_db":_psnr(imgs[i],imgs[j]),"landmarks":marks})
    check=results[2]
    projected=max(np.linalg.norm(v["projected_step_xy_px"]) for v in check["landmarks"].values())
    visuals=[v["image_match"] for v in check["landmarks"].values() if v["image_match"]["status"]=="matched"]
    med=np.median([v["residual_px"] for v in visuals]) if visuals else None
    # The top view sees smooth tyre tread. Measure distinguishable features on
    # the actual car as well as the predeclared, occasionally offscreen, points.
    mask=np.zeros_like(grey[last],dtype=np.uint8)
    for part in data[str(last)]["parts"].values():
        x0,y0,x1,y1=np.round(part["box"]).astype(int)
        cv2.rectangle(mask,(x0,y0),(x1,y1),255,-1)
    corners=cv2.goodFeaturesToTrack(grey[last],maxCorners=350,qualityLevel=.015,minDistance=12,mask=mask)
    residual=np.array([])
    if corners is not None:
        forward,s0,_=cv2.calcOpticalFlowPyrLK(grey[last],grey[0],corners,None,winSize=(21,21),maxLevel=3)
        reverse,s1,_=cv2.calcOpticalFlowPyrLK(grey[0],grey[last],forward,None,winSize=(21,21),maxLevel=3)
        consistent=(s0[:,0]!=0)&(s1[:,0]!=0)&(np.linalg.norm((reverse-corners)[:,0],axis=1)<.5)
        residual=np.linalg.norm((forward-corners)[consistent,0],axis=1)
    feature_check={"count":len(residual),"max_px":float(residual.max()) if len(residual) else None,
                   "median_px":float(np.median(residual)) if len(residual) else None,
                   "forward_backward_tolerance_px":.5}
    passed=bool(projected<=1.0 and check["mae_display_rgb_8bit"]<=4 and
                check["p99_linear_y_abs_error"]<=.12 and len(residual)>=12 and max(residual)<=2.
                and (med is None or med<=1.5))
    return {"passed":passed,"pair_comparisons":results,"virtual_to_zero_max_projection_error_px":round(float(projected),4),
            "virtual_to_zero_matched_visual_landmarks":len(visuals),
            "virtual_to_zero_observed_image_features":feature_check,
            "virtual_to_zero_median_matched_residual_px":None if med is None else round(float(med),3),
            "method":"Direct comparison of the separate virtual endpoint render with raw frame 0. Frame 383 is one normal moving sample earlier. Consecutive spoke checks use the actual projected point and optional projected radial-angle compensation, never a constant screen-velocity assumption. Each textured patch is searched within 11 px of its expected destination. Ambiguous or blurred patches retain their projection-only coordinates.",
            "acceptance":"Endpoint projection error ≤1 px, mean RGB error ≤4/255, p99 linear-luminance error ≤0.12. At least 12 forward/backward-consistent imaged car features must each close within 2 px. Distinct template matches, where available, require median error ≤1.5 px."}


def _box(label):
    box=label["box"]
    if len(box)!=4 or box[2]<=box[0] or box[3]<=box[1]:
        raise ValueError(f"Invalid HUD box {box}")
    return tuple(map(float,box))


def safe(box):
    x0,y0,x1,y1=box
    return x0>=SAFE[0] and y0>=SAFE[1] and x1<=SAFE[2] and y1<=SAFE[3] and (y1<=1000 or x1<=930)


def _edge_score(reference,recode):
    a,b=_gray(reference).astype(np.float32),_gray(recode).astype(np.float32)
    def grad(g):
        return cv2.magnitude(cv2.Sobel(g,-1,1,0,ksize=3),cv2.Sobel(g,-1,0,1,ksize=3))
    ga,gb=grad(a),grad(b)
    cutoff=max(32,float(np.percentile(ga,70))*.70)
    ea=ga>=cutoff
    eb=gb>=cutoff*.60
    radius=np.ones((3,3),np.uint8)
    bnear=cv2.dilate(eb.astype(np.uint8),radius)>0
    retention=float(np.count_nonzero(ea&bnear)/max(1,np.count_nonzero(ea)))
    adev,bdev=a-a.mean(),b-b.mean()
    corr=float(np.mean(adev*bdev)/max(1e-8,float(adev.std()*bdev.std())))
    ref_contrast=float(np.percentile(a,98)-np.percentile(a,10))
    comp_contrast=float(np.percentile(b,98)-np.percentile(b,10))
    detail=int(np.count_nonzero(ea))
    passed=(detail>=5 and ref_contrast>=12 and comp_contrast>=max(10,.55*ref_contrast)
            and retention>=.78 and corr>=.73)
    return {"passed":bool(passed),"edge_pixels_reference":detail,"edge_retention_1px":round(retention,4),
            "luma_correlation":round(corr,4),"reference_contrast_8bit":round(ref_contrast,2),
            "stress_contrast_8bit":round(comp_contrast,2),"psnr_db":_psnr(reference,recode)}


def _native_box(bounds,sx,sy,w,h,margin=1):
    x0,y0,x1,y1=bounds
    return (max(0,math.floor(x0*sx)-margin),max(0,math.floor(y0*sy)-margin),
            min(w,math.ceil(x1*sx)+margin),min(h,math.ceil(y1*sy)+margin))


def trace_readability(graphics, reference, raw, encoded, sx, sy):
    """Measure the decoded trace relative to its underlying, graphics-free plate."""
    names={"ers_trace","throttle_trace","energy_store_level","steering_arc","fictional_circuit"}
    h,w=encoded.shape[:2]
    grouped={}
    for item in graphics:
        if item["name"] in names:
            grouped.setdefault(item["name"],[]).append(_native_box(_box(item),sx,sy,w,h))
    result={}
    for name,boxes in grouped.items():
        x0,y0=np.min(np.array(boxes)[:,:2],axis=0)
        x1,y1=np.max(np.array(boxes)[:,2:],axis=0)
        region=np.s_[y0:y1,x0:x1]
        base=raw[region].astype(np.float32)
        signal=reference[region].astype(np.float32)-base
        decoded_signal=encoded[region].astype(np.float32)-base
        mask=np.zeros(base.shape[:2],bool)
        for left,top,right,bottom in boxes:
            mask[top-y0:bottom-y0,left-x0:right-x0]=True
        mask &= np.max(np.abs(signal),axis=2)>=18
        count=int(mask.sum())
        if count:
            src=signal[mask]
            recovered=float(np.sum(src*decoded_signal[mask])/np.sum(src*src))
            result[name]={"visible_source_pixels":count,"contrast_retained":round(recovered,4),
                          "passed":recovered>=.50}
        else:
            result[name]={"visible_source_pixels":0,"contrast_retained":None,
                          "passed":False}
    return result


def compression_audit(root,hud,stress,spec,samples,clean_frame=336):
    board=root/"board"
    audit=hud.get("frames",hud)
    font=_font(14)
    canvas=Image.new("RGB",(3*254,2*472),(22,23,24))
    sheetdraw=ImageDraw.Draw(canvas)
    outcomes={}
    frames_seen=set()
    for f,img in enumerate(stress):
        if f>=clean_frame:
            continue
        if str(f) not in audit:
            raise ValueError(f"Missing HUD audit frame {f}")
        rows=audit[str(f)]["labels"]
        if not rows:
            raise ValueError(f"No visual label sample for frame {f}")
        frames_seen.add(f)
        h,w=img.shape[:2]
        sx,sy=w/REF_W,h/REF_H
        original=rgb_frame(root/"renders"/"comp"/f"{f:04}.png")
        reference=cv2.resize(original,(w,h),interpolation=cv2.INTER_AREA)
        verdicts=[]
        for item in rows:
            box=_box(item)
            x0,y0,x1,y1=_native_box(box,sx,sy,w,h)
            if x1-x0<3 or y1-y0<3:
                raise ValueError(f"Empty recoded label box in frame {f}: {item}")
            metrics=_edge_score(reference[y0:y1,x0:x1],img[y0:y1,x0:x1])
            safe_ok=safe(box)
            entry={"name":item.get("name","label"),"text":str(item.get("text","")),
                   "box_1080":list(box),"box_720":[x0,y0,x1,y1],"safe":safe_ok,
                   "passed":safe_ok and metrics["passed"],"measurements":metrics}
            verdicts.append(entry)
        raw=cv2.resize(rgb_frame(root/"renders"/"raw"/f"{f:04}.png"),(w,h),interpolation=cv2.INTER_AREA)
        traces=trace_readability(audit[str(f)]["graphics"],reference,raw,img,sx,sy)
        outcomes[str(f)]={"passed":all(v["passed"] for v in verdicts) and all(t["passed"] for t in traces.values()),
                          "labels":verdicts,"traces":traces}
        if f not in samples:
            continue
        overlay=Image.fromarray(img.copy())
        draw=ImageDraw.Draw(overlay)
        sb=(SAFE[0]*sx,SAFE[1]*sy,SAFE[2]*sx,SAFE[3]*sy)
        draw.rectangle(sb,outline=(100,210,255),width=2)
        draw.rectangle((930*sx,1000*sy,SAFE[2]*sx,SAFE[3]*sy),outline=(250,153,72),width=2)
        for entry in verdicts:
            draw.rectangle(entry["box_720"],outline=(155,226,132) if entry["passed"] else (255,75,88),width=1)
        q=samples.index(f)
        offset=((q%3)*254,(q//3)*472)
        overlay.thumbnail((246,438),Image.Resampling.LANCZOS)
        canvas.paste(overlay,(offset[0]+4,offset[1]+4))
        sheetdraw.text((offset[0]+5,offset[1]+447),f"f{f:03}   2.5 Mb/s",font=font,fill=(239,239,237))
        # Pick the weakest non-tiny label for honest inspection, and include adjacent context.
        sample=min(verdicts,key=lambda r:(r["passed"],r["measurements"]["edge_retention_1px"],
                                         r["measurements"]["luma_correlation"]))
        x0,y0,x1,y1=sample["box_720"]
        x0,y0,x1,y1=max(0,x0-12),max(0,y0-11),min(w,x1+12),min(h,y1+11)
        cw,ch=x1-x0,y1-y0
        title=f"f{f:03}  {sample['name']}   |   source / stress"
        width=max(310,cw*2+18,math.ceil(font.getlength(title))+10)
        crop=Image.new("RGB",(width,ch+54),(20,22,23))
        brush=ImageDraw.Draw(crop)
        brush.text((4,3),title,font=font,fill=(242,241,236))
        crop.paste(Image.fromarray(reference[y0:y1,x0:x1]),(4,27))
        crop.paste(Image.fromarray(img[y0:y1,x0:x1]),(cw+11,27))
        crop.save(board/f"compression-crop-{f:04}.png")
        outcomes[str(f)].update(unscaled_crop_label=sample["name"],crop_file=f"compression-crop-{f:04}.png")
    if frames_seen!=set(range(clean_frame)):
        raise ValueError(f"Missing stress frames {sorted(set(range(clean_frame))-frames_seen)}")
    canvas.save(board/"compression-safe-bands.png")
    unsafe=[]
    for key,entry in audit.items():
        if not isinstance(entry,dict) or not str(key).isdigit():
            continue
        for lab in entry.get("labels",[]):
            if not safe(_box(lab)):
                unsafe.append([int(key),lab.get("name"),lab["box"]])
    clean_entries=[audit[str(f)] for f in range(clean_frame,spec.count) if str(f) in audit]
    overlay_free=(len(clean_entries)==spec.count-clean_frame and
                  all(not e.get("labels") and not e.get("graphics") for e in clean_entries))
    clean_pixels=True
    worst_diff=0.
    for f in range(clean_frame,spec.count):
        raw=rgb_frame(root/"renders"/"raw"/f"{f:04}.png")
        comp=rgb_frame(root/"renders"/"comp"/f"{f:04}.png")
        d=cv2.absdiff(raw,comp)
        worst_diff=max(worst_diff,float(d.max()))
        clean_pixels=clean_pixels and worst_diff<=1
    return {"passed":all(r["passed"] for r in outcomes.values()) and not unsafe and overlay_free and clean_pixels,
            "frames":outcomes,"unsafe_text_boxes_all_frames":unsafe,
            "clean_late_frames":{"range":[clean_frame,spec.count-1],"audit_empty":overlay_free,
                                 "raw_comp_equal_within_one_code_value":clean_pixels,"max_rgb_difference_8bit":worst_diff},
            "method":"Decode actual 720×1280 social stress encode back to sRGB, compare every native HUD label box with the area-resampled source, and inspect original-size crops. Cyan shows the text-safe rectangle. Amber marks lower-right platform controls. Green/red boxes reflect measured pass/fail. The objective checks are edge retention within one pixel, local luma correlation and contrast. Visual readability at viewing distance is a separate judgment."}


def numeric_readbacks(root,hud):
    with (root/"sim"/"cycle.csv").open(encoding="utf-8-sig",newline="") as file:
        rows=list(csv.DictReader(file))
    expected={0:("speed_kph",),40:("ers_kw",),48:("mode","front_flap_deg","rear_flap_deg"),
              150:("speed_kph","ay_g","steer_center_deg"),210:("ers_kw",),
              300:("speed_kph","es_mj")}
    result={}
    for frame,columns in expected.items():
        labels=hud["frames"][str(frame)]["labels"]
        readbacks=[]
        for column in (*columns,"sim_time_s"):
            lab=next((x for x in labels if x.get("column")==column),None)
            truth=rows[frame][column]
            if lab is None:
                readbacks.append({"column":column,"passed":False,"error":"missing data-bound label"})
                continue
            if column=="mode":
                expected_text=truth.upper()+" MODE"
                same=str(lab["value"]).casefold()==truth.casefold()
            else:
                val=float(truth)
                same=math.isclose(float(lab["value"]),val,rel_tol=2e-7,abs_tol=2e-6)
                expected_text=lab.get("prefix","")+format(val,lab["format"])+lab.get("unit","")
            readbacks.append({"column":column,"source":truth,"expected_text":expected_text,
                              "actual_text":lab["text"],"passed":same and lab["text"]==expected_text})
        result[str(frame)]=readbacks
    return {"passed":all(item["passed"] for group in result.values() for item in group),"samples":result,
            "source":"sim/cycle.csv","display":"board/hud-audit.json, paired with six encoded image crops"}


def main(root,track_path=None,hud_path=None):
    root=Path(root).resolve()
    spec=Spec()
    board=root/"board"
    prod=root/"deliver"
    ig=prod/"modeswitch_ig.mp4"
    stress=root/"renders"/"qa"/"modeswitch_stress.mp4"
    verify(ig,spec,spec.width,spec.height)
    verify(stress,spec,spec.stress_width,spec.stress_height)
    track=json.loads((track_path or board/"track2d.json").read_text(encoding="utf-8-sig"))
    hud=json.loads((hud_path or board/"hud-audit.json").read_text(encoding="utf-8-sig"))
    contact=Image.new("RGB",(8*141,8*266),(20,21,23))
    draw=ImageDraw.Draw(contact)
    font=_font(13)
    def collect(f,rgb):
        if f%6:
            return
        q=f//6
        x,y=(q%8)*141+3,(q//8)*266+3
        thumb=Image.fromarray(rgb).resize((135,240),Image.Resampling.LANCZOS)
        contact.paste(thumb,(x,y))
        draw.text((x,y+242),f"{f:03}  {f/spec.fps:05.2f}s",font=font,fill=(238,238,235))
    flash=flash_audit(lambda:decoded(ig,spec.width,spec.height),spec.count,spec.fps,collect)
    contact.save(board/"final-contact.png")
    _dump(board/"film-qa-flash.json",flash)
    seam=seam_audit(root,track,spec)
    _dump(board/"film-qa-seam.json",seam)
    quality=compression_audit(root,hud,decoded(stress,spec.stress_width,spec.stress_height),spec,SAMPLES)
    quality["numeric_readbacks"]=numeric_readbacks(root,hud)
    quality["passed"]=bool(quality["passed"] and quality["numeric_readbacks"]["passed"])
    _dump(board/"compression-qa.json",quality)
    report={"passed":all(r["passed"] for r in (flash,seam,quality)),
            "general_flash":flash["passed"],"seam":seam["passed"],"compression_and_hud":quality["passed"],
            "general_flash_pairs_per_second":flash["peak_opposing_pairs_in_one_second"],
            "endpoint_image_mae_8bit":seam["pair_comparisons"][2]["mae_display_rgb_8bit"],
            "contact_sheet":"final-contact.png","check_render":"renders/check/0384.png",
            "reports":["film-qa-encodes.json","film-qa-flash.json","film-qa-seam.json","compression-qa.json"]}
    _dump(board/"film-qa.json",report)
    print(json.dumps(report,indent=2))
    return report["passed"]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--track",type=Path)
    parser.add_argument("--hud",type=Path)
    opts=parser.parse_args()
    raise SystemExit(0 if main(opts.root,opts.track,opts.hud) else 1)
