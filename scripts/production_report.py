"""Summarize the final measured exports, simulation assumptions and render timings."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8-sig"))


def main():
    p=read("sim/physics.json")
    chk=p["checks"]
    g=read("board/scene-gates.json")
    a=read("board/sound-audit.json")
    qa=read("board/film-qa.json")
    compression=read("board/compression-qa.json")
    labels=[label for frame in compression["frames"].values() for label in frame["labels"]]
    traces=[trace for frame in compression["frames"].values() for trace in frame["traces"].values()]
    measured_traces=[trace["contrast_retained"] for trace in traces if trace["contrast_retained"] is not None]
    enc=read("board/film-qa-encodes.json")
    seam=read("board/film-qa-seam.json")
    table=read("board/table-check.json")
    inventory=read("board/asset-audit.json")
    s=g["scene_and_scenario"]
    path=ROOT/"board/render-times.jsonl"
    rows=[json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    current={}
    for row in rows:
        if row["stage"] in ("production","stills"):
            current[row["file"]]=row["seconds"]
    seconds=sum(current.values())
    peak=max(x["all_mesh_vertices"]["overall"]["step"]["max_edge_px"] for x in g["projection"]["within_shots"].values())
    lines=["# MODE SWITCH", "",
           "A 12.8-second vertical replay of an unbranded grand-prix car through a fictional hairpin. The native scene, geometry sources and frame table are local and reproducible.",
           "", "## Delivered files","", "| File | Verified result |","|---|---|"]
    for kind,name in (("instagram","modeswitch_ig.mp4"),("master","modeswitch_master.mp4"),("clean","modeswitch_clean.mp4")):
        v=enc[kind]["video"]
        size=(ROOT/"deliver"/name).stat().st_size/1e6
        lines.append(f"| [ {name} ](../deliver/{name}) | {v['nb_read_frames']} frames, {v['width']} × {v['height']}, {int(v['bit_rate'])/1e6:.2f} Mb/s video, {size:.2f} MB total |")
    lines+=["| [Blender scene](../deliver/Mode%20Switch.blend) | Standalone car, animated aero, tunnel, cameras and shader passes |",
            "| [Stills](../deliver/stills/) and [cover](../deliver/modeswitch_cover.png) | Five 2160 × 3840 Cycles frames and one 1080 × 1920 grid-safe cover |",
            "| [Mix and stems](../deliver/audio/), [cue sheet](../deliver/cues.csv), [telemetry](../sim/cycle.csv) | 48 kHz stereo PCM, frame-indexed events and all 384 measurement rows |",
            "","## Measured gates","","| Gate | Result |","|---|---|",
            f"| Time | k = {p['k']:.8f}. The {p['sector_length_m']:.0f} m sector lasts {p['sector_time_s']:.6f} simulated seconds. |",
            f"| ERS and energy | {table['power_range_kw'][0]:.2f} to +{table['power_range_kw'][1]:.2f} kW. Energy recovered {chk['sector_recharge_dc_mj']:.6f} MJ and deployed {chk['sector_deploy_dc_mj']:.6f} MJ. ES excursion {chk['es_window_mj']:.6f} MJ. Ordinary deployment-envelope violations {table['violations']['ordinary_deploy_taper']}. |",
            f"| Events | Brake and Corner command {table['brake_on_frame']}, apex {table['apex_frame']}, Straight command 252. Seven-frame stroke takes {chk['actuator_physical_seconds']:.6f} simulated seconds, rear start delayed one film frame. |",
            f"| Power path | Maximum absolute front-axle field value {s['max_abs_field_front_axle']}. |",
            f"| Camera and seam | Largest within-shot whole-car bounding edge step {peak:.3f} px. Maximum projected virtual-to-start landmark error {seam['virtual_to_zero_max_projection_error_px']:.4f} px. Rendered endpoint mean RGB error {qa['endpoint_image_mae_8bit']:.3f} / 255. |",
            f"| Visible loop features | {seam['virtual_to_zero_observed_image_features']['count']} forward/backward-consistent features, maximum endpoint displacement {seam['virtual_to_zero_observed_image_features']['max_px']:.4f} px. |",
            f"| Tunnel | {round(chk['strip_repeats'])} intervals at {chk['strip_spacing_m']:.6f} m. Spacing / maximum frame advance = {chk['strip_spacing_to_max_frame_travel']:.6f}. |",
            f"| Flash and compression | Peak {qa['general_flash_pairs_per_second']} opposing general flashes per second. Compression / safe band / HUD checks passed = {qa['compression_and_hud']}. [Readbacks and crops](compression-qa.json). |",
            f"| 720p stress encode | {sum(x['passed'] for x in labels)}/{len(labels)} label appearances passed. Lowest edge retention {min(x['measurements']['edge_retention_1px'] for x in labels):.1%}. {sum(x['passed'] for x in traces)}/{len(traces)} plotted trace appearances passed. Lowest measured trace contrast retained {min(measured_traces):.1%}. |",
            f"| Reels safe band | {len(compression['unsafe_text_boxes_all_frames'])} text boxes crossed the reserved zones. The 48 clean frames differed from the raw plates by a maximum of {compression['clean_late_frames']['max_rgb_difference_8bit']:.0f}/255. |",
            f"| Audio | Stereo {a['ebur128_stereo']['lufs']:.1f} LUFS, {a['ebur128_stereo']['true_peak_dbtp']:.1f} dBTP. Mono {a['ebur128_mono']['lufs']:.1f} LUFS, {a['ebur128_mono']['true_peak_dbtp']:.1f} dBTP. |",
            f"| Geometry | {s['registered_part_count']} registered assemblies, {g['model_vertices']:,} vertices, {g['model_polygons']:,} polygons. |",
            f"| Asset provenance | {len(inventory['external_libraries'])} linked libraries, {len(inventory['external_images'])} external images, {len(inventory['image_texture_nodes'])} image-texture nodes and {len(inventory['text_objects'])} text objects in the scene. The procedural build supplies the meshes. |",
            f"| Render time | {seconds/3600:.3f} measured render-hours for the delivered raw sequence, seam check and 4K stills. All logged renders including development and retries total {sum(r['seconds'] for r in rows)/3600:.3f} hours. |",
            "","## Assumptions and verification limits","",
            "The car is an engineering illustration. The season regulations establish limits. Mass on this fictional run, packaging, aerodynamic coefficients, tyre model, gearing, temperatures and circuit geometry are model inputs. The [car register](CAR.md) records the applicable articles and manufacturer references. The [geometry table](../sim/dimensions.json) records each selected dimension.",
            "","The two equivalent tunnel sectors close the view after a half-turn. Projected strips at the chosen seam landmarks can lie outside the camera crop. Their positional continuity is checked from the saved scene; image comparisons cover visible features. Cold and warm field colours represent signed bus power. A lag of up to four frames illustrates the path direction.",
            "","| Simulation parameter or convention | Value |","|---|---|"]
    for key,value in p["physical_assumptions"].items():
        v=json.dumps(value,ensure_ascii=False) if isinstance(value,(dict,list)) else str(value)
        if key.startswith("fia_"):
            continue
        lines.append(f"| {key.replace('_',' ')} | {v.replace('|','/')} |")
    lines+=["","## Telemetry readback","","| Frame | Visible data checked against the frame table |","|---|---|"]
    for frame,values in compression["numeric_readbacks"]["samples"].items():
        lines.append(f"| {frame} | "+", ".join(item["actual_text"] for item in values)+" |")
    lines+=["","The complete projection, audio and encoded-file measurements are in [scene gates](scene-gates.json), [sound audit](sound-audit.json), [seam checks](film-qa-seam.json), [flash checks](film-qa-flash.json) and [stream metadata](film-qa-encodes.json)."]
    (ROOT/"board/REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
