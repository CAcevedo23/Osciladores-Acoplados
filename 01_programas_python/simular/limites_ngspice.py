#!/usr/bin/env python3
"""
limites_ngspice.py - ¿Hasta cuántos osciladores entrega ngspice un espacio-tiempo útil?

Para cada N genera un anillo (gen_ring.py, R4 43k, Rc 50 MΩ, ±9 V), simula 12 ms con paso
máximo de 10 µs (la oscilación ya tiene su amplitud completa a los pocos ms) y guarda los
últimos 10 ms. Mide:
  - segundos de reloj y memoria máxima (RSS) de ngspice,
  - si ngspice terminó bien (código de salida, mensajes de error),
  - si el espacio-tiempo de y (osciladores × tiempo) es "un bloque de un solo color":
    desviación estándar de todo el bloque < 0,01 V, o el .dat vacío / con NaN.
Escribe una fila por corrida en limites_ngspice.csv (si una corrida ya está, se la salta).

Uso:  python3 limites_ngspice.py --N 50 100 200 --solver klu sparse --carpeta /ruta/trabajo
"""
import argparse
import csv
import os
import re
import resource
import subprocess
import sys
import time

import numpy as np

GUARDAR_DAT = False
aqui = os.path.dirname(os.path.abspath(__file__))
# mensajes de falla de ngspice (no la palabra "Error" de nuestros propios echo)
ERRORES = re.compile(r"(timestep too small|singular matrix|out of memory|cannot allocate|not enough memory|"
                     r"no convergence|iteration limit|doAnalyses|^\s*error:|fatal|segmentation)", re.I | re.M)


def correr(N, solver, carpeta, tstop=0.012, timeout=6 * 3600, tol="0", semilla=None):
    nombre = f"lim_N{N:05d}_{solver}" + (f"_mc{semilla:03d}" if semilla is not None else "")
    cir = os.path.join(carpeta, nombre + ".cir")
    subprocess.run([sys.executable, os.path.join(aqui, "..", "generar", "gen_ring.py"), "-N", str(N), "--topology", "ring",
                    "--R4", "43k", "--Rc", "50Meg", "--tstop", str(tstop), "--tstart", "0", "--t0", str(min(0.002, tstop / 4)),
                    "--ncic", "5", "--guardar-ultimos", str(min(0.01, tstop / 2)), "--models", "models.lib", "-o", cir]
                   + (["--tol", tol, "--mc-seed", str(semilla)] if semilla is not None else []),
                   check=True, stdout=subprocess.DEVNULL, cwd=carpeta)
    txt = open(cir).read()
    txt = re.sub(r"^\.tran .*$", f".tran 10u {tstop} 0 10u", txt, flags=re.M)
    if solver == "klu":
        txt = txt.replace("\n.control", "\n.options klu\n.control", 1)
    open(cir, "w").write(txt)
    dat = os.path.join(carpeta, nombre + ".dat")
    if os.path.exists(dat):
        os.remove(dat)
    t0 = time.time()
    antes = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    try:
        p = subprocess.run(["ngspice", "-b", nombre + ".cir"], cwd=carpeta, capture_output=True,
                           text=True, errors="replace", timeout=timeout)
        codigo, salida = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        codigo, salida = "timeout", ""
    seg = time.time() - t0
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rss_mb = rss / 1024 if rss > antes else float("nan")   # el máximo es acumulado: solo vale si subió
    err = sorted(set(m.group(0).lower() for m in ERRORES.finditer(salida)))
    # primeras líneas de error distintas, para saber qué falló
    lineas_err = []
    for l in salida.splitlines():
        if ERRORES.search(l):
            l = re.sub(r"\d+", "#", l.strip())[:120]
            if l not in lineas_err:
                lineas_err.append(l)
    with open(os.path.join(carpeta, nombre + "_errores.txt"), "w") as fe:
        fe.write("\n".join(lineas_err[:30]))
    # espacio-tiempo de y en los últimos 10 ms
    estado, sd, ampl = "sin datos", float("nan"), float("nan")
    if os.path.exists(dat) and os.path.getsize(dat) > 0:
        d = np.loadtxt(dat, skiprows=1, ndmin=2)
        if d.size and d.shape[1] >= 1 + 3 * N:
            Y = d[:, 2:1 + 3 * N:3]
            if np.isfinite(Y).all():
                sd = float(np.std(Y))
                ampl = float(np.median(Y.max(axis=0) - Y.min(axis=0)))
                estado = "un solo color" if sd < 0.01 else "oscila"
            else:
                estado = "NaN en los datos"
        if not GUARDAR_DAT:
            os.remove(dat)      # los .dat de N grandes pesan mucho
    for ext in (".cir",):
        os.remove(os.path.join(carpeta, nombre + ext))
    return dict(N=N, solver=solver, mc_seed="" if semilla is None else semilla, tol=tol, segundos=round(seg, 2), seg_por_paso=round(seg / (tstop / 10e-6), 5),
                memoria_MB=round(rss_mb, 1), codigo_salida=codigo, errores=";".join(err),
                espacio_tiempo=estado, sd_y_V=sd, amplitud_y_V=ampl)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--N", type=int, nargs="+", required=True)
    ap.add_argument("--solver", nargs="+", default=["klu"], choices=["klu", "sparse"])
    ap.add_argument("--carpeta", default=".")
    ap.add_argument("--csv", default="limites_ngspice.csv")
    ap.add_argument("--tol", default="0", help="Monte Carlo: tolerancia de resistencias (p. ej. 1%%); 0 = nominal")
    ap.add_argument("--tstop", type=float, default=0.012, help="segundos simulados (se guardan los últimos 10 ms, o la mitad si es menos)")
    ap.add_argument("--guardar-dat", action="store_true", help="no borrar el .dat (para mirar el espacio-tiempo)")
    ap.add_argument("--replicas", type=int, default=1, help="circuitos Monte Carlo distintos por N (semillas 1..k)")
    a = ap.parse_args()
    global GUARDAR_DAT
    GUARDAR_DAT = a.guardar_dat
    ruta = os.path.join(a.carpeta, a.csv)
    hechos = set()
    if os.path.exists(ruta):
        hechos = {(int(r["N"]), r["solver"], r.get("mc_seed", "")) for r in csv.DictReader(open(ruta))}
    semillas = [None] if a.tol in ("0", "0%") else list(range(1, a.replicas + 1))
    for N in a.N:
      for k in semillas:
        for s in a.solver:
            if (N, s, "" if k is None else str(k)) in hechos:
                continue
            r = correr(N, s, a.carpeta, tol=a.tol, semilla=k, tstop=a.tstop)
            nuevo = not os.path.exists(ruta)
            with open(ruta, "a", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(r))
                if nuevo:
                    w.writeheader()
                w.writerow(r)
            print(r, flush=True)


if __name__ == "__main__":
    main()
