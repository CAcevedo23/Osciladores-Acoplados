# Monte Carlo de las redes corregidas, par por par (22-12-2026)

Redes de `redes.py` (N = 2 a 6). Se mide **cada par**, conectado o no. Un par es "igual" si E/A < 0,05.

| Variante | Qué cambia en cada repetición | Repeticiones |
|---|---|---|
| normal | solo la carga inicial, al azar (±0,3 V); componentes ideales | 200 |
| mc_azar | resistencias al 1 % con R4 ajustado, y la carga | 200 |
| mc_0V | resistencias al 1 % con R4 ajustado, desde 0 V | 100 |
| mc_opamps | lo anterior y offset en cada opamp (sigma 5 mV) | 100 |

Una de las placas de N = 5 y otra de N = 6 en un sentido no se pueden igualar dentro de período 2 y se descartan.

## Repeticiones con todos los pares iguales (%)

| Variante | Rc | N = 2 | 3 | 4 | 5 | 6 un sentido | 6 ambos |
|---|---|---|---|---|---|---|---|
| normal | 50 MΩ | 60 | 28 | 15 | 10 | 5 | 47 |
| normal | 20 MΩ | 64 | 100 | 82 | 100 | 92 | 100 |
| normal | 10 y 2 MΩ | 100 | 100 | 100 | 100 | 100 | 100 |
| 1 %, al azar | 50 MΩ | 26 | 4 | 0 | 0 | 0 | 0 |
| 1 %, al azar | 2 MΩ | 72 | 64 | 42 | 24 | 16 | 42 |
| 1 %, desde 0 V | 2 MΩ | 68 | 64 | 38 | 23 | 16 | 37 |
| 1 % y offset, desde 0 V | 2 MΩ | 6 | 0 | 0 | 0 | 0 | 0 |

## Qué pares se igualan más

![Mapa](../resultados/png/pares_redes_corregidas/mapa_pares.png)

Con acople débil (50 MΩ) mandan los pares que **reciben las mismas señales**, aunque no estén conectados entre sí:

| Red | Pares | Ideal | Los conectados | Con 1 % | Los conectados |
|---|---|---|---|---|---|
| N = 4 | 2-3, 1-4 | 49 % | 28 % | 15 % | 12 % |
| N = 5 | 2-5 | 54 % | 16 % | 17 % | 9 % |
| N = 6, un sentido | 1-4, 2-5, 3-6 | 53 % | 16 % | 17 % | 7 % |
| N = 6, ambos sentidos | 1-4, 2-5, 3-6 | 65 % | 57 % | 26 % | 23 % |

(En N = 5, "los conectados" no incluye al 2-5, que también está conectado.) Con acople fuerte (2 MΩ) la ventaja desaparece y los conectados quedan igual o algo mejor. Las diferencias entre pares equivalentes por simetría son azar.

## 50 repeticiones por red

![50 repeticiones](../resultados/png/pares_redes_corregidas/cincuenta_repeticiones.png)

Rc = 50 MΩ. Osciladores que quedan con el pico alto al revés de la mayoría, componentes ideales:

| Red | Ninguno | Uno | Dos | Tres |
|---|---|---|---|---|
| N = 2 | 30 | 20 | | |
| N = 3 | 12 | 38 | | |
| N = 4 | 9 | 23 | 18 | |
| N = 5 | 3 | 18 | 29 | |
| N = 6, un sentido | 4 | 11 | 26 | 9 |
| N = 6, ambos sentidos | 20 | 0 | 18 | 12 |

## Qué dato del opamp pesa

![Opamp](../resultados/png/pares_redes_corregidas/datos_opamp.png)

Se sortea un dato a la vez, con los límites de la hoja de datos del TL082C. Variación (desviación estándar) de la frecuencia de un oscilador:

| Dato | Hz |
|---|---|
| **offset** | **3,5** |
| ancho de banda (supuesto ±30 %) | 0,077 |
| ganancia de lazo abierto | 0,009 |
| corriente de entrada | 0,002 |
| resistencia de salida (supuesto ±30 %) | 0,001 |
| voltaje de saturación, rechazo de modo común | 0 |
| *resistencias al 1 %, para comparar* | *4,2* |

El offset más dañino es el del inversor U8 (2,6 Hz) y el de la etapa del diodo U4 (1,9 Hz). La señal cambia a lo más a 0,004 V/µs, muy lejos del slew rate.

Placas, de 60, con todos los pares bajo 0,05 a 2 MΩ, solo con offset:

| Sigma del offset | N = 2 | 3 | 4 | 5 | 6 un sentido | 6 ambos |
|---|---|---|---|---|---|---|
| 0,5 mV | 60 | 60 | 60 | 60 | 60 | 60 |
| 1 mV | 56 | 56 | 49 | 50 | 42 | 44 |
| 2 mV | 34 | 18 | 8 | 3 | 0 | 0 |
| 3,3 mV | 18 | 4 | 0 | 0 | 0 | 0 |

## Contra ngspice

![ngspice](../resultados/png/pares_redes_corregidas/ngspice_contra_rapido.png)

Se repitieron en ngspice 42 sesenta de las mismas corridas (misma placa, R4, carga, offsets y paso de 10 µs), con todas las redes:

| Rc | Corridas | Coinciden (ningún par difiere más de 0,02) | Mayor diferencia de una corrida, mediana |
|---|---|---|---|
| 2 MΩ | 24 | 24 | 0,00002 |
| 10 MΩ | 12 | 12 | 0,0002 |
| 50 MΩ | 24 | 22 | 0,001 |

Las dos que no coinciden parten en un borde: con 1 mV de diferencia en la carga, el método rápido también cambia de final (15 de 24 y 3 de 24 veces; en tres corridas de control, 0 de 24).

La comparación mostró un error del método rápido: la carga de la salida y contaba solo las señales que el oscilador recibe, no las que envía. Afectaba solo a N = 5. Corregido, la mayor diferencia de N = 5 con componentes ideales a 50 MΩ bajó de 0,025 a 0,003, y todo N = 5 se repitió.

Falta el resto: las 14 400 corridas tomarían unos 19 días de un núcleo. Las 50 repeticiones por red a 50 MΩ (ideales y con 1 %) toman unas 31 horas de un núcleo. Se puede cortar y seguir:

```
cd 01_programas_python/experimentos
python3 ngspice_pares.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/ngspice_pares --rc 50 --variantes normal,mc_azar --hasta 50 --nucleos 4
python3 ngspice_pares.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/ngspice_pares --junta
```

Programas: `pares_monte_carlo.py`, `mc_datos_opamp.py`, `ngspice_pares.py`, `figuras_pares.py`.
