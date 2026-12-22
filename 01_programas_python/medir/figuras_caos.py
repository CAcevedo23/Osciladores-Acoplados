#!/usr/bin/env python3
"""
figuras_caos.py - Figuras de caos.py.
  caos_cuando.png  maximos de x y exponente de Lyapunov contra R4 (un oscilador)
  caos_redes.png   que redes se sincronizan en caos segun Rc, y tres ejemplos
  python3 figuras_caos.py --csv ../../03_exponente_lyapunov/resultados/csv --salida figuras
"""
import argparse, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
import numpy as np
import pandas as pd
import caos, total_vs_desfasado as td, pares_monte_carlo as pm, rossler_rapido as rr
from redes import REDES

RED = {"2": "N = 2", "3": "N = 3", "4": "N = 4", "5": "N = 5", "6u": "N = 6, un sentido", "6b": "N = 6, ambos"}
ROJO, AZUL = "#C2410C", "#0B4F8A"
RES = lambda v: f"{v:g}".replace(".", ",")


def tramos(d, umbral=.02):
    c = ((d.lambda_por_ciclo > umbral) & (d.lambda_por_ciclo > 3 * d.error)).values; v = d.R4_ohm.values / 1e3; p = v[1] - v[0]; out = []
    for x, k in zip(v, c):
        if k and out and abs(out[-1][1] - (x - p / 2)) < 1e-6: out[-1][1] = x + p / 2
        elif k: out.append([x - p / 2, x + p / 2])
    return out


def cuando(c, salida):
    plt, coma = td.estilo(); d = pd.read_csv(c + "/caos_R4.csv"); m = pd.read_csv(c + "/caos_R4_maximos.csv"); g = pd.read_csv(c + "/caos_R4_maximos_ngspice.csv")
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 5.2), sharex=True, height_ratios=[2, 1]); fig.subplots_adjust(left=.09, right=.985, top=.87, bottom=.1, hspace=.1)
    for q in (a, b): [q.axvspan(i, j, color="#FBE3D6", lw=0, zorder=0) for i, j in tramos(d)]
    a.scatter(m.R4_ohm / 1e3, m.x_max_V, s=.7, color="black", lw=0, rasterized=True, label="método rápido"); a.scatter(g.R4_ohm / 1e3, g.x_max_V, s=5, color=ROJO, lw=0, alpha=.7, label="ngspice", zorder=3)
    a.set_ylabel("Altura de cada pico de x (V)"); L = a.legend(loc="lower right", markerscale=2.2, fontsize=8); L.legend_handles[0].set_sizes([14])
    for x, t in ((35.45, "caos"), (37.5, "4 picos"), (42, "2 picos"), (47.7, "1 pico")): a.text(x, 1.015, t, transform=a.get_xaxis_transform(), ha="center", va="bottom", fontsize=8, color=ROJO if t == "caos" else "#444444", fontweight="bold" if t == "caos" else "normal")
    a.text(30.9, 1.015, "caos con ventanas periódicas", transform=a.get_xaxis_transform(), ha="center", va="bottom", fontsize=8, color=ROJO)
    b.axhline(0, color="black", lw=.8); b.plot(d.R4_ohm / 1e3, d.lambda_por_ciclo, color=AZUL, lw=1.2); b.set(xlabel="R4 (kΩ)", ylabel="Lyapunov (por ciclo)", xlim=(28, 50)); a.yaxis.set_major_formatter(coma); b.yaxis.set_major_formatter(coma); b.xaxis.set_major_formatter(coma)
    b.text(42, .06, "sobre cero = caos", fontsize=8, color=AZUL); fig.text(.09, .955, "Un oscilador es caótico por tramos, siempre bajo 36,5 kΩ", fontsize=11, fontweight="bold"); fig.savefig(salida + "/caos_cuando.png"); return fig


def redes(c, salida, red="6u"):
    plt, coma = td.estilo(); from matplotlib.colors import LinearSegmentedColormap; d = pd.read_csv(c + "/caos_redes_pares.csv", dtype={"red": str}); l = pd.read_csv(c + "/caos_redes_lambda.csv", dtype={"red": str})
    fig = plt.figure(figsize=(7.2, 6.6)); G = fig.add_gridspec(2, 3, left=.17, right=.985, top=.86, bottom=.09, hspace=.62, wspace=.1, height_ratios=[1, 1.25]); fig.text(.03, .965, "En caos (R4 = 35 kΩ), las redes solo se igualan con acople fuerte", fontsize=11, fontweight="bold")
    N = REDES[red][0]; rcs = (2, 10, 50); X0 = np.random.default_rng([N, 1]).uniform(-.3, .3, (1, N, 3))
    for k, (Rc, tt) in enumerate(zip(rcs, ("iguales y caóticos", "distintos; el caos se apagó", "caóticos, cada uno por su lado"))):
        t, X = rr.simular([caos.placa_red(red, Rc)], X0, 2.0, dt=1e-5, guardar_desde=1.985, cada=1); a = fig.add_subplot(G[0, k])
        for i in range(N): a.plot((t - t[0]) * 1e3, X[:, 0, i, 0], color=td.COLOR[i], lw=(1.1 + .8 * (N - 1 - i)) if k == 0 else 1)
        a.set(xlim=(0, 15), xticks=(0, 5, 10), ylim=(-.45, .6), xlabel="tiempo (ms)"); a.set_title(f"Rc = {Rc} MΩ\n{tt}", loc="center", fontsize=8.5); a.yaxis.set_major_formatter(coma)
        if k: a.set_yticklabels([])
        else: a.set_ylabel("x (V)"); a.text(-.42, .5, RED[red].replace(", ", "\n"), transform=a.transAxes, ha="center", va="center", fontsize=8.5, rotation=90)
    ig = d.assign(i=d.estado == "igual").groupby(["variante", "red", "Rc_Mohm", "repeticion"]).i.all().groupby(level=[0, 1, 2]).mean().mul(100); lam = l.groupby(["red", "Rc_Mohm"]).lambda_por_ciclo.apply(lambda s: (s > caos.UMBRAL).mean() * 100)
    azul = LinearSegmentedColormap.from_list("a", ["#F1F5F9", "#6FA3CC", AZUL]); rojo = LinearSegmentedColormap.from_list("r", ["#FBF3EE", "#E9A27C", ROJO]); R = list(RED); C = sorted(d.Rc_Mohm.unique())
    for k, (M, cm, tt) in enumerate(((ig["normal"], azul, "Todos iguales (%)\ncomponentes ideales"), (ig["mc_azar"], azul, "Todos iguales (%)\nresistencias al 1 %"), (lam, rojo, "Siguen en caos (%)\ncomponentes ideales"))):
        a = fig.add_subplot(G[1, k]); Z = M.unstack().loc[R, C].values; a.imshow(Z, cmap=cm, vmin=0, vmax=100, aspect="auto"); a.set_xticks(range(len(C)), [RES(v) for v in C]); a.set_yticks(range(len(R)), [RED[r] for r in R] if k == 0 else []); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]; a.set_title(tt, loc="center", fontsize=8.5); a.set_xlabel("Rc (MΩ)")
        for (i, j), v in np.ndenumerate(Z): a.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7, color="white" if v > 60 else "black")
    fig.savefig(salida + "/caos_redes.png"); return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--csv", required=True); ap.add_argument("--salida", default="."); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True); cuando(a.csv, a.salida); redes(a.csv, a.salida)
