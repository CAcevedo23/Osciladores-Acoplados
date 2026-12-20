# Simulaciones y avances

| Programa | Para qué |
|---|---|
| `gen_ring.py` | Genera el `.cir` de N osciladores |
| `rossler_rapido.py` | Simula los mismos circuitos sin ngspice |
| `compara_arranques.py` | Monte Carlo con condensadores cargados o descargados |
| `arranques_vs_R4.py` | Lo mismo para varios valores de R4 |
| `compara_ic.py` | ngspice con y sin condiciones iniciales fijas |
| `figuras_arranques.py` | Figuras de cargados o descargados, y de R4 con carga inicial |
| `estados_iniciales.py` | Patrón final según la carga inicial, N = 1 a 6 |
| `valida_rapido.py`, `valida_sensibilidad.py`, `figura_validacion.py` | Cientos de circuitos al azar en ngspice y en el método propio |
| `multiestabilidad.py`, `figura_multiestabilidad.py` | Cuántos estados finales tiene una misma placa |
| `mc_opamps.py` | Monte Carlo del offset de los opamps |
| `figuras_estados_opamps.py` | Figuras de los dos anteriores |
| `mc_condensadores.py` | Monte Carlo de los condensadores (1 a 10 %) |
| `figura_condensadores.py` | Figura del anterior |
| `compara_anillos.py`, `nube_vs_pc.py` | Anillos de ngspice contra el método propio, y PC contra nube |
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
