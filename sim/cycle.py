"""Solve a repeating spatial point-mass sector and sample its state at film frames."""
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


HERE = Path(__file__).resolve().parent
DIM = json.loads((HERE/'dimensions.json').read_text(encoding='utf-8-sig'))
FPS, FRAMES, G = 30, 384, 9.80665
MASS, RHO = 800., 1.20
WB, TF, TR = (DIM[key] for key in ('wheelbase_m','front_track_m','rear_track_m'))
CG_H = .33
CL_ST, CL_CO, CD_ST, CD_CO = 3.0, 4.75, .82, 1.31
MU0, MU_EXP, CRR = 1.83, -.085, .012
ICE_KW, GEAR_EFF, K_EFF, PACK_EFF = 400., .96, .95, 1.
REFS = [0, 24, 48, 150, 252, 384]
GEAR_TOP = (103., 132., 163., 195., 227., 259., 296., 356.)
SPK = 10


def smooth(z):
    z = min(1., max(0., z))
    return z*z*(3.-2.*z)


def ramp(u, a, b):
    return smooth((u-a)/(b-a))


def flap(u, lag):
    return ramp(u, 48+lag, 55+lag) - ramp(u, 252+lag, 259+lag)


def ordinary_cap(v):
    vk = v*3.6
    return max(0., min(350., 1800.-5.*vk, 6900.-20.*vk))


def geometry(u):
    rise = ramp(u, 76., 150.)
    fall = 1.-ramp(u, 150., 246.)
    return rise*fall


def controls(u):
    # u is an arc-length coordinate, piecewise affine in metres.
    brake = 0.
    if 48 <= u < 134:
        brake = (.045+.955*ramp(u,48.,53.))*(1.-ramp(u,65.,132.))
    clip = 0.
    if 24 <= u < 48:
        clip = .08 + .92*ramp(u,24.,26.)
    # Deployment request is spatially shaped, the delivered output also encounters
    # the speed-dependent DC cap, rear-axle grip and crankshaft torque limit.
    if u < 24:
        deploy = 3.4*(1.-ramp(u,7.,23.7))
    else:
        deploy = ramp(u,155.,170.)*(1.85-ramp(u,205.,227.)+2.55*ramp(u,360.,379.))
    return geometry(u), brake, clip, deploy, u


def gear_rpm(v):
    # Nominal tooth ratios are defined through speed at the 12,100 rpm shift point.
    gear = 1
    while gear < 8 and v*3.6 > GEAR_TOP[gear-1]:
        gear += 1
    return gear, 12100.*v*3.6/GEAR_TOP[gear-1]


