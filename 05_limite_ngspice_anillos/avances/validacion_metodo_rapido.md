# ¿Se puede confiar en el método rápido? (20-12-2026)

El método propio (`rossler_rapido.py`) se comparó con ngspice en **350 circuitos sorteados**: 300 de N = 1 a 10 con Rc de 1 a 20 MΩ, y 50 de N = 2 a 6 con Rc = 50 MΩ. La primera comparación mostró qué le faltaba al método; se corrigió y se repitió todo.

Un caso **coincide** si el E/A de todos sus pares conectados difiere en menos de 0,02.

## Qué se le corrigió al método

Suponía opamps infinitamente rápidos. Ahora incluye, a primer orden, el retraso de cada opamp (3 MHz, el valor de `models.lib`) y la carga que guarda el diodo. **No se ajustó ningún número a mano.**

| | Antes | Corregido |
|---|---|---|
| Diferencia de frecuencia con ngspice (mediana de 300) | 3,8 Hz | 0,3 Hz |
| Diferencia de frecuencia con ngspice a paso fino (24 casos, mediana) | | 0,07 Hz |
| Coinciden, N = 1 a 7 | 209 de 210 | 206 de 210 |
| Coinciden, N = 8 a 10 | 69 de 90 | 76 de 90 |
| Coinciden a 50 MΩ, N = 2 a 6 | 35 de 50 | 42 de 50 |

Con `ROSSLER_BANDA=0` corre la versión anterior.

## 300 circuitos, Rc de 1 a 20 MΩ

![Validación](../resultados/png/validacion/validacion.png)

30 por cada N. Se sortean las resistencias (1 %), R4 (38 a 50 kΩ), Rc y la carga inicial (±0,3 V). Se simulan 0,4 s y se miden los últimos 0,1 s. N = 2 a 6 usa las conexiones de la carpeta 04 y N = 7 a 10, anillos.

| N | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Coinciden, de 30 | 30 | 29 | 30 | 30 | 28 | 29 | 30 | 26 | 27 | 23 |
| Diferencia de E/A, mediana | – | 0,0002 | 0,0002 | 0,0002 | 0,0005 | 0,0005 | 0,0002 | 0,0007 | 0,001 | 0,004 |
| Segundos de ngspice | 1,1 | 4,0 | 6,4 | 8,8 | 11 | 15 | 20 | 27 | 35 | 43 |

El método propio tarda menos de 0,05 s en cada uno. Para la pregunta "¿E/A promedio bajo 0,05?", los dos responden igual en 269 de 270 casos.

## ngspice también se equivoca

ngspice avanza con un paso de hasta 10 µs. En 24 casos dudosos se repitió con un paso de 2 µs y tolerancia 100 veces más estricta, como árbitro:

- **En los 7 que comparten frecuencia, el método corregido coincide con el árbitro en los 7.** El método anterior coincidía en 2 y ngspice con el paso de siempre, en 4.
- En N = 5 (repetición 19), N = 8 (18) y N = 10 (6), ngspice con 10 µs terminaba en **otro estado final**.
- Los otros 17 no comparten frecuencia o recién se están enganchando. Ahí el E/A cambia a cada momento y ninguno de los tres coincide siempre.

## Con Rc = 50 MΩ

Es donde hay más estados finales. 10 placas por N, con R4 ajustado, 2 s por caso, ngspice con paso de 4 µs:

| N | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| Coinciden, de 10 | 10 | 10 | 10 | 5 | 7 |

De los 8 distintos: tres parten en un borde entre dos estados (1 mV en la carga inicial cambia el final); dos difieren solo en 0,02 y 0,04; uno todavía se está moviendo. Los otros dos terminan en estados distintos, y el árbitro le dio la razón una vez a cada método.

## Cómo usarlo

- **N = 1 a 4:** sirve para casos sueltos y para estadística, en todo el rango probado.
- **N = 5 y 6:** igual hasta 20 MΩ. A 50 MΩ, para estadística; un caso particular hay que confirmarlo en ngspice.
- **N = 8 o más:** para estadística y tendencias. Los que comparten frecuencia coinciden casi siempre; los sueltos, no.
- En ngspice, si importa en qué estado termina un caso, conviene un paso de 2 a 4 µs.

**Límites:** no se probó R4 bajo 38 kΩ (caos), ni más de N = 10 con componentes sorteados. No sirve para osciladores trabados, porque no satura los opamps.

## ¿Qué cambió en los otros resultados?

Se repitieron los ocho experimentos hechos con el método propio. **Ninguna conclusión cambia:**

| Experimento | Mayor cambio |
|---|---|
| R de quiebre (carpeta 10) | medianas, menos de 3 % |
| Pares sincronizados | E/A, 0,002 |
| Patrones según la carga inicial | 1 a 2 puntos |
| Cargados o descargados | 4 a 5 puntos |
| Barrido de R4 (carpeta 08) | 0,1 a 0,2 kΩ en los bordes; 4 puntos en las redes |
| Multiestabilidad | de 75 placas, 3 más con varios estados |
| Opamps | 3 puntos |
| **R4 y carga inicial** | **19 puntos, en 34 kΩ con 2 MΩ (caos)**; hasta 12 con 50 MΩ |

## Tablas y programas

En `resultados/csv/validacion/`: `validacion.csv` (corregido), `validacion_version_anterior.csv`, `validacion_50M.csv`, `arbitro_paso_fino.csv`. `sensibilidad.csv` y `largo.csv` son de la versión anterior.

```
cd 01_programas_python/experimentos
python3 valida_rapido.py --reps 30 --salida validacion.csv
python3 valida_rapido.py --N 2 3 4 5 6 --reps 10 --Rc 50 --paso 4u --salida validacion_50M.csv
```

Los circuitos no se guardan: el programa los arma con su semilla (N, repetición) y salen siempre iguales.
