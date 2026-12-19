#!/usr/bin/env python3
"""
compara_arranques.py - Monte Carlo con las MISMAS placas y distinto estado inicial de los condensadores.

Arranques:
  descargados     todos los condensadores en 0 V (.ic en 0 V). Al soltarlos, ngspice deja en los primeros 10 us
                  -0,115 / 1,353 / 0,578 mV en x / y / z, casi igual en todos los osciladores: se parte desde ahi
  cargados_n1     0,05 a 0,15 V: el arranque nro 1 de gen_ring.py (--seed 1), igual para todas las placas
  cargados_azar   cada condensador al azar entre -0,3 y 0,3 V, distinto en cada placa (semilla = placa)

Usa rossler_rapido.py (contrastado con ngspice). Resistencias al 1 % (3 sigma, mc_seed = placa) y R4 ajustado
para igualar frecuencias, con las reglas de ajuste_r4.py.

  python3 compara_arranques.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/carga_inicial --placas 200 --nucleos 4
"""
import argparse, csv, os, re
os.environ.setdefault("OMP_NUM_THREADS", "1")
from multiprocessing import Pool
import numpy as np
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import gen_ring
import rossler_rapido as rr

AQUI = os.path.dirname(os.path.abspath(__file__))
TOP = {2: "1-2", 3: "1-2,1-3,2-3", 4: "1-2,2-4,4-3,3-1", 5: "1>2,2>4,4>3,3>1,1-5,2-5", 6: "1-2,2-3,3-4,4-5,5-6,6-1"}
PARES = {N: [tuple(map(int, re.split("[->]", e))) for e in s.split(",")] for N, s in TOP.items()}
NOM = dict(R1=200e3, R2=100e3, R3=2000e3, R5=10e3, R6=10e3, R7=100e3, R8=10e3, R9=68e3, R10=150e3, R11=100e3, R12=100e3, R13=5000e3)
F_R4 = np.array([[39e3, 1120.76], [40e3, 1125.34], [41e3, 1129.41], [42e3, 1133.07], [42.5e3, 1134.77],
                 [43e3, 1136.38], [43.5e3, 1137.92], [44e3, 1139.39], [45e3, 1142.14]])
COEF = {f["resistencia"]: float(f["Hz_por_1pct"]) for f in csv.DictReader(open(os.path.join(AQUI, "mc_coeficientes_frecuencia.csv")))}


def placa(N, k, Rc="50Meg", tol=0.01):
    """(netlist, p, K) de la placa k con R4 ajustado, o None si no se puede igualar dentro de periodo 2."""
    p, _ = rr.leer_netlist(gen_ring.build(N, Rc=Rc, topology=TOP[N], tol=tol, mc_seed=k, sweep="Rc"), N)
    f43 = 1136.38 + sum(COEF[r] * (p[r] / NOM[r] - 1) * 100 for r in COEF if r in NOM)
    lo, hi = f43.max() - (1136.38 - F_R4[0, 1]), f43.min() + F_R4[-1, 1] - 1136.38
    if lo > hi:
        return None
    meta = np.clip(np.median(f43), lo + 0.05, hi - 0.05)
    r4 = np.interp(1136.38 + meta - f43, F_R4[:, 1], F_R4[:, 0])
    net = gen_ring.build(N, R4=",".join(f"{r:.0f}" for r in r4), Rc=Rc, topology=TOP[N], tol=tol, mc_seed=k, sweep="Rc")
    return (net,) + rr.leer_netlist(net, N)


def inicio(modo, N, k):
    if modo == "descargados":
        return np.tile([-0.115e-3, 1.353e-3, 0.578e-3], (N, 1))
    if modo == "cargados_n1":
        s = gen_ring.build(N, topology=TOP[N])
        return np.array([[float(v) for v in re.search(rf"V\(x{i}\)=(\S+) V\(y{i}\)=(\S+) V\(z{i}\)=(\S+)", s).groups()] for i in range(1, N + 1)])
    return np.random.default_rng(k).uniform(-0.3, 0.3, (N, 3))


def picos_al_reves(t, X, pares, f=1136.4):
    """True si el par se parece MAS corriendo una senal un ciclo: alternan al reves el pico alto y el bajo."""
    d = int(round(1 / f / (t[1] - t[0])))
    o = []
    for i, j in pares:
        a, b = X[:, :, i - 1], X[:, :, j - 1]
        dist = lambda m: np.linalg.norm(a[:-m or None] - b[m:], axis=-1).mean(0)
        o.append(np.min([dist(d + q) for q in (-1, 0, 1)], axis=0) < dist(0))
    return np.stack(o, 1)


def tarea(a):
    N, Rc, modo, ks, T = a
    P = [(k, placa(N, k, f"{Rc}Meg")) for k in ks]
    P = [(k, q) for k, q in P if q]
    X0 = np.array([inicio(modo, N, k) for k, _ in P]); q = [(x[1], x[2]) for _, x in P]
    filas, medio = [], None
    for _ in range(2):                                    # dos mitades: la segunda dice si ya se asento
        t, X = rr.simular(q, X0, T / 2, dt=1e-5, guardar_desde=T / 2 - 0.15, cada=3)
        e = rr.error_pares(X, PARES[N]); X0 = X[-1].astype(float)
        if medio is None: medio = e
    inv = picos_al_reves(t, X, PARES[N])
    for b, (k, _) in enumerate(P):
        f = [rr.frecuencia(t, X[:, b, i, 0]) for i in range(N)]
        for c, (i, j) in enumerate(PARES[N]):
            filas.append([N, Rc, modo, k, f"{i}-{j}", f"{e[b, c]:.6f}", f"{medio[b, c]:.6f}", int(inv[b, c]), f"{max(f) - min(f):.5f}"])
    return filas


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--placas", type=int, default=200)
    ap.add_argument("--nucleos", type=int, default=4); a = ap.parse_args()
    T = {2: 1.6, 5: 2.0, 10: 3.0, 20: 4.0, 50: 6.0}
    tr = [(N, Rc, m, list(range(k, min(k + 50, a.placas + 1))), T[Rc]) for Rc in (50, 20, 10, 5, 2) for m in ("descargados", "cargados_n1", "cargados_azar")
          for N in (6, 5, 4, 3, 2) for k in range(1, a.placas + 1, 50)]
    with Pool(a.nucleos) as p, open(os.path.join(a.salida, "arranques_por_par.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("N Rc_Mohm arranque placa par EA EA_mitad_antes picos_al_reves df_Hz".split())
        for n, r in enumerate(p.imap_unordered(tarea, tr)):
            w.writerows(r); fo.flush(); print(n + 1, "de", len(tr), flush=True)
