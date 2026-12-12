"""Symmetric MV generator loss with resistive transformer losses; separate static restoration enumeration."""
import json, math
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from generation_architecture import P0,P1,Q0,Q1
from coupled_generator import XM,KP_V,KI_V,TE
from generator_restoration import KI,KAW
from sectionalised_generation import transformer_pf,tz,unit,capflags,genz,E

BANKS=((5,1.5),(4,2.),(5,2.))
HORIZON=90.
def cases():
    return [dict(n=n,r=r,mva=m,vk=v,link=l,derate=d,H=h,T=t,R=R,action=a)
       for (n,r),m,v,l,d,h,t,R,a in product(BANKS,(2.5,3.15),(6.,8.,10.),(.02,.06),(.95,1.),(1.5,3.),(.2,1.),(.03,.05),('retain','inhibit80'))]

def parameters(rows):
    c={k:np.asarray([r[k] for r in rows]) for k in ('n','r','mva','vk','link','derate','H','T','R')}
    c['s']=c['r']/.8;c['k']=c['n']-1
    # aggregate network on 1 MVA base, two identical parallel load paths
    c['zt']=(.01+1j*np.sqrt((c['vk']/100)**2-.01**2))/(2*c['mva'])
    c['inhibit']=np.array([r['action']=='inhibit80' for r in rows])
    return c

def load(t,c):
    shed=c['inhibit']&(t>=.08)
    return np.where(shed,P1,P0)+1j*np.where(shed,Q1,Q0)

def network(e,s,c,k=None):
    k=c['k'] if k is None else k
    zb=1/(k*c['s']);zl=1j*c['link']*zb;zg=1j*XM*zb
    z=c['zt']+zl+zg
    b=e*e-2*(z*s.conjugate()).real
    disc=b*b-4*abs(z*s)**2
    v=np.sqrt(np.maximum((b+np.sqrt(np.maximum(disc,0)))/2,1e-8))
    i=s.conjugate()/v
    mv=v+c['zt']*i;term=mv+zl*i;emf=term+zg*i
    mvpower=mv*i.conjugate();gp=term*i.conjugate()
    err=np.maximum(abs(abs(emf)-e),abs(gp-s-(c['zt']+zl)*abs(i)**2))
    ok=(b>0)&(disc>=0)&(v>.5)&(err<1e-8)&np.isfinite(i)
    return dict(v=v,mv=abs(mv),gp=gp,i=abs(i)*zb,sm=abs(gp)*zb,
        tr_i=abs(i)/(2*c['mva']),tr_s=abs(mvpower)/(2*c['mva']),loss=(gp-s).real,err=err,ok=ok)

def initial(c):
    s=load(0,c);z=c['zt'];b=1-2*(z*s.conjugate()).real
    v=np.sqrt((b+np.sqrt(b*b-4*abs(z*s)**2))/2)
    i=s.conjugate()/v;mv=v+z*i
    e=abs(mv+1j*(XM+c['link'])/(c['n']*c['s'])*i)
    a=network(e,s,c,c['n']);assert np.all(a['ok']) and max(abs(a['mv']-1))<1e-10
    y=np.zeros((len(e),6));y[:,1:3]=(a['gp'].real/(c['n']*c['r']))[:,None];y[:,3:5]=e[:,None]
    assert np.all(y[:,1]<=c['derate'])
    return y

def rhs(y,s,c):
    a=network(y[:,3],s,c);w,pm,bias,e,bv,energy=y.T
    raw=bias-w/c['R'];cmd=np.clip(raw,0,c['derate'])
    eraw=bv+KP_V*(1-a['mv']);ecmd=np.clip(eraw,.7,1.8)
    mismatch=c['k']*c['r']*pm-a['gp'].real
    return np.column_stack((mismatch/(2*c['H']*c['k']*c['s']),(cmd-pm)/c['T'],-KI*w+KAW*(cmd-raw),(ecmd-e)/TE,KI_V*(1-a['mv'])+KAW*(ecmd-eraw),mismatch)),a['ok']

