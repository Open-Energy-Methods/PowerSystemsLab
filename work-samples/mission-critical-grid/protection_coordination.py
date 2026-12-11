"""Manufacturer-table-based screening, not approved settings or full TCC.
Stdlib only. Use strict pickup classification, explicit timing anchors and
indeterminate states. Same-current hypothetical series pair, not actual circuit.
"""
from dataclasses import dataclass, replace, asdict
from pathlib import Path
import json
import math

ROOT=Path(__file__).parent
def read(name):return json.loads((ROOT/name).read_text())
D=read('micrologic_x_data.json')

def on_grid(x,step):return math.isclose(x/step,round(x/step),abs_tol=1e-8,rel_tol=0)

@dataclass(frozen=True)
class Unit:
    name:str
    In:float
    Ir:float
    tr:float
    isd_mult:float
    tsd:float
    ii_mult:float|None=None
    ii_mode:str='standard'
    ig:float|None=None
    zsi_restrained:bool=True
    def __post_init__(self):
        if not math.isfinite(self.In) or self.In<=400:raise ValueError('scope In >400 A')
        if not .4*self.In<=self.Ir<=self.In or not on_grid(self.Ir,1):raise ValueError('Ir')
        if not .5<=self.tr<=24 or not on_grid(self.tr,.5):raise ValueError('tr')
        if not 1.5<=self.isd_mult<=10 or not on_grid(self.isd_mult,.5):raise ValueError('Isd')
        if self.tsd not in D['S']['delay_s']:raise ValueError('tsd')
        if self.ii_mult is not None and (not 2<=self.ii_mult<=15 or not on_grid(self.ii_mult,.5)):raise ValueError('Ii')
        if self.ii_mode not in ('standard','fast'):raise ValueError('mode')
        if self.ig is not None and (not .2*self.In<=self.ig<=self.In or not on_grid(self.ig,10)):raise ValueError('Ig')
    @property
    def Isd(self):return self.Ir*self.isd_mult
    @property
    def Ii(self):return None if self.ii_mult is None else self.In*self.ii_mult

def pickup(i,threshold):
    if not math.isfinite(i) or i<0:raise ValueError('current')
    if threshold is None:return 'disabled'
    if i<.9*threshold:return 'below'
    if i>1.1*threshold:return 'above'
    return 'uncertain'

def long_anchors(u):
    # Only the published columns; no interpolation and no clearing-time claim.
    l=D['L'];j=l['anchor_tr_s'].index(u.tr)
    factor=.8 if u.tr>2 else .75 if u.tr==2 else .7
    rows=[]
    for mult,t in ((1.5,l['anchor_1p5_ir_s'][j]),(6,u.tr),(7.2,l['anchor_7p2_ir_s'][j])):
        i=mult*u.Ir
        # Long-time anchors suppressed if S/I might operate; cold state only.
        if pickup(i,u.Isd)=='below' and pickup(i,u.Ii) in ('below','disabled'):
            rows.append(dict(current_a=i,nominal_trip_s=t,min_trip_s=factor*t,max_trip_s=t))
    return rows

def assess(u,i):
    s=pickup(i,u.Isd);ins=pickup(i,u.Ii)
    out=dict(current_a=i,S_pickup=s,I_pickup=ins,L_pickup='below' if i<1.05*u.Ir else 'above' if i>1.2*u.Ir else 'uncertain',
             function=None,nontrip_s=None,max_break_s=None,basis='unresolved')
    if ins=='uncertain' or s=='uncertain' and ins!='above':return out
    if ins=='above':
        # The table is at 2 x threshold; extrapolation only above twice
        # the upper pickup bound; no interpolation near pickup.
        out['function']='I'
        if i>=2*1.1*u.Ii:
            out.update(D['I'][u.ii_mode],basis='I anchor extension')
        return out
    if s=='above':
        out['function']='S'
        if not u.zsi_restrained:
            out.update(max_break_s=.08,basis='unrestrained ZSI maximum only')
        elif i>=10*u.Ir:
            j=D['S']['delay_s'].index(u.tsd)
            out.update(nontrip_s=D['S']['nontrip_s'][j],max_break_s=D['S']['max_break_s'][j],basis='S definite-time anchor extension')
        return out
    if out['L_pickup']=='below':out.update(function='none',basis='below modeled pickups')
    else:out.update(function='L',basis='long-time clearing not qualified')
    return out

