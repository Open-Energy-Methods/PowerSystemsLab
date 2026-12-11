"""Generator-loss / priority load control sensitivity; not OEM protection settings."""
import json, math
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from generator_restoration import demand_components, CAP,S,BASE,CHARGE_DC_MW,CHARGE_EFF,KI,KAW

UPS,COOL,BAT=(v/2 for v in demand_components())
INITIAL=BASE+2*(UPS+COOL+CHARGE_DC_MW/CHARGE_EFF)
END=BASE+UPS+COOL
HORIZON=90.
FLOOR=49.;CEILING=51.;STOP=40.;RESERVE=.05
POLICIES=('charge_only','battery_only','direct_priority','bridge5','bridge15','bridge30')

def plan(policy,cap):
    # All policies first inhibit both battery chargers. The surviving generator
    # supplies the critical block after planned shutdown of the low-priority one.
    if policy=='charge_only':return (BASE+2*(COOL+UPS),0.,3.,math.inf)
    if policy=='battery_only':return (BASE+2*COOL+UPS,BAT,3.,math.inf)
    if policy=='direct_priority':return (END,0.,1.5,0.)
    # Retain both cooling loads until low-priority shutdown; cap critical
    # UPS input to the remaining budget. Linear split of full-load battery
    # power is an assumption, not proven converter capability.
    budget=max(0.,min(UPS,cap*(1-RESERVE)-BASE-2*COOL))
    return (BASE+2*COOL+budget,BAT*(2-budget/UPS),3.,float(policy[6:]))

def rhs(y,load,H,T,R,cap):
    w,pm,bias,e=y.T
    raw=bias-w/R;cmd=np.clip(raw,0,cap/CAP)
    mismatch=CAP*pm-load
    return np.column_stack((mismatch/(2*H*S),(cmd-pm)/T,-KI*w+KAW*(cmd-raw),mismatch))

def initial(n):
    y=np.zeros((n,4));y[:,1:3]=INITIAL/(2*CAP);return y

def uf_cross(H,T,R,cap):
    # First crossing, not sustained frequency relay or real sensing. The
    # crossing is independently located by adaptive integration of pre-action state.
    def f(t,y):return rhs(y[None,:],INITIAL,H,T,R,cap)[0]
    def event(t,y):return 50*(1+y[0])-49.5
    event.direction=-1;event.terminal=True
    r=solve_ivp(f,(0,2),initial(1)[0],events=event,rtol=1e-11,atol=1e-13,max_step=.005,method='DOP853')
    assert r.success and len(r.t_events[0])==1
    return float(r.t_events[0][0])

def cases():
    rows=[]
    for H,T,R,c in product((1.5,3.),(.2,.6,1.),(.03,.05),(.95,1.)):
        cap=CAP*c;cross=uf_cross(H,T,R,cap)
        for trigger,delay,policy in product(('trip','uf'),(.02,.08,.2),POLICIES):
            detect=0. if trigger=='trip' else math.ceil(cross*100-1e-10)/100
            rows.append(dict(H=H,T=T,R=R,capacity_mw=cap,trigger=trigger,delay_s=delay,uf_cross_s=cross,action_s=round(detect+delay,2),policy=policy))
    return rows

def simulate(rows,dt=.01,trace_indices=()):
    n=len(rows);y=initial(n)
    H,T,R,cap,action=[np.array([r[k] for r in rows]) for k in ('H','T','R','capacity_mw','action_s')]
    plans=[plan(r['policy'],r['capacity_mw']) for r in rows]
    pl,bat,it,duration=np.array(plans).T;end=action+duration
    # Direct priority has duration 0, so post-action load is END. Infinite
    # policies never transition to the final one-block load.
    low=np.full(n,50.);high=low.copy();active=np.ones(n,bool);stop=np.full(n,np.nan)
    energy=np.zeros(n);unserved=np.zeros(n);residual=np.zeros(n);max_power=np.zeros(n)
    traces={i:[] for i in trace_indices}
    for j in range(round(HORIZON/dt)):
        t=j*dt;mid=t+dt/2
        after=mid>=action;finished=mid>=end
        load=np.where(after,np.where(finished,END,pl),INITIAL)
        battery=np.where(after & ~finished,bat,0.)
        served=np.where(after,np.where(finished,1.5,it),3.)
        k1=rhs(y,load,H,T,R,cap);k2=rhs(y+dt*k1/2,load,H,T,R,cap)
        k3=rhs(y+dt*k2/2,load,H,T,R,cap);k4=rhs(y+dt*k3,load,H,T,R,cap)
        y+=dt*(k1+2*k2+2*k3+k4)/6*active[:,None]
        energy+=battery*dt*active;unserved+=(3-served)*dt*active
        f=50*(1+y[:,0]);low=np.minimum(low,f);high=np.maximum(high,f)
        residual=np.maximum(residual,abs(2*H*S*y[:,0]-y[:,3]))
        max_power=np.maximum(max_power,CAP*y[:,1])
        fail=active & (f<=STOP);stop[fail]=t+dt;active[fail]=False
        if (j+1)%round(.1/dt)==0:
            for i in trace_indices:
                traces[i].append(dict(t_s=t+dt,hz=float(f[i]),load_mw=float(load[i]),active=bool(active[i])))
    out=[]
    for i,r in enumerate(rows):
        assert residual[i]<1e-8 and max_power[i]<=cap[i]+1e-8
        final_load=END if math.isfinite(end[i]) else pl[i]
        freq=float(50*(1+y[i,0]))
        if active[i]:
            expected=bat[i]*min(duration[i],HORIZON-action[i])
            assert abs(energy[i]-expected)<1e-7
        flags=dict(stopped=not bool(active[i]),nadir=bool(low[i]<FLOOR),peak=bool(high[i]>CEILING),
          final_frequency=not bool(active[i]) or abs(freq-50)>.05,
          final_balance=bool(not bool(active[i]) or abs(CAP*y[i,1]-final_load)>.005),
          reserve=bool(final_load>cap[i]*(1-RESERVE)+1e-10))
        out.append(dict(r,final_load_mw=float(final_load),reserve_mw=float(cap[i]-final_load),
          nadir_hz=float(low[i]),peak_hz=float(high[i]),final_hz=freq if active[i] else None,
          stopped_s=None if active[i] else float(stop[i]),battery_kwh=float(energy[i]/3.6),unserved_it_kwh=float(unserved[i]/3.6),
          battery_energy_scope='full horizon' if active[i] else 'truncated at model stop',
          residual_mws=float(residual[i]),flags=flags,pass_screen=not any(flags.values())))
    return out,traces

