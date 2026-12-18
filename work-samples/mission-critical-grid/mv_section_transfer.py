"""Synthetic isolated MV-section loss and alternate-feed restoration. No hardware settings."""
import json
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from generator_contingency import UPS, COOL, BAT
from coupled_contingency import BGQ, COOLQ, UPQ, CH
from coupled_generator import XM, KP_V, KI_V, TE
from generator_restoration import BASE, KI, KAW
from generation_architecture import P0, Q0, P1, Q1

N=3
RATING=2.
SBASE=N*RATING/.8
TR=3.15
Z=(.01+1j*np.sqrt(.08**2-.01**2))/TR # 1 MVA base
HORIZON=60.
COOL_RAMP=2.
BAT_BUDGET=5. # assumed usable energy kWh, not equipment rating
COOL_BUDGET=10. # equivalent full-demand cooling interruption seconds; proxy only
POLICIES=tuple(product((0.,1.,3.,6.), ('parallel','cool_first','ups_first'), ('inhibit','resume')))
DELAYS=(.25,1.,3.)
VARIANTS=tuple(product((1.5,3.),(.2,1.),(.03,.05),(.02,.06),(.95,1.)))

def cases():
    return [dict(delay=d,ramp=r,order=o,charge=ch,H=h,T=t,R=R,link=l,derate=de)
            for d,(r,o,ch),(h,t,R,l,de) in product(DELAYS,POLICIES,VARIANTS)]

def parameters(rows):
    c={k:np.array([r[k] for r in rows]) for k in ('delay','ramp','H','T','R','link','derate')}
    c['order']=np.array([r['order'] for r in rows]);c['resume']=np.array([r['charge']=='resume' for r in rows])
    d=c['delay'];r=c['ramp'];o=c['order']
    c['ups_start']=d+np.where(o=='cool_first',COOL_RAMP,0.)
    c['cool_start']=d+np.where(o=='ups_first',r,0.)
    c['full']=np.maximum(c['ups_start']+r,c['cool_start']+COOL_RAMP)
    c['charge_start']=c['full']+5.
    return c

def ramp(t,start,duration):
    return np.where(duration==0,(t>=start).astype(float),np.clip((t-start)/np.maximum(duration,1e-12),0.,1.))

def schedule(t,c):
    """Failed block initially dead, alternate path closes only after isolation.
    Surviving block charger inhibited at the event (ideal assumed immediate action).
    All background load assigned half to each block, per PR13 topology screen.
    Both chargers optionally resume together after full restoration + 5 s."""
    connected=t>=c['delay']
    u=ramp(t,c['ups_start'],c['ramp']);g=ramp(t,c['cool_start'],COOL_RAMP)
    ch=c['resume']*ramp(t,c['charge_start'],2.)
    base=(BASE+1j*BGQ)/2
    ups=UPS*(1+1j*UPQ);cool=COOL+1j*COOLQ
    charger=CH/2*(1+1j*UPQ)*ch
    s0=base+ups+cool+charger
    s1=connected*base+ups*u+cool*g+charger
    return np.column_stack((s0,s1)),connected,u,g

def branch(m,s):
    b=m[:,None]-2*(Z*s.conjugate()).real
    disc=b*b-4*abs(Z*s)**2
    root=np.sqrt(np.maximum(disc,1e-12))
    v2=np.maximum((b+root)/2,1e-8)
    i2=abs(s)**2/v2
    send=s+Z*i2
    ds=-Z*i2/v2*.5*(1+b/root)
    return v2,i2,send,ds,disc

def network(e,s,c):
    """Common MV magnitude via Newton on squared voltage; distinct transformer
    constant-PQ branches individually follow their high-voltage roots."""
    x=(XM+c['link'])/SBASE
    m=np.maximum(e*e-2*x*s.imag.sum(axis=1),.3)
    for _ in range(5):
        _,_,send,ds,_=branch(m,s)
        a=send.sum(axis=1);da=ds.sum(axis=1)
        f=m+2*x*a.imag+x*x*abs(a)**2/m-e*e
        df=1+2*x*da.imag+x*x*(2*(a.conjugate()*da).real/m-abs(a)**2/m**2)
        m=np.clip(m-f/np.where(abs(df)>1e-10,df,1e-10),.08,4.)
    v2,i2,send,_,disc=branch(m,s)
    a=send.sum(axis=1)
    i=abs(a)/np.sqrt(m)
    gp=a+1j*c['link']/SBASE*i*i
    err=abs(m+2*x*a.imag+x*x*abs(a)**2/m-e*e)
    loss=(gp-s.sum(axis=1)).real
    branch_err=np.max(abs(v2+2*(Z*s.conjugate()).real+abs(Z*s)**2/v2-m[:,None]),axis=1)
    err=np.maximum(err,branch_err)
    ok=(err<1e-8)&np.all(disc>=0,axis=1)&(m>.25)&np.all(v2>.25,axis=1)&np.isfinite(i)
    return dict(mv=np.sqrt(m),lv=np.sqrt(v2),gp=gp,gen_i=i/SBASE,gen_mva=abs(gp)/SBASE,
                tr_i=np.sqrt(i2)/TR,tr_mva=abs(send)/TR,loss=loss,err=err,ok=ok)

