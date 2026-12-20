#!/usr/bin/env python3
"""
figura_condensadores.py - Figura del Monte Carlo de condensadores, desde las tablas de mc_condensadores.py.

  python3 figura_condensadores.py ../../02_montecarlo_N1_a_N6/resultados/csv/condensadores -o condensadores.png
"""
import argparse, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 7.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
EST = {"res1": ("#000000", "o-", "resistencias 1 %"), "cond1": ("#56B4E9", "s--", "condensadores 1 %"), "cond2": ("#0072B2", "^--", "condensadores 2 %"),
       "cond5": ("#E69F00", "D--", "condensadores 5 %"), "cond10": ("#D55E00", "v--", "condensadores 10 %")}


def dibuja(d):
    s, u, r, q = (pd.read_csv(os.path.join(d, f"condensadores_{n}.csv")) for n in ("sensibilidad", "N1", "redes", "quiebre"))
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 5.6)); fig.subplots_adjust(hspace=.5, wspace=.32, left=.09, right=.98, top=.95, bottom=.09)
    a = ax[0, 0]; f0 = s.f_Hz[0]
    for c, k, l in (("x", "#0072B2", "C de x"), ("y", "#E69F00", "C de y"), ("z", "#555555", "C de z")):
        z = s[s.condensador == c].sort_values("cambio_pct"); a.plot(z.cambio_pct, z.f_Hz - f0, "o-", color=k, ms=4, label=l)
    a.axhline(0, color=".7", lw=.7); a.set(xlabel="Cambio de un condensador (%)", ylabel="Cambio de frecuencia (Hz)", title="x e y mandan; z casi no"); a.legend()
    a = ax[0, 1]; b = np.linspace(1040, 1240, 81)
    for v in ("res1", "cond1", "cond5", "cond10"): k, m, l = EST[v]; a.hist(u[u.variante == v].f_Hz, b, histtype="step", lw=1.4, color=k, ls="-" if v == "res1" else "--", label=l)
    a.set(xlabel="Frecuencia de un oscilador (Hz)", ylabel="Osciladores de 500", title="C al 5 % dispersa 3,6 veces más que R al 1 %"); a.legend(loc="center right", bbox_to_anchor=(1.06, .62), handlelength=1.2)
    a = ax[1, 0]; g = r[r.N == 4].groupby(["variante", "Rc_Mohm"]).EA_peor_par.apply(lambda x: 100 * (x < .05).mean())
    for v, (k, m, l) in EST.items(): a.plot(g[v].index, g[v].values, m, color=k, ms=4, label=l)
    a.set(xscale="log", xlabel="Rc (MΩ)", ylabel="Placas de N = 4 que pasan\npor peor par (%)", ylim=(-4, 104), title="Con C al 5 % pocas placas pasan, aun en 0,5 MΩ"); a.set_xticks([.5, 1, 2, 10, 50], ["0,5", "1", "2", "10", "50"]); a.minorticks_off(); a.legend(loc="upper right")
    a = ax[1, 1]; m = q.groupby(["variante", "N"]).R_quiebre_Mohm.median()
    for v, (k, mk, l) in EST.items(): a.plot(m[v].index, m[v].values, mk, color=k, ms=4, label=l)
    a.set(yscale="log", xlabel="N", ylabel="R de quiebre, mediana (MΩ)", xticks=range(2, 7), title="El quiebre baja con la tolerancia"); a.set_yticks([1, 2, 5, 10, 20, 50], ["1", "2", "5", "10", "20", "50"]); a.minorticks_off()
    for a, l in zip(ax.ravel(), "abcd"): a.text(-.13, 1.04, l, transform=a.transAxes, fontweight="bold", fontsize=10)
    return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("tablas"); ap.add_argument("-o", default="condensadores.png"); a = ap.parse_args()
    dibuja(a.tablas).savefig(a.o, dpi=300)
