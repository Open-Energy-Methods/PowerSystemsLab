"""Two-machine classical RMS electromechanical/voltage-control sensitivity.
Not an identified OEM machine/AVR model. Lossless positive-sequence network.
"""
import json
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import root
from campus import inputs
from literature_sensitivity import equipment
from generator_restoration import CAP,S,BASE,CHARGE_DC_MW,CHARGE_EFF,KI,KSH,KAW,demand_components

MODES=('reactive_droop','voltage_integral','voltage_and_share')
XM=equipment()['alternator']['xdp']*S/equipment()['alternator']['base_mva']
UPS=demand_components()[0];CHARGE=2*CHARGE_DC_MW/CHARGE_EFF
A=inputs()
QFACTOR=lambda pf:np.tan(np.arccos(pf))
FREQ=50.;W=2*np.pi*FREQ;END=90.
# Generic gains, not an actual exciter model or machine damping identification.
KP_V=.8;KI_V=.8;KQ=.8;TE=.15;DREL=5.
def cases():
    return [dict(H=h,T=t,link=l,ramp=r,cooling_pf=pf,pulse_mvar=q,mode=m)
            for h,t,l,r,pf,q,m in product((1.5,3.),(.2,1.),((.02,.02),(.02,.06)),(10,20),(.9,.98),(0.,.6),MODES)]

def params(rows):
    c={k:np.asarray([r[k] for r in rows]) for k in ('H','T','link','ramp','cooling_pf','pulse_mvar')}
    c['x']=XM+c['link'];c['droop']=np.tile([.03,.05],(len(rows),1))
    c['qd']=np.array([.04 if r['mode']==MODES[0] else 0. for r in rows])
    c['share']=np.array([r['mode']==MODES[2] for r in rows])
    return c

def load(t,c):
    g=np.clip((t-1)/2,0,1);u=np.clip((t-3)/c['ramp'],0,1)
    ch=np.clip((t-3-c['ramp']-10)/2,0,1)
    p=BASE+2*(A['cooling_mw_per_block']+A['aux_mw_per_block'])*g+UPS*u+CHARGE*ch
    q=BASE*QFACTOR(.95)+2*g*(A['cooling_mw_per_block']*QFACTOR(c['cooling_pf'])+A['aux_mw_per_block']*QFACTOR(.95))+(UPS*u+CHARGE*ch)*QFACTOR(.99)
    q+=c['pulse_mvar']*max(0.,1-abs(t-2))
    return (p+1j*q)/S

def network(theta,e,x,link,s):
    # Analytic high-voltage root of V=Eeq-jXeq conj(S/V).
    E=e*np.exp(1j*theta);x_eq=1/np.sum(1/x,axis=1)
    eq=np.sum(E/x,axis=1)*x_eq
    b=abs(eq)**2-2*x_eq*s.imag
    disc=b*b-4*x_eq*x_eq*abs(s)**2
    valid=(b>0)&(disc>=0)&(abs(eq)>1e-8)
    # Safe arithmetic for rejected rows only; caller marks invalid and freezes.
    v=np.sqrt(np.maximum((b+np.sqrt(np.maximum(disc,0)))/2,1e-8))
    V=eq/(v+1j*x_eq*s.conjugate()/v)*v
    I=(E-V[:,None])/(1j*x)
    bus_power=V[:,None]*I.conjugate()
    terminal=V[:,None]+1j*link*I
    power=terminal*I.conjugate()
    err=abs(bus_power.sum(axis=1)-s)
    valid &= (err<1e-7)&(abs(V)>.5)&np.all(np.isfinite(power),axis=1)
    return V,power,I,err,valid

def initial(c):
    n=len(c['H']);s=load(0,c);i=s.conjugate()/2
    E=1+1j*c['x']*i[:,None]
    y=np.zeros((n,13));y[:,0:2]=np.angle(E);y[:,0:2]-=y[:,0:2].mean(axis=1)[:,None]
    y[:,4:8]=BASE/(2*CAP);y[:,8:10]=abs(E);y[:,10:12]=abs(E)
    _,p,_,err,valid=network(y[:,:2],y[:,8:10],c['x'],c['link'],s)
    assert np.all(valid) and max(err)<1e-10
    c['q0']=p.imag.copy()
    return y

