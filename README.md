<div align="center">

# M O D E &nbsp; S W I T C H

### *Procedural 2026 Formula 1 Technical Short Film — Built 100% in Code*

**Physics Simulation · Parametric 3D CAD · Cycles OptiX · 16-Bit Telemetry HUD · Procedural Stereo Audio · Automated QA**

<p>
  <img src="https://img.shields.io/badge/Blender-5.2_LTS-14171A?style=flat-square&logo=blender&logoColor=FF8A1F" alt="Blender 5.2 LTS" />
  <img src="https://img.shields.io/badge/Python-3.13-14171A?style=flat-square&logo=python&logoColor=8FD0FF" alt="Python 3.13" />
  <img src="https://img.shields.io/badge/Geometry-4.08M_Polygons-14171A?style=flat-square&labelColor=22272E&color=FF8A1F" alt="4.08M Polygons" />
  <img src="https://img.shields.io/badge/External_Assets-0-14171A?style=flat-square&labelColor=22272E&color=8FD0FF" alt="Zero External Assets" />
  <img src="https://img.shields.io/badge/Loop_Seam-0.049%2F255_MAE-14171A?style=flat-square&labelColor=22272E&color=2EA043" alt="Loop Seam MAE" />
  <img src="https://img.shields.io/badge/Audio--14.0_LUFS_Stereo-14171A?style=flat-square&labelColor=22272E&color=E8F6FF" alt="-14.0 LUFS Stereo" />
</p>

<br />

<table>
  <tr>
    <td width="38%" align="center" valign="middle">
      <img src="deliver/modeswitch_cover.png" alt="MODE SWITCH — Portrait Cover Key Art" width="100%" />
    </td>
    <td width="62%" valign="middle" align="left">
      <h3>What if an entire motorsport broadcast sequence were generated from first principles?</h3>
      <p>
        <strong>MODE SWITCH</strong> is a seamless <strong>12.8-second vertical short film</strong> (<code>1080 × 1920</code>, 30 fps, 384 frames) visualizing a generic <strong>2026 grand-prix car</strong> attacking a fictional <code>1,150 m</code> straight, braking zone, left-hand hairpin, and hybrid exit.
      </p>
      <p>
        <strong>Nothing is imported and nothing is eyeballed.</strong> Every body loft, drilled carbon brake rotor, helical axle thread, procedural twill weave, camera lens fit, telemetry pixel, and V6 exhaust harmonic is computed deterministically from Python and driven by a coupled 2026 FIA regulations physics solver.
      </p>
      <table>
        <tr>
          <td align="center"><strong>4,078,245</strong><br /><sub>Procedural Polygons</sub></td>
          <td align="center"><strong>90 / 397</strong><br /><sub>Assemblies / Meshes</sub></td>
          <td align="center"><strong>0</strong><br /><sub>Imported Assets</sub></td>
        </tr>
        <tr>
          <td align="center"><strong>3.32 × 10⁻¹³</strong><br /><sub>Physics Residual</sub></td>
          <td align="center"><strong>0.0054 px</strong><br /><sub>Loop Seam Error</sub></td>
          <td align="center"><strong>4.21 hrs</strong><br /><sub>RTX 3060 Render</sub></td>
        </tr>
      </table>
      <p>
        <sub>
          <strong>Quick links:</strong>
          <a href="#video-render-demo">Video Demo</a> ·
          <a href="#the-film-in-128-seconds">Shot Breakdown</a> ·
          <a href="#zero-imported-assets-408m-polygons-of-pure-math">Procedural CAD</a> ·
          <a href="#one-shader-graph-three-visual-realities">Lookdev & Shaders</a> ·
          <a href="#physics-first-not-keyframed-eyeballing">2026 Physics</a> ·
          <a href="#native-16-bit-hud-and-synthesized-stereo-audio">HUD & Audio</a> ·
          <a href="#verified-production-gates">QA Gates</a> ·
          <a href="#reproducing-the-production">Reproduce</a>
        </sub>
      </p>
    </td>
  </tr>
</table>

</div>

---

## Video Render Demo

