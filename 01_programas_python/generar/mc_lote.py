#!/usr/bin/env python3
"""
mc_lote.py - Genera una tanda de circuitos Monte Carlo (tolerancia de resistencias).

Cada circuito es el mismo (N osciladores en anillo, R4 y Rc fijos, mismas condiciones
iniciales), pero con cada resistencia fija sorteada dentro de su tolerancia
(normal, 3 sigma = tol). El circuito número k usa mc_seed = k, así que es reproducible:
mc_N3_037.cir siempre tiene las mismas resistencias.

Uso (desde la carpeta de la tanda, p. ej. circuitos/10_montecarlo/B_tres_osciladores):
  python3 ../../../scripts/mc_lote.py -N 3 --desde 1 --hasta 50 --tol 1%
  bash ../../09_anillos_N1_50/corre_anillos.sh ... (o corre_lote.sh, que retoma)

Los que ya existen no se reescriben (para no pisar una tanda a medio correr).
"""
import argparse
import os
import subprocess
import sys

aqui = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-N", type=int, required=True, help="osciladores en el anillo (1 = uno solo)")
    ap.add_argument("--desde", type=int, default=1)
    ap.add_argument("--hasta", type=int, default=50)
    ap.add_argument("--tol", default="1%")
    ap.add_argument("--topology", default="ring", help='ring, all o lista de conexiones (como en gen_ring.py), p. ej. "1>2,2>4,4>3,3>1,1-5,2-5"')
    ap.add_argument("--R4", default="43k")
    ap.add_argument("--Rc", default="50Meg")
    ap.add_argument("--tstop", default="4")
    ap.add_argument("--vcc", default="9")
    ap.add_argument("--models", default="../../models.lib")
    a = ap.parse_args()
    nuevos = 0
    for k in range(a.desde, a.hasta + 1):
        out = f"mc_N{a.N}_{k:03d}.cir"
        if os.path.exists(out):
            continue
        cmd = [sys.executable, os.path.join(aqui, "gen_ring.py"), "-N", str(a.N), "--topology", a.topology,
               "--R4", a.R4, "--Rc", a.Rc, "--tstop", a.tstop, "--vcc", a.vcc, "--guardar-ultimos", "0.1",
               "--models", a.models, "--tol", a.tol, "--mc-seed", str(k), "-o", out]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        nuevos += 1
    print(f"{nuevos} circuitos nuevos (mc_N{a.N}_{a.desde:03d} … mc_N{a.N}_{a.hasta:03d}, tol {a.tol})")


if __name__ == "__main__":
    main()
