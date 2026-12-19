#!/usr/bin/env python3
"""
barrido_R4.py - Que hacen 1 a 6 osciladores al ir aumentando R4 (metodo propio, rossler_rapido.py).

Escribe en --salida:
  bifurcacion_N1.csv     maximos de x de un oscilador ideal para cada R4
  sincronia_vs_R4.csv    E/A del peor par (placas Monte Carlo al 1 %, el mismo R4 en todos) para N = 2 a 6
y en --espacio-tiempo: espacio_tiempo_R4.npz, la senal x de un anillo de 6 para varios R4.
"""
import argparse, csv, os
os.environ.setdefault("OMP_NUM_THREADS", "1")
from multiprocessing import Pool
import numpy as np
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import gen_ring
import rossler_rapido as rr
import compara_arranques as ca


def placa(N, r4, k, Rc):
    return rr.leer_netlist(gen_ring.build(N, R4=f"{r4:.0f}", Rc=Rc, topology=ca.TOP.get(N, "ring"), tol=0.01 if k else 0, mc_seed=k, sweep="Rc" if N > 1 else "R4"), N)


def maximos(x):
    k = np.nonzero((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]) & (x[1:-1] > 0))[0] + 1
    return x[k]


def sinc(a):
    N, r4, placas, Rc = a
    q = [placa(N, r4, k, Rc) for k in placas]
    t, X = rr.simular(q, np.zeros((len(q), N, 3)), 1.2, dt=1e-5, guardar_desde=0.9, cada=3)
    e = rr.error_pares(X, ca.PARES[N])
    df = [np.ptp([rr.frecuencia(t, X[:, b, i, 0]) for i in range(N)]) for b in range(len(q))]
    return [[N, r4, k, f"{e[b].mean():.5f}", f"{e[b].max():.5f}", f"{df[b]:.4f}"] for b, k in enumerate(placas)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--espacio-tiempo", default=".")
    ap.add_argument("--Rc", default="2Meg"); ap.add_argument("--placas", type=int, default=50); ap.add_argument("--nucleos", type=int, default=4)
    a = ap.parse_args()
    r4 = np.arange(30e3, 52e3 + 1, 100)
    t, X = rr.simular([placa(1, r, 0, a.Rc) for r in r4], np.full((len(r4), 1, 3), 0.1), 1.0, dt=5e-6, guardar_desde=0.9, cada=1)
    with open(os.path.join(a.salida, "bifurcacion_N1.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["R4_ohm", "x_max_V"])
        for b, r in enumerate(r4): w.writerows([[int(r), f"{m:.5f}"] for m in maximos(X[:, b, 0, 0])])
    with Pool(a.nucleos) as p:
        R = p.map(sinc, [(N, r, list(range(1, a.placas + 1)), a.Rc) for N in range(2, 7) for r in np.arange(30e3, 52e3 + 1, 1e3)], chunksize=1)
    with open(os.path.join(a.salida, "sincronia_vs_R4.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow("N R4_ohm placa EA_promedio EA_peor_par df_Hz".split())
        for r in R: w.writerows(r)
    v = [31e3, 34e3, 37e3, 40e3, 43e3, 46e3, 50e3]
    t, X = rr.simular([placa(6, r, 1, a.Rc) for r in v], np.zeros((len(v), 6, 3)), 1.2, dt=1e-5, guardar_desde=1.19, cada=1)
    np.savez_compressed(os.path.join(a.espacio_tiempo, "espacio_tiempo_R4.npz"), R4=v, t=t, x=X[..., 0])
