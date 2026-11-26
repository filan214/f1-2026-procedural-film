# MODE SWITCH

A 12.8-second vertical replay of an unbranded grand-prix car through a fictional hairpin. The native scene, geometry sources and frame table are local and reproducible.

## Delivered files

| File | Verified result |
|---|---|
| [ modeswitch_ig.mp4 ](../deliver/modeswitch_ig.mp4) | 384 frames, 1080 × 1920, 15.91 Mb/s video, 25.99 MB total |
| [ modeswitch_master.mp4 ](../deliver/modeswitch_master.mp4) | 384 frames, 1080 × 1920, 6.80 Mb/s video, 11.40 MB total |
| [ modeswitch_clean.mp4 ](../deliver/modeswitch_clean.mp4) | 384 frames, 1080 × 1920, 6.73 Mb/s video, 11.30 MB total |
| [Blender scene](../deliver/Mode%20Switch.blend) | Standalone car, animated aero, tunnel, cameras and shader passes |
| [Stills](../deliver/stills/) and [cover](../deliver/modeswitch_cover.png) | Five 2160 × 3840 Cycles frames and one 1080 × 1920 grid-safe cover |
| [Mix and stems](../deliver/audio/), [cue sheet](../deliver/cues.csv), [telemetry](../sim/cycle.csv) | 48 kHz stereo PCM, frame-indexed events and all 384 measurement rows |

## Measured gates

| Gate | Result |
|---|---|
| Time | k = 1.42155197. The 1150 m sector lasts 18.195865 simulated seconds. |
| ERS and energy | -350.00 to +258.79 kW. Energy recovered 0.959388 MJ and deployed 0.959388 MJ. ES excursion 0.959388 MJ. Ordinary deployment-envelope violations 0. |
| Events | Brake and Corner command 48, apex 150, Straight command 252. Seven-frame stroke takes 0.331695 simulated seconds, rear start delayed one film frame. |
| Power path | Maximum absolute front-axle field value 0.0. |
| Camera and seam | Largest within-shot whole-car bounding edge step 1.896 px. Maximum projected virtual-to-start landmark error 0.0054 px. Rendered endpoint mean RGB error 0.049 / 255. |
| Visible loop features | 302 forward/backward-consistent features, maximum endpoint displacement 0.0382 px. |
| Tunnel | 109 intervals at 10.550459 m. Spacing / maximum frame advance = 2.512299. |
| Flash and compression | Peak 0 opposing general flashes per second. Compression / safe band / HUD checks passed = True. [Readbacks and crops](compression-qa.json). |
| 720p stress encode | 1425/1425 label appearances passed. Lowest edge retention 100.0%. 192/192 plotted trace appearances passed. Lowest measured trace contrast retained 101.6%. |
| Reels safe band | 0 text boxes crossed the reserved zones. The 48 clean frames differed from the raw plates by a maximum of 0/255. |
| Audio | Stereo -14.0 LUFS, -1.5 dBTP. Mono -17.1 LUFS, -2.2 dBTP. |
| Geometry | 90 registered assemblies, 4,069,628 vertices, 4,078,245 polygons. |
| Asset provenance | 0 linked libraries, 0 external images, 0 image-texture nodes and 0 text objects in the scene. The procedural build supplies the meshes. |
| Render time | 4.208 measured render-hours for the delivered raw sequence, seam check and 4K stills. All logged renders including development and retries total 4.627 hours. |

## Assumptions and verification limits

The car is an engineering illustration. The season regulations establish limits. Mass on this fictional run, packaging, aerodynamic coefficients, tyre model, gearing, temperatures and circuit geometry are model inputs. The [car register](CAR.md) records the applicable articles and manufacturer references. The [geometry table](../sim/dimensions.json) records each selected dimension.

The two equivalent tunnel sectors close the view after a half-turn. Projected strips at the chosen seam landmarks can lie outside the camera crop. Their positional continuity is checked from the saved scene; image comparisons cover visible features. Cold and warm field colours represent signed bus power. A lag of up to four frames illustrates the path direction.

