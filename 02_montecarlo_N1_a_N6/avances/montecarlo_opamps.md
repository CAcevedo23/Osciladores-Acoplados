# Monte Carlo de los opamps (19-12-2026)

> Cifras del 20-12-2026, con el [método propio corregido](../../05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md#qué-se-le-corrigió-al-método).

Los TL082 reales no son iguales: cada uno tiene su tensión de **offset**, unos milivolts que suma a su entrada. Se sorteó un offset para cada opamp y se comparó con sortear las resistencias. Programa `mc_opamps.py`.

**Supuesto:** offset normal con sigma de 5 mV, cortado en ±15 mV, que es el máximo de la hoja de datos del TL082C; el valor típico es 3 mV. El resultado depende de ese sigma (ver la última tabla).

![Monte Carlo de opamps](../resultados/png/opamps/opamps_montecarlo.png)

## Un oscilador (500 sorteos)

| Se sortea | Frecuencia (desviación) | Amplitud de x (desviación) | Nivel medio de y (desviación) | Pierde la doble altura de picos |
|---|---|---|---|---|
| resistencias 1 % | 4,0 Hz | 0,003 V | 0,4 mV | 0 de 500 |
| offset de opamps | 3,5 Hz | 0,060 V | 26 mV | 26 de 500 |
| ambos | 5,3 Hz | | | |

- El offset mueve la frecuencia casi lo mismo que las resistencias, pero además **cambia la forma**: amplitud y nivel medio.
- El opamp más sensible es el inversor (U8): ±5 mV lo mueven unos 2,7 Hz.

## Redes (200 placas por N, Rc = 2 MΩ)

| Placas con E/A promedio < 0,05 (%) | N = 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| resistencias 1 %, R4 ajustado | 74 | 88 | 90 | 87 | 94 |
| offset de opamps | 13 | 4 | 0 | 0 | 0 |
| offset de opamps, sin contar el nivel medio | 50 | 47 | 46 | 27 | 29 |
| ambos | 8 | 2 | 0 | 0 | 0 |

- **Con 2 MΩ casi ninguna placa pasa el límite de 0,05, aunque todas van a la misma frecuencia.** El E/A queda cerca de 0,12.
- Cerca de la mitad de ese error es **nivel medio**: las señales van juntas pero corridas unos milivolts. Conviene restar la media de cada señal antes de calcular E/A, y anotar las dos cifras.
- Con 50 MΩ y R4 = 43 kΩ siguen enganchadas 50, 53, 26, 8 y 6 % de las placas (solo offset). Ajustando R4 de cada oscilador para igualar las frecuencias, con resistencias y offsets sorteados, suben a 98, 99, 98, 89 y 94 %.
- **R de quiebre** (mediana, solo offset): 51, 52, 41, 28 y 28 MΩ para N = 2 a 6. Baja con N igual que con las resistencias (carpeta 10).

## ¿Y si los opamps son mejores?

Solo offset, Rc = 2 MΩ, 50 placas:

| Sigma | E/A mediana N = 3 / N = 6 | Pasan N = 3 / N = 6 |
|---|---|---|
| 0,5 mV | 0,012 / 0,013 | 100 / 100 % |
| 1 mV | 0,024 / 0,025 | 100 / 100 % |
| 2 mV | 0,049 / 0,051 | 52 / 48 % |
| 3 mV | 0,074 / 0,076 | 20 / 6 % |
| 5 mV | 0,123 / 0,127 | 2 / 0 % |

El E/A crece en proporción al offset. Con 1 mV o menos el offset por sí solo ya no hace fallar a ninguna placa con 2 MΩ; quedaría el efecto de las resistencias.

## Contraste con ngspice (antes de la corrección)

Con offsets en el modelo Boyle del TL082, en un oscilador (4 sorteos) y en redes de 2 y 3 (2 sorteos cada una, Rc = 2 MΩ), el método propio da las mismas amplitudes, niveles medios y E/A hasta la tercera cifra. Con resistencias y offsets a la vez, en cuatro placas (N = 4, 5 y 6; Rc de 2 y 10 MΩ), el error de cada par difiere en 0,004 como máximo.

## Límites

- Solo se sortea el offset. No se sortean el ancho de banda, la corriente de entrada ni la temperatura.
- El sigma de 5 mV es un supuesto, no una medición de las placas.

```
cd 01_programas_python/experimentos
python3 mc_opamps.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/opamps
```