def forces(v, ctrl, peak_curv, peak_deploy, pedal, film_frame, details=False):
    curve, br, clip, deploy, u = ctrl
    front, rear = flap(film_frame,0.), flap(film_frame,1.)
    mix = .43*front + .57*rear
    cd, cl = CD_ST+(CD_CO-CD_ST)*mix, CL_ST+(CL_CO-CL_ST)*mix
    q = .5*RHO*v*v
    drag, down = cd*q, cl*q
    fz = MASS*G + down
    tyre_mu = MU0*(fz/(MASS*G))**MU_EXP
    response = tyre_mu*fz
    kappa = peak_curv*curve
    fy = MASS*v*v*kappa
    fx_available = math.sqrt(max(0., response**2 - fy**2))
    resistance = drag + CRR*fz
    gear, rpm = gear_rpm(v)
    # The ICE map is a flat 400 kW plateau with a reduced low-rpm shoulder.
    engine = ICE_KW * min(1., rpm/9000.)
    hold = min(1., resistance*v/(1000*GEAR_EFF*engine))
    if u < 48 or u >= 160:
        throttle = 1.
    elif u < 146:
        throttle = 0.
    elif u <= 150:
        throttle = hold*ramp(u,146.,150.)
    else:
        throttle = hold + (1.-hold)*ramp(u,150.,160.)
    torque_limit = .5*rpm*(2.*math.pi/60.) # 500 Nm crank-referred in kW
    motor_cap = min(ordinary_cap(v), torque_limit/K_EFF)
    regen_cap = min(350., torque_limit*K_EFF)
    # With longitudinal load transfer, Fxr <= residual_grip*(Fzr_static
    # + down_rear + h/L*(Fx-resistance))/Fz. Solve the linear inequality.
    rear_static = .55*MASS*G + .56*down
    residual_mu = fx_available/fz
    drive_limit = max(0., residual_mu*(rear_static-CG_H/WB*resistance)
                      / (1.-residual_mu*CG_H/WB))
    applied_brake = min(fx_available, br*pedal*response)
    rear_brake_share = max(0.,(rear_static-CG_H/WB*(applied_brake+resistance))/fz)
    pedal_regen = applied_brake*rear_brake_share*v*GEAR_EFF*K_EFF/1000.
    regen = min(regen_cap, clip*330. + pedal_regen)
    # Superclipping takes power at the common shaft upstream of the gearbox.
    available_ice = engine*throttle
    straight_taper = 1.-.68*ramp(u,228.,249.)*smooth((v*3.6-248.)/51.)*(1.-ramp(u,350.,380.))
    deploy_kw = min(motor_cap, deploy*peak_deploy*straight_taper)
    shaft_limit = drive_limit*v/(1000.*GEAR_EFF)
    shaft_request = available_ice + deploy_kw*K_EFF
    if shaft_request > shaft_limit:
        grip_factor = shaft_limit / shaft_request
        deploy_kw *= grip_factor
        available_ice *= grip_factor
    kdc = deploy_kw-regen
    if applied_brake > 0.:
        tyre_fx = -applied_brake
        friction = max(0.,applied_brake - regen*1000./(v*GEAR_EFF*K_EFF))
    else:
        shaft = available_ice + deploy_kw*K_EFF - regen/K_EFF
        tyre_fx = shaft*1000.*GEAR_EFF/v
        friction = 0.
    front_friction = applied_brake*(1.-rear_brake_share)
    ax = (tyre_fx - resistance)/MASS
    if not details:
        return ax, kdc
    return dict(ax=ax, ay=v*v*kappa, curvature=kappa, drag=drag, down=down,
                tyre_mu=tyre_mu, throttle=throttle, brake=br*pedal, ers_kw=kdc,
                ice_kw=available_ice, gear=gear, rpm=rpm, front=front, rear=rear,
                friction_kw=friction*v/1000., front_friction_kw=front_friction*v/1000.,
                grip=math.hypot(fy,tyre_fx)/response,
                cap=motor_cap, cd=cd, cl=cl, k_torque_nm=abs(kdc)*1000. /
                (rpm*2.*math.pi/60.)*(K_EFF if kdc>=0 else 1./K_EFF))


def pack_rate(p):
    return -p/PACK_EFF if p>0 else -p*PACK_EFF


class SpatialSector:
    def __init__(self, substeps):
        self.n = FRAMES*substeps
        self.substeps = substeps
        self.u = np.arange(self.n+1)/substeps
        mids = (np.arange(self.n)+.5)/substeps
        self.segments = np.searchsorted(REFS[1:], mids).tolist()
        self.mid = [controls(x) for x in mids]
        self.shape = np.array([x[0] for x in self.mid])
        self.spans = np.diff(REFS)*substeps

    def integrate(self, p):
        lengths, v0, peak_curv, peak_deploy, pedal, k = parameters(p)
        steps = lengths/self.spans
        v, t, es = [v0], [0.], [0.]
        dc = []
        # Midpoint forces in distance. Kinetic-energy balance is d(v^2)/ds=2ax.
        for c, idx in zip(self.mid,self.segments):
            ds = steps[idx]
            v_old = v[-1]
            f = t[-1]*FPS/k
            a0, _ = forces(v_old,c,peak_curv,peak_deploy,pedal,f)
            vm = math.sqrt(max(64.,v_old*v_old+ds*a0))
            am, power = forces(vm,c,peak_curv,peak_deploy,pedal,f+.5*ds/vm*FPS/k)
            new = math.sqrt(max(64.,v_old*v_old+2.*ds*am))
            dt = 2*ds/(v_old+new)
            v.append(new)
            t.append(t[-1]+dt)
            es.append(es[-1]+pack_rate(power)*dt/1000.)
            dc.append(power)
        ds = steps[self.segments]
        dh = peak_curv*self.shape*ds
        return (np.array(v), np.array(t), np.array(es), np.r_[0.,np.cumsum(ds)],
                np.r_[0.,np.cumsum(dh)], np.array(dc))


