#!/usr/bin/env python3
"""
figuras_pares.py - Figuras de pares_monte_carlo.py y mc_datos_opamp.py.

  mapa_pares.png          cada red, con cada par pintado segun cuantas veces termina igual (50 Mohm)
  cincuenta_repeticiones.png   50 repeticiones por red, cada par en su fila
  datos_opamp.png         que dato del opamp mueve mas el resultado

  python3 figuras_pares.py --csv ../../02_montecarlo_N1_a_N6/resultados/csv --salida figuras
"""
import argparse, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
import numpy as np
import pandas as pd
import gen_ring
import total_vs_desfasado as td
import pares_monte_carlo as pm
from redes import REDES

COL = {"igual": "#0B4F8A", "mismo_turno": "#9CC9E3", "al_reves": "#E08A3C", "suelto": "#8C8C8C"}
NOM = {"igual": "iguales (E/A < 0,05)", "mismo_turno": "mismo turno, con diferencia", "al_reves": "pico alto al revés", "suelto": "otra frecuencia"}
RED = {"2": "N = 2", "3": "N = 3", "4": "N = 4", "5": "N = 5", "6u": "N = 6, un sentido", "6b": "N = 6, ambos sentidos"}
OP = {"inv": "inversor (U8)", "dio": "etapa del diodo (U4)", "x": "integrador x", "y": "integrador y", "z": "integrador z"}
DATO = {"offset": "offset", "banda": "ancho de banda", "ganancia": "ganancia de lazo abierto", "corriente": "corriente de entrada", "salida": "resistencia de salida", "saturacion": "voltaje de saturación", "cmrr": "rechazo de modo común"}


def mismas_entradas(red):
    """Pares que reciben lo mismo, contando que si estan conectados entre si uno hace de entrada del otro (2 y 5 en N = 5)."""
    N, top = REDES[red]; f = gen_ring.parse_graph(top, N); return {(i, j) for i in f for j in f if i < j and set(f[i]) - {j} == set(f[j]) - {i} and (j in f[i]) == (i in f[j])}


def lee(csv): return pd.read_csv(os.path.join(csv, "pares", "pares_redes_corregidas.csv"), dtype={"red": str})


def mapa(d, salida):
    plt, coma = td.estilo(); import matplotlib as mpl; from matplotlib.patches import Circle
    R = ("3", "4", "5", "6u", "6b"); fig, ax = plt.subplots(2, 5, figsize=(7.2, 3.9)); fig.subplots_adjust(left=.075, right=.9, top=.84, bottom=.1, wspace=.04, hspace=.12)
    for f, (var, nom) in enumerate((("normal", "Componentes\nideales"), ("mc_azar", "Resistencias\nal 1 %"))):
        q = d[(d.variante == var) & (d.Rc_Mohm == 50)]; p = q.assign(ig=q.estado == "igual").groupby(["red", "par"]).ig.mean() * 100
        nm = mpl.colors.Normalize(0, np.ceil(max(p[r].max() for r in R) / 10) * 10); cm = mpl.colors.LinearSegmentedColormap.from_list("a", ["#E3EBF2", "#6FA3CC", "#0B4F8A", "#04264A"])
        for a, r in zip(ax[f], R):
            a.set(xlim=(-1.35, 1.35), ylim=(-1.35, 1.35), aspect="equal"); a.axis("off"); P = td.POS[r]; con = pm.conectados(r)
            for (i, j), c in sorted(con.items(), key=lambda u: p[r, f"{u[0][0]}-{u[0][1]}"]):
                v = p[r, f"{i}-{j}"]; A, B = np.array(P[i], float), np.array(P[j], float); m = (A + B) / 2; n = np.array([B[1] - A[1], A[0] - B[0]]) / np.linalg.norm(B - A)
                curva = .42 if r == "5" and (i, j) in ((1, 4), (2, 3)) else 0; s = np.linspace(0, 1, 40)[:, None]; z = (1 - s) ** 2 * A + 2 * s * (1 - s) * (m + n * curva * 2) + s ** 2 * B
                a.plot(z[:, 0], z[:, 1], color=cm(nm(v)), lw=1 + 4 * nm(v), ls="-" if c else (0, (1.6, 1)), zorder=1 + v / 100)
            for i, (x, y) in P.items(): a.add_patch(Circle((x, y), .24, fc="white", ec="black", lw=.8, zorder=3)); a.text(x, y, str(i), ha="center", va="center", fontsize=8, zorder=4)
            if f == 0: a.set_title(RED[r].replace(", ", "\n"), loc="center", fontsize=8.5, pad=4)
        ax[f, 0].text(-.1, .5, nom, transform=ax[f, 0].transAxes, rotation=90, ha="center", va="center", fontsize=8.5, fontweight="bold")
        b = ax[f, -1].get_position(); c = fig.colorbar(mpl.cm.ScalarMappable(nm, cm), cax=fig.add_axes([.925, b.y0 + .03, .014, b.height - .06])); c.set_label("% de veces iguales", fontsize=7); c.ax.tick_params(labelsize=7)
    fig.text(.075, .035, "Línea continua: par conectado. Punteada: par sin conexión directa. Cada fila tiene su propia escala.", fontsize=7.5, color="#444444"); fig.savefig(os.path.join(salida, "mapa_pares.png")); return fig


