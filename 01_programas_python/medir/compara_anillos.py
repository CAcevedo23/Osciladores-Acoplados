#!/usr/bin/env python3
"""
compara_anillos.py - Tus anillos simulados en ngspice contra el metodo rapido (rossler_rapido.py).

Se corre en la carpeta de los anillos. Usa los anillo_NXX que ya tengan datos (.dat, o .csv) y simula los mismos
circuitos, con el mismo arranque y los mismos 4 s. Compara los ultimos 100 ms.

  python3 ../../../../01_programas_python/medir/compara_anillos.py
Con --todos simula tambien los anillos que aun no tienen datos de ngspice (solo el metodo rapido).
Deja comparacion_anillos.csv y comparacion_anillos.png en la carpeta actual.
"""
import argparse, csv, glob, os, re, sys, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import numpy as np
import rossler_rapido as rr


def medidas(t, X):
    N = X.shape[1]; f = np.mean([rr.frecuencia(t, X[:, i, 0]) for i in range(N)])
    if N == 1: return 0.0, 0.0, 1.0, 0.0, f
    ph = np.angle((X[..., 0] * np.exp(-2j * np.pi * f * t)[:, None]).mean(0)); A = np.sqrt(X.var(0).sum(-1).mean())
    e = [np.linalg.norm(X[:, i] - X[:, (i + 1) % N], axis=-1).mean() / A for i in range(N if N > 2 else 1)]
    d = np.angle(np.exp(1j * np.diff(ph)))
    return np.mean(e), np.max(e), abs(np.exp(1j * ph).mean()), np.degrees(np.ptp(np.r_[0, np.cumsum(d)])), f


def leer(base):
    for ext, sep in ((".dat", None), (".csv", ",")):
        if os.path.exists(base + ext):
            try: d = np.loadtxt(base + ext, skiprows=1, delimiter=sep, ndmin=2)
            except ValueError: continue                          # todavia se esta escribiendo
            if len(d) > 1000 and (d.shape[1] - 1) % 3 == 0: return d[:, 0], d[:, 1:].reshape(len(d), -1, 3)
    return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default="."); ap.add_argument("--todos", action="store_true", help="incluir los anillos sin datos de ngspice"); a = ap.parse_args(); filas = []
    tiempos = dict(l.split()[:2] for l in open("tiempos.txt") if len(l.split()) == 2) if os.path.exists("tiempos.txt") else {}
    print("  N   E/A ngspice  E/A rapido   rango de fase (grados)   segundos ngspice / rapido")
    for cir in sorted(glob.glob("anillo_N*.cir")):
        b = cir[:-4]; y = leer(b)
        if y is None and not a.todos: continue
        N = int(re.search(r"N(\d+)", b).group(1)); net = open(cir, encoding="utf-8").read()
        X0 = np.array([[float(v) for v in re.search(rf"V\(x{i}\)=(\S+) V\(y{i}\)=(\S+) V\(z{i}\)=(\S+)", net).groups()] for i in range(1, N + 1)])[None]
        t0 = time.time(); t, X = rr.simular([rr.leer_netlist(net, N)], X0, 4.0, dt=1e-5, guardar_desde=3.9, cada=1); s = time.time() - t0
        g, p = (medidas(*y) if y else (float("nan"),) * 5), medidas(t, X[:, 0].astype(float)); ng = tiempos.get(cir, "")
        filas.append([N, *(f"{v:.5f}" for par in zip(g, p) for v in par), ng, f"{s:.2f}"])
        print(f"{N:3d}   {g[0]:10.4f}  {p[0]:10.4f}   {g[3]:8.1f} / {p[3]:.1f}          {ng or '-'} / {s:.2f}" + ("   <-- distinto" if abs(g[0] - p[0]) > 0.02 else ""), flush=True)
    if not filas: raise SystemExit("No encontre anillos terminados (anillo_NXX.dat) en esta carpeta.")
    with open(os.path.join(a.salida, "comparacion_anillos.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("N EA_ngspice EA_rapido EA_peor_ngspice EA_peor_rapido R_ngspice R_rapido rango_fase_ngspice rango_fase_rapido f_ngspice f_rapido seg_ngspice seg_rapido".split()); w.writerows(filas)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    q = np.array([[float(v) for v in r[:9]] for r in filas]); fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), constrained_layout=True)
    for x, i, n in ((ax[0], 1, "E/A promedio entre vecinos"), (ax[1], 7, "Rango de fase en el anillo (grados)")):
        x.plot(q[:, 0], q[:, i], "o", ms=7, mfc="none", color="#0072B2", label="ngspice"); x.plot(q[:, 0], q[:, i + 1], "x", ms=5, color="#D55E00", label="metodo rapido"); x.set(xlabel="N (osciladores en el anillo)", ylabel=n); x.legend(frameon=False)
    fig.savefig(os.path.join(a.salida, "comparacion_anillos.png"), dpi=200)
    print(f"{len(filas)} anillos comparados -> comparacion_anillos.csv y comparacion_anillos.png")
