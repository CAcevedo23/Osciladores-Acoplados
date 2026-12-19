#!/bin/bash
# corre_lote.sh - simula en ngspice los .cir de la carpeta actual que todavía no tienen resultado.
#
# Uso (dentro de la carpeta de la tanda, en Ubuntu):
#   bash ../../../scripts/corre_lote.sh                 -> todos los *.cir pendientes, 4 núcleos
#   bash ../../../scripts/corre_lote.sh "mc_N3_0[0-4]*.cir" 4   -> solo esos, con 4 núcleos
#
# - Se salta los que ya tienen su _resumen.txt con resultado: si cortas con Ctrl+C o se apaga el PC,
#   al volver a lanzarlo sigue donde quedó (el que estaba a medias se repite entero).
# - Usa pocos núcleos a propósito (por defecto 4) para que el PC siga usable.
# - Después de cada corrida deja también los datos en .csv (dat2csv.py).
# - Agrega ".options klu" en una copia temporal (más rápido, mismos resultados); el .cir no cambia.

patron=${1:-"*.cir"}
nucleos=${2:-4}

corre_uno() {
    f=$1
    base=${f%.cir}
    tmp=_klu_$f
    sed 's/^\.control/.options klu\n.control/' "$f" > "$tmp"
    s=$(date +%s)
    ngspice -b "$tmp" > "$base.out" 2>&1
    e=$(date +%s)
    rm -f "$tmp"
    # copia de los datos en CSV (tiempo, x1, y1, z1, ...) junto al .dat
    [ -f "$base.dat" ] && python3 "$DAT2CSV" "$base.dat" 2>/dev/null
    echo "$f $((e - s))" >> tiempos.txt
    echo "listo $f ($((e - s)) s)"
}
export DAT2CSV="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../convertir/dat2csv.py"
export -f corre_uno

rm -f _klu_*.cir
pendientes=()
for f in $patron; do
    [ -e "$f" ] || continue
    case "$f" in _klu_*) continue ;; esac
    base=${f%.cir}
    if grep -q "E/A=\|f=" "${base}_resumen.txt" 2>/dev/null; then continue; fi
    pendientes+=("$f")
done
echo "${#pendientes[@]} pendientes, $nucleos a la vez"
[ ${#pendientes[@]} -eq 0 ] && exit 0
printf "%s\n" "${pendientes[@]}" | xargs -P "$nucleos" -I{} bash -c 'corre_uno {}'
echo "Terminado"
