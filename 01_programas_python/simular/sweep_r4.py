"""Barrido de R4 en el oscilador individual: cuenta los máximos distintos de x (diagrama de bifurcación)."""
import subprocess, numpy as np, sys, os, tempfile
from concurrent.futures import ThreadPoolExecutor
import re
# Se quita el bloque .control del netlist; el barrido pone el suyo
base=re.sub(r'(?is)\.control.*?\.endc\n','',open('roessler_1osc.cir').read())
def run(r4k, tstop=0.4, tskip=0.15):
    s=base.replace('.param R4val=43k',f'.param R4val={r4k}k').replace('.tran 10u 1 0.01 10u',f'.tran 5u {tstop} {tskip} 5u')
    f=f'out/sw_{r4k:.2f}'
    s=s.replace('.end\n',f'.control\nset wr_singlescale\noption numdgt=7\nrun\nwrdata {f}.dat v(x) v(y) v(z)\nquit\n.endc\n.end\n')
    open(f+'.cir','w').write(s)
    subprocess.run(['ngspice','-b',f+'.cir'],capture_output=True)
    d=np.loadtxt(f+'.dat',ndmin=2); x=d[:,1]
    i=np.where((x[1:-1]>x[:-2])&(x[1:-1]>=x[2:]))[0]+1
    return r4k, x[i]
os.makedirs("out",exist_ok=True)
vals=np.round(np.arange(float(sys.argv[1]),float(sys.argv[2])+1e-9,float(sys.argv[3])),2)
with ThreadPoolExecutor(2) as ex: res=list(ex.map(run,vals))
np.save('out/bif.npy',np.array([(r,m) for r,M in res for m in M]))
for r,M in res:
    u=np.unique(np.round(M,3)); print(f"R4={r:6.2f}k  maxima={len(M):4d}  distintos(1mV)={len(u):4d}  rango x_max=[{M.min():.3f},{M.max():.3f}]")
