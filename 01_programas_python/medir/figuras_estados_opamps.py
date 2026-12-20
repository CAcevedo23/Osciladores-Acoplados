#!/usr/bin/env python3
"""
figuras_estados_opamps.py - Las tres figuras de carga inicial y opamps, desde las tablas de estados_iniciales.py y mc_opamps.py.

  python3 figuras_estados_opamps.py --estados ../../02_montecarlo_N1_a_N6/resultados/csv/estados_iniciales \\
      --opamps ../../02_montecarlo_N1_a_N6/resultados/csv/opamps --quiebre ../../10_R_quiebre_segun_N/resultados/csv/r_quiebre_por_placa.csv --salida .
"""
import argparse, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
import compara_arranques as ca, estados_iniciales as ei, rossler_rapido as rr

AZ, NA, GR = "#0072B2", "#D55E00", "#555555"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.titlelocation": "left",
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 300})


def mapa(tabla, salida):
    m = pd.read_csv(tabla); m["reloj"] = pd.to_numeric(m.reloj_grados_de_720, errors="coerce"); Z = m.pivot(index="y0_V", columns="x0_V", values="reloj")
    g = np.linspace(-.3, .3, 241); gx, gy = np.meshgrid(g, g); Zc = (np.degrees(ei.reloj(np.stack([gx, gy, 0 * gx], -1).reshape(-1, 3))) * 2 % 720).reshape(gx.shape)
    A, B = (.185, 0.), (.205, 0.)                                             # 20 mV de diferencia, a los dos lados de un borde
    t, X = rr.simular([ei.ideal(1, 50)] * 2, np.array([[[*A, 0]], [[*B, 0]]]), .5, dt=1e-5, guardar_desde=.494, cada=1)
    fig = plt.figure(figsize=(7.1, 2.8)); ax = [fig.add_axes(b) for b in ([.07, .18, .24, .66], [.385, .18, .22, .66], [.78, .18, .21, .66])]
    op = dict(origin="lower", aspect="auto", cmap="twilight", vmin=0, vmax=720, interpolation="nearest")
    im = ax[0].imshow(Z.values, extent=(-1.005, 1.005, -3.01, 3.01), **op); ax[0].set_facecolor("#C8C8C8"); ax[0].plot([-.3, .3, .3, -.3, -.3], [-.3, -.3, .3, .3, -.3], "k-", lw=1)
    ax[0].text(0, 2.25, "se traba", ha="center"); ax[0].set(xlabel="x inicial (V)", ylabel="y inicial (V)", title="Todo el rango")
    ax[1].imshow(Zc, extent=(-.30125, .30125, -.30125, .30125), **op); ax[1].set(xlabel="x inicial (V)", title="Cerca de 0 V")
    for p, l, o in ((A, "A", -9), (B, "B", 9)):
        ax[1].plot(*p, "o", ms=3.5, mfc="w", mec="k", mew=.7); ax[1].annotate(l, p, xytext=(o, 8), textcoords="offset points", ha="center", fontweight="bold", bbox=dict(fc="w", ec="none", pad=.8))
    fig.colorbar(im, cax=fig.add_axes([.617, .18, .014, .66]), ticks=[0, 180, 360, 540, 720]).set_label("Ciclo doble (°)", labelpad=2)
    for q, (c, l) in enumerate(((AZ, "A"), (NA, "B"))): ax[2].plot((t - t[0]) * 1e3, X[:, q, 0, 0], "--" if q else "-", color=c, lw=1.4, label=l)
    ax[2].set(xlabel="Tiempo (ms)", ylabel="x (V)", ylim=(-.36, .58), title="0,49 s después"); ax[2].legend(loc="upper right", ncol=2); fig.savefig(os.path.join(salida, "mapa_carga_N1.png")); plt.close(fig)


