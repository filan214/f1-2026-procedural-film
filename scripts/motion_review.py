"""Encode the 64-frame timing review from the every-sixth-frame checkpoint."""
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
frames=range(0,384,6)
subprocess.run([sys.executable,"scripts/hud.py","--frames",",".join(map(str,frames)),
                "--input-dir","renders/contact","--output-dir","renders/contact-hud",
                "--audit","board/contact-hud-audit.json"],cwd=ROOT,check=True)
listing=ROOT/"board/review-frames.ffconcat"
lines=["ffconcat version 1.0"]
for frame in frames:
    lines.extend([f"file '../renders/contact-hud/{frame:04}.png'","duration 0.2"])
lines.append("file '../renders/contact-hud/0378.png'")
listing.write_text("\n".join(lines)+"\n",encoding="utf-8")
movie=ROOT/"board/modeswitch_motion_review.mp4"
pending=movie.with_suffix(".partial.mp4")
filters=("fps=5,format=gbrp16le,zscale=matrixin=gbr:primariesin=709:transferin=iec61966-2-1:"
         "rangein=full:matrix=gbr:primaries=709:transfer=709:range=full,format=gbrp16le,"
         "scale=432:768:flags=lanczos:out_color_matrix=bt709:out_range=tv")
subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0",
                "-i",str(listing),"-i","deliver/audio/mix.wav","-vf",filters,"-c:v","libx264",
                "-threads","2","-crf","16","-pix_fmt","yuv420p","-colorspace","bt709",
                "-color_trc","bt709","-color_primaries","bt709","-c:a","aac","-b:a","192k",
                "-t","12.8","-movflags","+faststart",str(pending)],cwd=ROOT,check=True)
pending.replace(movie)
