"""Steady-state architecture and no-load initial fault screen; not transfer or hardware qualification."""
import json, math
from itertools import product
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from generation_architecture import P0,P1,Q0,Q1,XPP,RPP
from multi_source_faults import Branch,Source,solve

VLL=400.;E=VLL/math.sqrt(3)
BANKS=((5,1.5),(4,2.),(5,2.))
TIES=(None,.00025,.0005,.001,.002,.004)
def genz(r,l):
    zb=VLL**2/(r/.8*1e6)
    return zb*complex(RPP+.1*l,XPP+l)

def loads(action):
    return complex(P0,Q0)/2 if action=='retain' else complex(P1,Q1)/2

def unit(pq,n,r,l,v=1.):
    """Terminal of individual generator behind lossless connection reactance."""
    s=r/.8;pu=pq/(n*s);i=abs(pu)/v
    term=complex(pu.real,pu.imag+l*i*i)
    return dict(p_mw=float(pq.real/n),q_mvar=float(term.imag*s),mva=float(abs(term)*s),current_pu=float(i))

def capflags(units,r,derate):
    return dict(active=any(u['p_mw']>r*derate+1e-8 or u['p_mw']<0 for u in units),
                reserve=any(u['p_mw']>.95*r*derate+1e-8 for u in units),
                stator=any(u['current_pu']>1+1e-9 or u['mva']>r/.8+1e-9 for u in units))

def tie_flow(angle,z):
    va=E*complex(math.cos(angle),math.sin(angle));vb=E
    i=(va-vb)/z
    return 3*va*i.conjugate()/1e6,-3*vb*i.conjugate()/1e6,abs(i)

def lv_pf(counts,r,l,derate,action,tie):
    """Both section bus voltages regulated at 1 pu, equal per-unit P sharing if tied.
    This is a feasible scheduled equilibrium, not a dynamic controller model."""
    load=loads(action);a,b=counts
    if tie is None:
        sa=sb=0j;current=0.;ang=0.
    else:
        z=complex(.02*tie,tie)
        def f(d):
            sa,sb,_=tie_flow(d,z)
            return (load+sa).real/a-(load+sb).real/b
        ang=brentq(f,-math.pi/4,math.pi/4,xtol=1e-14)
        sa,sb,current=tie_flow(ang,z)
    units=[unit(load+sa,a,r,l),unit(load+sb,b,r,l)]
    flags=capflags(units,r,derate)
    # Continuous current comparisons are hypothetical equipment envelopes.
    section_i=[abs(load+sa)*1e6/(math.sqrt(3)*VLL),abs(load+sb)*1e6/(math.sqrt(3)*VLL)]
    flags['section_current']=max(section_i)>5000
    flags['tie_current']=current>2500
    assert abs(sum(u['p_mw']*n for u,n in zip(units,counts))-(2*load+sa+sb).real)<1e-10
    return dict(units=units,angle_deg=math.degrees(ang),tie_current_a=current,tie_from_mw=sa.real,tie_to_mw=sb.real,
        tie_loss_kw=(sa+sb).real*1000,section_current_a=section_i,flags=flags,pass_pf=not any(flags.values()))

def lv_fault(counts,r,l,tie):
    z=genz(r,l);a,b=counts;za=z/a;zb=z/b
    out=[]
    for f in (0,1):
        if tie is None:
            v=E/(za if f==0 else zb);ref=v
            d=solve(1,[],[Source('local',0,za if f==0 else zb,E)],0)
            tie_i=0.
        else:
            t=complex(.02*tie,tie)
            d=solve(2,[Branch('tie',0,1,t)],[Source('A',0,za,E),Source('B',1,zb,E)],f)
            ref=E/(za if f==0 else zb)+E/((zb if f==0 else za)+t)
            v=d['fault'];tie_i=abs(d['branches']['tie'])/1000
        err=abs(d['fault']-ref);assert err<1e-6
        out.append(dict(section=f,initial_ka=abs(v)/1000,tie_ka=tie_i,error_a=err))
    return out

def tz(mva,vk):
    # vkr=1% on transformer nameplate, rated ratio; LV-referred ohms.
    return VLL**2/(mva*1e6)*complex(.01,math.sqrt((vk/100)**2-.01**2))

def transformer_pf(load,z,vm):
    # Exact high-voltage quadratic in |V_phase|² for a constant PQ receiving load.
    s=load*1e6/3;vs=E*vm
    b=vs*vs-2*(z*s.conjugate()).real
    disc=b*b-4*abs(z*s)**2
    assert b>0 and disc>0
    v=math.sqrt((b+math.sqrt(disc))/2)
    i=s.conjugate()/v
    source=v+z*i
    assert abs(abs(source)-vs)<1e-8
    send=3*source*i.conjugate()/1e6
    assert abs(send-load-3*z*abs(i)**2/1e6)<1e-10
    return v/E,send,abs(i)

