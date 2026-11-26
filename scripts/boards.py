"""Assemble the MODE SWITCH image boards and portrait cover from completed renders."""

import argparse
import csv
from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
MONO = Path("C:/Program Files/JetBrains/PyCharm 2025.3.3/jbr/lib/fonts/JetBrainsMono-Regular.ttf")
BG = "#101215"
TEXT = "#efece6"
MUTED = "#b4b7b9"
DIM = "#8b9094"
RULE = "#3b4146"
AMBER = "#f89a58"
MODES = (("straight", 40), ("corner", 204))
VIEWS = ("plan", "front", "rear")
PASSES = (("solid", "Solid"), ("section", "Laser section"), ("field", "Energy field"))
EXTREMES = (0, 48, 90, 150, 210, 252, 370)


@lru_cache(maxsize=40)
def face(root, size, mono=False):
    path = MONO if mono else root/"fonts/BarlowCondensed-Regular.ttf"
    return ImageFont.truetype(str(path), size)


def text(draw, where, label, font, color=TEXT, align="lt"):
    draw.text(where, label, font=font, fill=color, anchor=align)


def source(path, expected=None):
    if not path.is_file():
        raise FileNotFoundError(f"Required render is missing: {path}")
    with Image.open(path) as opened:
        if expected and opened.size != expected:
            raise ValueError(f"{path} has dimensions {opened.size}; expected {expected}")
        return opened.convert("RGB")


def publish(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".partial.png")
    image.save(temporary, format="PNG", compress_level=7)
    temporary.replace(path)
    print(f"{path.name}  {image.width} × {image.height}", flush=True)


def masthead(board, root, title, meta):
    ink = ImageDraw.Draw(board)
    text(ink, (28, 20), title, face(root, 46))
    text(ink, (board.width-28, 39), meta, face(root, 14, True), MUTED, "rt")
    ink.line((28, 78, board.width-29, 78), fill=RULE)
    return ink


def simulation(root):
    with (root/"sim/cycle.csv").open(newline="", encoding="utf-8") as handle:
        return {int(row["frame"]): row for row in csv.DictReader(handle)}


def lookdev_path(root, mode, view, kind):
    return root/"renders/lookdev"/f"{mode}_{view}_{kind}.png"


def tracking(root):
    path = root/"board/track2d.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def projected_support(tracks, frame, ids=()):
    parts = tracks.get(str(frame), {}).get("parts", {})
    boxes = [parts[pid]["box"] for pid in (ids or parts) if pid in parts]
    if not boxes:
        return None
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def detail(image, tracks, frame, ids, fallback, size):
    support = projected_support(tracks, frame, ids)
    if support is None:
        cx, cy = fallback
    else:
        cx = (support[0]+support[2])/(2*1080)
        cy = (support[1]+support[3])/(2*1920)
    width, height = size
    if width > image.width or height > image.height:
        raise ValueError("A native crop exceeds its source dimensions")
    x = max(0, min(image.width-width, round(cx*image.width-width/2)))
    y = max(0, min(image.height-height, round(cy*image.height-height/2)))
    return image.crop((x, y, x+width, y+height)), (x, y)


