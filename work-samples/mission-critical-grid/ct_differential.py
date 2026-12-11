"""Synthetic single-phase, ratio/phase-compensated differential study.
No OEM relay algorithm, actual CT selection, hysteresis or full transformer model.
"""
import cmath
import math
import json
from itertools import product
from pathlib import Path
ROOT=Path(__file__).parent
W=2*math.pi*50
def im(flux,knee,L=10.,Ls=.002):
    if abs(flux)<=knee:return flux/L
    return math.copysign(knee/L+(abs(flux)-knee)/Ls,flux)

def step(flux,u,R,knee,h,L=10.,Ls=.002):
    # Backward Euler: x+h R im(x)=old+h R u, exact piecewise inverse.
    q=flux+h*R*u
    if abs(q)<=knee*(1+h*R/L):x=q/(1+h*R/L)
    else:x=math.copysign((abs(q)+h*R*knee*(1/Ls-1/L))/(1+h*R/Ls),q)
    sec=u-im(x,knee,L,Ls)
    assert abs(x-flux-h*R*sec)<1e-10
    return x,sec

def phasor(samples,h,harmonic=1):
    return math.sqrt(2)/len(samples)*sum(v*cmath.exp(-1j*harmonic*W*h*j) for j,v in enumerate(samples))

def differential(a,b,slope,pickup=1.):
    # Opposite polarity for through current, sum restraint, generic comparator.
    op=abs(a+b);rest=abs(a)+abs(b)
    return dict(operate_a=op,restraint_a=rest,asserted=op>max(pickup,slope*rest))

def simulate(ik,tau,R,knee,initial_fraction,theta,h=.000025):
    n=round(.02/h);stride=round(.001/h);N=round(.1/h)
    assert math.isclose(n*h,.02) and math.isclose(stride*h,.001)
    flux=initial_fraction*knee;ideal=[];meas=[];sat=None;max_error=0.;trace=[];windows=[]
    for j in range(1,N+1):
        t=j*h
        u=math.sqrt(2)*ik/800*(math.sin(W*t+theta)-math.sin(theta)*math.exp(-t/tau))
        flux,s=step(flux,u,R,knee,h)
        ideal.append(u);meas.append(s)
        if abs(flux)>knee and sat is None:sat=t
        max_error=max(max_error,abs(u-s))
        if j%stride==0:trace.append(dict(t_ms=t*1000,ideal_a=u,measured_a=s,flux_vs=flux))
        if j>=n and j%stride==0:
            a=phasor(ideal[-n:],h);b=-phasor(meas[-n:],h)
            low=differential(a,b,.30);high=differential(a,b,.75)
            windows.append(dict(t_ms=t*1000,**low,high_slope_asserted=high['asserted'],ratio=low['operate_a']/max(low['restraint_a'],1e-12)))
    return dict(saturation_ms=None if sat is None else sat*1000,max_instant_error_a=max_error,
        max_ratio=max(r['ratio'] for r in windows),low_asserted=any(r['asserted'] for r in windows),
        high_asserted=any(r['high_slope_asserted'] for r in windows),trace=trace,windows=windows)

def harmonic_cases(h=.000025):
    # Constructed one-ended signal, not actual inrush waveform or relay.
    n=round(.02/h);out=[]
    for kind,ratio in [('internal_fundamental',0.),('synthetic_inrush_low_h2',.05),('synthetic_inrush_high_h2',.25),('synthetic_internal_with_h2',.25)]:
        u=[math.sqrt(2)*20*(math.sin(W*h*j)+ratio*math.sin(2*W*h*j)) for j in range(n)]
        f=phasor(u,h);h2=abs(phasor(u,h,2))/abs(f)
        op=differential(f,0j,.30)
        blocked=h2>=.15
        out.append(dict(case=kind,h2_ratio=h2,unblocked_asserted=op['asserted'],simple_harmonic_block=blocked,asserted_after_block=op['asserted'] and not blocked))
    return out

def run():
    data=json.loads((ROOT/'EQUIPMENT_DUTY_NATIVE_RESULTS.json').read_text())
    row=next(r for r in data['normal_max'] if r['bus']=='B01-A-LV' and r['clearing_s']==.1)
    f=json.loads((ROOT/'W4_W5_NATIVE_RESULTS.json').read_text())
    imin=1000*next(r['native_ka'] for r in f['fault']['rows'] if r['outage'] is None and r['case']=='min' and r['bus']=='B01-A-LV')
    # Both amplitudes use max-case tau as a controlled sensitivity assumption.
    rows=[];examples={};diff=0.;changes=0
    for label,R,knee,rem,theta in product(('max','min'),(.1,.5,1.),(.2,.5,1.),(-.6,0.,.6),(0.,math.pi/2)):
        ik=row['ik_a'] if label=='max' else imin
        a=simulate(ik,row['tau_s'],R,knee,rem,theta);b=simulate(ik,row['tau_s'],R,knee,rem,theta,.0000125)
        err=abs(a['max_ratio']-b['max_ratio']);diff=max(diff,err)
        changed=a['low_asserted']!=b['low_asserted'] or a['high_asserted']!=b['high_asserted'];changes+=changed
        r=dict(case=label,R_ohm=R,knee_vs=knee,initial_fraction=rem,theta_rad=theta,**{k:v for k,v in a.items() if k not in ('trace','windows')},fine_max_ratio=b['max_ratio'],step_difference=err,classification_changed=changed)
        rows.append(r)
        if label=='max' and rem==-.6 and theta==math.pi/2 and knee==.2 and R in (.1,1.):
            examples[str(R)]=dict(parameters=r,trace=a['trace'],windows=a['windows'])
    assert len(rows)==108 and diff<.02
    # Classification changes are retained, not silently discarded.
    summary={str(R):dict(cases=sum(r['R_ohm']==R for r in rows),saturated=sum(r['R_ohm']==R and r['saturation_ms'] is not None for r in rows),
        low_asserted=sum(r['R_ohm']==R and r['low_asserted'] for r in rows),high_asserted=sum(r['R_ohm']==R and r['high_asserted'] for r in rows)) for R in (.1,.5,1.)}
    return dict(classification='synthetic CT and generic differential element sensitivity; not OEM qualification',cases=len(rows),summary=summary,max_ratio_step_difference=diff,classification_changes=changes,rows=rows,examples=examples,harmonic_cases=harmonic_cases())

def main():
    d=run();Path('ct-differential-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('rows','examples')},indent=2))
    print('EXAMPLES',json.dumps({k:v['parameters'] for k,v in d['examples'].items()}))
if __name__=='__main__':main()
