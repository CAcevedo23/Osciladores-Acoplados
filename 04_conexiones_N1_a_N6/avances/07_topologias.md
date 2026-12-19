> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# N = 1 a 6 osciladores con las conexiones del dibujo

**R4 = 43k en todos los osciladores, igual que el LTspice original.** Así cada oscilador queda en **período 2** (dos vueltas), como en `roessler_with_coupler2.asc`. Rc = 50 MΩ, como en el original, y acoplador corregido.

Cada circuito tiene versión con **±9 V** (`06_topologias/9V/`) y con **±15 V** (`06_topologias/15V/`), en `circuitos/` y en `ltspice/`. Cada uno simula 4 s y mide entre 0,8 y 4 s.

Para cambiar R4, edita una sola línea de cada archivo: `.param R4val=43k`.
- Con 50k el oscilador pasa a período 1, una vuelta que se ve como un círculo.
- Entre ~38,5k y ~45,8k se mantiene el período 2 del original.
- Por debajo de ~38k aparece período 4 y luego caos.

## Conexiones

"A → B" significa que **B recibe** la señal de A (B tiene un restador con y_A), pero A no recibe la de B. "A ⇄ B" significa que ambos reciben la del otro.

| Archivo | N | Conexiones | Qué recibe cada oscilador |
|---|---|---|---|
| `t1_un_oscilador` | 1 | — | — |
| `t2_dos_osciladores` | 2 | 1⇄2 | 1←2; 2←1 |
| `t3_tres_todos_con_todos` | 3 | 1⇄2, 1⇄3, 2⇄3 | cada uno, de los otros dos |
| `t4_cuadrado` | 4 | 1⇄2, 2⇄4, 4⇄3, 3⇄1 | 1←2,3; 2←1,4; 3←4,1; 4←2,3 |
| `t5_lazo_dirigido_con_centro` | 5 | **1→2→4→3→1 (un solo sentido)** + 5⇄1, 5⇄2 | 1←3,5; 2←1,5; 3←4; 4←2; 5←1,2 |
| `t6_anillo` | 6 | 1⇄2⇄3⇄4⇄5⇄6⇄1 | cada uno, de sus dos vecinos |

En el circuito, cada oscilador tiene un restador por cada señal que recibe (como máximo 2) y un sumador. En N = 5, los osciladores 3 y 4 tienen un solo restador.

**Revisa la de N = 5.** Es la única con flechas de una sola punta en el dibujo, así que se armó en un solo sentido. Si en el montaje real ese lazo es en ambos sentidos, basta con cambiar `>` por `-`:

```bash
python ../../../scripts/gen_ring.py -N 5 --R4 43k --Rc 50Meg --tstop 4 --topology "1-2,2-4,4-3,3-1,1-5,2-5" --models ../../models.lib -o t5_cuadrado_con_centro.cir
```

## Archivos

- `circuitos/06_topologias/9V/t1…t6.cir` (y `15V/`): para ngspice. Cada uno guarda en el `.dat` el último segundo.
- `ltspice/06_topologias/9V/t1…t6.asc` (y `15V/`): los mismos circuitos para ver en LTspice.
  - Se verificó leyendo las conexiones desde cada dibujo: cada restador recibe exactamente la señal y_j indicada en la tabla.
  - Simulados, coinciden con los `.cir` con diferencias de nV.
- `resultados/06_topologias/topologias_r4_43k.png`: cada configuración con su diagrama espacio-tiempo, la órbita y las métricas (R4 = 43k).
- `resultados/06_topologias/topologias_r4_50k.png`: la misma figura con R4 = 50k (resultado anterior, período 1).

```bash
cd circuitos/06_topologias/9V        # o 15V
ngspice t4_cuadrado.cir                    # interactivo, con gráficos
ls t*.cir | xargs -P $(nproc) -I{} sh -c 'ngspice -b {} > {}.log 2>&1'   # los 6 a la vez (Ubuntu/WSL)
```

Tiempos aproximados: N = 1 → 20 s, N = 6 → 3 min.

**Figura resumen** (la de `resultados/06_topologias/topologias_r4_43k.png`): después de correr los seis circuitos de una carpeta, ejecuta ahí

```bash
python ../../../scripts/figura_topologias.py                 # -> topologias.png en la misma carpeta
```

El script lee la cabecera de cada `t*.cir` (las conexiones), su `_resumen.txt` (las métricas) y su `.dat` (las señales del último segundo). Si cambias R4 o las conexiones y vuelves a simular, la figura se actualiza sola.

## Resultados con R4 = 43k (como el original)

| N | Conexiones | E/A | R (Kuramoto) | Δf (Hz) | Régimen |
|---|---|---|---|---|---|
| 1 | — | — | — | — | **período 2**, f = 1136,4 Hz (como el original) |
| 2 | 1⇄2 | 6·10⁻¹⁰ | 1,000 | 0 | sincronización completa |
| 3 | todos con todos | 5·10⁻¹² | 1,000 | 0 | sincronización completa |
| 4 | cuadrado | 9·10⁻¹⁰ | 1,000 | 0 | sincronización completa |
| 5 | lazo dirigido + centro | 0,24 | 0,996 | 0,0002 | enganche de fase: misma frecuencia, desfases fijos |
| 6 | anillo | 0,34 | 0,952 | 0,0003 | enganche de fase: misma frecuencia, desfases fijos |

