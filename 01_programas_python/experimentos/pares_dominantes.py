#!/usr/bin/env python3
"""
pares_dominantes.py - ¿Los pares bien sincronizados dictan lo que hace el resto del circuito?

Rc = 2 Mohm, condensadores en 0 V, placas Monte Carlo al 1 %. Tres pruebas:
  A frecuencia.  Con R4 = 43k en todos (frecuencias propias distintas) se mide la frecuencia comun y se compara con
                 el promedio de las frecuencias propias de TODOS y con el promedio de las del mejor par.
  B reemplazo.   En cada placa se cambian los dos osciladores del mejor par por otros dos y se mira si cambia el error
                 del peor par; y al reves. Solo placas en que ambos pares no comparten oscilador.
  C par aislado. Cada par conectado se simula solo (N = 2) y se compara su error con el que tiene dentro de la red.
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

T, DT = 1.0, 1e-5


def corre(q, N, T=T):
    t, X = rr.simular(q, np.zeros((len(q), N, 3)), T, dt=DT, guardar_desde=T - 0.2, cada=3)
    return t, X


def f43(p):
    return 1136.38 + sum(ca.COEF[r] * (p[r] / ca.NOM[r] - 1) * 100 for r in ca.COEF if r in ca.NOM)


def tarea(a):
    prueba, N, ks = a
    par = ca.PARES[N]; out = []
    if prueba == "A":
        q = [rr.leer_netlist(gen_ring.build(N, Rc="2Meg", topology=ca.TOP[N], tol=0.01, mc_seed=k, sweep="Rc"), N) for k in ks]
        t, X = corre(q, N, 1.5); e = rr.error_pares(X, par)
        for b, k in enumerate(ks):
            fr = [rr.frecuencia(t, X[:, b, i, 0]) for i in range(N)]; f0 = f43(q[b][0]); i, j = par[int(e[b].argmin())]
            out.append(["A", N, k, np.mean(fr), max(fr) - min(fr), f0.mean(), (f0[i - 1] + f0[j - 1]) / 2, *f0, *[""] * (6 - N)])
        return out
    P = {k: ca.placa(N, k, "2Meg") for k in ks}; P = {k: (v[1], v[2]) for k, v in P.items() if v}; ks = list(P)
    _, X = corre([P[k] for k in ks], N); e = rr.error_pares(X, par)
    if prueba == "C":
        for c, (i, j) in enumerate(par):
            s = [i - 1, j - 1]; q = []
            for k in ks:
                p, K = P[k]; g = K[s[1], s[0]]                      # j recibe de i en todas las configuraciones
                q.append(({r: v[s] for r, v in p.items()}, np.array([[-g, g], [g, -g]])))
            _, Y = corre(q, 2); ei = rr.error_pares(Y, [(1, 2)])[:, 0]
            out += [["C", N, k, f"{i}-{j}", e[b, c], ei[b]] for b, k in enumerate(ks)]
        return out
    q, info = [], []
    for b, k in enumerate(ks):
        m, w = par[int(e[b].argmin())], par[int(e[b].argmax())]
        if set(m) & set(w):
            continue
        don = rr.leer_netlist(gen_ring.build(N, topology=ca.TOP[N], tol=0.01, mc_seed=k + 5000, sweep="Rc"), N)[0]
        meta = f43(P[k][0]) + np.interp(P[k][0]["R4"], ca.F_R4[:, 0], ca.F_R4[:, 1]) - 1136.38      # frecuencia comun de la placa
        for nom, s in (("cambia_mejor", m), ("cambia_peor", w)):
            p = {r: v.copy() for r, v in P[k][0].items()}; s = [x - 1 for x in s]
            for r in p: p[r][s] = don[r][s]
            p["R4"][s] = np.interp(1136.38 + meta.mean() - f43(don)[s], ca.F_R4[:, 1], ca.F_R4[:, 0])
            q.append((p, P[k][1])); info.append((k, nom, par.index(m), par.index(w), b))
    if q:
        _, X = corre(q, N); e2 = rr.error_pares(X, par)
        out = [["B", N, k, nom, e[b, m], e2[n, m], e[b, w], e2[n, w]] for n, (k, nom, m, w, b) in enumerate(info)]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--placas", type=int, default=200); ap.add_argument("--nucleos", type=int, default=4)
    a = ap.parse_args()
    cab = {"A": ["prueba", "N", "placa", "f_comun", "df", "f_prom_todos", "f_prom_mejor_par"] + [f"f{i}" for i in range(1, 7)],
           "B": "prueba N placa cambio mejor_antes mejor_despues peor_antes peor_despues".split(), "C": "prueba N placa par EA_red EA_aislado".split()}
    tr = [(p, N, list(range(k, min(k + 50, a.placas + 1)))) for p in "ABC" for N in (3, 4, 5, 6) if not (p == "B" and N == 3) for k in range(1, a.placas + 1, 50)]
    with Pool(a.nucleos) as po:
        R = po.map(tarea, tr, chunksize=1)
    for p in "ABC":
        with open(os.path.join(a.salida, {"A": "pares_frecuencia.csv", "B": "pares_reemplazo.csv", "C": "pares_aislados.csv"}[p]), "w", newline="") as fo:
            w = csv.writer(fo); w.writerow(cab[p])
            for r, j in zip(R, tr):
                if j[0] == p: w.writerows([[f"{v:.6f}" if isinstance(v, float) else v for v in x] for x in r])
    print("listo")