def initial(c):
    # Pre-event: survivor carries its own block with charger, isolated second bank
    # supplies the other block. MV regulated at 1 pu including transformer loss.
    p=np.full(len(c['H']),complex(P0,Q0)/2)
    s=np.column_stack((p,np.zeros_like(p)))
    _,_,send,_,_=branch(np.ones(len(p)),s)
    a=send.sum(axis=1);x=(XM+c['link'])/SBASE
    e=abs(1+1j*x*a.conjugate())
    y=np.zeros((len(p),6))
    y[:,1:3]=a.real[:,None]/(N*RATING);y[:,3:5]=e[:,None]
    net=network(e,s,c)
    assert np.all(net['ok']) and max(abs(net['mv']-1))<1e-10
    return y

def rhs(t,y,c):
    s,_,_,_=schedule(t,c);a=network(y[:,3],s,c)
    w,pm,bias,e,bv,en=y.T
    raw=bias-w/c['R'];cmd=np.clip(raw,0,c['derate'])
    eraw=bv+KP_V*(1-a['mv']);ecmd=np.clip(eraw,.7,1.8)
    mismatch=N*RATING*pm-a['gp'].real
    return np.column_stack((mismatch/(2*c['H']*SBASE),(cmd-pm)/c['T'],-KI*w+KAW*(cmd-raw),(ecmd-e)/TE,KI_V*(1-a['mv'])+KAW*(ecmd-eraw),mismatch)),a['ok']