def mv_pf(n,r,l,derate,action,mva,vk,vm,kv):
    load=loads(action);v,send,i=transformer_pf(load,tz(mva,vk),vm)
    u=unit(2*send,n,r,l,vm)
    flags=capflags([u],r,derate)
    flags['voltage']=not .95<=v<=1.05
    flags['transformer']=max(abs(send),abs(load))>mva or i>mva*1e6/(math.sqrt(3)*VLL)
    flags['lv_current']=i>5000
    mv_i=abs(2*send)*1e6/(math.sqrt(3)*kv*1000*vm)
    flags['mv_current']=mv_i>630
    return dict(lv_v=v,unit=u,transformer_send_mw=send.real,transformer_send_mvar=send.imag,transformer_loss_kw=(send-load).real*2000,
        lv_current_a=i,mv_current_a=mv_i,flags=flags,pass_pf=not any(flags.values()))

def mv_fault(n,r,l,mva,vk,kv):
    z=genz(r,l)/n;t=tz(mva,vk)
    d=solve(3,[Branch('TA',0,1,t),Branch('TB',0,2,t)],[Source('bank',0,z,E)],1)
    ref=E/(z+t);err=abs(d['fault']-ref);assert err<1e-6
    return dict(mv_bus_ka=abs(E/z)/1000*.4/kv,lv_bus_ka=abs(ref)/1000,error_a=err)

def native_checks():
    import pandapower as pp
    from pandapower.shortcircuit import calc_sc
    rows=[]
    # Independent AC load-flow verification of selected tied-LV points.
    for counts,tie,action in product(((3,2),(3,1)),(.00025,.002),('retain','inhibit')):
        d=lv_pf(counts,1.5,.02,.95,action,tie)
        n=pp.create_empty_network(sn_mva=5,f_hz=50)
        a=pp.create_bus(n,vn_kv=.4);b=pp.create_bus(n,vn_kv=.4)
        pp.create_ext_grid(n,a,vm_pu=1.)
        pp.create_gen(n,b,p_mw=d['units'][1]['p_mw']*counts[1],vm_pu=1.)
        load=loads(action)
        for k in (a,b):pp.create_load(n,k,p_mw=load.real,q_mvar=load.imag)
        line=pp.create_line_from_parameters(n,a,b,1,.02*tie,tie,0,10)
        pp.runpp(n,calculate_voltage_angles=True,numba=False,tolerance_mva=1e-10)
        err=abs(float(n.res_line.at[line,'p_from_mw'])-d['tie_from_mw'])
        assert err<1e-7
        rows.append(dict(kind='lv_pf',error=err))
    # Actual voltage-ratio transformers, no iron loss or magnetizing current.
    for kv,mva,vk,vm in product((11.,20.),(2.5,3.15),(6.,10.),(1.,1.025)):
        n=pp.create_empty_network(sn_mva=5,f_hz=50)
        a=pp.create_bus(n,vn_kv=kv);b=pp.create_bus(n,vn_kv=.4)
        pp.create_ext_grid(n,a,vm_pu=vm)
        pp.create_transformer_from_parameters(n,a,b,sn_mva=mva,vn_hv_kv=kv,vn_lv_kv=.4,vk_percent=vk,vkr_percent=1.,pfe_kw=0.,i0_percent=0.,shift_degree=0)
        load=loads('retain');pp.create_load(n,b,p_mw=load.real,q_mvar=load.imag)
        pp.runpp(n,calculate_voltage_angles=True,numba=False,tolerance_mva=1e-10)
        v,send,i=transformer_pf(load,tz(mva,vk),vm)
        err=max(abs(float(n.res_bus.at[b,'vm_pu'])-v),abs(float(n.res_ext_grid.iloc[0].p_mw)-send.real),abs(float(n.res_ext_grid.iloc[0].q_mvar)-send.imag))
        assert err<1e-7
        rows.append(dict(kind='mv_pf',error=err))
    # Fault comparison: LV-referred equivalent with no IEC transformer correction.
    # pp max-voltage factor 1.1; divide native result by 1.1 for 1 pu emf benchmark.
    for tie in (.00025,.002,.004):
        n=pp.create_empty_network(sn_mva=5,f_hz=50);a=pp.create_bus(n,vn_kv=.4);b=pp.create_bus(n,vn_kv=.4)
        for bus,k in ((a,3),(b,2)):
            z=genz(1.5,.02)/k
            pp.create_ext_grid(n,bus,s_sc_max_mva=1.1*.4**2/abs(z),rx_max=z.real/z.imag)
        pp.create_line_from_parameters(n,a,b,1,.02*tie,tie,0,10)
        d=lv_fault((3,2),1.5,.02,tie)
        for bus in (a,b):
            calc_sc(n,bus=bus,case='max',fault='3ph',lv_tol_percent=10,use_pre_fault_voltage=False)
            err=abs(float(n.res_bus_sc.at[bus,'ikss_ka'])/1.1-d[bus]['initial_ka'])
            assert err<1e-6
            rows.append(dict(kind='lv_fault',error=err))
    return rows