def rhs(t,y,c):
    th,w,pm,bias,e,bv=(y[:,j:j+2] for j in (0,2,4,6,8,10))
    v,p,i,err,ok=network(th,e,c['x'],c['link'],load(t,c))
    raw=bias-w/c['droop'];cmd=np.clip(raw,0,1)
    pe=p.real*S/CAP
    bd=-KI*w+KAW*(cmd-raw)+KSH*(pe.mean(axis=1)[:,None]-pe)
    dw=(CAP/S*pm-p.real-DREL*(w-w.mean(axis=1)[:,None]))/(2*c['H'][:,None])
    verr=1-abs(v)[:,None]-c['qd'][:,None]*(p.imag-c['q0'])/.6
    eraw=bv+KP_V*verr;ecmd=np.clip(eraw,.7,1.8)
    bvd=KI_V*verr+KAW*(ecmd-eraw)+KQ*c['share'][:,None]*(p.imag.mean(axis=1)[:,None]-p.imag)
    out=np.column_stack((W*(w-w.mean(axis=1)[:,None]),dw,(cmd-pm)/c['T'][:,None],bd,(ecmd-e)/TE,bvd,CAP*pm.sum(axis=1)-S*load(t,c).real))
    return out,ok

def simulate(rows,dt=.01,trace_indices=()):
    c=params(rows);y=initial(c);n=len(rows)
    low=np.ones(n);high=low.copy();fmin=np.full(n,50.);fmax=fmin.copy()
    smax=np.zeros(n);imax=np.zeros(n);errmax=np.zeros(n);bal=np.zeros(n);angle=np.zeros(n)
    stopped=np.full(n,np.nan);active=np.ones(n,bool);traces={i:[] for i in trace_indices}
    for j in range(round(END/dt)+1):
        t=j*dt
        if j:
            t0=t-dt;k1,o1=rhs(t0,y,c);k2,o2=rhs(t0+dt/2,y+dt*k1/2,c)
            k3,o3=rhs(t0+dt/2,y+dt*k2/2,c);k4,o4=rhs(t,y+dt*k3,c)
            candidate=y+dt*(k1+2*k2+2*k3+k4)/6
            good=o1&o2&o3&o4&np.all(np.isfinite(candidate),axis=1)
            bad=active&~good;stopped[bad]=t;active[bad]=False
            y[active]=candidate[active]
        v,p,i,err,ok=network(y[:,:2],y[:,8:10],c['x'],c['link'],load(t,c))
        f=50*(1+y[:,2:4]);ad=abs(y[:,0]-y[:,1])
        bad=active&(~ok|(ad>=np.pi/2));stopped[bad]=t;active[bad]=False
        low[active]=np.minimum(low[active],abs(v[active]));high[active]=np.maximum(high[active],abs(v[active]))
        fmin[active]=np.minimum(fmin[active],f[active].min(axis=1));fmax[active]=np.maximum(fmax[active],f[active].max(axis=1))
        smax[active]=np.maximum(smax[active],abs(p[active]).max(axis=1));imax[active]=np.maximum(imax[active],abs(i[active]).max(axis=1))
        errmax[active]=np.maximum(errmax[active],err[active]);angle[active]=np.maximum(angle[active],ad[active])
        residual=abs(2*S*c['H']*y[:,2:4].sum(axis=1)-y[:,12])
        bal[active]=np.maximum(bal[active],residual[active])
        if j%round(.1/dt)==0:
            for k in trace_indices:
                if active[k]:traces[k].append(dict(t_s=t,v_pu=float(abs(v[k])),frequency_hz=f[k].tolist(),p_mw=(p[k].real*S).tolist(),q_mvar=(p[k].imag*S).tolist()))
    out=[]
    for k,r in enumerate(rows):
        if active[k]:
            qspread=float(abs(p[k,0].imag-p[k,1].imag));pspread=float(abs(p[k,0].real-p[k,1].real)*S/CAP)
            final=dict(voltage=float(abs(v[k])),frequency_hz=f[k].tolist(),p_mw=(p[k].real*S).tolist(),q_mvar=(p[k].imag*S).tolist(),qspread_pu=qspread,pspread_pu=pspread)
            flags=dict(voltage=bool(low[k]<.95 or high[k]>1.05),frequency=bool(fmin[k]<49 or fmax[k]>51),
                final_voltage=bool(abs(abs(v[k])-1)>.01),final_frequency=bool(max(abs(f[k]-50))>.05),
                sharing=bool(qspread>.02 or pspread>.01),stator=bool(smax[k]>1 or imax[k]>1),
                power=bool(max(p[k].real*S)>CAP+1e-6 or min(p[k].real)<-1e-6))
        else:final=None;flags={'model_stop':True}
        out.append(dict(r,stopped_s=None if active[k] else float(stopped[k]),min_v=float(low[k]),max_v=float(high[k]),nadir=float(fmin[k]),peak=float(fmax[k]),
           max_terminal_mva=float(smax[k]*S),max_current_pu=float(imax[k]),max_angle_deg=float(np.degrees(angle[k])),kcl_error_pu=float(errmax[k]),
           energy_residual_mws=float(bal[k]),final=final,flags=flags,passed=not any(flags.values())))
    return out,traces

