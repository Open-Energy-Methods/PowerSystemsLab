"""Single-survivor classical RMS contingency, initialized from two-machine AC equilibrium.
Voltage-dependent load alternatives are hypothetical, not an OEM UPS/motor model.
"""
import json
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from coupled_generator import XM,KP_V,KI_V,TE,QFACTOR,network as two_network
from generator_contingency import UPS,COOL,BAT,INITIAL,END,plan,simulate as coherent
from generator_restoration import CAP,S,BASE,CHARGE_DC_MW,CHARGE_EFF,KI,KAW
from campus import inputs

A=inputs();BGQ=BASE*QFACTOR(.95);COOLQ=A['cooling_mw_per_block']*QFACTOR(.9)+A['aux_mw_per_block']*QFACTOR(.95)
UPQ=QFACTOR(.99);CH=2*CHARGE_DC_MW/CHARGE_EFF
HORIZON=90.;LIMIT=.95;STOP=40.
MODELS=('pq','cooling_z','cooling_z_ups_limit')
POLICIES=('charge_only','battery_only','direct_priority','bridge15')

def pretrip(link):
    """Equal terminal P/Q, V=1, unequal links, exact initialized two-machine state."""
    p=INITIAL/(2*S);q=(BGQ+2*COOLQ+(2*UPS+CH)*UPQ)/S
    def qt(qi,l):return qi+l*(p*p+qi*qi)
    q1=brentq(lambda z:qt(z,link[0])-qt(q-z,link[1]),-1,2)
    qb=np.array([q1,q-q1]);x=XM+np.array(link);E=1+1j*x*(p-1j*qb)
    v,power,cur,err,ok=two_network(np.angle(E)[None,:],abs(E)[None,:],x[None,:],np.array(link)[None,:],np.array([2*p+1j*q]))
    assert ok[0] and abs(abs(v[0])-1)<1e-10
    assert max(abs(power[0].real-p))<1e-10 and abs(power[0,0].imag-power[0,1].imag)<1e-10
    return abs(E),power[0],abs(cur[0])

def cases():
    return [dict(H=h,T=t,survivor=g,cap=c,delay=d,policy=p,model=m)
       for h,t,g,c,d,p,m in product((1.5,3.),(.2,1.),(0,1),(2.375,2.5),(.02,.08,.2),POLICIES,MODELS)]

def parameters(rows):
    c={k:np.array([r[k] for r in rows]) for k in ('H','T','survivor','cap','delay')}
    c['link']=np.where(c['survivor']==0,.02,.06);c['x']=XM+c['link'];c['R']=np.where(c['survivor']==0,.03,.05)
    c['z']=np.array([r['model']!='pq' for r in rows]);c['limit']=np.array([r['model']==MODELS[-1] for r in rows])
    c['policy']=np.array([r['policy'] for r in rows])
    c['end']=c['delay']+np.array([plan(r['policy'],r['cap'])[3] for r in rows])
    c['bridge_input']=np.clip(.95*c['cap']-BASE-2*COOL,0,UPS)
    return c

def schedule(t,c):
    """Return commanded UPS AC input, charging, cooling blocks, retained IT blocks."""
    after=t>=c['delay'];done=t>=c['end'];p=c['policy']
    u=np.where(p=='charge_only',2*UPS,np.where(p=='bridge15',c['bridge_input'],UPS))
    return (np.where(after,np.where(done,UPS,u),2*UPS),
        np.where(after,0.,CH),np.where(done,1.,2.),np.where(done,1.,2.))

def load_at(v,s,c):
    u,ch,n,it=s
    served_input=u*np.where(c['limit'],np.minimum(1,v/LIMIT),1.)
    z=np.where(c['z'],v*v,1.)
    p=BASE+n*COOL*z+served_input+ch
    q=BGQ+n*COOLQ*z+(served_input+ch)*UPQ
    battery=BAT*np.maximum(0,it-served_input/UPS)
    return p/S,q/S,battery,1.5*it,served_input

