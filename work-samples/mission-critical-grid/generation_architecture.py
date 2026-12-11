"""Equal-unit online reserve architecture: classical symmetric RMS dynamics and separate initial fault screen."""
import json
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from coupled_generator import XM,KP_V,KI_V,TE
from coupled_contingency import BGQ,COOLQ,UPQ,CH
from generator_contingency import INITIAL,UPS,COOL
from generator_restoration import BASE,KI,KAW
from multi_source_faults import Branch,Source,solve

RATINGS=(1.5,2.,2.5,3.)
COUNTS=(2,3,4,5)
LINKS=(.02,.06)
DERATES=(.95,1.)
HORIZON=90.
P0=INITIAL
P1=INITIAL-CH
Q0=BGQ+2*COOLQ+(2*UPS+CH)*UPQ
Q1=Q0-CH*UPQ
# Same synthetic pu family as representative 3.125 MVA unit; not OEM models.
XPP=.144*3.125/3.555
RPP=.000330*3.125e6/400**2

def architectures():
    return [dict(n=n,rating_mw=r,derate=d,link=l) for n,r,d,l in product(COUNTS,RATINGS,DERATES,LINKS)]

def static(a):
    n,r,d,l=(a[k] for k in ('n','rating_mw','derate','link'));cap=r*d
    def point(k,p,q):
        s=r/.8;pp=p/(k*s);qq=q/(k*s);i=np.hypot(pp,qq)
        qt=qq+l*i*i
        return dict(active_mw=p/k,terminal_mva=float(s*np.hypot(pp,qt)),current_pu=float(i),reserve_mw=k*cap-p,
                    pass_capacity=bool(p<=k*cap and i<=1 and np.hypot(pp,qt)<=1),
                    pass_reserve=bool(p<=.95*k*cap))
    return dict(a,installed_mw=n*r,pre=point(n,P0,Q0),post_full=point(n-1,P0,Q0),post_inhibit=point(n-1,P1,Q1))

def fault(a,online,shared=.0002+.0003j):
    # No-load 1 pu generator emf; actual source paths retained, no utility/UPS contribution.
    s=a['rating_mw']/.8;zb=400**2/(s*1e6)
    zg=zb*complex(RPP,XPP);zl=zb*complex(.1*a['link'],a['link'])
    z=zg+zl;E=400/np.sqrt(3)
    bus=E/(z/online);remote=E/(z/online+shared)
    return dict(bus_ka=float(abs(bus)/1000),remote_ka=float(abs(remote)/1000),source_remote_ka=float(abs(remote)/online/1000),
                z_machine=[zg.real,zg.imag],z_link=[zl.real,zl.imag])

def cases():
    return [dict(a,H=h,T=t,R=R,action=act) for a in architectures() if static(a)['pre']['pass_capacity']
        for h,t,R,act in product((1.5,3.),(.2,1.),(.03,.05),('retain','inhibit80'))]

def parameters(rows):
    c={k:np.asarray([r[k] for r in rows]) for k in ('n','rating_mw','derate','link','H','T','R')}
    c['s']=c['rating_mw']/.8;c['k']=c['n']-1;c['x']=XM+c['link'];c['inhibit']=np.array([r['action']=='inhibit80' for r in rows])
    return c

def load(t,c):
    shed=c['inhibit']&(t>=.08)
    return np.where(shed,P1,P0),np.where(shed,Q1,Q0)

def initial(c):
    p=P0/(c['n']*c['s']);q=Q0/(c['n']*c['s'])
    e=np.hypot(1+c['x']*q,c['x']*p)
    y=np.zeros((len(p),6));y[:,1:3]=P0/(c['n']*c['rating_mw'])[:,None];y[:,3:5]=e[:,None]
    return y

def network(e,P,Q,c):
    p=P/(c['k']*c['s']);q=Q/(c['k']*c['s']);x=c['x']
    b=e*e-2*x*q;disc=b*b-4*x*x*(p*p+q*q)
    v=np.sqrt(np.maximum((b+np.sqrt(np.maximum(disc,0)))/2,1e-8))
    i=np.hypot(p,q)/v;qt=q+c['link']*i*i
    err=abs((v+x*q/v)**2+(x*p/v)**2-e*e)
    ok=(b>0)&(disc>=0)&(v>.5)&(err<1e-8)&np.isfinite(i)
    return v,i,np.hypot(p,qt),err,ok

def rhs(y,P,Q,c):
    w,pm,bias,e,bv,energy=y.T
    v,i,sm,err,ok=network(e,P,Q,c)
    raw=bias-w/c['R'];cmd=np.clip(raw,0,c['derate'])
    eraw=bv+KP_V*(1-v);ecmd=np.clip(eraw,.7,1.8)
    mismatch=c['k']*c['rating_mw']*pm-P
    dy=np.column_stack((mismatch/(2*c['H']*c['k']*c['s']),(cmd-pm)/c['T'],-KI*w+KAW*(cmd-raw),(ecmd-e)/TE,KI_V*(1-v)+KAW*(ecmd-eraw),mismatch))
    return dy,ok

