#!/usr/bin/env python3
"""
mc_condensadores.py - Monte Carlo de los condensadores de los tres integradores (1 nF) con el metodo propio.

La tolerancia se toma como 3 sigma, igual que en las resistencias: "cond5" es 5 % (sigma = 1,67 %). Cada condensador se
sortea por separado. El tiempo del integrador es R C, asi que cambiar C equivale a escalar las resistencias que llegan a ese
integrador (y, en el de y, tambien Rc).

Variantes: "res1" (solo resistencias al 1 %), "cond1", "cond2", "cond5", "cond10" (solo condensadores), "res1+cond5" y las
que terminan en "_aj", con R4 de cada oscilador movido entre 39k y 45k para igualar frecuencias. Las demas usan R4 = 43k.

  condensadores_N1.csv            un oscilador: frecuencia, amplitud y regimen
  condensadores_sensibilidad.csv  un condensador a la vez
  condensadores_redes.csv         N = 2 a 6: E/A y enganche segun Rc
  condensadores_quiebre.csv       R de quiebre

Si se corta, al correrlo de nuevo sigue donde quedo.
"""
import argparse, csv, os, re, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from multiprocessing import Pool
import numpy as np
import gen_ring
import rossler_rapido as rr
import compara_arranques as ca
import estados_iniciales as ei
import mc_opamps as mo

LLEGAN = {"x": ("R1", "R2", "R3"), "y": ("R7", "R13"), "z": ("R11", "R12")}
T = {0.5: 1.0, 1: 1.5, 2: 2.0, 10: 3.0, 50: 6.0}
VAR = ("res1", "cond1", "cond2", "cond5", "cond10", "res1+cond5", "res1+cond1_aj", "res1+cond2_aj", "res1+cond5_aj")


def sorteo_c(N, k, tol):
    """C real / C nominal de cada oscilador, {x, y, z: (N,)}"""
    r = np.random.default_rng([4100, N, k]).normal(0, tol / 300, (3, N)); return {c: 1 + r[i] for i, c in enumerate("xyz")}


def con_cond(p, K, c):
    p = dict(p)
    for n, R in LLEGAN.items():
        for r in R: p[r] = p[r] * c[n]
    return p, K / c["y"][:, None]


def en_netlist(net, c, C=1e-9):
    """El mismo sorteo escrito en un netlist de gen_ring (C1 = x, C2 = y, C3 = z)."""
    for q, n in enumerate("xyz", 1):
        for i, u in enumerate(c[n], 1): net, m = re.subn(rf"(?m)^(C{q}_{i} \S+ \S+) \S+", rf"\g<1> {C * u:.8g}", net); assert m == 1
    return net


def tolc(var): m = re.search(r"cond(\d+)", var); return float(m.group(1)) if m else 0.0


def placa(N, k, var):
    """(p, K) con Rc = 1 Mohm, y si las frecuencias quedaron igualadas (menos de 0,5 Hz)."""
    net = gen_ring.build(N, Rc="1Meg", topology=ca.TOP[N], sweep="Rc", **(dict(tol=0.01, mc_seed=k) if "res1" in var else {})); p, K = rr.leer_netlist(net, N)
    if tolc(var): p, K = con_cond(p, K, sorteo_c(N, k, tolc(var)))
    if var.endswith("_aj"): p = mo.ajusta(p, None)
    return p, K


def redes(a):
    N, var, ks = a; q = [placa(N, k, var) for k in ks]; f0 = np.array([mo.solo(p)[:, 0] for p, _ in q]); X0 = np.array([ca.inicio("descargados", N, k) for k in ks]); out = []
    for Rc, T_ in T.items():
        t, X = rr.simular([(p, K / Rc) for p, K in q], X0, T_, dt=1e-5, guardar_desde=T_ - 0.3, cada=4); X = X.astype(float); e = rr.error_pares(X, ca.PARES[N])
        for b, k in enumerate(ks):
            df = np.ptp([rr.frecuencia(t, X[:, b, i, 0] - X[:, b, i, 0].mean()) for i in range(N)]); out.append([N, var, Rc, k, f"{e[b].mean():.5f}", f"{e[b].max():.5f}", f"{df:.4f}", f"{np.ptp(f0[b]):.4f}"])
    return out