def cincuenta(d, salida, n=50):
    plt, _ = td.estilo(); from matplotlib.colors import ListedColormap; from matplotlib.patches import Patch
    alt = [len(pm.conectados(r)) for r in RED]; fig = plt.figure(figsize=(7.2, 8.9)); G = fig.add_gridspec(6, 2, height_ratios=[a + .0 for a in alt], left=.09, right=.985, top=.905, bottom=.035, hspace=.32, wspace=.1); E = list(COL)
    for f, r in enumerate(RED):
        igu = mismas_entradas(r)
        for c, var in enumerate(("normal", "mc_azar")):
            q = d[(d.red == r) & (d.variante == var) & (d.Rc_Mohm == 50)]; rep = sorted(q.repeticion.unique())[:n]; M = q[q.repeticion.isin(rep)].pivot(index="par", columns="repeticion", values="estado").map(E.index)
            if c == 0: orden = (q.assign(ig=q.estado == "igual").groupby("par").ig.mean()).sort_values(ascending=False, kind="stable").index
            M = M.loc[orden]; M = M[sorted(M.columns, key=lambda k: ((M[k] != 0).sum(), tuple(M[k])))]
            a = fig.add_subplot(G[f, c]); a.imshow(M.values, aspect="auto", cmap=ListedColormap(COL.values()), vmin=-.5, vmax=3.5, interpolation="nearest"); a.set_xticks([]); a.tick_params(length=0, pad=2)
            a.set_yticks(np.arange(-.5, len(M)), minor=True); a.set_xticks(np.arange(-.5, n), minor=True); a.grid(which="minor", color="white", lw=.4); a.tick_params(which="minor", length=0); [s.set_visible(False) for s in a.spines.values()]
            a.set_yticks(range(len(M)), M.index if c == 0 else []); con = pm.conectados(r)
            for t, nom in zip(a.get_yticklabels() if c == 0 else [], M.index):
                p = tuple(map(int, nom.split("-")))
                if p in igu and r not in "23": t.set_fontweight("bold")
                if con[p] == 0: t.set_color("#A34700")
            if c == 0: a.set_title(RED[r], fontsize=8.5, pad=3)
            if f == 0: a.annotate(("Componentes ideales", "Resistencias al 1 %")[c], (.5, 1), xytext=(0, 20), textcoords="offset points", xycoords="axes fraction", ha="center", fontsize=9.5, fontweight="bold")
    fig.legend(handles=[Patch(color=COL[e], label=NOM[e]) for e in E if e != "suelto" or (d[(d.Rc_Mohm == 50) & d.variante.isin(["normal", "mc_azar"]) & (d.repeticion <= n)].estado == "suelto").any()], loc="upper center", bbox_to_anchor=(.53, .995), ncol=4, fontsize=8, handlelength=1.2)
    fig.text(.09, .01, "Cada columna es una repetición y cada fila un par. En negrita, los que reciben las mismas señales; en naranjo, los que no están conectados.", fontsize=7, color="#444444"); fig.savefig(os.path.join(salida, "cincuenta_repeticiones.png")); return fig


