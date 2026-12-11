"""Digitized OEM symmetrical terminal-current envelope, not an AVR simulation."""
import json,math
from pathlib import Path
from generator_ac_duty import ac,energy
from literature_sensitivity import equipment
# Manual read of supplied PDF p6 768x1024 page rendering, solid trace.
# x=87.7..406.6 -> .001..10 s, y=586..812 -> 100000..1000 A.
# Final point uses printed sustained value, not pixel estimate.
PIXELS=[(88,638),(127,641),(167,646),(207,656),(247,671),(271,687),(295,700),(310,690),(319,678),(326,670),(343,670),(406.6,670)]
def anchors(dy=0):
    a=[(10**(-3+4*(x-87.7)/(406.6-87.7)),10**(5-2*(y+dy-586)/(812-586))) for x,y in PIXELS]
    a[0]=(.001,a[0][1]);a[-1]=(10.,17703.)
    return [(0.,a[0][1])]+a
def interp(a,t):
    if not 0<=t<=10:raise ValueError('outside source duration')
    for (x,y),(xx,yy) in zip(a,a[1:]):
        if t<=xx:
            return y if x==0 else y*(t/x)**(math.log(yy/y)/math.log(xx/x))
    return a[-1][1]
def integral(a,t):
    if not 0<t<=10:raise ValueError('duration')
    s=0.
    for (x,y),(xx,yy) in zip(a,a[1:]):
        b=min(t,xx)
        if b<=x:break
        if x==0:s+=y*y*b
        else:
            q=2*math.log(yy/y)/math.log(xx/x)+1
            s+=y*y*x*(math.log(b/x) if abs(q)<1e-10 else math.expm1(q*math.log(b/x))/q)
        if t<=xx:break
    return s
def run():
    a=anchors();m=equipment()['alternator'];rows=[]
    for t in (.05,.1,.5,1.,5.,10.):
        j=integral(a,t);n=round(t/.00005);h=t/n
        q=sum(interp(a,(i+.5)*h)**2*h for i in range(n))
        err=abs(q-j)/j;assert err<1e-5
        rows.append(dict(t_s=t,oem_curve_a=interp(a,t),fixed_field_a=ac(m,t),oem_curve_ac_i2t=j,fixed_field_ac_i2t=energy(m,t),relative_quadrature_error=err,reading_band_ac_i2t=[integral(anchors(3),t),integral(anchors(-3),t)]))
    return dict(classification='manual graphical digitization and interpolation, not actual AVR model',pixels=PIXELS,anchors=a,rows=rows,minimum_anchor=min(a,key=lambda z:z[1]),sustained_a=17703)
def main():
    d=run();Path('generator-recovery-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n');print(json.dumps(d,indent=2))
if __name__=='__main__':main()
