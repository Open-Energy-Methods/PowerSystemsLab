"""Synthetic utility-only three-phase initial symmetrical fault screen.
Historical pandapower 2016-method comparison. No breaker duty or design approval.
"""
import math
import json
from pathlib import Path
from campus import inputs
from contingencies import index
from distribution_study import network
from pandapower.shortcircuit import calc_sc

def zsource(a,case):
    c=1.1 if case=='max' else 1.
    z=c*a['base_mva']/a['grid']['sc_'+case+'_mva']
    rx=a['grid']['rx'];x=z/math.sqrt(1+rx*rx)
    return complex(rx*x,x)

def ztrafo(a,t,case):
    r=t['vkr_percent']/100; x=math.sqrt((t['vk_percent']/100)**2-r*r)
    kt=.95*1.1/(1+.6*x) if case=='max' else 1.
    return kt*complex(r,x)*a['base_mva']/t['mva']

def independent(a,level,case,temp=90):
    # All transformer nominal ratios match bus voltage bases, no taps in SC cases.
    z=zsource(a,case)+ztrafo(a,a['hv_transformer'],case)
    kv=a['hv_transformer']['lv_kv']
    if level in ('feeder','lv'):
        f=a['mv_feeder'];r=f['r_ohm_per_km']*(1+.004*(temp-20)) if case=='min' else f['r_ohm_per_km']
        z+=complex(r,f['x_ohm_per_km'])*f['length_km']*a['base_mva']/kv**2
    if level=='lv':
        z+=ztrafo(a,a['lv_transformer'],case);kv=a['lv_transformer']['lv_kv']
    c=1.1 if case=='max' else (.90 if level=='lv' else 1.)
    return c*a['base_mva']/(math.sqrt(3)*kv*abs(z))

def main():
    a=inputs();rows=[]
    for outage,side in [(None,'A'),(('hv_transformer','B'),'B'),(('mv_bus','A'),'B')]:
        for case in ('max','min'):
            n,_,live,_=network(a,outage,tap=0)
            n.load['in_service']=False
            n.line['endtemp_degree']=90.
            targets=[('mv','MV-'+side),('feeder','B01-'+side+'-MV'),('lv','B01-'+side+'-LV')]
            for level,name in targets:
                bus=index(n.bus,name)
                assert bus in live
                calc_sc(n,bus=bus,fault='3ph',case=case,lv_tol_percent=10,ip=False,ith=False,use_pre_fault_voltage=False,branch_results=False)
                current=float(n.res_bus_sc.at[bus,'ikss_ka']);ref=independent(a,level,case)
                rows.append(dict(outage=outage,case=case,bus=name,native_ka=current,reference_ka=ref,relative_error=abs(current-ref)/ref))
    data=dict(classification='synthetic utility-only initial symmetrical 3ph benchmark; not campus equipment duty',rows=rows,max_relative_error=max(r['relative_error'] for r in rows))
    Path('utility-fault-screen.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(json.dumps(data,indent=2,allow_nan=False))
    assert len(rows)==18 and data['max_relative_error']<.01
if __name__=='__main__':main()
