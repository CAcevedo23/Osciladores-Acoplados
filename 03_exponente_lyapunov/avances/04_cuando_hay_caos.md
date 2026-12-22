# Cuándo el movimiento es caótico (22-12-2026)

Programas: `experimentos/caos.py`, `experimentos/caos_ngspice.py`, `medir/figuras_caos.py`.

El caos se decide con el mayor exponente de Lyapunov: dos copias del circuito parten a 0,1 mV una de otra y se mide cuánto se separan en cada ciclo. Sobre cero, hay caos. Se exige más de 0,02 por ciclo y tres veces su error.

## Un oscilador

![Cuándo](../resultados/png/caos_cuando.png)

| R4 | Movimiento |
|---|---|
| sobre 45,4 kΩ | 1 pico |
| 38,5 a 45,4 kΩ | 2 picos (aquí están los 40 a 43 kΩ usados hasta ahora: **no es caos**) |
| 36,6 a 38,5 kΩ | 4 y 8 picos |
| **34,5 a 36,4 kΩ** | **caos**, el tramo más ancho (0,03 a 0,20 por ciclo) |
| 28 a 34,4 kΩ | caos por tramos cortos, entre ventanas periódicas (hasta 0,44 por ciclo entre 30,3 y 31,1 kΩ) |

ngspice da los mismos picos en los 22 valores de R4 probados.

Con resistencias al 1 %, placas caóticas de 200: 95 % en 30,7 kΩ, 9 % en 34, 80 % en 35, **92 % en 35,5**, 85 % en 36 y ninguna desde 37 kΩ.

## Redes en caos (R4 = 35 kΩ)

![Redes](../resultados/png/caos_redes.png)

- **Acople fuerte (2 MΩ o menos, componentes ideales):** todos iguales y la red sigue siendo caótica.
- **10 a 20 MΩ:** no se igualan, y muchas veces el caos se apaga: la red queda periódica.
- **50 MΩ:** cada uno en su propio caos, aunque al mismo ritmo.
- **Con resistencias al 1 %** hace falta 0,5 MΩ o menos para que se igualen casi siempre (97 a 100 %). A 2 MΩ: 50, 46, 19, 8, 3 y 33 % (N = 2 a 5, 6 un sentido, 6 ambos).
- A 10 y 20 MΩ siguen igualándose más los pares que reciben las mismas señales (a 10 MΩ: 36 contra 17 % en N = 4, 40 contra 11 % en N = 5, 34 contra 8 % en N = 6 un sentido).

ngspice: 18 redes (las seis, a 2, 5 y 10 MΩ) y en las 18 coincide si todos terminan iguales o no.

**Límites:** el porcentaje de redes en caos sale de 8 arranques por casilla. Con resistencias al 1 % todas las placas usan el mismo R4, sin ajustarlo por oscilador.

## Error entre ngspice y el método rápido en caos

![Error](../resultados/png/caos_error_ngspice.png)

En caos cualquier diferencia crece sola, así que se miden dos cosas (un oscilador, `caos_error.py`):

- **Punto a punto** (R4 = 35 kΩ, 40 partidas desde el mismo estado): la diferencia pasa del 10 % del pico a pico a los 29 ms de mediana, unos 32 ciclos. ngspice contra sí mismo, con paso de 5 en vez de 10 µs, la pasa a los 22 ms. Sin caos (43 kΩ) no llega al 10 % en 150 ms.
- **De forma** (2,5 s de cada uno, R4 = 30,7, 35, 35,5 y 36 kΩ): frecuencia a menos de 0,1 %, amplitud a 0,02 % o menos y exponente de Lyapunov entre 2,5 y 8 %.

En las 18 redes en caos, 147 de 150 pares quedan en el mismo estado, con E/A a menos de 0,003. Los tres distintos son los de N = 3 a 10 MΩ.
