"""Synthetic, phase-continuous audio for MODE SWITCH. Run in the project venv."""
import csv
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import wave

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RATE, FPS, FRAMES = 48000, 30, 384
COUNT = FRAMES*RATE//FPS
PERIOD = COUNT/RATE
TAU = 2*np.pi
FREQS = np.fft.rfftfreq(COUNT,1/RATE)


def sample(values):
    return np.interp(np.arange(COUNT)*FPS/RATE,np.arange(FRAMES+1),np.r_[values,values[0]])


def phase(frequency,multiple=1):
    # Correct at most half a cycle (one for a two-revolution V6 firing pattern)
    # over 12.8 seconds so the virtual sample after the last frame is phase-exact.
    cycles = np.sum(frequency)/RATE
    correction = (multiple*round(cycles/multiple)-cycles)/PERIOD
    adjusted = frequency+correction
    return TAU/RATE*np.r_[0.,np.cumsum(np.tile(adjusted,2))[:-1]],correction


def band_noise(rng,low,high):
    rough = rng.normal(size=COUNT)
    spec = np.fft.rfft(rough)
    lowpass = 1./np.sqrt(1.+(FREQS/high)**8)
    highpass = 1./np.sqrt(1.+(low/np.maximum(FREQS,1.))**8)
    spec *= lowpass*highpass
    spec[0]=0.
    shaped = np.fft.irfft(spec,n=COUNT)
    return np.tile(shaped/np.sqrt(np.mean(shaped**2)),2)


def event(age,decay,attack=.002):
    return (1.-np.exp(-age/attack))*np.exp(-age/decay)


def centered(mid,side):
    # Shape only the upper stereo side. The inverse FFT is periodic at the seam.
    mids = mid[COUNT:]
    sides = side[COUNT:]
    response = np.clip((FREQS-200.)/80.,0,1)
    sides = np.fft.irfft(np.fft.rfft(sides)*response,n=COUNT)
    return np.stack([mids+sides,mids-sides],axis=1)


def pcm24(path,data):
    peak = float(np.max(abs(data)))
    if peak>=1.:
        raise ValueError(f'{path.name} peak {peak:.3f} exceeds 24-bit full scale')
    code = np.rint(data*8388607).astype('<i4')
    with wave.open(str(path),'wb') as out:
        out.setparams((2,3,RATE,0,'NONE','not compressed'))
        out.writeframes(code.view('u1').reshape(-1,4)[:,:3].tobytes())


def read24(path):
    with wave.open(str(path),'rb') as src:
        assert src.getparams()[:3]==(2,3,RATE) and src.getnframes()==COUNT
        raw = np.frombuffer(src.readframes(COUNT),dtype=np.uint8).reshape(-1,3).astype(np.int32)
    ints = (raw[:,0] | raw[:,1]<<8 | raw[:,2]<<16)
    return ((ints ^ 0x800000)-0x800000).reshape(-1,2)/8388608.


def ff(args):
    return subprocess.run(['ffmpeg','-nostdin','-hide_banner','-y',*map(str,args)],
                          capture_output=True,text=True,errors='replace',check=True).stderr


def ff_stats(path,mono=False):
    prefix = 'pan=mono|c0=0.5*c0+0.5*c1,' if mono else ''
    log=ff(['-i',path,'-af',prefix+'ebur128=peak=true','-f','null','-'])
    last=log.rsplit('Summary:',1)[-1]
    return {'lufs':float(re.search(r'I:\s+([-\d.]+) LUFS',last)[1]),
            'true_peak_dbtp':float(re.search(r'Peak:\s+([-\d.]+) dBFS',last)[1])}


def section_cues():
    audit=ROOT/'board'/'hud-audit.json'
    frames=json.loads(audit.read_text(encoding='utf-8'))['frames'] if audit.exists() else {}
    if not all(str(i) in frames for i in range(60,120)):
        return [(84,'section scan',1770),(96,'section scan',1980),(108,'section scan',1560)]
    seen=set()
    events=[]
    for i in range(60,120):
        for label in frames[str(i)]['labels']:
            pid=label.get('part_id')
            if pid and pid not in seen:
                seen.add(pid)
                events.append((i,'part '+label['text'],[1450,1740,1930,1580][len(events)%4]))
    return events


