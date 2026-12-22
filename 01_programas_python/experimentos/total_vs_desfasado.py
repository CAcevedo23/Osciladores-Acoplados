#!/usr/bin/env python3
"""
total_vs_desfasado.py - La misma red, dos finales: todos juntos o misma frecuencia con desfase. Comparacion cualitativa.

Resistencias ideales, R4 = 43k, Rc = 50 Mohm, 2 s. Lo unico que cambia entre los dos casos es la carga inicial (CASOS).

  python3 total_vs_desfasado.py circuitos --salida ../../04_conexiones_N1_a_N6/circuitos/cir/total_vs_desfasado
        escribe un .cir por caso, listo para ngspice, con la misma carga inicial que usa el metodo rapido
  python3 total_vs_desfasado.py figuras --salida figuras
        dibuja con el metodo rapido
  python3 total_vs_desfasado.py figuras --dat carpeta_con_los_dat --salida figuras_ngspice
        dibuja LO MISMO con los .dat de ngspice
  python3 total_vs_desfasado.py compara --dat carpeta_con_los_dat
        tabla ngspice contra metodo rapido: frecuencia, amplitud, E/A y desfase de cada oscilador
"""
import argparse, os, re, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular")]
import numpy as np
import gen_ring
import rossler_rapido as rr
from redes import REDES

RC, T, FIN = "50Meg", 2.0, 0.1
JUNTOS = [(-0.1, -0.25, 0.1), (-0.09, -0.26, 0.1), (-0.11, -0.24, 0.1), (-0.1, -0.23, 0.1), (-0.08, -0.25, 0.1), (-0.09, -0.24, 0.1)]
CASOS = {}  # {(red, "total" o "desfasado"): [(x0, y0, z0) de cada oscilador, en volts]}
for _r in ("2", "3", "4", "5", "6u", "6b"): CASOS[_r, "total"] = JUNTOS[:REDES[_r][0]]          # cargas parecidas
CASOS["2", "desfasado"] = [(0.16, -0.02, -0.03), (0.17, 0.0, 0.21)]
CASOS["3", "desfasado"] = [(-0.24, -0.21, 0.05), (0.18, -0.07, 0.11), (-0.21, -0.26, 0.09)]
CASOS["4", "desfasado"] = [(0.29, 0.16, -0.18), (-0.17, 0.09, 0.09), (-0.04, 0.26, -0.21), (0.16, 0.27, 0.11)]
CASOS["5", "desfasado"] = [(0.26, -0.02, -0.29), (-0.24, -0.27, -0.25), (0.17, -0.15, -0.16), (0.22, 0.19, 0.04), (-0.15, 0.29, -0.05)]
CASOS["6u", "desfasado"] = [(-0.04, 0.24, -0.25), (-0.19, -0.02, 0.3), (0.06, 0.13, -0.03), (-0.12, 0.18, -0.24), (0.26, -0.01, 0.27), (0.23, -0.12, 0.28)]
CASOS["6b", "desfasado"] = [(-0.17, -0.16, -0.29), (0.25, -0.02, 0.26), (-0.24, -0.26, 0.21), (-0.22, -0.07, 0.08), (0.25, 0.23, 0.05), (-0.05, 0.27, 0.19)]
COLOR = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]     # los del digrafo de referencia
NOMBRE = {"2": "N = 2", "3": "N = 3", "4": "N = 4", "5": "N = 5, corregida", "6u": "N = 6, un sentido", "6b": "N = 6, ambos sentidos"}
h = np.radians([0, 60, 120, 180, 240, 300]); hexa = {i + 1: (np.cos(a), np.sin(a)) for i, a in enumerate(h)}
POS = {"2": {1: (-1, 0), 2: (1, 0)}, "3": {1: (0, 1), 2: (-1, -.7), 3: (1, -.7)}, "4": {1: (-1, 1), 2: (1, 1), 3: (-1, -1), 4: (1, -1)},
       "5": {1: (-1, 1), 2: (1, 1), 3: (-1, -1), 4: (1, -1), 5: (0, 0)}, "6u": hexa, "6b": hexa}
POS["5_anterior"] = POS["5"]; POS["6_anillo"] = hexa


