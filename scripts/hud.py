"""Composite table-driven native-coordinate typography onto 16-bit Blender plates."""
import argparse
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT=Path(__file__).resolve().parents[1]
W,H=1080,1920
SAFE=(54,250,1026,1500)
PART_NAMES={
    'B15':'Front flap actuator', 'B27':'Steering linkage', 'B32':'Energy store',
    'B33':'Inverter', 'B35':'MGU-K', 'B46':'V6 engine', 'B38':'Turbo / exhaust',
    'B41':'Gearbox', 'B42':'Differential'}
PART_LANES={'B15':(650,1252),'B27':(652,1056),'B32':(636,1015),
            'B33':(66,983),'B35':(610,955),'B46':(70,634),
            'B38':(66,579),'B41':(75,936),'B42':(70,927)}


def font_path(style):
    if style=='condensed':
        return ROOT/'fonts'/'BarlowCondensed-Regular.ttf'
    paths=[ROOT/'fonts'/'JetBrainsMono-Regular.ttf']
    for root in [Path(os.getenv('ProgramFiles','C:/Program Files'))/'JetBrains',
                 Path(os.getenv('LOCALAPPDATA','C:/'))/'Programs'/'PyCharm']:
        if root.exists():
            paths.extend(sorted(root.glob('*/jbr/lib/fonts/JetBrainsMono-Regular.ttf')))
    for path in paths:
        if path.is_file():
            return path
    raise FileNotFoundError('JetBrainsMono-Regular.ttf is required')


@lru_cache(maxsize=30)
def face(style,size):
    return ImageFont.truetype(str(font_path(style)),size)


def legal(box):
    x0,y0,x1,y1=box
    return x0>=SAFE[0] and y0>=SAFE[1] and x1<=SAFE[2] and y1<=SAFE[3] and (y1<=1000 or x1<=930)


def overlaps(a,b,pad=8):
    return a[0]<b[2]+pad and a[2]+pad>b[0] and a[1]<b[3]+pad and a[3]+pad>b[1]


def rgb(hex_string):
    return [int(hex_string[i:i+2],16) for i in (1,3,5)]


class Canvas:
    def __init__(self,width,height,layout_only=False):
        self.scale=width/W
        self.ss=max(1,self.scale)*2
        self.size=(width,height)
        temp=(round(W*self.ss),round(H*self.ss))
        self.layout_only=layout_only
        if not layout_only:
            self.mask=Image.new('L',temp)
            self.colour=Image.new('RGBA',temp)
            self.draw=ImageDraw.Draw(self.mask)
            self.pigment=ImageDraw.Draw(self.colour)
        self.labels=[]
        self.graphics=[]

    def pix(self,point):
        return tuple(round(x*self.ss) for x in point)

    def textbox(self,x,y,text,size,style):
        box=face(style,round(size*self.ss)).getbbox(text,anchor='lt')
        return [x+box[0]/self.ss,y+box[1]/self.ss,x+box[2]/self.ss,y+box[3]/self.ss]

    def text(self,name,x,y,text,size=24,style='mono',**meta):
        box=self.textbox(x,y,text,size,style)
        if not legal(box):
            raise ValueError(f'{name} exceeds reserved frame margins: {box}')
        if not self.layout_only:
            self.draw.text(self.pix((x,y)),text,fill=255,font=face(style,round(size*self.ss)),anchor='lt')
        self.labels.append(dict(name=name,text=text,box=[round(n,2) for n in box],**meta))
        return box

    def line(self,name,pts,width=2,alpha=255,color=None,**extra):
        points=np.asarray(pts,dtype=float)
        box=[*(points.min(axis=0)-width*.5),*(points.max(axis=0)+width*.5)]
        if not legal(box):
            return False
        if not self.layout_only:
            target=self.draw if color is None else self.pigment
            target.line([self.pix(p) for p in pts],fill=alpha if color is None else (*color,alpha),
                        width=max(1,round(width*self.ss)),joint='curve')
        self.graphics.append(dict(name=name,box=[round(float(q),2) for q in box],**extra))
        return True

    def dot(self,name,x,y,r=3):
        box=[x-r,y-r,x+r,y+r]
        if legal(box):
            if not self.layout_only:
                self.draw.ellipse(self.pix(box),fill=255)
            self.graphics.append(dict(name=name,box=[round(float(q),2) for q in box]))

    def composite(self,plate):
        # Only alpha masks use 8-bit samples. Plate pixels stay at their original
        # 16-bit precision, including every pixel outside the overlay.
        layers=(('ink',self.mask),('color',self.colour))
        for kind,layer in layers:
            box=layer.getbbox()
            if box is None:
                continue
            x0,y0,x1,y1=np.array(box)*self.scale/self.ss
            x0,y0=max(0,math.floor(x0)-2),max(0,math.floor(y0)-2)
            x1,y1=min(self.size[0],math.ceil(x1)+2),min(self.size[1],math.ceil(y1)+2)
            crop=layer.resize((x1-x0,y1-y0),Image.Resampling.LANCZOS,
                              box=tuple(np.array((x0,y0,x1,y1))*self.ss/self.scale))
            roi=plate[y0:y1,x0:x1,:3]
            base=roi.astype(np.float32)/65535.
            if kind=='ink':
                alpha=np.asarray(crop,dtype=np.float32)[:,:,None]/255.
                # White exclusion on very dark or light surfaces. Local luminance
                # selects a contrasting neutral at intermediate display values.
                lum=base @ np.array([.0722,.7152,.2126],dtype=np.float32)
                kernel=max(3,2*round(self.scale*2)+1)
                light=cv2.blur(lum,(kernel,kernel))[:,:,None]<.46
                ink=np.where(light,np.maximum(1-base,.94),np.minimum(1-base,.055))
            else:
                rgba=np.asarray(crop,dtype=np.float32)/255.
                alpha=rgba[:,:,3,None]
                ink=rgba[:,:,2::-1]
            roi[:]=np.rint((base+(ink-base)*alpha)*65535.).clip(0,65535).astype(np.uint16)
        return plate


