#!/usr/bin/env python3
"""
caos_error.py - Error entre ngspice y el metodo rapido cuando hay caos (un oscilador).

  1. Punto a punto: el metodo rapido parte del estado de ngspice en 40 momentos distintos y se mide como crece la diferencia.
     Control: ngspice con paso de 10 us contra ngspice con paso de 5 us, partiendo tambien del mismo estado.
  2. De forma: frecuencia, amplitud, exponente de Lyapunov y altura de los picos en 2,5 s de cada uno.

  python3 caos_error.py --salida ../../03_exponente_lyapunov/resultados/csv
"""
import argparse, csv, os, re, subprocess, sys, tempfile
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.interpolate import CubicSpline
import gen_ring, caos, lyapunov, ngspice_pares as ng
import rossler_rapido as rr

R4S, H = (30700, 35000, 35500, 36000, 43000), 1e-5


def ngspice(R4, X0, T, desde=0.0, paso="10u", uic=False):
    """t y (M, 3), con interpolacion cubica a 10 us (la lineal erraria 0,2 mV)."""
    s = gen_ring.build(1, R4=str(R4), sweep="R4", tstop=f"{T:g}", models=ng.MODELOS); x, y, z = X0
    s, n = re.subn(r"V\(x1\)=\S+ V\(y1\)=\S+ V\(z1\)=\S+", f"V(x1)={x:.12g} V(y1)={y:.12g} V(z1)={z:.12g}", s); assert n == 1
    s = re.sub(r"(?ms)^\.control.*?^\.endc[^\n]*", "", s); s = re.sub(r"(?im)^\.(tran|save|probe|end)\b.*$", "", s) + f"\n.save v(x1) v(y1) v(z1)\n.tran {paso} {T:g} {desde:g} {paso}{' uic' if uic else ''}\n.end\n"
    with tempfile.TemporaryDirectory() as d:
        open(d + "/a.cir", "w").write(s); subprocess.run(["ngspice", "-b", "-r", "a.raw", "a.cir"], cwd=d, capture_output=True); b = open(d + "/a.raw", "rb").read()
    i = b.index(b"Binary:\n") + 8; h = b[:i].decode("latin1"); nv, M = (int(re.search(rf"No\. {w}: *(\d+)", h).group(1)) for w in ("Variables", "Points")); nom = [re.sub(r"[v()]", "", q.lower()) for q in re.findall(r"(?m)^\t\d+\t(\S+)\t", h)]
    a = np.frombuffer(b, "<f8", nv * M, i).reshape(M, nv); k = np.r_[True, np.diff(a[:, 0]) > 1e-12]; a = a[k]; t = np.arange(np.ceil(a[0, 0] / H - 1e-6), np.floor(a[-1, 0] / H + 1e-6)) * H
    return t, CubicSpline(a[:, 0], a[:, [nom.index(c) for c in ("x1", "y1", "z1")]])(t)


def forma(t, X):
    """Frecuencia, pico a pico y Lyapunov (Rosenstein, 1/s) de una serie."""
    x = X[:, 0]; r = lyapunov.lyapunov(X, t[1] - t[0], x - x.mean()); return rr.frecuencia(t, x - x.mean()), np.ptp(x), r


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default="."); ap.add_argument("--nucleos", type=int, default=2); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    with ThreadPoolExecutor(a.nucleos) as p: L = dict(zip(R4S, p.map(lambda r: ngspice(r, (-.2, -.15, .1), 3.0, .5), R4S)))
    print("corridas largas listas", flush=True); nM = 15000; F = []; Q = []; D = {}
    for r in R4S:
        t, X = L[r]; ini = np.linspace(0, len(t) - nM - 5, 40).astype(int); q = caos.solo(r)
        Y = rr.simular([q] * 40, X[ini][:, None], nM * H, dt=H, guardar_desde=0, cada=1)[1][:, :, 0].astype(float); D[r, "rapido"] = np.stack([np.abs(X[i:i + nM, 0] - Y[:nM, b, 0]) for b, i in enumerate(ini)]); D[r, "ejemplo"] = np.stack([X[ini[0]:ini[0] + nM, 0], Y[:nM, 0, 0]])
        tr, Z = rr.simular([q], np.array([[X[0]]]), 2.5, dt=H, guardar_desde=0, cada=1); Z = Z[:, 0, 0].astype(float)
        for nom, (tt, W) in (("ngspice", (t, X)), ("rapido", (tr, Z))): fr, pp, ly = forma(tt, W); m = caos.maximos(tt, W[:, 0]); F.append([r, nom, f"{fr:.3f}", f"{pp:.5f}", ly]); Q += [[r, nom, f"{v:.5f}"] for v in m]
    def control(c):
        r, i = c; X0 = L[r][1][i]; u, v = (ngspice(r, X0, nM * H + 1e-4, 0, h, True) for h in ("10u", "5u")); n = min(len(u[0]), len(v[0]), nM); return np.abs(u[1][:n, 0] - v[1][:n, 0])
    C = [(r, i) for r in (35000, 43000) for i in np.linspace(0, len(L[r][0]) - nM - 5, 16).astype(int)]
    with ThreadPoolExecutor(a.nucleos) as p: E = list(p.map(control, C))
    for r in (35000, 43000): n = min(len(e) for (q, _), e in zip(C, E) if q == r); D[r, "ngspice 5 us"] = np.stack([e[:n] for (q, _), e in zip(C, E) if q == r])
    np.savez_compressed(os.path.join(a.salida, "caos_error.npz"), **{f"{r}|{k}": v.astype(np.float32) for (r, k), v in D.items()})
    csv.writer(open(os.path.join(a.salida, "caos_error_picos.csv"), "w", newline="")).writerows([["R4_ohm", "metodo", "x_max_V"]] + Q)
    print(F[1][4]); import json; json.dump([[*f[:4], {k: (float(v) if isinstance(v, (int, float, np.floating)) else str(v)[:60]) for k, v in (f[4].items() if isinstance(f[4], dict) else f[4][0].items())}] for f in F], open(os.path.join(a.salida, "caos_error_forma.json"), "w"), indent=0)
