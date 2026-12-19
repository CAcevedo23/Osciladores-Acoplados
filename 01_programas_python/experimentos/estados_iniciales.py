#!/usr/bin/env python3
"""
estados_iniciales.py - Que estado final resulta segun la carga inicial de los condensadores, N = 1 a 6.

R4 = 43k (periodo 2), resistencias ideales: todo lo que se ve viene de la carga inicial. Seis tablas:
  mapa_N1.csv       un oscilador: en que punto de su ciclo doble (0 a 720 grados) queda segun x0 e y0, o si se traba
  censo.csv         N = 2 a 6: patron final de 1000 arranques al azar (+-0,3 V en cada condensador) por cada Rc
  prediccion.csv    por par conectado: diferencia de reloj al partir (de N = 1) y si termino con los picos al reves
  dispersion.csv    base (0 o 0,1 V) +- delta: en cuantos arranques quedan todos juntos
  parecido_cargas.csv  dos osciladores sueltos con cargas que difieren en +-delta: % que queda con los picos al reves
  condensadores.csv    cambiar la carga de un solo condensador: % de veces que el oscilador cambia de pico

Patron: que osciladores hacen el pico alto cuando los demas hacen el bajo. Con N = 3, 4 y 6 se juntan los que son iguales
por simetria. "onda" = la fase da una vuelta completa alrededor del anillo.
"""
import argparse, csv, itertools, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from multiprocessing import Pool
import numpy as np
import gen_ring
import rossler_rapido as rr
import compara_arranques as ca

T = {2: 2.0, 5: 2.0, 10: 3.0, 20: 4.0, 50: 6.0}
ORDEN = {3: [0, 1, 2], 4: [0, 1, 3, 2], 6: [0, 1, 2, 3, 4, 5]}                # recorrido del anillo
VUELTA = {**ORDEN, 5: [0, 1, 3, 2]}                                             # en N = 5 la onda recorre el lazo de cuatro


def ideal(N, Rc):
    return rr.leer_netlist(gen_ring.build(N, Rc=f"{Rc}Meg", topology=ca.TOP.get(N, "ring"), sweep="Rc" if N > 1 else "R4"), N)


def fases(t, X, f):
    """X: (M, B, N, 3) -> reloj del ciclo doble y fase del ciclo simple (B, N), en radianes."""
    x = X[..., 0].astype(float); x = x - x.mean(0); n = int(round(np.floor((t[-1] - t[0]) * f / 2) * 2 / f / (t[1] - t[0]))); w = np.hanning(n)[:, None, None]
    e = lambda g: np.angle((x[:n] * w * np.exp(-2j * np.pi * g * t[:n])[:, None, None]).sum(0))
    return e(f / 2), e(f)


envuelve = lambda a: np.angle(np.exp(1j * a))


def patron(N, reves):
    """reves: tupla de 0/1 respecto del oscilador 1 -> nombre canonico."""
    def lado(v): return min((sum(v), v), (N - sum(v), tuple(1 - q for q in v)))[1]
    v = tuple(reves)
    if N in ORDEN:
        o = ORDEN[N]; a = [v[q] for q in o]; c = []
        for s in range(N):
            r = a[s:] + a[:s]; c += [lado(tuple(r)), lado(tuple(r[::-1]))]
        v = max(c, key=lambda u: (-sum(u), u)); return "juntos" if not sum(v) else "".join(map(str, v))
    v = lado(v); return "juntos" if not sum(v) else "al_reves_" + "_".join(str(i + 1) for i, q in enumerate(v) if q)


def corre(N, Rc, X0, placas=None, Tt=None):
    B = len(X0); P = placas or [ideal(N, Rc)] * B; T_ = Tt or T[Rc]
    t, X = rr.simular(P, X0, T_, dt=1e-5, guardar_desde=T_ - 0.12, cada=4)
    vivo = np.isfinite(X).all((0, 3)) & (np.abs(X[..., 1]).max(0) < 5)
    X = np.where(vivo[None, :, :, None], X, 0); salida = []
    f = np.array([np.mean([rr.frecuencia(t, X[:, b, i, 0] - X[:, b, i, 0].mean()) for i in range(N) if vivo[b, i]] or [np.nan]) for b in range(B)])
    E = rr.error_pares(X, ca.PARES[N]).max(1) if N > 1 else np.zeros(B)
    for b in range(B):
        if not vivo[b].all(): salida.append((f"trabados_{N - vivo[b].sum()}", 0, np.nan, np.zeros(N))); continue
        d, s = fases(t, X[:, [b]], f[b]); d, s = d[0], s[0]
        onda = int(round(envuelve(np.diff(s[VUELTA[N] + [VUELTA[N][0]]])).sum() / 2 / np.pi)) if N in VUELTA else 0
        if N in ORDEN:                                         # se recorre el anillo vecino a vecino, para que un atraso no se confunda con un cambio de pico
            o = ORDEN[N]; r = np.zeros(N, int)
            for a, c in zip(o[:-1], o[1:]): r[c] = r[a] ^ int(abs(envuelve(d[c] - d[a])) > np.pi / 2)
        else: r = (np.abs(envuelve(d - d[0])) > np.pi / 2).astype(int)
        salida.append((("onda" if onda else patron(N, r)), onda, E[b], d))
    return salida