def parameters(p):
    return np.array(p[:5])*100, p[5]*100, p[6]/100, p[7]*100, p[8], p[9]


def residual(p, sector, total_length, apex_speed):
    v,t,e,s,h,_ = sector.integrate(p)
    targets = np.array(REFS[1:])*p[9]/FPS
    idx = np.array(REFS[1:])*sector.substeps
    return np.r_[t[idx]-targets,(v[-1]-v[0])*.15,h[-1]-math.pi,
                 e[-1],(s[-1]-total_length)/50.,(v[idx[2]]-apex_speed)*.12]


def solve():
    # Five lengths, initial speed, peak curvature, deployment, brake pressure,
    # and the one constant clock ratio. Residuals are physical boundary conditions.
    total_length, apex_speed = 1150., 35.
    p = [1.03,1.02,2.60,2.15,4.70,.86,2.3,2.5,.78,1.53]
    bounds = ([.60,.60,1.1,1.0,2.0,.65,.6,.50,.25,1.00],
              [1.80,1.80,5.1,5.0,8.0,1.03,6.,7.0,1.,2.00])
    history = []
    for n in (1,4,12):
        mesh = SpatialSector(n)
        opt = least_squares(residual,p,args=(mesh,total_length,apex_speed),bounds=bounds,
                            ftol=2e-12,xtol=2e-12,gtol=2e-12,max_nfev=100)
        p=opt.x
        history.append(dict(cells=mesh.n, evaluations=int(opt.nfev),
                            max_scaled_residual=float(max(abs(opt.fun)))))
        print(history[-1],p,flush=True)
    if history[-1]['max_scaled_residual'] > 1e-6:
        raise RuntimeError("Sector boundary conditions did not converge")
    return mesh,p,history


def periodic_response(a, b):
    """Exact periodic initial condition of the affine map x[i+1]=a[i]x[i]+b[i]."""
    zero = 0.
    for gain, offset in zip(a,b):
        zero = gain*zero+offset
    x = [zero/(1.-np.prod(a))]
    for gain, offset in zip(a,b):
        x.append(gain*x[-1]+offset)
    return np.array(x)


def wheel_pair(path_left,path_right,sample,tread_radius):
    # Select physically nearby effective radii giving integral rotations of each
    # wheel over the sector, with tightly matched left/right loaded radii.
    best = None
    for n_left in range(480,590):
        for n_right in range(480,590):
            r0, r1 = path_left[-1]/(2*math.pi*n_left), path_right[-1]/(2*math.pi*n_right)
            if max(abs(r0-tread_radius),abs(r1-tread_radius))>.006 or abs(r0-r1)>.0006:
                continue
            delta = (path_left[-1]-sample(path_left)[-2],path_right[-1]-sample(path_right)[-2])
            # Small spoke residual on the last real frame interval improves strobing.
            gaps = [abs(math.remainder(d/r,2*math.pi/SPK)) for d,r in zip(delta,(r0,r1))]
            score = max(gaps) + 3*abs(r1-r0) + abs((r0+r1)*.5-tread_radius)
            if best is None or score<best[0]:
                best=(score,r0,r1)
    if best is None:
        raise ValueError("No rolling-radius solution within nominal tolerance")
    return best[1:]