def run():
    lv=[];mv=[]
    for (n,r),l,d,tie,action,state in product(BANKS,(.02,.06),(.95,1.),TIES,('retain','inhibit'),('normal','loss_A','loss_B')):
        a=(n+1)//2;b=n-a
        counts=(a-(state=='loss_A'),b-(state=='loss_B'))
        pf=lv_pf(counts,r,l,d,action,tie);f=lv_fault(counts,r,l,tie)
        maxf=max(x['initial_ka'] for x in f)
        lv.append(dict(n=n,rating_mw=r,link=l,derate=d,tie_ohm=tie,action=action,state=state,counts=counts,pf=pf,faults=f,max_lv_fault_ka=maxf,
                       pass65=bool(pf['pass_pf'] and maxf<=65),pass85=bool(pf['pass_pf'] and maxf<=85)))
    for (n,r),l,d,kv,mva,vk,vm,action,state in product(BANKS,(.02,.06),(.95,1.),(11.,20.),(2.5,3.15),(6.,8.,10.),(1.,1.025),('retain','inhibit'),('normal','loss')):
        k=n-(state=='loss')
        pf=mv_pf(k,r,l,d,action,mva,vk,vm,kv);f=mv_fault(k,r,l,mva,vk,kv)
        mv.append(dict(n=n,rating_mw=r,link=l,derate=d,kv=kv,mva=mva,vk=vk,vm=vm,action=action,state=state,pf=pf,fault=f,
            pass65=bool(pf['pass_pf'] and f['lv_bus_ka']<=65 and f['mv_bus_ka']<=16),
            pass85=bool(pf['pass_pf'] and f['lv_bus_ka']<=85 and f['mv_bus_ka']<=16)))
    # Group action applies in postloss only: normal always retains charging.
    groups=[]
    for (n,r),tie,action in product(BANKS,TIES,('retain','inhibit')):
        z=[x for x in lv if x['n']==n and x['rating_mw']==r and x['tie_ohm']==tie and x['action']==('retain' if x['state']=='normal' else action)]
        assert len(z)==12
        groups.append(dict(n=n,rating_mw=r,kind='LV',tie_ohm=tie,action=action,cases=len(z),
            pf_pass=sum(x['pf']['pass_pf'] for x in z),pass65=sum(x['pass65'] for x in z),pass85=sum(x['pass85'] for x in z),
            max_lv_fault_ka=max(x['max_lv_fault_ka'] for x in z),max_tie_a=max(x['pf']['tie_current_a'] for x in z),max_section_a=max(max(x['pf']['section_current_a']) for x in z),max_loss_kw=max(x['pf']['tie_loss_kw'] for x in z)))
    for (n,r),kv,mva,vk,vm,action in product(BANKS,(11.,20.),(2.5,3.15),(6.,8.,10.),(1.,1.025),('retain','inhibit')):
        z=[x for x in mv if x['n']==n and x['rating_mw']==r and x['kv']==kv and x['mva']==mva and x['vk']==vk and x['vm']==vm and x['action']==('retain' if x['state']=='normal' else action)]
        assert len(z)==8
        groups.append(dict(n=n,rating_mw=r,kind='MV',kv=kv,mva=mva,vk=vk,vm=vm,action=action,cases=len(z),pf_pass=sum(x['pf']['pass_pf'] for x in z),pass65=sum(x['pass65'] for x in z),pass85=sum(x['pass85'] for x in z),
            max_lv_fault_ka=max(x['fault']['lv_bus_ka'] for x in z),max_mv_fault_ka=max(x['fault']['mv_bus_ka'] for x in z),min_v=min(x['pf']['lv_v'] for x in z),max_lv_a=max(x['pf']['lv_current_a'] for x in z),max_mv_a=max(x['pf']['mv_current_a'] for x in z),max_loss_kw=max(x['pf']['transformer_loss_kw'] for x in z)))
    native=native_checks()
    return dict(classification='scheduled static AC equilibria and no-load initial fault screening; not dynamic transfer qualification',
      lv_cases=len(lv),mv_cases=len(mv),groups=groups,native=native,
      max_nodal_error_a=max([f['error_a'] for x in lv for f in x['faults']]+[x['fault']['error_a'] for x in mv]),
      lv_rows=lv,mv_rows=mv)

def main():
    d=run();Path('sectionalised-generation-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('lv_rows','mv_rows')},indent=2,allow_nan=False))
if __name__=='__main__':main()
