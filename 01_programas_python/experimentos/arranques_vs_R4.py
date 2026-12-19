#!/usr/bin/env python3
"""
arranques_vs_R4.py - Cuanto pesa la carga inicial de los condensadores segun R4 (y Rc).

Placas Monte Carlo al 1 %, los tres arranques de compara_arranques.py y el mismo R4 en todos los osciladores.
Sobre ~46k la frecuencia ya casi no depende de R4, asi que el potenciometro no sirve para igualarlas. Aqui se igualan
escalando los tres condensadores de cada oscilador (unas decimas de %), que cambia la frecuencia sin tocar la orbita.
En el programa eso equivale a escalar por el mismo factor las resistencias que cargan a esos condensadores.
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

R4S = [34, 37, 40, 42, 43, 44, 45, 46, 48, 52]
T = {2: 1.6, 10: 3.0, 50: 6.0}
CARGAN = ("R1", "R2", "R3", "R7", "R13", "R11", "R12")


def placas(N, r4, Rc, ks):
    """Lista de (p, K) con frecuencias igualadas, y los factores de los condensadores."""
    q = [rr.leer_netlist(gen_ring.build(N, R4=f"{r4}k", Rc=f"{Rc}Meg", topology=ca.TOP[N], tol=0.01, mc_seed=k, sweep="Rc"), N) for k in ks]
    solos = [({r: v[[i]] for r, v in p.items()}, np.zeros((1, 1))) for p, _ in q for i in range(N)]
    t, X = rr.simular(solos, np.full((len(solos), 1, 3), 0.1), 2.0, dt=1e-5, guardar_desde=0.5, cada=3)
    f = np.array([rr.frecuencia(t, X[:, b, 0, 0]) for b in range(len(solos))]).reshape(len(ks), N)
    s = f / np.median(f, axis=1, keepdims=True)
    return [({r: v * s[b] if r in CARGAN else v for r, v in p.items()}, K / s[b][:, None]) for b, (p, K) in enumerate(q)], s, np.median(f)


def tarea(a):
    N, r4, Rc, ks = a
    q, _, f = placas(N, r4, Rc, ks); out = []
    for modo in ("descargados", "cargados_n1", "cargados_azar"):
        X0 = np.array([ca.inicio(modo, N, k) for k in ks]); antes = None
        for _ in range(2):
            t, X = rr.simular(q, X0, T[Rc] / 2, dt=1e-5, guardar_desde=T[Rc] / 2 - 0.15, cada=3)
            e = rr.error_pares(X, ca.PARES[N]); X0 = X[-1].astype(float); antes = e if antes is None else antes
        d = int(round(1 / f / (t[1] - t[0])))
        alterna = np.linalg.norm(X[d:, :, 0] - X[:-d, :, 0], axis=-1).mean(0) / np.sqrt(X[:, :, 0].astype(float).var(0).sum(-1))
        inv = ca.picos_al_reves(t, X, ca.PARES[N], f)
        df = [np.ptp([rr.frecuencia(t, X[:, b, i, 0]) for i in range(N)]) for b in range(len(ks))]
        for b, k in enumerate(ks):
            out.append([N, r4, Rc, modo, k, *(f"{v:.5f}" for v in (e[b].mean(), e[b].max(), antes[b].max(), alterna[b], df[b])), int(inv[b].any())])
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--placas", type=int, default=100); ap.add_argument("--nucleos", type=int, default=4)
    a = ap.parse_args()
    tr = [(N, r, Rc, list(range(k, min(k + 25, a.placas + 1)))) for Rc in (50, 10, 2) for N in (6, 5, 4, 3, 2) for r in R4S for k in range(1, a.placas + 1, 25)]
    with Pool(a.nucleos) as p, open(os.path.join(a.salida, "arranques_vs_R4.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("N R4_kohm Rc_Mohm arranque placa EA_promedio EA_peor_par EA_peor_par_mitad_antes cambio_entre_ciclos df_Hz algun_par_al_reves".split())
        for n, r in enumerate(p.imap_unordered(tarea, tr)):
            w.writerows(r); fo.flush(); print(n + 1, "de", len(tr), flush=True)
