"""Reference problems: 100 MVA base, loads are negative injections."""
import numpy as np
from ac_solver import Branch,assemble,solve

def two_bus():
    # 20 kV, 100 MVA: Zbase = 4 ohm.
    b=[Branch(0,1,.5/4,1.2/4)]
    return b,solve(assemble(2,b),['SLACK','PQ'],[0,-.02],[0,-.008],[1,1])

def three_bus():
    # Synthetic 20 kV mesh, 100 MVA. Bus 1 PV: net generation 10 MW;
    # bus 2 PQ: 30 MW, 10 Mvar demand. No shunt charging in cross-check.
    b=[Branch(0,1,.02,.08),Branch(0,2,.03,.12),Branch(1,2,.025,.10)]
    return b,solve(assemble(3,b),['SLACK','PV','PQ'],[0,.1,-.3],[0,0,-.1],[1.02,1.01,1])
