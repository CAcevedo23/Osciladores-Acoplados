#!/usr/bin/env python3
"""
compara_RO.py - Pone los CSV medidos en el osciloscopio encima de la simulacion.

Formato esperado (el de los CSV del osciloscopio que ya se usaban): columnas Source, CH1, CH2 y una segunda fila con las
unidades. Tambien sirve cualquier CSV cuyas tres primeras columnas sean tiempo (s), canal 1 (V) y canal 2 (V).

  --modo xy    CH1 = x, CH2 = y del mismo oscilador: senales y diagrama de fase contra un oscilador simulado
  --modo par   CH1 y CH2 = la misma variable de dos osciladores: cuanto se separan (E/A) medido y simulado

  python3 compara_RO.py ../../07_datos_RO/resultados/csv/Prueba1.CSV --modo xy --R4 43000 -o ../../07_datos_RO/resultados/png/Prueba1.png
  python3 compara_RO.py par12.CSV --modo par --N 3 --par 1 2 --variable x --Rc 300k --R4 43k,41k,40k -o par12.png
"""
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import gen_ring
import rossler_rapido as rr
import compara_arranques as ca


def leer_osciloscopio(f):
    d = []
    for l in open(f, encoding="latin1"):
        try: d.append([float(v) for v in l.replace(";", ",").split(",")[:3]])
        except ValueError: pass                                  # encabezado, unidades o lineas vacias
    d = np.array([r for r in d if len(r) == 3])
    if len(d) < 100: raise SystemExit(f"{f}: no encuentro tres columnas de numeros (tiempo, CH1, CH2)")
    t = np.linspace(0, d[-1, 0] - d[0, 0], len(d))               # el osciloscopio guarda el tiempo con pocos digitos
    return t, d[:, 1], d[:, 2]


def frec(t, s):
    """Cruces por la media con histeresis, para que el ruido no cuente de mas."""
    s = s - s.mean(); h = 0.3 * s.std(); arr, c = s[0] > 0, []
    for k in range(1, len(s)):
        if arr and s[k] < -h: arr = False
        elif not arr and s[k] > h: arr = True; c.append(t[k])
    return (len(c) - 1) / (c[-1] - c[0]) if len(c) > 2 else np.nan


def ea(a, b):
    return np.mean(np.abs(a - b)) / np.sqrt((a.var() + b.var()) / 2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("--modo", choices=["xy", "par"], default="xy"); ap.add_argument("--N", type=int, default=None)
    ap.add_argument("--par", type=int, nargs=2, default=[1, 2]); ap.add_argument("--variable", choices="xyz", default="x")
    ap.add_argument("--R4", default="43k"); ap.add_argument("--Rc", default="2Meg"); ap.add_argument("-o", default="comparacion.png")
    a = ap.parse_args(); N = a.N or (1 if a.modo == "xy" else 2)
    t, c1, c2 = leer_osciloscopio(a.csv)
    q = rr.leer_netlist(gen_ring.build(N, R4=a.R4, Rc=a.Rc, topology=ca.TOP.get(N, "ring"), sweep="Rc" if N > 1 else "R4"), N) if len(set(gen_ring.fmt_list(a.Rc, N, "Rc"))) == 1 else None
    dur = min(t[-1], 0.2); ts, X = rr.simular([q], np.full((1, N, 3), 0.1), 1.0 + dur, dt=5e-6, guardar_desde=1.0, cada=1); ts = ts - ts[0]; X = X[:, 0]
    v = "xyz".index(a.variable); s1, s2 = (X[:, 0, 0], X[:, 0, 1]) if a.modo == "xy" else (X[:, a.par[0] - 1, v], X[:, a.par[1] - 1, v])
    fm, fs = frec(t, c1), frec(ts, s1)
    # se alinea la simulacion con la medicion: mejor calce de CH1 en los primeros 4 ciclos
    T = 1 / fs; g = np.arange(0, min(4 * T, t[-1] * 0.5), 2e-5); m = np.interp(g, t, c1); m = (m - m.mean()) / m.std()
    des = np.arange(0, 2 * T, 5e-6); r = [np.mean(m * np.interp(g + d, ts, s1 - s1.mean())) for d in des]; d0 = des[int(np.argmax(r))]
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8), gridspec_kw=dict(width_ratios=[2.2, 1, 1]), constrained_layout=True); k = t < min(6 * T, t[-1])
    ks = (ts - d0 >= 0) & (ts - d0 < t[k][-1])
    ax[0].plot(t[k] * 1e3, c1[k], color="#0072B2", lw=1.6, label="medido CH1"); ax[0].plot((ts[ks] - d0) * 1e3, s1[ks], "k--", lw=1, label="simulado")
    ax[0].set(xlabel="tiempo (ms)", ylabel="voltaje (V)", title=f"medido {fm:.1f} Hz, simulado {fs:.1f} Hz"); ax[0].legend(frameon=False, loc="upper right")
    for b, p, q_, c, n in ((ax[1], c1, c2, "#0072B2", "medido"), (ax[2], s1, s2, "k", "simulado")):
        b.plot(p[:200000], q_[:200000], color=c, lw=0.4)
        nom = ("x (V)", "y (V)") if a.modo == "xy" else tuple(f"{a.variable}{i} (V)" for i in a.par)
        b.set(xlabel=nom[0], ylabel=nom[1], title=n + (f": separacion {ea(p, q_):.3f}" if a.modo == "par" else ""))
    fig.savefig(a.o, dpi=200)
    print(f"frecuencia medida {fm:.2f} Hz, simulada {fs:.2f} Hz; amplitud CH1 (pico a pico) medida {np.ptp(c1):.3f} V, simulada {np.ptp(s1):.3f} V")
    if a.modo == "par": print(f"separacion E/A de una variable: medida {ea(c1, c2):.4f}, simulada {ea(s1, s2):.4f}")
