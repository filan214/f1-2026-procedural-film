"""Composite the five portrait 4K frames and author the grid-safe cover."""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
NAMES={0:"01_hook",48:"02_flap_snap",90:"03_section",210:"04_deploy",370:"05_clean"}
if __name__=="__main__":
    subprocess.run([sys.executable,"scripts/hud.py","--frames",",".join(str(f) for f in NAMES),
                    "--input-dir","renders/stills","--output-dir","renders/stills-composite",
                    "--size","4k","--audit","board/stills-hud-audit.json"],cwd=ROOT,check=True)
    out=ROOT/"deliver/stills"
    out.mkdir(exist_ok=True)
    for frame,name in NAMES.items():
        shutil.copyfile(ROOT/"renders/stills-composite"/f"{frame:04d}.png",out/(name+".png"))
    subprocess.run([sys.executable,"scripts/boards.py","--cover","renders/stills/0000.png"],cwd=ROOT,check=True)