def pair(up,down,i,margin=.05):
    u=assess(up,i);d=assess(down,i)
    gap=None;status='unresolved'
    if u['nontrip_s'] is not None and d['max_break_s'] is not None:
        gap=u['nontrip_s']-d['max_break_s']
        status='screen_pass' if gap>=margin-1e-12 else 'insufficient_margin'
    return dict(current_a=i,up=u,down=d,gap_s=gap,status=status,required_gap_s=margin)

UP=Unit('hypothetical LV incomer',4000,3800,8,2,.3,ig=800)
DOWN=Unit('hypothetical downstream feeder',3200,2800,4,2,.1,ig=640)

def cases():
    f=read('W4_W5_NATIVE_RESULTS.json')['fault']['rows']
    ll=read('GROUNDING_NATIVE_RESULTS.json')['campus_ll']
    return [dict(fault=k,case=r['case'],outage=r['outage'],bus=r['bus'],current_a=1000*r['native_ka']) for k,rows in [('ABC',f),('BC',ll)] for r in rows if r['bus'].endswith('-LV')]

def run():
    # Faults at transformer terminals used as prospective available current
    # for a hypothetical negligible-impedance downstream fault; no UPS bypass inferred.
    variants={
        'reference_delay':(UP,DOWN),
        'upstream_0p2':(replace(UP,tsd=.2),DOWN),
        'upstream_0p4':(replace(UP,tsd=.4),DOWN),
        'upstream_zsi_unrestrained':(replace(UP,zsi_restrained=False),DOWN),
        'both_instantaneous':(replace(UP,ii_mult=5),replace(DOWN,ii_mult=5)),
        'downstream_instantaneous':(UP,replace(DOWN,ii_mult=5))
    }
    out={}
    for name,(u,d) in variants.items():
        rows=[dict(case,**pair(u,d,case['current_a'])) for case in cases()]
        out[name]=dict(up=asdict(u),down=asdict(d),rows=rows,counts={k:sum(r['status']==k for r in rows) for k in ('screen_pass','insufficient_margin','unresolved')})
    # Explicit separate UPS output pickup illustration. No timing or actual trip
    # prediction from capability samples. In=2500, Ir=2200, Isd=1.5 Ir.
    ups=Unit('hypothetical UPS output device',2500,2200,4,1.5,0,ig=500)
    tab=read('literature_equipment.json')['ups']['inverter_3ph_bypass_unavailable']
    us=[dict(mode=mode,time_ms=t,capability_a=i,S_pickup=pickup(i,ups.Isd),L_pickup=assess(ups,i)['L_pickup']) for mode in ('normal','battery') for t,i in zip(tab['time_ms'],tab[mode+'_a'])]
    gs=[dict(rn_ohm=r['rn_ohm'],ground_a=r['ground_a'],up_pickup=pickup(r['ground_a'],UP.ig),down_pickup=pickup(r['ground_a'],DOWN.ig)) for r in read('GROUNDING_NATIVE_RESULTS.json')['selected'] if r['level']=='lv']
    # 3ph maximum utility duty, hypothetical equivalent conductor 240 mm².
    # Evaluate at downstream S clearing upper bound, not actual breaker let-through.
    row=next(r for r in read('EQUIPMENT_DUTY_NATIVE_RESULTS.json')['normal_max'] if r['bus']=='B01-A-LV' and r['clearing_s']==.1)
    z=complex(*row['z_ohm']);ik=row['ik_a'];k=row['kappa']
    def thermal(t):
        m=math.expm1(200*t*math.log(k-1))/(100*t*math.log(k-1))
        j=ik**2*(1+m)*t
        return dict(duration_s=t,i2t_a2s=j,minimum_mm2=math.sqrt(j)/143,screen_240mm2=j<=(143*240)**2)
    return dict(classification='manufacturer-based bounded educational screening; no settings or selectivity approval',
        cases=len(cases()),variants=out,anchors={'up':long_anchors(UP),'down':long_anchors(DOWN)},ups=dict(unit=asdict(ups),samples=us),ground=gs,thermal=[thermal(t) for t in (.05,.14,.2,.32,.5)],
        limits='exact frame override, Icw, full TCC, CT and sensor characteristics, downstream impedance, thermal memory, transfer topology and manufacturer selectivity tables not qualified')

def main():
    d=run();Path('protection-coordination-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(cases=d['cases'],variants={k:v['counts'] for k,v in d['variants'].items()},reference_example=d['variants']['reference_delay']['rows'][0],thermal=d['thermal'],ups=d['ups'],ground=d['ground'],anchors=d['anchors']),indent=2,allow_nan=False))
if __name__=='__main__':main()
