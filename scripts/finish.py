"""Encode the MODE SWITCH release and probe each staged stream before publishing it."""

import argparse
import json
import os
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
COLOUR = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
          "-color_trc", "bt709", "-bsf:v", "h264_metadata=video_full_range_flag=0:"
          "colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1"]


@dataclass(frozen=True)
class Spec:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    count: int = 384
    stress_width: int = 720
    stress_height: int = 1280


def probe(path, count=False):
    command = ["ffprobe", "-v", "error"]
    if count:
        command += ["-count_frames"]
    command += ["-show_streams", "-show_format", "-of", "json", str(path)]
    return json.loads(subprocess.check_output(command))


def verify(path, spec, width, height):
    info = probe(path, count=True)
    video, audio = ([s for s in info["streams"] if s["codec_type"] == k] for k in ("video", "audio"))
    if len(video) != 1 or len(audio) != 1:
        raise ValueError(f"{path.name}: expected one video and one audio stream")
    v, a = video[0], audio[0]
    expected = {"codec_name": "h264", "width": width, "height": height, "pix_fmt": "yuv420p",
                "color_space": "bt709", "color_primaries": "bt709", "color_transfer": "bt709",
                "color_range": "tv"}
    wrong = [f"{key}={v.get(key)!r} expected {value!r}" for key, value in expected.items()
             if v.get(key) != value]
    if int(v["nb_read_frames"]) != spec.count or Fraction(v["avg_frame_rate"]) != spec.fps:
        wrong.append("video frame count/rate")
    if Fraction(v["r_frame_rate"]) != spec.fps:
        wrong.append("video nominal rate")
    for key, actual in (("container", info["format"]["duration"]), ("video", v["duration"]),
                        ("audio", a["duration"])):
        if abs(float(actual)-spec.count/spec.fps) > 1/24000:
            wrong.append(f"{key} duration={actual}")
    if a["codec_name"] != "aac" or int(a["sample_rate"]) != 48000 or a["channels"] != 2:
        wrong.append("audio codec, sample rate or channel count")
    if wrong:
        raise ValueError(f"{path.name}: {', '.join(wrong)}")
    return {"video": {k: v.get(k) for k in list(expected)+["profile", "r_frame_rate",
                       "avg_frame_rate","nb_read_frames","duration","bit_rate"]},
            "audio": {k: a.get(k) for k in ["codec_name","profile","sample_rate","channels",
                      "duration","bit_rate"]}, "container_duration_s": info["format"]["duration"],
            "size_bytes": path.stat().st_size}


def validate_pngs(directory, spec):
    expected = [directory / f"{f:04}.png" for f in range(spec.count)]
    for path in expected:
        with path.open("rb") as stream:
            head = stream.read(26)
        if len(head) != 26 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
            raise ValueError(f"Invalid PNG header: {path}")
        if struct.unpack(">II",head[16:24]) != (spec.width,spec.height):
            raise ValueError(f"Wrong dimensions: {path}")
    return expected


def run(command):
    subprocess.run(command, check=True, stdin=subprocess.DEVNULL)


