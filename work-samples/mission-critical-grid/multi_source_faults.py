"""Balanced initial RMS fault networks; physical ohms, phase volts and amps.
Separate source contributions by superposition. No generator/UPS dynamic or IEC certification.
"""
import json
import math
from pathlib import Path
from itertools import product
import numpy as np
from dataclasses import dataclass
ROOT=Path(__file__).parent
def read(n):return json.loads((ROOT/n).read_text())

@dataclass(frozen=True)
class Branch:
    name:str
    a:int
    b:int
    z:complex

@dataclass(frozen=True)
class Source:
    name:str
    bus:int
    z:complex|None
    emf:complex=0j
    injection:complex=0j
    # z=None: specified ideal current injection, never inferred from UPS dynamics.

def solve(n,branches,sources,f,zf=0j):
    """Zbus solution and independent augmented nodal constraint comparison.
    All voltage-source impedances retained when deactivating individual emfs.
    """
    Y=np.zeros((n,n),complex);J=np.zeros((n,len(sources)),complex)
    for b in branches:
        y=1/b.z
        Y[b.a,b.a]+=y;Y[b.b,b.b]+=y;Y[b.a,b.b]-=y;Y[b.b,b.a]-=y
    for j,s in enumerate(sources):
        if s.z is not None:Y[s.bus,s.bus]+=1/s.z;J[s.bus,j]=s.emf/s.z
        else:J[s.bus,j]=s.injection
    e=np.eye(n,dtype=complex)[:,f]
    M=np.block([[Y,e[:,None]],[e[None,:],np.array([[-zf]],complex)]])
    ref=np.linalg.solve(M,np.vstack([J,np.zeros((1,len(sources)),complex)]))
    Vopen=np.linalg.solve(Y,J);Zf=np.linalg.solve(Y,e)
    contrib=Vopen[f,:]/(Zf[f]+zf)
    V=Vopen-Zf[:,None]*contrib
    error=float(np.max(abs(np.vstack([V,contrib])-ref)))
    assert error<1e-6
    v=V.sum(axis=1);i=contrib.sum()
    src={s.name:(s.emf-v[s.bus])/s.z if s.z is not None else s.injection for s in sources}
    flows={b.name:(v[b.a]-v[b.b])/b.z for b in branches}
    assert abs(sum(src.values())-i)<1e-6
    assert np.max(abs(Y@v-J.sum(axis=1)+e*i))<1e-6
    assert abs(v[f]-zf*i)<1e-7
    return dict(fault=i,contributions=dict(zip([s.name for s in sources],contrib)),sources=src,branches=flows,voltage=v,error=error)

def pairs(z):return [float(z.real),float(z.imag)]
def record(r):
    return dict(fault_ka=abs(r['fault'])/1000,fault_phasor_a=pairs(r['fault']),
        contributions={k:dict(ka=abs(v)/1000,phasor_a=pairs(v)) for k,v in r['contributions'].items()},
        source_terminal_ka={k:abs(v)/1000 for k,v in r['sources'].items()},
        branch_ka={k:abs(v)/1000 for k,v in r['branches'].items()},
        scalar_contribution_sum_ka=sum(abs(v) for v in r['contributions'].values())/1000,
        augmented_error=r['error'])

def published():
    # Boutsika & Papathanassiou (2008), Table 2, printed rounded impedances in ohms
    # referred to common 20 kV bus. Retain historical converter scalar convention.
    E=1.1*20000/math.sqrt(3)
    parallel=lambda a,b:1/(1/a+1/b)
    z={'grid':complex(.016,.161)+complex(.026,1.682),
       'WF2':(complex(7.434,74.338)+complex(6.963,28.164))/6+complex(2.231,3.398),
       'WF3':(complex(6.055,60.552)+complex(4.441,23.812))/6+9.333j+complex(2.312,3.455),
       'SHEP':parallel(complex(4.548,31.771),complex(8.9,57.769))+complex(1.613,2.505)}
    # WF1 converter k=1.5, 6x866 A, 20/0.4 kV ratio.
    conv=6*1.5*866/50
    src=[Source(k,0,v,E) for k,v in z.items()]
    r=solve(1,[],src,0)
    currents={k:abs(v)/1000 for k,v in r['contributions'].items()}
    currents['WF1']=conv/1000
    target={'grid':6.889,'WF1':.156,'WF2':.605,'WF3':.468,'SHEP':.541}
    scalar=sum(currents.values())*math.sqrt(3)*20
    hybrid=(abs(r['fault'])+conv)/1000*math.sqrt(3)*20
    errors={k:abs(currents[k]-target[k])/target[k] for k in target}
    assert max(errors.values())<.005 and abs(scalar-299.96)/299.96<.005 and abs(hybrid-299.28)/299.28<.005
    # Alternative explicit phasor convention, not paper's reported hybrid sum.
    ph=solve(1,[],src+[Source('WF1',0,None,injection=-1j*conv)],0)
    return dict(current_ka=currents,target_ka=target,relative_errors=errors,scalar_mva=scalar,hybrid_mva=hybrid,
        target_scalar_mva=299.96,target_hybrid_mva=299.28,explicit_inductive_phasor_mva=abs(ph['fault'])/1000*math.sqrt(3)*20,
        rounded_impedance_ohm={k:pairs(v) for k,v in z.items()})

