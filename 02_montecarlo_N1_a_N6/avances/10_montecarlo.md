> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# 10 · Monte Carlo de resistencias (objetivo 8)

Pregunta: ¿cuánto cambia el comportamiento cuando las resistencias no valen exactamente su valor
nominal, como pasa en la placa real?

## Cómo se hace

- Cada resistencia fija del circuito (R1–R3, R5–R13, las de los restadores y sumadores y la de
  acoplamiento Rc) se sortea con una distribución normal alrededor de su valor nominal, con
  **3σ = 1 %** (resistencias de montaje superficial de 1 %). Así el 99,7 % queda dentro del ±1 %.
- **R4 no se sortea**: en la placa es el potenciómetro, que se ajusta a mano (aquí 43 kΩ).
- Los condensadores no se sortean (el objetivo 8 es solo resistencias; ver "Límites").
- Las condiciones iniciales son las mismas en todos los circuitos (semilla 1), así que las
  diferencias vienen solo de las resistencias.
- El circuito número k usa `mc_seed = k`: `mc_N3_037.cir` tiene siempre las mismas resistencias,
  y sus valores se pueden leer en el propio netlist.
- 4 s de simulación, métricas entre 0,8 y 4 s, ±9 V, Rc = 50 MΩ (como en las topologías).

## Archivos

- `scripts/gen_ring.py --tol 1% --mc-seed k`: genera un circuito con resistencias sorteadas
  (sin `--tol` el netlist es idéntico al de siempre).
- `scripts/mc_lote.py`: genera una tanda (`--desde 1 --hasta 50`), sin pisar las que ya existen.
- `scripts/corre_lote.sh`: corre los pendientes de la carpeta con pocos núcleos (4 por defecto);
  si se corta, al lanzarlo de nuevo sigue donde quedó.
- `scripts/analizar_mc.py`: junta todo en `mc_resultados.csv` y calcula `mc_sensibilidad.csv`.
- `circuitos/10_montecarlo/A_un_oscilador/` y `B_tres_osciladores/`: netlists y datos.
- `resultados/10_montecarlo/montecarlo_1pct.png` y las tablas.

### Correr otra tanda en Ubuntu (por ejemplo, circuitos 51 a 100 de B)

```
cd simulacion/circuitos/10_montecarlo/B_tres_osciladores
python3 ../../../scripts/mc_lote.py -N 3 --desde 51 --hasta 100 --tol 1%
bash ../../../scripts/corre_lote.sh "mc_N3_*.cir" 4      # 4 núcleos, ~10 min por 50 circuitos
python3 ../../../scripts/analizar_mc.py
```

## Resultados (primera tanda: 50 + 50 circuitos, corrida en la nube)

![Monte Carlo 1 %](../resultados/png/Rc_50M/montecarlo_1pct.png)

**A. Un oscilador (50 circuitos)**

- Los 50 siguen en **período 2**: el 1 % no alcanza a cambiar el régimen con R4 = 43 kΩ.
- La frecuencia varía: media 1137,1 Hz, **σ = 4,75 Hz**, de 1127,3 a 1147,9 Hz (nominal 1136,4 Hz).
- Un ajuste lineal explica la frecuencia casi exactamente (R² = 1,000, error rms 0,02 Hz).
  Por cada +1 % de cada resistencia la frecuencia cambia:
  R1 −6,7 Hz · R5 −6,7 Hz · R6 +5,4 Hz · R7 −5,4 Hz · R12 +0,9 Hz · las demás < 0,1 Hz.
  Son las que fijan las constantes de tiempo del lazo x–y (integradores y el inversor R6/R5).
  Los coeficientes están en `mc_coeficientes_frecuencia.csv`.

**B. Anillo de 3 osciladores, Rc = 50 MΩ (50 circuitos)**

- Con resistencias ideales este anillo se sincroniza por completo (E/A ≈ 10⁻¹¹).
  Con resistencias al 1 %: **ninguno** de los 50 se sincroniza por completo.
  **16 quedan enganchados en fase** (misma frecuencia, desfasados) y **34 no se sincronizan**
  (Δf mediana 7,4 Hz, máximo 18,1 Hz).