def simulate(rows,dt=.01,trace_indices=()):
    c=parameters(rows);y=initial(c);n=len(rows);active=np.ones(n,bool);stop=np.full(n,np.nan)
    lo=np.ones(n);hi=lo.copy();ml=lo.copy();mh=lo.copy();fn=np.full(n,50.);fh=fn.copy()
    im=np.zeros(n);sm=im.copy();ti=im.copy();ts=im.copy();pm=im.copy();err=im.copy();bal=im.copy();loss=im.copy()
    traces={i:[] for i in trace_indices}
    def observe(t,s):
        a=network(y[:,3],s,c);f=50*(1+y[:,0]);bad=active&(~a['ok']|(f<=40));stop[bad]=t;active[bad]=False
        z=active
        for arr,val in ((lo,a['v']),(ml,a['mv']),(fn,f)):arr[z]=np.minimum(arr[z],val[z])
        for arr,val in ((hi,a['v']),(mh,a['mv']),(fh,f),(im,a['i']),(sm,a['sm']),(ti,a['tr_i']),(ts,a['tr_s']),(pm,a['gp'].real/c['k']),(err,a['err']),(loss,a['loss'])):arr[z]=np.maximum(arr[z],val[z])
        bal[z]=np.maximum(bal[z],abs(2*c['H'][z]*c['k'][z]*c['s'][z]*y[z,0]-y[z,5]))
        return a,f
    for j in range(round(HORIZON/dt)):
        t=j*dt;s=load(t+dt/2,c);a,f=observe(t,s)
        if j%round(.1/dt)==0:
            for k in trace_indices:
                if active[k]:traces[k].append(dict(t_s=t,lv=float(a['v'][k]),mv=float(a['mv'][k]),hz=float(f[k]),gen_mw=float(a['gp'][k].real),loss_kw=float(a['loss'][k]*1000)))
        if not np.any(active):break
        k1,o1=rhs(y,s,c);k2,o2=rhs(y+dt*k1/2,s,c);k3,o3=rhs(y+dt*k2/2,s,c);k4,o4=rhs(y+dt*k3,s,c)
        z=y+dt*(k1+2*k2+2*k3+k4)/6
        bad=active&~(o1&o2&o3&o4&np.all(np.isfinite(z),axis=1));stop[bad]=t+dt;active[bad]=False
        y[active]=z[active];observe(t+dt,s)
    a,f=observe(HORIZON,load(HORIZON,c));out=[]
    for j,r in enumerate(rows):
        if active[j]:
            final=dict(lv=float(a['v'][j]),mv=float(a['mv'][j]),hz=float(f[j]),gen_mw=float(a['gp'][j].real),loss_kw=float(a['loss'][j]*1000),
                reserve_mw=float(c['k'][j]*r['r']*r['derate']-a['gp'][j].real))
            flags=dict(lv=bool(lo[j]<.95 or hi[j]>1.05),mv=bool(ml[j]<.95 or mh[j]>1.05),frequency=bool(fn[j]<49 or fh[j]>51),
                generator=bool(im[j]>1 or sm[j]>1 or pm[j]>r['r']*r['derate']+1e-8),transformer=bool(ti[j]>1 or ts[j]>1),
                reserve=bool(a['gp'][j].real>.95*c['k'][j]*r['r']*r['derate']),final=bool(abs(a['mv'][j]-1)>.01 or abs(f[j]-50)>.05 or abs(c['k'][j]*r['r']*y[j,1]-a['gp'][j].real)>.005))
        else:final=None;flags={'model_stop':True}
        out.append(dict(r,min_lv=float(lo[j]),min_mv=float(ml[j]),nadir=float(fn[j]),peak_hz=float(fh[j]),max_gen_i=float(im[j]),max_gen_mva_pu=float(sm[j]),max_transformer_i=float(ti[j]),max_transformer_mva_pu=float(ts[j]),max_loss_kw=float(loss[j]*1000),final=final,stop_s=None if active[j] else float(stop[j]),flags=flags,passed=not any(flags.values()),balance_error=float(bal[j]),network_error=float(err[j])))
    return out,traces