def algebraic(e,s,c):
    """High-voltage root; exact quadratic for PQ+Z, monotone upper branch
    Newton for limited UPS (constant current) region, checked against residual.
    """
    u,ch,n,it=s;x=c['x']
    pz=np.where(c['z'],n*COOL/S,0);qz=np.where(c['z'],n*COOLQ/S,0)
    pc=(BASE+ch+u)/S+np.where(c['z'],0,n*COOL/S)
    qc=(BGQ+(ch+u)*UPQ)/S+np.where(c['z'],0,n*COOLQ/S)
    a=(1+x*qz)**2+(x*pz)**2
    b=2*x*qc*(1+x*qz)+2*x*x*pz*pc-e*e
    z=x*x*(pc*pc+qc*qc)
    disc=b*b-4*a*z
    v=np.sqrt(np.maximum((-b+np.sqrt(np.maximum(disc,0)))/(2*a),1e-8))
    ok=(disc>=0)&(b<0)
    # If constant-power high root is below cap threshold or absent, solve
    # limited branch from e. Positive derivative required at accepted root.
    mask=c['limit']&((v<LIMIT)|~ok)
    if np.any(mask):
        j=np.flatnonzero(mask);xx=x[j];ee=e[j]
        pp=pc[j]-u[j]/S;qq=qc[j]-u[j]*UPQ/S
        pi=u[j]/(LIMIT*S);qi=pi*UPQ
        aa=1+xx*qz[j];bb=xx*qi;cc=xx*qq
        dd=xx*pz[j];ff=xx*pi;gg=xx*pp
        w=np.maximum(ee,.5)
        for _ in range(12):
            re=aa*w+bb+cc/w;im=dd*w+ff+gg/w
            f=re*re+im*im-ee*ee
            deriv=2*(re*(aa-cc/w**2)+im*(dd-gg/w**2))
            w=np.clip(w-f/np.where(deriv>1e-8,deriv,1e-8),.05,2.)
        re=aa*w+bb+cc/w;im=dd*w+ff+gg/w
        deriv=2*(re*(aa-cc/w**2)+im*(dd-gg/w**2))
        v[j]=w;ok[j]=(abs(re*re+im*im-ee*ee)<1e-9)&(deriv>0)&(w<=LIMIT+1e-9)
    p,q,bat,it,ac=load_at(v,s,c)
    residual=abs((v+x*q/v)**2+(x*p/v)**2-e*e)
    i=np.hypot(p,q)/v;qt=q+c['link']*i*i
    ok &= (v>.5)&(residual<1e-8)&np.isfinite(i)
    return v,p,qt,i,bat,it,residual,ok

def initial(c):
    e,p,i=pretrip((.02,.06));n=len(c['H']);y=np.zeros((n,7))
    y[:,1:3]=INITIAL/(2*CAP);y[:,3]=e[c['survivor']];y[:,4]=y[:,3]
    assert np.all(CAP*y[:,1]<=c['cap'])
    return y

def rhs(y,s,c):
    v,p,q,i,bat,it,res,ok=algebraic(y[:,3],s,c)
    w,pm,bias,e,bv=y[:,:5].T
    raw=bias-w/c['R'];cmd=np.clip(raw,0,c['cap']/CAP)
    eraw=bv+KP_V*(1-v);ecmd=np.clip(eraw,.7,1.8)
    mismatch=CAP*pm-S*p
    dy=np.column_stack((mismatch/(2*S*c['H']),(cmd-pm)/c['T'],-KI*w+KAW*(cmd-raw),(ecmd-e)/TE,KI_V*(1-v)+KAW*(ecmd-eraw),mismatch,bat))
    return dy,ok