def simulate(rows,dt=.025,trace_indices=()):
    c=parameters(rows);y=initial(c);n=len(rows);active=np.ones(n,bool);stop=np.full(n,np.nan)
    fmin=np.full(n,50.);fmax=fmin.copy();vmin=np.ones(n);vmax=vmin.copy();mmin=vmin.copy();mmax=vmin.copy()
    gi=np.zeros(n);gs=gi.copy();ti=gi.copy();ts=gi.copy();gp=gi.copy();error=gi.copy();balance=gi.copy()
    traces={i:[] for i in trace_indices}
    def observe(t):
        s,con,u,g=schedule(t,c);a=network(y[:,3],s,c);f=50*(1+y[:,0])
        bad=active&(~a['ok']|(f<=40)|(~np.isfinite(f)));stop[bad]=t;active[bad]=False
        # Disconnected failed LV is separately logged as zero; not judged against
        # energized-voltage limits, which apply to its alternate path after closure.
        vlow=np.minimum(a['lv'][:,0],np.where(con,a['lv'][:,1],np.inf))
        vhigh=np.maximum(a['lv'][:,0],np.where(con,a['lv'][:,1],-np.inf))
        z=active
        for arr,val in ((fmin,f),(vmin,vlow),(mmin,a['mv'])):arr[z]=np.minimum(arr[z],val[z])
        for arr,val in ((fmax,f),(vmax,vhigh),(mmax,a['mv']),(gi,a['gen_i']),(gs,a['gen_mva']),(ti,a['tr_i'].max(axis=1)),(ts,a['tr_mva'].max(axis=1)),(gp,a['gp'].real),(error,a['err']),(balance,abs(2*c['H']*SBASE*y[:,0]-y[:,5]))):arr[z]=np.maximum(arr[z],val[z])
        return a,f,con,u,g
    for j in range(round(HORIZON/dt)):
        t=j*dt;end=(j+1)*dt
        # event boundaries lie on both tested grids; evaluate right/left limits,
        # not a spurious one-sixth step of post-event load at a discontinuity.
        a,f,con,u,g=observe(t+1e-10)
        if j%round(.25/dt)==0:
            for i in trace_indices:
                if active[i]:traces[i].append(dict(t_s=t,hz=float(f[i]),mv=float(a['mv'][i]),lv_survivor=float(a['lv'][i,0]),lv_transfer=float(a['lv'][i,1]) if con[i] else 0.,gen_mw=float(a['gp'][i].real),battery_mw=float(BAT*(1-u[i])),cooling_fraction=float(g[i])))
        if not np.any(active):break
        k1,o1=rhs(t+1e-10,y,c);k2,o2=rhs(t+dt/2,y+dt*k1/2,c);k3,o3=rhs(t+dt/2,y+dt*k2/2,c);k4,o4=rhs(end-1e-10,y+dt*k3,c)
        z=y+dt*(k1+2*k2+2*k3+k4)/6
        bad=active&~(o1&o2&o3&o4&np.all(np.isfinite(z),axis=1));stop[bad]=end;active[bad]=False
        y[active]=z[active];observe(end-1e-10)
    a,f,_,_,_=observe(HORIZON);result=[]
    for i,r in enumerate(rows):
        # Analytic deficit integrals. Battery output is the assumed linear
        # complement of AC walk-in, not a model of a qualified UPS.
        bat=BAT*(c['ups_start'][i]+r['ramp']/2)/3.6
        cool=c['cool_start'][i]+COOL_RAMP/2
        full=c['full'][i]
        cap=N*RATING*r['derate']
        if active[i]:
            final=dict(hz=float(f[i]),mv=float(a['mv'][i]),lv=a['lv'][i].tolist(),gen_mw=float(a['gp'][i].real),loss_kw=float(a['loss'][i]*1000),reserve_mw=float(cap-a['gp'][i].real))
            flags=dict(freq=bool(fmin[i]<49 or fmax[i]>51),voltage=bool(vmin[i]<.95 or vmax[i]>1.05 or mmin[i]<.95 or mmax[i]>1.05),
                gen=bool(gi[i]>1 or gs[i]>1 or gp[i]>cap+1e-8),transformer=bool(ti[i]>1 or ts[i]>1),
                reserve=bool(a['gp'][i].real>.95*cap),settled=bool(abs(f[i]-50)>.05 or abs(a['mv'][i]-1)>.01 or abs(N*RATING*y[i,1]-a['gp'][i].real)>.005))
        else:final=None;flags={'model_stop':True}
        electrical=not any(flags.values())
        flags.update(battery_budget=bool(bat>BAT_BUDGET),cooling_proxy=bool(cool>COOL_BUDGET))
        result.append(dict(r,passed=not any(flags.values()),electrical_pass=electrical,flags=flags,stop_s=None if active[i] else float(stop[i]),full_s=float(full),battery_kwh=float(bat),cooling_deficit_s=float(cool),nadir=float(fmin[i]),peak_hz=float(fmax[i]),min_lv=float(vmin[i]),max_lv=float(vmax[i]),min_mv=float(mmin[i]),max_mv=float(mmax[i]),gen_i=float(gi[i]),gen_mva=float(gs[i]),tr_i=float(ti[i]),tr_mva=float(ts[i]),final=final,network_error=float(error[i]),swing_error=float(balance[i])))
    return result,traces

def reference(r):
    """Independent adaptive integrator with exact event segmentation; same RHS."""
    c=parameters([r]);y=initial(c)[0];lo=50.;hi=50.;lv=1.
    boundaries=sorted(set([0.,.0,r['delay'],float(c['ups_start'][0]),float(c['ups_start'][0]+r['ramp']),float(c['cool_start'][0]),float(c['cool_start'][0]+COOL_RAMP),float(c['charge_start'][0]),float(c['charge_start'][0]+2),HORIZON]))
    for a,b in zip(boundaries,boundaries[1:]):
        if b<=a:continue
        def fun(t,z):
            dy,valid=rhs(min(max(t,a+1e-10),b-1e-10),z[None,:],c)
            assert valid[0]
            return dy[0]
        times=np.linspace(a,b,max(2,round((b-a)/.005)+1))
        sol=solve_ivp(fun,(a,b),y,t_eval=times,method='DOP853',rtol=1e-9,atol=1e-11,max_step=.1)
        assert sol.success
        y=sol.y[:,-1];f=50*(1+sol.y[0]);lo=min(lo,float(min(f)));hi=max(hi,float(max(f)))
        # Independently solve the scalar final MV magnitude using brentq.
    s,_,_,_=schedule(HORIZON,c);x=(XM+r['link'])/SBASE
    def residual(m):
        _,_,send,_,_=branch(np.array([m]),s);z=send.sum()
        return m+2*x*z.imag+x*x*abs(z)**2/m-y[3]**2
    m=brentq(residual,.7,1.4,xtol=1e-13)
    return dict(nadir=lo,peak_hz=hi,final_hz=float(50*(1+y[0])),final_mv=float(np.sqrt(m)))