def netlist(red, caso, modelos="models.lib", dat=None):
    N, top = REDES[red]
    s = gen_ring.build(N, R4="43k", Rc=RC, topology=top, tstop=f"{T:g}", models=modelos, outdat=dat, sweep="Rc", t0=T - 4 * FIN, save_last=FIN)
    for i, (x, y, z) in enumerate(CASOS[red, caso], 1):
        s, n = re.subn(rf"V\(x{i}\)=\S+ V\(y{i}\)=\S+ V\(z{i}\)=\S+", f"V(x{i})={x:g} V(y{i})={y:g} V(z{i})={z:g}", s); assert n == 1
    return s.replace(" - generado por gen_ring.py", f" - {red}, {caso} - generado por total_vs_desfasado.py", 1)


def simula(red, caso, T=T, dt=1e-5, metodo=None, X0=None):
    """t (M,) y X (M, N, 3) de los ultimos FIN segundos."""
    N = REDES[red][0]; X0 = np.array(CASOS[red, caso], float) if X0 is None else X0
    t, X = rr.simular([rr.leer_netlist(netlist(red, caso), N)], X0[None], T, dt=dt, guardar_desde=T - FIN, cada=max(1, round(1e-5 / dt)), metodo=metodo)
    return t, X[:, 0].astype(float)


def lee_dat(f, N):
    """.dat de ngspice (wrdata con wr_vecnames y wr_singlescale), llevado a paso parejo de 10 us."""
    with open(f) as q: nom = [v.lower() for v in q.readline().split()]
    a = np.loadtxt(f, skiprows=1); limpio = [re.sub(r"[v()]", "", v) for v in nom]
    t = np.arange(a[0, 0], a[-1, 0], 1e-5); return t, np.stack([np.interp(t, a[:, 0], a[:, limpio.index(f"{v}{i + 1}")]) for i in range(N) for v in "xyz"], -1).reshape(len(t), N, 3)


def mide(t, X):
    """Frecuencia de cada uno, desfase (grados del ciclo, respecto del 1; + = adelantado), turno (1 = pico alto cambiado respecto del 1) y E/A mayor."""
    N = X.shape[1]; x = X[..., 0] - X[..., 0].mean(0); f = np.array([rr.frecuencia(t, x[:, i]) for i in range(N)]); g = f.mean(); d = t[1] - t[0]
    n = int(round(np.floor((t[-1] - t[0]) * g / 2) * 2 / g / d)); w = np.hanning(n)
    F = lambda q: (x[:n] * (w * np.exp(-2j * np.pi * q * (t[:n] - t[0])))[:, None]).sum(0)
    S, H = F(g), F(g / 2); des = np.degrees(np.angle(S / S[0])); med = np.angle(H / H[0])
    turno = (np.cos(med - np.radians(des) / 2) < 0).astype(int)
    P = [(i, j) for i in range(1, N + 1) for j in range(i + 1, N + 1)]; return f, des, turno, rr.error_pares(X[:, None], P)[0].max()


def flechas(red):
    out = {}
    for e in REDES[red][1].split(","):
        a, b = map(int, re.split("[->]", e)); out[a, b] = "-" in e
    return [(a, b, d) for (a, b), d in out.items()]


# ------------------------------------------------------------------ dibujo
def dibuja_red(ax, red, R=.24, fs=8, nuevas=(), etiquetas=None, turno=None):
    from matplotlib.patches import Circle, FancyArrowPatch
    P = POS[red]; ptos = 72 * ax.get_position().width * ax.figure.get_size_inches()[0]
    ax.set(xlim=(-1.75, 1.75), ylim=(-1.45, 1.45), aspect="equal"); ax.axis("off")
    for a, b, doble in flechas(red):
        p, q = np.array(P[a], float), np.array(P[b], float); u = (q - p) / np.linalg.norm(q - p); nueva = (a, b) in nuevas
        ax.add_patch(FancyArrowPatch(p + u * R * 1.12, q - u * R * 1.12, arrowstyle="<|-|>" if doble else "-|>", mutation_scale=8, lw=1.8 if nueva else 1, color="#C2185B" if nueva else "#333333", shrinkA=0, shrinkB=0, zorder=1))
    for i, (x, y) in P.items():
        ax.add_patch(Circle((x, y), R, fc=COLOR[i - 1], ec="black", lw=.8, zorder=3)); ax.text(x, y, str(i), ha="center", va="center", fontsize=fs, zorder=4, color="black" if i in (2, 4, 5) else "white", fontweight="bold")
        if etiquetas:
            v = np.array([x, y], float); centro = np.linalg.norm(v) < .1
            q = v + (np.array([0, -.42]) if centro else np.array([0, .4 * (1 if y > .1 else -1)]) if abs(y) > .1 else np.array([.3 * np.sign(x), 0]))
            ax.text(*q, etiquetas[i - 1], ha="center" if abs(y) > .1 or centro else ("left" if x > 0 else "right"), va="center", fontsize=7, zorder=5, bbox=dict(fc="white", ec="none", pad=.4))