def synth(data,j):
    rng=np.random.default_rng(261921)
    t=np.arange(2*COUNT)/RATE
    get=lambda name:np.tile(sample(data[name]),2)
    changes=np.flatnonzero(np.diff(data['gear'],prepend=data['gear'][-1]))
    shift_frame=int(next(f for f in changes if data['gear'][f]>data['gear'][f-1]))
    hz=sample(data['rpm'])/60.
    one_crank=TAU/RATE*np.r_[0.,np.cumsum(hz)[:-1]]
    turns=hz.sum()/RATE
    # Establish the next cycle's phase inside a short shift cut. All audible
    # crank orders keep the exact interpolated shaft frequency on both sides.
    splice=int(shift_frame*RATE/FPS)
    one_crank[splice:]+=TAU*(2*round(turns/2)-turns)
    crank=np.tile(one_crank,2)
    cut_distance=np.abs(np.arange(COUNT)-splice)
    shift_window=np.tile(np.sin(np.clip(cut_distance/(RATE*.003),0,1)*np.pi/2)**2,2)
    crank_correction=0.
    firing = 3.*crank
    throttle,brake = get('throttle'),get('brake')
    power = get('ers_kw')/350.
    velocity = get('speed_mps')
    load = get('ice_kw')/400.
    distance=np.interp(np.arange(COUNT)*FPS/RATE,np.arange(FRAMES+1),
                       np.r_[data['s_m'],j['sector_length_m']])
    road_phase=np.tile(TAU*distance/j['checks']['strip_spacing_m'],2)
    road_correction=0.
    rng_low = band_noise(rng,38,185)
    rng_body = band_noise(rng,245,1400)
    rng_air = band_noise(rng,970,4200)
    rng_fizz = band_noise(rng,2200,7300)
    speed_unit=velocity/90.
    # The crank's three exhaust firings per revolution share one coherent phase.
    exhaust=np.zeros_like(t)
    for n,amp,offset in [(1,.67,.12),(2,.33,.80),(3,.23,1.62),(4,.16,1.0),
                         (5,.12,2.34),(6,.083,.72),(7,.060,.18),(9,.033,1.90)]:
        exhaust += amp*np.sin(n*firing+offset+.018*n*rng_body)
    shiftgain=np.ones_like(t)
    blips=np.zeros_like(t)
    metal=np.zeros_like(t)
    data_mid=np.zeros_like(t)
    data_side=np.zeros_like(t)
    notes=[]

    def cue(frame,what,value,detail):
        notes.append([f'{frame/FPS:.6f}',frame,f'{frame//48+1}.{frame%48//12+1}',
                      what,value,detail])

    def age(frame):
        return np.mod(t-frame/FPS,PERIOD)

    for f in changes:
        a=age(f)
        upper=bool(data['gear'][f]>data['gear'][f-1])
        cut=event(a,.026 if upper else .017)
        shiftgain-= (.62 if upper else .21)*cut
        blips+= (.04 if upper else .28)*event(a,.037)*np.sin(firing+.28*np.sin(crank))
        metal+= .145*event(a,.018)*(.55*np.sin(TAU*1600*a)+.26*rng_fizz+.64*np.sin(TAU*206*a))
        cue(int(f),'upshift' if upper else 'downshift',f"{data['gear'][f-1]} to {data['gear'][f]}",
            'Torque cut and engagement' if upper else 'Matched throttle blip and tooth engagement')

    intake=(.030+.10*load)*(.64*rng_air+.36*rng_body)*(.7+.3*np.cos(firing-1.0))
    # Smoother turbo behaviour from a circular low-pass on the continuous load trace.
    lag=np.fft.irfft(np.fft.rfft(load[:COUNT])/(1+1j*TAU*FREQS*.12),n=COUNT)
    turbo, turbo_correction=phase(1180+780.*np.clip(lag,0,1)+2.1*sample(data['rpm'])/60)
    lag=np.tile(np.clip(lag,0,1),2)
    turbine=.032*lag**1.4*(np.sin(turbo)+.32*np.sin(2*turbo+.16*rng_air))
    harvest=np.maximum(-power,0.)
    deploy=np.maximum(power,0.)
    # Distinct generator switching cluster and loaded motor whine share crank order.
    electric = harvest*(.112*np.sin(8*crank+.32*np.sin(2*crank))
                        +.063*np.sin(16*crank+.45*np.sin(crank))+.017*rng_fizz)
    electric += deploy*(.102*np.sin(5*crank+.12*np.sin(crank))
                        +.041*np.sin(10*crank+.30)+.027*np.sin(15*crank+.88))
    machine_mid= (.20+.32*load)*shiftgain*exhaust + blips + intake + electric
    machine_mid+= (.074+.052*load)*np.sin(crank)+.038*np.sin(.5*crank-.31)
    machine_mid=.78*np.tanh(1.25*(machine_mid*shift_window+turbine))
    machine_side=.026*load*rng_air + .010*lag*np.sin(turbo+.64) + .016*power*np.cos(10*crank)*shift_window

    scrub=np.clip(abs(get('ay_g'))/2.57,0,1)
    mech_mid=metal + .058*speed_unit*rng_low + .018*speed_unit*rng_body
    mech_mid+=.033*speed_unit*(.62+.38*np.cos(road_phase))**5*(rng_low+.31*rng_body)
    mech_mid+= .038*scrub**2*(rng_body+.42*rng_fizz)+.018*brake*rng_air
    mech_side=.022*speed_unit*rng_body+.022*scrub**2*rng_air
    latch_mid=np.zeros_like(t)
    latch_side=np.zeros_like(t)
    for f,front in [(48,True),(49,False),(252,True),(253,False)]:
        a=age(f)
        ring=(.66*np.sin(TAU*(1160 if front else 795)*a)+.31*np.sin(TAU*1960*a)
              +.38*rng_fizz)
        click=.29*event(a,.016,.00065)*ring+.11*event(a,.045)*np.sin(TAU*(208 if front else 147)*a)
        mech_mid+=click
        mech_side+=click*(.14 if front else -.14)
        latch_mid+=click
        latch_side+=click*(.14 if front else -.14)
        axis='front' if front else 'rear'
        cue(f,axis+' actuator',f"{data[axis+'_flap_deg'][f]:.2f} deg",axis.capitalize()+' actuation transient')
    a=age(48)
    mech_mid+=.17*event(a,.062)*(.8*rng_air+.55*np.sin(TAU*310*a))
    cue(48,'brake bite',f"{data['brake'][48]:.4f}",'Friction contact and pressure onset')
    a=age(0)
    mech_mid+=.34*event(a,.075,.003)*np.sin(TAU*(51*a+2.6*(1-np.exp(-a/.030))))
    cue(0,'downbeat',f"{data['rpm'][0]:.0f} rpm",'Centred low pulse at loop head')
    for f,word,hz in [(24,'superclip',1120),(60,'section opens',1410),*section_cues(),
                      (120,'telemetry changes',1150),
                      (150,'apex',1280),(180,'power path',1540),
                      (252,'straight mode',1320),(276,'store trace',1120)]:
        a=age(f)
        tick=event(a,.019,.0015)*(.78*np.sin(TAU*hz*a)+.22*np.sin(TAU*hz*1.5*a))
        data_mid+=.073*tick
        data_side+=.009*tick
        cue(f,word,f"{data['ers_kw'][f]:+.2f} kW",'Telemetry transition' if word!='section scan' else 'Short scan readout pulse')
    cue(210,'exit deploy',f"{data['ers_kw'][210]:+.2f} kW",'Motor switching tone follows rear drive')
    cue(335,'straight taper',f"{data['ers_kw'][335]:+.2f} kW",'Assist has eased with rising road speed')
    cue(336,'clean return',f"{data['speed_kph'][336]:.2f} km/h",'Final camera section with continuous machine bed')
    stems=dict(machine=centered(machine_mid,machine_side),
               mechanics=centered(mech_mid,mech_side),data=centered(data_mid,data_side))
    # A pulse reads against the machine locally. Set its strongest peak 18 dB below
    # the machine peak; the sparse data stem has a much lower whole-file RMS.
    stems['data']*=np.max(abs(stems['machine']))*10**(-18/20)/np.max(abs(stems['data']))
    deltas=dict(crank_hz=crank_correction,turbo_hz=turbo_correction,
                strip_crossing_hz=road_correction)
    return stems,sorted(notes,key=lambda n:n[1]),deltas,centered(latch_mid,latch_side)


