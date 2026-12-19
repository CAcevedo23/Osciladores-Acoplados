#!/usr/bin/env python3
"""
figura_topologias.py - Figura resumen de los circuitos de circuitos/06_topologias (N = 1…6).

Por cada circuito t*.cir de la carpeta dibuja tres paneles:
  1. las conexiones (leídas de la cabecera del .cir: "topologia=…") y las métricas de su
     _resumen.txt (E/A, Kuramoto R, Δf; o la frecuencia si N = 1),
  2. el diagrama espacio-tiempo y_i(t) de los últimos 10 ms (del .dat),
  3. la órbita y vs x del oscilador 1 en los últimos 50 ms.

Antes hay que correr los circuitos en ngspice (cada uno deja su .dat y su _resumen.txt):
  cd circuitos/06_topologias/9V
  ngspice -b t1_un_oscilador.cir          (… hasta t6, o los 6 en paralelo con xargs)
  python ../../../scripts/figura_topologias.py            -> topologias.png en esta carpeta
  python ../../../scripts/figura_topologias.py -o ../../../resultados/06_topologias/topologias_r4_43k.png

Para otras carpetas (por ejemplo circuitos/09_anillos_N1_50) se eligen los archivos y cuántos van por figura:
  python ../../scripts/figura_topologias.py --patron "anillo_N*.cir" --por-figura 5 -o anillos.png
      -> anillos_01.png (N 1-5), anillos_02.png (N 6-10), ...
"""
import argparse
import glob
import os
import re

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

# Posiciones de los nodos como en el dibujo original (si no, se ponen en círculo)
LAYOUT = {
    1: {1: (0, 0)},
    2: {1: (0, 1), 2: (0, -1)},
    3: {1: (0, 1), 2: (-1, -0.7), 3: (1, -0.7)},
    4: {1: (-1, 1), 2: (1, 1), 3: (-1, -1), 4: (1, -1)},
    5: {1: (-1, 1), 2: (1, 1), 3: (-1, -1), 4: (1, -1), 5: (0.15, 0.2)},
    6: {1: (0, 1.1), 2: (-1, 0.5), 3: (-1, -0.5), 4: (0, -1.1), 5: (1, -0.5), 6: (1, 0.5)},
}


def leer_cabecera(cir):
    txt = open(cir, encoding="utf-8", errors="replace").read()
    m = re.search(r"topologia=(\S+).*?R4=(\S+).*?Rc=(\S+)", txt)
    top, r4, rc = m.groups()
    mv = re.search(r"alimentacion=\+-(\S+)", txt)
    vcc = mv.group(1) if mv else "9"
    n = len(r4.split(","))
    return n, top, r4.split(",")[0], rc.split(",")[0], vcc


def conexiones(top, n):
    """Lista de (a, b, ambos_sentidos)."""
    if n == 1:
        return []
    if top == "ring":
        return [(i, i % n + 1, True) for i in range(1, n + 1)] if n > 2 else [(1, 2, True)]
    if top == "all":
        return [(i, j, True) for i in range(1, n + 1) for j in range(i + 1, n + 1)]
    out = []
    for e in top.split(","):
        if "-" in e:
            a, b = map(int, e.split("-")); out.append((a, b, True))
        else:
            a, b = map(int, e.split(">")); out.append((a, b, False))
    return out


def titulo(n, top):
    if n == 1:
        return "N=1"
    if n == 2:
        return "N=2: 1⇄2"
    if top in ("1-2,1-3,2-3", "all"):
        return f"N={n}: todos con todos"
    if n == 4 and top == "1-2,2-4,4-3,3-1":
        return "N=4: cuadrado"
    if n == 5 and top == "1>2,2>4,4>3,3>1,1-5,2-5":
        return "N=5: lazo 1→2→4→3→1\n+ 5⇄1, 5⇄2"
    if top == "ring" or (n == 6 and top == "1-2,2-3,3-4,4-5,5-6,6-1"):
        return f"N={n}: anillo"
    return f"N={n}"


def leer_resumen(path):
    line = [l for l in open(path) if "=" in l and not l.startswith("===")][-1]
    kv = dict(re.findall(r"(\S+?)=(\S+)", line))
    ult = line.split()[-1]
    if "=" not in ult:
        kv["regimen"] = ult            # sincronizacion_completa / enganche_de_fase / sin_sincronia
    return kv


VERDICTO = {
    "sincronizacion_completa": ("Sincronizados", "#d7f2e6", "#0a6b47"),
    "enganche_de_fase": ("Misma frecuencia,\ndesfasados", "#fff1cc", "#7a5600"),
    "sin_sincronia": ("No sincronizados", "#fde0dd", "#9b1c1c"),
}


