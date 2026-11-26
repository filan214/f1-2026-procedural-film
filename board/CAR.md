# MODE SWITCH · Car specification

Generic 2026 grand-prix single-seater. Viewed from the driver's seat, right is +X, forward is +Y and up is +Z. Road level is Z = 0. The axle planes are at Y = +1.700 m and −1.700 m. The accompanying [geometry file](../sim/dimensions.json) uses metres. FIA drawings use a different coordinate system with longitudinal X and lateral Y.

## Geometry and mass

| Item | Reference and interpretation |
|---|---|
| Wheelbase and width | The replay selects the 3.400 m wheelbase maximum. At legality setup, most parts fit within 0.950 m of the centre plane. The width rule excepts tyres, rims and the prescribed rim attachments. The model selects 1.900 m across its tyres too. [FIA C2.3.1 and C2.3.3](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=10) |
| Floor and front wing | The FIA's June 2024 announcement compared its 2026 concept with the previous generation. It announced a 150 mm reduction in maximum floor width and a 100 mm reduction in front-wing width. For the October 2026 design, C3.5, C3.10 and Appendix C2 define reference volumes. Front profiles reach 675 mm each side, the outer footplate envelope reaches 900 mm each side. [FIA announcement](https://www.fia.com/news/new-era-competition-fia-showcases-future-focused-formula-1-regulations-2026-and-beyond) · [Appendix C2 §§22–24](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=213) |
| Wheels | 18-inch rims. Nominal dry tread width and unloaded diameter are 280 × 705 mm front and 375 × 710 mm rear. The tread narrowed by 25 mm front and 30 mm rear. The 496 mm outside lip diameter and 334 / 420.3 mm reference rim widths describe different surfaces. Each rim uses AZ70 or AZ80 magnesium. [Pirelli specification](https://press.pirelli.com/pirelli-reveals-2026-f1-tyres-a-fresh-logo-design-and-new-compounds/) · [2026 tyre dimensions](https://www.mercedesamgf1.com/news/what-are-the-tyre-options-for-the-2026-british-gp) · [FIA C10.7.1–2](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=111) |
| Bodywork | Omit the former over-wheel arch on each front tyre and the lower rear beam wing. Brake duct drums and the narrow rear-wing brace are separate components. Keep the space beneath the upper rear wing open. [FIA 2026 changes](https://www.fia.com/news/new-era-competition-fia-showcases-future-focused-formula-1-regulations-2026-and-beyond) · [C3.11.3–5](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=38) |
| Mass | C4.1 sets 726 kg plus nominal tyre mass for sprint qualifying and qualifying, and 724 kg plus nominal tyre mass otherwise. C4.7 defines how the FIA establishes the tyre value. C4.6 adds heat-hazard provisions. The 768 kg figure in the 2024 announcement assumed 722 kg car and driver plus an estimated 46 kg of tyres. Use the current formula for the current minimum. [FIA C4.1, C4.6–7](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=59) · [2024 announcement](https://www.fia.com/news/new-era-competition-fia-showcases-future-focused-formula-1-regulations-2026-and-beyond) |

**ASSUMED reconstruction.** Model length is 5.255 m, with front and rear wheel-centre tracks of 1.560 and 1.475 m. The maximum mounted section widths of 0.340 and 0.425 m include the sidewalls. The static front and rear hub heights are 0.340 and 0.342 m. The wheel-phase fit gives effective rolling radii of 0.340173 m FL, 0.340356 m FR, 0.340148 m RL and 0.340254 m RR. Each corner uses its own rolling radius over its own path. Front and rear static reference-plane heights are 43 and 65 mm. Cockpit, halo, body sections, chassis rake, brake dimensions within the permitted ranges and component positions are illustrative design selections. There are no team CAD measurements in this specification.

## Wing motion

| Assembly | Corner Mode | Straight Mode and rig |
|---|---|---|
| Front | Mainplane, primary and secondary profiles form a slotted wing. | The model uses the permitted primary-axis arrangement. The two aft inboard elements on each side move together. Keep the mainplane, outboard panels and endplates fixed. Mirror the two actuators and retain equal left/right angles. C3.10.10 permits up to two actuators, a sensor per actuator and a maximum 0.400 s transition. [C3.10.1 and C3.10.10](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=33) |
| Rear | Use three profiles, the maximum allowed. Leave a visible slot between each pair. | The aft two mobile spans form one flap assembly. Their relationship stays fixed as one actuator rotates them about a common lateral axis. The forwardmost element stays fixed. The command-to-confirmed-position limit is 0.400 s. The physical axis lies in the aft half of the flap at 50 mm from centre. [C3.11.1 and C3.11.6](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=39) |

**Operation.** With the system enabled, the driver commands deployment inside a designated activation zone. Full activation puts both wings in Straight Mode. Low-grip partial activation uses the front wing with the rear in Corner Mode. Manual closure, braking or throttle lift returns the wings to Corner Mode. Failure also returns either wing to its corner position. A full-throttle harvest can occur with the wings still in Straight Mode. Overtake has its own eligibility and electrical deployment rules. Activation zones in the replay are ASSUMED sectors of a fictional circuit. [FIA B7.1–2](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_09_-_2026-10-01.pdf#page=63) · [Formula 1 driver-control explanation](https://www.formula1.com/en/latest/article/explained-the-new-key-terms-for-formula-1s-new-for-2026-rules.3T5BU6TC9quGcIpGzoWkY0)

## Propulsion and recovery

| Quantity | Technical basis |
|---|---|
| Combustion | Four-stroke, 1,600 cc (+0/−10 cc), 90° V6, single turbocharger. The hybrid system contains one kinetic motor-generator, with no MGU-H. FIA estimated roughly 400 kW from the engine. Its output follows speed, throttle and load. [C5.1–3](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=61) · [FIA power-unit overview](https://www.fia.com/news/f1s-new-era-everything-you-need-know-about-how-fia-making-formula-1-more-competitive-more) |
| Fuel | Maximum incoming fuel energy 3,000 MJ/h. Below 10,500 rpm the ceiling is 0.27 × rpm + 165 MJ/h. Fuel flow measured by mass is converted using fuel properties. The advanced sustainable fuel specification includes lifecycle GHG requirements and prior approval. C16.3.5 allows up to 1.0% by mass of defined non-sustainable additives and denaturants combined. [C5.2.3–6](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=64) · [C16.1.2, C16.3.5, C16.4](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=164) |
| Motor-generator | 350 kW absolute electrical DC limit, measured on the ERS-K side. Nominal figures of 400 kW combustion and 350 kW electrical describe peak scales. Adding them does not account for conversion losses or their availability at a given instant. The MGU-K mechanical torque limit is 500 N·m referenced to the crank. [C5.2.7–11](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=64) |
| Mechanical connection | Under normal operation the MGU-K runs at a fixed ratio to the engine crank. Its single power shaft connects through a mechanical transmission to the crank ahead of XPU = 100. The rear wheels alone receive torque through the clutch, eight forward gear ratios, final drive, differential and half-shafts. [C5.18.1–4](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=79) · [C9.1.1, C9.6.1](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=100) |
| Energy window | Maximum excursion between the highest and lowest on-track state of charge is 4 MJ. A 0–100% trace may be normalised to this usable window. The pack's total capacity remains unspecified here. [C5.2.9](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=64) |
| Recharge budget | Base ceiling is 8.5 MJ per lap at the CU-K high-voltage DC bus. The FIA can reduce it to 7 MJ where braking and partial-load recovery warrant it. Qualifying reductions are permitted down to 4 MJ, for up to twelve events with at most four below 5 MJ. An extra 0.5 MJ may be authorised under B7.2. The rule exempts low-grip safety-car laps. The energy throughput of a lap can exceed the 4 MJ state-of-charge excursion by repeated cycling. [C5.2.10](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=65) · [B7.2.1](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_09_-_2026-10-01.pdf#page=65) |
| Superclipping | At full driver throttle the motor-generator can take mechanical power from the engine/driveline to charge the energy store. Net tractive power falls. Harvesting also occurs during braking and partial-load driving. The FIA raised permitted peak superclip power to 350 kW. [FIA April refinement](https://www.fia.com/news/refinements-2026-fia-formula-1-regulations-agreed-all-stakeholders) · [Formula 1 explanation](https://www.formula1.com/en/latest/article/explained-the-new-key-terms-for-formula-1s-new-for-2026-rules.3T5BU6TC9quGcIpGzoWkY0) |

### Deployment envelope

Here v is car speed in km/h and P is the maximum propulsive ERS-K DC power in kW. All curves also obey the absolute 350 kW limit.

| Configuration | Speed band | Maximum P |
|---|---|---|
| Standard dry curve | v < 340 | min(350, 1800 − 5v) |
| Standard dry curve | 340 ≤ v < 345 | 6900 − 20v |
| Standard dry curve | v ≥ 345 | 0 |
| Overtake upper envelope | All speeds | min(350, max(0, 7100 − 20v)) |
| Designated race or sprint sector during a power-limited period | v < 310 | 250 |
| Same sector | v ≥ 310 | Standard dry curve |

With ordinary deployment, 300 km/h permits 300 kW, 340 permits 100 kW and 345 permits zero. The overtake envelope reaches zero at 355 km/h. B7.2 sets event-specific adjustments, sector definitions and low-grip provisions. The FIA's Miami event bulletin provides a concrete example of session-dependent limits. [C5.2.7–8](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=64) · [B7.2.1](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_09_-_2026-10-01.pdf#page=64) · [FIA Miami power-unit information](https://www.fia.com/system/files/decision-document/2026_miami_grand_prix_-_power_unit_information.pdf)

## Car parts and motion register

The 90 entries in [the renderer register](parts.json) identify 46 body or powertrain assemblies and 44 individual wheel-corner assemblies. Each part retains its assembled relationship to its neighbours. Only four exterior shells move for the internal view. Their peak XYZ displacement vectors are in metres. Multiply each by `shell_lift_m / 0.062` from the simulation table. The scalar rises from zero after frame 60, peaks through frames 78–100 and returns to zero at frame 119. The 36–62 mm offsets form a small breathing motion. All component materials and these offsets are ASSUMED except where a material is prescribed above.

The `grp` field selects the renderer's shell, core, active-aero, wheel or power-path treatment. The `onpath` flag enables the energy overlay independently of group. Position runs from 0 at the energy store to 1 at each rear contact patch. A dot denotes an unused path position, stored as zero in JSON. The zero lift vector permits steering, wheel spin, suspension motion and wing actuation driven by their own channels.

### Body, cockpit and powertrain

| ID | Engineering group | Renderer grp | Real part or assembly | Primary material depicted | Peak lift XYZ, m | On path | Path position | Power or functional connection |
|---|---|---|---|---|---|---|---|---|
| B01 | Underbody | core | Main floor and floor fences | Carbon-fibre composite | (0, 0, 0) | 0 | · | Aerodynamic pressure load |
| B02 | Underbody | core | Rear diffuser section | Carbon-fibre composite | (0, 0, 0) | 0 | · | Expands underfloor airflow |
| B03 | Underbody | core | Plank and skid blocks | Composite plank, metal skids | (0, 0, 0) | 0 | · | Ground contact and wear |
| B04 | Chassis | shell | Nose and front impact structure | Carbon-fibre composite | (0, 0, 0.036) | 0 | · | Carries front wing loads |
| B05 | Chassis | core | Survival cell and chassis-mounted rear-view mirrors | Carbon-fibre sandwich | (0, 0, 0) | 0 | · | Driver protection and suspension loads |
| B06 | Body | shell | Left sidepod cowling and inlet | Carbon-fibre composite | (−0.036, 0, 0.035) | 0 | · | Radiator airflow |
| B07 | Body | shell | Right sidepod cowling and inlet | Carbon-fibre composite | (0.036, 0, 0.035) | 0 | · | Radiator airflow |
| B08 | Body | shell | Engine cover and fin | Carbon-fibre composite | (0, 0, 0.062) | 0 | · | Heat rejection and exterior airflow |
| B09 | Intake | core | Roll-hoop inlet and airbox duct | Carbon-fibre composite | (0, 0, 0) | 0 | · | Feeds compressor intake |
| B10 | Front wing | core | Fixed front mainplane | Carbon-fibre composite | (0, 0, 0) | 0 | · | Fixed aerodynamic load |
| B11 | Front wing | aero_active | Left and right primary flap panels | Carbon-fibre composite | (0, 0, 0) | 0 | · | Symmetric actuator links |
| B12 | Front wing | aero_active | Left and right secondary flap panels | Carbon-fibre composite | (0, 0, 0) | 0 | · | Moves with primary panel on each side |
| B13 | Front wing | core | Left endplate and footplate | Carbon-fibre composite | (0, 0, 0) | 0 | · | Fixed wing tip |
| B14 | Front wing | core | Right endplate and footplate | Carbon-fibre composite | (0, 0, 0) | 0 | · | Fixed wing tip |
| B15 | Front wing | aero_active | Left flap actuator and position sensor | Alloy casing, steel rod | (0, 0, 0) | 0 | · | ECU command, mechanical flap output |
| B16 | Front wing | aero_active | Right flap actuator and position sensor | Alloy casing, steel rod | (0, 0, 0) | 0 | · | ECU command, mechanical flap output |
| B17 | Front wing | core | Nose mounting pylons | Carbon-fibre composite | (0, 0, 0) | 0 | · | Mainplane to nose structure |
| B18 | Rear wing | core | Fixed rear mainplane | Carbon-fibre composite | (0, 0, 0) | 0 | · | Fixed aerodynamic load |
| B19 | Rear wing | aero_active | Middle rear flap element | Carbon-fibre composite | (0, 0, 0) | 0 | · | Rigidly coupled to B20 in operation |
| B20 | Rear wing | aero_active | Aft rear flap element | Carbon-fibre composite | (0, 0, 0) | 0 | · | Rigidly coupled to B19 in operation |
| B21 | Rear wing | core | Left and right simple rear-wing endplates | Carbon-fibre composite | (0, 0, 0) | 0 | · | Endplate and hinge support |
| B22 | Rear wing | aero_active | Rear flap actuator and position sensor | Alloy casing, steel linkage | (0, 0, 0) | 0 | · | Single mechanical drive to B19–20 |
| B23 | Rear wing | core | Rear wing pylon and brace | Carbon-fibre composite | (0, 0, 0) | 0 | · | Wing load to rear structure |
| B24 | Cockpit | core | Halo secondary roll structure | Titanium alloy | (0, 0, 0) | 0 | · | Loads to three chassis mounts |
| B25 | Cockpit | core | Removable headrest surround | Energy-absorbing foam | (0, 0, 0) | 0 | · | Lateral head protection |
| B26 | Cockpit | core | Steering wheel with shift paddles | Carbon composite, electronics | (0, 0, 0) | 0 | · | Steering torque, electrical shift commands |
| B27 | Steering | core | Steering column and rack | Steel and alloy | (0, 0, 0) | 0 | · | Mechanical torque to front steering links |
| B28 | Cockpit | core | Seated anonymous driver in fire suit | Aramid textile | (0, 0, 0) | 0 | · | Hands to wheel, feet to pedals |
| B29 | Cockpit | core | Driver's full-face helmet and visor | Fibre composite, polycarbonate | (0, 0, 0) | 0 | · | Head protection |
| B30 | Cockpit | core | Driver seat and harness | Carbon composite, webbing | (0, 0, 0) | 0 | · | Retains torso inside survival cell |
| B31 | Fuel | core | Flexible fuel bladder and collector | Reinforced elastomer | (0, 0, 0) | 0 | · | Fuel to high-pressure injection system |
| B32 | Hybrid | power_path | Energy store and enclosure | Electrochemical cells, enclosure | (0, 0, 0) | 1 | 0 | Stores and delivers DC energy |
| B33 | Hybrid | power_path | MGU-K control unit and inverter | Power electronics, alloy case | (0, 0, 0) | 1 | 0.12 | DC bus ↔ controlled motor phase current |
| B34 | Hybrid | power_path | High-voltage conductors and connectors | Insulated copper conductors | (0, 0, 0) | 1 | 0.22 | DC store to inverter, phase leads to motor |
| B35 | Hybrid | power_path | Kinetic motor-generator | Copper windings, laminated steel | (0, 0, 0) | 1 | 0.36 | Electrical ↔ shaft power |
| B36 | Hybrid | power_path | MGU-K reduction gears and torque shaft | Alloy steel | (0, 0, 0) | 1 | 0.46 | Fixed ratio to front of crankshaft |
| B37 | Engine | power_path | Engine crankshaft | Alloy steel | (0, 0, 0) | 1 | 0.54 | Sums engine and motor-generator torque at clutch input |
| B38 | Engine | core | Exhaust headers, turbine and compressor | Nickel alloy, compressor alloy | (0, 0, 0) | 0 | · | Exhaust drives compressor through shaft |
| B39 | Cooling | core | Water radiators and charge-air intercooler | Brazed aluminium | (0, 0, 0) | 0 | · | Rejects coolant and charge-air heat |
| B40 | Transmission | power_path | Multi-plate clutch | Carbon friction plates, metal cage | (0, 0, 0) | 1 | 0.62 | Crank torque to gearbox input |
| B41 | Transmission | power_path | Eight-speed gear cluster and casing | Steel gears, structural casing | (0, 0, 0) | 1 | 0.7 | Ratio selection and final-drive input |
| B42 | Transmission | power_path | Final drive and differential | Steel gearset | (0, 0, 0) | 1 | 0.8 | Splits output between rear wheels |
| B43 | Transmission | power_path | Left half-shaft and joints | Alloy steel | (0, 0, 0) | 1 | 0.9 | Differential to left rear hub |
| B44 | Transmission | power_path | Right half-shaft and joints | Alloy steel | (0, 0, 0) | 1 | 0.9 | Differential to right rear hub |
| B45 | Brakes | core | Rear brake control unit and hydraulic valve | Alloy housing, electronics | (0, 0, 0) | 0 | · | Coordinates rear friction braking with recovery |
| B46 | Engine | core | 90° V6 block, cylinder heads and intake plenum | Aluminium alloy, composite plenum | (0, 0, 0) | 0 | · | Converts fuel energy to crank torque |

### Four wheel corners

Each corner has its own eleven IDs. FL and RL are on the driver's left. FR and RR are on the right. Every corner assembly has zero shell lift. In the two path columns, F/R gives the front and rear value respectively. Only the rotating rear hub receives field shading within the upright/hub assembly. The yoke and bearing housing stay fixed relative to the suspension. [FIA C10.3, C10.6–10.9](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=106) · [FIA C11.2–3](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=116)

| Front left | Front right | Rear left | Rear right | Engineering group | Renderer grp | Real part or assembly | Primary material depicted | Peak lift XYZ, m | On path F/R | Path position F/R | Power or functional connection |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FL01 | FR01 | RL01 | RR01 | Suspension | core | Upper wishbone | Carbon-fibre composite | (0, 0, 0) | 0/0 | ·/· | Controls wheel camber, carries wheel loads |
| FL02 | FR02 | RL02 | RR02 | Suspension | core | Lower wishbone | Carbon-fibre composite | (0, 0, 0) | 0/0 | ·/· | Locates lower upright joint |
| FL03 | FR03 | RL03 | RR03 | Suspension | core | Front pushrod / rear pullrod | Carbon composite, alloy ends | (0, 0, 0) | 0/0 | ·/· | Upright to inboard spring rocker |
| FL04 | FR04 | RL04 | RR04 | Suspension | core | Front steering track rod / rear toe link | Carbon composite, steel ends | (0, 0, 0) | 0/0 | ·/· | Front rack to upright or rear toe restraint |
| FL05 | FR05 | RL05 | RR05 | Hub | wheel | Upright, wheel hub and bearing | Alloy upright, steel bearing | (0, 0, 0) | 0/1 | ·/0.965 | Suspension and brake reactions, rear drive torque |
| FL06 | FR06 | RL06 | RR06 | Brakes | core | Brake intake, duct and drum | Carbon-fibre composite | (0, 0, 0) | 0/0 | ·/· | Ambient air to disc and calliper |
| FL07 | FR07 | RL07 | RR07 | Brakes | wheel | Ventilated brake rotor and bell | Carbon-carbon rotor, metal bell | (0, 0, 0) | 0/0 | ·/· | Wheel rotation to friction heat |
| FL08 | FR08 | RL08 | RR08 | Brakes | core | Brake calliper and opposing pads | Aluminium calliper, carbon pads | (0, 0, 0) | 0/0 | ·/· | Hydraulic force clamps the disc |
| FL09 | FR09 | RL09 | RR09 | Wheel | wheel | Wheel rim and annular outboard disc | Magnesium rim, polymer composite disc | (0, 0, 0) | 0/1 | ·/0.99 | Rim transmits load between hub and tyre |
| FL10 | FR10 | RL10 | RR10 | Wheel | wheel | Centre-lock wheel nut | Metal alloy | (0, 0, 0) | 0/0 | ·/· | Secures wheel on axle |
| FL11 | FR11 | RL11 | RR11 | Wheel | wheel | Dry slick racing tyre | Reinforced rubber composite | (0, 0, 0) | 0/1 | ·/1 | Contact patch transmits tyre forces |

**Power-path readout.** For deployment, trace B32 → B33 → B35 → B36 → B37 → B40 → B41 → B42 → B43/B44 → rear hubs → rear tyres. B34 carries the electrical current. On braking, torque flows back through the rear driveline to the MGU-K and electrical energy returns through the inverter to B32. Braking at all four friction discs turns some vehicle energy into heat. During full-throttle superclipping, the firing engine also supplies shaft power to the generating MGU-K. [FIA C5.2, C5.18 and C9.1](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=63)
