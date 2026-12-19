#!/usr/bin/env python3
"""
analyze_st.py - Análisis espacio-temporal de N osciladores acoplados.

Entrada: archivo de wrdata con columnas  t, x1, y1, z1, x2, y2, z2, ...  (paso uniforme;
gen_ring.py ya lo deja así con 'linearize'). Sirve igual para datos experimentales
si se guardan en ese formato (un canal por variable, misma base de tiempo).

Qué mide
  1. Diagrama espacio-tiempo: y_i(t) como imagen (fila = oscilador i, columna = tiempo).
  2. Sincronización completa (amplitud): e_ij(t) = |X_i(t) - X_j(t)|, con X = (x,y,z).
     Se reporta el error medio entre vecinos, normalizado por la amplitud RMS del
     atractor:  E_norm = <e>/A.  ~0 -> sincronización idéntica.
  3. Sincronización de fase: fase phi_i(t) = arg(señal analítica de x_i) (transformada
     de Hilbert). Con ella se calculan
       - frecuencia media f_i = (phi_i(T) - phi_i(0)) / (2 pi T),
       - diferencias de fase entre vecinos dphi_ij(t),
       - PLV_ij = |< exp(i dphi_ij) >|  (1 = fase bloqueada, 0 = sin relación),
       - parámetro de orden de Kuramoto R(t) = | (1/N) sum_i exp(i phi_i) |.
  4. Correlación de y_i (Pearson a desfase cero) y desfase de máxima correlación cruzada.

Uso:
  python analyze_st.py ring6.dat --skip 0.2 --topology ring --title "N=6" -o ring6
  -> ring6_st.png  y  ring6_metrics.json
"""
import argparse
import json

import numpy as np
from scipy.signal import hilbert, correlate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load(path, skip):
    d = np.loadtxt(path, skiprows=1, ndmin=2)
    t = d[:, 0]
    m = t >= skip
    t, d = t[m], d[m]
    N = (d.shape[1] - 1) // 3
    X = d[:, 1:].reshape(len(t), N, 3)          # X[k, i, (x,y,z)]
    dt = np.median(np.diff(t))
    if np.max(np.abs(np.diff(t) - dt)) > 1e-3 * dt:   # paso no uniforme -> remuestrear
        tu = np.arange(t[0], t[-1], dt)
        X = np.stack([[np.interp(tu, t, X[:, i, v]) for v in range(3)] for i in range(N)]).transpose(2, 0, 1)
        t = tu
    return t, X


def pairs_of(N, topology):
    if topology == "ring":
        P = [(i, (i + 1) % N) for i in range(N)]
        return list(dict.fromkeys(tuple(sorted(p)) for p in P if p[0] != p[1]))
    return [(i, j) for i in range(N) for j in range(i + 1, N)]