def censo(a):
    N, Rc, sem, B = a; X0 = np.random.default_rng([N, sem]).uniform(-0.3, 0.3, (B, N, 3)); r = corre(N, Rc, X0)
    solo = reloj(X0.reshape(-1, 3)).reshape(B, N); c, p = [], []
    for b in range(B):
        c.append([N, Rc, sem * B + b, r[b][0], f"{r[b][2]:.4f}"])
        if not r[b][0].startswith("trab"):
            for i, j in ca.PARES[N]:
                p.append([N, Rc, sem * B + b, f"{i}-{j}", f"{abs(np.degrees(2 * envuelve(solo[b, i - 1] - solo[b, j - 1]))):.1f}", int(abs(envuelve(r[b][3][i - 1] - r[b][3][j - 1])) > np.pi / 2), r[b][0]])
    return c, p


def reloj(X0, Tt=0.5):
    """Un oscilador solo: reloj del ciclo doble (radianes, 2 pi = 720 grados) en un instante comun; nan si se traba."""
    X0 = np.asarray(X0, float).reshape(-1, 1, 3); t, X = rr.simular([ideal(1, 50)] * len(X0), X0, Tt, dt=1e-5, guardar_desde=Tt - 0.1, cada=4)
    ok = np.isfinite(X).all((0, 2, 3)) & (np.abs(X[..., 1]).max((0, 2)) < 5); X = np.where(ok[None, :, None, None], X, 0)
    return np.where(ok, fases(t, X, F1)[0][:, 0], np.nan)


def frecuencia_ideal():
    t, X = rr.simular([ideal(1, 50)], np.full((1, 1, 3), 0.1), 3.0, dt=1e-5, guardar_desde=1.0, cada=2); return rr.frecuencia(t, X[:, 0, 0, 0] - X[:, 0, 0, 0].mean())


F1 = frecuencia_ideal()


def disp(a):
    N, Rc, base, dl, B = a; X0 = base + np.random.default_rng([N, int(dl * 1e7)]).uniform(-dl, dl, (B, N, 3)); r = [q[0] for q in corre(N, Rc, X0)]
    return [N, Rc, base, dl, B, sum(q == "juntos" for q in r), sum(q == "onda" for q in r), sum(q.startswith("trab") for q in r)]


def parecido(a):
    base, d, n = a; r = np.random.default_rng([5, int(d * 1e6), base == "azar"]); c0 = r.uniform(-0.3, 0.3, (n, 3)) if base == "azar" else np.zeros((n, 3))
    u, v = (reloj(c0 + r.uniform(-d, d, (n, 3))) for _ in range(2)); return [base, d, n, round(100 * np.mean(np.abs(envuelve(u - v)) > np.pi / 2), 1)]


def un_condensador(q, n=4000):
    r = np.random.default_rng([6, q]); c0 = r.uniform(-0.3, 0.3, (n, 3)); c1 = c0.copy(); c1[:, q] = r.uniform(-0.3, 0.3, n)
    return ["xyz"[q], n, round(100 * np.mean(np.abs(envuelve(reloj(c1) - reloj(c0))) > np.pi / 2), 1)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--nucleos", type=int, default=2); a = ap.parse_args()
    def escribe(n, cab, filas):
        with open(os.path.join(a.salida, n), "w", newline="") as f: w = csv.writer(f); w.writerow(cab.split()); w.writerows(filas)
    with Pool(a.nucleos) as p:
        xs, ys = np.linspace(-1, 1, 201), np.linspace(-3, 3, 301); gx, gy = np.meshgrid(xs, ys); q = np.stack([gx, gy, 0 * gx], -1).reshape(-1, 3)
        r = np.concatenate(p.map(reloj, np.array_split(q, 60)))
        escribe("mapa_N1.csv", "x0_V y0_V reloj_grados_de_720", [[f"{u[0]:.3f}", f"{u[1]:.3f}", "trabado" if np.isnan(v) else f"{np.degrees(v) * 2 % 720:.1f}"] for u, v in zip(q, r)]); print("mapa", flush=True)
        R = p.map(censo, [(N, Rc, s, 100) for Rc in (50, 20, 10, 5, 2) for N in (6, 5, 4, 3, 2) for s in range(10)], chunksize=1)
        escribe("censo.csv", "N Rc_Mohm arranque patron EA_peor_par", [x for c, _ in R for x in c]); escribe("prediccion.csv", "N Rc_Mohm arranque par diferencia_reloj_grados al_reves patron", [x for _, c in R for x in c]); print("censo", flush=True)
        escribe("dispersion.csv", "N Rc_Mohm base_V delta_V arranques juntos onda trabados", p.map(disp, [(N, 50, b, d, 200) for b in (0.1, 0.0) for d in (1e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2, 5e-2, 7e-2, 0.1, 0.2, 0.3) for N in range(2, 7)], chunksize=1)); print("dispersion", flush=True)
        escribe("parecido_cargas.csv", "base delta_V pares al_reves_pct", p.map(parecido, [(b, d, 3000) for b in ("azar", "cero") for d in (1e-3, 3e-3, 1e-2, 3e-2, 5e-2, 0.1, 0.2, 0.3)]))
        escribe("condensadores.csv", "condensador arranques cambia_de_pico_pct", p.map(un_condensador, range(3)))
