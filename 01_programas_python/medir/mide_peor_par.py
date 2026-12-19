#!/usr/bin/env python3
"""
mide_peor_par.py - Error de sincronizacion de cada par de osciladores, para no dejarse enganar por el promedio.

Lee un .dat de ngspice o un .csv con columnas: tiempo, x1, y1, z1, x2, y2, z2, ...
(sirve tambien con datos del osciloscopio, si tienen ese orden). Por cada par conectado calcula
E/A = distancia media entre las dos senales / amplitud, y dice si pasa por promedio y por peor par.

Uso:
  python3 mide_peor_par.py N5_lazo_dirigido_con_centro/N5_placa035_4s_ultimos_100ms.csv --pares 1-2 2-4 4-3 3-1 1-5 2-5
Sin --pares compara todos contra todos.
"""
import argparse
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("archivo")
ap.add_argument("--pares", nargs="+")
ap.add_argument("--limite", type=float, default=0.05)
a = ap.parse_args()
d = np.loadtxt(a.archivo, skiprows=1, delimiter="," if a.archivo.endswith(".csv") else None)
N = (d.shape[1] - 1) // 3
S = [d[:, 1 + 3 * i:4 + 3 * i] for i in range(N)]
A = np.sqrt(np.mean([s.var(axis=0).sum() for s in S]))
pares = [tuple(map(int, p.split("-"))) for p in a.pares] if a.pares else [(i, j) for i in range(1, N + 1) for j in range(i + 1, N + 1)]
e = {p: np.linalg.norm(S[p[0] - 1] - S[p[1] - 1], axis=1).mean() / A for p in pares}
for (i, j), v in e.items():
    print(f"par {i}-{j}:  E/A = {v:.4f}" + ("   <-- sobre el limite" if v >= a.limite else ""))
prom, peor = np.mean(list(e.values())), max(e.values())
print(f"promedio = {prom:.4f}   peor par = {peor:.4f}")
print("Pasa" if peor < a.limite else "FALSO POSITIVO: pasa por promedio, pero no por peor par" if prom < a.limite else "No pasa")
