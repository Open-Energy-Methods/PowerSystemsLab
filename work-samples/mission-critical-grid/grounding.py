"""Local Thevenin fault models in physical ohms, volts, amperes (RMS phasors).
Sequence order 0,1,2. Faults: ABC, BC, AG, BCG (common ground impedance).
No arc, capacitance, DC offset, dynamic current or actual grounding design.
"""
import numpy as np
A=np.exp(2j*np.pi/3)
T=np.array([[1,1,1],[1,A*A,A],[1,A,A*A]],complex)
TI=T.conj().T/3

def phase(seq):return T@np.asarray(seq,complex)
def sequence(abc):return TI@np.asarray(abc,complex)

def fault(e,z0,z1,z2,kind,zf=0j):
    """E positive-sequence phase voltage, zf phase-to-ground or BC bridge.
    ABC uses equal independent phase impedances. BCG uses common ground impedance.
    None z0 denotes open zero sequence (capacitance neglected).
    """
    if any(not np.isfinite(x) or x==0 or x.real<0 for x in (z1,z2)) or not np.isfinite(e) or not np.isfinite(zf) or zf.real<0:
        raise ValueError('invalid fault inputs')
    if z0 is not None and (not np.isfinite(z0) or z0==0 or z0.real<0):raise ValueError('invalid zero sequence')
    if kind=='ABC':i=np.array([0,e/(z1+zf),0],complex)
    elif kind=='BC':
        i1=e/(z1+z2+zf);i=np.array([0,i1,-i1])
    elif kind=='AG':
        i1=0 if z0 is None else e/(z1+z2+z0+3*zf);i=np.array([i1,i1,i1])
    elif kind=='BCG':
        if z0 is None:
            i1=e/(z1+z2);i=np.array([0,i1,-i1])
        else:
            g=z0+3*zf
            i1=e/(z1+z2*g/(z2+g));i=np.array([-i1*z2/(z2+g),i1,-i1*g/(z2+g)])
    else:raise ValueError(kind)
    return dict(seq=i,abc=phase(i),ground=3*i[0])

def direct_phase(e,z0,z1,z2,kind,zf=0j):
    """Independent phase-domain boundary-constraint solve, finite zero return.
    V=Eabc-Zabc I. Columns of C encode each fault branch incidence.
    C.T V=Zfault j, I=C j; BCG branches share ground impedance.
    """
    z=T@np.diag([z0,z1,z2])@TI
    eye=np.eye(3)
    if kind=='ABC':c=eye;f=zf*eye
    elif kind=='BC':c=(eye[:,1]-eye[:,2])[:,None];f=np.array([[zf]])
    elif kind=='AG':c=eye[:,0,None];f=np.array([[zf]])
    elif kind=='BCG':c=eye[:,1:];f=zf*np.ones((2,2))
    else:raise ValueError(kind)
    j=np.linalg.solve(c.T@z@c+f,c.T@phase([0,e,0]))
    i=c@j
    v=phase([0,e,0])-z@i
    assert np.max(abs(c.T@v-f@j))<1e-8*max(1,abs(e))
    return i

def driving_point(n,edges,returns,bus):
    """Sequence driving-point impedance via nodal injection.
    Edges (from,to,Z) connect only allowed sequence paths.
    Returns (bus,Z) are shunts to reference; disconnected/no-return -> None.
    """
    if not 0<=bus<n:raise ValueError('bus')
    for i,j,z in edges:
        if not (0<=i<n and 0<=j<n and i!=j) or z==0:raise ValueError('edge')
    for i,z in returns:
        if not 0<=i<n or z==0:raise ValueError('return')
    seen={bus}
    while True:
        new=seen|{j for i,j,z in edges if i in seen}|{i for i,j,z in edges if j in seen}
        if new==seen:break
        seen=new
    sh=[(i,z) for i,z in returns if i in seen]
    if not sh:return None
    ids=sorted(seen);lookup={b:i for i,b in enumerate(ids)}
    y=np.zeros((len(ids),len(ids)),complex)
    for i,j,z in edges:
        if i not in seen:continue
        i,j=lookup[i],lookup[j];g=1/z
        y[i,i]+=g;y[j,j]+=g;y[i,j]-=g;y[j,i]-=g
    for i,z in sh:y[lookup[i],lookup[i]]+=1/z
    inj=np.zeros(len(ids));inj[lookup[bus]]=1
    v=np.linalg.solve(y,inj)
    assert np.max(abs(y@v-inj))<1e-9
    return complex(v[lookup[bus]])