def reference(r):
    # Independent adaptive integration, exact predeclared event boundaries.
    p,b,it,d=plan(r['policy'],r['capacity_mw']);a=r['action_s'];end=a+d
    segments=[(0,a,INITIAL),(a,min(end,HORIZON),p)]
    if end<HORIZON:segments.append((end,HORIZON,END))
    y=initial(1)[0];low=high=50.
    for start,finish,load in segments:
        if finish<=start:continue
        def f(t,z):return rhs(z[None,:],load,r['H'],r['T'],r['R'],r['capacity_mw'])[0]
        def event(t,z):return 50*(1+z[0])-STOP
        event.direction=-1;event.terminal=True
        sol=solve_ivp(f,(start,finish),y,method='DOP853',rtol=1e-10,atol=1e-12,max_step=.03,events=event,dense_output=True)
        assert sol.success
        times=np.linspace(start,sol.t[-1],max(2,math.ceil((sol.t[-1]-start)/.002)+1))
        freq=50*(1+sol.sol(times)[0]);low=min(low,float(min(freq)));high=max(high,float(max(freq)));y=sol.y[:,-1]
        if len(sol.t_events[0]):return dict(stop_s=float(sol.t_events[0][0]),nadir_hz=STOP,final_hz=None)
    return dict(stop_s=None,nadir_hz=low,final_hz=float(50*(1+y[0])))

def run():
    rs=cases();assert len(rs)==864
    ids=[i for i,r in enumerate(rs) if r['H']==1.5 and r['T']==.6 and r['R']==.03 and r['capacity_mw']==2.5 and r['trigger']=='trip' and r['delay_s']==.02]
    a,traces=simulate(rs,trace_indices=ids);b,_=simulate(rs,.005)
    changed=sum(x['pass_screen']!=y['pass_screen'] for x,y in zip(a,b))
    # stopped trajectories have grid-quantized terminal f; compare stop time instead.
    dif=max(abs(x['nadir_hz']-y['nadir_hz']) for x,y in zip(a,b) if x['stopped_s'] is None and y['stopped_s'] is None)
    stoperr=max(abs(x['stopped_s']-y['stopped_s']) for x,y in zip(a,b) if x['stopped_s'] is not None and y['stopped_s'] is not None)
    stopchanges=sum((x['stopped_s'] is None)!=(y['stopped_s'] is None) for x,y in zip(a,b))
    assert dif<.005 and stoperr<.011 and stopchanges==0
    refs=[]
    for i in ids:
        q=reference(rs[i]);x=a[i]
        assert (q['stop_s'] is None)==(x['stopped_s'] is None)
        err=abs(q['stop_s']-x['stopped_s']) if q['stop_s'] is not None else abs(q['nadir_hz']-x['nadir_hz'])
        assert err<(.011 if q['stop_s'] is not None else .005)
        if q['final_hz'] is not None:assert abs(q['final_hz']-x['final_hz'])<.001
        refs.append(dict(policy=x['policy'],reference=q,error=float(err)))
    summaries=[]
    for c,trigger,delay,policy in product((2.375,2.5),('trip','uf'),(.02,.08,.2),POLICIES):
        rows=[x for x in a if x['capacity_mw']==c and x['trigger']==trigger and x['delay_s']==delay and x['policy']==policy]
        assert len(rows)==12
        summaries.append(dict(capacity_mw=c,trigger=trigger,delay_s=delay,policy=policy,passed=sum(x['pass_screen'] for x in rows),stopped=sum(x['stopped_s'] is not None for x in rows),
           worst_nadir_hz=max(STOP,min(x['nadir_hz'] for x in rows)),max_battery_kwh=max(x['battery_kwh'] for x in rows),max_unserved_it_kwh=max(x['unserved_it_kwh'] for x in rows),reserve_mw=rows[0]['reserve_mw']))
    robust=[x for x in summaries if x['passed']==12]
    return dict(classification='bounded coherent-bus sensitivity; battery service conditional, not actual UPS or generator protection',
      initial_mw=INITIAL,critical_block_mw=END,charge_only_mw=plan('charge_only',CAP)[0],battery_only_mw=plan('battery_only',CAP)[0],
      cases=len(rs),passed=sum(x['pass_screen'] for x in a),step_max_nadir_error_hz=dif,step_max_stop_error_s=stoperr,step_stop_changes=stopchanges,step_pass_changes=changed,
      robust=robust,summaries=summaries,references=refs,examples=[a[i] for i in ids],rows=a,traces={str(i):v for i,v in traces.items()})

def main():
    d=run();Path('generator-contingency-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('rows','traces')},indent=2,allow_nan=False))
if __name__=='__main__':main()
