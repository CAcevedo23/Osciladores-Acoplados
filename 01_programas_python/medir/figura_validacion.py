#!/usr/bin/env python3
"""
figura_validacion.py - Resume validacion.csv (valida_rapido.py): que tan parecido es el metodo rapido a ngspice.

  python3 figura_validacion.py ../../05_limite_ngspice_anillos/resultados/csv/validacion/validacion.csv -o validacion.png

Un caso "coincide" si el E/A de todos sus pares conectados difiere en menos de 0,02. "Sueltos": ngspice muestra mas de 1 Hz de
diferencia entre osciladores conectados en la ventana medida, o sea, no comparten frecuencia.
"""
import argparse
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd

TOL, SUELTO = 0.02, 1.0


def carga(p):
    d = pd.read_csv(p); v = lambda s: np.array([float(u) for u in str(s).split(";")]) if isinstance(s, str) or s == s else np.zeros(0)
    d["A"], d["B"] = [list(map(v, d[c])) for c in ("EA_ng", "EA_ra")]
    d["dif"] = [np.abs(a - b).max() if len(a) else 0.0 for a, b in zip(d.A, d.B)]; d["dprom"] = [abs(a.mean() - b.mean()) if len(a) else 0.0 for a, b in zip(d.A, d.B)]
    d["suelto"] = d.deriva_ng > SUELTO; d["coincide"] = d.dif < TOL; return d


def resumen(d):
    g = d.groupby("N"); r = pd.DataFrame({"casos": g.size(), "coinciden": g.coincide.sum(), "dif_mediana": g.dif.median().round(5), "dif_p90": g.dif.quantile(.9).round(4), "dif_max": g.dif.max().round(4), "sueltos": g.suelto.sum()})
    c = d[~d.suelto].groupby("N"); r["enganchados"] = c.size(); r["enganchados_coinciden"] = c.coincide.sum(); e = d.assign(df=100 * (d.f_ra / d.f_ng - 1), da=100 * (d.amp_ra / d.amp_ng - 1)).groupby("N")
    r["f_rapido_menos_ngspice_pct"] = e.df.mean().round(3); r["amp_rapido_menos_ngspice_pct"] = e.da.mean().round(3); r["seg_ngspice"] = g.seg_ng.mean().round(2); r["seg_rapido"] = g.seg_ra.mean().round(4); return r.fillna(0).reset_index()


def dibuja(d):
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.5), gridspec_kw=dict(width_ratios=[1, 1.35]), constrained_layout=True); AZ, NA = "#0072B2", "#D55E00"; q = d[d.N > 1]
    for s, c, m, l in ((False, AZ, "o", "misma frecuencia"), (True, NA, "^", "sueltos")):
        z = q[q.suelto == s]
        if not len(z): continue
        ax[0].plot(np.concatenate(list(z.A)), np.concatenate(list(z.B)), m, ms=3, alpha=.5, mew=0, color=c, label=l)
        ax[1].plot(z.N + np.random.default_rng(int(s)).uniform(-.25, .25, len(z)), np.maximum(z.dif, 1e-5), m, ms=3.5, alpha=.6, mew=0, color=c, label=l)
    M = 1.05 * max(np.concatenate(list(q.A)).max(), np.concatenate(list(q.B)).max()); ax[0].plot([0, M], [0, M], "-", color=".5", lw=.8, zorder=0)
    ax[0].set(xlabel="E/A de cada par, ngspice", ylabel="E/A de cada par, método rápido", xlim=(-.03, M), ylim=(-.03, M), title="Cada punto es un par conectado"); ax[0].legend(loc="upper left", handletextpad=.2)
    ax[1].axhline(TOL, color=".5", lw=.8, ls="--"); ax[1].text(10.45, TOL * 1.12, "0,02", ha="right", fontsize=8, color="#555555")
    ax[1].set(yscale="log", xlabel="N (osciladores)", ylabel="Mayor diferencia de E/A del caso", xticks=range(2, int(d.N.max()) + 1), xlim=(1.5, 10.5), title="Cada punto es una simulación"); ax[1].set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1], ["0,0001", "0,001", "0,01", "0,1", "1"]); ax[1].minorticks_off(); return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("tabla"); ap.add_argument("-o", default="validacion.png"); ap.add_argument("--resumen"); a = ap.parse_args()
    d = carga(a.tabla); r = resumen(d); print(r.to_string(index=False)); dibuja(d).savefig(a.o, dpi=300)
    if a.resumen: r.to_csv(a.resumen, index=False)
