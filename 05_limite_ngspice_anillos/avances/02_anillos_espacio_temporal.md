> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# N osciladores en anillo y análisis espacio-temporal

## Generador (`gen_ring.py`)

Genera un netlist plano para N osciladores. Cada oscilador i tiene un restador por vecino (c_ij = y_j − y_i) y un sumador inversor que inyecta −Σc_ij al integrador de y a través de Rc. El resultado es un acoplamiento difusivo.

- **Topología `ring`** (vecinos i−1 e i+1), como en Heagy–Carroll–Pecora 1994. Con N = 3 coincide con todos-con-todos, que es tu `.asc`. También está disponible `--topology all`.
- **Nombres de componentes:** `R4_3`, `C2_5`, `Rcoup_2`, etc., así cada resistencia queda accesible para barridos y Monte Carlo.
- **Condiciones iniciales:** fija `.ic` en todos los osciladores, con valores distintos para cada uno (`--seed`).
- **Mediciones dentro de ngspice:** el bloque `.control` mide frecuencias, E/A, PLV, desfases y Kuramoto, recorre una lista de valores de R4 o Rc (`alterparam`) y abre los gráficos. Ver `GUIA_NGSPICE.md` (en esta misma carpeta `docs/`).
- **Datos de salida:** el archivo `.dat` (de la última corrida) queda junto al netlist, con el paso de la simulación (máx. 10 µs). `analyze_st.py` lo remuestrea a paso uniforme al cargarlo.
- **Acoplador:** `--coupler fixed` (por defecto) usa el restador correcto. `--coupler original` lo deja como está cableado en el esquemático, con la realimentación en In+.
- **Validación:** con N = 3 reproduce el circuito convertido del `.asc` con un error menor que 1 mV en las 9 variables.

```bash
cd circuitos/03_anillos
python ../../scripts/gen_ring.py -N 6 --R4 43k --Rc 50Meg -o n6.cir
ngspice -b n6.cir                                   # unos 45 s para 1 s simulado, con mediciones
python ../../scripts/analyze_st.py n6.dat --skip 0.2 --title "N=6" -o n6
```

## Cómo se mide la dinámica espacio-temporal (`analyze_st.py`)

"Espacio" es el índice del oscilador i en el anillo; "tiempo" es t. Se miden las N series al mismo tiempo y se comparan entre sí:

| Medida | Definición | Qué indica |
|---|---|---|
| Diagrama espacio-tiempo | y_i(t) como imagen (fila = i) | Vista directa: bandas verticales alineadas = sincronía; bandas inclinadas = ondas o desfases; bandas que se corren = sin sincronía |
| Error de sincronización | E = ⟨‖X_i − X_j‖⟩ entre vecinos, con X = (x, y, z), dividido por la amplitud RMS A | Sincronización **completa** (idéntica): E/A ≈ 0 |
| Fase | φ_i(t) = arg de la señal analítica de x_i (Hilbert). Funciona porque el atractor gira alrededor de un centro | Base de todas las medidas de fase |
| Frecuencia media | f_i = Δφ_i / (2πT) | Todas iguales = enganche en frecuencia |
| PLV_ij | \|⟨e^{i(φ_j − φ_i)}⟩\| | 1 = fase bloqueada, 0 = sin relación |
| Deslizamientos de fase | ciclos que Δφ_ij avanza en el tiempo analizado | 0 = sin deslizamientos |
| Orden de Kuramoto | R(t) = \|(1/N) Σ e^{iφ_i}\| | 1 = todos en fase; menor que 1 = desfasados o desordenados |
| Correlación de y | Pearson a desfase 0, y desfase de máxima correlación cruzada | Complemento lineal de las anteriores |

**Clasificación de regímenes:** sin sincronía (f_i distintas, deslizamientos > 0), enganche de fase con desfases (PLV ≈ 1, Δφ ≠ 0 y constante, E/A > 0) y sincronización completa (E/A ≈ 0, R = 1).

**En el experimento:** se adquieren y_1 … y_N (idealmente también x_i) **de forma simultánea**, con la misma base de tiempo: un osciloscopio de 4 u 8 canales o una DAQ multicanal. Conviene muestrear a ≥ 20–50 kHz (la oscilación está en unos 1,13 kHz) y registrar al menos 0,5–1 s después del transitorio. Si los datos se guardan como `t, x1, y1, z1, …`, se usa el mismo script. Si solo se mide y, basta con calcular la fase con Hilbert sobre y_i.

## Resultados (TL082, 1 s simulado, ventana de medición 0,2–1 s)

Las métricas salen del propio ngspice (bloque `.control`) y se verificaron con `analyze_st.py`. Las dos coinciden: E/A con 3 decimales, R y PLV con unas centésimas de diferencia, y Δf dentro de 0,1 Hz.

| Caso | E/A | ⟨R⟩ | PLV mín. | Δf | Régimen |
|---|---|---|---|---|---|
| N=3, 43k/41k/40k, Rc 50 MΩ, acoplador corregido | 1,32 | 0,52 | 0,15 | 8,5 Hz | sin sincronía (deslizamientos de fase) |
| N=3, mismos valores, acoplador original | 1,29 | 0,53 | 0,04 | 10,6 Hz | sin sincronía |
| N=3, mismos R4, Rc 1 MΩ | 0,02 | 1,00 | 1,00 | 0 | sincronización completa |
| N=5, R4 = 43k, Rc 50 MΩ, semilla 1 | 0,29 | 0,97 | 1,00 | 0 | enganche de fase con desfases fijos |
| N=5, ídem, semilla 7 | 0,002 | 1,00 | 1,00 | 0 | sincronización completa |
| N=6, R4 = 43k, Rc 50 MΩ, semilla 1 | 0,33 | 0,95 | 1,00 | 0 | enganche de fase con desfases fijos |
| N=6, ídem, semilla 7 | 0,004 | 1,00 | 1,00 | 0 | sincronización completa |

- **N = 3 con tus valores:** con 50 MΩ el acoplamiento (≈ R7/Rc = 0,002) no compensa el desajuste de R4, que separa las frecuencias en unos 8 Hz. Las fases se deslizan. El par 2–3 (41k/40k), el más parecido, queda parcialmente enganchado (PLV ≈ 0,68).
- **N = 5 y N = 6:** con osciladores idénticos y acoplamiento débil hay **multiestabilidad**. Según las condiciones iniciales, el sistema termina en sincronía completa o en un patrón con la misma frecuencia y desfases fijos entre vecinos, estable desde unos 0,4 s.
- **Consecuencia para el objetivo 12:** para cada N y cada R hay que correr **varias semillas** y reportar la fracción que sincroniza.

### Nota sobre las condiciones iniciales (corregido)

Con `.ic` solo sobre x, y y z, el punto de operación dejaba las entradas inversoras de los integradores lejos de 0 V. Al empezar la simulación, las salidas saltaban a unos −6 V, así que la condición inicial real no era la escrita. Ahora `.ic` fija también esas entradas (`nx_i`, `ny_i`, `nz_i`, o N001/N004/N008… en los archivos convertidos), y la trayectoria arranca donde se indica tras un transitorio de unos 10 µs. Los resultados de esta tabla ya incluyen la corrección. La versión anterior daba el mismo tipo de resultados, pero con N = 6 y semilla 7 terminaba en el patrón con desfases en vez de sincronía, otra muestra de la multiestabilidad.

**Para trabajar solo con ngspice, ver `GUIA_NGSPICE.md`.**