def simulate(rows,dt=.01,trace_indices=()):
    c=parameters(rows);n=len(rows);y=initial(c)
    low=np.ones(n);high=low.copy();fmin=np.full(n,50.);fmax=fmin.copy()
    imax=np.zeros(n);smax=np.zeros(n);pmax=np.zeros(n);postlow=np.ones(n);posthigh=np.ones(n);posti=np.zeros(n);posts=np.zeros(n);postp=np.zeros(n)
    over=np.zeros(n);overpost=np.zeros(n);resmax=np.zeros(n);bal=np.zeros(n);unserved=np.zeros(n);cool_energy=np.zeros(n)
    active=np.ones(n,bool);stop=np.full(n,np.nan);reason=np.full(n,'',dtype='<U24')
    traces={k:[] for k in trace_indices};first=None
    def observe(t,s,post):
        nonlocal active,first
        v,p,q,i,bat,it,res,ok=algebraic(y[:,3],s,c)
        f=50*(1+y[:,0]);bad=active&~ok;stop[bad]=t;reason[bad]='algebraic_boundary';active[bad]=False
        bad=active&(f<=STOP);stop[bad]=t;reason[bad]='frequency_boundary';active[bad]=False
        z=active;ap=abs(p+1j*q)*S
        if first is None:first=dict(v=v.copy(),i=i.copy(),mva=ap.copy(),p=(p*S).copy())
        for arr,val in ((low,v),(fmin,f)):arr[z]=np.minimum(arr[z],val[z])
        for arr,val in ((high,v),(fmax,f),(imax,i),(smax,ap),(pmax,p*S),(resmax,res)):arr[z]=np.maximum(arr[z],val[z])
        z=active&post
        postlow[z]=np.minimum(postlow[z],v[z]);posthigh[z]=np.maximum(posthigh[z],v[z]);posti[z]=np.maximum(posti[z],i[z]);posts[z]=np.maximum(posts[z],ap[z]);postp[z]=np.maximum(postp[z],p[z]*S)
        bal[active]=np.maximum(bal[active],abs(2*S*c['H'][active]*y[active,0]-y[active,5]))
        return v,p,q,i,bat,it,ap,f
    for j in range(round(HORIZON/dt)):
        t=j*dt;mid=t+dt/2;s=schedule(mid,c);post=mid>=c['delay']
        v,p,q,i,bat,it,ap,f=observe(t,s,post)
        if j%round(.1/dt)==0:
            for k in trace_indices:
                if active[k]:traces[k].append(dict(t_s=t,v_pu=float(v[k]),hz=float(f[k]),p_mw=float(p[k]*S),q_mvar=float(q[k]*S),current_pu=float(i[k]),battery_mw=float(bat[k])))
        if not np.any(active):break
        k1,o1=rhs(y,s,c);k2,o2=rhs(y+dt*k1/2,s,c);k3,o3=rhs(y+dt*k2/2,s,c);k4,o4=rhs(y+dt*k3,s,c)
        candidate=y+dt*(k1+2*k2+2*k3+k4)/6
        bad=active&~(o1&o2&o3&o4&np.all(np.isfinite(candidate),axis=1));stop[bad]=t+dt;reason[bad]='algebraic_boundary';active[bad]=False
        y[active]=candidate[active]
        over+=dt*(active&((i>1)|(ap>S)));overpost+=dt*(active&post&((i>1)|(ap>S)))
        unserved+=dt*(3-it)*active
        cool_energy+=dt*s[2]*COOL*np.where(c['z'],v*v,1)*active
        observe(t+dt,s,post) # retain left limit of switching event; next iteration observes right limit
    s=schedule(HORIZON,c);v,p,q,i,bat,it,ap,f=observe(HORIZON,s,np.ones(n,bool))
    out=[]
    for k,r in enumerate(rows):
        if active[k]:
            final=dict(v_pu=float(v[k]),hz=float(f[k]),p_mw=float(p[k]*S),q_mvar=float(q[k]*S),mva=float(ap[k]),current_pu=float(i[k]),battery_mw=float(bat[k]),reserve_mw=float(r['cap']-p[k]*S))
            flags=dict(frequency=bool(fmin[k]<49 or fmax[k]>51),post_voltage=bool(postlow[k]<.95 or posthigh[k]>1.05),final_voltage=bool(abs(v[k]-1)>.01),
                 final_frequency=bool(abs(f[k]-50)>.05),balance=bool(abs(CAP*y[k,1]-p[k]*S)>.005),reserve=bool(p[k]*S>r['cap']*.95),
                 post_stator=bool(posti[k]>1 or posts[k]>S),post_active=bool(postp[k]>r['cap']+1e-6),final_battery=bool(bat[k]>1e-6))
        else:final=None;flags={'model_stop':True}
        strict=bool(not any(flags.values()) and low[k]>=.95 and high[k]<=1.05 and imax[k]<=1 and smax[k]<=S and pmax[k]<=r['cap']+1e-6)
        out.append(dict(r,stopped_s=None if active[k] else float(stop[k]),stop_reason=None if active[k] else str(reason[k]),first_v=float(first['v'][k]),first_current_pu=float(first['i'][k]),first_mva=float(first['mva'][k]),
            min_v=float(low[k]),max_v=float(high[k]),post_min_v=float(postlow[k]),post_max_v=float(posthigh[k]),nadir=float(fmin[k]),peak=float(fmax[k]),max_i=float(imax[k]),max_mva=float(smax[k]),max_p_mw=float(pmax[k]),
            post_max_i=float(posti[k]),post_max_mva=float(posts[k]),overload_duration_s=float(over[k]),post_overload_duration_s=float(overpost[k]),battery_kwh=float(y[k,6]/3.6),unserved_it_kwh=float(unserved[k]/3.6),
            cooling_energy_kwh=float(cool_energy[k]/3.6),residual_mws=float(bal[k]),algebraic_residual=float(resmax[k]),final=final,flags=flags,recovery_pass=not any(flags.values()),strict_pass=strict))
    return out,traces

