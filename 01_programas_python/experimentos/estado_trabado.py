#!/usr/bin/env python3
"""
estado_trabado.py - ¿Puede un oscilador trabado (opamps saturados) explicar lo que se mide con Rc bajo?

Tres osciladores, R4 = 43k/41k/40k, todos con todos, acoplador corregido, +-15 V. Para cada Rc se parte con
  ninguno      los tres cerca de 0 V
  uno          el oscilador 1 en el estado trabado y los otros dos cerca de 0 V
  dos          el 1 y el 2 trabados
  todos        los tres trabados
y se mira cuales oscilan al final (x pico a pico > 0,1 V entre 0,2 y 0,3 s).
"""
import argparse, csv, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import gen_ring
from compara_ic import lee_raw

RC = ["10k", "50k", "100k", "150k", "200k", "250k", "300k", "400k", "500k", "700k", "1Meg", "2Meg", "10Meg", "50Meg"]


def netlist(Rc, modo, vcc=15, models="models.lib", R4="43k,41k,40k", T=0.3):
    s = gen_ring.build(3, R4=R4, Rc=Rc, topology="1-2,1-3,2-3", vsupply=vcc, sweep="Rc")
    s = re.sub(r"(?ms)^\.control.*?^\.endc\n", "", s); s = re.sub(r"(?m)^\.include .*$", ".include " + models, s)
    tr = {"ninguno": (), "uno": (1,), "dos": (1, 2), "todos": (1, 2, 3)}[modo]
    for i in tr:                       # se parte pasado el segundo equilibrio, hacia el lado que satura
        s = re.sub(rf"V\(x{i}\)=\S+ V\(y{i}\)=\S+ V\(z{i}\)=\S+", f"V(x{i})=0.6 V(y{i})=-4 V(z{i})=1.6", s)
    s = re.sub(r"(?m)^\.tran .*$", f".tran 20u {T} 0 10u", s)
    return s.replace("\n.end\n", "\n.options klu\n.end\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--circuitos", default="."); ap.add_argument("--salida", default="."); ap.add_argument("--raw", default=".")
    ap.add_argument("--ngspice", default="ngspice"); ap.add_argument("--models", default=None); ap.add_argument("--nucleos", type=int, default=4); a = ap.parse_args()
    a.models = a.models or os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models.lib"), a.circuitos).replace(os.sep, "/")
    os.makedirs(a.circuitos, exist_ok=True); os.makedirs(a.raw, exist_ok=True)
    def uno(j):
        Rc, m = j; n = f"trabado_{m}_Rc{Rc}"; out = os.path.abspath(os.path.join(a.raw, n + ".raw"))
        open(os.path.join(a.circuitos, n + ".cir"), "w").write(netlist(Rc, m, models=a.models))
        if not os.path.exists(out):
            subprocess.run([a.ngspice, "-b", "-r", out + ".tmp", n + ".cir"], cwd=a.circuitos, capture_output=True); os.replace(out + ".tmp", out)
        nom, d = lee_raw(out); w = d[:, 0] > 0.2
        x = [d[w, nom.index(f"v(x{i})")] for i in (1, 2, 3)]; y = [d[w, nom.index(f"v(y{i})")].mean() for i in (1, 2, 3)]
        return [Rc, m, f"{d[-1, 0]:.3f}", *[f"{np.ptp(v):.4f}" for v in x], *[f"{v:.3f}" for v in y], sum(np.ptp(v) > 0.1 for v in x)]
    with ThreadPoolExecutor(a.nucleos) as ex: R = list(ex.map(uno, [(r, m) for m in ("dos", "uno", "todos", "ninguno") for r in RC]))
    with open(os.path.join(a.salida, "estado_trabado.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow("Rc arranque t_final_s x1_pp_V x2_pp_V x3_pp_V y1_medio_V y2_medio_V y3_medio_V oscilan".split()); w.writerows(R)
    for r in R: print(*r)
