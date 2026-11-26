"""Periodic samples and fixed world-space tunnel stations."""
from pathlib import Path
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
N = 384


class Cycle:
    def __init__(self):
        self.meta = json.loads((ROOT/"sim/physics.json").read_text())
        self.k = self.meta["k"]
        self.length = self.meta["sector_length_m"]
        self.end = self.meta["virtual_frame_384"]
        with np.load(ROOT/"sim/cycle.npz") as table:
            self.v = {key: np.append(table[key],self.end[key]) for key in table.files}
        self.strips = int(np.floor(self.length/(2.5*self.v["speed_mps"].max()*self.k/30)))
        self.spacing = self.length/self.strips
        self.ratio = self.spacing/(self.v["speed_mps"].max()*self.k/30)

    def value(self,key,f):
        q,local = divmod(f,N)
        i = int(local)
        blend = local-i
        series = self.v[key]
        if series.dtype.kind in "US" or key=="gear":
            return series[i]
        result = series[i]+(series[i+1]-series[i])*blend
        if key.startswith("wheel_") or key in ("s_m","heading_rad"):
            result += q*(series[-1]-series[0])
        return float(result)

    def track(self,f):
        q,local = divmod(f,N)
        xy = np.array([self.value(key,local) for key in ("track_x_m","track_y_m")])
        if int(q)%2:
            xy = np.array([self.end["track_x_m"],self.end["track_y_m"]])-xy
        return xy, self.value("heading_rad",f)

    def station(self,s):
        q,local=divmod(s,self.length)
        f=np.interp(local,self.v["s_m"],np.arange(N+1))
        return self.track(int(q)*N+f)

    def field(self,pos,f):
        current=self.value("ers_kw",f)
        lag=round(4*(pos if current>=0 else 1-pos))
        if abs(current)<1e-6:
            return 0.
        power=self.value("ers_kw",f-lag)
        return power/350. if np.sign(power)==np.sign(current) else 0.


def pass_at(f):
    f = math.floor(f)%N
    if 60<=f<120:
        return 1
    return 2 if 36<=f<48 or 120<=f<252 or 276<=f<324 else 0
