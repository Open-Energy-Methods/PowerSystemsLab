"""Bounded historical literature benchmarks, not normative design."""
import math
import numpy as np

def ct158(closed,zero):
    # B10 figures 33–35. Nodes E,F,G,H; reactances referred to 30 kV.
    y=np.zeros((4,4),complex)
    def add(i,j,x):
        a=1/(1j*x);y[i,i]+=a
        if j is not None:
            y[j,j]+=a;y[i,j]-=a;y[j,i]-=a
    if zero:
        add(0,None,2.7);add(0,1,15.75);add(0,2,42);add(1,3,21)
        if closed:add(2,3,31.5)
    else:
        add(0,None,5.8);add(0,None,99);add(1,None,288);add(2,None,288)
        add(0,1,5.25);add(0,2,14);add(1,3,7)
        if closed:add(2,3,10.5)
    i=np.array([0,0,0,1]);v=np.linalg.solve(y,i)
    assert np.max(abs(y@v-i))<1e-10
    return float(v[3].imag)

def ct158_case(closed,c):
    x1,x0=ct158(closed,False),ct158(closed,True)
    return x1,x0,c*30/(math.sqrt(3)*x1),c*30*math.sqrt(3)/(2*x1+x0)

def eaton():
    # B05 p55: published scalar approximation; not complex addition.
    base=1/(math.sqrt(3)*.48)
    z=1/(1/.0595+3/1.027)
    return dict(rounded_f1_ka=base/.0507,rounded_f2_ka=base/.0777,
                direct_f1_ka=base/z,direct_f2_ka=base/(z+.027))

def cable():
    # B06 G69–G72: printed R/X subtotals in milliohm, kA from V/milliohm.
    rows=[]
    for name,r,x in [('C1',3.13,11.4),('C3',4.67,12.15),('C7',5.64,12.55)]:
        z=math.hypot(r,x)
        rows.append(dict(path=name,i400_ka=400/(math.sqrt(3)*z),i420_ka=420/(math.sqrt(3)*z)))
    return dict(rows=rows,load300_A=300e3/(math.sqrt(3)*400*.85),load310_A=310e3/(math.sqrt(3)*400*.85),
                pe_mm2=21000*math.sqrt(.5)/143,
                drop_pct=100*(.22*909*.005/2+.36*526*.02/2+.43*238*.005)/400)