def fmt_ea(v):
    return "≈ 0" if v < 1e-3 else f"{v:.2f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", nargs="?", default=".", help="carpeta con los t*.cir ya simulados (por defecto, la actual)")
    ap.add_argument("-o", "--out", default="topologias.png")
    ap.add_argument("--patron", default="t*.cir", help='archivos a incluir (por defecto "t*.cir")')
    ap.add_argument("--por-figura", type=int, default=0, help="configuraciones por imagen (0 = todas en una)")
    a = ap.parse_args()
    cirs = sorted(glob.glob(os.path.join(a.carpeta, a.patron)))
    casos = []
    for c in cirs:
        base = c[:-4]
        if not (os.path.exists(base + ".dat") and os.path.exists(base + "_resumen.txt")):
            print(f"(se omite {os.path.basename(c)}: falta correrlo en ngspice)")
            continue
        casos.append((base,) + leer_cabecera(c))
    if not casos:
        raise SystemExit("No hay circuitos simulados en " + a.carpeta)
    casos.sort(key=lambda c: c[1])
    if a.por_figura and len(casos) > a.por_figura:
        raiz, ext = os.path.splitext(a.out)
        # grupo según N (N 1-5 -> _01, 6-10 -> _02, ...), así un N que falte no corre a los demás
        grupos = {}
        for c in casos:
            grupos.setdefault((c[1] - 1) // a.por_figura + 1, []).append(c)
        for g, cs in sorted(grupos.items()):
            figura(cs, f"{raiz}_{g:02d}{ext}")
    else:
        figura(casos, a.out)


def figura(casos, out):
    nc = len(casos)
    ink, muted = "#191919", "#5c5c5c"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#aaa", "xtick.color": muted, "ytick.color": muted,
                         "axes.labelcolor": ink, "axes.spines.top": False, "axes.spines.right": False})
    _, _, _, r4, rc, vcc = casos[0]
    rc_txt = rc.replace("Meg", " MΩ").replace("k", " kΩ")
    fig = plt.figure(figsize=(2.9 * nc + 0.8, 12.2))
    n_lo, n_hi = min(c[1] for c in casos), max(c[1] for c in casos)
    nombre = "Anillos" if all(c[2] == "ring" for c in casos) else "Configuraciones"
    fig.suptitle(f"{nombre} de {n_lo} a {n_hi} osciladores   ·   R4 = {r4.replace('k', ' kΩ')}   ·   "
                 f"Rc = {rc_txt}   ·   alimentación ±{vcc} V", x=0.01, ha="left", fontsize=14, color=ink, y=1.035)
    sf = fig.subfigures(4, 1, height_ratios=[1.25, 0.95, 1.0, 0.42], hspace=0.04)
    titles = ["1 · Conexiones y resultado",
              "2 · Espacio-tiempo: señal y de cada oscilador en los últimos 10 ms   (bandas verticales alineadas = van juntos)",
              "3 · Órbita del oscilador 1 (y contra x, últimos 50 ms)"]
    for f_, t_ in zip(sf[:3], titles):
        f_.suptitle(t_, x=0.01, ha="left", fontsize=11.5, color=ink, fontweight="bold")
    ax0 = sf[0].subplots(1, nc); ax1 = sf[1].subplots(1, nc); ax2 = sf[2].subplots(1, nc)
    ax0, ax1, ax2 = np.atleast_1d(ax0), np.atleast_1d(ax1), np.atleast_1d(ax2)
    lim_all = 0
    datos = []
    for base, n, top, *_ in casos:
        d = np.loadtxt(base + ".dat", skiprows=1); datos.append(d)
        lim_all = max(lim_all, np.abs(d[:, 2::3]).max())
    for k, ((base, n, top, *_), d) in enumerate(zip(casos, datos)):
        pos = LAYOUT.get(n) if top != "ring" or n in (1, 2) else None
        if pos is None or len(pos) != n:
            pos = {i: (np.sin(2 * np.pi * (i - 1) / n), np.cos(2 * np.pi * (i - 1) / n)) for i in range(1, n + 1)}
        ax = ax0[k]; ax.set_xlim(-1.5, 1.5); ax.set_ylim(-3.0, 1.5); ax.set_aspect("equal"); ax.axis("off")
        grande = n > 8                      # anillos grandes: nodos chicos, sin puntas de flecha, pocos números
        rad = 0.24 if not grande else max(0.045, min(0.16, 0.3 * 2 * np.pi / n))
        for p, q, ambos in conexiones(top, n):
            if grande:
                ax.plot(*zip(pos[p], pos[q]), color="#257de0", lw=1.6, zorder=2)
            else:
                ax.add_patch(FancyArrowPatch(pos[p], pos[q], arrowstyle="<|-|>" if ambos else "-|>", mutation_scale=12,
                                             color="#257de0" if ambos else "#f47230", lw=1.8, shrinkA=13, shrinkB=13))
        paso = 1 if n <= 12 else 5
        for i, (x, y) in pos.items():
            ax.add_patch(plt.Circle((x, y), rad, color="white", ec=ink, lw=1.4 if not grande else 1.0, zorder=3))
            if not grande:
                ax.text(x, y, str(i), ha="center", va="center", fontsize=11, zorder=4, color=ink)
            elif n <= 12:
                ax.text(x, y, str(i), ha="center", va="center", fontsize=7.5, zorder=4, color=ink)
            elif i == 1 or (i % paso == 0 and n - i >= 2):
                ax.text(1.27 * x, 1.27 * y, str(i), ha="center", va="center", fontsize=7.5, zorder=4, color=muted)
        ax.set_title(titulo(n, top), fontsize=10.5, color=ink, pad=4)
        kv = leer_resumen(base + "_resumen.txt")
        if n > 1:
            label, bg, fg = VERDICTO.get(kv.get("regimen", ""), ("—", "#eee", ink))
            ax.text(0, -1.85, label, ha="center", va="center", fontsize=10, color=fg, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.45", fc=bg, ec="none"))
            ax.text(0, -2.42, f"error E/A {fmt_ea(float(kv['E/A']))}\norden R {float(kv['R']):.2f}"
                             f"\nΔf {float(kv['df']):.2f} Hz", ha="center", va="top", fontsize=8.8, color=muted, linespacing=1.35)
        else:
            ax.text(0, -1.85, "Un solo oscilador", ha="center", va="center", fontsize=10, color=ink, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.45", fc="#eeeeee", ec="none"))
            ax.text(0, -2.42, f"f = {float(kv['f']):.1f} Hz", ha="center", va="top", fontsize=8.8, color=muted)
        t = d[:, 0]; Y = d[:, 2::3].T; w = t >= t[-1] - 0.01
        a2 = ax1[k]
        im = a2.imshow(Y[:, w], aspect="auto", cmap="RdBu_r", vmin=-lim_all, vmax=lim_all, interpolation="nearest",
                       extent=[0, 10, n + .5, .5])
        a2.set_yticks(range(1, n + 1) if n <= 12 else [1] + list(range(10, n + 1, 10)))
        a2.set_xticks([0, 5, 10])
        a2.set_xlabel("ms"); a2.spines[["left", "bottom"]].set_visible(False)
        if k == 0:
            a2.set_ylabel("oscilador")
        wl = t >= t[-1] - 0.05
        a3 = ax2[k]
        a3.plot(d[wl, 1], d[wl, 2], lw=.8, color="#257de0")
        a3.set_xlabel("x (V)"); a3.set_aspect("equal", adjustable="datalim"); a3.tick_params(labelsize=7.5)
        if k == 0:
            a3.set_ylabel("y (V)")
    cb = sf[1].colorbar(im, ax=list(ax1), fraction=0.012, pad=0.01)
    cb.set_label("y (V)"); cb.outline.set_visible(False)
    g = sf[3]; g.suptitle("Cómo leer la figura", x=0.01, ha="left", fontsize=11.5, color=ink, fontweight="bold")
    gl = g.add_axes([0.01, 0.0, 0.98, 0.85]); gl.axis("off")
    gl.text(0.0, 0.92,
            "Flechas o líneas azules: conexión en ambos sentidos.   Flechas naranjas: un solo sentido (la flecha apunta al oscilador que recibe la señal).\n"
            "Error E/A: distancia promedio entre las trayectorias de osciladores vecinos, relativa a su tamaño.  0 = idénticos;  ~1 = nada que ver.\n"
            "Orden R (Kuramoto): qué tan alineadas en fase van todas las oscilaciones en cada instante.  1 = todas juntas;  cerca de 0 = cada una por su lado.\n"
            "Δf: frecuencia del oscilador más rápido menos la del más lento.  0 Hz = todos oscilan al mismo ritmo (aunque estén desfasados).",
            transform=gl.transAxes, va="top", ha="left", fontsize=9.5, color=ink, linespacing=1.7)
    fig.savefig(out, dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("->", out)


if __name__ == "__main__":
    main()
