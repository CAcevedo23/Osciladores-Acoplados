# Simulaciones y avances (19-12-2026)

![R de quiebre](../resultados/png/r_quiebre_vs_N.png)

> Cifras y tablas del 20-12-2026, con el [método propio corregido](../../05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md#qué-se-le-corrigió-al-método).
> Ninguna mediana cambió más de 3 %. La figura y las variantes de N = 5 son las anteriores.

Resistencias al 1 %, R4 = 43 kΩ en todos **sin ajustar**, condensadores en 0 V, método propio. El quiebre es el Rc más alto con que todos los osciladores tienen la misma frecuencia (diferencia menor a 0,2 Hz).

| N | Conexión | Placas | R de quiebre, mediana | 80 % de las placas |
|---|---|---|---|---|
| 2 | 1⇄2 | 200 | 46 MΩ | 15 a 248 MΩ |
| 3 | todos con todos | 200 | 43 MΩ | 20 a 94 MΩ |
| 4 | cuadrado | 200 | 30 MΩ | 16 a 63 MΩ |
| 5 | lazo en un sentido y centro | 200 | 17 MΩ | 9 a 33 MΩ |
| 6 | anillo | 200 | 20 MΩ | 12 a 34 MΩ |
| 8 | anillo | 30 | 16 MΩ | 9 a 24 MΩ |
| 10 | anillo | 30 | 14 MΩ | 10 a 20 MΩ |
| 12 | anillo | 30 | 14 MΩ | 9 a 19 MΩ |
| 15 | anillo | 30 | 12 MΩ | 9 a 16 MΩ |
| 20 | anillo | 30 | 11 MΩ | 7 a 17 MΩ |

- **Con más osciladores el quiebre baja:** hace falta acoplar más fuerte. La excepción es N = 5, que queda por debajo de N = 6.
- **Lo que manda es cuánto difieren las frecuencias propias (Δf).** Con N = 2, R_quiebre = 1/(2π C Δf), o sea unos 160 MΩ dividido por Δf en Hz. La fórmula sale del circuito, sin ajustar nada, y acierta con un error mediano de 2 %.
- Con más osciladores es más probable que alguno se aleje del resto: la Δf mediana sube de 3,5 Hz (N = 2) a 9,8 Hz (N = 6) y 15 Hz (anillo de 20).
- **Con Rc = 50 MΩ** siguen enganchadas el 44, 41, 19, 0 y 2 % de las placas (N = 2 a 6). **Con 5 MΩ, todas.**

## ¿Por qué N = 5 es más frágil?

| Variante | R de quiebre, mediana |
|---|---|
| como está: lazo en un sentido y centro | 17 MΩ |
| sin el oscilador del centro (quedan 4) | 16 MΩ |
| lazo en ambos sentidos y centro | 27 MΩ |

**No es el oscilador del centro: es que el lazo va en un solo sentido.** Sacar el centro casi no cambia nada; conectar el lazo en ambos sentidos sube el quiebre cerca de 60 %. Esto vale para el quiebre; no se repitió para la sensibilidad a la carga inicial.

## Contraste con ngspice

- N = 3 con R4 = 43/41/40 kΩ: 24,1 MΩ con el método propio, 24,5 a 24,6 MΩ en ngspice (1,8 % de diferencia).
- Placa 1 de N = 2, 4, 5 y 6: en los cuatro casos ngspice sigue enganchado 5 % antes del quiebre y se suelta 5 % después.

## Límites

- "Quiebre" es perder la frecuencia común. Estar sincronizado con E/A < 0,05 exige un Rc bastante menor (carpeta 02).
- Si se ajusta R4 para igualar frecuencias, el quiebre sube mucho: estos valores son para placas sin ajustar.
- Solo se sortean resistencias. Con condensadores al 5 % el quiebre baja unas 5 veces ([Monte Carlo de condensadores](../../02_montecarlo_N1_a_N6/avances/montecarlo_condensadores.md#r-de-quiebre)).

```
python3 r_quiebre.py --validar
python3 r_quiebre.py --salida ../../10_R_quiebre_segun_N/resultados/csv
```