def encode(root, spec=Spec(), preset="medium", threads=4):
    root = Path(root).resolve()
    board, deliver = root/"board", root/"deliver"
    qa = root/"renders"/"qa"
    for directory in [board, deliver, qa]:
        directory.mkdir(parents=True, exist_ok=True)
    comp, raw = (root/"renders"/name for name in ("comp", "raw"))
    for path in [comp, raw]:
        validate_pngs(path, spec)
    sound = deliver/"audio"/"mix.wav"
    stream = probe(sound)["streams"][0]
    if (int(stream["sample_rate"]) != 48000 or stream["channels"] != 2 or
            abs(float(stream["duration"])-spec.count/spec.fps) > 1/48000):
        raise ValueError("mix.wav must be an exact-length 48 kHz stereo programme")
    if not shutil.which("ffmpeg"):
        raise FileNotFoundError("ffmpeg")
    base=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-y","-filter_threads",str(threads)]
    seconds=f"{spec.count/spec.fps:.9f}"
    # Display-referred sRGB PNGs enter as full-range RGB. Convert the transfer curve before
    # the explicitly limited-range RGB-to-YCbCr matrix; bitstream and container carry 709.
    to709=("format=gbrp16le,zscale=matrixin=gbr:primariesin=709:transferin=iec61966-2-1:"
           "rangein=full:matrix=gbr:primaries=709:transfer=709:range=full,"
           "format=gbrp16le,scale=out_color_matrix=bt709:out_range=tv:flags=lanczos,"
           "format=yuv420p,setsar=1")
    video=["-c:v","libx264","-preset",preset,"-threads",str(threads),"-profile:v","high",
           "-pix_fmt","yuv420p","-r",str(spec.fps),"-fps_mode","cfr","-g",str(spec.fps*2)]
    # Bound the image sequence at its input. -frames:v on the output can truncate the AAC tail.
    def sequence(path):
        return ["-framerate",str(spec.fps),"-start_number","0","-thread_queue_size","4",
                "-t",seconds,"-i",str(path/"%04d.png")]
    publish={}
    reports={}
    with tempfile.TemporaryDirectory(prefix=".encode-",dir=qa) as temp:
        stage=Path(temp)
        def make(key, inputs, filt, rate, destination, width, height, audio_source):
            target=stage/(key+".mp4")
            passprefix=root/(".modeswitch-pass-"+uuid4().hex)
            try:
                opts=video+(["-b:v",rate,"-maxrate",rate,"-bufsize",str(2*int(rate))] if rate else ["-crf","15"])
                if rate:
                    run(base+inputs+["-map","0:v:0","-vf",filt]+opts+
                        ["-pass","1","-passlogfile",str(passprefix),"-an","-f","null",os.devnull])
                    opts+=["-pass","2","-passlogfile",str(passprefix)]
                audio_inputs=[] if audio_source is None else ["-i",str(audio_source)]
                audio_map="0:a:0" if audio_source is None else "1:a:0"
                audio_codec=["-c:a","copy"] if audio_source is None else ["-c:a","aac","-b:a","320k","-ar","48000","-ac","2"]
                run(base+inputs+audio_inputs+["-map","0:v:0","-map",audio_map,"-vf",filt]+opts+
                    audio_codec+COLOUR+["-t",seconds,"-movflags","+faststart+write_colr",str(target)])
                reports[key]=verify(target,spec,width,height)
                if rate:
                    reports[key]["target_video_bit_rate"]=int(rate)
                    reports[key]["rate_control"]="two-pass constrained average bitrate"
                publish[target]=destination
            finally:
                for log in root.glob(passprefix.name+"*"):
                    if log.is_file():
                        log.unlink()
            return target
        ig=make("instagram",sequence(comp),to709,"16000000",deliver/"modeswitch_ig.mp4",
                spec.width,spec.height,sound)
        make("master",sequence(comp),to709,None,deliver/"modeswitch_master.mp4",spec.width,spec.height,sound)
        make("clean",sequence(raw),to709,None,deliver/"modeswitch_clean.mp4",spec.width,spec.height,sound)
        stress_filter=(f"scale={spec.stress_width}:{spec.stress_height}:in_color_matrix=bt709:"
                       "out_color_matrix=bt709:in_range=tv:out_range=tv:flags=lanczos,setsar=1")
        make("stress",["-i",str(ig)],stress_filter,"2500000",qa/"modeswitch_stress.mp4",
             spec.stress_width,spec.stress_height,None)
        audio_hashes={}
        for staged in publish:
            digest=subprocess.check_output(["ffmpeg","-v","error","-i",str(staged),"-map","0:a:0",
                "-c:a","copy","-f","hash","-hash","sha256","-"],text=True).strip()
            audio_hashes[staged.name]=digest
        if len(set(audio_hashes.values())) != 1:
            raise ValueError("Release and stress AAC payloads differ")
        reports["audio_payload_sha256"]=audio_hashes
        reports["source_transfer"]="full-range sRGB PNG to limited-range BT.709, yuv420p"
        reports["ffmpeg"]=subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]
        report=stage/"film-qa-encodes.json"
        report.write_text(json.dumps(reports,indent=2)+"\n",encoding="utf-8")
        for staged,destination in publish.items():
            os.replace(staged,destination)
        os.replace(report,board/report.name)
    return reports


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--preset",default="medium")
    parser.add_argument("--threads",type=int,default=4)
    args=parser.parse_args()
    if args.threads<1:
        parser.error("--threads must be positive")
    result=encode(args.root,preset=args.preset,threads=args.threads)
    for name in ("instagram","master","clean","stress"):
        print(f"{name}: {result[name]['video']['nb_read_frames']} frames, {result[name]['video']['bit_rate']} bit/s")
