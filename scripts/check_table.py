"""Check independently that the simulation export used by the film is auditable."""
import csv
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def check():
    with np.load(ROOT / "sim/cycle.npz", allow_pickle=False) as data:
        with (ROOT / "sim/cycle.csv").open(newline="", encoding="utf-8-sig") as file:
            rows = list(csv.DictReader(file))
        assert len(rows) == 384 and np.array_equal(data["frame"], np.arange(384))
        maxdiff = {}
        for key in data.files:
            col = data[key]
            if key not in rows[0] or col.shape != (384,):
                continue
            values = [row[key] for row in rows]
            if col.dtype.kind in "fiu":
                delta = np.abs(col-np.asarray(values, dtype=float))
                maxdiff[key] = float(delta.max())
                if not np.allclose(col, np.asarray(values, dtype=float), atol=1e-5, rtol=1e-7):
                    raise ValueError(f"CSV/NPZ mismatch in {key}, frame {delta.argmax()}")
            elif not np.array_equal(col.astype(str), values):
                raise ValueError(f"CSV/NPZ mismatch in {key}")
        speed, power = data["speed_kph"], data["ers_kw"]
        limit = np.maximum(0, np.minimum.reduce([np.full(384,350.),1800-5*speed,6900-20*speed]))
        mode = np.char.lower(data["mode"].astype(str))
        violations = {
            "absolute_power": int(np.sum(np.abs(power)>350.00001)),
            "ordinary_deploy_taper": int(np.sum(power-limit>1e-5)),
            "braking_in_straight_mode": int(np.sum((data["brake"]>1e-6) & (mode=="straight"))),
            "superclip_while_off_full_throttle": int(np.sum((power[24:48]<-.01) & (data["throttle"][24:48]<.99999))),
        }
        result = {
            "rows":len(rows), "numeric_columns_compared": len(maxdiff),
            "worst_csv_rounding_absolute": max(maxdiff.values()),
            "apex_frame":int(speed.argmin()), "brake_on_frame":int(np.where(data["brake"]>1e-6)[0][0]),
            "frame_48_mode":str(data["mode"][48]),"frame_252_mode":str(data["mode"][252]),
            "power_range_kw":[float(power.min()),float(power.max())],
            "es_swing_mj":float(np.ptp(data["es_mj"])), "violations": violations,
        }
        if any(violations.values()) or result["es_swing_mj"] > 4.00001:
            raise ValueError(result)
        (ROOT / "board/table-check.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    check()