def main():
    out=ROOT/'deliver'/'audio'
    out.mkdir(exist_ok=True,parents=True)
    board=ROOT/'board'
    data=np.load(ROOT/'sim'/'cycle.npz')
    doc=json.loads((ROOT/'sim'/'physics.json').read_text())
    stems,notes,deltas,latches=synth(data,doc)
    with (ROOT/'deliver'/'cues.csv').open('w',newline='',encoding='utf-8') as file:
        writer=csv.writer(file)
        writer.writerow(['time','frame','bar.beat','event','sim value','what'])
        writer.writerows(notes)
    mix=sum(stems.values())
    with tempfile.TemporaryDirectory(dir=out) as temp:
        ref=Path(temp)/'premaster.wav'
        # Adjust the two genuine linkage strikes until their measured crest leaves
        # the requested headroom at programme loudness. The continuous bed is fixed.
        lo,hi=0.,12.
        for _ in range(10):
            accent=(lo+hi)*.5
            trial=mix+accent*latches
            pcm24(ref,trial*.8/np.max(abs(trial)))
            trial_stats=ff_stats(ref)
            crest=trial_stats['true_peak_dbtp']-trial_stats['lufs']
            if abs(crest-12.4)<.035:
                break
            if crest<12.4:
                lo=accent
            else:
                hi=accent
        stems['mechanics']+=accent*latches
        mix=sum(stems.values())
        trim=.80/max(abs(mix).max(),.80)
        pcm24(ref,mix*trim)
        target='loudnorm=I=-14:TP=-1.5:LRA=11'
        first=ff(['-i',ref,'-af',target+':print_format=json','-f','null','-'])
        measured=json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',first)[-1])
        params=''.join(':'+opt+'='+measured[key] for opt,key in
                       [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),
                        ('measured_thresh','input_thresh'),('offset','target_offset')])
        second=ff(['-i',ref,'-af',target+params+':linear=true:print_format=json',
                   '-ar',RATE,'-c:a','pcm_s24le',out/'mix.wav'])
        normal=json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',second)[-1])
    if normal['normalization_type']!='linear':
        raise RuntimeError('Master needs dynamic limiting. Rebalance the synthesis crest factor.')
    mastered=read24(out/'mix.wav')
    trim_db=min(-14.-float(normal['output_i']),-1.55-float(normal['output_tp']))
    pcm24(out/'mix.wav',mastered*10**(trim_db/20))
    mastered=read24(out/'mix.wav')
    gain=float(np.sum(mix*mastered)/np.sum(mix**2))
    audit=dict(sample_rate=RATE,channels=2,bit_depth=24,samples_per_channel=COUNT,seconds=PERIOD,
               synthesis='Continuous two-period synthesis, second period retained; circular noise and control smoothing.',
               phase_closure_frequency_adjustment=deltas,mastering=normal,measured_input=measured,
               post_measurement_trim_db=trim_db,
               actuator_latch_gain_db=20*math.log10(1+accent),
               ebur128_stereo=ff_stats(out/'mix.wav'),ebur128_mono=ff_stats(out/'mix.wav',True))
    for name,samples in stems.items():
        pcm24(out/(name+'.wav'),samples*gain)
    recombined=sum(read24(out/(name+'.wav')) for name in stems)
    audit['stem_sum_error_peak']=float(np.max(abs(mastered-recombined)))
    audit['master_gain_db']=20*math.log10(gain)
    audit['data_peak_relative_to_machine_db']=20*math.log10(np.max(abs(stems['data']))/np.max(abs(stems['machine'])))
    audit['side_below_200hz_relative_to_mid_db']=20*math.log10(
        np.linalg.norm(np.fft.rfft(mastered[:,0]-mastered[:,1])[FREQS<200])/
        np.linalg.norm(np.fft.rfft(mastered[:,0]+mastered[:,1])[FREQS<200]))
    edge=mastered[0]-mastered[-1]
    audit['seam_sample_step']=edge.tolist()
    audit['ordinary_step_p99']=np.quantile(abs(np.diff(mastered,axis=0)),.99,axis=0).tolist()
    assert np.max(abs(edge))<max(audit['ordinary_step_p99'])
    assert audit['stem_sum_error_peak']<1e-4 and abs(audit['ebur128_stereo']['lufs']+14)<.11
    assert -1.7<=audit['ebur128_stereo']['true_peak_dbtp']<=-1.5
    assert audit['side_below_200hz_relative_to_mid_db']<-90
    (board/'sound-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(json.dumps(audit,indent=2))


if __name__=='__main__':
    main()