<table>
  <tr>
    <td width="38%" align="center" valign="middle">
      <a href="https://github.com/filan214/f1-2026-procedural-film/releases/download/v1.0/modeswitch_master.mp4" title="Watch / Download Full 1080×1920 30fps Master with Stereo Audio">
        <img src="board/modeswitch_demo.gif" alt="MODE SWITCH — 12.8s seamless looping Cycles render preview (15 fps)" width="100%" />
      </a>
      <br />
      <sub><strong>Live 12.8 s Seamless Loop Preview</strong> (<code>288 × 512</code>, 15 fps)<br />Click preview to download full <code>1080 × 1920</code> 30 fps master with stereo audio</sub>
    </td>
    <td width="62%" valign="middle">
      <h3>Full-Resolution Video Renders (With 48 kHz Stereo Audio)</h3>
      <p>
        GitHub README previews cannot play audio inline — click any master cut below to watch or download the full <strong><code>1080 × 1920</code> · 30 fps · BT.709 H.264</strong> renders with procedural stereo sound (<code>−14.0 LUFS</code>):
      </p>
      <table>
        <thead>
          <tr>
            <th>Cut</th>
            <th>Spec</th>
            <th>Watch / Download</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Archival Master</strong></td>
            <td><code>1080×1920</code> · 30 fps · CRF 15 · HUD + Audio (<code>11.4 MB</code>)</td>
            <td><a href="https://github.com/filan214/f1-2026-procedural-film/releases/download/v1.0/modeswitch_master.mp4">Direct MP4</a> · <a href="deliver/modeswitch_master.mp4">Repo</a></td>
          </tr>
          <tr>
            <td><strong>Social / Reels</strong></td>
            <td><code>1080×1920</code> · 30 fps · 2-Pass 16 Mb/s · HUD + Audio (<code>26.0 MB</code>)</td>
            <td><a href="https://github.com/filan214/f1-2026-procedural-film/releases/download/v1.0/modeswitch_ig.mp4">Direct MP4</a> · <a href="deliver/modeswitch_ig.mp4">Repo</a></td>
          </tr>
          <tr>
            <td><strong>Clean Cut</strong></td>
            <td><code>1080×1920</code> · 30 fps · CRF 15 · Textless + Audio (<code>11.3 MB</code>)</td>
            <td><a href="https://github.com/filan214/f1-2026-procedural-film/releases/download/v1.0/modeswitch_clean.mp4">Direct MP4</a> · <a href="deliver/modeswitch_clean.mp4">Repo</a></td>
          </tr>
          <tr>
            <td><strong>Timing Review</strong></td>
            <td><code>432×768</code> · 5 fps · 64 Checkpoint Frames + Audio (<code>1.3 MB</code>)</td>
            <td><a href="board/modeswitch_motion_review.mp4">Repo MP4</a></td>
          </tr>
        </tbody>
      </table>
      <p>
        <sub>Every video stream is verified by <code>ffprobe</code> &amp; <code>scripts/film_qa.py</code> for exact <code>384</code>-frame / <code>12.800000 s</code> duration, identical SHA-256 AAC audio payload, and <code>0</code> WCAG flash violations.</sub>
      </p>
    </td>
  </tr>
</table>

<p align="center">
  <img src="board/extremes.png" alt="MODE SWITCH — Seven key production checkpoints across the 12.8-second seamless loop" width="100%" /><br />
  <sub><strong>Production Arc</strong> — Seven checkpoint frames spanning high-speed straight, active-aero flap snap, laser dissection, hairpin apex, rear-axle hybrid deployment, Straight Mode switch, and clean loop return.</sub>
</p>

---

## The Film in 12.8 Seconds

Compressed at a constant clock ratio of **`k = 1.42155197`** (`18.196` simulated seconds played in `12.8` film seconds), the film unfolds across **9 choreographed shots** on a closed `2,300 m` half-turn-symmetric oval:

* **Act I · Straight & Superclipping (`0.00–1.57 s`)** — Opens at `308.8 km/h` in 8th gear under the FIA high-speed ERS deployment taper (`+256.1 kW`). At frame `24` (`319.1 km/h`), the driver stays flat on the throttle while the MGU-K flips into **full-throttle superclipping (`−330.0 kW`)**, harvesting energy directly off the crankshaft as the car transitions into the cool-blue Energy Field pass.
* **Act II · Corner Mode & Laser Dissection (`1.60–3.97 s`)** — At frame `48` (`302.7 km/h`), peak `−3.37 g` braking hits alongside the **Corner Mode** command: front flaps snap from `4° → 22°` and rear flaps follow one frame later (`7° → 31°`), completing in `0.332 s` simulated time. At frame `60`, the four exterior carbon shells lift `62 mm` while a glowing laser cut plane sweeps nose-to-tail, revealing 9 tracked internal powertrain and chassis assemblies.
* **Act III · Hairpin Apex & Rear-Axle Surge (`4.00–8.37 s`)** — Through the left-hand apex (`126.0 km/h`, `+2.57 g` peak lateral load, `+3.1°` road steer / `43.4°` steering wheel), electrical output coasts cleanly to `0.0 kW`. On corner exit (`f180–251`), the car shifts into a low rear-three-quarter chase as hot amber deployment surges strictly through the **rear driveline** (`+140.8 kW` at `f210`), with front-axle field energy locked at exactly `0.0`.
* **Act IV · Straight Mode & Seamless Return (`8.40–12.77 s`)** — At `236.9 km/h` (`f252`), both wings snap flat back into **Straight Mode**. The camera pulls back overhead as the energy-store gauge settles and deployment eases with rising speed, closing with `48` completely HUD-free frames (`f336–383`) that loop invisibly back into frame `0`.

<details>
<summary><strong>View complete 9-shot timeline & telemetry table</strong></summary>
<br />

