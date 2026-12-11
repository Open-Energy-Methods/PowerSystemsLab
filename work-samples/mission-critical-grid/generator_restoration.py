"""Synthetic coherent-bus load restoration, not identified OEM controllers."""
import json
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from campus import inputs
from literature_sensitivity import equipment

RAMP=(1,3,5,10,20,30)
MODES=('droop','frequency_integral','frequency_and_share')
# 1500 kW Galaxy VX 400 V, 990-5850N-001 pp56-57.
CHARGE_DC_MW=.180
CHARGE_EFF=.95 # assumed AC-to-battery
COOLING_RAMP=2.
UPS_START=3.
CHARGE_RAMP=2.
KI=1.5;KSH=.7;KAW=2.
HORIZON=90.
CAP=2.5;S=3.125
BASE=.4
def demand_components():
    a=inputs();e=equipment()
    it=2*a['it_mw_per_block']
    return it/e['ups']['normal_efficiency']['1.0'],2*(a['cooling_mw_per_block']+a['aux_mw_per_block']),it/e['ups']['battery_efficiency']['1.0']

def cases():
    return [dict(H=h,T=t,droop=d,mode=m,ramp=r,charge_delay=delay)
            for h,t,d,m,r,delay in product((1.5,3.),(.2,.6,1.),((.03,.03),(.03,.05)),MODES,RAMP,(0,10))]

def parameters(rows):
    return dict(H=np.array([r['H'] for r in rows]),T=np.array([r['T'] for r in rows]),
       droop=np.array([r['droop'] for r in rows]),ramp=np.array([r['ramp'] for r in rows]),
       delay=np.array([r['charge_delay'] for r in rows]),
       integral=np.array([r['mode']!='droop' for r in rows]),share=np.array([r['mode']==MODES[-1] for r in rows]))

def loads(t,c):
    ups,cool,bat=demand_components()
    f=np.clip((t-UPS_START)/c['ramp'],0,1)
    g=np.clip((t-1)/COOLING_RAMP,0,1)
    q=np.clip((t-UPS_START-c['ramp']-c['delay'])/CHARGE_RAMP,0,1)
    return BASE+cool*g+ups*f+2*CHARGE_DC_MW/CHARGE_EFF*q,bat*(1-f)

def initial(n):
    # states w, two mechanical powers in units of rated kW, two bias
    # references, integrated power imbalance (MWs), battery energy (MWs)
    y=np.zeros((n,7));y[:,1:5]=BASE/(2*CAP)
    return y

def rhs(t,y,c):
    w=y[:,0];pm=y[:,1:3];bias=y[:,3:5]
    pl,bat=loads(t,c)
    raw=bias-w[:,None]/c['droop'];cmd=np.clip(raw,0,1)
    # Back-calculation antiwindup. Sharing uses mechanical power proxy,
    # not measured electrical kW. Capacity weighting unnecessary for equal ratings.
    bdot=(-KI*w[:,None]+KAW*(cmd-raw))*c['integral'][:,None]+KSH*(pm.mean(axis=1)[:,None]-pm)*c['share'][:,None]
    imbalance=CAP*pm.sum(axis=1)-pl
    return np.column_stack((imbalance/(4*S*c['H']),(cmd-pm)/c['T'][:,None],bdot,imbalance,bat))

def simulate(rows,dt=.02,trace_indices=()):
    c=parameters(rows);n=len(rows);y=initial(n)
    low=np.full(n,50.);high=low.copy();sharemax=np.zeros(n);energy_error=np.zeros(n);pm_max=np.zeros(n);traces={i:[] for i in trace_indices}
    for j in range(round(HORIZON/dt)+1):
        t=j*dt
        if j:
            t0=t-dt
            k1=rhs(t0,y,c);k2=rhs(t0+dt/2,y+dt*k1/2,c);k3=rhs(t0+dt/2,y+dt*k2/2,c);k4=rhs(t,y+dt*k3,c)
            y+=dt*(k1+2*k2+2*k3+k4)/6
        f=50*(1+y[:,0]);low=np.minimum(low,f);high=np.maximum(high,f)
        sharemax=np.maximum(sharemax,abs(y[:,1]-y[:,2]))
        energy_error=np.maximum(energy_error,abs(4*S*c['H']*y[:,0]-y[:,5]))
        pm_max=np.maximum(pm_max,np.max(y[:,1:3],axis=1))
        if j%round(.1/dt)==0:
            pl,_=loads(t,c)
            for i in trace_indices:traces[i].append(dict(t_s=t,hz=float(f[i]),load_mw=float(pl[i]),pm_mw=(CAP*y[i,1:3]).tolist()))
    pl,_=loads(HORIZON,c);result=[]
    for i,r in enumerate(rows):
        freq=50*(1+y[i,0]);spread=abs(y[i,1]-y[i,2])
        battery=y[i,6]/3.6
        # exact integral of specified linear fraction, kWh
        ref=demand_components()[2]*(UPS_START+r['ramp']/2)/3.6
        assert abs(battery-ref)<1e-8
        assert energy_error[i]<1e-8 and pm_max[i]<=1+1e-8
        flags=dict(nadir=bool(low[i]<49),overfrequency=bool(high[i]>51),steady_frequency=bool(abs(freq-50)>.05),sharing=bool(spread>.01),power_balance=bool(abs(CAP*sum(y[i,1:3])-pl[i])>.005))
        result.append(dict(r,nadir_hz=float(low[i]),peak_hz=float(high[i]),final_hz=float(freq),
            final_pm_mw=(CAP*y[i,1:3]).tolist(),final_share_spread_pu=float(spread),max_share_spread_pu=float(sharemax[i]),battery_kwh=float(battery),end_load_mw=float(pl[i]),full_charge_time_s=UPS_START+r['ramp']+r['charge_delay']+CHARGE_RAMP,
            balance_residual_mws=float(energy_error[i]),flags=flags,pass_screen=not any(flags.values())))
    return result,traces