| Simulation parameter or convention | Value |
|---|---|
| mass kg | 800.0 |
| gravity mps2 | 9.80665 |
| air density kgpm3 | 1.2 |
| road | flat, dry, still air |
| wheelbase m | 3.4 |
| front track m | 1.56 |
| rear track m | 1.475 |
| cg height m | 0.33 |
| static rear load fraction | 0.55 |
| aero rear fraction | 0.56 |
| reference point | rear axle station bicycle model, used as point-mass speed and lateral force proxy |
| cda straight corner m2 | [0.82, 1.31] |
| cla straight corner m2 | [3.0, 4.75] |
| aero | F=q*A, q=0.5*rho*v^2. Wing blend 43% front and 57% rear. Positive ClA reports downforce area. |
| tyre | mu=1.83*(Fz/(m*g))^(-0.085), Fz=m*g+downforce. Isotropic friction circle. Lateral load split follows instantaneous normal load. Longitudinal load transfer limits the driven rear axle; no front drive. |
| rolling resistance coefficient | 0.012 |
| gears | 8 |
| rpm at shift | 12100 |
| overall gear ratios | [15.066585302247141, 11.756502167662541, 9.520602982401567, 7.958247621186951, 6.836380115116544, 5.991730834484384, 5.242764480173836, 4.359152489133302] |
| gear definition | Gear ratio = engine/rim speed at nominal average rear rolling radius. Mechanical shifts are instantaneous. Rear differential is ideal; shaft rpm uses rear axle centre speed. |
| ice plateau kw | 400.0 |
| ice map | Plateau above 9000 rpm; power proportional to rpm below that. Simultaneous ICE and K requests scale together at rear grip limit. |
| gear efficiency | 0.96 |
| k motor generator efficiency | 0.95 |
| pack each way efficiency | 1.0 |
| electrical | Positive ERS-K DC power propels, negative recharges. No Overtake or special circuit sector. The front axle only has friction brakes. The ideal DC reservoir omits pack-internal losses and auxiliary loads; motor/inverter and gearbox losses are included separately. Absolute MJ is an assumed usable-window offset. |
| steady superclip bus kw | 330.0 |
| es initial mj | 1.8 |
| ordinary ers kw | max(0,min(350,1800-5*v_kph,6900-20*v_kph)) |
| rotor | Front pair only, 2350 J/K effective lumped heat capacity, 90% front friction work enters rotors, ambient 30 C, cooling (53+0.48*v_mps) W/K. Periodic steady-cycle temperature. Remaining brake work/losses go to pads, rear brakes or surroundings. |
| suspension | Axle heave spring rates front 550 kN/m, rear 620 kN/m; roll compliance 0.34 degrees/g; first-order 0.12 s settling in simulation time. Positive suspension travel = compression, heave up, pitch nose up, roll outside/right down. |
| steering | Left turn. Bicycle steer atan(L*kappa) and exact inner/outer Ackermann. Steering wheel 14:1. |
| actuation | Seven film frames per hinge transition, one film-frame delay rear. Corner commanded at f48, Straight at f252. Fixed mounting incidences front 4/22 degrees, rear 7/31. Absolute surface incidence; animate relative to neutral as appropriate. |
| aero transition sim s | 0.3316954595179312 |
| spokes | 10 |
| rolling radii m | {"fl": 0.34017270465219623, "fr": 0.340356289149079, "rl": 0.34014792282248973, "rr": 0.3402540529789924} |
| rolling | Each wheel rolls its own integrated Ackermann path; effective loaded rolling radii chosen within 6 mm of front 340/rear 342 mm and within 0.6 mm per axle to close integer turns. No spin modulo during transform interpolation. |
| lift | Cinematic 62 mm scalar along each shell-part axis, applied f60..119. Independent of physical suspension. |
| scanner | Car-space plane Y=+3 to -3 m, nose to tail, with cubic smoothstep gating. Alpha rises f60..64, then fades f99..119 so the rear body reappears as the cut plane crosses the axle. Inactive plane resets while fully transparent. |
| heading | 0 initially along scene +Y, positive is left (toward -X). Heading is accumulated, reaching pi at f384. Second sector is translated and rotated by pi, creating a closed two-sector 2300 m fictional oval. The film set and strip normals require half-turn symmetry; a raw world-space car does not return to the same position in one sector. |
| seam | Physical scalars match 0 and virtual 384. Frame 383 precedes virtual 384 by one physical timestep. Signed 383-minus-0 differences are documented modulo one strip spacing and 36 degrees per spoke. |

## Telemetry readback

| Frame | Visible data checked against the frame table |
|---|---|
| 0 | 309 km/h, SIM  00.00 s |
| 40 | ERS-K  -330 kW, SIM  01.90 s |
| 48 | CORNER MODE, FRONT  4.0°, REAR  7.0°, SIM  02.27 s |
| 150 | 126 km/h, LAT   +1.99 g, STEER +3.1°, SIM  07.11 s |
| 210 | ERS-K  +141 kW, SIM  09.95 s |
| 300 | 272 km/h, ES  2.06 MJ, SIM  14.22 s |

The complete projection, audio and encoded-file measurements are in [scene gates](scene-gates.json), [sound audit](sound-audit.json), [seam checks](film-qa-seam.json), [flash checks](film-qa-flash.json) and [stream metadata](film-qa-encodes.json).
