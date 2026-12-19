#!/usr/bin/env python3
"""
r_quiebre.py - Resistencia de acoplamiento en que se pierde la sincronia, segun N: R_quiebre(N).

Quiebre: el Rc mas alto con el que todos los osciladores tienen la misma frecuencia. Para cada placa se busca por
biseccion (12 pasos, 0,2 % de resolucion), partiendo siempre con los condensadores descargados. Se cuenta como
perdida si las frecuencias medias difieren mas de 0,2 Hz en la segunda mitad de la simulacion.

Placas Monte Carlo al 1 % (3 sigma), R4 = 43k en todos, sin ajustar. Conexiones de N = 2 a 6 (carpeta 04) y
anillos (N = 3 a 20). Se compara con un modelo de fase: dphi_i/dt = w_i + (g / Rc) * suma sen(phi_j - phi_i).

  python3 r_quiebre.py --validar                      # el caso conocido de ngspice: 24,5 a 24,6 Mohm
  python3 r_quiebre.py --salida ../../10_R_quiebre_segun_N/resultados/csv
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

R0, LO, HI = 1e6, 0.2e6, 2000e6


def frecs(t, X):
    """Frecuencia media de cada oscilador (B, N) por cruces por cero de subida de x."""
    x = X[..., 0]; s = (x[:-1] < 0) & (x[1:] >= 0); B, N = x.shape[1:]; f = np.empty((B, N))
    for b in range(B):
        for i in range(N):
            k = np.nonzero(s[:, b, i])[0]; tc = t[k] - x[k, b, i] * (t[k + 1] - t[k]) / (x[k + 1, b, i] - x[k, b, i])
            f[b, i] = (len(tc) - 1) / (tc[-1] - tc[0])
    return f


def solos(q):
    s = [({r: v[[i]] for r, v in p.items()}, np.zeros((1, 1))) for p, _ in q for i in range(len(p["R1"]))]
    t, X = rr.simular(s, np.full((len(s), 1, 3), 0.1), 2.0, dt=1e-5, guardar_desde=0.5, cada=10)
    return frecs(t, X).reshape(len(q), -1)


def corre(q, Rc, T):
    N = len(q[0][0]["R1"]); X0 = np.tile([-0.115e-3, 1.353e-3, 0.578e-3], (len(q), N, 1))
    t, X = rr.simular([(p, K * R0 / r) for (p, K), r in zip(q, Rc)], X0, T, dt=1e-5, guardar_desde=T / 2, cada=10)
    return np.ptp(frecs(t, X), axis=1)


def quiebre(q, T, pasos=12):
    lo, hi = np.full(len(q), LO), np.full(len(q), HI)
    for _ in range(pasos):
        m = np.sqrt(lo * hi); ok = corre(q, m, T) < 0.2
        lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
    return lo, hi


def quiebre_fase(w, A, pasos=14, T=200.0, dt=0.05):
    """Acoplamiento minimo k (rad/s por conexion) que mantiene enganchadas las fases. w: (B, N) en rad/s; A: (N, N)."""
    lo, hi = np.full(len(w), 1e-3), np.full(len(w), 1e4); w = w - w.mean(1, keepdims=True)
    for _ in range(pasos + 6):
        k = np.sqrt(lo * hi); W = w / k[:, None]; p = np.zeros_like(w); n = int(T / dt)
        def f(p): return W + (A[None] * np.sin(p[:, None, :] - p[:, :, None])).sum(-1)
        for j in range(n):
            if j == n // 2: pm = p.copy()
            a = f(p); p = p + dt * f(p + dt / 2 * a)
        ok = np.ptp(p - pm, axis=1) < 1.0
        lo, hi = np.where(ok, lo, k), np.where(ok, k, hi)
    return np.sqrt(lo * hi)


def tarea(a):
    nombre, N, top, ks, T = a
    q = [rr.leer_netlist(gen_ring.build(N, Rc="1Meg", topology=top, tol=0.01, mc_seed=k, sweep="Rc"), N) for k in ks]
    f0 = solos(q); lo, hi = quiebre(q, T)
    A = np.zeros((N, N))
    for i in range(1, N + 1):
        for j in gen_ring.neighbors(i, N, top): A[i - 1, j - 1] = 1
    kf = quiebre_fase(2 * np.pi * f0, A)
    return [[nombre, N, k, f"{np.sqrt(l * h) / 1e6:.4f}", int(h >= HI * 0.999), int(l <= LO * 1.001), f"{np.ptp(f):.4f}", f"{f.std():.4f}", f"{c:.5f}"]
            for k, l, h, f, c in zip(ks, lo, hi, f0, kf)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--validar", action="store_true"); ap.add_argument("--nucleos", type=int, default=4); a = ap.parse_args()
    if a.validar:
        q = rr.leer_netlist(gen_ring.build(3, R4="43k,41k,40k", Rc="1Meg", topology="ring", sweep="Rc"), 3)
        for T in (4.0, 8.0, 20.0):
            lo, hi = quiebre([q], T, 14); print(f"N = 3, R4 = 43/41/40k, {T:.0f} s: quiebre entre {lo[0] / 1e6:.2f} y {hi[0] / 1e6:.2f} Mohm (ngspice: 24,5 a 24,6)", flush=True)
        raise SystemExit
    tr = [("conexiones_1_a_6", N, ca.TOP[N], list(range(k, k + 25)), 4.0) for N in (6, 5, 4, 3, 2) for k in range(1, 201, 25)]
    tr += [("anillo", N, "ring", list(range(k, k + 10)), 6.0 if N < 12 else 10.0) for N in (5, 8, 10, 12, 15, 20) for k in range(1, 31, 10)]
    with Pool(a.nucleos) as p, open(os.path.join(a.salida, "r_quiebre_por_placa.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("configuracion N placa R_quiebre_Mohm sobre_2000M bajo_0_2M dispersion_f_Hz sigma_f_Hz k_critico_modelo_fase".split())
        for n, r in enumerate(p.imap_unordered(tarea, tr)): w.writerows(r); fo.flush(); print(n + 1, "de", len(tr), flush=True)
