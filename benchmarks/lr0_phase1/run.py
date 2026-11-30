"""Cross-check own Newton solver against native pandapower on matching cases."""
import importlib.metadata
import json
from pathlib import Path
import numpy as np
import pandapower as pp
from ac_solver import branch_power
from cases import two_bus,three_bus
from published import ct158_case,eaton,cable

def native_cross(case):
    b,r=case(); v=r['voltage']; n=len(v)
    net=pp.create_empty_network(sn_mva=100,f_hz=50)
    buses=[pp.create_bus(net,vn_kv=20) for _ in v]
    pp.create_ext_grid(net,buses[0],vm_pu=1 if n==2 else 1.02,va_degree=0)
    if n==2: pp.create_load(net,buses[1],p_mw=2,q_mvar=.8)
    else:
        pp.create_gen(net,buses[1],p_mw=10,vm_pu=1.01)
        pp.create_load(net,buses[2],p_mw=30,q_mvar=10)
    for br in b:
        pp.create_line_from_parameters(net,buses[br.f],buses[br.t],length_km=1,r_ohm_per_km=br.r*4,x_ohm_per_km=br.x*4,c_nf_per_km=0,max_i_ka=10)
    pp.runpp(net,algorithm='nr',calculate_voltage_angles=True,numba=False,tolerance_mva=1e-9,enforce_q_lims=False)
    assert net.converged
    av=net.res_bus.vm_pu.to_numpy();aa=net.res_bus.va_degree.to_numpy()
    power=np.array([branch_power(br,v)*100 for br in b])
    native=net.res_line[['p_from_mw','q_from_mvar','p_to_mw','q_to_mvar']].to_numpy()
    own=np.column_stack((power[:,0].real,power[:,0].imag,power[:,1].real,power[:,1].imag))
    dv=float(np.max(abs(av-abs(v))));da=float(np.max(abs(aa-np.angle(v,deg=True))));df=float(np.max(abs(native-own)))
    assert dv<1e-8 and da<1e-6 and df<1e-6
    return dict(voltage_pu=abs(v).tolist(),angle_deg=np.angle(v,deg=True).tolist(),injection_mw=(r['injection'].real*100).tolist(),injection_mvar=(r['injection'].imag*100).tolist(),iterations=r['iterations'],residual_pu=r['residual'],max_voltage_error_pu=dv,max_angle_error_deg=da,max_branch_error_mw_mvar=df)

def main():
    assert importlib.metadata.version('pandapower')=='3.5.6'
    data=dict(classification='bounded benchmark verification, no design approval',pandapower='3.5.6',two_bus=native_cross(two_bus),three_bus=native_cross(three_bus),
              ct158=[dict(closed=c,c11=ct158_case(c,1.1),c10=ct158_case(c,1.0)) for c in [False,True]],eaton=eaton(),cable=cable())
    s=json.dumps(data,indent=2,allow_nan=False);print(s);Path('lr0-phase1-results.json').write_text(s+'\n')
if __name__=='__main__':main()
