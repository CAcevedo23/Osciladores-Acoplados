#!/usr/bin/env python3
"""
multiestabilidad.py - Cuantos estados finales distintos tiene una misma placa, segun la carga inicial.

Cada placa (componentes fijos) se parte muchas veces con cargas al azar (+-0,3 V en cada condensador). Dos finales son el
mismo estado si la distancia E/A entre todos los pares de osciladores difiere en menos de 0,02 y la fase da las mismas
vueltas al anillo. Si la placa no engancha en frecuencia el final cuenta como "sueltos", no como estado.

Variantes: "ideal", "resistencias" (1 %, R4 ajustado) y "ambos_ajustado" (resistencias y offset de opamps, R4 ajustado).

  arranques.csv  un renglon por arranque: estado, E/A de los pares conectados y diferencia de frecuencia
  placas.csv     un renglon por placa y Rc: estados encontrados, % del mas frecuente, % en que todos quedan juntos y % sueltos
"""
import argparse, csv, itertools, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from multiprocessing import Pool
import numpy as np
import rossler_rapido as rr
import compara_arranques as ca
import estados_iniciales as ei
import mc_opamps as mo

T = {50: 8.0, 20: 5.0, 10: 4.0, 5: 3.0}
TOL, SUELTO = 0.02, 0.2


def agrupa(F, w):
    """F: (B, pares), w: vueltas -> numero de estado por arranque (grupos por cercania, con tolerancia TOL)."""
    g = -np.ones(len(F), int); n = 0
    for b in range(len(F)):
        if g[b] >= 0: continue
        pila = [b]; g[b] = n
        while pila:
            c = pila.pop(); q = np.nonzero((g < 0) & (w == w[c]) & (np.abs(F - F[c]).max(1) < TOL))[0]; g[q] = n; pila += list(q)
        n += 1
    return g


def placa(a):
    N, var, k, Rc, B, factor = a
    if var == "ideal": P = ei.ideal(N, Rc)
    else:
        r = mo.red(N, k, var)
        if r is None: return [], None
        p, K, v = r; P = mo.arma(p, K * 50 / Rc, v)
    X0 = np.random.default_rng([77, N, k]).uniform(-0.3, 0.3, (B, N, 3)); T_ = T[Rc] * factor
    t, X = rr.simular([P] * B, X0, T_, dt=1e-5, guardar_desde=T_ - 0.4, cada=4)
    vivo = np.isfinite(X).all((0, 2, 3)) & (np.abs(X[..., 1]).max((0, 2)) < 5); X = np.where(vivo[None, :, None, None], X, 0).astype(float)
    f = np.array([[rr.frecuencia(t, X[:, b, i, 0] - X[:, b, i, 0].mean()) for i in range(N)] if vivo[b] else [np.nan] * N for b in range(B)]); df = np.ptp(f, axis=1)
    todos = list(itertools.combinations(range(1, N + 1), 2)); F = rr.error_pares(X, todos); C = rr.error_pares(X, ca.PARES[N]); S = rr.error_pares(X - X.mean(0), todos)
    w = np.zeros(B, int); junto = np.zeros(B, bool)
    for b in np.nonzero(vivo)[0]:
        d, s = (q[0] for q in ei.fases(t, X[:, [b]], f[b].mean()))
        if N in ei.VUELTA: w[b] = int(round(ei.envuelve(np.diff(s[ei.VUELTA[N] + [ei.VUELTA[N][0]]])).sum() / 2 / np.pi))
        junto[b] = w[b] == 0 and S[b].max() < 0.2                              # sin picos al reves: el mas alejado sigue cerca
    ok = vivo & (df < SUELTO); g = np.full(B, -1); g[ok] = agrupa(F[ok], w[ok])
    filas = [[N, var, k, Rc, b, int(g[b]) if ok[b] else ("suelto" if vivo[b] else "trabado"), int(w[b]), int(junto[b]), f"{C[b].mean():.4f}", f"{S[b].max():.4f}", f"{df[b]:.3f}"] for b in range(B)]
    n = np.bincount(g[ok]) if ok.any() else np.zeros(1, int)
    return filas, [N, var, k, Rc, B, int((n > 0).sum()), f"{100 * n.max() / B:.1f}", f"{100 * np.mean(junto & ok):.1f}", f"{100 * np.mean(~ok & vivo):.1f}", f"{100 * np.mean(~vivo):.1f}"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default=".")
    ap.add_argument("--nucleos", type=int, default=2); ap.add_argument("--placas", type=int, default=15); ap.add_argument("--arranques", type=int, default=100); ap.add_argument("--N", type=int, nargs="+", default=[6, 5, 4, 3, 2]); ap.add_argument("--Rc", type=int, nargs="+", default=[50, 20, 10], choices=list(T), help="en Mohm"); a = ap.parse_args()
    L = [(N, v, k, Rc, a.arranques * (4 if v == "ideal" else 1), 1) for Rc in a.Rc for N in a.N for v in ("ideal", "resistencias", "ambos_ajustado") for k in (range(1, 2) if v == "ideal" else range(1, a.placas + 1))]
    with Pool(a.nucleos) as p, open(os.path.join(a.salida, "arranques.csv"), "w", newline="") as f1, open(os.path.join(a.salida, "placas.csv"), "w", newline="") as f2:
        w1, w2 = csv.writer(f1), csv.writer(f2); w1.writerow("N variante placa Rc_Mohm arranque estado vueltas juntos EA_promedio EA_mayor_sin_nivel df_Hz".split())
        w2.writerow("N variante placa Rc_Mohm arranques estados pct_mas_frecuente pct_juntos pct_sueltos pct_trabados".split())
        for q, (x, y) in enumerate(p.imap(placa, L)):
            w1.writerows(x); f1.flush()
            if y: w2.writerow(y); f2.flush()
            print(q + 1, "de", len(L), y, flush=True)