def reference(r):
    c=parameters([r]);y=initial(c)[0];bounds=sorted(set([0.,r['delay'],min(float(c['end'][0]),HORIZON),HORIZON]))
    low=1.;nadir=50.
    for a,b in zip(bounds,bounds[1:]):
        if b<=a:continue
        s=schedule((a+b)/2,c)
        def f(t,z):
            dy,ok=rhs(z[None,:],s,c)
            assert ok[0]
            return dy[0]
        sol=solve_ivp(f,(a,b),y,method='DOP853',rtol=1e-10,atol=1e-12,max_step=.05,t_eval=np.linspace(a,b,max(2,round((b-a)/.005)+1)))
        assert sol.success
        z=sol.y.T;y=z[-1];nadir=min(nadir,float(np.min(50*(1+z[:,0]))))
        for E in z[:,3]:
            vv=algebraic(np.array([E]),s,c)[0][0];low=min(low,float(vv))
    # Independent scalar high-root search with exact piecewise load law.
    s=schedule(HORIZON,c)
    def f(v):
        p,q,*_=load_at(np.array([v]),s,c);x=c['x'][0]
        return float((v+x*q[0]/v)**2+(x*p[0]/v)**2-y[3]**2)
    grid=np.linspace(.5,2.,301);brackets=[(a,b) for a,b in zip(grid,grid[1:]) if f(a)<=0<=f(b)]
    assert brackets
    v=brentq(f,*brackets[-1],xtol=1e-13)
    return dict(nadir=nadir,min_v=low,final_v=v,final_hz=float(50*(1+y[0])),battery_kwh=float(y[6]/3.6))