def quiebre(a):
    N, var, ks = a; q = [placa(N, k, var) for k in ks]; X0 = np.array([ca.inicio("descargados", N, k) for k in ks]); lo, hi = np.full(len(q), 0.05), np.full(len(q), 2000.0)
    for _ in range(11):
        m = np.sqrt(lo * hi); t, X = rr.simular([(p, K / r) for (p, K), r in zip(q, m)], X0, 4.0, dt=1e-5, guardar_desde=2.0, cada=10); X = X.astype(float)
        ok = np.array([np.ptp([rr.frecuencia(t, X[:, b, i, 0] - X[:, b, i, 0].mean()) for i in range(N)]) for b in range(len(q))]) < 0.2; lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
    return [[N, var, k, f"{np.sqrt(l * h):.4f}"] for k, l, h in zip(ks, lo, hi)]


def uno(a):
    var, ks = a; B = len(ks); p = {r: np.repeat(w, B) for r, w in ei.ideal(1, 50)[0].items()}
    if "res1" in var:
        for i, r in enumerate(sorted(ca.NOM)): p[r] = p[r] * (1 + np.array([np.random.default_rng([k, i]).normal(0, 0.01 / 3) for k in ks]))
    if tolc(var): p = con_cond(p, np.zeros((B, B)), {n: np.array([sorteo_c(1, k, tolc(var))[n][0] for k in ks]) for n in "xyz"})[0]
    return [[var, k, *(f"{u:.5f}" for u in s), mo.regimen(s[5], s[6])] for k, s in zip(ks, mo.solo(p))]


def tarea(a): return a[0], a[1:], dict(N1=uno, redes=redes, quiebre=quiebre)[a[0]](a[1:])


MED = "f_Hz x_pp_V x_media_V y_media_V z_media_V alturas_de_pico salto_entre_picos_V regimen"
CAB = dict(N1="variante placa " + MED, redes="N variante Rc_Mohm placa EA_promedio EA_peor_par df_Hz dispersion_f_propias_Hz", quiebre="N variante placa R_quiebre_Mohm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default="."); ap.add_argument("--nucleos", type=int, default=2)
    ap.add_argument("--placas", type=int, default=200); ap.add_argument("--placas-quiebre", type=int, default=100); a = ap.parse_args(); F = lambda n: os.path.join(a.salida, f"condensadores_{n}.csv"); hechas = os.path.join(a.salida, "hechas.txt")
    listas = set(open(hechas).read().splitlines()) if os.path.exists(hechas) else set(); lotes = lambda n, m: [list(range(k, min(k + m, n + 1))) for k in range(1, n + 1, m)]
    for n in CAB:
        if not os.path.exists(F(n)): open(F(n), "w").write(",".join(CAB[n].split()) + "\n")
    E = [("nada", 0.0)] + [(c, s) for c in "xyz" for s in (-5, -1, 1, 5)] + [("los tres", s) for s in (-1, 1)]; c = {n: np.array([1 + s / 100 if q in (n, "los tres") else 1.0 for q, s in E]) for n in "xyz"}
    p = con_cond({r: np.repeat(w, len(E)) for r, w in ei.ideal(1, 50)[0].items()}, np.zeros((len(E),) * 2), c)[0]
    with open(F("sensibilidad"), "w", newline="") as f: w = csv.writer(f); w.writerow(("condensador cambio_pct " + MED).split()); w.writerows([q, s, *(f"{u:.5f}" for u in r), mo.regimen(r[5], r[6])] for (q, s), r in zip(E, mo.solo(p)))
    L = [("N1", v, l) for v in VAR[:6] for l in lotes(500, 50)] + [("redes", N, v, l) for v in VAR for N in (6, 5, 4, 3, 2) for l in lotes(a.placas, 50)] + [("quiebre", N, v, l) for v in VAR for N in (6, 5, 4, 3, 2) for l in lotes(a.placas_quiebre, 50)]
    L = [x for x in L if repr(x) not in listas]
    with Pool(a.nucleos) as po:
        for q, (n, r, filas) in enumerate(po.imap_unordered(tarea, L)):
            with open(F(n), "a", newline="") as f: csv.writer(f).writerows(filas)
            open(hechas, "a").write(repr((n, *r)) + "\n"); print(q + 1, "de", len(L), n, r[0], r[1] if n != "N1" else "", flush=True)