| Shot | Frames | Time | Camera | Visual Pass | Key Physical State & HUD |
|---:|---:|---:|---|---|---|
| 1 | `0–23` | `0.00–0.77 s` | `Plan · hook` (Ortho) | Solid | `308.8 → 319.1 km/h`, 8th gear, FIA speed cap active (`+256.1 kW`), oval inset map |
| 2 | `24–47` | `0.80–1.57 s` | `Plan · superclip` (Ortho) | Solid → Energy Field | Full-throttle **superclipping** (`−330.0 kW`), signed ERS-K trace & harvest/deploy legend |
| 3 | `48–59` | `1.60–1.97 s` | `Front · actuation` (Persp) | Solid | First brake bite & **Corner Mode** flap snap (`4°→22°` front, `7°→31°` rear), hinge angle gauges |
| 4 | `60–119` | `2.00–3.97 s` | `Front · section track` (Persp) | Laser Section | `62 mm` shell lift + nose-to-tail cut plane, 9 collision-free tracked internal part callouts |
| 5 | `120–179` | `4.00–5.97 s` | `Plan · apex` (Ortho) | Energy Field | Hairpin minimum `126.0 km/h`, peak steering (`+3.1°` road / `43.4°` wheel), electrical coast (`0 kW`) |
| 6 | `180–251` | `6.00–8.37 s` | `Rear · power` (Persp) | Energy Field | Rear-axle-only hybrid exit push (`+140.8 kW` at `f210`), animated power-flow chevrons |
| 7 | `252–275` | `8.40–9.17 s` | `Rear · actuation` (Persp) | Solid | **Straight Mode** switch (`236.9 km/h`), coupled 2-element rear flap flattens in 7 frames |
| 8 | `276–335` | `9.20–11.17 s` | `Plan · exit` (Ortho) | Energy Field → Solid | Overhead pullback, usable `4 MJ` energy-store gauge (`ES` trace), speed-tapered assist |
| 9 | `336–383` | `11.20–12.77 s` | `Plan · clean` (Ortho) | Solid (Clean) | `48` unobstructed frames (`0/255` diff vs raw plate) closing seamlessly into frame `0` |

</details>

---

## Zero Imported Assets: 4.08M Polygons of Pure Math