def analyze(t, X, topology="ring"):
    N = X.shape[1]
    dt = t[1] - t[0]
    T = t[-1] - t[0]
    P = pairs_of(N, topology)
    allP = [(i, j) for i in range(N) for j in range(i + 1, N)]

    # amplitud de referencia: RMS de |X - media temporal|, promedio sobre osciladores
    A = np.sqrt(np.mean(np.sum((X - X.mean(0)) ** 2, axis=2)))
    e = {p: np.linalg.norm(X[:, p[0]] - X[:, p[1]], axis=1) for p in allP}
    E_t = np.mean([e[p] for p in P], axis=0)

    # fases (Hilbert sobre x sin media)
    phi = np.unwrap(np.angle(hilbert(X[:, :, 0] - X[:, :, 0].mean(0), axis=0)), axis=0)
    # se recorta 5% en cada extremo para evitar efectos de borde de Hilbert
    c = slice(int(0.05 * len(t)), int(0.95 * len(t)))
    tc, phc = t[c], phi[c]
    freq = (phc[-1] - phc[0]) / (2 * np.pi * (tc[-1] - tc[0]))
    dphi = {p: phc[:, p[1]] - phc[:, p[0]] for p in allP}
    plv = {p: float(np.abs(np.mean(np.exp(1j * dphi[p])))) for p in allP}
    slip = {p: float(np.abs(dphi[p][-1] - dphi[p][0]) / (2 * np.pi)) for p in allP}  # ciclos deslizados
    R_t = np.abs(np.mean(np.exp(1j * phc), axis=1))

    Y = X[:, :, 1]
    C = np.corrcoef(Y.T)
    lags = {}
    for p in P:
        a = Y[:, p[0]] - Y[:, p[0]].mean()
        b = Y[:, p[1]] - Y[:, p[1]].mean()
        nmax = int(2 / np.mean(freq) / dt)           # busca en ±2 periodos
        cc = correlate(b, a, mode="full", method="fft")
        mid = len(a) - 1
        w = cc[mid - nmax: mid + nmax + 1]
        k = np.argmax(w) - nmax
        lags[p] = (k * dt, float(w.max() / (np.linalg.norm(a) * np.linalg.norm(b))))

    def key(p):
        return f"{p[0]+1}-{p[1]+1}"
    metrics = {
        "N": N, "topologia": topology, "duracion_analizada_s": round(float(T), 4),
        "amplitud_rms_V": round(float(A), 4),
        "E_norm_vecinos": round(float(E_t.mean() / A), 4),
        "frecuencia_media_Hz": [round(float(f), 2) for f in freq],
        "dispersion_frecuencias_Hz": round(float(np.ptp(freq)), 3),
        "Kuramoto_R_medio": round(float(R_t.mean()), 4),
        "Kuramoto_R_std": round(float(R_t.std()), 4),
        "PLV_vecinos": {key(p): round(plv[p], 4) for p in P},
        "desfase_medio_vecinos_rad": {key(p): round(float(np.angle(np.mean(np.exp(1j * dphi[p])))), 3) for p in P},
        "deslizamientos_de_fase_ciclos": {key(p): round(slip[p], 2) for p in P},
        "correlacion_y_vecinos": {key(p): round(float(C[p]), 4) for p in P},
        "lag_max_corr_vecinos_ms": {key(p): round(lags[p][0] * 1e3, 3) for p in P},
    }
    series = dict(E_t=E_t, R_t=R_t, tc=tc, dphi=dphi, plv=plv, P=P, allP=allP, C=C, A=A)
    return metrics, series