def simulate(rows,dt=.01,trace_indices=()):
    c=parameters(rows);y=initial(c);n=len(rows);active=np.ones(n,bool);stop=np.full(n,np.nan)
    lo=np.ones(n);hi=lo.copy();fn=np.full(n,50.);fp=fn.copy();imax=np.zeros(n);smmax=np.zeros(n);pmax=np.zeros(n);errmax=np.zeros(n);bal=np.zeros(n)
    traces={i:[] for i in trace_indices};first=None
    def observe(t,P,Q):
        nonlocal first
        v,i,sm,err,ok=network(y[:,3],P,Q,c);f=50*(1+y[:,0])
        if first is None:first=(v.copy(),i.copy())
        bad=active&(~ok|(f<=40));stop[bad]=t;active[bad]=False
        z=active
        lo[z]=np.minimum(lo[z],v[z]);hi[z]=np.maximum(hi[z],v[z]);fn[z]=np.minimum(fn[z],f[z]);fp[z]=np.maximum(fp[z],f[z])
        imax[z]=np.maximum(imax[z],i[z]);smmax[z]=np.maximum(smmax[z],sm[z]);pmax[z]=np.maximum(pmax[z],P[z]/c['k'][z])
        errmax[z]=np.maximum(errmax[z],err[z]);bal[z]=np.maximum(bal[z],abs(2*c['H'][z]*c['k'][z]*c['s'][z]*y[z,0]-y[z,5]))
        return v,i,sm,f
    for j in range(round(HORIZON/dt)):
        t=j*dt;P,Q=load(t+dt/2,c);v,i,sm,f=observe(t,P,Q)
        if j%round(.1/dt)==0:
            for k in trace_indices:
                if active[k]:traces[k].append(dict(t_s=t,v_pu=float(v[k]),frequency_hz=float(f[k]),current_pu=float(i[k]),demand_mw=float(P[k])))
        if not np.any(active):break
        k1,o1=rhs(y,P,Q,c);k2,o2=rhs(y+dt*k1/2,P,Q,c);k3,o3=rhs(y+dt*k2/2,P,Q,c);k4,o4=rhs(y+dt*k3,P,Q,c)
        z=y+dt*(k1+2*k2+2*k3+k4)/6
        bad=active&~(o1&o2&o3&o4&np.all(np.isfinite(z),axis=1));stop[bad]=t+dt;active[bad]=False
        y[active]=z[active];observe(t+dt,P,Q)
    P,Q=load(HORIZON,c);v,i,sm,f=observe(HORIZON,P,Q);out=[]
    for j,r in enumerate(rows):
        if active[j]:
            final=dict(v_pu=float(v[j]),hz=float(f[j]),reserve_mw=float(c['k'][j]*r['rating_mw']*r['derate']-P[j]))
            flags=dict(voltage=bool(lo[j]<.95 or hi[j]>1.05),frequency=bool(fn[j]<49 or fp[j]>51),stator=bool(imax[j]>1 or smmax[j]>1),
              active=bool(pmax[j]>r['rating_mw']*r['derate']+1e-8),reserve=bool(P[j]>.95*c['k'][j]*r['rating_mw']*r['derate']),
              final_v=bool(abs(v[j]-1)>.01),final_f=bool(abs(f[j]-50)>.05),balance=bool(abs(c['k'][j]*r['rating_mw']*y[j,1]-P[j])>.005))
        else:final=None;flags={'model_stop':True}
        out.append(dict(r,first_v=float(first[0][j]),first_i=float(first[1][j]),min_v=float(lo[j]),max_v=float(hi[j]),nadir=float(fn[j]),peak=float(fp[j]),max_i=float(imax[j]),max_mva_pu=float(smmax[j]),max_unit_mw=float(pmax[j]),
          stop_s=None if active[j] else float(stop[j]),final=final,flags=flags,passed=not any(flags.values()),balance_residual=float(bal[j]),algebraic_residual=float(errmax[j])))
    return out,traces

def reference(r):
    c=parameters([r]);y=initial(c)[0];nadir=50.;lo=1.
    boundaries=[0,.08,HORIZON] if r['action']=='inhibit80' else [0,HORIZON]
    for a,b in zip(boundaries,boundaries[1:]):
        P,Q=load((a+b)/2,c)
        def f(t,z):
            dy,ok=rhs(z[None,:],P,Q,c);assert ok[0];return dy[0]
        sol=solve_ivp(f,(a,b),y,t_eval=np.linspace(a,b,round((b-a)/.005)+1),method='DOP853',rtol=1e-10,atol=1e-12,max_step=.05)
        assert sol.success
        y=sol.y[:,-1];nadir=min(nadir,float(np.min(50*(1+sol.y[0]))))
        vv=network(sol.y[3],P,Q,c)[0];lo=min(lo,float(min(vv)))
    return dict(nadir=nadir,min_v=lo,final_hz=float(50*(1+y[0])))

