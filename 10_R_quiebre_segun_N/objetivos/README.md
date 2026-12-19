# Objetivos

| Objetivo | Estado | Se cumple cuando | Evidencia o qué falta |
|---|---|---|---|
| Obtener R_quiebre para N = 2 a 6 con componentes al 1 % | listo en simulación | hay mediana y dispersión con 200 placas por N | `resultados/csv/r_quiebre_resumen.csv` |
| Ver cómo sigue con más osciladores | listo hasta N = 20 | la mediana en anillos muestra una tendencia | `resultados/png/r_quiebre_vs_N.png` |
| Explicar de qué depende | listo para N = 2; aproximado para 3 a 6 | una fórmula predice el quiebre de cada placa | error mediano de 2 % con N = 2 y de 10 a 26 % con 3 a 6 |
| Comprobarlo con ngspice | listo en 4 placas y un caso conocido | ngspice engancha antes y suelta después del valor | `circuitos/cir/` |
| Comprobarlo en una placa real | pendiente | se mide el quiebre de dos osciladores con Δf conocida | depende de las mediciones de RO |
