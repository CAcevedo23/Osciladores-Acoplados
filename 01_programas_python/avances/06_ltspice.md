> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Esquemáticos de LTspice (`ltspice/`)

Las subcarpetas tienen la misma numeración que `circuitos/`. Las configuraciones de N = 1…6 (R4 = 43k, como el original) están en `ltspice/06_topologias/9V` y `15V` (ver `07_topologias.md`).

LTspice **no puede dibujar un esquemático a partir de un netlist**: abre un `.cir` y lo simula, pero lo muestra solo como texto. Por eso los `.asc` de esta carpeta se generaron con `scripts/ring2asc.py`, usando como plantilla **tu propio dibujo**: el bloque del oscilador 1 de `roessler_with_coupler2.asc`, replicado para cada oscilador.

## Archivos

| Archivo | Equivale a | Notas |
|---|---|---|
| `01_un_oscilador/01b_un_oscilador_R4_35.5k_caos.asc` | — | **R4 = 35,5k: caos, la forma clásica de Rössler** |
| `01_un_oscilador/01c_un_oscilador_pasos_R4.asc` | — | `.step` con R4 = 50k / 43k / 37k / 35,5k: período 1 → 2 → 4 → caos |
| `01_un_oscilador/01_un_oscilador.asc` | `circuitos/01_un_oscilador/roessler_1osc.cir` | Sin acopladores. R4 = `{R4val}` = 43k |
| `02_tres_osciladores/02_tres_osciladores_corregido.asc` | `circuitos/03_anillos/n3.cir` | R4 = 43k / 41k / 40k, Rc = `{Rcval}` = 50 MΩ |
| `02_tres_osciladores/02b_tres_osciladores_acoplador_original.asc` | `circuitos/03_anillos/n3_orig.cir` | Acoplador como en tu original (realimentación a In+) |
| `03_anillos/03_anillo_5_osciladores.asc`, `03_anillo_6_osciladores.asc` | `03_anillos/n5.cir`, `n6.cir` | Celdas en cuadrícula de 3 columnas |
| `04_barrido_rc/04_barrido_rc_step.asc` | `circuitos/04_barrido_rc_3osc/` | Los 22 valores de Rc con `.step` |
| `05_limite_23M_25M/05_limite_23M_25M_step.asc` | `circuitos/05_limite_23M_25M/` | 21 valores × 20 s con `.step`: **muy lento** en LTspice |
| `comparacion_TL082/TL082_01_…`, `TL082_02_…` | Igual que 01 y 02 | Con el **mismo** TL082 que ngspice (`models_ltspice.lib`) |
| `comparacion_TL082/models_ltspice.lib` | — | Macromodelo TL082 de TI y 1N4148; lo usan solo los `TL082_*.asc` |

**Opamp:**
- Los archivos normales usan el `ADTL082` interno de LTspice, igual que tu esquemático original.
- Los `TL082_*` usan el símbolo genérico `opamp2`, con el mismo dibujo y los mismos pines, y el mismo modelo que ngspice. Sirven para comparar LTspice con ngspice componente a componente (objetivo 1).

## Qué cambió respecto de tu dibujo original

1. **Restador corregido:** en cada acoplador, `R3_coupler` ahora va de la salida a **In−** y está dibujada *sobre* el opamp. En el original estaba abajo y llegaba a In+. Así el restador entrega y_j − y_i. El archivo `02b_…` conserva el cableado original para comparar.
2. **Etiquetas nuevas** `nx_i`, `ny_i`, `nz_i` en la entrada inversora de cada integrador. El `.ic` las fija en 0 V para que los capacitores partan con la tensión indicada.
3. **Vecinos:** el restador superior de cada oscilador recibe el vecino anterior y el inferior el siguiente, como etiqueta (`y3`, `y2`, …). En un anillo de 3, el oscilador 1 recibe y3 e y2.
4. **Nombres:** los componentes llevan el sufijo `_osc<i>` (`R4_osc2`, `Ux_osc5`, …), igual que en tu original.
5. **Fuentes:** V1 y V2 (±9 V) están una sola vez, arriba a la izquierda, con etiquetas V+ y V−.

## Qué revisar al mirarlos

Por cada oscilador, de arriba a abajo en el bloque derecho:

- **Integrador x (Ux):**
  - entran R1 (200k, desde y) y R2 (100k, desde z);
  - R3 (2M) y C1 (1 nF) van entre la salida x e In−;
  - In+ va a tierra.