def ventana(t, X, ciclos=4):
    """Recorta 'ciclos' ciclos desde un cruce de subida del oscilador 1 que antecede a su pico alto."""
    x = X[:, 0, 0] - X[:, 0, 0].mean(); k = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]; p = [x[a:b].max() for a, b in zip(k[:-1], k[1:])]
    c = 2 + int(p[3] > p[2]); a, b = k[c], k[c + ciclos]; return (t[a:b] - t[a]) * 1e3, X[a:b]


def iguales(X):
    """Texto con los osciladores que quedan identicos entre si (E/A < 0,02), o vacio."""
    N = X.shape[1]; g = []
    for i in range(1, N + 1):
        for q in g:
            if rr.error_pares(X[:, None], [(q[0], i)])[0, 0] < .02: q.append(i); break
        else: g.append([i])
    y = lambda q: ", ".join(map(str, q[:-1])) + f" y {q[-1]}"; g = [y(q) for q in g if len(q) > 1]
    return "" if not g else "Iguales entre sí: " + "; ".join(g)


def grado(v): return "0°" if abs(v) < .5 else f"{v:+.0f}°".replace("-", "−")


TIT = {"total": "Sincronización total", "desfasado": "Sincronizados, pero desfasados"}


def pinta_senal(ax, tv, Xv, total):
    N = Xv.shape[1]
    for i in range(N): ax.plot(tv, Xv[:, i, 0], color=COLOR[i], lw=(1.2 + 1.1 * (N - 1 - i)) if total else 1.3, solid_capstyle="round")
    ax.margins(x=0); ax.set_ylim(-.42, .52)


def pinta_xy(ax, Xc, total):
    N = Xc.shape[1]
    for i in range(1, N): ax.plot(Xc[:, 0, 0], Xc[:, i, 0], color=COLOR[i], lw=(1.2 + 1.1 * (N - 1 - i)) if total else 1.1)
    ax.set(xlim=(-.42, .48), ylim=(-.42, .48), aspect="equal")


def estilo():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titlelocation": "left", "savefig.dpi": 300, "legend.frameon": False})
    coma = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−")); return plt, coma


def figura_red(red, datos, salida, fuente):
    plt, coma = estilo(); N = REDES[red][0]; fig = plt.figure(figsize=(7.2, 8.0)); G = fig.add_gridspec(3, 2, height_ratios=[1.15, 1, 1.25], left=.09, right=.98, top=.9, bottom=.065, hspace=.42, wspace=.2)
    fig.text(.09, .965, f"{NOMBRE[red]}: la misma red puede terminar de dos formas", fontsize=11, fontweight="bold")
    for c, caso in enumerate(("total", "desfasado")):
        t, X = datos[red, caso]; f, des, tur, E = mide(t, X); tv, Xv = ventana(t, X); tot = caso == "total"
        a = fig.add_subplot(G[0, c]); dibuja_red(a, red, etiquetas=None if tot else [("▲ " if k == 0 else "▼ ") + grado(v) for v, k in zip(des, tur)])
        a.set_title(TIT[caso], fontsize=10, loc="center", fontweight="bold", color="#00664B" if tot else "#A34700", pad=12)
        if not tot: a.text(.5, -.03, "▲ y ▼: hacen el pico alto en turnos distintos\nGrados: adelanto (+) o atraso (−) respecto del 1", transform=a.transAxes, ha="center", va="top", fontsize=7, color="#444444")
        a = fig.add_subplot(G[1, c]); pinta_senal(a, tv, Xv, tot); a.set(xlabel="tiempo (ms)"); a.set_title(f"Las {N} señales caen una sobre otra" if tot else "Mismo ritmo, pero no coinciden")
        if not tot and iguales(X): a.text(.99, .985, iguales(X), transform=a.transAxes, ha="right", va="top", fontsize=7, color="#444444")
        if not c: a.set_ylabel("x (V)")
        b = fig.add_subplot(G[2, c]); pinta_xy(b, Xv, tot); b.set(xlabel="x del oscilador 1 (V)"); b.set_title("Cada uno contra el 1: una línea recta" if tot else "Cada uno contra el 1: se abren lazos")
        if not c: b.set_ylabel("x de los demás (V)")
        for q in (a, b): q.xaxis.set_major_formatter(coma); q.yaxis.set_major_formatter(coma)
    for e in ("png",): fig.savefig(os.path.join(salida, f"total_vs_desfasado_{red}.{e}"))
    plt.close(fig); return fig


