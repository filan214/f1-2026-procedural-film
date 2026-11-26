"""Draw the physics timing board straight from the numeric production table."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[1]
D = np.load(R/"sim/cycle.npz")
P = json.loads((R/"sim/physics.json").read_text())
PAL = json.loads((R/"sim/palette.json").read_text())["stops"]
mono = "C:/Program Files/JetBrains/PyCharm 2025.3.3/jbr/lib/fonts/JetBrainsMono-Regular.ttf"
data = ImageFont.truetype(mono,13)
small = ImageFont.truetype(mono,11)
head = ImageFont.truetype(str(R/"fonts/BarlowCondensed-Regular.ttf"),33)

def colour(p):
    v = p/350
    x = np.array([s[0] for s in PAL])
    rgb = np.array([bytes.fromhex(s[1][1:]).hex() for s in PAL])
    colors = np.array([list(bytes.fromhex(c)) for c in rgb])
    return tuple(int(np.interp(v,x,colors[:,k])) for k in range(3))

def sheet():
    img = Image.new("RGB",(1536,1096),"#121417")
    draw = ImageDraw.Draw(img)
    draw.text((18,8),"MODE SWITCH    /    SIMULATION TIMING",font=head,fill="white")
    draw.text((620,24),f"STEP 6 FRAMES     30 FPS     CLOCK ×{P['k']:.4f}     {P['sector_length_m']:.0f} m",font=data,fill="#bfc3ca")
    for ix,f in enumerate(range(0,384,6)):
        x, y = 12+190*(ix%8), 65+128*(ix//8)
        draw.rectangle((x,y,x+183,y+121), fill="#1d2024")
        draw.text((x+9,y+6),f"{f:03d}",font=data,fill="white")
        draw.text((x+62,y+7),str(D['mode'][f]).upper(),font=small,fill="#bec3c6")
        draw.text((x+9,y+28),f"{D['speed_kph'][f]:6.1f} km/h",font=data,fill="#ecedf0")
        draw.text((x+9,y+48),f"{D['ers_kw'][f]:+6.1f} kW",font=data,fill="#ecedf0")
        draw.line((x+9,y+88,x+173,y+88),fill="#55585e",width=1)
        indices = np.arange(f-20,f+1)%384
        for j in range(1,len(indices)):
            a,b = indices[j-1:j+1]
            draw.line((x+9+8*(j-1),y+88-D['ers_kw'][a]/350*15,
                       x+9+8*j,y+88-D['ers_kw'][b]/350*15),fill=colour(D['ers_kw'][b]),width=3)
        draw.text((x+9,y+102),f"ES {D['es_mj'][f]:.3f} MJ",font=small,fill="#bfc2c5")
    img.save(R/"board/sim-contact.png")
    # These tiles retain their native pixels.
    crops = Image.new("RGB",(3*184,2*122),"#151619")
    for i,f in enumerate([36,48,90,150,210,252]):
        ix = f//6
        x,y = 12+190*(ix%8),65+128*(ix//8)
        crops.paste(img.crop((x,y,x+184,y+122)),(184*(i%3),122*(i//3)))
    crops.save(R/"board/sim-detail.png")

if __name__ == "__main__":
    sheet()
