#!/usr/bin/env python3
"""
ajuste_r4.py - "Ajustar los potenciómetros": elige R4 de cada oscilador de una placa Monte Carlo
para que todos tengan la misma frecuencia propia, y genera el netlist de la placa ajustada.

1. Lee las resistencias sorteadas de cada oscilador del netlist Monte Carlo (mc_N*_NNN.cir).
2. Predice su frecuencia propia con R4 = 43k usando los coeficientes de la tanda A
   (mc_coeficientes_frecuencia.csv: Hz por +1 % de cada resistencia).
3. Busca el R4 que lleva cada oscilador a la frecuencia objetivo, con la curva f(R4) de un
   oscilador nominal (tabla F_R4 de abajo, medida con ngspice), suponiendo que el efecto de R4 se
   suma al de las otras resistencias.
4. Escribe un netlist con las mismas resistencias (misma mc_seed) y esos R4.

Objetivo: la mediana de las frecuencias predichas de la placa (el cambio total de R4 es menor),
corrida lo justo para que todos los osciladores lo alcancen con R4 entre 39k y 45k (período 2).

Uso:
  python3 ajuste_r4.py --origen ../topologias/t4_cuadrado --destino t4_cuadrado -N 4 --topology "1-2,2-4,4-3,3-1"
"""
import argparse
import glob
import os
import re
import subprocess
import sys

import numpy as np

aqui = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, aqui)
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from analizar_mc import leer_resistencias  # noqa: E402

# f del oscilador nominal (resistencias exactas) vs R4, ngspice 42, ±9 V, 4 s.
# Solo el tramo en período 2 (39k-45k): con 46k o más pasa a período 1 y la frecuencia se satura
# (~1143-1144 Hz); con 38k o menos, período 4 y luego caos. El ajuste no sale de este tramo.
F_R4 = np.array([[39e3, 1120.76], [40e3, 1125.34], [41e3, 1129.41], [42e3, 1133.07], [42.5e3, 1134.77],
                 [43e3, 1136.38], [43.5e3, 1137.92], [44e3, 1139.39], [45e3, 1142.14]])
SUBE_MAX = F_R4[-1, 1] - 1136.38      # cuánto se puede subir la frecuencia con R4 (Hz)
BAJA_MAX = 1136.38 - F_R4[0, 1]       # cuánto se puede bajar


def r4_para(df_hz):
    """R4 que sube la frecuencia del oscilador nominal en df_hz respecto de R4 = 43k."""
    objetivo = 1136.38 + df_hz
    return float(np.interp(objetivo, F_R4[:, 1], F_R4[:, 0], left=np.nan, right=np.nan))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--origen", required=True, help="carpeta con los mc_N*_NNN.cir sin ajustar")
    ap.add_argument("--destino", required=True)
    ap.add_argument("-N", type=int, required=True)
    ap.add_argument("--topology", required=True)
    ap.add_argument("--coef", default=os.path.join(aqui, "..", "experimentos",
                                                   "mc_coeficientes_frecuencia.csv"))
    ap.add_argument("--objetivo", default="mediana", help="mediana (de la placa) o un número en Hz, p. ej. 1136.38")
    ap.add_argument("--hasta", type=int, default=None, help="solo las primeras placas (para probar)")
    ap.add_argument("--tol", default="1%")
    ap.add_argument("--Rc", default="50Meg")
    ap.add_argument("--tstop", default="4")
    ap.add_argument("--models", default="../../../models.lib")
    a = ap.parse_args()
    import pandas as pd
    co = pd.read_csv(a.coef).set_index("resistencia").Hz_por_1pct
    os.makedirs(a.destino, exist_ok=True)
    filas = []
    for cir in sorted(glob.glob(os.path.join(a.origen, f"mc_N{a.N}_*.cir"))):
        k = int(re.search(r"_(\d+)\.cir$", cir).group(1))
        if a.hasta and k > a.hasta:
            continue
        dev = leer_resistencias(cir)
        f43 = np.array([1136.38 + sum(co[t] * dev[t][i] for t in co.index) for i in range(1, a.N + 1)])
        meta = float(np.median(f43)) if a.objetivo == "mediana" else float(a.objetivo)
        # que todos los osciladores la alcancen sin salir de período 2
        lo, hi = f43.max() - BAJA_MAX, f43.min() + SUBE_MAX
        if lo > hi:
            print(f"placa {k}: dispersión demasiado grande para igualarla en período 2, se salta", file=sys.stderr)
            continue
        meta = float(np.clip(meta, lo + 0.05, hi - 0.05))
        r4 = [r4_para(meta - f) for f in f43]
        if any(np.isnan(r4)):
            print(f"placa {k}: fuera de la tabla de R4, se salta", file=sys.stderr)
            continue
        out = os.path.join(a.destino, f"mc_N{a.N}_{k:03d}.cir")
        if not os.path.exists(out):
            subprocess.run([sys.executable, os.path.join(aqui, "gen_ring.py"), "-N", str(a.N), "--topology", a.topology,
                            "--R4", ",".join(f"{r:.0f}" for r in r4), "--Rc", a.Rc, "--tstop", a.tstop,
                            "--sweep", "Rc", "--guardar-ultimos", "0.1", "--models", a.models,
                            "--tol", a.tol, "--mc-seed", str(k), "-o", out], check=True, stdout=subprocess.DEVNULL)
        filas.append({"circuito": k, "f_objetivo_Hz": meta, "dispersion_antes_Hz": float(np.ptp(f43)),
                      **{f"R4_{i + 1}": r for i, r in enumerate(r4)}})
    pd.DataFrame(filas).to_csv(os.path.join(a.destino, "ajuste_r4.csv"), index=False)
    print(f"{len(filas)} placas ajustadas -> {a.destino}")


if __name__ == "__main__":
    main()