def opamp(csv, salida):
    plt, coma = td.estilo(); b = os.path.join(csv, "opamps_datos"); o = pd.read_csv(b + "/datos_opamp_N1.csv"); w = pd.read_csv(b + "/datos_opamp_donde.csv"); r = pd.read_csv(b + "/datos_opamp_redes.csv", dtype={"red": str})
    s = o.groupby("dato").f_Hz.std(); fig = plt.figure(figsize=(7.2, 5.6)); G = fig.add_gridspec(2, 2, left=.235, right=.98, top=.93, bottom=.1, hspace=.55, wspace=.62, width_ratios=[1.25, 1], height_ratios=[1, 1.05]); az, gr = "#0B4F8A", "#6B6B6B"
    a = fig.add_subplot(G[0, 0]); D = [k for k in s.reindex(DATO).sort_values().index]; piso = 3e-4; v = s[D].clip(lower=piso)
    a.hlines(range(len(D)), piso, v, color="#C9D3DC", lw=1.5); cero = s[D] < piso; a.scatter(v[~cero], np.nonzero(~cero)[0], c=[("#C2410C" if D[i] == "offset" else az) for i in np.nonzero(~cero)[0]], s=34, zorder=3); a.scatter(v[cero], np.nonzero(cero)[0], fc="white", ec=az, s=30, zorder=3, clip_on=False)
    for i, k in enumerate(D):
        if k in ("offset", "banda"): a.annotate(f"{s[k]:.2g} Hz".replace(".", ","), (s[k], i), xytext=(-7, 3), textcoords="offset points", ha="right", fontsize=7)
    a.axvline(s["resistencias 1%"], color=gr, ls="--", lw=1); a.annotate("resistencias\nal 1 %", (s["resistencias 1%"], 1.2), xytext=(-4, 0), textcoords="offset points", ha="right", va="center", fontsize=7, color=gr)
    a.set_xscale("log"); a.set(xlim=(2e-4, 15), ylim=(-.6, len(D) - .2), yticks=range(len(D)), yticklabels=[DATO[k] for k in D], xlabel="Variación de la frecuencia (Hz)"); a.set_xticks([1e-3, 1e-2, .1, 1, 10], ["0,001", "0,01", "0,1", "1", "10"]); a.minorticks_off(); a.set_title("Solo el offset pesa como las resistencias")
    a = fig.add_subplot(G[0, 1]); t = w.groupby("opamp").f_Hz.std().sort_values(); a.barh(range(5), t, color=["#C2410C" if k in ("inv", "dio") else "#E5B59B" for k in t.index], height=.65); a.set(yticks=range(5), yticklabels=[OP[k] for k in t.index], xlabel="Variación de la frecuencia (Hz)"); a.set_title("Dónde está ese offset"); a.xaxis.set_major_formatter(coma)
    a = fig.add_subplot(G[1, :]); q = r[r.Rc_Mohm == 2]; K = (("offset", "#C2410C", "o"), ("resistencias 1%", gr, "s"), ("banda", az, "^")); rng = np.random.default_rng(0)
    for i, n in enumerate(RED):
        for j, (k, c, m) in enumerate(K):
            y = q[(q.red == n) & (q.dato == k)].EA_peor_par.values; x = i + (j - 1) * .26; a.scatter(x + rng.uniform(-.08, .08, len(y)), y, s=5, color=c, alpha=.4, lw=0, marker=m); a.plot([x - .1, x + .1], [np.median(y)] * 2, color=c, lw=2.2)
    a.axhline(.05, color="black", lw=.8, ls=":"); a.text(5.98, .055, "límite 0,05", ha="right", va="bottom", fontsize=7); a.set_yscale("log"); a.set_yticks([1e-4, 1e-3, 1e-2, .1, 1], ["0,0001", "0,001", "0,01", "0,1", "1"]); a.minorticks_off(); a.set(xlim=(-.5, 6), ylim=(8e-5, 3), xticks=range(6), xticklabels=[v.replace(", ", "\n") for v in RED.values()], ylabel="Error del peor par (E/A)")
    from matplotlib.lines import Line2D
    a.legend(handles=[Line2D([], [], color=c, marker=m, ls="", ms=5, label={"offset": "offset", "banda": "ancho de banda", "resistencias 1%": "resistencias al 1 %"}[k]) for k, c, m in K], loc="upper left", ncol=3, fontsize=7.5, bbox_to_anchor=(0, 1.02)); a.set_title("En las redes, el offset basta para pasar el límite (Rc = 2 MΩ)", pad=8); fig.savefig(os.path.join(salida, "datos_opamp.png")); return fig


