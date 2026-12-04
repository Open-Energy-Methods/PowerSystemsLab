"""Utility-only radial three-phase duty screen, 50 Hz; educational, not design approval."""
from copy import deepcopy
import math
import json
from pathlib import Path
from campus import inputs
from contingencies import index
from distribution_study import network
from grounding_study import zpositive
from pandapower.shortcircuit import calc_sc

def duty(z,e,tk,contact=.05):
    if z.real<=0 or z.imag<=0 or tk<=0 or not 0<contact<=tk:raise ValueError('positive R/X, duration and contact time required')
    ik=e/abs(z)
    k=1.02+.98*math.exp(-3*z.real/z.imag)
    if k>1.99:raise ValueError('outside pinned thermal comparison scope')
    log=math.log(k-1)
    m=math.expm1(4*50*tk*log)/(2*50*tk*log)
    ith=ik*math.sqrt(1+m)
    tau=z.imag/(2*math.pi*50*z.real)
    # Worst inception DC envelope for simple RL equivalent, separate from IEC m.
    return dict(ik_a=ik,kappa=k,peak_a=math.sqrt(2)*k*ik,
        breaking_ac_a=ik,contact_s=contact,dc_envelope_a=math.sqrt(2)*ik*math.exp(-contact/tau),
        tau_s=tau,thermal_a=ith,i2t_a2s=ith**2*tk,clearing_s=tk,m=m)

def route(n,target):
    # Radial path to exactly one energized source in this component.
    active=set(n.bus.index[n.bus.in_service]);adj={i:[] for i in active}
    def edge(i,j,kind,k):
        if i in active and j in active:
            adj[i].append((j,kind,k));adj[j].append((i,kind,k))
    for kind,cols in [('line',('from_bus','to_bus')),('trafo',('hv_bus','lv_bus'))]:
        for k,r in n[kind].iterrows():
            if r.in_service:edge(r[cols[0]],r[cols[1]],kind,k)
    for k,r in n.switch.iterrows():
        if r.closed:
            assert r.et=='b';edge(r.bus,r.element,'switch',k)
    prev={target:None};queue=[target]
    for i in queue:
        for j,kind,k in adj[i]:
            if j not in prev:prev[j]=(i,kind,k);queue.append(j)
            elif prev[i] is None or j!=prev[i][0]:raise ValueError('nonradial topology')
    src=[b for b in n.ext_grid.loc[n.ext_grid.in_service,'bus'] if b in prev]
    assert len(src)==1
    cur=src[0];path=set()
    while cur!=target:
        nxt,kind,k=prev[cur];path.add((kind,k));cur=nxt
    return path

def switchless(n,target):
    """Contract ideal closed bus-bus switch for native branch export only.
    Preserve original graph for coupler path. No electrical impedance changed.
    """
    m=deepcopy(n);b=target
    for r in m.switch.itertuples():
        assert r.et=='b' and r.z_ohm==0
        if not r.closed:continue
        keep,drop=r.bus,r.element
        assert m.bus.at[keep,'vn_kv']==m.bus.at[drop,'vn_kv']
        for table,cols in [('line',('from_bus','to_bus')),('trafo',('hv_bus','lv_bus')),('ext_grid',('bus',)),('load',('bus',))]:
            for col in cols:m[table].loc[m[table][col].eq(drop),col]=keep
        m.bus.at[drop,'in_service']=False
        if b==drop:b=keep
    m.switch.drop(m.switch.index,inplace=True)
    return m,b

def branches(n,b,ik_ka,native):
    path=route(n,b);kv=float(n.bus.at[b,'vn_kv']);rows=[]
    for kind,cols,rescols in [('line',('from_bus','to_bus'),('ikss_from_ka','ikss_to_ka')),('trafo',('hv_bus','lv_bus'),('ikss_hv_ka','ikss_lv_ka'))]:
        for k,r in n[kind].iterrows():
            if not r.in_service:continue
            expected=[ik_ka*kv/float(n.bus.at[r[col],'vn_kv']) if (kind,k) in path else 0. for col in cols]
            actual=[float(native['res_'+kind+'_sc'].at[k,col]) for col in rescols]
            for terminal,a,e in zip(cols,actual,expected):
                if not math.isfinite(a):raise ValueError('nonfinite branch result')
                rows.append(dict(kind=kind,device=r['name'],terminal=terminal,native_ka=a,reference_ka=e,error_ka=abs(a-e)))
    for kind,k in path:
        if kind=='switch':
            rows.append(dict(kind=kind,device=n.switch.at[k,'name'],terminal='through',native_ka=None,reference_ka=ik_ka*kv/float(n.bus.at[n.switch.at[k,'bus'],'vn_kv']),error_ka=None))
    return rows