def campus():
    d=read('EQUIPMENT_DUTY_NATIVE_RESULTS.json')
    u=next(r for r in d['normal_max'] if r['bus']=='B01-A-LV' and r['clearing_s']==.1)
    zu=complex(*u['z_ohm']);E=400/math.sqrt(3);zg=.000330+1j*.144*400**2/3555000
    # Utility equiv already includes network/transformer path; gen no-load emf 1 pu.
    # Common transfer bus 0; independent generator terminals 1,2; downstream bus 3.
    # Build only energized source nodes, no floating disconnected nodes.
    rows=[]
    for mode,scale,zshared,rf in product(('utility','gen1','gen2','overlap'),(.5,1.,2.),(0.0002+0.0003j,.001+0.0015j),(0.,.002)):
        names={'utility':['U'],'gen1':['G1'],'gen2':['G1','G2'],'overlap':['U','G1','G2']}[mode]
        f=len(names)+1;branches=[];sources=[]
        for j,name in enumerate(names,1):
            # utility port already includes transformer and feeder; connect to bus via
            # explicit assumed transfer link, gen links deliberately unequal.
            link=(.0001+.00015j if name=='U' else (.0002+.0004j if name=='G1' else .0004+.0006j))*scale
            branches.append(Branch(name+'_link',j,0,link))
            sources.append(Source(name,j,zu if name=='U' else zg,1.1*E if name=='U' else E))
        branches.append(Branch('common_feeder',0,f,zshared))
        r=solve(f+1,branches,sources,f,rf)
        # Independently reduce each source path and shared feeder (general complex emfs).
        z=[s.z+b.z for s,b in zip(sources,branches)]
        y=sum(1/x for x in z);eq=sum(s.emf/x for s,x in zip(sources,z))/y
        ref=eq/(1/y+zshared+rf)
        assert abs(r['fault']-ref)<1e-6
        rows.append(dict(mode=mode,link_scale=scale,shared_ohm=pairs(zshared),fault_r_ohm=rf,**record(r)))
    # Isolated inverter outputs: compare OEM capability points, no assumed phase or voltage
    # source connection, and never sum with utility or generators.
    ups=read('literature_equipment.json')['ups']['inverter_3ph_bypass_unavailable']
    return dict(rows=rows,utility_z_ohm=pairs(zu),generator_z_ohm=pairs(zg),
        ups_points=[dict(time_ms=t,normal_a=a,battery_a=b) for t,a,b in zip(ups['time_ms'],ups['normal_a'],ups['battery_a'])])

def native():
    """Independent synthetic all-voltage-source equivalent, not actual gen model.
    All emf=1.1 pu for matching equivalent-source convention.
    """
    import pandapower as pp
    from pandapower.shortcircuit import calc_sc
    E=1.1*400/math.sqrt(3);zs=[.001+.006j,.002+.009j];links=[Branch('L1',0,2,.0002+.0005j),Branch('L2',1,2,.0004+.0006j),Branch('common',2,3,.001+.0015j)]
    rows=[]
    for num in (1,2):
        n=pp.create_empty_network(sn_mva=1,f_hz=50)
        for j in range(4):pp.create_bus(n,vn_kv=.4)
        src=[Source(str(j),j,z,E) for j,z in enumerate(zs[:num])]
        b=[l for l in links if l.a!=1 or num==2]
        if num==1:n.bus.at[1,'in_service']=False
        for s in src:pp.create_ext_grid(n,s.bus,s_sc_max_mva=1.1*.4**2/abs(s.z),rx_max=s.z.real/s.z.imag)
        for l in b:pp.create_line_from_parameters(n,l.a,l.b,1,l.z.real,l.z.imag,0,10)
        # Single-source solve uses compact labels to avoid floating inactive bus.
        ids=[0,2,3] if num==1 else [0,1,2,3];ix={k:j for j,k in enumerate(ids)}
        br=[Branch(l.name,ix[l.a],ix[l.b],l.z) for l in b]
        ss=[Source(s.name,ix[s.bus],s.z,s.emf) for s in src]
        for target in (2,3):
            calc_sc(n,bus=target,fault='3ph',case='max',lv_tol_percent=10,ip=False,ith=False,use_pre_fault_voltage=False)
            val=float(n.res_bus_sc.at[target,'ikss_ka']);ref=abs(solve(len(ids),br,ss,ix[target])['fault'])/1000
            rows.append(dict(sources=num,target=target,native_ka=val,reference_ka=ref,error=abs(val-ref)/ref))
    assert max(r['error'] for r in rows)<1e-8
    return rows

def main():
    pub=published();c=campus();n=native()
    d=dict(classification='historical table reconstruction and synthetic initial phasor network; not actual operating or equipment approval',published=pub,campus=c,native=n)
    Path('multi-source-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(published=pub,native=n,states=len(c['rows']),max_augmented_error=max(r['augmented_error'] for r in c['rows']),
       summary={m:dict(min_ka=min(r['fault_ka'] for r in c['rows'] if r['mode']==m),max_ka=max(r['fault_ka'] for r in c['rows'] if r['mode']==m)) for m in ('utility','gen1','gen2','overlap')},
       example=[r for r in c['rows'] if r['link_scale']==1 and r['shared_ohm']==[.0002,.0003] and r['fault_r_ohm']==0]),indent=2,allow_nan=False))
if __name__=='__main__':main()