- Lo que decide es la **diferencia entre las frecuencias propias** de los tres osciladores,
  calculada con el ajuste de A a partir de las resistencias de cada uno:
  los enganchados tienen diferencias de 0,7 a 6,3 Hz; los no sincronizados, de 5,0 a 18,9 Hz.
  O sea, a Rc = 50 MΩ el acoplamiento alcanza a "arrastrar" diferencias de unos **5–6 Hz**, no más.
- Correlación de Spearman entre esa diferencia y E/A: 0,77.

## Qué significa para el experimento

- En la placa real no hay que esperar sincronización completa con acoplamiento débil: aunque los
  osciladores estén "iguales", el 1 % de las resistencias los separa unos Hz.
- Para sincronizar se puede bajar Rc (acoplar más fuerte) o **ajustar R4 de cada placa hasta que
  todas tengan la misma frecuencia** antes de acoplar, que es justo para lo que sirve el potenciómetro.
- Las 5 resistencias de la lista de arriba son las que conviene medir primero (objetivo 7):
  con su valor medido se puede predecir la frecuencia de cada placa.

## Límites

- Solo resistencias: los condensadores de 1 nF (típicamente ±5–10 %) moverían la frecuencia
  mucho más, y los opamps (objetivo 9) también.
- 50 circuitos por experimento: las proporciones (16/50 enganchados) tienen un margen de ±7 % aprox.
- 4 s de simulación: algún caso cerca del límite podría engancharse con más tiempo.

## Las 6 configuraciones de la figura de topologías (50 placas cada una)

Mismo Monte Carlo (resistencias fijas al 1 %, R4 = 43 kΩ fija, Rc = 50 MΩ, ±9 V, 4 s) sobre las
configuraciones de `06_topologias`, incluida la 5 (lazo dirigido 1→2→4→3→1 con el 5 conectado en
ambos sentidos a 1 y 2). La 1 es la tanda A y la 3 es la tanda B (mismas conexiones: 1–2, 1–3, 2–3).
Circuitos en `circuitos/10_montecarlo/topologias/` y tablas en `resultados/10_montecarlo/`.

![Monte Carlo de las topologías](../resultados/png/Rc_50M/mc_topologias.png)

| Configuración | Con resistencias ideales | Sincronizados | Misma frecuencia, desfasados | No sincronizados | Δf mediana |
|---|---|---|---|---|---|
| 1 oscilador | período 2, 1136,4 Hz | — | — | — | f = 1137,1 ± 4,75 Hz, los 50 en período 2 |
| 2: 1⇄2 | sincroniza | 1 | 24 | 25 | 0,17 Hz |
| 3: todos con todos | sincroniza | 0 | 16 | 34 | 4,5 Hz |
| 4: cuadrado | sincroniza | 0 | 8 | 42 | 5,4 Hz |
| 5: lazo dirigido + centro | desfasados (E/A 0,24) | 0 | 0 | 50 | 7,3 Hz |
| 6: anillo | desfasados (E/A 0,34) | 0 | 1 | 49 | 9,1 Hz |

- Con resistencias reales al 1 %, **la sincronización completa desaparece** en todas las configuraciones
  (1 placa de 250). Cuantos más osciladores, menos placas quedan siquiera enganchadas en fase.
- La explicación es la misma que en la tanda B: la diferencia entre las frecuencias propias de los
  osciladores de cada placa (predicha con el ajuste de la tanda A) crece con N (mediana 3,1 Hz con 2,
  7,2 con 3, 8,3 con 4, 8,6 con 5, 10,8 con 6), y a Rc = 50 MΩ el acoplamiento solo arrastra
  diferencias de unos 3–6 Hz.
- La 5 es la más frágil: ninguna de 50 se engancha. Es la única con conexiones en un solo sentido.
- Para ver sincronización en la placa real hay que igualar las frecuencias con los potenciómetros
  antes de acoplar, o acoplar más fuerte (Rc menor).

