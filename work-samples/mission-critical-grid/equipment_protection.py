"""Bounded engineering screening, not actual equipment selection or relay settings."""
import math
import json
from pathlib import Path
from campus import inputs
from literature_sensitivity import equipment
from utility_fault_screen import independent

def current_a(mva,kv):
    if mva<=0 or kv<=0:raise ValueError('positive rating and voltage required')
    return mva*1000/(math.sqrt(3)*kv)

def inverse_time(i,pickup,tms):
    if min(pickup,tms)<=0 or i<0:raise ValueError('invalid relay input')
    if i<=pickup:return math.inf
    return .14*tms/math.expm1(.02*math.log(i/pickup))

def fixed_field(m,t):
    # Educational no-load resistance-free symmetrical current, not fitted to OEM.
    base=current_a(m['base_mva'],m['voltage_kv'])
    return base*(1/m['xd']+(1/m['xdp']-1/m['xd'])*math.exp(-t/m['tdp_s'])+(1/m['xdpp']-1/m['xdp'])*math.exp(-t/m['tdpp_s']))

def integrate(m,pickup,tms,dt=.0001,duration=2.):
    # Instantaneous reset, midpoint integration; stop on first trip.
    progress=0.;peak=0.;trip=None
    for j in range(math.ceil(duration/dt)):
        h=min(dt,duration-j*dt);i=fixed_field(m,j*dt+h/2)
        T=inverse_time(i,pickup,tms)
        if math.isinf(T):progress=0.
        else:
            old=progress;progress+=h/T
            if progress>=1:trip=j*dt+(1-old)*T;peak=1.;break
        peak=max(peak,progress)
    return dict(trip_s=trip,max_progress=peak)

def run():
    a=inputs();e=equipment();m=e['alternator'];u=e['ups']
    hv=current_a(a['hv_transformer']['mva'],20);lv=current_a(a['lv_transformer']['mva'],.4)
    ups=current_a(u['rating_kva']/1000,.4)
    utility_max=1000*independent(a,'lv','max');utility_min=1000*independent(a,'lv','min')
    # Hypothetical ratings only; comparison to balanced initial current is not Icu approval.
    candidates=[dict(rating_a=x,margin_a=x-hv,passes_nameplate_only=x>=hv) for x in (630,1250,1600)]
    lv_frames=[dict(rating_a=x,margin_a=x-lv,passes_nameplate_only=x>=lv) for x in (3200,4000,5000)]
    fault_classes=[dict(hypothetical_rating_ka=k,margin_ka=k-utility_max/1000,passes_initial_current_only=k>=utility_max/1000) for k in (50,65,85)]
    # Separate hypothetical same-current radial relay pair, ideal CT, no breaker time.
    # Deliberately not connected to the campus or OEM relay.
    coordination=[]
    for i in (3000,5000,10000,20000,40000):
        down=inverse_time(i,2500,.1);up=inverse_time(i,2500,.2)
        coordination.append(dict(current_a=i,down_s=down,up_s=up,interval_s=up-down,meets_assumed_0p3s=up-down>=.3))
    # Illustrate dependence on waveform using fixed-field model only.
    dec=integrate(m,2500,.1);fine=integrate(m,2500,.1,dt=.00005)
    assert abs(dec['max_progress']-fine['max_progress'])<.001
    assert (dec['trip_s'] is None)==(fine['trip_s'] is None)
    if dec['trip_s'] is not None: assert abs(dec['trip_s']-fine['trip_s'])<1e-5
    gen_initial=fixed_field(m,0.);gen_fixed_inf=current_a(m['base_mva'],m['voltage_kv'])/m['xd']
    # UPS values are discrete capability table entries, NOT guaranteed minima or a waveform.
    samples=[dict(time_ms=t,normal_a=n,battery_a=b,normal_above_illustrative_pickup=n>2500,battery_above_illustrative_pickup=b>2500) for t,n,b in zip(u['inverter_3ph_bypass_unavailable']['time_ms'],u['inverter_3ph_bypass_unavailable']['normal_a'],u['inverter_3ph_bypass_unavailable']['battery_a'])]
    return dict(classification='educational rating and protection screens; no actual settings or equipment approval',
        mv_incomer_a=hv,lv_transformer_a=lv,ups_rated_output_a=ups,
        mv_candidates=candidates,lv_frames=lv_frames,utility_initial_max_a=utility_max,utility_initial_min_a=utility_min,lv_fault_rating_screen=fault_classes,
        generic_relay_coordination=coordination,
        generator=dict(initial_a=gen_initial,fixed_field_asymptote_a=gen_fixed_inf,oem_sustained_a=m['sustained_3ph_ka']*1000,
        constant_initial_trip_s=inverse_time(gen_initial,2500,.1),fixed_field_integrated=dec,fine_dt_integrated=fine),
        ups_discrete_samples=samples,ups_battery_500ms_to_rated_ratio=samples[3]['battery_a']/ups)

if __name__=='__main__':
    d=run();s=json.dumps(d,indent=2,allow_nan=False);Path('equipment-protection-screen.json').write_text(s+'\n');print(s)
