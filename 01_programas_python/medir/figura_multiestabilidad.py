#!/usr/bin/env python3
"""
figura_multiestabilidad.py - Estados finales por placa (placas.csv de multiestabilidad.py), para cada N y Rc.

  python3 figura_multiestabilidad.py ../../02_montecarlo_N1_a_N6/resultados/csv/multiestabilidad/placas.csv -o multiestabilidad.png
"""
import argparse
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd


def dibuja(tabla):
    b = pd.read_csv(tabla); RC = sorted(b.Rc_Mohm.unique(), reverse=True); r = np.random.default_rng(0)
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
    fig, ax = plt.subplots(1, len(RC), figsize=(7.2, 3.3), sharey=True, squeeze=False); ax = ax[0]; fig.subplots_adjust(left=.075, right=.99, top=.8, bottom=.15, wspace=.08)
    for x, Rc in zip(ax, RC):
        q = b[b.Rc_Mohm == Rc]
        for v, dx, c, m, l in (("resistencias", -.17, "#0072B2", "o", "placa con resistencias al 1 %"), ("ambos_ajustado", .17, "#D55E00", "^", "placa con resistencias y opamps")):
            for N in range(2, 7):
                y = q[(q.N == N) & (q.variante == v)].estados.to_numpy(); u = N + dx + r.uniform(-.1, .1, len(y)); ok = y > 0
                x.plot(u[ok], y[ok], m, ms=3.2, color=c, alpha=.55, mew=0, label=l if N == 2 else None); x.plot(u[~ok], np.full((~ok).sum(), .6), m, ms=4, mfc="w", mec=c)
                x.plot([N + dx - .13, N + dx + .13], [max(np.median(y), .6)] * 2, "-", color=c, lw=2)
        i = q[q.variante == "ideal"].sort_values("N"); x.plot(i.N, i.estados, "D", ms=5, mfc="none", mec="k", mew=1, label="componentes ideales", zorder=5)
        x.set(yscale="log", ylim=(.5, 100), xlabel="N (osciladores)", xticks=range(2, 7), title=f"Rc = {Rc} MΩ"); x.minorticks_off()
    ax[0].set_ylabel("Estados finales por placa"); ax[0].set_yticks([.6, 1, 2, 5, 10, 20, 50], ["0", "1", "2", "5", "10", "20", "50"])
    fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=3); return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("tabla"); ap.add_argument("-o", default="multiestabilidad.png"); a = ap.parse_args()
    dibuja(a.tabla).savefig(a.o, dpi=300)