def reference(r):
    c=parameters([r]);y=initial(c)[0];low=1.;nadir=50.
    bounds=[0,.08,HORIZON] if r['action']=='inhibit80' else [0,HORIZON]
    for a,b in zip(bounds,bounds[1:]):
        s=load((a+b)/2,c)
        def f(t,z):
            dy,ok=rhs(z[None,:],s,c);assert ok[0];return dy[0]
        sol=solve_ivp(f,(a,b),y,t_eval=np.linspace(a,b,round((b-a)/.005)+1),method='DOP853',rtol=1e-10,atol=1e-12,max_step=.05)
        assert sol.success
        y=sol.y[:,-1];nadir=min(nadir,float(np.min(50*(1+sol.y[0]))))
        low=min(low,float(min(network(sol.y[3],s,c)['v'])))
    # independent receiving-voltage root at final state
    z=c['zt'][0]+1j*(XM+r['link'])/((r['n']-1)*r['r']/.8);s=load(HORIZON,c)[0]
    def residual(v):return abs(v+z*s.conjugate()/v)**2-y[3]**2
    v=brentq(residual,.7,1.3,xtol=1e-13)
    return dict(nadir=nadir,min_lv=low,final_lv=v,final_hz=float(50*(1+y[0])))

# Discrete post-isolation restoration: independent sections, no live paralleling.
def topology(kind,n):
    if kind=='common_radial':return [n],[(0,0),(0,1)]
    if kind=='common_spare':return [n],[(0,0),(0,1),(0,0),(0,1)]
    if kind=='dual_section':return [(n+1)//2,n//2],[(0,0),(1,1),(1,0),(0,1)]
    raise ValueError(kind)

def restore(kind,n,r,derate,link,mva,vk,action,event):
    counts,paths=topology(kind,n);counts=list(counts)
    dead_bus=-1;dead_tr=-1;dead_lv=-1
    typ,j=event
    if typ=='gen':counts[j]-=1
    if typ=='mv':counts[j]=0;dead_bus=j
    if typ=='tr':dead_tr=j
    if typ=='lv':dead_lv=j
    s=complex(P0,Q0)/2 if action=='retain' else complex(P1,Q1)/2
    v,send,i=transformer_pf(s,tz(mva,vk),1.)
    transformer_ok=.95<=v<=1.05 and abs(send)<=mva and i<=mva*1e6/(math.sqrt(3)*400)
    options=[]
    for block in (0,1):
        options.append([-1]+[k for k,(b,d) in enumerate(paths) if d==block and b!=dead_bus and counts[b]>0 and k!=dead_tr and block!=dead_lv and transformer_ok])
    candidates=[]
    for assignment in product(*options):
        served=sum(k>=0 for k in assignment)
        # One transformer per load, no parallel secondary feeds.
        per=[sum(k>=0 and paths[k][0]==b for k in assignment) for b in range(len(counts))]
        reserves=[];feasible=True
        for b,num in enumerate(per):
            if not num:continue
            u=unit(num*send,counts[b],r,link)
            if any(capflags([u],r,derate).values()):feasible=False;break
            reserves.append(counts[b]*r*derate-num*send.real)
        if feasible:candidates.append((served,min(reserves) if reserves else 0.,assignment))
    served,reserve,assignment=max(candidates,key=lambda x:(x[0],x[1]))
    return dict(event=list(event),served_blocks=served,served_it_mw=1.5*served,assignment=list(assignment),min_active_reserve_mw=reserve,
        restored_all=served==2)

def topology_screen():
    groups=[];rows=[]
    for kind,(n,r),d,link,act in product(('common_radial','common_spare','dual_section'),(*BANKS,(6,2.),(6,2.5)),(.95,1.),(.02,.06),('retain','inhibit')):
        counts,paths=topology(kind,n)
        events=[('normal',0)]+[(t,j) for t,num in [('gen',len(counts)),('mv',len(counts)),('tr',len(paths)),('lv',2)] for j in range(num)]
        a=[restore(kind,n,r,d,link,3.15,8.,'retain' if t[0]=='normal' else act,t) for t in events]
        rows.extend(dict(kind=kind,n=n,r=r,derate=d,link=link,action=act,**x) for x in a)
        groups.append(dict(kind=kind,n=n,r=r,derate=d,link=link,action=act,by_event={t:dict(cases=sum(x['event'][0]==t for x in a),restored=sum(x['event'][0]==t and x['restored_all'] for x in a)) for t in ('normal','gen','mv','tr','lv')}))
    return groups,rows

def run():
    rs=cases();assert len(rs)==1152
    ids=[i for i,r in enumerate(rs) if r['n']==5 and r['r']==1.5 and r['mva']==3.15 and r['vk'] in (8,10) and r['link']==.06 and r['derate']==.95 and r['H']==1.5 and r['T']==1 and r['R']==.05]
    a,traces=simulate(rs,trace_indices=ids);b,_=simulate(rs,.005)
    good=[(x,z) for x,z in zip(a,b) if x['stop_s'] is None and z['stop_s'] is None]
    df=max(abs(x['nadir']-z['nadir']) for x,z in good);dv=max(abs(x['min_lv']-z['min_lv']) for x,z in good)
    changes=sum(x['passed']!=z['passed'] for x,z in zip(a,b));stops=sum((x['stop_s'] is None)!=(z['stop_s'] is None) for x,z in zip(a,b))
    assert df<.005 and dv<.001 and stops==0
    assert max(x['balance_error'] for x in a)<1e-7
    refs=[]
    for i in ids:
        x=a[i];assert x['stop_s'] is None
        q=reference(rs[i]);e=dict(nadir=abs(x['nadir']-q['nadir']),lv=abs(x['min_lv']-q['min_lv']),final=abs(x['final']['lv']-q['final_lv']))
        assert e['nadir']<.005 and e['lv']<.001 and e['final']<.001
        refs.append(dict(action=x['action'],reference=q,error=e))
    groups=[]
    for (n,r),m,v,act in product(BANKS,(2.5,3.15),(6.,8.,10.),('retain','inhibit80')):
        z=[x for x in a if x['n']==n and x['r']==r and x['mva']==m and x['vk']==v and x['action']==act];assert len(z)==32
        groups.append(dict(n=n,r=r,mva=m,vk=v,action=act,cases=len(z),passed=sum(x['passed'] for x in z),stopped=sum(x['stop_s'] is not None for x in z),
            min_lv=min(x['min_lv'] for x in z),nadir=min(x['nadir'] for x in z),max_transformer_i=max(x['max_transformer_i'] for x in z),max_loss_kw=max(x['max_loss_kw'] for x in z)))
    tg,tr=topology_screen()
    return dict(classification='symmetric MV generator loss dynamics plus separate post-isolation static assignment',cases=len(rs),passed=sum(x['passed'] for x in a),step_nadir_error=df,step_lv_error=dv,step_pass_changes=changes,step_stop_changes=stops,max_balance=max(x['balance_error'] for x in a),max_network_error=max(x['network_error'] for x in a),
        groups=groups,references=refs,examples=[a[i] for i in ids],topology_cases=len(tr),topology_groups=tg,rows=a,topology_rows=tr,traces={str(i):z for i,z in traces.items()})

def main():
    d=run();Path('mv-resilience-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('rows','topology_rows','traces','topology_groups')},indent=2,allow_nan=False))
    # Compact topology counts for each architecture, minimum over all eight variants.
    print(json.dumps(dict(topology_summary=[dict(kind=k,n=n,r=r,events={t:min(x['by_event'][t]['restored'] for x in d['topology_groups'] if x['kind']==k and x['n']==n and x['r']==r) for t in ('normal','gen','mv','tr','lv')}) for k,(n,r) in product(('common_radial','common_spare','dual_section'),(*BANKS,(6,2.),(6,2.5)))]),indent=2))

if __name__=='__main__':main()
