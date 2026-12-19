#!/usr/bin/env python3
"""
lyapunov.py - Mayor exponente de Lyapunov (lambda_max) a partir de series temporales.

Método de Rosenstein, Collins y De Luca (1993), "A practical method for calculating
largest Lyapunov exponents from small data sets":
  1. Se reconstruye el espacio de fase:
       - con las variables medidas (x, y, z) si están disponibles (simulación ngspice), o
       - con coordenadas de retardo de una sola señal (experimento: p. ej. solo y):
         X(t) = [s(t), s(t+tau), ..., s(t+(m-1)tau)].
  2. Para cada punto se busca su vecino más cercano que NO sea temporalmente cercano
     (ventana de Theiler ~ 1 período), para no confundir vecindad con la misma órbita.
  3. Se sigue la distancia d_j(k) entre ambos a lo largo de k pasos y se promedia
     y(k) = < ln d_j(k) >.
  4. En la zona lineal, y(k) ~ lambda * k*dt + const  ->  la pendiente es lambda_max.

Interpretación:
  lambda > 0  (claramente, con la curva subiendo y luego saturando)  -> caos
  lambda ~ 0                                                       -> régimen periódico
  Se reporta en 1/s y en "por ciclo" (lambda * T): esto último es comparable entre
  circuitos con distinta frecuencia y con el sistema de Rössler matemático.

Formato de entrada: texto con columnas  t  x1 y1 z1  [x2 y2 z2 ...]
(lo que escriben los netlists de este proyecto con wrdata; la primera fila puede ser
 el encabezado). También sirve un CSV con esas columnas.

Ejemplos:
  python lyapunov.py roessler_1osc.dat                       # oscilador individual, (x,y,z)
  python lyapunov.py anillos/n3.dat --osc 2                  # oscilador 2 de un anillo
  python lyapunov.py anillos/n3.dat --osc all                # todo el sistema acoplado (3N dim)
  python lyapunov.py medicion.csv --var y --embed 3          # una sola señal, retardos
  python lyapunov.py roessler_1osc.dat --fit 0.5 4           # ventana de ajuste en períodos
  python lyapunov.py --test                                  # valida con el Rössler matemático
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree


# ----------------------------------------------------------------------------- lectura
def load_series(path, skip=0.0):
    """Devuelve t (uniforme) y la matriz de datos (columnas = variables)."""
    with open(path, encoding="utf-8", errors="replace") as f:
        first = f.readline()
    delim = "," if first.count(",") > 0 else None
    has_header = any(c.isalpha() for c in first.replace("e", "").replace("E", ""))
    d = np.loadtxt(path, delimiter=delim, skiprows=1 if has_header else 0, ndmin=2)
    t, D = d[:, 0], d[:, 1:]
    m = t >= skip
    t, D = t[m], D[m]
    # ngspice guarda con paso variable: se remuestrea a paso uniforme (mediana del paso)
    dt = float(np.median(np.diff(t)))
    if np.max(np.abs(np.diff(t) - dt)) > 1e-3 * dt:
        tu = np.arange(t[0], t[-1], dt)
        D = np.column_stack([np.interp(tu, t, D[:, k]) for k in range(D.shape[1])])
        t = tu
    return t, D


# ------------------------------------------------------------------ parámetros de la serie
def mean_period(s, dt):
    """Período medio por cruces ascendentes por la media."""
    s = s - s.mean()
    up = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
    if len(up) < 3:
        return None
    return float(np.mean(np.diff(up))) * dt


def ami_delay(s, max_lag, bins=32):
    """Retardo = primer mínimo de la información mutua promedio (Fraser y Swinney)."""
    s = (s - s.min()) / (np.ptp(s) + 1e-30)
    idx = np.minimum((s * bins).astype(int), bins - 1)
    prev = None
    for lag in range(1, max_lag):
        a, b = idx[:-lag], idx[lag:]
        pab = np.histogram2d(a, b, bins=bins, range=[[0, bins], [0, bins]])[0]
        pab /= pab.sum()
        pa, pb = pab.sum(1), pab.sum(0)
        nz = pab > 0
        mi = np.sum(pab[nz] * np.log(pab[nz] / (pa[:, None] * pb[None, :])[nz]))
        if prev is not None and mi > prev:
            return lag - 1
        prev = mi
    return max_lag // 4


def embed(s, m, tau):
    n = len(s) - (m - 1) * tau
    return np.column_stack([s[k * tau: k * tau + n] for k in range(m)])


# ------------------------------------------------------------------------- Rosenstein
def rosenstein(X, dt, theiler, kmax, nref=4000, seed=0, q=1):
    """Curva <ln d(k)> (k = 0..kmax-1, cada q muestras) y nivel de saturación.
    Los vecinos se buscan con la resolución completa; la divergencia se sigue cada q muestras."""
    X = (X - X.mean(0)) / X.std(0)                  # misma escala en cada eje
    n = len(X) - kmax * q
    if n < 10 * theiler:
        raise RuntimeError("Serie demasiado corta para el horizonte pedido: simula más tiempo o baja --horizonte")
    tree = cKDTree(X[:n])
    rng = np.random.default_rng(seed)
    refs = rng.choice(n, size=min(nref, n), replace=False)
    # varios candidatos por punto para saltarse los vecinos temporales
    dist, nb = tree.query(X[refs], k=30)
    pairs = []
    for r, dr, nr in zip(refs, dist, nb):
        ok = (np.abs(nr - r) > theiler) & (dr > 0)
        if np.any(ok):
            pairs.append((r, nr[np.argmax(ok)]))
    if len(pairs) < 50:
        raise RuntimeError("Muy pocos pares de vecinos: la serie es demasiado corta o la ventana de Theiler muy grande")
    P = np.array(pairs)
    ks = np.arange(kmax) * q
    S = np.zeros(kmax); C = np.zeros(kmax)
    for c in range(0, len(P), 500):                 # por bloques para no usar mucha memoria
        p = P[c:c + 500]
        d = np.linalg.norm(X[p[:, 0, None] + ks] - X[p[:, 1, None] + ks], axis=2)
        with np.errstate(divide="ignore"):
            L = np.log(d)
        ok = np.isfinite(L)
        S += np.where(ok, L, 0).sum(0); C += ok.sum(0)
    # saturación: <ln d> entre puntos tomados al azar en el atractor (trayectorias sin relación)
    a, b = rng.choice(n, 20000), rng.choice(n, 20000)
    ysat = float(np.mean(np.log(np.linalg.norm(X[a] - X[b], axis=1) + 1e-30)))
    return ks * dt, S / np.maximum(C, 1), len(P), ysat


def auto_fit_window(tk, y, T, ysat):
    """Zona lineal: desde ~0,5 períodos hasta que la curva recorre el 60 % del camino
    hacia la saturación (o hasta el final si no llega)."""
    i0 = int(np.searchsorted(tk, 0.5 * T))
    target = y[i0] + 0.6 * (min(np.max(y), ysat) - y[i0])
    hit = np.where(y >= target)[0]
    hit = hit[hit > i0 + 5]
    i1 = int(hit[0]) if len(hit) else len(tk) - 1
    return i0, max(i1, i0 + int(2 * T / (tk[1] - tk[0])))


def fit(tk, y, i0, i1):
    A = np.vstack([tk[i0:i1 + 1], np.ones(i1 - i0 + 1)]).T
    (lam, b), res, *_ = np.linalg.lstsq(A, y[i0:i1 + 1], rcond=None)
    yhat = A @ [lam, b]
    ss = np.sum((y[i0:i1 + 1] - yhat) ** 2)
    r2 = 1 - ss / np.sum((y[i0:i1 + 1] - y[i0:i1 + 1].mean()) ** 2)
    return float(lam), float(b), float(r2)


def lyapunov(X, dt, s_period, fit_periods=None, horizon_periods=40, nref=4000, seed=0, pts_per_period=40):
    """Calcula lambda_max. s_period: señal usada para estimar el período."""
    T = mean_period(s_period, dt)
    if T is None:
        raise RuntimeError("No se pudo estimar el período (¿la señal oscila?)")
    # se decima a ~pts_per_period muestras por período: no cambia lambda y acelera mucho
    q = max(1, int(T / dt / pts_per_period))
    theiler = int(round(T / dt))
    kmax = int(round(horizon_periods * T / dt / q))
    tk, y, npairs, ysat = rosenstein(X, dt, theiler, kmax, nref, seed, q)

    # ¿la curva se estanca lejos de la saturación? -> órbita periódica (vecinos en la misma órbita)
    tail = tk >= 0.6 * tk[-1]
    slope_tail = np.polyfit(tk[tail], y[tail], 1)[0]
    stuck = (y[-1] < ysat - 2.0) and (slope_tail * T < 0.02)

    if fit_periods:
        i0 = int(np.searchsorted(tk, fit_periods[0] * T))
        i1 = int(np.searchsorted(tk, fit_periods[1] * T)) - 1
    else:
        i0, i1 = auto_fit_window(tk, y, T, ysat)
    lam, b, r2 = fit(tk, y, i0, i1)
    # robustez: pendiente con la ventana corrida ±20 %
    lams = []
    for f0, f1 in [(0.8, 0.8), (1.2, 1.2), (0.8, 1.2), (1.2, 0.8)]:
        j0 = max(1, int(i0 * f0)); j1 = min(len(tk) - 1, max(j0 + 5, int(i1 * f1)))
        lams.append(fit(tk, y, j0, j1)[0])
    res = dict(lambda_1_s=lam, lambda_por_ciclo=lam * T, periodo_s=T, frecuencia_Hz=1 / T,
               incertidumbre_1_s=float(np.std(lams + [lam])), r2_ajuste=r2,
               ventana_ajuste_periodos=[tk[i0] / T, tk[i1] / T],
               ln_d_inicial=float(y[0]), ln_d_final=float(y[-1]), ln_d_saturacion=ysat,
               pendiente_final_por_ciclo=float(slope_tail * T),
               estancada_lejos_de_saturacion=bool(stuck), pares=npairs, dt_datos_s=dt, paso_divergencia_s=dt * q)
    if stuck:
        res["lambda_1_s"] = 0.0
        res["lambda_por_ciclo"] = 0.0
        res["nota"] = ("La divergencia se estanca muy por debajo del tamaño del atractor: los vecinos "
                       "están en la misma órbita periódica y solo crece el ruido numérico. lambda = 0.")
    return res, (tk, y, i0, i1, b, ysat)


def verdict(res):
    if res.get("estancada_lejos_de_saturacion"):
        return "periódico / no caótico (lambda = 0)"
    err = res["incertidumbre_1_s"] * res["periodo_s"]
    if res["lambda_por_ciclo"] < max(0.02, 3 * err):
        return "periódico / no caótico (lambda ~ 0)"
    return "CAÓTICO (lambda > 0)"


# -------------------------------------------------------------------------- gráficos
def plot(res, curve, Xshow, title, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    tk, y, i0, i1, b, ysat = curve
    T = res["periodo_s"]
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#999", "xtick.color": "#666", "ytick.color": "#666"})
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.5, 1]})
    a = ax[0]
    a.plot(tk / T, y, color="#257de0", lw=1.6, label="⟨ln d(k)⟩")
    stuck = res.get("estancada_lejos_de_saturacion")
    if not stuck:
        xf = tk[i0:i1 + 1]
        a.plot(xf / T, res["lambda_1_s"] * xf + b, color="#f47230", lw=2.2,
               label=f"ajuste: λ = {res['lambda_1_s']:.0f} 1/s = {res['lambda_por_ciclo']:.3f} por ciclo")
        a.axvspan(tk[i0] / T, tk[i1] / T, color="#f47230", alpha=.08, lw=0)
    else:
        a.plot([], [], " ", label="se estanca lejos de la saturación: órbita periódica, λ = 0")
    a.axhline(ysat, color="#999", lw=1, ls="--")
    a.text(tk[-1] / T, ysat, "saturación (tamaño del atractor)", ha="right", va="bottom", color="#666", fontsize=8)
    a.set_xlabel("tiempo transcurrido (períodos)")
    a.set_ylabel("⟨ln distancia⟩")
    a.set_title("Divergencia de trayectorias vecinas (Rosenstein)", loc="left", fontsize=10)
    a.legend(frameon=False, loc="center right" if stuck else "lower right")
    a = ax[1]
    a.plot(Xshow[:, 0], Xshow[:, 1], lw=.25, color="#257de0")
    a.set_title("Espacio de fase usado (2 primeras coordenadas)", loc="left", fontsize=10)
    fig.suptitle(f"{title}   →   {verdict(res)}", x=0.06, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    plt.close(fig)


# ---------------------------------------------------------------- prueba de validación
def self_test():
    """Rössler matemático (a=b=0,2, c=5,7): lambda_max ≈ 0,071 por unidad de tiempo
    (≈ 0,43 por ciclo). Con c=4 el sistema es período 2 (lambda = 0)."""
    from scipy.integrate import solve_ivp

    def ross(t, u, a, b, c):
        x, y, z = u
        return [-y - z, x + a * y, b + z * (x - c)]
    out = {}
    for c, ref in [(5.7, 0.0714), (4.0, 0.0)]:
        dt = 0.02
        t = np.arange(0, 3000, dt)
        sol = solve_ivp(ross, (0, t[-1]), [1, 1, 0], t_eval=t, args=(0.2, 0.2, c), rtol=1e-9, atol=1e-11)
        X = sol.y.T[int(200 / dt):]
        res, _ = lyapunov(X, dt, X[:, 0])
        out[c] = res["lambda_1_s"]
        print(f"Rössler c={c}: lambda = {res['lambda_1_s']:.4f} (referencia {ref})  -> {verdict(res)}")
    ok = abs(out[5.7] - 0.0714) < 0.015 and abs(out[4.0]) < 0.01
    print("VALIDACIÓN:", "OK" if ok else "REVISAR")
    return ok


# ------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archivo", nargs="?")
    ap.add_argument("--osc", default="1", help="oscilador a analizar (1, 2, ...) o 'all' para el sistema completo")
    ap.add_argument("--var", choices=["x", "y", "z"], default=None,
                    help="usar UNA sola señal con coordenadas de retardo (como en un experimento)")
    ap.add_argument("--embed", type=int, default=3, help="dimensión de inmersión m (con --var)")
    ap.add_argument("--tau", type=int, default=None, help="retardo en muestras (con --var; por defecto: información mutua)")
    ap.add_argument("--skip", type=float, default=0.1, help="transitorio a descartar (s)")
    ap.add_argument("--fit", type=float, nargs=2, metavar=("INI", "FIN"), help="ventana de ajuste en períodos")
    ap.add_argument("--horizonte", type=float, default=40, help="períodos durante los que se sigue la divergencia")
    ap.add_argument("--nref", type=int, default=4000, help="puntos de referencia (más = menos ruido, más lento)")
    ap.add_argument("--titulo", default=None)
    ap.add_argument("-o", "--out", default=None, help="prefijo de salida (por defecto, el nombre del archivo)")
    ap.add_argument("--test", action="store_true", help="validar con el sistema de Rössler matemático")
    a = ap.parse_args()

    if a.test:
        sys.exit(0 if self_test() else 1)
    if not a.archivo:
        ap.error("falta el archivo de datos (o usa --test)")

    t, D = load_series(a.archivo, a.skip)
    dt = t[1] - t[0]
    nosc = D.shape[1] // 3
    if a.osc == "all":
        cols = list(range(3 * nosc))
        label = f"sistema completo ({nosc} osciladores, {3*nosc} dim)"
    else:
        i = int(a.osc)
        if not 1 <= i <= max(nosc, 1):
            sys.exit(f"--osc debe estar entre 1 y {nosc}")
        cols = [3 * (i - 1), 3 * (i - 1) + 1, 3 * (i - 1) + 2]
        label = f"oscilador {i}"
    s_period = D[:, cols[0]]                         # x del (primer) oscilador
    if a.var:
        s = D[:, cols["xyz".index(a.var)]]
        T = mean_period(s, dt)
        tau = a.tau or ami_delay(s, max(4, int(T / dt)))
        X = embed(s, a.embed, tau)
        label += f", solo {a.var} con retardos (m={a.embed}, tau={tau} muestras = {tau*dt*1e6:.0f} µs)"
        s_period = s[:len(X)]
    else:
        X = D[:, cols]
        label += ", variables (x, y, z)" if len(cols) == 3 else ""

    res, curve = lyapunov(X, dt, s_period, a.fit, a.horizonte, a.nref)
    res["regimen"] = verdict(res)
    res["datos"] = os.path.basename(a.archivo)
    res["analisis"] = label
    out = a.out or os.path.splitext(a.archivo)[0] + (f"_osc{a.osc}" if a.osc != "1" else "") + (f"_{a.var}" if a.var else "")
    json.dump(res, open(out + "_lyapunov.json", "w"), indent=2, ensure_ascii=False)
    plot(res, curve, X[: int(40 * res["periodo_s"] / dt)], a.titulo or f"{res['datos']} · {label}", out + "_lyapunov.png")

    print(f"Datos: {res['datos']}  ({label})")
    print(f"  período medio        : {res['periodo_s']*1e3:.3f} ms  ({res['frecuencia_Hz']:.1f} Hz)")
    if res.get("estancada_lejos_de_saturacion"):
        print("  lambda_max           : 0 1/s")
    else:
        print(f"  lambda_max           : {res['lambda_1_s']:.1f} ± {res['incertidumbre_1_s']:.1f} 1/s")
    print(f"  lambda_max por ciclo : {res['lambda_por_ciclo']:.4f}")
    print(f"  ajuste               : {res['ventana_ajuste_periodos'][0]:.2f}–{res['ventana_ajuste_periodos'][1]:.2f} períodos, R² = {res['r2_ajuste']:.3f}")
    if res.get("nota"):
        print("  nota:", res["nota"])
    print(f"  => {res['regimen']}")
    print(f"  gráfico: {out}_lyapunov.png   datos: {out}_lyapunov.json")


if __name__ == "__main__":
    main()
