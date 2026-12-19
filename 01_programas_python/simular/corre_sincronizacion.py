#!/usr/bin/env python3
"""
corre_sincronizacion.py - Simula en ngspice las placas Monte Carlo partiendo con los condensadores en 0 V.

Resistencias fijas sorteadas al 1 % (3 sigma, mc_seed = numero de placa), R4 de cada oscilador
ajustado para igualar frecuencias (r4_ajustado.csv). Una carpeta por configuracion (N1 ... N6).
El oscilador solo (N = 1) usa resistencias ideales: no tiene con quien sincronizarse.

Uso, desde esta carpeta:
  python3 corre_sincronizacion.py                      # Rc = 2 Mohm, 0.8 s, 50 placas
  python3 corre_sincronizacion.py --N 5 --placas 2 7 --tstop 4 --sufijo _4s
Los que ya tienen resultado se saltan.
"""
import argparse, csv, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
TEMA = os.path.join(AQUI, "..", "..", "02_montecarlo_N1_a_N6")
TOP = {1: ("N1_un_oscilador", "ring"), 2: ("N2_dos", "1-2"), 3: ("N3_todos_con_todos", "1-2,1-3,2-3"),
       4: ("N4_cuadrado", "1-2,2-4,4-3,3-1"), 5: ("N5_lazo_dirigido_con_centro", "1>2,2>4,4>3,3>1,1-5,2-5"),
       6: ("N6_anillo", "1-2,2-3,3-4,4-5,5-6,6-1")}
ap = argparse.ArgumentParser()
ap.add_argument("--N", type=int, nargs="+", default=[1, 2, 3, 4, 5, 6])
ap.add_argument("--placas", type=int, nargs="+", default=list(range(1, 51)))
ap.add_argument("--Rc", default="2Meg")
ap.add_argument("--tstop", default="0.8")
ap.add_argument("--sufijo", default="")
ap.add_argument("--nucleos", type=int, default=2)
a = ap.parse_args()
R4 = {(int(f["N"]), int(f["placa"])): f for f in csv.DictReader(open(os.path.join(TEMA, "resultados", "csv", "Rc_2M", "r4_ajustado.csv")))}

def uno(j):
    N, k = j
    carpeta = os.path.join(TEMA, "circuitos", "cir", "Rc_2M", TOP[N][0]); os.makedirs(carpeta, exist_ok=True)
    n = (f"N{N}_placa{k:03d}" if k else f"N{N}_ideal") + a.sufijo
    p = os.path.join(carpeta, n + ".cir"); res = os.path.join(carpeta, n + "_resumen.txt")
    if os.path.exists(res) and re.search("E/A=|f=", open(res).read()):
        return
    r4 = ",".join(f"{float(R4[N, k][f'R4_{i}']):.0f}" for i in range(1, N + 1)) if k else "43k"
    subprocess.run([sys.executable, os.path.join(AQUI, "..", "generar", "gen_ring.py"), "-N", str(N), "--topology", TOP[N][1],
                    "--R4", r4, "--Rc", a.Rc, "--tstop", a.tstop, "--sweep", "Rc" if N > 1 else "R4", "--guardar-ultimos", "0.1",
                    "--models", "../../../../../models.lib", "-o", p]
                   + (["--tol", "1%", "--mc-seed", str(k)] if k else []), check=True, stdout=subprocess.DEVNULL)
    s = open(p).read()
    s = re.sub(r"(?m)^\.ic .*$", lambda m: re.sub(r"=\S+", "=0", m.group()), s)   # condensadores en 0 V
    s = s.replace("\n.control", "\n.options klu\n.control", 1)
    open(p, "w").write(s)
    subprocess.run(["ngspice", "-b", n + ".cir"], cwd=carpeta, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("listo", n, flush=True)

jobs = [(N, 0) for N in a.N if N == 1] + [(N, k) for k in a.placas for N in sorted(a.N, reverse=True) if N > 1]
with ThreadPoolExecutor(a.nucleos) as ex:
    list(ex.map(uno, jobs))