def plot(t, X, m, s, title, out, window_ms=25):
    N = X.shape[1]
    ink, ink2 = "#191919", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#999", "xtick.color": ink2, "ytick.color": ink2,
                         "axes.labelcolor": ink, "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 9))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.05, 1, 1], hspace=.5, wspace=.32)
    fig.suptitle(title, x=0.06, ha="left", fontsize=12, color=ink)

    # (a) espacio-tiempo, ventana final
    ax = fig.add_subplot(gs[0, :2])
    w = t >= t[-1] - window_ms * 1e-3
    Y = X[w, :, 1].T
    lim = np.abs(Y).max()
    im = ax.imshow(Y, aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim, interpolation="nearest",
                   extent=[t[w][0] * 1e3, t[w][-1] * 1e3, N + .5, .5])
    ax.set_yticks(range(1, N + 1)); ax.set_ylabel("oscilador i")
    ax.set_xlabel("t (ms)"); ax.set_title("(a) Espacio-tiempo: y_i(t), últimos %d ms" % window_ms, loc="left", fontsize=10)
    cb = fig.colorbar(im, ax=ax, pad=.01); cb.set_label("y (V)")

    # (b) series y_i superpuestas (misma ventana, 5 ms) para ver desfases
    ax = fig.add_subplot(gs[0, 2])
    w2 = t >= t[-1] - 5e-3
    cols = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
    for i in range(N):
        ax.plot(t[w2] * 1e3, X[w2, i, 1], lw=1.2, color=cols[i % 8], label=f"y{i+1}")
    ax.set_xlabel("t (ms)"); ax.set_title("(b) y_i(t), últimos 5 ms", loc="left", fontsize=10)
    ax.legend(fontsize=7, ncol=2, frameon=False, loc="upper right")

    # (c) error de sincronización normalizado
    # promedio móvil de ~5 periodos: E(t) y R(t) oscilan dentro de cada ciclo
    nw = max(1, int(5 / np.mean(m["frecuencia_media_Hz"]) / (t[1] - t[0])))
    sm = lambda v: np.convolve(v, np.ones(nw) / nw, mode="same")
    ax = fig.add_subplot(gs[1, 0])
    ax.plot(t * 1e3, s["E_t"] / s["A"], lw=.3, color="#c9dcf5")
    ax.plot(t[nw:-nw] * 1e3, sm(s["E_t"] / s["A"])[nw:-nw], lw=1.6, color="#257de0")
    ax.set_title(f"(c) Error de sincronización E/A   (media {m['E_norm_vecinos']:.3f})", loc="left", fontsize=10)
    ax.set_xlabel("t (ms)"); ax.set_ylim(bottom=0)

    # (d) Kuramoto
    ax = fig.add_subplot(gs[1, 1])
    ax.plot(s["tc"] * 1e3, s["R_t"], lw=.3, color="#c9dcf5")
    ax.plot(s["tc"][nw:-nw] * 1e3, sm(s["R_t"])[nw:-nw], lw=1.6, color="#257de0")
    ax.set_ylim(0, 1.05); ax.set_xlabel("t (ms)")
    ax.set_title(f"(d) Orden de Kuramoto R   (media {m['Kuramoto_R_medio']:.3f})", loc="left", fontsize=10)

    # (e) diferencias de fase entre vecinos (envueltas a [-pi, pi])
    ax = fig.add_subplot(gs[1, 2])
    for k, p in enumerate(s["P"]):
        d = np.angle(np.exp(1j * s["dphi"][p]))
        ax.plot(s["tc"] * 1e3, d, ".", ms=.6, color=cols[k % 8], label=f"{p[0]+1}-{p[1]+1}")
    ax.set_ylim(-np.pi, np.pi); ax.set_yticks([-np.pi, 0, np.pi]); ax.set_yticklabels(["-π", "0", "π"])
    ax.set_xlabel("t (ms)"); ax.set_title("(e) Δφ entre vecinos", loc="left", fontsize=10)
    ax.legend(fontsize=7, ncol=3, frameon=False, markerscale=8, loc="lower right")

    # (f) PLV matrix
    ax = fig.add_subplot(gs[2, 0])
    M = np.eye(N)
    for p in s["allP"]:
        M[p] = M[p[::-1]] = s["plv"][p]
    im = ax.imshow(M, vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(N)); ax.set_xticklabels(range(1, N + 1)); ax.set_yticks(range(N)); ax.set_yticklabels(range(1, N + 1))
    ax.set_title("(f) Bloqueo de fase (PLV)", loc="left", fontsize=10)
    for i in range(N):
        for j in range(N):
            ax.text(j, i, f"{M[i,j]:.2f}", ha="center", va="center", fontsize=7, color="white" if M[i, j] > .6 else ink)

    # (g) correlación
    ax = fig.add_subplot(gs[2, 1])
    im = ax.imshow(s["C"], vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(N)); ax.set_xticklabels(range(1, N + 1)); ax.set_yticks(range(N)); ax.set_yticklabels(range(1, N + 1))
    ax.set_title("(g) Correlación de y (desfase 0)", loc="left", fontsize=10)
    for i in range(N):
        for j in range(N):
            ax.text(j, i, f"{s['C'][i,j]:.2f}", ha="center", va="center", fontsize=7, color="white" if abs(s['C'][i, j]) > .6 else ink)

    # (h) frecuencias medias
    ax = fig.add_subplot(gs[2, 2])
    f = m["frecuencia_media_Hz"]
    ax.bar(range(1, N + 1), f, color="#257de0", width=.6)
    lo, hi = min(f), max(f)
    ax.set_ylim(lo - max(1, (hi - lo)) * 1.5, hi + max(1, (hi - lo)) * 1.5)
    ax.set_xticks(range(1, N + 1)); ax.set_xlabel("oscilador i"); ax.set_ylabel("Hz")
    ax.set_title("(h) Frecuencia media", loc="left", fontsize=10)
    fig.savefig(out, dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dat")
    ap.add_argument("--skip", type=float, default=0.2, help="transitorio a descartar (s)")
    ap.add_argument("--topology", choices=["ring", "all"], default="ring")
    ap.add_argument("--title", default="")
    ap.add_argument("--window-ms", type=float, default=25)
    ap.add_argument("-o", "--out", required=True, help="prefijo de salida")
    a = ap.parse_args()
    t, X = load(a.dat, a.skip)
    m, s = analyze(t, X, a.topology)
    json.dump(m, open(a.out + "_metrics.json", "w"), indent=2, ensure_ascii=False)
    plot(t, X, m, s, a.title, a.out + "_st.png", a.window_ms)
    print(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