def export(mesh,p,history):
    lengths,_,pk,dep,br,k=parameters(p)
    v,t,e,s,h,dc=mesh.integrate(p)
    ds, dt = np.diff(s),np.diff(t)
    f = np.arange(FRAMES+1)
    sim_t = f*k/FPS
    sample = lambda series: np.interp(sim_t,t,series)
    u, vf = sample(mesh.u),sample(v)
    for boundary in REFS:
        u[boundary]=boundary%FRAMES
    state = [forces(speed,controls(arc),pk,dep,br,frame,True)
             for frame,arc,speed in zip(f,u,vf)]
    mid = [forces(.5*(v[i]+v[i+1]),c,pk,dep,br,(t[i]+.5*dt[i])*FPS/k,True)
           for i,c in enumerate(mesh.mid)]
    col = lambda name: np.array([x[name] for x in state])
    midcol = lambda name: np.array([x[name] for x in mid])
    path = lambda increments: np.r_[0.,np.cumsum(increments)]
    km = mesh.shape*pk
    curv = col('curvature')
    headings = .5*(h[:-1]+h[1:])
    # Scene convention: car nose +Y, positive heading is a left turn toward -X.
    xy = (path(-ds*np.sin(headings)),path(ds*np.cos(headings)))
    travel = {}
    radii = {}
    for axle,track,offset,nominal in [('f',TF,WB,.340),('r',TR,0.,.342)]:
        left = path(ds*np.hypot(1.-.5*track*km,offset*km))
        right = path(ds*np.hypot(1.+.5*track*km,offset*km))
        rleft, rright = wheel_pair(left,right,sample,nominal)
        for side,wpath,radius in [('l',left,rleft),('r',right,rright)]:
            name=axle+side
            radii[name]=radius
            travel[name]=sample(wpath)/radius

    # Heated mass and cooling conductance are the aggregate front rotor pair.
    cooling = 53.+.48*.5*(v[:-1]+v[1:])
    decay = np.exp(-dt*cooling/2350.)
    temp = periodic_response(decay,(1.-decay)*(30.+.90*midcol('front_friction_kw')*1000./cooling))
    az = MASS*midcol('ax')*CG_H/WB
    frontcomp = (.44*midcol('down')-az)/550000.
    rearcomp = (.56*midcol('down')+az)/620000.
    roll = .34*midcol('ay')/G
    spring_a = np.exp(-dt/.12)
    def sprung(target):
        return sample(periodic_response(spring_a,(1.-spring_a)*target))
    fc,rc,roll = sprung(frontcomp),sprung(rearcomp),sprung(roll)
    center_steer = np.degrees(np.arctan(WB*curv))
    inner_steer = np.degrees(np.arctan2(WB*curv,1.-TF*curv/2.))
    outer_steer = np.degrees(np.arctan2(WB*curv,1.+TF*curv/2.))
    # A single gated sweep. The plane parks out of view while alpha is zero.
    lift = np.array([.062*ramp(x,60,78)*(1.-ramp(x,100,119)) for x in f])
    laser = np.array([3.00-6.00*ramp(x,60,119) for x in f])
    alpha = np.array([ramp(x,60,64)*(1.-ramp(x,99,119)) for x in f])
    laser[f>=120]=3.00
    strip_count = math.floor(s[-1]/(2.5*max(v)*k/FPS))
    strip_spacing = s[-1]/strip_count
    cuts = np.array([0,24,48,60,120,180,252,276,336,384])
    shot = np.searchsorted(cuts[1:],f % FRAMES,side='right')
    progress = ((f % FRAMES)-cuts[shot])/(cuts[shot+1]-cuts[shot])
    d = dict(frame=f,time_s=f/FPS,sim_time_s=sim_t,s_m=sample(s),speed_mps=vf,
             speed_kph=vf*3.6,ax_g=col('ax')/G,ay_g=col('ay')/G,
             curvature_1pm=curv,heading_rad=sample(h),track_x_m=sample(xy[0]),
             track_y_m=sample(xy[1]),strip_phase_m=np.mod(sample(s),strip_spacing),
             shot_index=shot,shot_progress=progress,
             gear=col('gear'),rpm=col('rpm'),throttle=col('throttle'),brake=col('brake'),
             ers_kw=col('ers_kw'),ers_limit_kw=col('cap'),es_mj=sample(e)+1.80,
             ice_kw=col('ice_kw'),mode=np.where((f>=48)&(f<252),'Corner','Straight'),
             front_flap_deg=4.+18.*col('front'),rear_flap_deg=7.+24.*col('rear'),
             steer_center_deg=center_steer,steer_fl_deg=inner_steer,steer_fr_deg=outer_steer,
             steer_wheel_deg=14.*center_steer,pitch_deg=np.degrees(np.arctan((rc-fc)/WB)),
             roll_deg=roll,heave_m=-(fc+rc)*.5,brake_temp_c=sample(temp),
             shell_lift_m=lift,laser_y_m=laser,laser_alpha=alpha,drag_n=col('drag'),
             downforce_n=col('down'),cda_m2=col('cd'),cla_m2=col('cl'),tyre_mu=col('tyre_mu'),
             tyre_util=col('grip'),friction_brake_kw=col('friction_kw'),mguk_torque_nm=col('k_torque_nm'))
    # Eliminate a tiny roundoff wrap of exactly one strip at the virtual endpoint.
    if min(d['strip_phase_m'][-1],strip_spacing-d['strip_phase_m'][-1]) < 1.e-7:
        d['strip_phase_m'][-1] = 0.
    interval_power = -np.diff(d['es_mj'])*1000*FPS/k
    d['ers_interval_kw'] = np.r_[interval_power,interval_power[0]]
    d['es_soc_pct'] = 25.*d['es_mj']
    for name,spin in travel.items():
        d['wheel_'+name+'_rad'] = spin
        track = TF if name[0]=='f' else TR
        comp = fc if name[0]=='f' else rc
        sign = -1 if name[1]=='l' else 1
        d['susp_'+name+'_m'] = comp+sign*.5*track*np.tan(np.radians(roll))

    def row(i):
        return {name:series[i].item() for name,series in d.items()}
    with (HERE/'cycle.csv').open('w',newline='',encoding='utf-8') as file:
        writer=csv.DictWriter(file,fieldnames=list(d))
        writer.writeheader()
        for i in range(FRAMES):
            writer.writerow(row(i))
    np.savez_compressed(HERE/'cycle.npz',**{name:series[:-1] for name,series in d.items()})
    numeric = {name:series for name,series in d.items() if series.dtype.kind != 'U'}
    seam_cols = ['speed_mps','rpm','es_mj','ax_g','ay_g','throttle','brake','ers_kw',
                 'pitch_deg','roll_deg','heave_m','brake_temp_c','front_flap_deg',
                 'rear_flap_deg','steer_center_deg','shell_lift_m','laser_alpha','laser_y_m']
    def cyclic_gap(a,b,period):
        return math.remainder(a-b,period)
    def seam(i):
        gaps={name:float(d[name][i]-d[name][0]) for name in seam_cols}
        for name,spin in travel.items():
            gaps['wheel_'+name+'_spoke_deg']=math.degrees(cyclic_gap(spin[i],spin[0],2*math.pi/SPK))
        gaps['strip_phase_m']=cyclic_gap(d['s_m'][i],0,strip_spacing)
        gaps['heading_mod_half_turn_deg']=math.degrees(cyclic_gap(d['heading_rad'][i],0,math.pi))
        return gaps
    assert int(np.argmin(vf))==150 and int(np.argmax(inner_steer))==150
    assert np.all(d['throttle'][24:48]==1) and np.all(d['ers_kw'][24:48]<0)
    assert np.all(d['brake'][:48]==0) and d['brake'][48]>0
    assert np.all(d['ers_kw'][132:151]==0)
    assert d['ers_kw'][210]>115 and np.all(np.diff(d['ers_kw'][276:336])<0)
    assert k<=2. and vf.min()>8.01 and max(midcol('grip'))<=1.00001
    assert np.max(abs(dc))<=350.0001 and np.max(midcol('k_torque_nm'))<=500.01
    assert np.max(col('ers_kw')-col('cap'))<=1.e-6
    dc_sampled = col('ers_kw')[:-1]
    frame_recharge = np.maximum(-dc_sampled,0).sum()*k/(FPS*1000.)
    frame_deploy = np.maximum(dc_sampled,0).sum()*k/(FPS*1000.)
    assert abs(frame_recharge-frame_deploy)/max(frame_recharge,frame_deploy)<.01
    assert np.ptp(e)<4. and abs(e[-1])<1e-8 and min(d['es_mj'])>=0 and max(d['es_mj'])<=4
    max_mesh_speed_dv = float(np.max(abs(np.diff(v))))
    assert all(abs(x)<1e-6 for x in seam(-1).values())
    high_taper = np.where((col('ers_kw')>0)&(col('cap')<349.9)&np.isclose(col('ers_kw'),col('cap')))[0]
    torque_ratio = [12100*2*math.pi*.5*(radii['rl']+radii['rr'])*3.6/(60*x) for x in GEAR_TOP]
    source = 'https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_21_-_2026-10-19.pdf#page=64'
    report = dict(format='Per-frame table index 0 through 383. Virtual endpoint separately below.',
        fps=FPS,frames=FRAMES,k=k,sector_time_s=t[-1],sector_length_m=s[-1],
        solver=dict(method='Spatial midpoint energy integration; bounded nonlinear least squares for the ten shooting/geometry constraints. Fixed uniform cells per arc-coordinate unit. Film-time interpolation from integrated dt.',
                    resolutions=history,arc_knots=REFS,lengths_m=lengths.tolist(),
                    max_v_step_mps=max_mesh_speed_dv,apex_target_mps=35.,peak_curvature_1pm=pk,
                    brake_pressure_fraction=br,deployment_request_scale_kw=dep),
        physical_assumptions=dict(mass_kg=MASS,gravity_mps2=G,air_density_kgpm3=RHO,road='flat, dry, still air',
            wheelbase_m=WB,front_track_m=TF,rear_track_m=TR,cg_height_m=CG_H,
            static_rear_load_fraction=.55,aero_rear_fraction=.56,reference_point='rear axle station bicycle model, used as point-mass speed and lateral force proxy',
            cda_straight_corner_m2=[CD_ST,CD_CO],cla_straight_corner_m2=[CL_ST,CL_CO],
            aero='F=q*A, q=0.5*rho*v^2. Wing blend 43% front and 57% rear. Positive ClA reports downforce area.',
            tyre=f'mu={MU0}*(Fz/(m*g))^({MU_EXP}), Fz=m*g+downforce. Isotropic friction circle. Lateral load split follows instantaneous normal load. Longitudinal load transfer limits the driven rear axle; no front drive.',
            rolling_resistance_coefficient=CRR,gears=8,rpm_at_shift=12100,overall_gear_ratios=torque_ratio,
            gear_definition='Gear ratio = engine/rim speed at nominal average rear rolling radius. Mechanical shifts are instantaneous. Rear differential is ideal; shaft rpm uses rear axle centre speed.',
            ice_plateau_kw=ICE_KW,ice_map='Plateau above 9000 rpm; power proportional to rpm below that. Simultaneous ICE and K requests scale together at rear grip limit.',
            gear_efficiency=GEAR_EFF,k_motor_generator_efficiency=K_EFF,pack_each_way_efficiency=PACK_EFF,
            electrical='Positive ERS-K DC power propels, negative recharges. No Overtake or special circuit sector. The front axle only has friction brakes. The ideal DC reservoir omits pack-internal losses and auxiliary loads; motor/inverter and gearbox losses are included separately. Absolute MJ is an assumed usable-window offset.',
            steady_superclip_bus_kw=330.,es_initial_mj=1.8,ordinary_ers_kw='max(0,min(350,1800-5*v_kph,6900-20*v_kph))',
            fia_source=source,fia_articles='Issue 21, C5.2.7 through C5.2.11',
            rotor='Front pair only, 2350 J/K effective lumped heat capacity, 90% front friction work enters rotors, ambient 30 C, cooling (53+0.48*v_mps) W/K. Periodic steady-cycle temperature. Remaining brake work/losses go to pads, rear brakes or surroundings.',
            suspension='Axle heave spring rates front 550 kN/m, rear 620 kN/m; roll compliance 0.34 degrees/g; first-order 0.12 s settling in simulation time. Positive suspension travel = compression, heave up, pitch nose up, roll outside/right down.',
            steering='Left turn. Bicycle steer atan(L*kappa) and exact inner/outer Ackermann. Steering wheel 14:1.',
            actuation='Seven film frames per hinge transition, one film-frame delay rear. Corner commanded at f48, Straight at f252. Fixed mounting incidences front 4/22 degrees, rear 7/31. Absolute surface incidence; animate relative to neutral as appropriate.',
            aero_transition_sim_s=7*k/FPS,spokes=SPK,rolling_radii_m=radii,
            rolling='Each wheel rolls its own integrated Ackermann path; effective loaded rolling radii chosen within 6 mm of front 340/rear 342 mm and within 0.6 mm per axle to close integer turns. No spin modulo during transform interpolation.',
            lift='Cinematic 62 mm scalar along each shell-part axis, applied f60..119. Independent of physical suspension.',
            scanner='Car-space plane Y=+3 to -3 m, nose to tail, with cubic smoothstep gating. Alpha rises f60..64, then fades f99..119 so the rear body reappears as the cut plane crosses the axle. Inactive plane resets while fully transparent.',
            heading='0 initially along scene +Y, positive is left (toward -X). Heading is accumulated, reaching pi at f384. Second sector is translated and rotated by pi, creating a closed two-sector 2300 m fictional oval. The film set and strip normals require half-turn symmetry; a raw world-space car does not return to the same position in one sector.',
            seam='Physical scalars match 0 and virtual 384. Frame 383 precedes virtual 384 by one physical timestep. Signed 383-minus-0 differences are documented modulo one strip spacing and 36 degrees per spoke.'),
        virtual_frame_384=row(-1),f384_minus_f0=seam(-1),f383_minus_f0=seam(-2),
        ranges={name:[float(series[:-1].min()),float(series[:-1].max())] for name,series in numeric.items()},
        checks=dict(apex_frame=int(np.argmin(vf)),max_steering_frame=int(np.argmax(inner_steer)),
                    first_brake_frame=int(np.flatnonzero(col('brake')>0)[0]),superclip_frames=[24,47],
                    sector_recharge_dc_mj=float(np.sum(np.maximum(-dc,0)*dt)/1000),
                    sector_deploy_dc_mj=float(np.sum(np.maximum(dc,0)*dt)/1000),
                    frame_rectangular_recharge_mj=frame_recharge,
                    frame_rectangular_deploy_mj=frame_deploy,
                    es_window_mj=float(np.ptp(e)),es_net_mj=float(e[-1]),
                    max_combined_tyre_utilization=float(max(midcol('grip'))),
                    peak_crank_referred_mguk_torque_nm=float(max(midcol('k_torque_nm'))),
                    active_speed_taper_frames=high_taper[high_taper<FRAMES].tolist(),
                    heading_rad=h[-1],strip_repeats=strip_count,strip_spacing_m=strip_spacing,
                    strip_spacing_to_max_frame_travel=strip_spacing/(max(v)*k/FPS),
                    max_speed_continuous_mps=max(v),speed_seam_mps=v[-1]-v[0],
                    actuator_physical_seconds=7*k/FPS,sector_end_xy_m=[xy[0][-1],xy[1][-1]]))
    (HERE/'physics.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report['checks'],indent=2))
    print('Effective rolling radii',radii)


if __name__ == '__main__':
    export(*solve())