def compare_reference(rows,results):
    out=[]
    for i in range(len(rows)):
        r=rows[i];c=parameters([r])
        # independent adaptive integrator, sample at 10 ms for nadir/final.
        ts=np.linspace(0,HORIZON,9001)
        sol=solve_ivp(lambda t,y:rhs(t,y[None,:],c)[0],(0,HORIZON),initial(1)[0],t_eval=ts,method='DOP853',rtol=1e-10,atol=1e-12,max_step=.1)
        assert sol.success
        freq=50*(1+sol.y[0]);e=abs(min(freq)-results[i]['nadir_hz'])
        end=abs(freq[-1]-results[i]['final_hz']);share=abs(abs(sol.y[1,-1]-sol.y[2,-1])-results[i]['final_share_spread_pu'])
        assert e<.003 and end<.001 and share<1e-5
        out.append(dict(parameters=r,nadir_error_hz=float(e),final_error_hz=float(end),share_error_pu=float(share)))
    return out

def run():
    rs=cases();assert len(rs)==432
    # Trace the slow / low inertia mismatched case across three ramp-in controls.
    ix=[i for i,r in enumerate(rs) if r['H']==1.5 and r['T']==1. and r['droop']==(.03,.05) and r['ramp'] in (1,10) and r['charge_delay']==10]
    result,traces=simulate(rs,trace_indices=ix)
    # Cross-check 12 representatives, including fast/slow response and abrupt/ramped cases.
    ids=[i for i,r in enumerate(rs) if r['mode'] in ('droop','frequency_and_share') and r['H'] in (1.5,3.) and r['T']==1. and r['droop']==(.03,.05) and r['ramp'] in (1,10,30) and r['charge_delay']==10]
    assert len(ids)==12
    native=compare_reference([rs[i] for i in ids],[result[i] for i in ids])
    # paired step-refinement for every row, not just selected adaptive references.
    fine,_=simulate(rs,dt=.01)
    err=max(abs(a['nadir_hz']-b['nadir_hz']) for a,b in zip(result,fine))
    changed=sum(a['pass_screen']!=b['pass_screen'] for a,b in zip(result,fine))
    assert err<.003
    summaries=[]
    for m,r,d in product(MODES,RAMP,(0,10)):
        x=[v for v in result if v['mode']==m and v['ramp']==r and v['charge_delay']==d]
        assert len(x)==12
        summaries.append(dict(mode=m,ramp=r,charge_delay=d,cases=len(x),passed=sum(v['pass_screen'] for v in x),worst_nadir=min(v['nadir_hz'] for v in x),worst_peak=max(v['peak_hz'] for v in x),max_final_frequency_error=max(abs(v['final_hz']-50) for v in x),max_final_sharing_error=max(v['final_share_spread_pu'] for v in x),battery_kwh=x[0]['battery_kwh'],full_charge_time_s=x[0]['full_charge_time_s']))
    robust=[x for x in summaries if x['passed']==12]
    frontier=[x for x in robust if not any(z['battery_kwh']<=x['battery_kwh']+1e-8 and z['full_charge_time_s']<=x['full_charge_time_s'] and z['worst_nadir']>=x['worst_nadir'] and (z['battery_kwh']<x['battery_kwh']-1e-8 or z['full_charge_time_s']<x['full_charge_time_s'] or z['worst_nadir']>x['worst_nadir']) for z in robust if z!=x)]
    return dict(classification='synthetic generic controls and assumed UPS input ramp; not OEM controller validation',cases=len(rs),passed=sum(x['pass_screen'] for x in result),summaries=summaries,robust=robust,frontier=frontier,step_max_nadir_error_hz=err,step_classification_changes=changed,reference=native,examples=[result[i] for i in ix],rows=result,traces={str(i):t for i,t in traces.items()})

def main():
    d=run();Path('generator-restoration-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('rows','traces')},indent=2,allow_nan=False))
if __name__=='__main__':main()
