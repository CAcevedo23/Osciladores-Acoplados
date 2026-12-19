# Programas en Python

| Carpeta | Qué hay |
|---|---|
| `generar/` | Crean los circuitos: `gen_ring.py`, `mc_lote.py`, `ajuste_r4.py`, `ring2asc.py`, `asc2ngspice.py` |
| `simular/` | Corren las simulaciones: `rossler_rapido.py` (método propio), `corre_lote.sh`, `corre_sincronizacion.py`, `limites_ngspice.py`, `sweep_r4.py` |
| `experimentos/` | Una pregunta por programa: carga inicial, R4, R de quiebre, pares, osciladores trabados |
| `medir/` | Miden y grafican: Lyapunov, error por par, espacio-tiempo, comparación con CSV de osciloscopio |
| `convertir/` | Pasan `.dat` y `.raw` a otros formatos |

Cada programa se corre desde su carpeta y encuentra solo a los que necesita de las otras.

- [Objetivos](objetivos/README.md)
- [Simulaciones y avances](avances/README.md): qué hace cada programa
- [Circuitos](circuitos): el oscilador solo y los tres de LTspice
- [Resultados](resultados): validación de la migración
