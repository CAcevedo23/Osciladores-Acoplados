#!/usr/bin/env python3
"""
mc_opamps.py - Monte Carlo de la tension de offset de los opamps (TL082) con el metodo rapido.

Cada opamp recibe su propio offset: normal de media 0 y sigma 5 mV, cortada en +-15 mV. 15 mV es el maximo de la hoja
de datos del TL082C y 3 mV su valor tipico (la mediana de |offset| del sorteo es 3,4 mV).

Variantes: "resistencias" (1 %, R4 ajustado como siempre), "opamps" (solo offsets, R4 = 43k), "ambos" y
"ambos_ajustado" (ambos, con R4 de cada oscilador movido entre 39k y 45k hasta igualar las frecuencias reales).

  opamps_N1.csv            un oscilador: frecuencia, amplitud, nivel medio y regimen
  opamps_sensibilidad.csv  efecto de +5 y -5 mV en cada opamp
  opamps_redes.csv         N = 2 a 6: error con y sin el nivel medio, enganche y patron
  opamps_quiebre.csv       R de quiebre con cada variante
"""
import argparse, csv, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from multiprocessing import Pool
import numpy as np
import gen_ring
import rossler_rapido as rr
import compara_arranques as ca
import estados_iniciales as ei

SIG, MAX = 5e-3, 15e-3
CLAVES = ("x", "y", "z", "inv", "dio", "sum")
T = {2: 2.0, 10: 3.0, 50: 6.0}


def sorteo(N, k, sig=SIG):
    r = np.random.default_rng(90000 + k); u = lambda *a: np.clip(r.normal(0, sig, a), -MAX, MAX)
    return {**{c: u(N) for c in CLAVES}, "res": u(N, N)}


def solo(p, v=None, T_=1.5):
    """(f, pico a pico, medias x y z, alturas de pico distintas, mayor salto entre alturas) de osciladores sueltos. p: {R: (B,)}; v: {opamp: (B,)}"""
    B = len(p["R1"]); P = []
    for b in range(B):
        q = {r: w[[b]] for r, w in p.items()}; P.append(rr.con_offsets(q, np.zeros((1, 1)), {c: w[[b]] for c, w in v.items() if c != "res"}) if v else (q, np.zeros((1, 1))))
    t, X = rr.simular(P, np.full((B, 1, 3), 0.1), T_, dt=1e-5, guardar_desde=T_ - 0.5, cada=4); X = X[:, :, 0].astype(float); s = []
    for b in range(B):
        x = X[:, b]; f = rr.frecuencia(t, x[:, 0] - x[:, 0].mean())
        u = x[:, 0]; k = np.nonzero((u[1:-1] > u[:-2]) & (u[1:-1] >= u[2:]) & (u[1:-1] > u.mean()))[0] + 1     # alturas de los picos, con parabola
        h = np.sort(u[k] + (u[k + 1] - u[k - 1]) ** 2 / (8 * (2 * u[k] - u[k - 1] - u[k + 1]))) if len(k) else np.zeros(1)
        alturas = 1 + int((np.diff(h) > 0.003).sum()); brecha = np.diff(h).max() if len(h) > 1 else 0
        s.append([f, np.ptp(x[:, 0]), *x.mean(0), alturas, brecha])
    return np.array(s)


def regimen(n, _): return {1: "periodo 1", 2: "periodo 2", 4: "periodo 4"}.get(int(n), "caos o transicion")


def ajusta(p, v, meta=None):
    """Mueve R4 hasta igualar la frecuencia real de los osciladores, sin salir de 39k-45k."""
    p = dict(p); p["R4"] = p["R4"].copy(); f = solo(p, v)[:, 0]; meta = np.median(f) if meta is None else meta
    for _ in range(5):
        p["R4"] = np.clip(p["R4"] + (meta - f) / 3.2e-3 * 0.8, 39e3, 45e3); f = solo(p, v)[:, 0]
    return p


def red(N, k, var, Rc="50Meg"):
    if var == "opamps": q = rr.leer_netlist(gen_ring.build(N, Rc=Rc, topology=ca.TOP[N], sweep="Rc"), N)
    else:
        q = ca.placa(N, k, Rc)
        if q is None: return None
        q = q[1:]
    p, K = q; v = None if var == "resistencias" else sorteo(N, k)
    if var == "ambos_ajustado": p = ajusta(p, v)
    return p, K, v


arma = lambda p, K, v: rr.con_offsets(p, K, v) if v else (p, K)


