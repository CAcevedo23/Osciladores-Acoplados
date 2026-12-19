#!/usr/bin/env python3
"""
nube_vs_pc.py - Un mismo circuito simulado en dos computadores y con dos metodos: E/A y tiempo por anillo.

Lee las tablas comparacion_anillos.csv que deja compara_anillos.py: una hecha con los datos de ngspice del PC y otra con los
de la nube. El metodo rapido se toma de la tabla del PC (--todos para que tenga todos los N).

  python3 nube_vs_pc.py --pc pc_vs_rapido.csv --nube nube_vs_rapido.csv -o nube_vs_pc.png
"""
import argparse, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def lee(p):
    with open(p, encoding="utf-8") as f: return {k: np.array([float(r[k] or "nan") for r in F]) for F in [list(csv.DictReader(f))] for k in F[0]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pc", required=True); ap.add_argument("--nube", required=True); ap.add_argument("-o", default="nube_vs_pc.png"); a = ap.parse_args()
    p, n = lee(a.pc), lee(a.nube)
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3), constrained_layout=True); AZ, NA, GR = "#0072B2", "#D55E00", "#444444"
    for x, kg, kr in ((ax[0], "EA_ngspice", "EA_rapido"), (ax[1], "seg_ngspice", "seg_rapido")):
        x.plot(p["N"], p[kg], "o", ms=6.5, mfc="none", color=AZ, label="ngspice, PC"); x.plot(n["N"], n[kg], "s", ms=3.5, color=GR, label="ngspice, nube")
        x.plot(p["N"], p[kr], "x", ms=4.5, color=NA, label="método rápido, nube"); x.set_xlabel("N (osciladores en el anillo)")
    ax[0].set(ylabel="E/A promedio entre vecinos", ylim=(-0.02, 0.72), title="El resultado coincide"); ax[0].legend(loc="lower right")
    ax[1].set(ylabel="Segundos por anillo", yscale="log", ylim=(0.01, 2e4), title="El tiempo no"); ax[1].set_yticks([0.1, 1, 10, 100, 1000], ["0,1", "1", "10", "100", "1000"])
    ax[0].set_yticks([0, 0.2, 0.4, 0.6], ["0", "0,2", "0,4", "0,6"]); fig.savefig(a.o, dpi=300)
    q = p["EA_ngspice"] - p["EA_rapido"]; i = np.abs(q) > 0.02; b = np.isfinite(q) & ~i
    print("PC contra rapido:", b.sum(), "anillos iguales, diferencia maxima de E/A", round(np.abs(q[b]).max(), 4), "; distintos: N =", p["N"][i].astype(int).tolist())
    m = [(int(N), round(float(n["EA_ngspice"][k] - p["EA_ngspice"][p["N"] == N][0]), 6)) for k, N in enumerate(n["N"])]; print("nube menos PC, los dos con ngspice (N, E/A):", m)
    v = np.isfinite(p["seg_ngspice"]); print("segundos sumados, mismos N: ngspice en el PC", p["seg_ngspice"][v].sum(), "; rapido", round(p["seg_rapido"][v].sum(), 2))