def fault_check(a):
    n=a['n'];d=fault(a,n);z=complex(*d['z_machine']);l=complex(*d['z_link'])
    b=[Branch(str(i),i+1,0,l) for i in range(n)]+[Branch('shared',0,n+1,.0002+.0003j)]
    src=[Source(str(i),i+1,z,400/np.sqrt(3)) for i in range(n)]
    r=solve(n+2,b,src,n+1);err=abs(abs(r['fault'])/1000-d['remote_ka'])
    assert err<1e-8
    return err

def run():
    aa=architectures();st=[static(a) for a in aa];rs=cases()
    ids=[i for i,r in enumerate(rs) if r['rating_mw']==2.5 and r['n'] in (3,4) and r['derate']==.95 and r['link']==.06 and r['H']==1.5 and r['T']==1 and r['R']==.05]
    a,traces=simulate(rs,trace_indices=ids);b,_=simulate(rs,.005)
    good=[(x,z) for x,z in zip(a,b) if x['stop_s'] is None and z['stop_s'] is None]
    df=max(abs(x['nadir']-z['nadir']) for x,z in good);dv=max(abs(x['min_v']-z['min_v']) for x,z in good)
    stops=sum((x['stop_s'] is None)!=(z['stop_s'] is None) for x,z in zip(a,b))
    changes=sum(x['passed']!=z['passed'] for x,z in zip(a,b))
    assert df<.005 and dv<.001 and stops==0
    assert max(x['balance_residual'] for x in a)<1e-7
    refs=[]
    for i in ids:
        if a[i]['stop_s'] is not None:continue
        q=reference(rs[i]);x=a[i];e=dict(nadir=abs(q['nadir']-x['nadir']),min_v=abs(q['min_v']-x['min_v']),final_hz=abs(q['final_hz']-x['final']['hz']))
        assert e['nadir']<.005 and e['min_v']<.001 and e['final_hz']<.001
        refs.append(dict(parameters=rs[i],reference=q,error=e))
    assert refs
    groups=[]
    for n,r,act in product(COUNTS,RATINGS,('retain','inhibit80')):
        z=[x for x in a if x['n']==n and x['rating_mw']==r and x['action']==act]
        expected=32 # 2 derates x 2 links x 2 H x 2 T x 2 droops
        fs=[fault(t,t['n']) for t in aa if t['n']==n and t['rating_mw']==r]
        f1=[fault(t,t['n']-1) for t in aa if t['n']==n and t['rating_mw']==r]
        groups.append(dict(n=n,rating_mw=r,action=act,installed_mw=n*r,cases=len(z),passed=sum(x['passed'] for x in z),robust=len(z)==expected and all(x['passed'] for x in z),stopped=sum(x['stop_s'] is not None for x in z),
            worst_nadir=min([x['nadir'] for x in z] or [0.]),min_v=min([x['min_v'] for x in z] or [0.]),max_i=max([x['max_i'] for x in z] or [0.]),
            max_bus_fault_ka=max(x['bus_ka'] for x in fs),max_remote_fault_ka=max(x['remote_ka'] for x in fs),max_postloss_bus_fault_ka=max(x['bus_ka'] for x in f1)))
    robust=[x for x in groups if x['robust']]
    frontier=[x for x in robust if not any(z['installed_mw']<=x['installed_mw'] and z['max_bus_fault_ka']<=x['max_bus_fault_ka'] and z['worst_nadir']>=x['worst_nadir'] and (z['installed_mw']<x['installed_mw'] or z['max_bus_fault_ka']<x['max_bus_fault_ka'] or z['worst_nadir']>x['worst_nadir']) for z in robust if z!=x)]
    # 64 architectures, each at normal and N-1 count; cross-check independent nodal solver all normal cases.
    checks=[fault_check(x) for x in aa]
    return dict(classification='symmetric classical RMS and no-load initial fault sensitivity; hypothetical ratings',architectures=len(aa),cases=len(rs),passed=sum(x['passed'] for x in a),step_nadir_error=df,step_voltage_error=dv,step_stop_changes=stops,step_pass_changes=changes,
       max_balance=max(x['balance_residual'] for x in a),max_algebraic=max(x['algebraic_residual'] for x in a),fault_checks=len(checks),max_fault_error_ka=max(checks),
       groups=groups,robust=robust,frontier=frontier,references=refs,examples=[a[i] for i in ids],static=st,rows=a,traces={str(i):z for i,z in traces.items()})

def main():
    d=run();Path('generation-architecture-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('static','rows','traces')},indent=2,allow_nan=False))
if __name__=='__main__':main()
