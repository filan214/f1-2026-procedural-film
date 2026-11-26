"""Estimate the sequence from the latest full-resolution GPU measurements."""
import json
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[1]
if __name__=="__main__":
    samples={}
    for line in (ROOT/"board/render-times.jsonl").read_text(encoding="utf-8").splitlines():
        row=json.loads(line)
        if row["stage"]=="production" and row["pct"]==100:
            samples[row["frame"]]=row["seconds"]
    groups=[("hook",24,[0,384]),("superclip solid",12,[370,382,383]),("superclip field",12,[40]),
            ("front mode switch",12,[252]),("section",60,[90]),("apex",60,[150]),
            ("deploy",72,[210]),("rear mode switch",24,[252]),("straight field",48,[40,150]),
            ("straight solid and clean",60,[370,382,383])]
    assert sum(n for name,n,frames in groups)==384
    estimates=[{"act":name,"frames":count,"seconds_per_frame":median(samples[f] for f in frames)}
               for name,count,frames in groups]
    seconds=sum(r["frames"]*r["seconds_per_frame"] for r in estimates)
    result={"projected_render_hours":seconds/3600,"groups":estimates,
            "raw_measured_seconds":samples,"scope":"384 full-resolution film frames; stills and postproduction excluded."}
    (ROOT/"board/hero-estimate.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    from film_qa import seam_audit,Spec
    seam=seam_audit(ROOT,json.loads((ROOT/"board/track2d.json").read_text(encoding="utf-8")),Spec())
    (ROOT/"board/full-resolution-seam-probe.json").write_text(json.dumps(seam,indent=2))
    if not seam["passed"]:
        raise RuntimeError("Inspect the four full-size seam samples in board/full-resolution-seam-probe.json.")
