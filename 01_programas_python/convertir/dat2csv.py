#!/usr/bin/env python3
"""
dat2csv.py - Convierte los .dat de ngspice (wrdata, columnas separadas por espacios) en .csv.

El .csv queda junto al .dat, con el mismo nombre, coma como separador y la primera fila con
los nombres de las columnas (tiempo, x1, y1, z1, x2, ...), listo para Excel, pandas o Colab.
No cambia el .dat. Si el .csv ya existe y es más nuevo que el .dat, lo salta.

Uso:
  python3 dat2csv.py archivo.dat                 -> archivo.csv
  python3 dat2csv.py carpeta                      -> todos los .dat de la carpeta y subcarpetas
  python3 dat2csv.py carpeta --borrar-dat         -> además borra cada .dat ya convertido
"""
import argparse
import os
import sys


def convertir(dat):
    csv = dat[:-4] + ".csv"
    if os.path.exists(csv) and os.path.getmtime(csv) >= os.path.getmtime(dat):
        return False
    with open(dat) as fi, open(csv + ".tmp", "w") as fo:
        primera = True
        for linea in fi:
            campos = linea.split()
            if not campos:
                continue
            if primera:
                campos = ["tiempo" if c in ("time", "tiempo") else c.replace("v(", "").replace(")", "") for c in campos]
                primera = False
            fo.write(",".join(campos) + "\n")
    os.replace(csv + ".tmp", csv)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rutas", nargs="+")
    ap.add_argument("--borrar-dat", action="store_true")
    a = ap.parse_args()
    archivos = []
    for r in a.rutas:
        if os.path.isdir(r):
            for raiz, _, nombres in os.walk(r):
                archivos += [os.path.join(raiz, n) for n in sorted(nombres) if n.endswith(".dat")]
        elif r.endswith(".dat"):
            archivos.append(r)
    nuevos = 0
    for f in archivos:
        if convertir(f):
            nuevos += 1
        if a.borrar_dat:
            os.remove(f)
    print(f"{nuevos} .csv nuevos de {len(archivos)} .dat", file=sys.stderr)


if __name__ == "__main__":
    main()