def summarize(rows):
    groups=[]
    for d,(r,o,ch) in product(DELAYS,POLICIES):
        z=[v for v in rows if (v['delay'],v['ramp'],v['order'],v['charge'])==(d,r,o,ch)]
        assert len(z)==len(VARIANTS)
        groups.append(dict(delay=d,ramp=r,order=o,charge=ch,cases=len(z),passes=sum(v['passed'] for v in z),electrical_passes=sum(v['electrical_pass'] for v in z),full_s=z[0]['full_s'],battery_kwh=z[0]['battery_kwh'],cooling_deficit_s=z[0]['cooling_deficit_s'],nadir=min(v['nadir'] for v in z),peak_hz=max(v['peak_hz'] for v in z),min_lv=min(v['min_lv'] for v in z),max_tr_i=max(v['tr_i'] for v in z)))
    # Robust within each external delay and recharge requirement. Lexicographic
    # earliest full restore, then lowest battery, then lowest cooling deficit.
    opt={}
    for d,ch in product(DELAYS,('inhibit','resume')):
        feasible=[g for g in groups if g['delay']==d and g['charge']==ch and g['passes']==len(VARIANTS)]
        opt[f'{d:g}s_{ch}']=min(feasible,key=lambda g:(g['full_s'],g['battery_kwh'],g['cooling_deficit_s'],g['order'])) if feasible else None
    budgets=[]
    for b,k in product((2.,5.,10.),(3.,10.,20.)):
        budgets.append(dict(battery_kwh=b,cooling_deficit_s=k,passing_rows=sum(z['electrical_pass'] and z['battery_kwh']<=b and z['cooling_deficit_s']<=k for z in rows),robust_groups=sum(g['electrical_passes']==len(VARIANTS) and g['battery_kwh']<=b and g['cooling_deficit_s']<=k for g in groups)))
    return groups,opt,budgets

def run():
    rs=cases();assert len(rs)==2304
    # Four corner traces including immediate, parallel walk-in, and sequential.
    ids=[i for i,r in enumerate(rs) if r['delay']==1 and r['H']==1.5 and r['T']==1 and r['R']==.05 and r['link']==.06 and r['derate']==.95 and (r['ramp'],r['order'],r['charge']) in ((0,'parallel','resume'),(3,'parallel','resume'),(6,'cool_first','inhibit'),(6,'ups_first','resume'))]
    a,traces=simulate(rs,trace_indices=ids);b,_=simulate(rs,.0125)
    valid=[(x,z) for x,z in zip(a,b) if x['stop_s'] is None and z['stop_s'] is None]
    diffs={k:max(abs(x[k]-z[k]) for x,z in valid) for k in ('nadir','peak_hz','min_lv','max_lv','tr_i')}
    changes=sum(x['passed']!=z['passed'] for x,z in zip(a,b));stops=sum((x['stop_s'] is None)!=(z['stop_s'] is None) for x,z in zip(a,b))
    assert diffs['nadir']<.01 and diffs['peak_hz']<.01 and diffs['min_lv']<.002 and stops==0
    assert max(x['swing_error'] for x in a)<1e-7 and max(x['network_error'] for x in a)<1e-8
    refs=[]
    for i in ids:
        x=a[i];q=reference(rs[i]);err={k:abs(x[k]-q[k]) for k in ('nadir','peak_hz')};err['final_mv']=abs(x['final']['mv']-q['final_mv'])
        assert max(err.values())<.01
        refs.append(dict(case=rs[i],reference=q,error=err))
    groups,opt,budgets=summarize(b)
    return dict(classification='synthetic coherent surviving-bank RMS / prescribed open-transition schedule',cases=len(rs),passed=sum(x['passed'] for x in b),electrical_passed=sum(x['electrical_pass'] for x in b),model_stops=sum(x['stop_s'] is not None for x in b),step_differences=diffs,step_pass_changes=changes,step_stop_changes=stops,max_swing_error=max(x['swing_error'] for x in b),max_network_error=max(x['network_error'] for x in b),references=refs,optima=opt,budget_sensitivity=budgets,groups=groups,rows=b,traces=traces)

def main():
    report=run()
    Path('mv-section-transfer-results.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','traces','groups')},indent=2,allow_nan=False))

if __name__=='__main__':main()