def run():
    rows=cases();assert len(rows)==576
    ids=[i for i,r in enumerate(rows) if r['H']==1.5 and r['T']==1 and r['survivor']==1 and r['cap']==2.5 and r['delay']==.02 and r['policy'] in ('direct_priority','bridge15')]
    a,traces=simulate(rows,trace_indices=ids);b,_=simulate(rows,.005)
    good=[(x,z) for x,z in zip(a,b) if x['stopped_s'] is None and z['stopped_s'] is None]
    dv=max(abs(x['min_v']-z['min_v']) for x,z in good);df=max(abs(x['nadir']-z['nadir']) for x,z in good)
    changes=sum(x['recovery_pass']!=z['recovery_pass'] for x,z in zip(a,b));stops=sum((x['stopped_s'] is None)!=(z['stopped_s'] is None) for x,z in zip(a,b))
    stoperr=max([abs(x['stopped_s']-z['stopped_s']) for x,z in zip(a,b) if x['stopped_s'] is not None and z['stopped_s'] is not None] or [0.])
    assert dv<.001 and df<.005 and stops==0 and stoperr<.021
    assert max(x['residual_mws'] for x in a)<1e-7
    refs=[]
    for i in ids:
        x=a[i];assert x['stopped_s'] is None
        q=reference(rows[i]);err=dict(nadir=abs(q['nadir']-x['nadir']),min_v=abs(q['min_v']-x['min_v']),final_v=abs(q['final_v']-x['final']['v_pu']),battery=abs(q['battery_kwh']-x['battery_kwh']))
        assert err['nadir']<.005 and err['min_v']<.001 and err['final_v']<.001 and err['battery']<.001
        refs.append(dict(model=x['model'],policy=x['policy'],reference=q,error=err))
    # For pure PQ, active-frequency response must reduce to the previous model.
    cp=[a[i] for i in ids if a[i]['model']=='pq']
    old,_=coherent([dict(H=x['H'],T=x['T'],R=.05,capacity_mw=x['cap'],trigger='trip',delay_s=x['delay'],action_s=x['delay'],uf_cross_s=0.,policy=x['policy']) for x in cp])
    consistency=[dict(policy=x['policy'],nadir_error=abs(x['nadir']-z['nadir_hz']),battery_error=abs(x['battery_kwh']-z['battery_kwh'])) for x,z in zip(cp,old)]
    assert max(x['nadir_error'] for x in consistency)<1e-8 and max(x['battery_error'] for x in consistency)<1e-8
    groups=[]
    for m,p,c,d in product(MODELS,POLICIES,(2.375,2.5),(.02,.08,.2)):
        z=[x for x in a if x['model']==m and x['policy']==p and x['cap']==c and x['delay']==d]
        assert len(z)==8
        groups.append(dict(model=m,policy=p,cap=c,delay=d,cases=len(z),recovery=sum(x['recovery_pass'] for x in z),strict=sum(x['strict_pass'] for x in z),stopped=sum(x['stopped_s'] is not None for x in z),
            min_first_v=min(x['first_v'] for x in z),max_first_i=max(x['first_current_pu'] for x in z),worst_nadir=max(STOP,min(x['nadir'] for x in z)),min_v=min(x['min_v'] for x in z),max_i=max(x['max_i'] for x in z)))
    return dict(classification='synthetic classical RMS generator loss and conditional voltage-dependent loads',cases=len(rows),recovery_pass=sum(x['recovery_pass'] for x in a),strict_pass=sum(x['strict_pass'] for x in a),
      stopped=sum(x['stopped_s'] is not None for x in a),step_min_v_error=dv,step_nadir_error=df,step_stop_error=stoperr,step_stop_changes=stops,step_recovery_changes=changes,
      max_balance=max(x['residual_mws'] for x in a),max_algebraic_residual=max(x['algebraic_residual'] for x in a),groups=groups,references=refs,coherent_consistency=consistency,examples=[a[i] for i in ids],rows=a,traces={str(i):t for i,t in traces.items()})

def main():
    d=run();Path('coupled-contingency-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('rows','traces')},indent=2,allow_nan=False))
if __name__=='__main__':main()
