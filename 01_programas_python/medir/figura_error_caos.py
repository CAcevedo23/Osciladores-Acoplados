#!/usr/bin/env python3
"""
figura_error_caos.py - Error entre ngspice y el metodo rapido en caos (datos de caos_error.py).
  python3 figura_error_caos.py --csv ../../03_exponente_lyapunov/resultados/csv --salida figuras
"""
import argparse, json, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
import numpy as np
import pandas as pd
import total_vs_desfasado as td

ROJO, AZUL, GRIS = "#C2410C", "#0B4F8A", "#6B6B6B"
PP = {35000: .782, 43000: .6905}


def envolvente(e, w=91):
    """Error eficaz en una ventana de un ciclo, para cada partida: (partidas, tiempo)."""
    return np.stack([np.convolve(q.astype(float) ** 2, np.ones(w) / w, "valid") ** .5 for q in e])


def figura(c, salida):
    plt, coma = td.estilo(); Z = np.load(c + "/caos_error.npz"); F = json.load(open(c + "/caos_error_forma.json")); P = pd.read_csv(c + "/caos_error_picos.csv")
    fig = plt.figure(figsize=(7.2, 7.6)); G = fig.add_gridspec(3, 2, left=.1, right=.98, top=.89, bottom=.075, hspace=.62, wspace=.3, height_ratios=[.8, 1.25, 1.15]); fig.text(.1, .965, "En caos los dos métodos se separan, pero dan el mismo caos", fontsize=11, fontweight="bold")
    a = fig.add_subplot(G[0, :]); X = Z["35000|ejemplo"][:, :6500]; t = np.arange(X.shape[1]) * 1e-2; a.plot(t, X[0], color="#F0A07A", lw=2.4, label="ngspice"); a.plot(t, X[1], color="black", lw=.8, label="método rápido")
    a.set(xlim=(0, 65), ylim=(-.42, .5), xlabel="tiempo desde que parten iguales (ms)", ylabel="x (V)"); a.set_title("Un ejemplo con R4 = 35 kΩ", pad=6); a.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2, fontsize=8); a.yaxis.set_major_formatter(coma)
    b = fig.add_subplot(G[1, :])
    for k, pp, col, n, ls in (("35000|rapido", PP[35000], ROJO, "caos: método rápido contra ngspice", "-"), ("35000|ngspice 5 us", PP[35000], GRIS, "caos: ngspice contra ngspice con la mitad del paso", "--"), ("43000|rapido", PP[43000], AZUL, "sin caos (43 kΩ): método rápido contra ngspice", "-")):
        e = envolvente(Z[k]) / pp * 100; x = np.arange(e.shape[1]) * 1e-2 + .45; b.plot(x, np.median(e, 0), color=col, lw=1.8, ls=ls, label=n)
        if ls == "-": b.fill_between(x, *np.percentile(e, [10, 90], axis=0), color=col, alpha=.15, lw=0)
    b.set(yscale="log", xlim=(0, 100), ylim=(.01, 60), xlabel="tiempo desde que parten iguales (ms)", ylabel="Diferencia en x\n(% del pico a pico)", yticks=[.01, .1, 1, 10]); b.set_yticklabels(["0,01", "0,1", "1", "10"]); b.minorticks_off(); b.set_title("Punto a punto: en caos el error crece mucho más rápido", pad=6); b.legend(loc="lower right", fontsize=7.5)
    d = fig.add_subplot(G[2, 0])
    for k, col, s, n in (("ngspice", "#F0A07A", 16, "ngspice"), ("rapido", "black", 1.5, "método rápido")): m = P[(P.R4_ohm == 35000) & (P.metodo == k)].x_max_V.values; d.scatter(m[:-1], m[1:], s=s, color=col, lw=0, label=n)
    d.set(xlabel="un pico (V)", ylabel="el pico siguiente (V)"); d.set_title("De forma: la misma curva", pad=6); d.xaxis.set_major_formatter(coma); d.yaxis.set_major_formatter(coma)
    h = fig.add_subplot(G[2, 1]); R = [30700, 35000, 35500, 36000]
    for i, (nom, get) in enumerate((("exponente\nde Lyapunov", lambda f: f[4]["lambda_1_s"]), ("frecuencia", lambda f: float(f[2])), ("amplitud", lambda f: float(f[3])))):
        v = [abs(get(next(f for f in F if f[0] == r and f[1] == "rapido")) / get(next(f for f in F if f[0] == r and f[1] == "ngspice")) - 1) * 100 for r in R]; h.scatter(v, 2 - i + np.linspace(.18, -.18, 4), color=ROJO, s=26, lw=0)
    h.set(xscale="log", xlim=(.003, 30), ylim=(-.5, 2.5), yticks=[2, 1, 0], xticks=[.01, .1, 1, 10], xlabel="Diferencia con ngspice (%)"); h.set_yticklabels(["exponente\nde Lyapunov", "frecuencia", "amplitud"]); h.set_xticklabels(["0,01", "0,1", "1", "10"]); h.minorticks_off(); h.set_title("De forma: cuatro R4 en caos", pad=6); h.grid(axis="x", color="#E5E5E5", lw=.6); h.set_axisbelow(True)
    fig.savefig(os.path.join(salida, "caos_error_ngspice.png")); return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--csv", required=True); ap.add_argument("--salida", default="."); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True); figura(a.csv, a.salida)
