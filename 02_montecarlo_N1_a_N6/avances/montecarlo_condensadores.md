# Monte Carlo de los condensadores (20-12-2026)

Cada oscilador tiene tres condensadores de 1 nF, uno por integrador (x, y, z). Los reales no son exactos: se sortearon con tolerancias de 1, 2, 5 y 10 %, solos y junto a las resistencias al 1 %. Programa `mc_condensadores.py`, con el [método propio corregido](../../05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md#qué-se-le-corrigió-al-método).

**Supuestos:**

- La tolerancia es 3 sigma, igual que en las resistencias: con 5 %, el 99,7 % de los condensadores queda dentro de ±5 %. Si el fabricante da la tolerancia como límite duro con una distribución más ancha, los resultados serían peores.
- Cambiar un condensador por un factor c es lo mismo que multiplicar por c las resistencias que llegan a su integrador. Así se simuló.
- Antes de correr, se comparó con ngspice en 9 circuitos con condensadores sorteados (N = 1 a 6, de 0,5 a 10 MΩ). Coinciden en todos: frecuencia a 0,07 Hz y E/A de cada par a tres decimales.

![Monte Carlo de condensadores](../resultados/png/condensadores/condensadores.png)

*a: cambio de frecuencia de un oscilador al cambiar un condensador. b: frecuencia de 500 osciladores sueltos. c: placas de N = 4 que pasan por peor par (E/A < 0,05), según Rc. d: R de quiebre mediano según N. R4 = 43 kΩ sin ajustar en b, c y d.*

## Un oscilador

| Cambio | Frecuencia |
|---|---|
| C de x +1 % | −6,7 Hz |
| C de y +1 % | −5,4 Hz |
| C de z +1 % | +0,9 Hz |
| los tres +1 % | −11,2 Hz |

- Los condensadores de **x e y mandan** la frecuencia; el de z casi no la toca y la mueve al revés.
- Entre −5 y +5 % en uno solo, el oscilador sigue en periodo 2.

500 sorteos por variante:

| Se sortea | Frecuencia (desviación) | Rango | Deja el periodo 2 |
|---|---|---|---|
| resistencias 1 % | 4,0 Hz | 1125 a 1148 Hz | 0 de 500 |
| condensadores 1 % | 3,0 Hz | 1127 a 1146 Hz | 0 de 500 |
| condensadores 2 % | 5,9 Hz | 1118 a 1155 Hz | 0 de 500 |
| condensadores 5 % | 14,8 Hz | 1092 a 1183 Hz | 1 de 500 |
| condensadores 10 % | 29,6 Hz | 1051 a 1234 Hz | 16 de 500 |
| resistencias 1 % y condensadores 5 % | 15,6 Hz | 1089 a 1186 Hz | 1 de 500 |

- **Condensadores al 1 % dispersan algo menos que las resistencias al 1 %** (3,0 contra 4,0 Hz).
- Desde 2 % ya dispersan más, y al 5 % unas 3,6 veces más. Con 5 % las resistencias casi no suman.

## Redes (200 placas por N y variante, R4 = 43 kΩ, condensadores descargados)

Placas que pasan por **peor par** (E/A < 0,05), en %:

| Se sortea | Rc | N = 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| resistencias 1 % | 0,5 MΩ | 100 | 100 | 100 | 95 | 98 |
| | 1 MΩ | 84 | 93 | 80 | 46 | 49 |
| | 2 MΩ | 58 | 54 | 28 | 5 | 6 |
| condensadores 1 % | 0,5 MΩ | 100 | 100 | 100 | 100 | 100 |
| | 1 MΩ | 98 | 99 | 98 | 78 | 84 |
| | 2 MΩ | 75 | 71 | 47 | 19 | 16 |
| condensadores 2 % | 0,5 MΩ | 98 | 98 | 97 | 78 | 82 |
| | 1 MΩ | 75 | 71 | 48 | 20 | 16 |
| | 2 MΩ | 42 | 24 | 11 | 2 | 2 |
| condensadores 5 % | 0,5 MΩ | 61 | 48 | 33 | 10 | 6 |
| | 1 MΩ | 32 | 17 | 5 | 2 | 1 |
| condensadores 10 % | 0,5 MΩ | 31 | 13 | 4 | 0 | 0 |
| resistencias 1 % y condensadores 5 % | 0,5 MΩ | 57 | 46 | 26 | 10 | 6 |
| | 1 MΩ | 32 | 18 | 6 | 2 | 2 |

- Con **condensadores al 2 %** pasan menos placas que con resistencias al 1 % al mismo Rc: con 2 MΩ, 42 a 2 % contra 58 a 6 %.
- Con **condensadores al 5 %**, ni con 0,5 MΩ pasa la mayoría de las placas de N = 4 a 6. Siguen enganchadas en frecuencia hasta 2 MΩ (todas), pero con diferencias de forma que superan el límite de 0,05.
- E/A mediano con 2 MΩ: 0,03 a 0,04 (condensadores 1 %), 0,05 a 0,07 (2 %), 0,13 a 0,19 (5 %), 0,26 a 0,39 (10 %).

### R de quiebre

Rc más alto con que todos van a la misma frecuencia (diferencia < 0,2 Hz), 100 placas, mediana en MΩ:

| Se sortea | N = 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| resistencias 1 % | 48 | 43 | 30 | 18 | 20 |
| condensadores 1 % | 60 | 54 | 42 | 27 | 28 |
| condensadores 2 % | 30 | 27 | 20 | 14 | 13 |
| condensadores 5 % | 12 | 11 | 8 | 6 | 6 |
| condensadores 10 % | 7 | 6 | 4 | 3 | 3 |
| resistencias 1 % y condensadores 5 % | 12 | 12 | 8 | 6 | 6 |

- El quiebre cae **más o menos en proporción a la dispersión de frecuencias**: del 1 al 5 % baja unas 5 veces.
- Con N baja igual que con las resistencias, y N = 5 y N = 6 quedan parecidos ([carpeta 10](../../10_R_quiebre_segun_N/avances/README.md)).

## ¿Sirve ajustar R4?

Igual que antes, se ajustó R4 de cada oscilador para igualar las frecuencias, dentro de 39 a 45 kΩ.

| Se sortea, con R4 ajustado | Diferencia de frecuencias que queda (mediana, N = 2 a 6) | Pasan por peor par con 2 MΩ (N = 2 a 6) | Enganchadas con 50 MΩ |
|---|---|---|---|
| resistencias 1 % y condensadores 1 % | 0,0 a 0,2 Hz | 63, 52, 28, 10, 14 % | 98, 94, 90, 84, 81 % |
| resistencias 1 % y condensadores 2 % | 0,0 a 2,8 Hz | 48, 32, 11, 4, 4 % | 92, 80, 72, 62, 52 % |
| resistencias 1 % y condensadores 5 % | 1,8 a 18,9 Hz | 22, 6, 2, 0, 0 % | 56, 34, 20, 12, 4 % |

- **Hasta 2 % el ajuste de R4 alcanza** a igualar casi todas las frecuencias. Con 5 % no: R4 solo corre la frecuencia unos −15 a +6 Hz, y los condensadores la mueven más.
- Aun con las frecuencias iguales, el E/A mediano con 2 MΩ queda en 0,05 a 0,06 con 2 %: igualar la frecuencia no iguala la forma.
- Con R4 ajustado y 1 %, más de la mitad de las placas sigue enganchada hasta el tope de la búsqueda (2000 MΩ), en todos los N. Ahí el quiebre ya no mide acoplamiento, solo que las frecuencias quedaron iguales, así que en esas variantes conviene mirar el E/A.

## En resumen

- **Condensadores al 1 % equivalen a resistencias al 1 %**, incluso un poco mejor.
- **Desde 2 % pesan más que las resistencias.** Al 5 % separan la forma tanto como el offset de 5 mV de los opamps, y además rompen la frecuencia común mucho antes: con N = 6, quiebre de 6 MΩ contra 28 MΩ con offset y 20 MΩ con resistencias.
- Para que el ajuste de R4 sirva, los condensadores de x e y tienen que estar al 2 % o mejor. Medirlos y emparejarlos por oscilador es otra forma de lograrlo.

## Cómo repetirlo

```
cd 01_programas_python/experimentos
python3 mc_condensadores.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/condensadores
python3 ../medir/figura_condensadores.py ../../02_montecarlo_N1_a_N6/resultados/csv/condensadores -o ../../02_montecarlo_N1_a_N6/resultados/png/condensadores/condensadores.png
```

Unas 1 h 20 min con dos núcleos. Se puede cortar y volver a lanzar: sigue desde donde quedó (`hechas.txt`).
