"""Coherent isolated-bus active-power frequency sensitivity, not OEM controls."""
import json,math
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from campus import inputs
from literature_sensitivity import path_demand

def equilibrium(p0,cap,droop,target):
    # Solve clipped static droop balance, not isochronous frequency restoration.
    lo,hi=-.2,.2
    for _ in range(80):
        w=(lo+hi)/2
        if sum(np.clip(p0-cap*w/droop,0,cap))>target:lo=w
        else:hi=w
    w=(lo+hi)/2
    pm=np.clip(p0-cap*w/droop,0,cap)
    assert abs(sum(pm)-target)<1e-8
    return w,pm

def simulate(n,blocks,droop,H,T,staged,dt=.01):
    a=inputs();s=a['generator_candidate']['mva'];pmax=s*a['generator_candidate']['rated_pf']
    cap=np.full(n,pmax);p0=np.full(n,.4/n);droop=np.asarray(droop);M=2*H*n*s
    added=blocks*path_demand(a,1.)[0];target=.4+added
    if target>=sum(cap):raise ValueError('infeasible static demand')
    # First 1 s initialized exactly at 50 Hz; identical end demand in each schedule.
    stages=[(0.,1.,.4),(1.,3.,.4+added/2),(3.,30.,target)] if staged else [(0.,1.,.4),(1.,30.,target)]
    def f(y,pl):
        w=y[0];pm=y[1:1+n];cmd=np.clip(p0-cap*w/droop,0,cap)
        return np.r_[(sum(pm)-pl)/M,(cmd-pm)/T,sum(pm)-pl]
    y=np.r_[0.,p0,0.];z=y.copy();times=[];freq=[];fine=[];maxdiff=0.;balance=0.
    for start,end,pl in stages:
        count=round((end-start)/dt);ts=np.linspace(start,end,count+1)
        ref=solve_ivp(lambda t,y:f(y,pl),(start,end),z,t_eval=ts,method='DOP853',rtol=1e-10,atol=1e-12)
        assert ref.success
        for j,t in enumerate(ts):
            if j:
                h=ts[j]-ts[j-1];k1=f(y,pl);k2=f(y+h*k1/2,pl);k3=f(y+h*k2/2,pl);k4=f(y+h*k3,pl);y+=h*(k1+2*k2+2*k3+k4)/6
            maxdiff=max(maxdiff,abs(y[0]-ref.y[0,j])*50)
            balance=max(balance,abs(M*y[0]-y[-1]))
            times.append(float(t));freq.append(float(50*(1+y[0])));fine.append(float(50*(1+ref.y[0,j])))
        z=ref.y[:,-1]
    eq,ep=equilibrium(p0,cap,droop,target)
    assert maxdiff<.002 and balance<1e-8
    # Finite-horizon settling checked separately; no engineering failure discarded.
    return dict(n=n,blocks=blocks,droop=droop.tolist(),H_s=H,T_s=T,staged=staged,target_mw=target,
        nadir_hz=min(freq),max_hz=max(freq),nadir_time_s=times[freq.index(min(freq))],
        final_hz=freq[-1],static_hz=50*(1+eq),static_mw=ep.tolist(),final_mw=y[1:1+n].tolist(),
        max_frequency_difference_hz=maxdiff,energy_balance_residual_mws=balance,study_floor_pass=min(freq)>=49,
        trace=[dict(t_s=t,f_hz=v,reference_hz=r) for t,v,r in zip(times,freq,fine) if abs(t*10-round(t*10))<1e-8])

def run():
    rows=[];examples=[]
    groups=[(1,1,[.03]),(1,1,[.05])]+[(2,b,d) for b in (1,2) for d in ([.03,.03],[.05,.05],[.03,.05])]
    for (n,b,d),H,T,st in product(groups,(1.5,3.),(.2,.6,1.),(False,True)):
        r=simulate(n,b,d,H,T,st)
        if n==2 and b==2 and d==[.03,.03] and H==1.5 and T==.6:examples.append(r.copy())
        r.pop('trace');rows.append(r)
    assert len(rows)==96
    return dict(classification='coherent active-power droop sensitivity, not actual generator dynamics qualification',cases=len(rows),
        max_frequency_difference_hz=max(r['max_frequency_difference_hz'] for r in rows),
        max_energy_balance_residual_mws=max(r['energy_balance_residual_mws'] for r in rows),
        summary={str(n)+':'+str(b):{str(st):dict(cases=sum(r['n']==n and r['blocks']==b and r['staged']==st for r in rows),
          min_nadir_hz=min(r['nadir_hz'] for r in rows if r['n']==n and r['blocks']==b and r['staged']==st),
          floor_failures=sum(r['n']==n and r['blocks']==b and r['staged']==st and not r['study_floor_pass'] for r in rows)) for st in (False,True)} for n,b in ((1,1),(2,1),(2,2))},rows=rows,examples=examples)
def main():
    d=run();Path('generator-load-acceptance.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({**{k:v for k,v in d.items() if k not in ('rows','examples')},'examples':[{k:v for k,v in r.items() if k!='trace'} for r in d['examples']]},indent=2))
if __name__=='__main__':main()
