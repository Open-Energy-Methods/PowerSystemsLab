"""Independent balanced per-unit AC solver: one slack, fixed PV voltage, PQ buses.
No power-system package dependency; no Q-limit switching or OPF."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Branch:
    f: int
    t: int
    r: float
    x: float
    b: float=0.0
    tap: complex=1+0j

    def stamp(self):
        z=complex(self.r,self.x)
        if not np.isfinite(z) or not np.isfinite(self.tap) or not np.isfinite(self.b) or z==0 or self.tap==0:
            raise ValueError('invalid branch')
        y=1/z
        return np.array([[(y+1j*self.b/2)/abs(self.tap)**2,-y/self.tap.conjugate()],
                         [-y/self.tap,y+1j*self.b/2]],complex)

def assemble(n,branches,shunt=None):
    if n<1: raise ValueError('empty network')
    y=np.zeros((n,n),complex)
    for br in branches:
        if not (0<=br.f<n and 0<=br.t<n and br.f!=br.t): raise ValueError('invalid bus')
        ids=[br.f,br.t]
        y[np.ix_(ids,ids)]+=br.stamp()
    if shunt is not None:
        shunt=np.asarray(shunt,complex)
        if shunt.shape!=(n,) or not np.all(np.isfinite(shunt)): raise ValueError('invalid shunt')
        y+=np.diag(shunt)
    return y

def injections(y,v):
    return v*np.conj(y@v)

def evaluate(y,v,non_slack,pq):
    s=injections(y,v)
    return np.r_[s.real[non_slack],s.imag[pq]]

def jacobian(y,v,non_slack,pq):
    # Differentiate S=V*conj(YV), with polar angle and magnitude states.
    dtheta=np.diag(1j*v)[:,non_slack]
    dmag=np.diag(v/np.abs(v))[:,pq]
    dv=np.column_stack((dtheta,dmag))
    ds=dv*np.conj(y@v)[:,None]+v[:,None]*np.conj(y@dv)
    return np.vstack((ds.real[non_slack,:],ds.imag[pq,:]))

def solve(y,kinds,p,q,vm,va_slack=0.,tol=1e-10,max_iter=40):
    y=np.asarray(y,complex); n=len(kinds)
    p,q,vm=map(lambda a:np.asarray(a,float),(p,q,vm))
    if y.shape!=(n,n) or any(a.shape!=(n,) for a in (p,q,vm)) or not all(np.all(np.isfinite(a)) for a in (y,p,q,vm)) or np.any(vm<=0):
        raise ValueError('invalid inputs')
    if not np.isfinite(va_slack) or not 0<tol or max_iter<1: raise ValueError('invalid controls')
    if set(kinds)-{'SLACK','PV','PQ'} or list(kinds).count('SLACK')!=1:
        raise ValueError('one slack required')
    slack=list(kinds).index('SLACK')
    ns=np.array([i for i in range(n) if i!=slack],int)
    pq=np.array([i for i in range(n) if kinds[i]=='PQ'],int)
    # Reject disconnected buses instead of silently reporting zero supplied power.
    seen={slack}
    while True:
        new=seen|{j for i in seen for j in range(n) if i!=j and (abs(y[i,j])>0 or abs(y[j,i])>0)}
        if new==seen: break
        seen=new
    if len(seen)!=n: raise ValueError('island without slack')
    a=np.full(n,va_slack); m=vm.copy()
    target=np.r_[p[ns],q[pq]]
    def state(a,m): return m*np.exp(1j*a)
    hist=[]
    for it in range(max_iter+1):
        v=state(a,m); mismatch=target-evaluate(y,v,ns,pq)
        err=float(np.max(np.abs(mismatch))) if len(mismatch) else 0.
        hist.append(err)
        if err<=tol:
            return dict(voltage=v,injection=injections(y,v),iterations=it,residual=err,history=hist)
        if it==max_iter: break
        step=np.linalg.solve(jacobian(y,v,ns,pq),mismatch)
        for k in range(16):
            scale=2.**(-k); aa=a.copy(); mm=m.copy()
            aa[ns]+=scale*step[:len(ns)]; mm[pq]+=scale*step[len(ns):]
            if np.any(mm<=0): continue
            e=float(np.max(np.abs(target-evaluate(y,state(aa,mm),ns,pq))))
            if e<err: a,m=aa,mm; break
        else: raise RuntimeError(f'line search failed: residual {err}')
    raise RuntimeError(f'nonconvergence: residual {hist[-1]}')

def branch_power(br,v):
    ids=[br.f,br.t]; w=v[ids]
    return w*np.conj(br.stamp()@w)
