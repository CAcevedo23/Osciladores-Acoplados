# El método rápido, más parecido a ngspice (21-12-2026)

Tres cambios en `rossler_rapido.py`, comparados con las corridas de ngspice que ya estaban en el repositorio (no se corrió ngspice de nuevo):

1. **Regla del trapecio con el paso de `.tran`**, la misma de ngspice: reproduce también su error de paso.
2. **Ancho de banda del TL082 calculado desde su par de entrada:** 14,75 % mayor que el valor usado antes. No se ajustó a mano.
3. **Saturación de los opamps**, a 1,52 V de la alimentación.

| | Antes | Ahora |
|---|---|---|
| Diferencia de frecuencia, 300 circuitos (mediana) | 0,28 Hz | 0,07 Hz |
| Diferencia de amplitud (mediana) | 0,07 % | 0,01 % |
| Coinciden, N = 1 a 7 | 206 de 210 | 207 de 210 |
| Coinciden, N = 8 a 10 | 76 de 90 | 75 de 90 |
| Coinciden a 50 MΩ, N = 2 a 6 | 42 de 50 | 46 de 50 |
| Diferencia de frecuencia a 50 MΩ (mediana) | 0,04 Hz | 0,06 Hz |
| Trabados: acierta cuántos oscilan (N = 3) | no se podía | 56 de 56 |

**Lo que sigue distinto:** el voltaje al que queda un oscilador trabado (−13,5 V contra −8,5 a −12,7 V en ngspice), y los circuitos de N ≥ 8 que no comparten frecuencia.

Los resultados anteriores del repositorio se hicieron con la versión anterior y no se han repetido.

## Actualización (22-12-2026)

La carga de la salida y ahora cuenta las señales que cada oscilador envía, además de las que recibe. Cambia solo las redes donde no son iguales, como N = 5. Comparación con 60 corridas nuevas de ngspice en `02_montecarlo_N1_a_N6/avances/pares_redes_corregidas.md`.
