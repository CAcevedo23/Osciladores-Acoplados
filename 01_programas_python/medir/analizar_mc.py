#!/usr/bin/env python3
"""
analizar_mc.py - Junta los resultados de una tanda Monte Carlo (mc_N*_NNN) en una tabla.

Lee de cada mc_NX_NNN ya simulado:
  - mc_NX_NNN.cir          -> valor sorteado de cada resistencia (desviación relativa, en %)
  - mc_NX_NNN_resumen.txt  -> métricas de ngspice (f, E/A, R, PLV, Δf, régimen)
  - mc_NX_NNN.dat          -> últimos 100 ms: frecuencia de cada oscilador y régimen del
                              oscilador 1 (período 1, 2, 4 o caótico, por las alturas
                              distintas de los máximos de x)

Escribe mc_resultados.csv (una fila por circuito) y, si se pide, mc_sensibilidad.csv:
correlación de Spearman entre la desviación de cada tipo de resistencia y la métrica
principal (f para N = 1; E/A para N > 1, con la desigualdad entre osciladores).

Uso (en la carpeta de la tanda):
  python3 ../../../scripts/analizar_mc.py
"""
import argparse
import glob
import os
import re

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

NOMINAL = dict(R1=200e3, R2=100e3, R3=2000e3, R5=10e3, R6=10e3, R7=100e3, R8=10e3, R9=68e3,
               R10=150e3, R11=100e3, R12=100e3, R13=5000e3)
REG = {"sincronizacion_completa": "Sincronizados", "enganche_de_fase": "Misma frecuencia, desfasados",
       "sin_sincronia": "No sincronizados"}


def leer_resistencias(cir):
    """Desviación relativa (%) de cada resistencia del netlist, por tipo y oscilador."""
    dev = {}
    for linea in open(cir):
        m = re.match(r"^(R\w+?)_(\d+)(?:_(\d+))?\s+\S+\s+\S+\s+(\S+)", linea)
        if not m:
            continue
        tipo, i = m.group(1), int(m.group(2))
        val = m.group(4)
        if tipo in NOMINAL:
            dev.setdefault(tipo, {})[i] = (float(val) / NOMINAL[tipo] - 1) * 100
        elif tipo == "Rcoup":
            f = re.search(r"\*([\d.]+)\}", val)
            if f:
                dev.setdefault("Rc", {})[i] = (float(f.group(1)) - 1) * 100
        elif tipo in ("Rca", "Rcf", "Rcb", "Rcg", "Rsf", "Rs"):
            dev.setdefault("Rrestador", {}).setdefault(i, []).append((float(val) / 1e3 - 1) * 100)
    if "Rrestador" in dev:          # varias por oscilador: se guarda su promedio
        dev["Rrestador"] = {i: float(np.mean(v)) for i, v in dev["Rrestador"].items()}
    return dev


def leer_resumen(path):
    lineas = [l for l in open(path) if "=" in l and not l.startswith("===")]
    if not lineas:
        return None
    kv = dict(re.findall(r"(\S+?)=(\S+)", lineas[-1]))
    ult = lineas[-1].split()[-1]
    if "=" not in ult:
        kv["regimen"] = ult
    return kv


def periodo(x, tol=0.004):
    """Período del oscilador por el número de alturas distintas de sus máximos (V)."""
    k = np.where((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]) & (x[1:-1] > np.mean(x)))[0] + 1
    picos = np.sort(x[k])
    if len(picos) < 8:
        return "sin oscilación"
    grupos = 1 + int(np.sum(np.diff(picos) > tol))
    return {1: "período 1", 2: "período 2", 4: "período 4"}.get(grupos, f"{grupos} alturas (¿caos?)" if grupos > 8 else f"{grupos} alturas")


def frecuencias(t, X):
    fs = []
    for j in range(X.shape[1]):
        x = X[:, j] - X[:, j].mean()
        k = np.where((x[:-1] < 0) & (x[1:] >= 0))[0]
        tc = t[k] - x[k] * (t[k + 1] - t[k]) / (x[k + 1] - x[k])
        fs.append((len(tc) - 1) / (tc[-1] - tc[0]))
    return np.array(fs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", nargs="?", default=".")
    ap.add_argument("-o", "--out", default="mc_resultados.csv")
    a = ap.parse_args()
    filas = []
    for cir in sorted(glob.glob(os.path.join(a.carpeta, "mc_N*_*.cir"))):
        base = cir[:-4]
        m = re.search(r"mc_N(\d+)_(\d+)", cir)
        n, k = int(m.group(1)), int(m.group(2))
        if not os.path.exists(base + "_resumen.txt"):
            continue
        kv = leer_resumen(base + "_resumen.txt")
        if kv is None:
            continue
        fila = {"N": n, "circuito": k}
        dev = leer_resistencias(cir)
        for tipo, d in dev.items():
            v = np.array(list(d.values()))
            if n == 1:
                fila[f"d{tipo}_%"] = float(v[0])
            else:   # desigualdad entre osciladores: desviación estándar entre ellos
                fila[f"dispersion_{tipo}_%"] = float(np.std(v))
        if n == 1:
            fila.update(f_ngspice=float(kv["f"]), xmax=float(kv["xmax"]), xmin=float(kv["xmin"]))
        else:
            fila.update(regimen=REG.get(kv.get("regimen"), kv.get("regimen")), EA=float(kv["E/A"]),
                        R=float(kv["R"]), PLVmin=float(kv["PLVmin"]), df=float(kv["df"]))
        if os.path.exists(base + ".dat"):
            d = np.loadtxt(base + ".dat", skiprows=1)
            t = d[:, 0]
            X = d[:, 1::3][:, :n]
            fs = frecuencias(t, X)
            fila["f_media_Hz"] = float(fs.mean())
            fila["periodo_osc1"] = periodo(X[:, 0])
        filas.append(fila)
    df = pd.DataFrame(filas)
    df.to_csv(os.path.join(a.carpeta, a.out), index=False)
    print(f"-> {a.out} ({len(df)} circuitos)")
    if len(df) >= 10:
        y = "f_ngspice" if (df["N"] == 1).all() else "EA"
        cols = [c for c in df.columns if c.startswith("d") and c.endswith("_%") or c.startswith("dispersion_")]
        sens = []
        for c in cols:
            rho, p = spearmanr(df[c], df[y])
            sens.append({"resistencia": c, "metrica": y, "spearman_rho": rho, "p": p})
        s = pd.DataFrame(sens).sort_values("spearman_rho", key=abs, ascending=False)
        s.to_csv(os.path.join(a.carpeta, "mc_sensibilidad.csv"), index=False)
        print("-> mc_sensibilidad.csv")
    return df


if __name__ == "__main__":
    main()