def crop_sheet(root, title, records, columns, dest, size=(338, 224), source_size=(540,960)):
    tracks = tracking(root)
    w, h = size
    gap, caption = 12, 52
    rows = (len(records)+columns-1)//columns
    board = Image.new("RGB", (56+columns*w+(columns-1)*gap, 98+rows*(h+caption)+20), BG)
    ink = masthead(board, root, title, "1:1 SOURCE PIXELS")
    for i, (path, title, label, frame, ids, fallback) in enumerate(records):
        tile, (sx, sy) = detail(source(path,source_size), tracks, frame, ids, fallback, size)
        x, y = 28+(i%columns)*(w+gap), 97+(i//columns)*(h+caption)
        board.paste(tile, (x,y))
        text(ink, (x+1,y+h+7), title, face(root,22))
        text(ink, (x+1,y+h+31), f"{label}   ({sx}, {sy})", face(root,11,True), MUTED)
    publish(board, root/"board"/dest)


def lookdev(root):
    tw, th, label_w, gap, group_gap = 216, 384, 92, 6, 24
    group_w = 3*tw+2*gap
    left = 28+label_w
    width = left+2*group_w+group_gap+28
    board = Image.new("RGB", (width, 175+3*th+2*12+28), BG)
    ink = masthead(board, root, "Look development", "MODE SWITCH   /   18 VIEWS   /   540 × 960 SOURCES")
    for m, (mode, frame) in enumerate(MODES):
        base = left+m*(group_w+group_gap)
        text(ink, (base,94), f"{mode.title()} Mode", face(root,31))
        text(ink, (base+group_w,105), f"FRAME {frame:03}", face(root,15,True), MUTED, "rt")
        ink.line((base,133,base+group_w-1,133), fill=RULE)
        for k,(kind, label) in enumerate(PASSES):
            x = base+k*(tw+gap)
            text(ink,(x,145),label,face(root,20),MUTED)
            for j,view in enumerate(VIEWS):
                y = 175+j*(th+12)
                frame_im = source(lookdev_path(root,mode,view,kind), (540,960))
                board.paste(frame_im.resize((tw,th),Image.Resampling.LANCZOS), (x,y))
                if k==0 and m==0:
                    text(ink,(28,y+3),view.title(),face(root,28))
    publish(board,root/"board/lookdev.png")
    cases = [
        ("straight","front","solid","Front wing and flap slots",48,("B10","B11"),(.68,.59)),
        ("straight","plan","solid","Halo and cockpit",0,("B24","B29"),(.50,.48)),
        ("straight","plan","section","Laser section through the fuel cell",0,("B31",),(.5,.55)),
        ("corner","front","section","Laser section through the power unit",48,("B38","B46"),(.33,.41)),
        ("straight","rear","field","Rear driveline during recovery",204,("B42","B43","B44"),(.50,.47)),
        ("corner","rear","field","Rear axle and wing during deployment",204,("B18","B42"),(.50,.46))]
    rec = [(lookdev_path(root,m,v,k),desc,f"F{dict(MODES)[m]:03}   {v.upper()} / {k.upper()}",
            shot_frame,ids,xy) for m,v,k,desc,shot_frame,ids,xy in cases]
    crop_sheet(root,"Look development details",rec,3,"lookdev-crops.png")


def contact(root):
    tw, th, gap, pitch = 153, 272, 8, 309
    width = 56+tw*8+gap*7
    board = Image.new("RGB",(width, 98+8*pitch+12),BG)
    ink = masthead(board,root,"Replay contact sheet","MODE SWITCH   /   EVERY 6 FRAMES   /   30 FPS")
    for i,frame in enumerate(range(0,384,6)):
        im = source(root/"renders/contact"/f"{frame:04d}.png", (216,384))
        x,y = 28+(i%8)*(tw+gap), 96+(i//8)*pitch
        board.paste(im.resize((tw,th), Image.Resampling.LANCZOS),(x,y))
        text(ink,(x+1,y+th+7),f"{frame:03}",face(root,17,True))
        text(ink,(x+tw-1,y+th+9),f"{frame/30:.1f} s",face(root,12,True),DIM,"rt")
    publish(board,root/"board/render-contact.png")


def extremes(root):
    tw, th, gap = 216, 384, 9
    data = simulation(root)
    board = Image.new("RGB",(56+7*tw+6*gap,576),BG)
    ink = masthead(board,root,"Render checkpoints","MODE SWITCH   /   7 FRAMES   /   540 × 960 SOURCES")
    labels = ("Hook","Flap actuation","Laser section","Apex","Exit deployment","Rear actuation","Clean return")
    records = []
    targets = [(("B10","B11"),(.50,.17),"Front wing"),(("B10","B12"),(.68,.59),"Flap slots"),
               (("B31","B46"),(.42,.45),"Sectioned internals"),(("B42","B43","B44"),(.50,.72),"Rear axle at apex"),
               (("B41","B42"),(.5,.48),"Driveline"),(("B19","B20"),(.45,.40),"Rear flap"),
               (("B24","B29"),(.50,.49),"Halo and driver")]
    for i,(frame,label,(ids,xy,part)) in enumerate(zip(EXTREMES,labels,targets)):
        path = root/"renders/extremes"/f"{frame:04d}.png"
        x, y = 28+i*(tw+gap), 98
        im = source(path, (540,960))
        board.paste(im.resize((tw,th), Image.Resampling.LANCZOS), (x,y))
        row = data[frame]
        text(ink,(x,y+th+9),f"F{frame:03}  {label}",face(root,23))
        text(ink,(x,y+th+39),f"{float(row['speed_kph']):.1f} km/h",face(root,14,True),MUTED)
        text(ink,(x,y+th+60),f"ERS {float(row['ers_kw']):+.1f} kW",face(root,13,True),MUTED)
        records.append((path,part,f"F{frame:03}   {label.upper()}",frame,ids,xy))
    publish(board,root/"board/extremes.png")
    crop_sheet(root,"Checkpoint details",records,4,"extremes-crops.png",(304,202))


def cover(root, path=None):
    if path is None:
        choices = [root/"deliver/stills/01_hook.png",root/"renders/raw/0000.png"]
        path = next((p for p in choices if p.exists()),choices[-1])
    im = source(path)
    if im.width*16 != im.height*9 or im.width < 1080:
        raise ValueError(f"Cover requires a portrait frame at 1080 × 1920 or larger: {path}")
    canvas_size = (1080,1920)
    if im.size != canvas_size:
        im = im.resize(canvas_size,Image.Resampling.LANCZOS)
    # The top-down camera's projected support is normalized to the 1080 master. The
    # fallback is measured from the equivalent 50% plan render for this locked camera.
    bounds = projected_support(tracking(root),0) or (258,122,822,1658)
    x0,y0,x1,y1 = bounds
    s = min(880/(x1-x0),1080/(y1-y0))
    ww,hh = round(im.width*s),round(im.height*s)
    photo = im.resize((ww,hh),Image.Resampling.LANCZOS)
    px = round(540-s*(x0+x1)/2)
    py = round(478-s*y0)
    board = Image.new("RGB",canvas_size,"#101316")
    # Fade only the unused periphery of the photograph into the matte.
    def edge_mask(length, ramp):
        lut = []
        for i in range(length):
            t=min(1,max(0,min(i,length-1-i)/max(1,ramp)))
            lut.append(round(255*t*t*(3-2*t)))
        return bytes(lut)
    rx = max(1,min(round((x0*ww/im.width)*.77),round(((1080-x1)*ww/im.width)*.77)))
    ry = max(1,min(round(y0*s*.82),round((1920-y1)*s*.82)))
    hmask=Image.frombytes("L",(ww,1),edge_mask(ww,rx)).resize((ww,hh))
    vmask=Image.frombytes("L",(1,hh),edge_mask(hh,ry)).resize((ww,hh))
    board.paste(photo,(px,py),ImageChops.multiply(hmask,vmask))
    ink = ImageDraw.Draw(board)
    row = simulation(root)[0]
    text(ink,(68,268),"2026 GRAND PRIX SIMULATION",face(root,21,True),MUTED)
    text(ink,(1012,268),f"{row['mode'].upper()} MODE",face(root,21,True),MUTED,"rt")
    text(ink,(62,309),"MODE SWITCH",face(root,200))
    ink.line((68,1590,1012,1590),fill="#596066",width=2)
    telemetry = [("Speed",f"{float(row['speed_kph']):.1f} km/h"),
                 ("Gear",row["gear"]),("ERS output",f"{float(row['ers_kw']):+.1f} kW")]
    for x,(name,value) in zip((68,488,736),telemetry):
        text(ink,(x,1606),name.upper(),face(root,16,True),MUTED)
        text(ink,(x,1634),value,face(root,32,True),AMBER if name=="ERS output" else TEXT)
    publish(board,root/"deliver/modeswitch_cover.png")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--lookdev",action="store_true")
    p.add_argument("--extremes",action="store_true")
    p.add_argument("--contact",action="store_true")
    p.add_argument("--cover",nargs="?",const="auto",metavar="FRAME_0_PNG")
    args=p.parse_args()
    root=args.root.resolve()
    if not any((args.lookdev,args.extremes,args.contact,args.cover)):
        p.error("Select --lookdev, --extremes, --contact or --cover [FRAME_0_PNG].")
    if args.lookdev: lookdev(root)
    if args.extremes: extremes(root)
    if args.contact: contact(root)
    if args.cover: cover(root,None if args.cover=="auto" else Path(args.cover).resolve())


if __name__=="__main__":
    main()
