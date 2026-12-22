#!/usr/bin/env python3
"""
caos.py - Cuando el movimiento es caotico y que redes se sincronizan en caos. Metodo rapido (rossler_rapido.py).

El caos se decide con el mayor exponente de Lyapunov: dos copias del circuito parten a 0,1 mV una de otra, cada ciclo se mide cuanto se
separaron y se vuelven a acercar a 0,1 mV. El promedio del logaritmo es lambda, en 1/ciclo:  > 0 caos,  ~ 0 o < 0 periodico.

  python3 caos.py r4    --salida csv     # un oscilador: lambda y maximos de x para cada R4
  python3 caos.py redes --salida csv     # redes de N = 2 a 6 en caos, para varios Rc
"""
import argparse, csv, os, sys, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
_h = os.environ.get("OMP_NUM_THREADS")
import numpy as np
import pares_monte_carlo as pm
import gen_ring
if _h is None: os.environ.pop("OMP_NUM_THREADS", None)
import rossler_rapido as rr
from redes import REDES

D0, CICLO, UMBRAL = 1e-4, 88e-5, 0.02      # V; s (88 pasos, cerca de un periodo); 1/ciclo


def lyapunov(P, X0, T0=.4, n=600, semilla=0):
    """lambda (1/ciclo) de cada placa, y su error estandar por bloques. X0: (B, N, 3)."""
    B = len(P); X = rr.simular(P, X0, T0, dt=1e-5, guardar_desde=T0, cada=1)[1][-1].astype(float); r = np.random.default_rng(semilla); d = r.normal(size=X.shape); nor = lambda a: np.sqrt((a ** 2).sum((1, 2)))[:, None, None]
    d *= D0 / nor(d); L = np.empty((n, B))
    for k in range(n):
        Y = rr.simular(P + P, np.concatenate([X, X + d]), CICLO, dt=1e-5, guardar_desde=CICLO, cada=1)[1][-1].astype(float); X, d = Y[:B], Y[B:] - Y[:B]; g = nor(d); L[k] = np.log(g[:, 0, 0] / D0); d *= D0 / g
    L = L[n // 6:]; b = L[:len(L) // 10 * 10].reshape(10, -1, B).mean(1); return L.mean(0), b.std(0, ddof=1) / 10 ** .5


def maximos(t, x):
    """Maximos locales de x, afinados con una parabola."""
    k = np.nonzero((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]))[0] + 1; a, b, c = x[k - 1], x[k], x[k + 1]; s = (a - c) / (2 * (a - 2 * b + c)); return b - (a - c) * s / 4


def periodo(m, tol=1.5e-3, tope=16):
    """Cada cuantos maximos se repite la secuencia (0 = no se repite hasta 'tope')."""
    for p in range(1, tope + 1):
        if len(m) > 3 * p and np.abs(m[p:] - m[:-p]).max() < tol: return p
    return 0


RCS = (50, 20, 10, 5, 2, 1, .5, .2)
CAOS_R4 = "35k"                             # centro del tramo caotico mas ancho


def placa_red(red, Rc, k=None, R4=CAOS_R4):
    """Red con componentes ideales (k = None) o con resistencias al 1 %, todas con el mismo R4 (sin ajustar)."""
    if k is None: return pm.ideal(red, Rc, R4)
    N, top = REDES[red]; return rr.leer_netlist(gen_ring.build(N, R4=R4, Rc=f"{Rc}Meg", topology=top, tol=.01, mc_seed=k, sweep="Rc"), N)


def mide_caos(X, pares):
    """E/A de cada par y cuantos ciclos se corre uno respecto del otro (giro en el plano x-y). X: (M, B, N, 3)."""
    X = X.astype(float); E = rr.error_pares(X, pares); c = X.mean(0); fi = np.unwrap(np.arctan2(X[..., 1] - c[..., 1], X[..., 0] - c[..., 0]), axis=0); return E, np.stack([np.ptp(fi[..., i - 1] - fi[..., j - 1], axis=0) / (2 * np.pi) for i, j in pares], 1)