def figura_resumen(datos, salida):
    plt, coma = estilo(); R = [r for r in NOMBRE if (r, "total") in datos]; fig = plt.figure(figsize=(7.2, 1.35 * len(R) + .9)); alto = fig.get_size_inches()[1]
    G = fig.add_gridspec(len(R), 3, width_ratios=[.85, 1.5, 1.5], left=.02, right=.985, top=1 - .72 / alto, bottom=.45 / alto, hspace=.28, wspace=.16)
    for r, red in enumerate(R):
        a = fig.add_subplot(G[r, 0]); dibuja_red(a, red, R=.27, fs=7); a.set_title(NOMBRE[red], loc="center", pad=2, fontsize=9)
        for c, caso in enumerate(("total", "desfasado")):
            t, X = datos[red, caso]; tv, Xv = ventana(t, X); a = fig.add_subplot(G[r, c + 1]); pinta_senal(a, tv, Xv, c == 0); a.xaxis.set_major_formatter(coma); a.yaxis.set_major_formatter(coma)
            if r == 0: a.set_title(TIT[caso], loc="center", fontsize=10, fontweight="bold", color=("#00664B", "#A34700")[c], pad=12)
            if r == len(R) - 1: a.set_xlabel("tiempo (ms)")
            else: a.set_xticklabels([])
            if c == 0: a.set_ylabel("x (V)", labelpad=1)
            else: a.set_yticklabels([])
    fig.savefig(os.path.join(salida, "resumen_total_vs_desfasado.png")); plt.close(fig); return fig


def figura_conexiones(salida):
    plt, _ = estilo(); fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.35)); fig.subplots_adjust(left=.01, right=.99, top=.8, bottom=.13, wspace=.03)
    for a, r, t, n, p in zip(ax, ("5_anterior", "5", "6u", "6b"), ("N = 5, como estaba", "N = 5, corregida", "N = 6, un sentido", "N = 6, ambos sentidos"), ((), ((5, 3), (5, 4)), (), ()),
                             ("3 y 4 reciben una señal", "todos reciben dos señales", "cada uno recibe dos señales", "cada uno recibe cuatro señales")):
        dibuja_red(a, r, nuevas=n); a.set_title(t, loc="center", fontweight="bold"); a.text(.5, -.05, p, transform=a.transAxes, ha="center", va="top", fontsize=7)
    fig.savefig(os.path.join(salida, "conexiones_corregidas.png")); plt.close(fig); return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("que", choices=["circuitos", "figuras", "compara"]); ap.add_argument("--salida", default="."); ap.add_argument("--dat"); a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True); nombre = lambda r, c: f"red{r}_{c}"
    if a.que == "circuitos":
        mod = os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models.lib"), a.salida).replace(os.sep, "/")
        for r, c in CASOS: open(os.path.join(a.salida, nombre(r, c) + ".cir"), "w", encoding="utf-8").write(netlist(r, c, mod, nombre(r, c) + ".dat"))
        print(len(CASOS), "circuitos en", a.salida); sys.exit()
    D, falta = {}, []
    for r, c in CASOS:
        f = os.path.join(a.dat or "", nombre(r, c) + ".dat")
        if a.dat and not os.path.exists(f): falta.append(f); continue
        D[r, c] = lee_dat(f, REDES[r][0]) if a.dat else simula(r, c)
    if falta: print("faltan por correr en ngspice:", *falta, sep="\n  ")
    if a.que == "compara":
        if not a.dat: sys.exit("compara necesita --dat")
        print(f"{'caso':18s} {'f ngspice':>10s} {'f rapido':>9s} {'E/A ng':>7s} {'E/A ra':>7s}  desfase por oscilador, ngspice | rapido")
        for (r, c), q in D.items():
            A, B = mide(*q), mide(*simula(r, c)); s = lambda m: " ".join(("▲" if k == 0 else "▼") + grado(v) for v, k in zip(m[1], m[2]))
            print(f"{nombre(r, c):18s} {A[0].mean():10.2f} {B[0].mean():9.2f} {A[3]:7.3f} {B[3]:7.3f}  {s(A)} | {s(B)}")
    else:
        for r in NOMBRE:
            if (r, "total") in D and (r, "desfasado") in D: figura_red(r, D, a.salida, "")
        figura_resumen(D, a.salida); figura_conexiones(a.salida)