def contra_ngspice(csv, salida):
    """E/A de cada par en ngspice contra el metodo rapido, y cuantas corridas terminan en el mismo estado."""
    plt, _ = td.estilo(); from matplotlib.lines import Line2D; q = pd.read_csv(os.path.join(csv, "ngspice_pares", "ngspice_vs_rapido.csv"), dtype={"red": str}); fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.9), sharey=True); fig.subplots_adjust(left=.105, right=.985, top=.76, bottom=.17, wspace=.08); piso = 1e-3
    V = {"normal": ("#0B4F8A", "o", "componentes ideales"), "mc_azar": ("#6B6B6B", "s", "1 %, carga al azar"), "mc_0V": ("#2A9D8F", "^", "1 %, desde 0 V"), "mc_opamps": ("#C2410C", "D", "1 % y offset")}
    for a, Rc in zip(ax, (2, 10, 50)):
        z = q[q.Rc_Mohm == Rc]; a.plot([piso, 3], [piso, 3], color="black", lw=.8, zorder=0)
        for v, (c, m, _) in V.items(): h = z[z.variante == v]; a.scatter(h.EA_ngspice.clip(lower=piso), h.EA_rapido.clip(lower=piso), s=14, color=c, marker=m, alpha=.6, lw=0)
        n = z.groupby(["red", "variante", "repeticion"]).ngroups; ok = z.assign(d=(z.EA_ngspice - z.EA_rapido).abs()).groupby(["red", "variante", "repeticion"]).d.max().lt(.02).sum()
        a.set(xscale="log", yscale="log", xlim=(piso * .8, 3), ylim=(piso * .8, 3), xlabel="E/A en ngspice", xticks=[.001, .01, .1, 1], yticks=[.001, .01, .1, 1]); a.set_xticklabels(["≤ 0,001", "0,01", "0,1", "1"]); a.set_yticklabels(["≤ 0,001", "0,01", "0,1", "1"]); a.minorticks_off(); a.set_title(f"Rc = {Rc} MΩ: {ok} de {n} coinciden")
    ax[0].set_ylabel("E/A con el método rápido"); fig.legend(handles=[Line2D([], [], color=c, marker=m, ls="", ms=5, label=n) for c, m, n in V.values()], loc="upper center", ncol=4, fontsize=8, bbox_to_anchor=(.53, .99)); fig.savefig(os.path.join(salida, "ngspice_contra_rapido.png")); return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--csv", required=True); ap.add_argument("--salida", default="."); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    d = lee(a.csv); mapa(d, a.salida); cincuenta(d, a.salida); opamp(a.csv, a.salida)
    if os.path.exists(os.path.join(a.csv, "ngspice_pares", "ngspice_vs_rapido.csv")): contra_ngspice(a.csv, a.salida)
