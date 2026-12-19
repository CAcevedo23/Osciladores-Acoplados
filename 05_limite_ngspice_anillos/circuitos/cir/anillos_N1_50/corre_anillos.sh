#!/bin/bash
# corre_anillos.sh - simula en ngspice los anillos anillo_NXX.cir de esta carpeta, varios a la vez.
#
# Uso (dentro de esta carpeta, en Ubuntu):
#   bash corre_anillos.sh 1 38        -> simula N = 1 a 38
#   bash corre_anillos.sh 1 50 2      -> N = 1 a 50, usando solo 2 núcleos
#
# Cada corrida deja anillo_NXX.dat, anillo_NXX_resumen.txt y anillo_NXX.out (salida de ngspice).
# Se agrega ".options klu" (solver más rápido, mismos resultados) en una copia temporal; el .cir no cambia.
# Si tu ngspice no trae KLU, avisa en el .out y usa el solver normal.
# Las corridas grandes van primero para repartir mejor el trabajo. tiempos.txt guarda cuánto tardó cada una.

desde=${1:-1}
hasta=${2:-50}
nucleos=${3:-$(nproc)}

corre_uno() {
    f=$1
    tmp=_klu_$f
    sed 's/^\.control/.options klu\n.control/' "$f" > "$tmp"
    s=$(date +%s)
    ngspice -b "$tmp" > "${f%.cir}.out" 2>&1
    e=$(date +%s)
    rm -f "$tmp"
    echo "$f $((e - s))" >> tiempos.txt
    echo "listo $f ($((e - s)) s)"
}
export -f corre_uno

for n in $(seq "$hasta" -1 "$desde"); do printf "anillo_N%02d.cir\n" "$n"; done \
    | xargs -P "$nucleos" -I{} bash -c 'corre_uno {}'
echo "Terminado: N = $desde a $hasta"