def estado_caos(E, corr): return np.where(E < .05, "igual", np.where(corr < 1, "mismo_ritmo", "suelto"))


def redes(salida, n, T=2.0, W=.5):
    with open(os.path.join(salida, "caos_redes_pares.csv"), "w", newline="") as h, open(os.path.join(salida, "caos_redes_lambda.csv"), "w", newline="") as g:
        w, u = csv.writer(h), csv.writer(g); w.writerow("red variante Rc_Mohm repeticion par conexion EA ciclos_corridos estado".split()); u.writerow("red Rc_Mohm arranque lambda_por_ciclo error".split())
        for red in pm.ORDEN:
            N = REDES[red][0]; con = pm.conectados(red); pares = list(con); t0 = time.time()
            for Rc in RCS:
                X0 = np.array([np.random.default_rng([N, k]).uniform(-.3, .3, (N, 3)) for k in range(1, n + 1)])
                for var in ("normal", "mc_azar"):
                    P = [placa_red(red, Rc)] * n if var == "normal" else [placa_red(red, Rc, k) for k in range(1, n + 1)]; X = rr.simular(P, X0, T, dt=1e-5, guardar_desde=T - W, cada=4)[1]; E, cc = mide_caos(X, pares); est = estado_caos(E, cc)
                    w.writerows([red, var, Rc, b + 1, f"{i}-{j}", con[i, j], f"{E[b, c]:.5f}", f"{cc[b, c]:.3f}", est[b, c]] for b in range(n) for c, (i, j) in enumerate(pares))
                lam, err = lyapunov([placa_red(red, Rc)] * 8, X0[:8], T0=1.0, n=360); u.writerows([red, Rc, b + 1, f"{lam[b]:.4f}", f"{err[b]:.4f}"] for b in range(8)); h.flush(); g.flush()
            print(red, f"{time.time() - t0:.0f} s", flush=True)


def solo(R4):
    REDES.setdefault("1", (1, "")); return rr.leer_netlist(gen_ring.build(1, R4=f"{R4:.0f}", sweep="R4"), 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("que", choices=["r4", "redes"]); ap.add_argument("--salida", default="."); ap.add_argument("--r4", default="28000,50000,100"); ap.add_argument("--n", type=int, default=100); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    if a.que == "redes": redes(a.salida, a.n); sys.exit()
    i, f, p = map(float, a.r4.split(",")); V = np.arange(i, f + 1, p); P = [solo(v) for v in V]; X0 = np.tile([-.2, -.15, .1], (len(P), 1, 1))
    lam, err = lyapunov(P, X0); t, X = rr.simular(P, X0, 1.0, dt=1e-5, guardar_desde=.8, cada=1)
    with open(os.path.join(a.salida, "caos_R4.csv"), "w", newline="") as h, open(os.path.join(a.salida, "caos_R4_maximos.csv"), "w", newline="") as g:
        w, u = csv.writer(h), csv.writer(g); w.writerow("R4_ohm lambda_por_ciclo error periodo f_Hz x_pp_V y_min_V".split()); u.writerow(["R4_ohm", "x_max_V"])
        for b, v in enumerate(V):
            x = X[:, b, 0, 0].astype(float); viva = np.isfinite(x).all() and np.ptp(x) > .05; m = maximos(t, x) if viva else np.array([]); w.writerow([f"{v:.0f}", f"{lam[b]:.5f}", f"{err[b]:.5f}", periodo(m) if viva else -1, f"{rr.frecuencia(t, x - x.mean()):.2f}" if viva else "", f"{np.ptp(x):.4f}", f"{X[:, b, 0, 1].min():.3f}"]); u.writerows([f"{v:.0f}", f"{q:.5f}"] for q in m)
