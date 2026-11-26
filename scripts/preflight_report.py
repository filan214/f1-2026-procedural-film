"""Read benchmark observations, verify image headers and prepare the preflight board."""
from pathlib import Path
import json
import struct
import sys

import cv2
import numpy as np
import scipy
from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version

ROOT = Path(__file__).resolve().parents[1]
tests = json.loads((ROOT / "board/benchmark.json").read_text())
times = tests["times_s"]
out = ROOT / "renders/preflight"
fontpath = Path("C:/Program Files/JetBrains/PyCharm 2025.3.3/jbr/lib/fonts/JetBrainsMono-Regular.ttf")
font = ImageFont.truetype(str(fontpath), 15)
title = ImageFont.truetype(str(ROOT / "fonts/BarlowCondensed-Regular.ttf"), 38)
sheet = Image.new("RGB", (816, 630), "#131517")
draw = ImageDraw.Draw(sheet)
draw.text((22,14),"MODE SWITCH    /    RENDER PREFLIGHT", font=title, fill="#f4f4f2")
for i, (name,label) in enumerate([("cube","CUBE"),("proxy","200,000 POLYGONS")]):
    path = out / (name + ".png")
    header = path.read_bytes()[:29]
    assert struct.unpack(">II", header[16:24]) == (540,960) and header[24] == 16
    im = Image.open(path).convert("RGB")
    left = 20 + i*402
    sheet.paste(im.resize((270,480), Image.Resampling.LANCZOS),(left,76))
    crop = im.crop((222,420,326,524))
    sheet.paste(crop,(left+278,76))
    draw.text((left+278,191),"1:1 CROP",font=font,fill="#c6c9c9")
    draw.text((left,570),f"{label}   {times[name]:.3f} s",font=font,fill="white")
    draw.text((left,596),"540 × 960   /   128 SAMPLES",font=font,fill="#a7adb0")
sheet.save(ROOT / "board/preflight.png")

regular, hook = times["proxy_full"], times["proxy_hook"]
report = f"""# Render preflight

| Check | Verified result |
|---|---|
| Blender and colour | 5.2.1 LTS, Khronos PBR Neutral, exposure −1, RGB PNG at 16 bits per channel |
| Blender MCP | Installed server 2.3.1, installed add-on 2.0, protocol 16. The MCP code call created the benchmark scene. |
| Cycles | {tests['device'][0]}, OptiX rendering and denoising, 6 GiB VRAM |
| FFmpeg | 8.1.1 full build |
| Isolated Python | {sys.version.split()[0]}, NumPy {np.__version__}, SciPy {scipy.__version__}, OpenCV {cv2.__version__}, Pillow {pillow_version} |
| Type | JetBrains Mono Regular from local PyCharm. Barlow Condensed Regular and OFL downloaded with permission. |
| 540 × 960 cube | {times['cube']:.3f} s at 128 samples, threshold 0.03, first render of process |
| 540 × 960 proxy | {times['proxy']:.3f} s at 128 samples, threshold 0.03, 200,000 polygons |
| 1080 × 1920 proxy | {regular:.3f} s at 128 samples and {hook:.3f} s at 512 samples, threshold 0.01 for the hook |
| 384-frame proxy estimate | {(360*regular+24*hook)/60:.1f} minutes, using measured full-resolution rates for both sample budgets |

Wall-clock times cover synchronization, tracing, denoising and writing the PNG. The cube includes first-render startup. The proxy omits the finished car's geometry, shaders, articulated motion and section transparency. The seven hero tests provide the next estimate. The projection excludes stills, encoding, QC, assets and revisions.
"""
(ROOT / "board/PREFLIGHT.md").write_text(report, encoding="utf-8")
