#!/usr/bin/env python3
"""
tabla_anillos.py - Tabla resumen de los anillos bidireccionales anillo_N01 … anillo_N50.

Lee, de cada anillo_NXX ya simulado en ngspice:
  - anillo_NXX_resumen.txt  -> E/A, orden R de Kuramoto, PLV mínimo, Δf y régimen,
  - anillo_NXX.dat          -> últimos 100 ms guardados: E/A recalculado ahí (para ver si ya se asentó),
                               frecuencia de cada oscilador (cruces por cero de x) y fase de cada
                               oscilador (transformada de Hilbert de x).

Columnas extra:
  - vueltas_de_fase q: suma de los desfases entre vecinos alrededor del anillo dividida por 2π.
    q = 0  -> todos en fase (o casi);  q = ±1, ±2 … -> una "onda" de fase que da q vueltas al anillo
    (cada oscilador va un poco atrasado respecto del anterior). Es la razón de E/A > 0 con Δf = 0.
  - desfase vecino medio / máximo: |desfase| promedio y máximo entre osciladores vecinos, en grados.
    Si q = 0 pero el desfase vecino no es ~0, el anillo quedó en un patrón "fuente-sumidero":
    un oscilador va adelante (va_adelante), el atraso crece hacia ambos lados del anillo y los dos
    frentes se encuentran del otro lado (va_atras). rango_fase_grados = cuánto va atrasado el último.

Uso (en la carpeta de los circuitos):
  python3 ../../scripts/tabla_anillos.py                 -> tabla_anillos.csv
"""
import argparse
import csv
import glob
import math
import os
import re

import numpy as np
from scipy.signal import hilbert

REG = {"sincronizacion_completa": "Sincronizados",
       "enganche_de_fase": "Misma frecuencia, desfasados",
       "sin_sincronia": "No sincronizados"}


def leer_resumen(path):
    lines = [l for l in open(path) if "=" in l and not l.startswith("===")]
    if not lines:
        return None                    # la corrida aún no termina
    line = lines[-1]
    kv = dict(re.findall(r"(\S+?)=(\S+)", line))
    ult = line.split()[-1]
    if "=" not in ult:
        kv["regimen"] = ult
    return kv


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def analizar_dat(dat, n):
    """Métricas de los últimos 100 ms guardados en el .dat."""
    d = np.loadtxt(dat, skiprows=1)
    t = d[:, 0]
    w = t >= t[-1] - 0.1
    t = t[w]
    X = d[w, 1:1 + 3 * n].reshape(-1, n, 3)          # tiempo, oscilador, (x,y,z)
    out = {}
    # frecuencias: cruces por cero (subida) de x - media, con interpolación lineal
    fs = []
    for j in range(n):
        x = X[:, j, 0] - X[:, j, 0].mean()
        k = np.where((x[:-1] < 0) & (x[1:] >= 0))[0]
        tc = t[k] - x[k] * (t[k + 1] - t[k]) / (x[k + 1] - x[k])
        fs.append((len(tc) - 1) / (tc[-1] - tc[0]))
    out["f_media"], out["f_min"], out["f_max"] = float(np.mean(fs)), float(min(fs)), float(max(fs))
    if n == 1:
        return out
    A = math.sqrt(np.mean(np.var(X, axis=0).sum(axis=1)))
    vec = [(i, i % n + 1) for i in range(1, n + 1)] if n > 2 else [(1, 2)]
    em = [np.mean(np.linalg.norm(X[:, i - 1] - X[:, j - 1], axis=1)) for i, j in vec]
    out["EA_ultimos_100ms"] = float(np.mean(em) / A)
    # fases (Hilbert) y desfase medio entre vecinos alrededor del anillo 1->2->...->N->1
    ph = np.angle(hilbert(X[:, :, 0] - X[:, :, 0].mean(axis=0), axis=0))
    m = slice(len(t) // 10, -len(t) // 10)          # se descartan los bordes de Hilbert
    dif = [np.angle(np.mean(np.exp(1j * (ph[m, j - 1] - ph[m, i - 1])))) for i, j in vec]
    out["R_ultimos_100ms"] = float(np.mean(np.abs(np.mean(np.exp(1j * ph[m]), axis=1))))
    out["q"] = int(round(sum(dif) / (2 * math.pi))) if n > 2 else 0
    out["desfase_vecino_grados"] = float(np.mean(np.abs(np.degrees(dif))))
    out["desfase_vecino_max_grados"] = float(np.max(np.abs(np.degrees(dif))))
    # fase de cada oscilador respecto del 1 (promedio en el tiempo): quién va adelante y cuánto
    # perfil de fase "desenrollado": se suman los desfases vecino a vecino 1->2->...->N
    rel = np.degrees(np.concatenate([[0.0], np.cumsum(dif[:n - 1])])) if n > 2 else np.degrees([0.0, dif[0]])
    rel = rel - rel.max()                              # 0 = el que va más adelante
    out["va_adelante"] = int(np.argmax(rel)) + 1
    out["va_atras"] = int(np.argmin(rel)) + 1
    out["rango_fase_grados"] = float(-rel.min())
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", nargs="?", default=".")
    ap.add_argument("-o", "--out", default="tabla_anillos.csv")
    ap.add_argument("--tiempos", default=None, help="archivo opcional 'archivo segundos' con la duración de cada corrida")
    a = ap.parse_args()
    tiempos = {}
    if a.tiempos and os.path.exists(a.tiempos):
        for l in open(a.tiempos):
            k, v = l.split()[:2]
            if int(v) > 0:
                tiempos[k] = int(v)
    filas = []
    for cir in sorted(glob.glob(os.path.join(a.carpeta, "anillo_N*.cir"))):
        base = cir[:-4]
        n = int(re.search(r"N(\d+)", os.path.basename(cir)).group(1))
        if not os.path.exists(base + "_resumen.txt"):
            continue
        kv = leer_resumen(base + "_resumen.txt")
        if kv is None:
            print("(", os.path.basename(cir), "todavía no termina )")
            continue
        fila = {"N": n, "segundos_sim": tiempos.get(os.path.basename(cir), "")}
        if n == 1:
            fila.update(regimen="Un solo oscilador")
        else:
            fila.update(regimen=REG.get(kv.get("regimen"), kv.get("regimen", "")),
                        EA=float(kv["E/A"]), R=float(kv["R"]), PLVmin=float(kv["PLVmin"]), df=float(kv["df"]))
        if os.path.exists(base + ".dat"):
            fila.update(analizar_dat(base + ".dat", n))
        filas.append(fila)
    cols = ["N", "regimen", "EA", "EA_ultimos_100ms", "R", "R_ultimos_100ms", "PLVmin", "df", "f_media", "f_min", "f_max",
            "q", "va_adelante", "va_atras", "rango_fase_grados", "desfase_vecino_grados", "desfase_vecino_max_grados",
            "segundos_sim"]
    with open(a.out, "w", newline="") as fo:
        wr = csv.writer(fo)
        wr.writerow(cols)
        for r in filas:
            wr.writerow(["" if r.get(c) is None else (f"{r[c]:.6g}" if isinstance(r.get(c), float) else str(r.get(c, "")))
                         for c in cols])
    print("->", a.out, f"({len(filas)} filas)")


if __name__ == "__main__":
    main()
