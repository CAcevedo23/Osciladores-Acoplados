> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Sincronización de 1 a 6 osciladores

Monte Carlo en ngspice con **Rc = 2 MΩ**, **todos los condensadores en 0 V al partir**, resistencias sorteadas al 1 % (3 sigma), R4 de cada oscilador ajustado para igualar frecuencias y ±9 V. 50 placas por configuración, 0,8 s cada una. El límite es E/A < 0,05.

![Resumen](../resultados/png/Rc_2M/sincronizacion_1_a_6.png)

## Resultado

| N | Carpeta | Pasan por promedio | **Pasan por peor par** | Falsos positivos | Pares bajo 0,05 | Mejor placa: promedio / peor par |
|---|---|---|---|---|---|---|
| 1 | `N1_un_oscilador/` | no aplica (1136,4 Hz, período 2) | | | | resistencias ideales |
| 2 | `N2_dos/` | 35 de 50 | **35 de 50** | 0 | 70 % | placa 3: 0,003 / 0,003 |
| 3 | `N3_todos_con_todos/` | 39 de 50 | **26 de 50** | 13 | 73 % | placa 14: 0,004 / 0,005 |
| 4 | `N4_cuadrado/` | 43 de 50 | **20 de 50** | 23 | 74 % | placa 9: 0,009 / 0,015 |
| 5 | `N5_lazo_dirigido_con_centro/` | 41 de 50 | **12 de 50** | 29 | 74 % | placa 35: 0,009 / 0,013 |
| 6 | `N6_anillo/` | 46 de 50 | **9 de 50** | 37 | 77 % | placa 9: 0,012 / 0,023 |
| | **Total** | 204 de 250 | **102 de 250** | 102 | | |

## Por qué el promedio engaña
Con más osciladores parece que sincronizan mejor (35 → 46 placas), pero no es así. Las 250 placas van a la misma frecuencia con un desfase fijo de hasta 9,6°: es sincronización de fase, no completa. El error E/A promedia todos los pares conectados y, al haber más pares, los buenos esconden al malo.

Ejemplo, placa 36 de N = 6: el promedio es 0,046 y pasa, pero el par 1-2 tiene 0,121, más del doble del límite.

## Cómo se evita el falso positivo
1. **Mirar el peor par.** Una placa cuenta solo si todos sus pares conectados quedan bajo 0,05.
2. **Informar las dos cifras**, promedio y peor par. Si difieren mucho, hay un par que falla.
3. **Comparar por pares al cambiar N.** Por separado, entre el 70 y el 77 % de los pares queda bajo 0,05 con cualquier N: los pares casi no mejoran. Lo que cambia es cuántos tienen que cumplir a la vez.

Las columnas `EA_peor_par`, `peor_par` y `falso_positivo` están en los CSV. Para medir otra corrida, o datos del osciloscopio: `python3 mide_peor_par.py archivo.csv --pares 1-2 2-3 ...`

## Con 200 placas y sin promediar

![200 placas](../resultados/png/Rc_2M/montecarlo_200_placas.png)

El mismo Monte Carlo ampliado a 200 placas por N (199 con N = 6: la 77 no se puede igualar con R4). Las placas 51 a 200 se simularon 0,3 s, que da el mismo error que 0,8 s.

| N | Pasan por promedio | Pasan por peor par | Peor instante del peor par (mediana) |
|---|---|---|---|
| 2 | 145 de 200 (72 %) | 145 de 200 (72 %) | 0,051 |
| 3 | 177 de 200 (88 %) | 129 de 200 (64 %) | 0,075 |
| 4 | 178 de 200 (89 %) | 90 de 200 (45 %) | 0,097 |
| 5 | 173 de 200 (86 %) | 48 de 200 (24 %) | 0,121 |
| 6 | 187 de 199 (94 %) | 49 de 199 (25 %) | 0,117 |

"Peor instante" no promedia ni en el tiempo ni entre pares. Datos: `montecarlo_200_placas.csv` y `montecarlo_200_placas_por_par.csv`. Estas cifras reemplazan a las de 50 placas para comparar configuraciones.

## Mapa de error por par

![Error de cada par](../resultados/png/Rc_2M/mapa_error_por_par.png)

Dos placas de N = 6: la 36 (falso positivo) y la 9 (la mejor). Cada columna es un par conectado y el color es su error en cada instante. En la 36, el par 1-2 falla todo el tiempo aunque el promedio de la placa pase.

## Cómo leer la figura
Los mapas a-f usan los mismos ejes que los de RO: oscilador en horizontal, tiempo hacia arriba y señal x. Gris: solo de fase. Naranja: falso positivo. Azul: casi completa, todos los pares bajo 0,05. Rojo: prácticamente completa, todos los pares bajo 0,01 (10 placas con N = 2, 2 con N = 3 y ninguna con 4, 5 o 6). Ninguna llega a error cero, porque sus resistencias son distintas. Los límites 0,05 y 0,01 son convenciones.

## Notas
- En las 250, los osciladores alternan juntos el pico alto y el bajo del período 2. Lo que separa a las que no pasan es la diferencia entre sus resistencias, no el arranque.
- Conexiones: 2 = 1⇄2; 3 = todos con todos; 4 = cuadrado 1⇄2⇄4⇄3⇄1; 5 = lazo 1→2→4→3→1 en un sentido + 5⇄1, 5⇄2; 6 = anillo.

## Qué hay en cada carpeta
- `N*_placaXXX_4s.cir` y `_resumen.txt`: la mejor placa, lista para correr.
- `N*_mejor_placa.png` y `_ultimos_100ms.csv`: su figura y sus señales.
- `N*_resultados.csv`: las métricas de las 50 placas.
- `placas/`: el netlist y el resumen de cada una de las 50.

## Repetir
Desde la carpeta de cada circuito: `ngspice N5_placa035_4s.cir`. Para todas: `python3 corre_sincronizacion.py` desde aquí; genera de nuevo los netlists en `N*/` (no en `placas/`), unos 35 min con 2 núcleos.

## Límites
Solo se sortean resistencias, no condensadores ni opamps. Es el circuito ideal con un diodo y el acoplador corregido.
