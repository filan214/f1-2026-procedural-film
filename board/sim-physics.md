# MODE SWITCH / sector dynamics

The film covers a 1,150 m straight, left hairpin and exit in 12.8 seconds. The simulated run lasts 18.195865 s. Every output frame uses the same clock ratio of 1.42155197 simulated seconds per film second. The car enters the braking zone at 302.7 km/h, reaches 126.0 km/h at the apex and crosses the end of the sector at 308.8 km/h.

| Film frame | Speed, km/h | MGU-K DC, kW | Event |
|---|---:|---:|---|
| 0 | 308.8 | +256.1 | Eighth gear, ordinary high-speed deployment cap active |
| 24 | 319.1 | −26.4 | Throttle remains open as the generator starts harvesting |
| 40 | 308.1 | −330.0 | The generator absorbs shaft power under full throttle |
| 48 | 302.7 | −35.0 | First brake application and Corner Mode command |
| 150 | 126.0 | 0.0 | Minimum speed, maximum road-wheel angle, electrical coast |
| 210 | 196.6 | +140.8 | Rear-axle electrical assistance on exit |
| 252 | 236.9 | +64.7 | Straight Mode command |
| 276 | 256.0 | +61.8 | Start of the camera pullback |
| 335 | 287.6 | +26.3 | Assist has eased throughout the pullback |
| 384, virtual | 308.8 | +256.1 | Start state of the next half-lap |

## How the timings are solved

The driver operates against markers on a fictional road. A ten-variable bounded solve varies the five segment lengths, initial speed, peak curvature, deployment scale, brake pressure and clock ratio. Integrated travel times must hit frames 24, 48, 150, 252 and 384. The other constraints close the speed and stored-energy cycles, produce a 180° turn, set the road length and reach the specified 35 m/s apex. The converged segment lengths are 99.648, 98.247, 225.974, 244.626 and 481.505 m.

The solver integrates kinetic energy in the distance domain, using midpoint forces in 4,608 cells. It integrates time as twice the cell length divided by the sum of the entry and exit speeds. Sampling the integrated solution on the film clock produces frames 0 through 383. A spatial curvature ramp determines the steering and the lateral demand. The car uses a 10% balancing throttle at the precise speed minimum to offset mechanical and aerodynamic resistance, with 0 kW at the MGU-K.

## Loads and power

The assumed 800 kg running mass includes the driver and fuel. A load-sensitive tyre coefficient, an isotropic combined-grip circle and longitudinal axle load transfer limit the wheel forces. Both friction brakes and the rear generator slow the car. Only the rear wheels receive propulsive torque. The sector uses gears two through eight of an eight-speed gearbox. Engine speed follows road speed and gear ratio, spanning 9,816 to 12,098 rpm on the sampled frames.

The 400 kW ICE plateau, 96% mechanical gearbox efficiency and 95% motor-generator conversion efficiency are model assumptions. The energy store is ideal on its DC side. The positive and negative DC integrals are both 0.959388 MJ. Integration of the instantaneous 30 fps samples gives 0.959395 MJ out and 0.952463 MJ in, a 0.723% difference. The `ers_interval_kw` channel gives the exact mean bus power from each frame to the next. It includes the wrap interval at frame 383.

The simulated state uses 0.959388 MJ of the 4 MJ usable window. Peak simulated crankshaft-referred MGU-K torque is 349.62 Nm. The high-speed deployment ceiling follows the ordinary non-Overtake envelope in issue 21. The gradual reduction during frames 276–335 comes from the speed-dependent energy budget. The FIA ceiling binds at frames 0–11. [FIA 2026 technical regulations, C5.2.7–C5.2.11](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=64)

Peak sampled longitudinal acceleration is +1.025 g, peak braking is −3.372 g and peak lateral acceleration is 2.574 g. Peak combined tyre utilisation across all integration cells is 92.32%. The thermally averaged front rotor pair ranges from 458 to 771 °C. A periodic heat balance assigns 90% of front friction work to the rotors, with speed-dependent convective cooling.

## Geometry and motion

The segment turns left. Inside and outside motion use the 3.4 m wheelbase and front/rear tracks from `sim/dimensions.json`. Front wheels follow separate Ackermann angles. All four wheels integrate their own path length. The two left wheels complete 537 turns each, and the two right wheels complete 539 turns each. Per-wheel effective rolling radii are recorded in `sim/physics.json`. Positive exported spin means forward travel. A rig whose common axle points along scene +X uses negative angular rotation for forward rolling.

The front and rear wing assemblies independently finish each stroke in seven film frames, or 0.332 s of physical time. Rear motion starts one frame later. The command changes at f48 and f252. The achieved front and rear incidence channels include the stroke. Body pitch, roll, heave and corner suspension travel respond to the calculated loads through axle spring rates and a 0.12 s first-order response. The 62 mm shell lift and the nose-to-tail scan occupy frames 60–119. From frame 99 the cut fades as it approaches the rear axle. The assembled body is fully visible again at frame 119.

## Periodic playback

Frame 383 is the last film sample. The next sample falls at the virtual frame 384. Between frames 382 and 383 the strip advances about 4.050 m. During the seam interval it advances 4.059612 m. This difference follows the ongoing acceleration. The strip array has 109 periods, each 10.550458715596 m long. One period is 2.512299 times the distance travelled during a frame at the continuous peak speed.

The speed at frame 383 is 0.717 km/h below frame 0. Wheel residuals modulo a 36° spoke are below 0.603° per wheel on those two frames. At virtual frame 384 the speed, battery, gear, rpm, suspension, roll, wings, temperature, strip phase and all four unwrapped wheel angles modulo a full rotation return to their initial conditions within numerical precision.

Physical heading reaches 180° at the end of the sector. A translated, half-turned copy of the sector completes a 2,300 m closed oval. The miniature map and tunnel can use this symmetry. During shutter interpolation, absolute heading, strip distance and wheel travel continue into the neighbouring repeat. The raw world-space coordinates of a car on one half of the oval end at the opposite side of the circuit.

## Files and reproducibility

Run `.\.venv\Scripts\python.exe sim\cycle.py` from the workspace to regenerate `cycle.csv`, `cycle.npz` and `physics.json`. CSV and NPZ contain 384 identical frame records. The JSON gives the separate virtual endpoint, signed final-frame residuals, channel ranges, solver refinement history, all physical coefficients and the distinction between travel, spring deflection and cinematic bodywork displacement.
