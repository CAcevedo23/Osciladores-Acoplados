#!/usr/bin/env python3
"""
pares_monte_carlo.py - Que pares se sincronizan en las redes de N = 2 a 6 (redes.py), par por par.

  normal    componentes ideales, R4 = 43k; cada repeticion parte de una carga al azar entre -0,3 y 0,3 V
  mc_0V     resistencias al 1 % (3 sigma) y R4 ajustado, condensadores en 0 V
  mc_azar   las mismas placas, con carga al azar
  mc_opamps las mismas placas, ademas con offset en cada opamp (sigma 5 mV, tope 15 mV), condensadores en 0 V

Una fila por par, conectado o no. estado:
  igual          E/A < 0,05
  mismo_turno    misma frecuencia y hacen juntos el pico alto, pero E/A >= 0,05
  al_reves       misma frecuencia, uno hace el pico alto cuando el otro hace el bajo
  suelto         frecuencias distintas (mas de 0,2 Hz)

  python3 pares_monte_carlo.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/pares
"""
import argparse, csv, os, sys, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
_h = os.environ.get("OMP_NUM_THREADS")
import numpy as np
import gen_ring
import compara_arranques as ca
if _h is None: os.environ.pop("OMP_NUM_THREADS", None)          # compara_arranques pide un nucleo; aqui se usan todos
import rossler_rapido as rr
from redes import REDES

ORDEN = ("2", "3", "4", "5", "6u", "6b")
TT = {50: 6.0, 20: 4.0, 10: 3.0, 2: 2.0}
CLAVES = ("x", "y", "z", "inv", "dio", "sum")
wrap = lambda a: np.angle(np.exp(1j * a))


def ideal(red, Rc, R4="43k"):
    N, top = REDES[red]; return rr.leer_netlist(gen_ring.build(N, R4=R4, Rc=f"{Rc}Meg", topology=top, sweep="Rc"), N)


def placa(red, k, Rc, tol=0.01):
    """Placa k con R4 ajustado (mismas reglas que compara_arranques.placa), o None si no se puede igualar."""
    N, top = REDES[red]; net = lambda R4: rr.leer_netlist(gen_ring.build(N, R4=R4, Rc=f"{Rc}Meg", topology=top, tol=tol, mc_seed=k, sweep="Rc"), N)
    p, _ = net("43k"); f = 1136.38 + sum(ca.COEF[r] * (p[r] / ca.NOM[r] - 1) * 100 for r in ca.COEF if r in ca.NOM); F = ca.F_R4
    lo, hi = f.max() - (1136.38 - F[0, 1]), f.min() + F[-1, 1] - 1136.38
    if lo > hi: return None
    m = np.clip(np.median(f), lo + 0.05, hi - 0.05); return net(",".join(f"{r:.0f}" for r in np.interp(1136.38 + m - f, F[:, 1], F[:, 0])))


def offsets(N, k, sig=5e-3, tope=15e-3):
    r = np.random.default_rng(90000 + k); u = lambda *a: np.clip(r.normal(0, sig, a), -tope, tope); return {"off": {**{c: u(N) for c in CLAVES}, "res": u(N, N)}}


def conectados(red):
    """{(i, j): 2 en ambos sentidos, 1 en uno, 0 sin conexion}, i < j."""
    N, top = REDES[red]; f = gen_ring.parse_graph(top, N); return {(i, j): (j in f[i]) + (i in f[j]) for i in range(1, N + 1) for j in range(i + 1, N + 1)}


def mide(t, X, pares):
    """E/A, E/A sin nivel medio, desfase (grados del ciclo, j respecto de i), al reves (0/1) y df de cada par: arreglos (B, pares)."""
    X = X.astype(float); B, N = X.shape[1:3]; E = rr.error_pares(X, pares); m = X.mean(0); E0 = rr.error_pares(X - m, pares); x = X[..., 0] - m[..., 0]
    F = np.array([[rr.frecuencia(t, x[:, b, i]) for i in range(N)] for b in range(B)]); des, rev, df = (np.empty((B, len(pares))) for _ in range(3)); d = t[1] - t[0]
    for b in range(B):
        g = np.nanmean(F[b]); n = int(round(np.floor((t[-1] - t[0]) * g / 2) * 2 / g / d)) if g > 0 else len(t); w = np.hanning(n)
        S, H = ((x[:n, b] * (w * np.exp(-2j * np.pi * q * (t[:n] - t[0])))[:, None]).sum(0) for q in (g, g / 2))
        for c, (i, j) in enumerate(pares):
            a = np.angle(S[j - 1] / S[i - 1]); des[b, c] = np.degrees(a); rev[b, c] = np.cos(np.angle(H[j - 1] / H[i - 1]) - a / 2) < 0; df[b, c] = abs(F[b, i - 1] - F[b, j - 1])
    return E, E0, des, rev, df


def estado(E, rev, df): return np.where(~(df <= .2), "suelto", np.where(E < .05, "igual", np.where(rev > 0, "al_reves", "mismo_turno")))


def patron(est, N, pares):
    """Grupos de osciladores iguales, y con ' los que hacen el pico alto al reves del 1. Ej.: '1 | 25 | 36 | 4\''."""
    e = dict(zip(pares, est))
    if "suelto" in est: return "sueltos"
    g = []
    for i in range(1, N + 1):
        for q in g:
            if all(e[a, i] == "igual" for a in q): q.append(i); break
        else: g.append([i])
    return g


def corre(red, var, Rc, ks):
    N = REDES[red][0]; pares = list(conectados(red)); P, X0, kk = [], [], []
    for k in ks:
        q = ideal(red, Rc) if var == "normal" else placa(red, k, Rc)
        if q is None: continue
        if var == "mc_opamps": q = rr.con_opamps(*q, offsets(N, k))
        P.append(q); kk.append(k); X0.append(np.random.default_rng([N, k]).uniform(-.3, .3, (N, 3)) if var in ("normal", "mc_azar") else np.tile([-0.115e-3, 1.353e-3, 0.578e-3], (N, 1)))
    t, X = rr.simular(P, np.array(X0), TT[Rc], dt=1e-5, guardar_desde=TT[Rc] - .2, cada=4); return kk, pares, mide(t, X, pares)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default="."); ap.add_argument("--n", type=int, default=200); ap.add_argument("--redes", help="ej.: 5,6u"); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, "pares_redes_corregidas.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("red variante Rc_Mohm repeticion par conexion EA EA_sin_nivel desfase_grados al_reves df_Hz estado".split())
        for var in ("normal", "mc_azar", "mc_0V", "mc_opamps"):
            for red in ORDEN if a.redes is None else a.redes.split(","):
                con = conectados(red); t0 = time.time()
                tope = a.n if var in ("normal", "mc_azar") else a.n // 2
                for Rc in TT:
                    for k0 in range(1, tope + 1, 100):
                        kk, pares, (E, E0, des, rev, df) = corre(red, var, Rc, range(k0, min(k0 + 100, tope + 1))); est = estado(E, rev, df)
                        w.writerows([red, var, Rc, k, f"{i}-{j}", con[i, j], f"{E[b, c]:.5f}", f"{E0[b, c]:.5f}", f"{des[b, c]:.2f}", int(rev[b, c]), f"{df[b, c]:.4f}", est[b, c]] for b, k in enumerate(kk) for c, (i, j) in enumerate(pares))
                    fo.flush()
                print(var, red, f"{time.time() - t0:.0f} s", flush=True)
