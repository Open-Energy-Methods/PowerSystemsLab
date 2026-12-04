"""Representative generator fixed-field symmetrical AC energy only.
No DC, excitation forcing, engine dynamics, actual breaker duty or UPS waveform."""
import json
import math
from pathlib import Path
from literature_sensitivity import equipment

def coefficients(m):
    base=m['base_mva']*1000/(math.sqrt(3)*m['voltage_kv'])
    return (base/m['xd'],base*(1/m['xdp']-1/m['xd']),base*(1/m['xdpp']-1/m['xdp'])),(0.,1/m['tdp_s'],1/m['tdpp_s'])

def ac(m,t):
    if t<0:raise ValueError('negative time')
    c,l=coefficients(m)
    return sum(a*math.exp(-b*t) for a,b in zip(c,l))

def energy(m,t):
    if t<=0:raise ValueError('nonpositive duration')
    c,l=coefficients(m)
    def term(s):return t if s==0 else -math.expm1(-s*t)/s
    return sum(a*b*term(x+y) for a,x in zip(c,l) for b,y in zip(c,l))

def midpoint(m,t,dt=1e-5):
    return sum(ac(m,i*dt+min(dt,t-i*dt)/2)**2*min(dt,t-i*dt) for i in range(math.ceil(t/dt)))

def run():
    e=equipment();m=e['alternator'];rows=[]
    for t in (.1,.5,1.):
        j=energy(m,t);q=midpoint(m,t)
        rows.append(dict(clearing_s=t,ac_at_end_a=ac(m,t),ac_i2t_a2s=j,ac_equivalent_rms_a=math.sqrt(j/t),midpoint_relative_error=abs(q-j)/j))
    assert max(r['midpoint_relative_error'] for r in rows)<1e-7
    return dict(classification='representative fixed-field symmetrical AC envelope only, no validated excitation or breaking duty',
        initial_a=ac(m,0),ac_at_50ms_a=ac(m,.05),oem_separately_excited_sustained_a=m['sustained_3ph_ka']*1000,rows=rows,
        ups_published_total_i2t_a2s=e['ups']['inverter_3ph_bypass_unavailable']['published_total_i2t_a2s'],
        ups_limitation='OEM capability table total, not integrated from discrete current samples; not a common fault duration or actual breaker let-through')

if __name__=='__main__':
    d=run();s=json.dumps(d,indent=2,allow_nan=False);Path('generator-ac-duty.json').write_text(s+'\n');print(s)
