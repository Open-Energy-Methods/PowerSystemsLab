"""Bounded campus-inspired grounding sensitivity and native reference cases."""
import math
import json
from pathlib import Path
import numpy as np
import pandapower as pp
from pandapower.shortcircuit import calc_sc
from campus import inputs
from contingencies import index
from distribution_study import network
from utility_fault_screen import zsource,ztrafo
from grounding import fault,direct_phase,driving_point

def zpositive(a,level,case):
    z=zsource(a,case)+ztrafo(a,a['hv_transformer'],case)
    kv=20.
    if level in ('feeder','lv'):
        f=a['mv_feeder'];r=f['r_ohm_per_km']*(1+.004*70) if case=='min' else f['r_ohm_per_km']
        z+=complex(r,f['x_ohm_per_km'])*f['length_km']*a['base_mva']/kv**2
    if level=='lv':
        z+=ztrafo(a,a['lv_transformer'],case);kv=.4
    c=1.1 if case=='max' else (.9 if level=='lv' else 1.)
    return z*kv**2/a['base_mva'],c*kv*1000/math.sqrt(3)

def native_ll(a):
    rows=[]
    for outage,side in [(None,'A'),(('hv_transformer','B'),'B'),(('mv_bus','A'),'B')]:
        for case in ('max','min'):
            n,_,live,_=network(a,outage,tap=0);n.load['in_service']=False;n.line['endtemp_degree']=90.
            for level,name in [('mv','MV-'+side),('feeder','B01-'+side+'-MV'),('lv','B01-'+side+'-LV')]:
                b=index(n.bus,name);assert b in live
                calc_sc(n,bus=b,fault='2ph',case=case,lv_tol_percent=10,ip=False,ith=False,use_pre_fault_voltage=False,branch_results=False)
                z,e=zpositive(a,level,case);ref=max(abs(fault(e,None,z,z,'BC')['abc']))/1000
                val=float(n.res_bus_sc.at[b,'ikss_ka']);rows.append(dict(outage=outage,case=case,bus=name,native_ka=val,reference_ka=ref,error=abs(val-ref)/ref))
    return rows

def native_reference():
    # Separate 20 kV, 100 MVA line case; source and line zero seq explicitly specified.
    # No transformer zero-sequence implementation claimed.
    rows=[]
    for case in ('max','min'):
        for loc in ('source','end'):
            n=pp.create_empty_network(sn_mva=100,f_hz=50)
            b=pp.create_bus(n,vn_kv=20);end=pp.create_bus(n,vn_kv=20)
            pp.create_ext_grid(n,b,s_sc_max_mva=500,s_sc_min_mva=250,rx_max=.1,rx_min=.1,x0x_max=2.,x0x_min=2.,r0x0_max=.3,r0x0_min=.3)
            pp.create_line_from_parameters(n,b,end,length_km=2,r_ohm_per_km=.2,x_ohm_per_km=.15,c_nf_per_km=0,max_i_ka=1,r0_ohm_per_km=.6,x0_ohm_per_km=.45,c0_nf_per_km=0,endtemp_degree=90)
            c=1.1 if case=='max' else 1.;s=500 if case=='max' else 250
            x=c*20**2/s/math.sqrt(1.01)
            z1=complex(.1*x,x);z0=complex(.6*x,2*x)
            if loc=='end':
                fac=1 if case=='max' else 1.28
                z1+=2*complex(.2*fac,.15);z0+=2*complex(.6*fac,.45)
            e=c*20000/math.sqrt(3)
            for name,kind in [('3ph','ABC'),('2ph','BC'),('1ph','AG')]:
                calc_sc(n,bus=b if loc=='source' else end,fault=name,case=case,lv_tol_percent=10,ip=False,ith=False,use_pre_fault_voltage=False)
                val=float(n.res_bus_sc.at[b if loc=='source' else end,'ikss_ka'])
                ref=max(abs(fault(e,z0,z1,z1,kind)['abc']))/1000
                rows.append(dict(case=case,location=loc,fault=kind,native_ka=val,reference_ka=ref,error=abs(val-ref)/ref))
    return rows

def sensitivity(a):
    rows=[]
    for level in ('feeder','lv'):
        for case in ('max','min'):
            z,e=zpositive(a,level,case)
            # Hypothetical Dyn LV: delta blocks HV zero sequence, grounded wye local return.
            # Z0=nominal LV leakage (not OEM data). MV: separate grounding transformer
            # 1.5+j4 ohm equivalent, with assumed feeder zero sequence 3x positive series.
            for rn in ((0,10,40) if level=='feeder' else (0,.01,.05,.2)):
                for rf in ((0,5) if level=='feeder' else (0,.02)):
                    if level=='lv':
                        t=a['lv_transformer'];r=t['vkr_percent']/100
                        zt=complex(r,math.sqrt((t['vk_percent']/100)**2-r*r))*.4**2/t['mva']
                        z0=driving_point(2,[],[(1,zt+3*rn)],1)
                    else:
                        f=a['mv_feeder'];fac=1 if case=='max' else 1.28
                        zf=3*f['length_km']*complex(f['r_ohm_per_km']*fac,f['x_ohm_per_km'])
                        z0=driving_point(2,[(0,1,zf)],[(0,complex(1.5,4)+3*rn)],1)
                    for kind in ('ABC','BC','AG','BCG'):
                        res=fault(e,z0,z,z,kind,rf);ref=direct_phase(e,z0,z,z,kind,rf)
                        err=float(np.max(abs(res['abc']-ref))/max(1,np.max(abs(ref))))
                        rows.append(dict(level=level,case=case,rn_ohm=rn,rf_ohm=rf,fault=kind,z0_ohm=[z0.real,z0.imag],phase_a=abs(res['abc'][0]),phase_b=abs(res['abc'][1]),phase_c=abs(res['abc'][2]),ground_a=abs(res['ground']),neutral_loss_kw=abs(res['ground'])**2*rn/1000,phase_reference_error=err))
    return rows

def main():
    a=inputs();ll=native_ll(a);ref=native_reference();rows=sensitivity(a)
    err=max(x['error'] for x in ll+ref);phase_err=max(x['phase_reference_error'] for x in rows)
    d=dict(classification='synthetic local Thevenin and sequence sensitivity; not actual earth fault duty',campus_ll=ll,native_reference=ref,sensitivity=rows,max_native_error=err,max_phase_reference_error=phase_err)
    Path('grounding-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(campus_ll=ll,native_reference=ref,states=len(rows),max_native_error=err,max_phase_reference_error=phase_err,selected=[x for x in rows if x['case']=='min' and x['rf_ohm']==0 and x['fault']=='AG']),indent=2))
    assert len(ll)==18 and len(ref)==12 and len(rows)==112
    assert err<.01 and phase_err<1e-10
if __name__=='__main__':main()