def reference(row):
    c=params([row]);y0=initial(c)[0]
    def f(t,y):
        dy,ok=rhs(t,y[None,:],c)
        if not ok[0]:raise ValueError('invalid reference')
        return dy[0]
    sol=solve_ivp(f,(0,END),y0,method='DOP853',rtol=1e-9,atol=1e-11,max_step=.05,t_eval=np.linspace(0,END,9001))
    assert sol.success
    y=sol.y.T
    # Independent rectangular nonlinear KCL root at final state, not analytic root.
    s=load(END,c)[0];E=y[-1,8:10]*np.exp(1j*y[-1,:2]);x=c['x'][0]
    def residual(z):
        v=z[0]+1j*z[1];i=(E-v)/(1j*x);r=v*sum(i).conjugate()-s
        return [r.real,r.imag]
    q=root(residual,[1.,0.],tol=1e-10);assert q.success or np.linalg.norm(q.fun)<1e-9
    v=complex(*q.x);assert abs(v)>.5
    vv=[]
    for t,z in zip(sol.t,y):
        V,_,_,_,ok=network(z[None,:2],z[None,8:10],c['x'],c['link'],load(t,c));assert ok[0];vv.append(abs(V[0]))
    return dict(nadir=float(np.min(50*(1+y[:,2:4]))),min_v=float(min(vv)),final_v=float(abs(v)),final_hz=(50*(1+y[-1,2:4])).tolist())

def run():
    rows=cases();assert len(rows)==192
    ids=[i for i,r in enumerate(rows) if r['H']==1.5 and r['T']==1. and r['link']==(.02,.06) and r['ramp']==20 and r['cooling_pf']==.9 and r['pulse_mvar']==.6]
    a,traces=simulate(rows,trace_indices=ids);b,_=simulate(rows,.005)
    valid=[(x,z) for x,z in zip(a,b) if x['stopped_s'] is None and z['stopped_s'] is None]
    assert valid
    dv=max(abs(x['min_v']-z['min_v']) for x,z in valid);df=max(abs(x['nadir']-z['nadir']) for x,z in valid)
    changes=sum(x['passed']!=z['passed'] for x,z in zip(a,b))
    stopchanges=sum((x['stopped_s'] is None)!=(z['stopped_s'] is None) for x,z in zip(a,b))
    assert dv<.001 and df<.005 and stopchanges==0
    assert max(x['energy_residual_mws'] for x in a)<1e-7
    refs=[]
    for i in ids:
        if a[i]['stopped_s'] is not None:continue
        r=reference(rows[i]);x=a[i]
        e=dict(min_v=abs(r['min_v']-x['min_v']),nadir=abs(r['nadir']-x['nadir']),final_v=abs(r['final_v']-x['final']['voltage']))
        assert e['min_v']<.001 and e['nadir']<.005 and e['final_v']<.001
        refs.append(dict(mode=x['mode'],reference=r,error=e))
    assert refs
    groups=[]
    for m,r,pf,pulse in product(MODES,(10,20),(.9,.98),(0.,.6)):
        z=[x for x in a if x['mode']==m and x['ramp']==r and x['cooling_pf']==pf and x['pulse_mvar']==pulse]
        groups.append(dict(mode=m,ramp=r,cooling_pf=pf,pulse_mvar=pulse,cases=len(z),passed=sum(x['passed'] for x in z),stopped=sum(x['stopped_s'] is not None for x in z),
            min_v=min(x['min_v'] for x in z),nadir=min(x['nadir'] for x in z),max_mva=max(x['max_terminal_mva'] for x in z),max_i_pu=max(x['max_current_pu'] for x in z)))
    return dict(classification='synthetic classical two-machine RMS dynamics; not OEM model validation',cases=len(rows),passed=sum(x['passed'] for x in a),step_min_v_error=dv,step_nadir_error_hz=df,step_pass_changes=changes,step_stop_changes=stopchanges,
        max_kcl_error=max(x['kcl_error_pu'] for x in a),max_energy_residual_mws=max(x['energy_residual_mws'] for x in a),
        groups=groups,references=refs,examples=[a[i] for i in ids],rows=a,traces={str(i):t for i,t in traces.items()})

def main():
    d=run();Path('coupled-generator-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('rows','traces')},indent=2,allow_nan=False))
if __name__=='__main__':main()
