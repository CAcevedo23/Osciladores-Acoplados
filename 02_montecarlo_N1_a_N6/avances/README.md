# Simulaciones y avances

> Cifras del 20-12-2026, con el [método propio corregido](../../05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md#qué-se-le-corrigió-al-método).

## 1. Condensadores cargados o descargados (19-12-2026)

![Arranques](../resultados/png/carga_inicial/arranques.png)

200 placas por N (199 con N = 6), las mismas en los tres arranques, método propio. Porcentaje que pasa por promedio / por peor par:

| Rc | N | Descargados (0 V) | Cargados nº 1 (0,05 a 0,15 V) | Cargados al azar (±0,3 V) |
|---|---|---|---|---|
| 2 MΩ | 2 | 74 / 74 | 74 / 74 | 74 / 74 |
| 2 MΩ | 3 | 88 / 66 | 88 / 66 | 88 / 66 |
| 2 MΩ | 4 | 90 / 46 | 90 / 46 | 90 / 46 |
| 2 MΩ | 5 | 87 / 26 | 87 / 26 | 87 / 26 |
| 2 MΩ | 6 | 94 / 26 | 94 / 26 | 87 / 24 |
| 10 MΩ | 2 | 50 / 50 | 50 / 50 | 50 / 50 |
| 10 MΩ | 3 | 47 / 24 | 47 / 24 | 47 / 24 |
| 10 MΩ | 4 | 40 / 11 | 40 / 11 | 40 / 11 |
| 10 MΩ | 5 | 24 / 3 | 21 / 3 | 22 / 2 |
| 10 MΩ | 6 | 34 / 1 | 31 / 1 | 28 / 1 |
| 50 MΩ | 2 | 46 / 46 | 46 / 46 | 28 / 28 |
| 50 MΩ | 3 | 34 / 18 | 24 / 12 | 14 / 6 |
| 50 MΩ | 4 | 26 / 6 | 26 / 6 | 5 / 0 |
| 50 MΩ | 5 | 12 / 1 | 0 / 0 | 1 / 0 |
| 50 MΩ | 6 | 15 / 1 | 2 / 0 | 1 / 0 |

- **Hasta 5 MΩ da casi lo mismo partir cargado o descargado.** El acoplamiento borra el estado inicial. La excepción es N = 6 al azar: en 7 % de las placas (14 de 199 a 2 MΩ) se forma una onda que da la vuelta al anillo (ver punto 4).
- **Desde 10 MΩ (N = 5 y 6) o 20 MΩ (todos) el arranque pesa**, y a 50 MΩ decide en casi todas las placas de N = 5 y 6.
- **Lo que importa no es tener carga, sino partir parecidos.** Cada oscilador alterna un pico alto y uno bajo. Si parten distintos, unos quedan en el alto mientras otros van en el bajo, y un acoplamiento débil no lo corrige (fila de abajo de la figura).
- A 50 MΩ, el arranque nº 1 da lo mismo que partir de 0 V con N = 2 y 4, algo menos con N = 3 y mucho menos con N = 5 y 6.

## 2. Condiciones iniciales fijas o no en ngspice (19-12-2026)

![Condiciones iniciales](../resultados/png/condiciones_iniciales/condiciones_iniciales.png)

| Forma de partir | Desde dónde parte | Qué pasa |
|---|---|---|
| `.ic` cargado | 0,05 a 0,15 V | oscila de inmediato |
| `.ic` en 0 V | 0 V y un empujón de 1,35 mV, casi igual en todos | llega a 0,2 V en 7 ms |
| sin `.ic`, con `uic` | 0,01 mV | llega a 0,2 V en 13 ms |
| **sin `.ic`** | **x = 0,49 V, y = −2,31 V, z = 1,13 V** | **puede no oscilar nunca** |

- Sin `.ic`, ngspice calcula el punto de operación y cae en el **segundo equilibrio** del circuito, no en el de 0 V. Es inestable: al salir, cada oscilador va a oscilar o a saturar los opamps (y ≈ −7,5 V con ±9 V), donde se queda.
- Con resistencias ideales y sin `.ic` no oscila ninguno (N = 1, 3 y 6). En 12 placas de N = 6 a 50 MΩ, los seis oscilaron solo en 2.
- `.ic` en 0 V y `uic` no son equivalentes: en la placa 1 de N = 3 a 50 MΩ, E/A da 0,039 con uno y 0,255 con el otro.
- **Regla:** fijar siempre `.ic`, también en las entradas de los integradores (`nx`, `ny`, `nz`), como hace `gen_ring.py`.

## 3. ¿Los pares sincronizados dictan el comportamiento? (19-12-2026)

![Pares](../resultados/png/pares/pares_mandan.png)

**No.** Con Rc = 2 MΩ, tres pruebas dan lo mismo:

1. **Cambiar el mejor par no arregla al peor.** Con otros dos osciladores en el lugar del mejor par, el error del peor queda casi igual (correlación 0,91 a 0,94). De las placas de N = 6 que fallaban, 81 de 86 siguen fallando. Cambiando el peor par, siguen fallando solo 23 de 86.
2. **La frecuencia común la fijan todos por igual.** Es el promedio de las frecuencias propias de todos los osciladores, con un error de 0,10 a 0,12 Hz. Con solo las del mejor par el error es de 2,2 a 2,9 Hz.
3. **Cada par trae su propio error.** Simulado solo, un par tiene casi el mismo error que dentro de la red (correlación 0,90 a 0,997).

Un par bien sincronizado es un par con resistencias parecidas; no arrastra a los demás. Por eso el promedio engaña y hay que mirar el peor par.

**Límite:** vale para Rc = 2 MΩ y osciladores que oscilan. Con dos osciladores trabados pasa lo contrario: sí arrastran al tercero (carpeta 09).

## 4. Efecto de R4 sobre la carga inicial (19-12-2026)

![Arranques y R4](../resultados/png/carga_inicial/arranques_vs_R4.png)

100 placas por punto, Rc = 2, 10 y 50 MΩ, programa `arranques_vs_R4.py`.

- **Desde 46 kΩ la carga inicial deja de importar** para N = 2 a 5, incluso con 50 MΩ: todos los picos son iguales y no pueden quedar al revés.
- **Entre 40 y 44 kΩ importa mucho con 50 MΩ:** partiendo de 0 V se sincroniza el 94 % o más; al azar, entre 2 y 69 % según N.
- **En 45 kΩ**, justo donde cambia de dos picos a uno, sincroniza entre 53 y 69 % casi sin importar el arranque.
- **En 34 y 37 kΩ con 50 MΩ** falla casi todo, también desde 0 V (lo mejor es 40 %, con N = 2 y 37 kΩ).
- **En 34 kΩ con 2 MΩ** sincronizan 65, 62, 60, 35 y 46 % (N = 2 a 6, desde 0 V). Es zona de caos y la cifra más sensible al método: antes de corregirlo daba 75, 75, 70, 54 y 64 %.
- **N = 6 tiene otro estado:** una onda con 60° entre vecinos que da una vuelta al anillo. Aparece en 4 a 11 % de las placas al azar, con R4 de 43 y 48 kΩ, y no depende de los picos al revés.

![Onda](../resultados/png/carga_inicial/onda_anillo_6.png)

**Cómo se igualaron las frecuencias:** escalando los condensadores de cada oscilador unas décimas de %, porque sobre 46 kΩ R4 ya casi no cambia la frecuencia. Quedan más parejas que ajustando R4, así que estos porcentajes son más altos que los del punto 1 y no se comparan directamente.

**Contraste con ngspice:** 8 casos de N = 6 a 50 MΩ (R4 = 40 y 48 kΩ) dan el mismo resultado; el E/A promedio difiere como máximo 0,003.

## 5. Patrones según la carga inicial (19-12-2026)

![Catálogo de patrones](../resultados/png/estados_iniciales/catalogo_patrones.png)

- Los estados finales son pocos y cada uno tiene su E/A: 2 patrones para N = 2 y 3, 4 para N = 4, 16 más una onda para N = 5, y 8 más una onda para N = 6. La carga inicial solo elige cuál.
- Un oscilador al revés que está solo se corrige al acoplar más fuerte; un bloque de vecinos al revés aguanta más.
- Simular cada oscilador solo ya predice con 50 MΩ si un par quedará al revés, en 82 a 94 % de los casos.

[Detalle, mapa de N = 1 y tablas](patrones_carga_inicial.md)

## 6. Monte Carlo de los opamps (19-12-2026)

![Monte Carlo de opamps](../resultados/png/opamps/opamps_montecarlo.png)

- Con offsets de 5 mV (sigma, supuesto), **el offset separa a los osciladores más que las resistencias al 1 %**: con 2 MΩ el E/A pasa de 0,03 a 0,12 y casi ninguna placa baja de 0,05, aunque todas van a la misma frecuencia.
- Cerca de la mitad de ese error es un corrimiento del nivel medio. Conviene restar la media de cada señal antes de comparar.
- Con offsets de 1 mV o menos, el offset solo ya no hace fallar a ninguna.

[Detalle y tablas](montecarlo_opamps.md)

## 7. Multiestabilidad en placas con componentes reales (19-12-2026)

![Estados por placa](../resultados/png/multiestabilidad/multiestabilidad.png)

- **Una misma placa puede terminar en varios estados según la carga inicial**, también con resistencias y opamps sorteados: con 50 MΩ, 68 de 75 placas tienen más de uno.
- El número de estados crece con N (2 a unos 20 con 50 MΩ) y baja al acoplar más fuerte.
- ngspice llega a los cuatro estados de una misma placa de N = 4 cambiando solo la carga.

[Detalle y tablas](multiestabilidad.md)

## 8. Monte Carlo de los condensadores (20-12-2026)

![Monte Carlo de condensadores](../resultados/png/condensadores/condensadores.png)

- **Condensadores al 1 % equivalen a resistencias al 1 %.** Desde 2 % pesan más, y al 5 % la frecuencia de un oscilador se dispersa 14,8 Hz (resistencias al 1 %: 4,0 Hz).
- Los de x e y mandan la frecuencia (−6,7 y −5,4 Hz por +1 %); el de z casi no.
- El R de quiebre baja unas 5 veces al pasar de 1 a 5 %: con N = 6, de 28 a 6 MΩ.
- Ajustar R4 iguala las frecuencias hasta 2 %; con 5 % ya no alcanza.

[Detalle y tablas](montecarlo_condensadores.md)

## 9. Antes

- [Monte Carlo a 50 MΩ](10_montecarlo.md): sin ajustar R4, casi ninguna placa se sincroniza.
- [Monte Carlo a 2 MΩ, 200 placas](sincronizacion_Rc_2M.md): pasan por peor par 72, 64, 45, 24 y 25 % (N = 2 a 6).

## Cómo repetirlo

```
cd 01_programas_python/experimentos
python3 compara_arranques.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/carga_inicial
python3 compara_ic.py --salida ../../02_montecarlo_N1_a_N6/circuitos/cir/condiciones_iniciales --correr
python3 pares_dominantes.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/pares
python3 estados_iniciales.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/estados_iniciales
python3 arranques_vs_R4.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/carga_inicial
python3 ../medir/figuras_arranques.py ../../02_montecarlo_N1_a_N6/resultados/csv/carga_inicial --salida ../../02_montecarlo_N1_a_N6/resultados/png/carga_inicial
python3 mc_opamps.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/opamps
python3 multiestabilidad.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/multiestabilidad
python3 mc_condensadores.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/condensadores
```
