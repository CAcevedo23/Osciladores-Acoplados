#!/usr/bin/env python3
"""
valida_sensibilidad.py - Por que algunos casos de valida_rapido.py no coinciden (E/A de algun par difiere en 0,02 o mas).

sensibilidad.csv: cada caso distinto, y un control del mismo N que si coincide, se repite moviendo la carga inicial +-1 mV:
una vez en ngspice y 50 veces con el metodo rapido. Si un metodo ya no se repite a si mismo, el arranque estaba en un borde.
largo.csv: casos elegidos con --largo N,rep, simulados 1,6 s en vez de 0,4 s.

  python3 valida_sensibilidad.py ../../05_limite_ngspice_anillos/resultados/csv/validacion/validacion.csv --salida .
"""
import argparse, csv, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import valida_rapido as vr
import rossler_rapido as rr


def ng(net, N, X0, exe):
    with tempfile.TemporaryDirectory() as D:
        open(D + "/c.cir", "w").write(vr.circuito(net, N, X0)); subprocess.run([exe, "-b", "-r", D + "/c.raw", D + "/c.cir"], capture_output=True); return vr.mide(*vr.lee_raw(D + "/c.raw", N), N)


def rapido(net, N, X):
    t, Y = rr.simular([rr.leer_netlist(net, N)] * len(X), X, vr.T, dt=1e-5, guardar_desde=vr.DESDE, cada=2); return [vr.mide(t[:-1], Y[:-1, b].astype(float), N) for b in range(len(X))]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("tabla"); ap.add_argument("--salida", default="."); ap.add_argument("--ngspice", default="ngspice"); ap.add_argument("--nucleos", type=int, default=2)
    ap.add_argument("--largo", nargs="*", default=None, help="solo estos casos (N,rep) a 1,6 s"); a = ap.parse_args(); v = lambda s: np.array(list(map(float, s.split(";")))); m = lambda x, y: round(float(np.abs(x - y).max()), 4)
    if a.largo is not None:
        vr.T, vr.DESDE = 1.6, 1.5
        def una(q):
            N, k = map(int, q.split(",")); net, _, _, X0 = vr.caso(N, k); A, B = ng(net, N, X0, a.ngspice), rapido(net, N, X0[None])[0]; return [N, k, m(A[2], B[2]), round(A[3], 3), round(B[3], 3)]
        nombre, cab, L = "largo.csv", "N rep dif_ng_ra deriva_ng deriva_ra", a.largo
    else:
        R = [r for r in csv.DictReader(open(a.tabla)) if int(r["N"]) > 1]
        for r in R: r["dif"] = m(v(r["EA_ng"]), v(r["EA_ra"]))
        mal, bien, rng, con = [r for r in R if r["dif"] >= .02], [r for r in R if r["dif"] < .02], np.random.default_rng(3), []
        for r in mal: c = [q for q in bien if q["N"] == r["N"] and q not in con]; con.append(c[rng.integers(len(c))])
        def una(q):
            r, g = q; N, k = int(r["N"]), int(r["rep"]); net, _, _, X0 = vr.caso(N, k); d = np.random.default_rng([8, N, k]).uniform(-1e-3, 1e-3, (51, N, 3)); d[0] = 0
            E = np.array([z[2] for z in rapido(net, N, X0[None] + d)]); A = v(r["EA_ng"]); b = ng(net, N, X0 + d[1], a.ngspice)[2]
            return [g, N, k, r["dif"], m(A, b), m(E[1:], E[0]), round(100 * np.mean(np.abs(E - E[0]).max(1) >= .02)), round(float(np.abs(E - A).max(1).min()), 4)]
        nombre, cab, L = "sensibilidad.csv", "grupo N rep dif_ng_ra dif_ng_consigo_1mV dif_ra_consigo_max pct_ra_cambia dif_minima_ng_ra", [(r, "distinto") for r in mal] + [(r, "control") for r in con]
    with open(os.path.join(a.salida, nombre), "w", newline="") as f, ThreadPoolExecutor(a.nucleos) as ex:
        w = csv.writer(f); w.writerow(cab.split())
        for x in ex.map(una, L): w.writerow(x); f.flush(); print(*x, flush=True)
