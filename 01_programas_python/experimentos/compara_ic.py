#!/usr/bin/env python3
"""
compara_ic.py - El mismo circuito en ngspice con y sin condiciones iniciales fijas.

  ic_0V       .ic con los condensadores en 0 V (descargados)
  ic_cargado  .ic con 0,05 a 0,15 V (arranque nro 1 de gen_ring.py)
  sin_ic      sin linea .ic: ngspice calcula el punto de operacion y parte desde ahi
  uic         sin .ic y con "uic" en .tran: parte todo en 0 V sin calcular el punto de operacion

Escribe los .cir y, con --correr, los simula y deja un .raw por caso (lee_raw los abre en Python).
  python3 compara_ic.py --salida ../../02_montecarlo_N1_a_N6/circuitos/cir/condiciones_iniciales --correr
"""
import argparse, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
import gen_ring
import compara_arranques as ca

MODOS = ("ic_0V", "ic_cargado", "sin_ic", "uic")


def netlist(N, placa, modo, T, Rc="50Meg", models="models.lib"):
    """placa = 0: resistencias ideales; placa = k: placa Monte Carlo k con R4 ajustado."""
    s = ca.placa(N, placa, Rc)[0] if placa else gen_ring.build(N, Rc=Rc, topology=ca.TOP.get(N, "ring"), sweep="Rc" if N > 1 else "R4")
    s = re.sub(r"(?ms)^\.control.*?^\.endc\n", "", s)
    s = re.sub(r"(?m)^\.include .*$", ".include " + models, s)
    if modo == "ic_0V":
        s = re.sub(r"(?m)^\.ic .*$", lambda m: re.sub(r"=\S+", "=0", m.group()), s)
    elif modo != "ic_cargado":
        s = re.sub(r"(?m)^\.ic .*\n", "", s)
    s = re.sub(r"(?m)^\.tran .*$", f".tran 20u {T} 0 10u" + (" uic" if modo == "uic" else ""), s)
    return s.replace("\n.end\n", "\n.options klu\n.end\n")


def lee_raw(f):
    b = open(f, "rb").read(); i = b.index(b"Binary:\n") + 8; h = b[:i].decode("latin1")
    nv, npt = (int(re.search(rf"No\. {w}: *(\d+)", h).group(1)) for w in ("Variables", "Points"))
    nom = re.findall(r"(?m)^\t\d+\t(\S+)\t", h)
    return nom, np.frombuffer(b, "<f8", nv * npt, i).reshape(npt, nv)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", default="."); ap.add_argument("--raw"); ap.add_argument("--correr", action="store_true")
    ap.add_argument("--ngspice", default="ngspice"); ap.add_argument("--models", default=None); ap.add_argument("--nucleos", type=int, default=4)
    a = ap.parse_args(); a.models = a.models or os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models.lib"), a.salida).replace(os.sep, "/"); os.makedirs(a.salida, exist_ok=True); raw = a.raw or a.salida; os.makedirs(raw, exist_ok=True)
    casos = [(1, 0, 0.3)] + [(N, k, 1.5) for k in (0, 1) for N in (3, 6)] + [(6, k, 1.5) for k in range(2, 13)]
    tr = []
    for N, k, T in casos:
        for m in MODOS if k < 2 else ("ic_0V", "sin_ic"):
            n = f"N{N}_" + (f"placa{k:03d}" if k else "ideal") + "_" + m
            open(os.path.join(a.salida, n + ".cir"), "w").write(netlist(N, k, m, T, models=a.models)); tr.append(n)
    def uno(n):
        out = os.path.abspath(os.path.join(raw, n + ".raw"))
        if not os.path.exists(out):
            r = subprocess.run([a.ngspice, "-b", "-r", out + ".tmp", n + ".cir"], cwd=a.salida, capture_output=True, text=True)
            open(out[:-4] + ".log", "w").write(r.stdout[-3000:] + r.stderr[-3000:])
            if os.path.exists(out + ".tmp"): os.replace(out + ".tmp", out)
        print("listo", n, flush=True)
    if a.correr:
        with ThreadPoolExecutor(a.nucleos) as ex: list(ex.map(uno, tr))