- **Inversor (U8):** R5 (10k, desde x) y R4 (desde y, la resistencia de control) entran a In−, con R6 (10k) de realimentación.
- **Integrador y (Uy):**
  - entran R7 (100k, desde la salida de U8) y `R_coupling` (desde el sumador);
  - R13 (5M) y C2 van entre y e In−.
- **No linealidad:** x pasa por el divisor R8/R9 (10k/68k), luego por el diodo D1 hacia In− de U4, con R10 (150k) de realimentación.
- **Integrador z (Uz):**
  - entra R11 (100k, desde U4);
  - R12 (100k) y C3 van entre z e In−.
- **Acopladores (bloque izquierdo):** cada restador tiene:
  - R1 desde el y propio hacia In−;
  - R3 de la salida a In−;
  - R4 desde el y del vecino hacia In+;
  - R5 de In+ a tierra.

  El sumador U_sum suma ambos restadores (R2, con R1_sum de realimentación) y su salida entra al integrador y por `R_coupling`.

## Simular en LTspice

- Abre el `.asc` y pulsa *Run*. Las directivas ya están en el esquemático: `.param`, `.tran`, `.ic` y, en los barridos, `.step`.
- Para cambiar R4 o Rc, edita la línea `.param` (doble clic sobre el texto).
- En los archivos con `.step` se guardan solo x, y y z de cada oscilador (`.save`), para no llenar el disco.
- `05_limite_…` es una simulación de 21 × 20 s: puede tardar mucho en LTspice. Para mirarla, conviene cambiar `.tran 0 20 3.6 10u` por `.tran 0 4 0.5 10u`.
- Tiempos de referencia en ngspice: 1 s simulado con 3 osciladores tarda ~20 s.

## Cómo se verificó

Aquí no se puede abrir LTspice, así que cada `.asc` se convirtió de vuelta a netlist con `scripts/asc2ngspice.py`, que reconstruye las conexiones a partir de la geometría del dibujo igual que LTspice: cables, uniones en T y etiquetas. Luego se simuló en ngspice contra el `.cir` equivalente de `gen_ring.py`, con las mismas condiciones iniciales.

En los 9 archivos, la diferencia máxima entre ambas simulaciones fue ≤ 15 µV sobre señales de ~0,55 V, es decir, error de redondeo numérico. Los dibujos tienen exactamente las mismas conexiones que los circuitos de ngspice.

**Lo único no verificable aquí** es el símbolo `opamp2` de los archivos `TL082_*`, cuyos pines se asumen en las mismas posiciones que el ADTL082 (In− arriba, In+ abajo). Si en LTspice esos dos archivos no oscilan, revisa que la entrada "−" del opamp quede arriba.

## Generar otros

```bash
cd ltspice      # (o cualquier subcarpeta; ajusta la ruta a ../scripts o ../../scripts)
python ../scripts/ring2asc.py -N 4 --R4 43k --Rc 10Meg -o anillo4.asc
python ../scripts/ring2asc.py -N 3 --R4 43k,41k,40k --step "1Meg 10Meg 24.5Meg 24.6Meg" -o mi_barrido.asc
python ../scripts/ring2asc.py -N 3 --R4 43k,41k,40k --opamp TL082 -o n3_tl082.asc
python ../scripts/ring2asc.py -N 6 --R4 50k --vcc 15 -o n6_15V.asc           # alimentación ±15 V
```

## "Me salen círculos en vez del Rössler clásico"

Es lo esperado según el valor de R4, no un error del esquemático:

| R4 | Lo que se ve en y vs x |
|---|---|
| 50k | **período 1: una sola vuelta, parecida a un círculo o elipse** |
| 43k | período 2: dos vueltas (dos "círculos" anidados) |
| 37k | período 4: cuatro vueltas |
| 35,5k | **caos: la banda que se abre y se dobla, el atractor clásico de Rössler** |

**¿Por qué el esquemático original sí "se ve como Rössler"?** Usa R4 = 43k / 41k / 40k, es decir, período 2: dos vueltas, y en z vs x el pico y el pliegue característicos. Además, LTspice grafica desde el inicio, y el arranque desde el centro dibuja una espiral que se abre y se parece mucho al atractor. Ver `resultados/validacion/ltspice_original_transitorio_vs_estable.png`. Los circuitos de `06_topologias` ya usan R4 = 43k para verse igual que el original. Con 50k quedaría una sola vuelta.

La forma clásica, la caótica, solo aparece en la zona caótica. Para verla, abre `01_un_oscilador/01b_un_oscilador_R4_35.5k_caos.asc` y grafica V(y1) contra V(x1) y V(z1) contra V(x1). Para ver la transición completa usa `01c_un_oscilador_pasos_R4.asc`.