class Telemetry:
    def __init__(self):
        table=ROOT/'sim'/'cycle.npz'
        with np.load(table) as pack:
            self.data={key:pack[key] for key in pack.files}
        self.signature=hashlib.sha256(table.read_bytes()).hexdigest()
        self.report=json.loads((ROOT/'sim'/'physics.json').read_text())
        self.stops=json.loads((ROOT/'sim'/'palette.json').read_text())['stops']
        self.ink_x=np.array([s[0] for s in self.stops])
        self.ink_rgb=np.array([rgb(s[1]) for s in self.stops])
        d=self.data
        track=np.column_stack([d['track_x_m'],d['track_y_m']])
        end=np.array(self.report['checks']['sector_end_xy_m'])
        entire=np.vstack([track,end-track,track[0]])
        # Project the actual two-sector course on its principal axes for this inset.
        centered=entire-entire.mean(axis=0)
        _,_,basis=np.linalg.svd(centered,full_matrices=False)
        shape=centered@basis.T
        scale=min(214./np.ptp(shape[:,0]),76./np.ptp(shape[:,1]))
        self.map=(shape-shape.min(axis=0))*scale+np.array([69.,1274.])
        self.energy_path=np.cumsum(np.maximum(d['ers_interval_kw'],0)*self.report['k']/30/1000)

    def color(self,x):
        return tuple(int(round(np.interp(x,self.ink_x,self.ink_rgb[:,j]))) for j in range(3))

    def frame(self,i,c,parts):
        f=i%384
        d=self.data
        if f>=336:
            return
        c.text('simulation_tag',68,274,'SIMULATION · ASSUMED AERO')
        def number(name,x,y,fmt,unit='',prefix='',size=28):
            v=d[name][f].item()
            txt=prefix+format(v,fmt)+unit
            c.text(name,x,y,txt,size,column=name,value=v,format=fmt,unit=unit,prefix=prefix)
        number('sim_time_s',770,274,'05.2f',' s','SIM  ',24)
        if 42<=f<60 or 246<=f<276:
            mode=str(d['mode'][f])
            flag=c.text('mode',68,1158,mode.upper()+' MODE',40,'condensed',column='mode',value=mode)
            if f in (48,252):
                c.line('mode_flip_underline',[(68,flag[3]+11),(flag[2],flag[3]+11)],4)
        if f<24:
            c.line('fictional_circuit',self.map,2,195)
            c.dot('track_position',*self.map[f],4)
            number('speed_kph',68,1386,'.0f',' km/h')
        elif f<48:
            number('ers_kw',68,1230,'+.0f',' kW','ERS-K  ')
            if d['throttle'][f]==1.:
                c.text('throttle',68,1276,'FULL THROTTLE',24,column='throttle',value=1.)
            history=np.arange(23,f+1)
            progress=(history-23)/24.
            x=68+450*progress
            y=1350-38*d['ers_kw'][history]/350
            throttle=np.column_stack([278+240*progress,1310-24*d['throttle'][history]])
            c.line('throttle_trace',throttle,2,225)
            c.line('signed_trace_zero',[(68,1350),(518,1350)],2,125)
            for n in range(1,len(history)):
                c.line('ers_trace',[(x[n-1],y[n-1]),(x[n],y[n])],4,
                       color=self.color(d['ers_kw'][history[n]]/350))
            for start,end,tag,txt,at in [(68,200,'harvest','HARVEST',-.80),
                                        (244,340,'coast','COAST',0.),
                                        (390,515,'deploy','DEPLOY',.8)]:
                c.line('legend_'+tag,[(start,1425),(end,1425)],4,color=self.color(at))
                c.text(tag,start,1440,txt)
        elif f<60 or 252<=f<276:
            for j,(key,title,low,hi) in enumerate([('front_flap_deg','FRONT',4,22),('rear_flap_deg','REAR',7,31)]):
                x=68+j*276
                number(key,x,1384,'.1f','°',title+'  ',24)
                c.line(title+'_angle_rail',[(x,1444),(x+220,1444)],2,186)
                dx=(d[key][f]-low)/(hi-low)*220
                c.line(title+'_angle_tick',[(x+dx,1435),(x+dx,1453)],2)
                actuator=parts['B15' if j==0 else 'B22']['anchor']
                ax,ay=actuator[:2]
                a=np.deg2rad(d[key][f])
                c.line(title+'_hinge_reference',[(ax,ay),(ax+28,ay)],2,155)
                c.line(title+'_hinge_angle',[(ax,ay),(ax+28*np.cos(a),ay-28*np.sin(a))],2,
                       column=key,value=float(d[key][f]))
        elif f<120:
            self.callouts(f,c,parts)
        elif f<180:
            number('speed_kph',68,1328,'.0f',' km/h')
            number('ay_g',68,1385,'+.2f',' g','LAT   ',24)
            number('steer_center_deg',68,1434,'+.1f','°','STEER ',24)
            theta=np.radians(np.linspace(-52,52,35))
            arc=np.column_stack([497+87*np.sin(theta),1454-87*np.cos(theta)])
            c.line('steering_arc',arc,2,182)
            road=d['steer_center_deg'][f]
            steering=d['steer_wheel_deg'][f]
            rad=np.radians(-steering)
            point=[497+87*math.sin(rad),1454-87*math.cos(rad)]
            c.line('steering_pointer',[[497,1454],point],2,column='steer_wheel_deg',value=float(steering),
                   road_angle_deg=float(road))
        elif f<252:
            self.arrows(f,c,parts)
            c.text('power_direction',68,1324,'DEPLOY' if d['ers_kw'][f]>=0 else 'HARVEST',40,'condensed')
            number('ers_kw',68,1390,'+.0f',' kW','ERS-K  ')
        else:
            number('speed_kph',68,1316,'.0f',' km/h')
            number('es_mj',68,1384,'.2f',' MJ','ES  ')
            c.line('usable_energy_window',[(68,1447),(479,1447)],2,160)
            level=68+411*d['es_soc_pct'][f]/100
            c.line('energy_store_level',[(68,1447),(level,1447)],4)
            c.line('energy_store_pointer',[(level,1439),(level,1455)],2)

    def callouts(self,f,c,parts):
        d=self.data
        plane=float(d['laser_y_m'][f])
        if d['laser_alpha'][f]<.48:
            return
        targets=[]
        for pid,title in PART_NAMES.items():
            node=parts.get(pid)
            if not node or 'box' not in node:
                continue
            interval=node.get('scan_y')
            if 'reference_y_m' in node:
                ref=float(node['reference_y_m'])
            elif interval:
                ref=float(sum(interval)/2)
            else:
                continue
            # Y above the plane is cut away. Prefer the exported surviving mesh
            # sample at the cut; a fallback centroid must remain behind the cut.
            section=node.get('section_anchor')
            if section is not None:
                dist=plane-float(node.get('section_y',ref))
                if -.012<=dist<=.30:
                    targets.append((abs(dist),pid,title,ref,node,section))
            elif 0.<=plane-ref<=.48:
                targets.append((.4+abs(plane-ref-.14),pid,title,ref,node,node.get('anchor')))
        for _,pid,title,ref,node,anchor in sorted(targets):
            if sum('part_id' in b for b in c.labels)>=2:
                break
            bbox=node['box']
            center=anchor or [(bbox[0]+bbox[2])/2,(bbox[1]+bbox[3])/2]
            ax,ay=map(float,center[:2])
            if not legal((ax-4,ay-4,ax+4,ay+4)):
                continue
            # Place outside the silhouette of the annotated part, with a short
            # orthogonal leader. Drop the label if all readable placements clash.
            home_x,home_y=PART_LANES[pid]
            lanes=(home_x,72 if home_x>540 else 652)
            placed=False
            for lane in lanes:
                for shift in (0,-64,64,-122,122):
                    y=round(np.clip(home_y+shift,366,1450)/4)*4
                    box=c.textbox(lane,y,title.upper(),32,'condensed')
                    if (not legal(box) or overlaps(box,bbox,12) or
                            any(overlaps(box,b['box'],18) for b in c.labels)):
                        continue
                    right=box[2]<ax
                    end=[box[2]+10 if right else box[0]-10,box[1]+(box[3]-box[1])/2]
                    elbow=[end[0]+(28 if right else -28),end[1]]
                    if not c.line('part_leader',[(ax,ay),elbow,end],4,part_id=pid,
                                  anchor=[ax,ay],plane_y_m=plane,part_y_m=ref,
                                  anchor_y_m=node.get('section_y',ref)):
                        continue
                    c.dot('attachment',ax,ay,3)
                    c.text('part_name',lane,y,title.upper(),32,'condensed',part_id=pid,
                           anchor=[ax,ay],part_box=bbox,plane_y_m=plane,part_y_m=ref,
                           anchor_y_m=node.get('section_y',ref))
                    placed=True
                    break
                if placed:
                    break

    def arrows(self,f,c,parts):
        if abs(self.data['ers_kw'][f])<28:
            return
        flow=float(self.energy_path[f]/.10)
        for side in ('l','r'):
            key='RL' if side=='l' else 'RR'
            ids=['B32','B33','B35','B37','B40','B41','B42','B43' if side=='l' else 'B44',key+'05',key+'11']
            route=[]
            for pid in ids:
                node=parts.get(pid)
                if not node or not node.get('onpath') or abs(node.get('field',0))<.08:
                    continue
                box=node['box']
                point=node.get('anchor') or [(box[0]+box[2])/2,(box[1]+box[3])/2]
                route.append(point[:2])
            if len(route)<2:
                continue
            a=np.array(route)
            distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
            for fraction in ((flow+.55)%1,(flow+.05)%1):
                # Draw the shared section just once. Both branches receive an arrow
                # only after the path has reached the differential.
                if side=='r' and fraction<.64:
                    continue
                at=fraction*distance[-1]
                sample=lambda q:np.array([np.interp(q,distance,a[:,i]) for i in (0,1)])
                tip=sample(at)
                direction=sample(min(distance[-1],at+4))-sample(max(0,at-4))
                length=np.linalg.norm(direction)
                if length<1:
                    continue
                direction/=length
                normal=np.array([-direction[1],direction[0]])
                c.line('rear_power_arrow',[tip-12*direction+5*normal,tip,tip-12*direction-5*normal],
                       2,path=side,column='ers_kw',value=float(self.data['ers_kw'][f]))