Every nut, cooling fin, aero slot, and casting inside [Mode Switch.blend (Release v1.0)](https://github.com/filan214/f1-2026-procedural-film/releases/tag/v1.0) is synthesized directly in NumPy and Blender Python — verified by [scripts/asset_audit.py](scripts/asset_audit.py) to contain **`0` linked libraries, `0` external images, `0` image-texture nodes, and `0` 3D text objects**.

<table>
  <tr>
    <td width="44%" align="center" valign="top">
      <img src="board/hook-detail.png" alt="1:1 Hero Detail Crops — Front wing twill carbon, titanium halo, sidepod louvres, wet floor" width="100%" /><br />
      <sub><strong>1:1 Hero Surface Crops (F000)</strong> — Procedural 2×2 twill carbon, forged titanium halo, sidepod cooling louvres, and wet asphalt sheen (<code>board/hook-detail.png</code>)</sub>
    </td>
    <td width="56%" align="center" valign="top">
      <img src="board/extremes-crops.png" alt="1:1 Checkpoint Details — Wing slots, laser-sectioned V6/fuel cell, apex rear axle, driveline energy field" width="100%" /><br />
      <sub><strong>1:1 Checkpoint Crops</strong> — Slotted front/rear active aero, laser-sectioned internals, apex suspension geometry, and glowing rear hybrid driveline (<code>board/extremes-crops.png</code>)</sub>
    </td>
  </tr>
</table>

* **Parametric Aero & Bodywork ([scripts/body.py](scripts/body.py))** — Shape-preserving **PCHIP cubic Hermite** station lofts, Catmull-Rom sweeps, and cosine-spaced cambered airfoils construct the stepped underfloor, plank, diffuser strakes, survival cell, swept undercut sidepods with 7 hot-air louvres per side, titanium halo, cockpit, driver & wraparound visor, and 3-element active front & rear wings with separate exposed trailing carbon plies.
* **Custom Surface-Nets SDF Castings ([scripts/mechanics_geometry.py](scripts/mechanics_geometry.py), [scripts/mechanics.py](scripts/mechanics.py))** — A custom NumPy dual-contouring **Surface Nets** mesher with 2-step **Newton SDF projection** generates organic structural castings: the 90° V6 bored aluminium crankcase, twin cam covers, ribbed structural gearbox housing, 6-piston bridge calipers, forged uprights, and contoured fuel bladder.
* **Micro-Mechanical Detail** — Dedicated procedural generators synthesize an 8-speed constant-mesh gear stack with involute-modulated teeth, 8-plate carbon clutch in an open titanium basket, 3-throw crankshaft, 6 individually bent exhaust primaries, turbo volutes with an 11-blade curved impeller, brazed folded-fin radiators, **axially drilled carbon brake rotors** (`66 × 3` through-holes + `62` swept internal cooling vanes per disc), 10-spoke forged magnesium rims, and helical centre-lock axle threads.
* **90 Registered Engineering Assemblies** — Every part (`B01–B46` + `11` assemblies × `4` wheel corners) carries structured metadata (`grp`, `lift`, `onpath`, `pathpos`, `seed`) documented in [board/CAR.md](board/CAR.md) and [board/parts.json](board/parts.json).

---

## One Shader Graph, Three Visual Realities

All `17` procedural car materials route through a single shared **`ModeSwitch`** shader node group ([scripts/materials.py](scripts/materials.py)), enabling frame-accurate switching between three technical visualization modes without duplicating geometry or lighting rigs:

<p align="center">
  <img src="board/lookdev.png" alt="18-View Look Development Matrix — Straight vs Corner Mode across Solid, Laser Section, and Energy Field passes" width="100%" /><br />
  <sub><strong>18-View Look Development Matrix</strong> — Straight Mode (F040) vs. Corner Mode (F204) × Plan / Front / Rear × Solid / Laser Section / Energy Field (<code>board/lookdev.png</code>)</sub>
</p>

<p align="center">
  <img src="board/lookdev-crops.png" alt="1:1 Lookdev Detail Crops — Wing slots, cockpit halo, laser section cuts, and cool/warm rear energy paths" width="100%" /><br />
  <sub><strong>1:1 Shader & Pass Details</strong> — Notice the clean white laser intersection contour, heat-tinted Inconel exhaust, and signed blue (harvest) vs. amber (deploy) rear-driveline energy flow (<code>board/lookdev-crops.png</code>)</sub>
</p>

1. **Pass 0 · Solid Reality** — Metres-space procedural **bias-cut 2×2 twill carbon weave** with micro-bump and clearcoat, noise-banded heat-tinted exhaust alloys, and physically scaled **Planck 650 nm blackbody radiance** on the front carbon brake discs driven directly by simulated `brake_temp_c` (`458–771 °C`).
2. **Pass 1 · Laser Dissection** — A car-space Y cutting plane (`+3.0 m → −3.0 m`) pairs with a `62 mm` breathing shell lift (`f60–119`), clipping geometry forward of the sweep with a glowing `±9 mm` white intersection contour and scripted render-visibility culling.
3. **Pass 2 · Signed Hybrid Energy Field** — Exterior carbon panels ghost to `52–90%` transparency, illuminating only the physical rear conversion chain (`Energy Store → Inverter → HV Leads → MGU-K → Reduction Gears → Crankshaft → Clutch → 8-Speed Gearbox → Differential → Half-Shafts → Rear Hubs/Rims/Tyre Shoulder Bands`). Color interpolates across [sim/palette.json](sim/palette.json) (`#E8F6FF` harvest ↔ `#FFF1DC` deploy) with up to a **4-frame directional propagation lag** so viewers literally read energy direction in motion.

---

## Physics First, Not Keyframed Eyeballing

The entire animation — chassis pitch/roll/heave, Ackermann front steering, four independent wheel spins, wing flap strokes, brake rotor glow, HUD traces, and engine RPM harmonics — is driven by a single deterministic frame table generated by [sim/cycle.py](sim/cycle.py).

<p align="center">
  <img src="board/sim-contact.png" alt="64-Sample Physics Simulation Timing Sheet showing speed, signed MGU-K DC power, and energy store level" width="100%" /><br />
  <sub><strong>64-Sample Physics Timing Board</strong> — Every 6th frame across the 384-frame loop plotting road speed, signed MGU-K DC power, and battery state of charge (<code>board/sim-contact.png</code>)</sub>
</p>

* **10-Variable Nonlinear Shooting Solver** — Integrates kinetic-energy balance `d(v²)/ds = 2aₓ` across **`4,608` distance-domain cells**, optimizing 5 segment lengths, entry speed, peak curvature, deployment scale, brake pressure, and clock ratio `k` via `scipy.optimize.least_squares` to hit exact narrative frame markers (`f24`, `f48`, `f150`, `f252`, `f384`) while closing speed, `180°` heading, and net DC battery energy (`−3.94 × 10⁻¹⁵ MJ`) to **`3.32 × 10⁻¹³`** max scaled residual.
* **2026 FIA Technical Ruleset ([board/sim-physics.md](board/sim-physics.md))** — Models active aero (`CdA` `0.82 ↔ 1.31 m²`, `ClA` `3.00 ↔ 4.75 m²`), the `400 kW` V6 ICE plateau, FIA Section C Issue 21 (`C5.2.7–C5.2.11`) ordinary non-Overtake ERS-K ceiling (`min(350, 1800 − 5v, 6900 − 20v)` kW), `500 N·m` MGU-K torque cap, load-sensitive isotropic tyre grip (`μ = 1.83 · (Fz / mg)⁻⁰·⁰⁸⁵`, peaking at `92.3%` utilization), longitudinal load transfer, and periodic front rotor thermal balance.
* **Mathematical Loop Symmetry ([scripts/tunnel.py](scripts/tunnel.py))** — Four independently fitted loaded rolling radii (`±0.6 mm` per axle) close **exact integer wheel turns** (`537` left / `539` right) across the `1,150 m` sector. Meanwhile, the wet asphalt floor folds world coordinates via a **planar double-angle mapping** `(x² − y²)/r, 2xy/r` around the half-oval centre so every puddle reflection and asphalt micro-pore wraps seamlessly across the `180°` seam alongside `109` seeded overhead luminaire pairs (`10.550 m` spacing).

---

## Native 16-Bit HUD and Synthesized Stereo Audio

<table>
  <tr>
    <td width="48%" align="center" valign="top">
      <img src="board/compression-safe-bands.png" alt="720p Social Compression Stress Test & Reels Safe-Band Audit across 6 key frames" width="100%" /><br />
      <sub><strong>HUD & Compression Stress Audit</strong> — Decoded <code>720 × 1280 @ 2.5 Mb/s</code> stress frames verifying Reels safe bands (cyan/amber) and legibility (green) across all 6 regimes (<code>board/compression-safe-bands.png</code>)</sub>
    </td>
    <td width="52%" valign="top">
      <h3>Lossless-Plate 16-Bit Telemetry (<code>scripts/hud.py</code>)</h3>
      <ul>
        <li><strong>Zero Plate Degradation</strong>: Renders <code>2×</code> supersampled Lanczos typography (<code>JetBrains Mono</code> + <code>Barlow Condensed</code>) onto 16-bit Cycles PNGs while leaving untouched background pixels at full 16-bit precision.</li>
        <li><strong>Adaptive Contrast & 3D Tracking</strong>: Automatically flips ink polarity against local plate luminance and anchors laser-section callouts to exact 3D-to-2D projected mesh vertices with automatic lane/overlap collision avoidance.</li>
        <li><strong>Platform-Ready Framing</strong>: Enforces Instagram Reels safe rectangles (<code>0</code> violations across all 384 frames) and passes a harsh <code>720p / 2.5 Mb/s</code> stress encode with <strong>1,425/1,425</strong> labels and <strong>192/192</strong> traces readable.</li>
      </ul>
      <h3>Phase-Exact Procedural Audio (<code>scripts/sound.py</code>)</h3>
      <ul>
        <li><strong>Synthesized from Scratch</strong>: Pure NumPy <code>48 kHz / 24-bit</code> stereo synthesis computed over two continuous periods (retaining the second period for click-free circular loop closure).</li>
        <li><strong>Three Independent Stems</strong>:
          <code>machine.wav</code> (coherent 3-firing-per-rev V6 exhaust stack, shift torque cuts & throttle blips, turbo whine, crank-order MGU-K harvest/deploy switching tones),
          <code>mechanics.wav</code> (tunnel strip pulses, lateral tyre scrub, brake bite, front/rear flap actuator latches), and
          <code>data.wav</code> (frame-locked telemetry & scan readout pulses synced to <a href="deliver/cues.csv">cues.csv</a>).
        </li>
        <li><strong>Broadcast Mastering</strong>: Two-pass linear EBU R128 normalization to <strong>−14.0 LUFS / −1.5 dBTP</strong> (mono-compatible below 200 Hz with side energy at <code>−141.8 dB</code>).</li>
      </ul>
    </td>
  </tr>
</table>

---

## Verified Production Gates

Rather than relying on visual guesswork, the pipeline runs independent mathematical, projection, optical-flow, loudness, and decoded-video QA gates ([scripts/scene_gates.py](scripts/scene_gates.py), [scripts/film_qa.py](scripts/film_qa.py), [scripts/production_report.py](scripts/production_report.py)):

| Gate | Verified Result | Audit Report |
|---|---|---|
| **Physics & FIA Envelope** | `0` FIA cap/power/mode violations · `0.959388 MJ` recovered = `0.959388 MJ` deployed | [sim/physics.json](sim/physics.json) |
| **Rear-Only Power Path** | Max absolute front-axle field value `0.0` across all 385 evaluated frames | [board/scene-gates.json](board/scene-gates.json) |
| **Camera & Loop Seam** | Max within-shot car edge step `1.896 px` · Max virtual-to-start landmark error `0.0054 px` · Mean RGB MAE `0.049 / 255` | [board/film-qa-seam.json](board/film-qa-seam.json) |
| **Optical-Flow Closure** | `302` forward/backward-consistent car features · Max endpoint displacement `0.0382 px` | [board/film-qa-seam.json](board/film-qa-seam.json) |
| **Flash Safety (WCAG 2.3.1)** | Peak `0` opposing general flash pairs/s across all 384 circular 1-second windows | [board/film-qa-flash.json](board/film-qa-flash.json) |
| **720p Stress & Safe Bands** | `1,425 / 1,425` labels (`100.0%` min edge retention) · `192 / 192` traces (`101.6%` contrast) · `0` safe-band crossings | [board/compression-qa.json](board/compression-qa.json) |
| **Audio Mastering & Stems** | Stereo `−14.0 LUFS`, `−1.5 dBTP` · Mono `−17.1 LUFS`, `−2.2 dBTP` · Stem sum error `3.58 × 10⁻⁷` | [board/sound-audit.json](board/sound-audit.json) |
| **Asset Provenance** | `90` assemblies, `397` meshes, `4,069,628` verts, `4,078,245` polys · `0` external libs/images/textures | [board/asset-audit.json](board/asset-audit.json) |
| **GPU Render Budget** | `4.208 h` delivered raw sequence + seam check + five 4K stills on RTX 3060 Laptop GPU (`4.627 h` incl. lookdev) | [board/REPORT.md](board/REPORT.md) |

<details>
<summary><strong>Expand full 64-frame final encoded contact sheet (<code>board/final-contact.png</code>)</strong></summary>
<br />
<p align="center">
  <img src="board/final-contact.png" alt="MODE SWITCH — Complete 64-frame encoded contact sheet" width="100%" />
</p>
</details>

---

## System Pipeline & Deliverables

```mermaid
flowchart LR
    A["1. Physics Solver<br/>sim/cycle.py"] --> B["2. Procedural Car Build<br/>body.py + mechanics.py + asset.py"]
    B --> C["3. Replay Bake & Tunnel<br/>build_replay.py + animation.py"]
    C --> D["4. Cycles OptiX Render<br/>render.py + track.py"]
    D --> E["5. 16-Bit HUD & Audio<br/>hud.py + sound.py"]
    E --> F["6. Mastering & QA Gates<br/>finish.py + film_qa.py + scene_gates.py"]
```

### Delivered Outputs

| Deliverable | Specification |
|---|---|
| [deliver/modeswitch_ig.mp4](deliver/modeswitch_ig.mp4) | Social release — `1080 × 1920`, 30 fps, H.264 High (2-pass `15.91 Mb/s`), BT.709 limited, 320 kbps AAC (`25.99 MB`) |
| [deliver/modeswitch_master.mp4](deliver/modeswitch_master.mp4) | Archival master — `1080 × 1920`, 30 fps, H.264 High (`CRF 15`, `6.80 Mb/s`), BT.709, 320 kbps AAC (`11.40 MB`) |
| [deliver/modeswitch_clean.mp4](deliver/modeswitch_clean.mp4) | Clean textless cut — `1080 × 1920`, 30 fps, H.264 High (`CRF 15`, `6.73 Mb/s`), zero HUD overlay (`11.30 MB`) |
| [Mode Switch.blend (Release v1.0)](https://github.com/filan214/f1-2026-procedural-film/releases/tag/v1.0) | Standalone Blender 5.2 scene (`114.9 MB` — procedural car, animated rigs, wet tunnel, 9 cameras, unified shader graph) |
| [deliver/stills/](deliver/stills/) & [deliver/modeswitch_cover.png](deliver/modeswitch_cover.png) | Five `2160 × 3840` 4K Cycles hero stills (`01_hook`–`05_clean`) + `1080 × 1920` grid-safe portrait cover |
| [deliver/audio/](deliver/audio/), [deliver/cues.csv](deliver/cues.csv), [sim/cycle.csv](sim/cycle.csv) | `48 kHz / 24-bit` WAV mix + 3 stems (`machine`, `mechanics`, `data`), 36-event cue sheet, and 384-row telemetry CSV |

### Deep-Dive Documentation
* [board/REPORT.md](board/REPORT.md) — Complete production report, measured gates, telemetry readbacks, and parameter ledger
* [board/CAR.md](board/CAR.md) — 2026 FIA regulations register & full 90-part engineering/motion specification
* [board/sim-physics.md](board/sim-physics.md) — Distance-domain solver methodology, hybrid power balance, and loop mechanics
* [board/PREFLIGHT.md](board/PREFLIGHT.md) — Hardware environment, Cycles OptiX timings, and 200k-polygon proxy benchmarks

---

## Reproducing the Production

<details>
<summary><strong>Repository map & complete script reference (28 modules)</strong></summary>
<br />

```text
F1 CAR/
├── sim/        # Physics solver (cycle.py), geometry spec (dimensions.json), ERS palette & exported CSV/NPZ/JSON
├── scripts/    # Procedural CAD, shaders, animation, tunnel, GPU rendering, HUD, audio, encoding & QA
├── board/      # Engineering docs (CAR.md, sim-physics.md, REPORT.md), audit JSONs, contact sheets & crops
├── deliver/    # Final MP4 masters, standalone .blend scene, 4K stills, cover art, 24-bit WAV mix/stems & cues
├── fonts/      # Barlow Condensed Regular + SIL Open Font License (OFL)
└── renders/    # Intermediate 16-bit raw/composited sequences, lookdev/contact/extreme checkpoints & scene cache
```

| Source | Role |
|---|---|
| `sim/cycle.py`, `sim/physics.json`, `board/sim-physics.md` | Integrate distance-domain forces, solve time & energy boundary conditions, record constants, residuals, and frame outputs. |
| `sim/dimensions.json`, `board/CAR.md`, `board/parts.json` | FIA regulation citations, assumed packaging dimensions, real component names, `90` assembly IDs, and lift/power-path metadata. |
| `scripts/body.py` | Section-lofted bodywork, survival cell, cockpit, driver & helmet, halo, slotted wing profiles, and three hinge assemblies. |
| `scripts/mechanics_geometry.py`, `scripts/mechanics.py` | Surface-net extraction & Newton SDF projection, castings, helical thread geometry, axially drilled rotors, wheels, suspension, and powertrain. |
| `scripts/asset.py`, `scripts/build_car.py` | Assemble meshes, register object metadata, refine curved hero surfaces, and cache geometry in `renders/cache/car.blend`. |
| `scripts/film_state.py`, `scripts/animation.py` | Sample the frame table periodically, unwrap travel and wheel spin, bake subframe actions, and auto-fit all 9 cameras. |
| `scripts/materials.py`, `sim/palette.json` | Shared `ModeSwitch` shader node group, procedural `2×2` twill carbon, laser intersection, blackbody brake radiance, and signed ERS power field. |
| `scripts/tunnel.py`, `scripts/build_replay.py` | Place half-turn-symmetric overhead strip pairs along the integrated path, configure wet-floor shading & lighting, and save `deliver/Mode Switch.blend`. |
| `scripts/render.py`, `scripts/track.py` | Serial OptiX GPU renderer with wall-clock JSONL logging; exports timeline and 2D screen projections of all 90 assemblies. |
| `scripts/boards.py`, `scripts/preflight_report.py`, `scripts/sim_sheet.py` | Generate lookdev boards, contact sheets, 1:1 detail crops, preflight measurements, physics timing sheets, and the portrait cover. |
| `scripts/sound.py`, `scripts/hud.py` | Synthesize phase-exact stereo stems & EBU R128 master, export `cues.csv`, composite 16-bit native telemetry, and audit HUD bounds. |
| `scripts/finish.py`, `scripts/film_qa.py` | Encode and `ffprobe`-verify delivery & stress MP4s, check 720p compression readability, screen WCAG flashes, and verify loop continuity. |
| `scripts/scene_gates.py`, `scripts/finish_stills.py` | Audit saved-scene poses, shader graph, and exact rigid convex-hull projections; composite the five 4K stills and build the cover. |
| `scripts/production_report.py`, `scripts/check_table.py`, `scripts/asset_audit.py` | Independently validate CSV/NPZ parity, confirm zero external asset dependencies, and compile `board/REPORT.md`. |
| `scripts/motion_review.py`, `scripts/queue.ps1`, `scripts/time_estimate.py` | Generate the 5 fps 64-frame timing review (`board/modeswitch_motion_review.mp4`), manage locked serial render phases, and project full-sequence render time. |

</details>

<details>
<summary><strong>Step-by-step PowerShell reproduction commands (Windows · Blender 5.2 LTS + OptiX)</strong></summary>
<br />

#### Prerequisites
* **Blender `5.2` LTS** with an OptiX-capable NVIDIA GPU (benchmarked on RTX 3060 Laptop GPU, 6 GiB VRAM).
* **Python `3.13`** (isolated `.venv` with pinned packages) + **FFmpeg `8.1+`** on `PATH`.
* **MCP for Blender** (`blender-mcp` server + add-on) for scripted MCP preflight and car assembly.
* **Fonts**: `BarlowCondensed-Regular.ttf` (included in `fonts/` under SIL OFL) and `JetBrainsMono-Regular.ttf` (placed in `fonts/` or auto-discovered from a local JetBrains IDE installation).

#### 1. Preflight & Benchmark
```powershell
$blenderExe = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$mcpPython  = '<path-to-blender-mcp-env>/Scripts/python.exe'

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy==2.5.5 scipy==1.18.1 opencv-python==5.1.0.95 pillow==13.0.0
New-Item -ItemType Directory -Force -Path board,scripts,sim,fonts,renders/preflight,deliver | Out-Null

# Optional: fetch Barlow Condensed Regular & license if not already in fonts/
curl.exe --fail --location https://raw.githubusercontent.com/google/fonts/main/ofl/barlowcondensed/BarlowCondensed-Regular.ttf --output fonts/BarlowCondensed-Regular.ttf
curl.exe --fail --location https://raw.githubusercontent.com/google/fonts/main/ofl/barlowcondensed/OFL.txt --output fonts/BarlowCondensed-OFL.txt

# Launch dedicated Blender MCP session & run the 200k-polygon Cycles benchmark
Start-Process -FilePath $blenderExe -WorkingDirectory (Get-Location).Path `
  -ArgumentList '--factory-startup --python-exit-code 1 --python scripts/start_mcp.py' -WindowStyle Hidden
# Once board/mcp-session.json records the new process:
.\.venv\Scripts\python.exe scripts/mcp_scene.py scripts/preflight_scene.py --server-python $mcpPython
& $blenderExe -b renders/preflight/benchmark.blend --python-exit-code 1 --python scripts/benchmark.py
.\.venv\Scripts\python.exe scripts/preflight_report.py
```

#### 2. Full End-to-End Film Build
With the dedicated Blender MCP session open on `renders/preflight/benchmark.blend` (wait for `"complete": true` in `board/build-status.json` after `build_car.py`):

```powershell
$projectPython = '.\.venv\Scripts\python.exe'

# Physics solve, verification & timing board
& $projectPython sim/cycle.py
& $projectPython scripts/check_table.py
& $projectPython scripts/sim_sheet.py

# Procedural car assembly, scene bake & provenance check
& $projectPython scripts/mcp_scene.py scripts/build_car.py --server-python $mcpPython
& $blenderExe -b renders/cache/car.blend --python-exit-code 1 --python scripts/build_replay.py
& $blenderExe -b 'deliver/Mode Switch.blend' --python-exit-code 1 --python scripts/asset_audit.py

# Tracking, lookdev, exact convex-hull boxes & HUD layout pre-pass
& $blenderExe -b 'deliver/Mode Switch.blend' --python-exit-code 1 --python scripts/render.py -- --track --track2d --stage lookdev
& $projectPython scripts/scene_gates.py --write-exact-boxes
& $projectPython scripts/hud.py --layout-only

# Checkpoint renders & inspection boards
& $blenderExe -b 'deliver/Mode Switch.blend' --python-exit-code 1 --python scripts/render.py -- --stage contact
& $projectPython scripts/boards.py --lookdev --contact
& $blenderExe -b 'deliver/Mode Switch.blend' --python-exit-code 1 --python scripts/render.py -- --stage extremes
& $projectPython scripts/boards.py --extremes

# Full production sequence (frames 0..384) & five 4K stills
& $blenderExe -b 'deliver/Mode Switch.blend' --python-exit-code 1 --python scripts/render.py -- --stage production
& $blenderExe -b 'deliver/Mode Switch.blend' --python-exit-code 1 --python scripts/render.py -- --stage stills

# Procedural audio, 16-bit HUD compositing, 4K stills + cover, encoding, QA & report
& $projectPython scripts/sound.py
& $projectPython scripts/hud.py
& $projectPython scripts/finish_stills.py
& $projectPython scripts/finish.py --preset medium --threads 4
& $projectPython scripts/film_qa.py
& $projectPython scripts/production_report.py
```

*Render stages write atomically and skip finished PNGs newer than `Mode Switch.blend` (pass `--force` to rebuild). Use `scripts/queue.ps1 -Phase <checkpoint|extremes|time|film>` for locked serial execution, and run `scripts/motion_review.py` after contact renders + audio to generate the 5 fps timing review.*

</details>

<details>
<summary><strong>Technical conventions, assumptions & authoritative references</strong></summary>
<br />

* **Units**: Metres (`m`), seconds (`s`), kilograms (`kg`), and radians (`rad`) internally unless a column declares another unit.
* **Loop seam (`383 → 0` vs. virtual `384`)**: Frames `0–383` are the 384 encoded samples; virtual frame `384` (`12.8 s`) renders to `renders/check/0384.png` solely for phase verification. Frame `0` uses a half-frame centred shutter (`−0.25`, `0`, `+0.25`) wrapping cleanly through `383.75` while wheel spin stays unwrapped for 4-step Cycles motion blur.
* **ERS & field conventions**: Positive ERS-K DC power = deployment (amber); negative = recovery (blue). A delay of up to `4` frames along the rear powertrain illustrates flow direction; warm/cool rear tyre shoulder bands represent the mechanical side of the hybrid chain, while electrical conductors sit upstream of the MGU-K.
* **Scope & flash criterion**: The car is an unbranded generic engineering illustration grounded in 2026 FIA rules; assumed packaging and circuit inputs are documented in [board/CAR.md](board/CAR.md) and [board/sim-physics.md](board/sim-physics.md). `board/film-qa-flash.json` enforces the film brief's stricter `≥ 25%` **full-frame area** criterion across circular 30-frame windows (distinct from W3C's 10° visual-field angle criterion).
* **References**:
  * [FIA 2026 Technical Regulations — Section C, Issue 21 (19 October 2026)](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf)
  * [FIA 2026 Sporting Regulations — Section B, Issue 09 (1 October 2026)](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_09_-_2026-10-01.pdf)
  * [Pirelli 2026 F1 Tyres](https://press.pirelli.com/pirelli-reveals-2026-f1-tyres-a-fresh-logo-design-and-new-compounds/) · [2026 Tyre Dimensions Overview](https://www.mercedesamgf1.com/news/what-are-the-tyre-options-for-the-2026-british-gp)
  * [MCP for Blender Documentation](https://www.mcp-for-blender.com/docs)
  * [W3C WCAG 2.2 Understanding Success Criterion 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)

</details>