def ratings(d,voltage):
    # Synthetic withstand classes, no device selection. k=143 assumed Cu XLPE adiabatic.
    i=d['ik_a']/1000;peak=d['peak_a']/1000;energy=d['i2t_a2s']/1e6
    classes=[(16,40,16),(25,63,25)] if voltage=='mv' else [(65,143,65),(85,187,85)]
    return dict(adiabatic_k143_mm2=math.sqrt(d['i2t_a2s'])/143,
        withstand=[dict(hypothetical_ac_ka=ac,hypothetical_peak_ka=pk,hypothetical_1s_ka=st,
        ac_screen=i<=ac,peak_screen=peak<=pk,thermal_screen=energy<=st**2)
        for ac,pk,st in classes])

def main():
    a=inputs();assert a['frequency_hz']==50
    rows=[];branch_rows=[]
    for outage,side in [(None,'A'),(('hv_transformer','B'),'B'),(('mv_bus','A'),'B')]:
        for case in ('max','min'):
            for level,name in [('mv','MV-'+side),('feeder','B01-'+side+'-MV'),('lv','B01-'+side+'-LV')]:
                z,e=zpositive(a,level,case)
                for tk in (.1,.5,1.):
                    n,_,live,_=network(a,outage,tap=0);n.load['in_service']=False;n.line['endtemp_degree']=90.
                    b=index(n.bus,name);assert b in live
                    # Single-source radial component, no other sources or shunt currents.
                    calc_sc(n,bus=b,fault='3ph',case=case,lv_tol_percent=10,topology='radial',ip=True,ith=True,tk_s=tk,branch_results=False,use_pre_fault_voltage=False)
                    d=duty(z,e,tk)
                    native={k:float(n.res_bus_sc.at[b,c])*1000 for k,c in [('ik_a','ikss_ka'),('peak_a','ip_ka'),('thermal_a','ith_ka')]}
                    errors={k:abs(native[k]-d[k])/d[k] for k in native}
                    rows.append(dict(outage=outage,case=case,bus=name,z_ohm=[z.real,z.imag],**d,native=native,errors=errors,screen=ratings(d,'lv' if level=='lv' else 'mv')))
                    if tk==.1:
                        m,mb=switchless(n,b)
                        calc_sc(m,bus=mb,fault='3ph',case=case,lv_tol_percent=10,topology='radial',ip=False,ith=False,branch_results=True,use_pre_fault_voltage=False)
                        assert abs(float(m.res_bus_sc.at[mb,'ikss_ka'])-native['ik_a']/1000)<1e-6
                        branch_rows.extend(dict(outage=outage,case=case,fault_bus=name,**r) for r in branches(n,b,native['ik_a']/1000,m))
    err=max(max(r['errors'].values()) for r in rows)
    b_err=max(r['error_ka'] for r in branch_rows if r['error_ka'] is not None)
    data=dict(classification='bounded utility-only radial 3ph duty, not approved equipment',states=len(rows),max_relative_error=err,branch_comparisons=sum(r['error_ka'] is not None for r in branch_rows),max_branch_error_ka=b_err,rows=rows,branch_rows=branch_rows)
    Path('equipment-duty-results.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(states=len(rows),max_relative_error=err,branch_comparisons=data['branch_comparisons'],max_branch_error_ka=b_err,
        normal_max=[r for r in rows if r['outage'] is None and r['case']=='max'],
        restored_lv_path=[r for r in branch_rows if r['outage']==('hv_transformer','B') and r['case']=='max' and r['fault_bus']=='B01-B-LV' and r['reference_ka']>0]),indent=2,allow_nan=False))
    assert len(rows)==54 and err<.01 and b_err<1e-6
if __name__=='__main__':main()
