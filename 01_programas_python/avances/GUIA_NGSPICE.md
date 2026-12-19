> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Guía práctica: simular y medir los osciladores tú mismo en ngspice

Todo lo de esta guía se hace **solo con ngspice**. Python solo hace falta para *generar* un circuito con otro número de osciladores (sección 7). Los circuitos ya vienen generados en `circuitos/`.

---

## 1. Instalar ngspice

- **Windows (10/11, 64 bits):** en https://ngspice.sourceforge.io/download.html descarga la versión para MS Windows. Viene comprimida en `.7z`, así que necesitas 7-Zip para extraerla. Al descomprimirla queda una carpeta `Spice64`, y el programa está en `Spice64\bin\ngspice.exe` (ventana gráfica con consola y gráficos). Puede venir también `ngspice_con.exe`, la versión de consola, útil para el modo batch.
- **Linux:** `sudo apt install ngspice` (o el equivalente de tu distribución).
- **macOS:** `brew install ngspice`.

Estos archivos se probaron con ngspice 42. Cualquier versión igual o más nueva sirve.

## 2. Estructura de carpetas

```
simulacion/
  circuitos/
    models.lib                    <- modelos TL082 y 1N4148 (lo usan todos los circuitos)
    01_un_oscilador/              <- roessler_1osc.cir, lyap_r35_5k.cir, lyap_r43k.cir
    02_tres_osciladores_asc/      <- el .asc convertido (fiel / con acoplador corregido)
    03_anillos/                   <- n3, n3_orig, n3_1M, n5, n5_s7, n6, n6_s7
    04_barrido_rc_3osc/           <- 3 osciladores con Rc = 100k ... (un .cir por valor)
    05_limite_23M_25M/            <- Rc de 23,0 a 25,0 MΩ en pasos de 100k
    06_topologias/9V, 15V/ <- N = 1…6 con las conexiones del dibujo, R4 = 43k (aquí models.lib está dos niveles arriba: ../../models.lib)
  scripts/                        <- programas en Python
  resultados/                     <- figuras, métricas y resúmenes ya calculados
  docs/                           <- esta guía y la documentación
```

Todos los circuitos incluyen `../models.lib`. **ngspice busca esa ruta desde la carpeta actual**, así que siempre hay que entrar primero a la carpeta del circuito (por ejemplo `circuitos/03_anillos/`).

## 3. Correr un circuito

**Modo interactivo** (con gráficos y consola para seguir trabajando):

