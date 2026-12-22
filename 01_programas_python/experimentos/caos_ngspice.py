#!/usr/bin/env python3
"""
caos_ngspice.py - Lo mismo que caos.py, en ngspice, para comparar. En caos dos simuladores no dan la misma curva punto a punto (cualquier
diferencia crece), asi que se compara la forma: los maximos de x en un oscilador, y si las redes terminan sincronizadas.

  python3 caos_ngspice.py r4    --salida csv [--nucleos 2]
  python3 caos_ngspice.py redes --salida csv [--rc 10,2,1,.5] [--n 1]
"""
import argparse, csv, os, re, subprocess, sys, tempfile
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import gen_ring, caos, ngspice_pares as ng
import pares_monte_carlo as pm
from redes import REDES


def corre(N, top, R4, Rc, X0, T, W, paso_salida=1e-5):
    s = gen_ring.build(N, R4=R4, Rc=Rc, **({"topology": top} if top else {}), sweep="R4", tstop=f"{T:g}", models=ng.MODELOS)
    for i, (x, y, z) in enumerate(X0, 1): s, n = re.subn(rf"V\(x{i}\)=\S+ V\(y{i}\)=\S+ V\(z{i}\)=\S+", f"V(x{i})={x:.9g} V(y{i})={y:.9g} V(z{i})={z:.9g}", s); assert n == 1
    s = re.sub(r"(?ms)^\.control.*?^\.endc[^\n]*", "", s); s = re.sub(r"(?im)^\.(tran|save|probe|end)\b.*$", "", s) + f"\n.save {' '.join(f'v({c}{i})' for i in range(1, N + 1) for c in 'xyz')}\n.tran 10u {T:g} {T - W:g} 10u\n.end\n"
    with tempfile.TemporaryDirectory() as d:
        open(d + "/a.cir", "w").write(s); subprocess.run(["ngspice", "-b", "-r", "a.raw", "a.cir"], cwd=d, capture_output=True); return ng.lee_raw(d + "/a.raw", N, paso_salida)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("que", choices=["r4", "redes"]); ap.add_argument("--salida", default="."); ap.add_argument("--nucleos", type=int, default=2); ap.add_argument("--rc", default="10,2,1,.5"); ap.add_argument("--n", type=int, default=1); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    with ThreadPoolExecutor(a.nucleos) as p:
        if a.que == "r4":
            V = [28500, 30700, 31000, 32200, 32900, 33700, 34200, 34800, 35200, 35500, 36000, 36300, 36800, 37500, 38200, 39000, 41000, 43000, 45000, 46000, 48000, 50000]
            with open(os.path.join(a.salida, "caos_R4_maximos_ngspice.csv"), "w", newline="") as h:
                w = csv.writer(h); w.writerow(["R4_ohm", "x_max_V"])
                for v, (t, X) in zip(V, p.map(lambda v: corre(1, None, str(v), "50Meg", [(-.2, -.15, .1)], .9, .2), V)): w.writerows([v, f"{m:.5f}"] for m in caos.maximos(t, X[:, 0, 0, 0]))
        else:
            C = [(r, float(c) if "." in c else int(c), k) for k in range(1, a.n + 1) for c in a.rc.split(",") for r in pm.ORDEN]
            def una(c):
                r, Rc, k = c; N, top = REDES[r]; X0 = np.random.default_rng([N, k]).uniform(-.3, .3, (N, 3)); t, X = corre(N, top, caos.CAOS_R4, f"{Rc}Meg", X0, 2.0, .5, 4e-5); return caos.mide_caos(X, list(pm.conectados(r)))
            with open(os.path.join(a.salida, "caos_redes_ngspice.csv"), "w", newline="") as h:
                w = csv.writer(h); w.writerow("red Rc_Mohm repeticion par EA ciclos_corridos estado".split())
                for (r, Rc, k), (E, cc) in zip(C, p.map(una, C)): w.writerows([r, Rc, k, f"{i}-{j}", f"{e:.5f}", f"{q:.3f}", s] for (i, j), e, q, s in zip(pm.conectados(r), E[0], cc[0], caos.estado_caos(E[0], cc[0]))); h.flush(); print(r, Rc, k, flush=True)
