# ¿Se puede confiar en el método rápido? 300 comparaciones con ngspice (19-12-2026)

30 circuitos por cada N de 1 a 10, cada uno simulado en ngspice y en el método propio (`rossler_rapido.py`), los dos en la nube. En cada caso se sortean las resistencias (1 %), R4 (38 a 50 kΩ), Rc (1 a 20 MΩ) y la carga inicial (±0,3 V). Se simulan 0,4 s y se miden los últimos 0,1 s. N = 2 a 6 usa las conexiones de la carpeta 04 y N = 7 a 10, anillos.

Un caso **coincide** si el E/A de todos sus pares conectados difiere en menos de 0,02.

![Validación](../resultados/png/validacion/validacion.png)

| N | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Coinciden, de 30 | 30 | 30 | 30 | 30 | 29 | 30 | 30 | 26 | 24 | 19 |
| Diferencia de E/A, mediana | – | 0,0005 | 0,0008 | 0,0004 | 0,002 | 0,001 | 0,0009 | 0,001 | 0,002 | 0,006 |
| Segundos de ngspice | 1,1 | 4,0 | 6,4 | 8,8 | 11 | 15 | 20 | 27 | 35 | 43 |
| Segundos del método rápido | 0,003 | 0,005 | 0,005 | 0,005 | 0,006 | 0,007 | 0,007 | 0,008 | 0,009 | 0,010 |

(Con N = 1 no hay pares: se comparan frecuencia y amplitud.)

## Qué dio

- **Hasta N = 7 se puede usar caso a caso:** coinciden 209 de 210. El único distinto, en N = 5, difiere en 0,03.
- **De N = 8 a 10 coinciden 69 de 90.** Los distintos se juntan donde el acoplamiento es débil: 14 de 21 casos con Rc de 10 a 20 MΩ, contra 7 de 69 con menos de 10 MΩ.
- **La frecuencia sale siempre corrida lo mismo:** entre 3,5 y 4,0 Hz más alta hasta N = 7 (0,33 %). Falta el ancho de banda de los opamps.
- **La amplitud de x difiere 0,03 %** (mediana).
- **Para la pregunta "¿E/A promedio bajo 0,05?"** los dos responden igual en 267 de 270 casos.

## ¿Por qué no coinciden los 22 distintos?

Se repitió cada uno moviendo la carga inicial **1 mV**:

- **En 12 de los 22, ngspice o el método rápido tampoco se repite a sí mismo.** El arranque está en un borde entre dos estados finales y cualquier diferencia mínima decide. En 22 casos de control que sí coincidían, eso pasó solo en 2.
- **En los otros 10 el borde no lo explica.** Ocho se simularon 1,6 s: en tres la diferencia desapareció, en otros tres quedó entre 0,02 y 0,04, uno va suelto (sin frecuencia común) y en uno sigue grande (0,20).
- **Ese último es una diferencia real entre los dos métodos** (N = 10, repetición 20, R4 = 39,9 kΩ, Rc = 3,7 MΩ): los dos llegan a un estado fijo, pero distinto. No se buscó la causa.

## Cómo usarlo

- **N = 1 a 7:** sirve para casos sueltos y para estadística.
- **N = 8 o más con Rc de 10 MΩ o más:** sirve para ver la tendencia, pero un caso particular hay que confirmarlo en ngspice.
- Los anillos de N = 1 a 30 de [nube contra PC](nube_vs_pc.md) coinciden mejor (29 de 30) que estos. Tienen componentes idénticos y 4 s de simulación, o sea, son un caso más fácil.

**Límites:** no prueba Rc sobre 20 MΩ, R4 bajo 38 kΩ (caos) ni osciladores trabados.

```
cd 01_programas_python/experimentos
python3 valida_rapido.py --reps 30 --salida validacion.csv
python3 valida_sensibilidad.py validacion.csv
```

Los circuitos no se guardan: el programa los arma con su semilla (N, repetición) y salen siempre iguales.