- **Cada oscilador queda en período 2** en las seis configuraciones, igual que el LTspice original.
- **N = 2, 3 y 4 se sincronizan por completo.**
- **N = 5 y N = 6 quedan con la misma frecuencia pero con desfases fijos entre vecinos.** En la fila del medio de la figura se ven las bandas corridas.
  - **N = 6:** es el mismo patrón que se vio con los anillos de 43k (`03_anillos`, `02_anillos_espacio_temporal.md`). Ahí, otras condiciones iniciales llevaban a sincronización completa: con R4 = 43k hay **multiestabilidad**.
  - **N = 5:** los desfases son mucho mayores que con 50k (E/A 0,24 contra 0,012).
- **±9 V y ±15 V dan lo mismo** (diferencias en el 4.º decimal).

## Resultados anteriores con R4 = 50k (período 1)

| N | Conexiones | E/A | R (Kuramoto) | Δf (Hz) | Régimen |
|---|---|---|---|---|---|
| 1 | — | — | — | — | Ciclo límite de **período 1**, f = 1144,3 Hz |
| 2 | 1⇄2 | 3·10⁻¹⁰ | 1,0000 | 0 | sincronización completa |
| 3 | todos con todos | 2·10⁻¹² | 1,0000 | 0 | sincronización completa |
| 4 | cuadrado | 1·10⁻¹⁰ | 1,0000 | 0 | sincronización completa |
| 5 | lazo dirigido + centro | **0,012** | 0,9999 | 0,0002 | casi completa: misma frecuencia, desfases fijos de 0,01–0,02 rad |
| 6 | anillo | 3·10⁻⁷ | 1,0000 | 0 | sincronización completa |

- **Con R4 = 50k el oscilador es de período 1, no caótico: en y vs x se ve una sola vuelta, como un círculo.** En el diagrama de bifurcación (`resultados/validacion`), el período 1 está por encima de ~46k, y el caos aparece por debajo de ~36k con este modelo. Como los osciladores son idénticos y periódicos, el acoplamiento difusivo los sincroniza aunque sea débil (50 MΩ).
- **N = 5 es el único caso que no termina idéntico.** En el lazo de un solo sentido queda un estado estable con la misma frecuencia y desfases pequeños y fijos (~1°) a lo largo del lazo. No es un transitorio: el error es el mismo en todo el último segundo y con otras condiciones iniciales (`--seed 7`) da exactamente el mismo valor. Los osciladores 2 y 5 quedan idénticos entre sí porque reciben las mismas señales (2 recibe de 1 y 5; 5 recibe de 1 y 2).
- **Condiciones iniciales:** N = 4, 5 y 6 se repitieron con `--seed 7` y dieron el mismo régimen. Con R4 = 50k no aparece la multiestabilidad que se vio con R4 = 43k.
- **Para comparar con el experimento:** en la simulación todos los R4 son exactamente 50k. En los circuitos reales, el potenciómetro y las tolerancias hacen que cada oscilador tenga una frecuencia algo distinta. Con un acoplamiento tan débil como 50 MΩ, una diferencia de frecuencias de pocos Hz ya basta para romper la sincronía: en el barrido con R4 = 43k/41k/40k, unos 8 Hz de diferencia la rompían por encima de ~24,5 MΩ. Cuantificar eso es el Monte Carlo (objetivos 8–11). Un buen primer paso sería simular estas mismas conexiones con los valores de R4 medidos en cada circuito real.

## Alimentación ±9 V vs ±15 V

Los circuitos reales funcionan hoy con ±15 V, y la simulación original era con ±9 V. Se simularon ambas: `--vcc 15` en `gen_ring.py` y en `ring2asc.py`.

| Caso | ±9 V | ±15 V |
|---|---|---|
| N = 1, R4 = 43k | período 2, f = 1136,38 Hz, x máx = 0,3737 V | idéntico |
| N = 1…6, R4 = 43k | ver tabla de arriba | idéntico (diferencias en el 4.º decimal) |
| N = 1, R4 = 50k | f = 1144,28 Hz, x máx = 0,3292 V | f = 1144,28 Hz, x máx = 0,3292 V |
| N = 2 / 3 / 4 / 6 | sincronización completa (E/A ≤ 3·10⁻⁷) | idéntico |
| N = 5 (lazo dirigido) | E/A = 0,01232, desfases de ~1° | E/A = 0,01232, idéntico |
| Oscilador solo, R4 = 35,5k / 37k / 43k / 50k | caótico / período 4 / período 2 / período 1 | mismos máximos de x hasta el 4.º decimal |
| 3 osciladores (43k/41k/40k), Rc = 24,5 / 24,6 MΩ | enganchado / sin sincronía | enganchado / sin sincronía: **mismo límite** |
| 3 osciladores, **acoplador como en el original**, 50 MΩ | restadores saturados en −7,48 V, f = 1140,0 / 1133,3 / 1129,4 Hz | saturados en **−13,48 V**, f = 1142,8 / 1136,7 / 1133,0 Hz |

**Conclusión:**

- **Con el acoplador corregido, la alimentación no cambia nada.** Las señales del oscilador no pasan de ~0,5 V y quedan muy lejos de la saturación de los opamps (~±7,5 V con 9 V, ~±13,5 V con 15 V). Además, el macromodelo TL082 tiene la misma ganancia y velocidad con ambas alimentaciones.
- **Con el acoplador cableado como en el esquemático original, sí cambia.** Ese restador está en realimentación positiva y se queda pegado a la alimentación, así que inyecta una corriente constante de V_sat/Rc: ~150 nA con ±9 V y ~270 nA con ±15 V. Eso corre las frecuencias unos 3 Hz. Si los circuitos reales tienen el restador cableado como en el `.asc`, conviene simular con ±15 V para comparar con el experimento.
- **Lo que el modelo no captura:** en un TL082 real, algunos parámetros (corriente de polarización, offset) cambian un poco con la alimentación. Es un efecto pequeño, que corresponde al Monte Carlo de opamps (objetivo 9).
