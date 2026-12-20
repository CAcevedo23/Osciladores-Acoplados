#!/usr/bin/env python3
"""
figuras_arranques.py - Figuras de carga inicial: arranques.png (arranques_por_par.csv, de compara_arranques.py) y
arranques_vs_R4.png (arranques_vs_R4.csv). Tambien rehace arranques_resumen.csv.

  python3 figuras_arranques.py ../../02_montecarlo_N1_a_N6/resultados/csv/carga_inicial --salida ../../02_montecarlo_N1_a_N6/resultados/png/carga_inicial
"""
import argparse, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
E = {"descargados": ("#0072B2", "o-", "descargados (0 V)"), "cargados_n1": ("#E69F00", "s--", "cargados nº 1 (0,05 a 0,15 V)"), "cargados_azar": ("#AA2F7A", "^:", "cargados al azar (±0,3 V)")}


def resumen(p):
    d = pd.read_csv(p); g = d.groupby(["Rc_Mohm", "N", "arranque", "placa"]).agg(m=("EA", "mean"), p=("EA", "max"), r=("picos_al_reves", "max")).reset_index(); g["pasan_promedio"], g["pasan_peor_par"] = g.m < .05, g.p < .05
    return g.groupby(["Rc_Mohm", "N", "arranque"]).agg(placas=("placa", "size"), pasan_promedio=("pasan_promedio", "sum"), pasan_peor_par=("pasan_peor_par", "sum"), con_picos_al_reves_u_onda=("r", "sum"), EA_peor_par_mediana=("p", "median")).round(4).reset_index()


def rejilla(filas, alto):
    fig, ax = plt.subplots(filas, 5, figsize=(7.2, alto), sharex=True, sharey=True); fig.subplots_adjust(left=.1, right=.99, top=1 - .62 / alto, bottom=.5 / alto, hspace=.2, wspace=.12)
    for a, N in zip(ax[0], range(2, 7)): a.set_title(f"N = {N}")
    return fig, ax


def cierra(fig, ax, x, f): fig.supxlabel(x, fontsize=9, y=.005); fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="upper center", ncol=3); fig.savefig(f, dpi=300); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("tablas"); ap.add_argument("--salida", default="."); a = ap.parse_args()
    R = resumen(os.path.join(a.tablas, "arranques_por_par.csv")); R.to_csv(os.path.join(a.tablas, "arranques_resumen.csv"), index=False); fig, ax = rejilla(2, 3.9)
    for j, N in enumerate(range(2, 7)):
        for i, c in enumerate(("pasan_promedio", "con_picos_al_reves_u_onda")):
            for m, (k, s, l) in E.items(): q = R[(R.N == N) & (R.arranque == m)]; ax[i, j].plot(q.Rc_Mohm, 100 * q[c] / q.placas, s, color=k, ms=4, lw=1.3, label=l)
            ax[i, j].set(xscale="log", ylim=(-5, 103)); ax[i, j].set_xticks([2, 5, 10, 20, 50], ["2", "5", "10", "20", "50"]); ax[i, j].minorticks_off()
    ax[0, 0].set_ylabel("Placas que pasan\npor promedio (%)"); ax[1, 0].set_ylabel("Placas con picos al\nrevés u onda (%)"); cierra(fig, ax, "Rc (MΩ)", os.path.join(a.salida, "arranques.png"))
    d = pd.read_csv(os.path.join(a.tablas, "arranques_vs_R4.csv")); d["pasa"] = d.EA_promedio < .05; R = 100 * d.groupby(["Rc_Mohm", "N", "arranque", "R4_kohm"]).pasa.mean(); fig, ax = rejilla(3, 5.1)
    for j, N in enumerate(range(2, 7)):
        for i, Rc in enumerate((2, 10, 50)):
            ax[i, j].axvspan(45.4, 53, color="#E8F0E4", zorder=0); ax[i, j].set(xlim=(33, 53), ylim=(-6, 107))
            for m, (k, s, l) in E.items(): q = R[Rc, N, m]; ax[i, j].plot(q.index, q.values, s, color=k, ms=4, lw=1.3, label=l)
            if j == 0: ax[i, 0].set_ylabel(f"Rc = {Rc} MΩ\nsincronizadas (%)")
    cierra(fig, ax, "R4 (kΩ). Fondo verde: todos los picos son iguales (período 1)", os.path.join(a.salida, "arranques_vs_R4.png"))