Nota: la tanda de la configuración 5 se interrumpió en la placa 8 y se retomó; las placas 1–6 se
simularon dos veces en paralelo por error y dieron resultados idénticos.

## Ajustar R4 ("los potenciómetros") para sincronizar

Mismas 250 placas sorteadas (configuraciones 2–6, resistencias al 1 %, mismas semillas), pero con
R4 de cada oscilador elegido para que todos tengan la misma frecuencia propia, como se haría en el
laboratorio con los potenciómetros. Rc sigue en 50 MΩ.

**Cómo se elige R4** (`scripts/ajuste_r4.py`):
1. La frecuencia propia de cada oscilador se predice con sus resistencias (ajuste lineal de la tanda A).
2. La curva f(R4) de un oscilador nominal, medida con ngspice:

   | R4 | 36k | 37k | 38k | 39k | 40k | 41k | 42k | 43k | 44k | 45k | 46k | 48k | 52k |
   |---|---|---|---|---|---|---|---|---|---|---|---|---|---|
   | f (Hz) | 1104,5 | 1111,2 | 1116,0 | 1120,8 | 1125,3 | 1129,4 | 1133,1 | 1136,4 | 1139,4 | 1142,1 | 1143,3 | 1143,9 | 1144,4 |
   | régimen | caos? | per. 4 | per. 4 | per. 2 | per. 2 | per. 2 | per. 2 | per. 2 | per. 2 | per. 2 | per. 1 | per. 1 | per. 1 |

   Cerca de 43k la frecuencia sube ~3,2 Hz por kΩ. Solo entre 39k y 45k sigue en período 2:
   con R4 se puede subir la frecuencia ~6 Hz y bajarla ~16 Hz sin cambiar el régimen.
3. Objetivo de cada placa: la mediana de sus frecuencias, corrida si hace falta para que todos sus
   osciladores la alcancen con R4 entre 39k y 45k.

**Validación:** 12 osciladores solos, repartidos entre 1127 y 1148 Hz, quedaron entre 1136,37 y
1136,71 Hz al ajustarlos a 1136,38 Hz (`circuitos/10_montecarlo/ajuste_r4/validacion_1osc`).

![Ajuste de R4](../resultados/png/Rc_50M/mc_ajuste_r4.png)

| Configuración | Sin ajuste (sincr. · desfas. · sin sincr.) | Con R4 ajustado | E/A mediana sin → con |
|---|---|---|---|
| 2: 1⇄2 | 1 · 24 · 25 | **24 · 26 · 0** | 1,18 → 0,054 |
| 3: todos con todos | 0 · 16 · 34 | **11 · 39 · 0** | 1,07 → 0,095 |
| 4: cuadrado | 0 · 8 · 42 | **9 · 41 · 0** | 1,02 → 0,084 |
| 5: lazo dirigido + centro | 0 · 0 · 50 | **0 · 50 · 0** | 1,06 → 0,30 |
| 6: anillo | 0 · 1 · 49 | **0 · 50 · 0** | 0,99 → 0,35 |

- Con el ajuste **ninguna placa queda sin sincronía**: todas oscilan a la misma frecuencia
  (Δf mediana ≤ 0,0004 Hz).
- 2, 3 y 4 se acercan al caso ideal (sincronización completa) en 24, 11 y 9 de 50 placas; el resto
  queda con un desfase pequeño (E/A 0,05–0,4), porque el ajuste iguala la frecuencia pero no la
  forma de la órbita, que depende de las demás resistencias.
- 5 y 6 quedan como con resistencias ideales: misma frecuencia, desfasados (E/A ~0,3).
- Para llegar más cerca de la sincronización completa harían falta acoplar más fuerte (Rc menor)
  además del ajuste.

**Para el laboratorio:** medir la frecuencia de cada placa sola, ajustar su potenciómetro hasta que
todas coincidan (sin salir de período 2) y recién entonces acoplar.