- Windows: abre `ngspice.exe` y en su consola escribe
  ```
  cd .../simulacion/circuitos/03_anillos
  source n3.cir
  ```
  Usa `/` en las rutas, no `\`.
- Linux/macOS: en una terminal, `cd .../circuitos/03_anillos` y luego `ngspice n3.cir`.

**Modo batch** (sin gráficos, solo números; útil para barridos largos):
```
ngspice -b n6.cir            (Windows: ngspice_con -b n6.cir)
```

Tiempos aproximados para 1 s simulado: N = 3 → 20 s, N = 5 → 35 s, N = 6 → 45 s, incluidas las mediciones.

Al terminar verás un bloque como este por cada corrida, y al final un **RESUMEN**:

```
------------- Rcval = 50000000 -------------
Frecuencias (Hz): 1138.04 1131.02 1129.51
Dispersion de frecuencias df (Hz): 8.53
Amplitud RMS A (V): 0.36
Error de sincronizacion E/A: 1.317
Orden de Kuramoto R: 0.522
Par 1-2:  PLV = 0.147   desfase (rad) = -1.27
...
=> REGIMEN: sin sincronia (las fases se deslizan)
```

El resumen se guarda también en `<nombre>_resumen.txt`. Las señales de la última corrida quedan en `<nombre>.dat` (columnas `time x1 y1 z1 x2 …`), por si quieres abrirlas en Excel, Python u Origin.

## 4. Cambiar parámetros y hacer barridos

Cada archivo `nN.cir` tiene arriba:

```
.param R4val=43k     $ resistencia de control (si es igual en todos)
.param Rcval=50Meg   $ resistencia de acoplamiento
```

Edita el valor, guarda y vuelve a correr.

**Barrido**: dentro del bloque `.control` está la lista de valores que se simulan:

```
set lista = ( 43k )
```

Si pones varios valores, ngspice los recorre uno por uno (con `alterparam` + `reset` + `run`), mide cada corrida y al final muestra la tabla:

```
set lista = ( 46k 44k 42k 40k 38k 36k 34k )
```

El parámetro que recorre la lista (R4val o Rcval) aparece en la línea `alterparam` justo debajo del `foreach`. Si quieres barrer el otro, cambia el nombre en esa línea. Ojo: `n3.cir`, `n3_orig.cir` y `n3_1M.cir` tienen un R4 distinto en cada oscilador (43k/41k/40k), así que en ellos el barrido es sobre **Rc**.

Otros ajustes del bloque `.control`:

| Variable | Qué controla |
|---|---|
| `let tini = 0.2` | Inicio de la ventana de medición: lo anterior se descarta como transitorio |
| `let tfin = 0.999` | Fin de la ventana (justo antes de tstop) |
| `let ncic = 50` | Cuántos ciclos, repartidos en la ventana, se usan para las fases |

Si alargas la simulación (`.tran 10u 2 ...`), ajusta `tfin` a un valor un poco menor que el nuevo tstop.

## 5. Gráficos

En modo interactivo se abren tres gráficos de la última corrida:

1. **Espacio-tiempo:** y₁, y₂, … apiladas (cada una desplazada 1,2 V) en los últimos 20 ms. Si las crestas se alinean en vertical, hay sincronía. Si quedan inclinadas pero fijas, hay desfases constantes. Si se van corriendo de un ciclo a otro, no hay sincronía.
2. **E(t)/A:** error de sincronización instantáneo en los últimos 20 ms; la línea azul es el promedio (el valor E/A del resumen). Cerca de 0 = osciladores idénticos. El error sube y baja dentro de cada ciclo: si lo graficas en toda la simulación (900 ciclos) se ve como un bloque sólido.
3. **Diagrama de fase y₁ vs x₁.** Lleva la opción `retraceplot`: sin ella ngspice deja de dibujar cuando x cambia de dirección (avisa "scale not monotonic") y la órbita sale cortada.

Después puedes escribir comandos en la consola (`ngspice N ->`). Algunos útiles:

```
plot v(y2) vs v(x2) retraceplot              diagrama de fase de otro oscilador
plot v(y1) v(y2) v(y3) xlimit 0.95 0.96      señales superpuestas, 10 ms
plot e_1_2 e_2_3                             error entre pares concretos
plot v(z1) v(z2)
print EA R plvmin df                         métricas de la última corrida
print plv_1_2 dphi_1_2 f1 f2                 PLV, desfase y frecuencias
meas tran tx when v(x1)=0 rise=10 td=0.5     tiempo del 10.º cruce de x1 tras 0,5 s
meas tran ymax max v(y1) from=0.5 to=0.9     máximo de y1 en una ventana
hardcopy figura.svg v(y1) vs v(x1) retraceplot   guarda un gráfico (set hcopydevtype=svg antes)
```

## 6. Qué mide cada número (y cómo lo calcula ngspice)

El "espacio" es la posición i del oscilador en el anillo, y el "tiempo" es t. Medir la dinámica espacio-temporal significa comparar entre sí las N señales registradas **simultáneamente**.

| Métrica | Cómo se calcula en el `.control` | Interpretación |
|---|---|---|
| Frecuencia fᵢ | Tiempo entre el 1.er y el último cruce por cero (subida) de xᵢ en la ventana, dividido por el número de ciclos | Todas iguales → enganche en frecuencia |
| df | máx(fᵢ) − mín(fᵢ) | ≈ 0 → enganchados |
| A | √(Σ varianzas de x, y, z de todos / N), con `meas rms` y `meas avg` | Amplitud de referencia |
| E/A | `e_i_j = |Xᵢ − Xⱼ|` como vector en el tiempo, promediado con `meas avg` entre vecinos, dividido por A | < 0,05 → **sincronización completa** |
| Fase φⱼ | En cada cruce de x₁ (fase de referencia 0) se busca el siguiente cruce de xⱼ: φⱼ = −2π (tⱼ − t_ref)/Tⱼ | Base de PLV y R |
| PLVᵢⱼ | \|promedio de e^{i(φⱼ − φᵢ)}\| sobre `ncic` instantes repartidos en la ventana | 1 = fase bloqueada, 0 = sin relación |
| desfase | Ángulo medio de φⱼ − φᵢ | Patrón espacial: 0 = en fase; ≠ 0 fijo = onda o patrón |
| R (Kuramoto) | \|(1/N) Σ e^{iφⱼ}\| promediado | 1 = todos en fase |

**Criterio de régimen** que imprime el script: E/A < 0,05 → sincronización completa; si no, PLV mínimo > 0,95 → enganche de fase con desfases fijos; si no, sin sincronía.

Estos resultados se compararon con un análisis independiente en Python (fase por transformada de Hilbert) y coinciden: E/A con 3 decimales, R y PLV con unas centésimas de diferencia, y las frecuencias dentro de 0,1 Hz.

**En el laboratorio** se mide lo mismo: adquiere y₁ … y_N (mejor también x₁ … x_N) al mismo tiempo, con un osciloscopio multicanal o una DAQ, a ≥ 20–50 kHz y durante al menos 0,5–1 s después del transitorio. Con los datos en columnas `t x1 y1 z1 …`, `scripts/analyze_st.py` calcula las mismas métricas.

## 7. Circuitos con otro número de osciladores

Para generar un circuito con otro número de osciladores se usa Python (solo para crear el archivo):

```
cd circuitos/03_anillos
python ../../scripts/gen_ring.py -N 8 --R4 43k --Rc 50Meg -o n8.cir
python ../../scripts/gen_ring.py -N 6 --sweep Rc --tstop 2 --seed 3 -o n6_rc.cir
python ../../scripts/gen_ring.py -N 3 --R4 43k,41k,40k --coupler original --sweep Rc -o n3_orig.cir
```

Opciones principales:
- `--R4` y `--Rc`: un valor, o uno por oscilador separado por comas.
- `--seed`: cambia las condiciones iniciales.
- `--topology ring|all`
- `--coupler fixed|original`
- `--sweep R4|Rc`
- `--tstop`, `--t0`, `--ncic`
- `--vcc 15`: alimentación de los opamps en ±V (por defecto 9, como el esquemático original; los circuitos reales usan 15).
- `--guardar-ultimos S`: el `.dat` guarda solo los últimos S segundos, a paso uniforme. Por defecto se guarda todo si tstop ≤ 2 s, y solo el último segundo en simulaciones más largas (un `.dat` de 20 s completo pesaría ~300 MB). Las mediciones siempre usan toda la ventana.

Dentro del netlist, cada componente lleva el número de su oscilador: `R4_3`, `C2_5`, `Rcoup_2`. Por ejemplo, para desajustar solo el oscilador 3 cambia `R4_3 ninv_3 y3 {R4val}` por `R4_3 ninv_3 y3 41k`.

## 8. Problemas frecuentes (y por qué)

- **`could not find a valid modelname`:** no estás en la carpeta correcta. Haz `cd` a la carpeta del circuito (p. ej. `circuitos/03_anillos/`) antes de `source`.
- **Dentro de `.control`, `$` NO es un comentario:** ahí `$` sustituye variables, así que los comentarios van en líneas que empiezan con `*`. En la parte del circuito, `$` sí funciona como comentario.
- **ngspice no distingue mayúsculas de minúsculas:** `T1` y `t1` son la misma variable, y `E_1_2` pisa a `e_1_2`. Usa nombres distintos.
- **`.ic`:** además de x, y y z se fijan en 0 V las entradas inversoras de los integradores (`nx_i`, `ny_i`, `nz_i`). Sin eso, el punto de operación deja los capacitores cargados con otra tensión y las salidas saltan a unos −6 V al empezar, así que la condición inicial real no sería la escrita.
- **`meas ... rms` da "out of interval"** si la ventana termina exactamente en tstop. Por eso `tfin` es un poco menor.
- **El diagrama de fase sale cortado** (solo un pedazo de órbita): agrega `retraceplot` al final del comando `plot ... vs ...`.
- **Un gráfico en el tiempo se ve como un bloque sólido:** hay cientos de ciclos en pantalla; acerca con `xlimit`, por ejemplo `plot v(y1) xlimit 0.95 0.97`.
- **Los gráficos no se abren:** en modo batch (`-b`) no hay gráficos. Usa el modo interactivo.
- **Las condiciones iniciales importan:** con acoplamiento débil hay multiestabilidad (ver `02_anillos_espacio_temporal.md`). Repite cada caso con varias `--seed`.