def catalogo(tabla, salida):
    pos = {2: [(-.6, 0), (.6, 0)], 3: [(0, .8), (-.75, -.5), (.75, -.5)], 4: [(-.6, .6), (.6, .6), (-.6, -.6), (.6, -.6)], 5: [(-.7, .7), (.7, .7), (-.7, -.7), (.7, -.7), (0, .1)],
           6: [(np.sin(-k * np.pi / 3) * .9, np.cos(k * np.pi / 3) * .9) for k in range(6)]}
    c = pd.read_csv(tabla, dtype={"patron": str}); n_ = c.groupby(["N", "Rc_Mohm", "patron"]).patron.transform("size"); c = c[n_ >= 5];   # sin los raros (menos de 5 en 1000)
    fig, axs = plt.subplots(5, 9, figsize=(7.2, 6.1)); fig.subplots_adjust(left=.065, right=.995, top=.9, bottom=.06, hspace=.8, wspace=.05)
    for r, N in enumerate(range(2, 7)):
        x = c[c.N == N]; p50, p20 = (x[x.Rc_Mohm == v].patron.value_counts(normalize=True) * 100 for v in (50, 20)); L = list((p20 if N == 5 else p50).index)
        L = ["juntos"] + [q for q in L if q not in ("juntos", "onda")] + (["onda"] if "onda" in L else [])
        for k, a in enumerate(axs[r]):
            a.axis("off"); a.set(xlim=(-1.25, 1.25), ylim=(-1.25, 1.25), aspect="equal")
            if k == 0: a.text(-1.75, 0, f"N = {N}", rotation=90, va="center", ha="center", fontsize=9, fontweight="bold")
            if k >= len(L): continue
            q = L[k]; col = [AZ] * N
            if q.startswith("al_reves"):
                for u in q.split("_")[2:]: col[int(u) - 1] = "#E69F00"
            elif q == "onda": col = [plt.cm.twilight(u / 6 + .08) for u in range(6)]
            elif q != "juntos":
                for s, v in zip(ei.ORDEN.get(N, range(N)), q): col[s] = "#E69F00" if v == "1" else AZ
            for i, j in ca.PARES[N]: a.plot(*zip(pos[N][i - 1], pos[N][j - 1]), color=".6", lw=.9, zorder=1)
            a.scatter(*zip(*pos[N]), s=55, c=col, edgecolors="k", linewidths=.6, zorder=2)
            a.text(0, -1.5, f"{p50.get(q, 0):.0f} | {p20.get(q, 0):.0f} %\nE/A " + f"{x[x.patron == q].EA_peor_par.median():.2f}".replace(".", ","), ha="center", va="top", fontsize=7)
            if q == "onda" or (q == "juntos" and N == 2): a.text(0, 1.4 if q == "onda" else 1., q, ha="center", va="bottom")
            if N == 5 and k == len(L) - 1: a.text(1.7, 0, f"y {len(p50) - len(L) - 1} más y una onda,\nsolo con 50 MΩ", va="center", fontsize=7)
    fig.text(.02, .965, "Azul y naranja hacen el pico alto en turnos distintos. Debajo: % de arranques con Rc de 50 | 20 MΩ", fontsize=8.5); fig.savefig(os.path.join(salida, "catalogo_patrones.png")); plt.close(fig)


def opamps(d, quiebre, salida):
    u, s, R, Q = (pd.read_csv(os.path.join(d, f"opamps_{n}.csv")) for n in ("N1", "sensibilidad", "redes", "quiebre"))
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 5)); fig.subplots_adjust(hspace=.55, wspace=.34, left=.09, right=.98, top=.93, bottom=.1)
    for v, c, l in (("resistencias", AZ, "resistencias al 1 %"), ("opamps", NA, "offset de opamps")): ax[0, 0].hist(u[u.variante == v].f_Hz, np.linspace(1124, 1159, 36), histtype="step", lw=1.6, color=c, ls="-" if c == AZ else "--", label=l)
    ax[0, 0].set(xlabel="Frecuencia de un oscilador (Hz)", ylabel="Osciladores de 500", ylim=(0, 90), title="La frecuencia se mueve casi igual")
    n = {"x": "integrador x", "y": "integrador y", "z": "integrador z", "inv": "inversor (U8)", "dio": "etapa del diodo"}
    y = sorted(((s[(s.opamp == k) & (s.offset_V > 0)].f_Hz.iloc[0] - s.f_Hz[0], l) for k, l in n.items()), key=lambda q: abs(q[0]))
    ax[0, 1].barh([l for _, l in y], [v for v, _ in y], color=NA, height=.6); ax[0, 1].axvline(0, color="k", lw=.8); ax[0, 1].set(xlabel="Cambio con +5 mV (Hz)", title="El inversor es el más sensible")
    m = R[R.Rc_Mohm == 2].groupby(["variante", "N"])[["EA_promedio", "EA_promedio_sin_nivel"]].median()
    for v, c, l, k in (("resistencias", AZ, "resistencias al 1 %", "o-"), ("opamps", NA, "offset de opamps", "s--"), ("ambos", GR, "ambos", "^:")): ax[1, 0].plot(m.loc[v].index, m.loc[v].EA_promedio, k, ms=4, color=c, label=l)
    ax[1, 0].plot(m.loc["opamps"].index, m.loc["opamps"].EA_promedio_sin_nivel, "s:", ms=4, mfc="w", color=NA, label="opamps, sin contar el nivel medio"); ax[1, 0].axhline(.05, color=".6", lw=.8, label="límite 0,05")
    ax[1, 0].set(xlabel="N", ylabel="E/A mediana", ylim=(0, .34), xticks=range(2, 7), title="A 2 MΩ el offset separa más")
    r = pd.read_csv(quiebre); a = r[r.configuracion == "conexiones_1_a_6"].groupby("N").R_quiebre_Mohm.median(); b = Q[Q.variante == "opamps"].groupby("N").R_quiebre_Mohm.median()
    ax[1, 1].plot(a.index, a, "o-", ms=4, color=AZ, label="resistencias al 1 %, sin ajustar R4"); ax[1, 1].plot(b.index, b, "s--", ms=4, color=NA, label="offset de opamps")
    ax[1, 1].set(xlabel="N", ylabel="R de quiebre (MΩ)", ylim=(0, 78), xticks=range(2, 7), title="El quiebre baja con N en los dos casos")
    for q in (ax[0, 0], ax[1, 0]): q.legend(loc="upper left")
    ax[1, 1].legend(loc="upper right"); fig.savefig(os.path.join(salida, "opamps_montecarlo.png")); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--estados", "--opamps", "--quiebre"): ap.add_argument(k, required=True)
    ap.add_argument("--salida", default="."); a = ap.parse_args()
    mapa(os.path.join(a.estados, "mapa_N1.csv"), a.salida); catalogo(os.path.join(a.estados, "censo.csv"), a.salida); opamps(a.opamps, a.quiebre, a.salida)
