# Simulaciones y avances

| Programa | Para qué |
|---|---|
| `gen_ring.py` | Genera el `.cir` de N osciladores |
| `rossler_rapido.py` | Simula los mismos circuitos sin ngspice |
| `compara_arranques.py` | Monte Carlo con condensadores cargados o descargados |
| `arranques_vs_R4.py` | Lo mismo para varios valores de R4 |
| `compara_ic.py` | ngspice con y sin condiciones iniciales fijas |
| `pares_dominantes.py` | Prueba si los pares sincronizados mandan sobre el resto |
| `r_quiebre.py` | Rc en que se pierde la sincronía, por placa y por N |
| `barrido_R4.py` | Bifurcación, sincronía y espacio-tiempo al subir R4 |
| `estado_trabado.py` | Osciladores que parten con los opamps saturados |
| `compara_RO.py` | Pone un CSV del osciloscopio sobre la simulación |
| `mide_peor_par.py` | Error de cada par en un `.dat` o `.csv` |
| `ajuste_r4.py`, `mc_lote.py`, `corre_lote.sh`, `analizar_mc.py`, `corre_sincronizacion.py` | Monte Carlo en ngspice |
| `lyapunov.py`, `analyze_st.py`, `figura_topologias.py`, `tabla_anillos.py`, `sweep_r4.py` | Medidas y figuras |
| `asc2ngspice.py`, `ring2asc.py`, `leer_raw_ltspice.py`, `dat2csv.py`, `limites_ngspice.py` | Conversión y apoyo |

Los programas están agrupados por función; ver el [README](../README.md) de la carpeta.

**Documentos:** [migración desde LTspice](01_migracion_ltspice_ngspice.md), [guía de ngspice](GUIA_NGSPICE.md), [esquemáticos de LTspice](06_ltspice.md).