def selection(arg):
    values=[]
    for term in arg.replace('..','-').split(','):
        ends=term.strip().split('-')
        values.extend(range(int(ends[0]),int(ends[-1])+1))
    if not values or min(values)<0 or max(values)>384:
        raise ValueError('Select frames 0..383; 384 is the optional validation copy')
    return sorted(set(values))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames',default='0-383')
    parser.add_argument('--input-dir',type=Path,default=ROOT/'renders'/'raw')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'renders'/'comp')
    parser.add_argument('--track',type=Path,default=ROOT/'board'/'track2d.json')
    parser.add_argument('--audit',type=Path,default=ROOT/'board'/'hud-audit.json')
    parser.add_argument('--size',default='auto',help='auto, 4k, or WxH; checks native source resolution')
    parser.add_argument('--layout-only',action='store_true',help='Compute label bounds and tracked sound cues before plates finish')
    args=parser.parse_args()
    if not args.layout_only:
        args.output_dir.mkdir(parents=True,exist_ok=True)
    args.audit.parent.mkdir(parents=True,exist_ok=True)
    tele=Telemetry()
    indices=selection(args.frames)
    required=any(48<=i%384<120 or 180<=i%384<276 for i in indices)
    if required and not args.track.is_file():
        raise FileNotFoundError('Component-tracked shots require '+str(args.track))
    tracks=json.loads(args.track.read_text(encoding='utf-8-sig')) if args.track.is_file() else {}
    frames=tracks.get('frames',tracks)
    audit={'frame_size':[W,H],'safe_box':SAFE,'source_table_sha256':tele.signature,'frames':{}}
    if args.audit.exists():
        prior=json.loads(args.audit.read_text(encoding='utf-8-sig'))
        if prior.get('source_table_sha256')==tele.signature:
            audit['frames']=prior['frames']
    for i in indices:
        obj=frames.get(str(i),frames.get(f'{i:04d}',{}))
        if (48<=i%384<120 or 180<=i%384<276) and not obj.get('parts'):
            raise ValueError(f'No projected parts found for f{i}')
        if args.layout_only:
            c=Canvas(W,H,True)
            tele.frame(i,c,obj.get('parts',{}))
            audit['frames'][str(i)]={'labels':c.labels,'graphics':c.graphics,'composited':False}
            continue
        src=args.input_dir/f'{i:04d}.png'
        dst=args.output_dir/f'{i:04d}.png'
        raw=cv2.imread(str(src),cv2.IMREAD_UNCHANGED)
        if raw is None or raw.dtype!=np.uint16 or raw.ndim!=3 or raw.shape[2] not in (3,4):
            raise ValueError(str(src)+' must be a 16-bit RGB/RGBA plate')
        h,w=raw.shape[:2]
        if w*H!=h*W:
            raise ValueError(str(src)+' must use the 9:16 framing')
        check_size='2160x3840' if args.size.lower()=='4k' else args.size.lower()
        if check_size!='auto' and check_size!=f'{w}x{h}':
            raise ValueError(f'Expected {check_size}; input is {w}x{h}')
        if 336<=i<384:
            shutil.copyfile(src,dst)
            audit['frames'][str(i)]={'labels':[],'graphics':[],'source_preserved':True,'composited':True}
            continue
        c=Canvas(w,h)
        tele.frame(i,c,obj.get('parts',{}))
        c.composite(raw)
        if not cv2.imwrite(str(dst),raw,[cv2.IMWRITE_PNG_COMPRESSION,2]):
            raise OSError(f'Failed writing {dst}')
        audit['frames'][str(i)]={'labels':c.labels,'graphics':c.graphics,'composited':True}
    args.audit.write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if args.layout_only:
        print(f'Computed native label and leader coordinates for {len(indices)} frames')
    else:
        print(f'Composited {len(indices)} 16-bit frames in {args.output_dir}')


if __name__=='__main__':
    main()
