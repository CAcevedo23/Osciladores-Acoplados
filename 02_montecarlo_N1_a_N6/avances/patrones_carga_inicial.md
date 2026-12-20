# Patrones según la carga inicial, N = 1 a 6 (19-12-2026)

> Cifras del 20-12-2026, con el [método propio corregido](../../05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md#qué-se-le-corrigió-al-método).

Resistencias ideales y R4 = 43 kΩ, para que toda diferencia venga de la carga inicial de los condensadores. Programa `estados_iniciales.py`, método propio.

Con R4 = 43 kΩ cada oscilador alterna un pico alto y uno bajo: su ciclo completo son dos vueltas, 720°. Dos osciladores pueden ir a la misma frecuencia y en fase, y aun así uno hacer el pico alto cuando el otro hace el bajo. Eso es tener **los picos al revés**.

## Un oscilador: la carga decide en qué punto del ciclo queda

![Mapa de carga](../resultados/png/estados_iniciales/mapa_carga_N1.png)

Cada punto es una simulación con esa carga inicial en x e y (z = 0 V). El color dice en qué punto del ciclo de 720° está el oscilador 0,5 s después; en gris, se trabó.

- El mapa es una **espiral con bordes bruscos**: al cruzar un borde se salta 360°, o sea, se cambia de pico. A y B parten con 20 mV de diferencia y terminan con los picos al revés.
- Cerca de 0 V la espiral se aprieta cada vez más. Por eso partir de 0 V con un ruido distinto en cada oscilador es lanzar una moneda, y solo sincroniza si todos reciben el mismo empujón.
- Entre −0,3 y 0,3 V no se trabó ninguno. Con cargas más grandes (x de ±1 V, y de ±3 V) se traba el 44 % del mapa.

**¿Cuánto se tienen que parecer las cargas?** Dos osciladores sueltos, con cada condensador movido al azar en ±δ alrededor de un mismo punto:

| δ | Punto de partida al azar | Alrededor de 0 V |
|---|---|---|
| ±1 mV | 0,8 % | 49 % |
| ±3 mV | 2,6 % | 51 % |
| ±10 mV | 9 % | 50 % |
| ±30 mV | 24 % | 49 % |
| ±50 mV | 35 % | 49 % |
| ±100 mV | 47 % | 49 % |
| ±200 mV | 49 % | 49 % |
| ±300 mV | 49 % | 50 % |

Porcentaje de pares con los picos al revés; 50 % es azar puro.

**Los tres condensadores importan parecido.** Cambiando la carga de uno solo, el oscilador cambia de pico en 46 % (x), 37 % (y), 44 % (z) de los casos.

## Redes de 2 a 6: pocos estados finales

![Catálogo de patrones](../resultados/png/estados_iniciales/catalogo_patrones.png)

1000 arranques al azar (±0,3 V en cada condensador) por N y por Rc.

1. **Los estados finales son pocos y siempre los mismos:** 2 para N = 2 y 3, 4 para N = 4, 16 más una onda para N = 5, y 8 más la onda para N = 6. (En N = 2, 3, 4 y 6 se cuentan como uno los que son iguales por simetría.) La carga inicial solo elige cuál.
2. **Cada patrón tiene su E/A.** Con componentes ideales, medir E/A por par permite reconocer el patrón. La onda se distingue sola: 1,08 en N = 6 y más de 1 en N = 5. (En N = 4 apareció una sola vez en 1000 arranques a 50 MΩ.)
3. **Al acoplar más fuerte desaparecen primero los que están solos.** Un oscilador al revés entre dos vecinos del otro turno se corrige; un bloque de vecinos al revés aguanta más. En N = 4, uno solo baja de 47 % (50 MΩ) a 0 % (20 MΩ), y dos juntos, de 27 a 20 %.
4. **N = 3 se arregla entero con 20 MΩ:** en un triángulo el que va al revés siempre está solo.
5. **Con 5 MΩ o menos** todos terminan juntos, salvo la onda de N = 6, que sigue en 8 a 13 % de los arranques.

## ¿Se puede predecir?

Con 50 MΩ, sí: basta simular cada oscilador solo, con su carga, y ver en qué punto del ciclo queda. Comparar esos puntos acierta si el par quedará al revés en 82 a 94 % de los pares. Con 20 MΩ acierta 84 % en N = 2. Con 10 MΩ o menos ya no sirve: manda el acoplamiento.

## Límites

- Con resistencias reales los E/A se corren y dos patrones de E/A parecido se pueden confundir.
- El método propio no satura los opamps: "se traba" significa que y pasó de 5 V.

Tablas en `resultados/csv/estados_iniciales/`: `mapa_N1`, `censo`, `prediccion`, `dispersion`, `parecido_cargas`, `condensadores`.

```
cd 01_programas_python/experimentos
python3 estados_iniciales.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/estados_iniciales
```