def tarea(a):
    N, var, ks = a; R = [(k, red(N, k, var)) for k in ks]; R = [(k, r) for k, r in R if r]; out = []
    f0 = [solo(r[0], r[2])[:, 0] for _, r in R]
    for Rc, T_ in T.items():
        P = [arma(p, K * 50 / Rc, v) for _, (p, K, v) in R]; X0 = np.array([ca.inicio("descargados", N, k) for k, _ in R])
        t, X = rr.simular(P, X0, T_, dt=1e-5, guardar_desde=T_ - 0.3, cada=4); X = X.astype(float)
        e = rr.error_pares(X, ca.PARES[N]); s = rr.error_pares(X - X.mean(0), ca.PARES[N]); pat = ei.corre(N, Rc, X0, placas=P, Tt=T_)
        for b, (k, _) in enumerate(R):
            df = np.ptp([rr.frecuencia(t, X[:, b, i, 0] - X[:, b, i, 0].mean()) for i in range(N)])
            out.append([N, var, Rc, k, *(f"{u:.5f}" for u in (e[b].mean(), e[b].max(), s[b].mean(), s[b].max(), df, np.ptp(f0[b]))), pat[b][0] if df < 0.2 else "sueltos"])
    return out


def quiebre(a):
    N, var, ks = a; R = [red(N, k, var) for k in ks]; R = [(k, r) for k, r in zip(ks, R) if r]; X0 = np.array([ca.inicio("descargados", N, k) for k, _ in R])
    lo, hi = np.full(len(R), 0.2), np.full(len(R), 2000.0)
    for _ in range(10):
        m = np.sqrt(lo * hi); t, X = rr.simular([arma(p, K * 50 / r, v) for (_, (p, K, v)), r in zip(R, m)], X0, 4.0, dt=1e-5, guardar_desde=2.0, cada=10); X = X.astype(float)
        df = np.array([np.ptp([rr.frecuencia(t, X[:, b, i, 0] - X[:, b, i, 0].mean()) for i in range(N)]) for b in range(len(R))]); ok = df < 0.2; lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
    return [[N, var, k, f"{np.sqrt(l * h):.3f}"] for (k, _), l, h in zip(R, lo, hi)]


def uno(a):
    var, ks = a; B = len(ks); p0 = ei.ideal(1, 50)[0]; p = {r: np.repeat(w, B) for r, w in p0.items()}
    if var != "opamps":
        for r in ca.NOM: p[r] = p[r] * (1 + np.array([np.random.default_rng([k, i]).normal(0, 0.01 / 3) for k in ks for i in [sorted(ca.NOM).index(r)]]))
    v = None if var == "resistencias" else {c: np.array([sorteo(1, k)[c][0] for k in ks]) for c in CLAVES}
    return [[var, k, *(f"{u:.5f}" for u in s), regimen(s[5], s[6])] for k, s in zip(ks, solo(p, v))]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--nucleos", type=int, default=2); ap.add_argument("--placas", type=int, default=200); a = ap.parse_args()
    def escribe(n, cab, filas):
        with open(os.path.join(a.salida, n), "w", newline="") as f: w = csv.writer(f); w.writerow(cab.split()); w.writerows(filas)
        print(n, flush=True)
    V = ("resistencias", "opamps", "ambos", "ambos_ajustado"); lotes = lambda n, m: [list(range(k, min(k + m, n + 1))) for k in range(1, n + 1, m)]
    med = "f_Hz x_pp_V x_media_V y_media_V z_media_V alturas_de_pico salto_entre_picos_V regimen"
    with Pool(a.nucleos) as po:
        escribe("opamps_N1.csv", "variante placa " + med, sum(po.map(uno, [(v, l) for v in V[:3] for l in lotes(500, 50)]), []))
        p0 = ei.ideal(1, 50)[0]; C = [("nada", 0.0)] + [(c, s) for c in CLAVES[:5] for s in (-SIG, SIG)]; v = {c: np.array([s if c == q else 0.0 for q, s in C]) for c in CLAVES}
        escribe("opamps_sensibilidad.csv", "opamp offset_V " + med, [[c, s, *(f"{u:.5f}" for u in r), regimen(r[5], r[6])] for (c, s), r in zip(C, solo({r: np.repeat(w, len(C)) for r, w in p0.items()}, v))])
        escribe("opamps_redes.csv", "N variante Rc_Mohm placa EA_promedio EA_peor_par EA_promedio_sin_nivel EA_peor_par_sin_nivel df_Hz dispersion_f_propias_Hz patron", sum(po.map(tarea, [(N, v, l) for v in V for N in (6, 5, 4, 3, 2) for l in lotes(a.placas, 50)], chunksize=1), []))
        escribe("opamps_quiebre.csv", "N variante placa R_quiebre_Mohm", sum(po.map(quiebre, [(N, v, l) for v in V for N in (6, 5, 4, 3, 2) for l in lotes(100, 50)], chunksize=1), []))
