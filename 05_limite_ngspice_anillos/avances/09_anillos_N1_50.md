> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# 09 · Anillos bidireccionales de 1 a 50 osciladores

Continuación de `07_topologias.md`: la misma regla de conexión de las configuraciones 2, 3, 4 y 6
(cada oscilador conectado **en ambos sentidos con sus dos vecinos**, 1⇄2, 2⇄3, …, N⇄1), sin la 5
(lazo dirigido con centro), llevada de N = 1 hasta N = 50.

## Condiciones

| | |
|---|---|
| Circuito | Rössler HCP 1994, TL082 (Boyle), 1 diodo 1N4148 |
| R4 | 43 kΩ en todos (igual que la figura de topologías) |
| Rc (acoplamiento) | 50 MΩ |
| Alimentación | ±9 V |
| Simulación | `.tran 10u 4`, métricas entre 0,8 y 4 s, `.dat` con los últimos 100 ms |
| Condiciones iniciales | al azar, semilla 1 de `gen_ring.py` (el oscilador k parte igual en todos los N) |
| Solver | KLU (`.options klu`, agregado en una copia temporal por `corre_anillos.sh`); N = 49 y 50 con el solver normal |

Se comprobó que el generador reproduce `t6_anillo` (N = 6: E/A = 0,336 en ambos) y `t1` (1136,4 Hz),
y que KLU da lo mismo que el solver normal (N = 6: E/A 0,33579 vs 0,33581).

## Archivos

- `circuitos/09_anillos_N1_50/anillo_N01.cir … anillo_N50.cir` y `corre_anillos.sh`
- `resultados/09_anillos_N1_50/anillos_01.png … anillos_10.png` (5 anillos por figura)
- `resultados/09_anillos_N1_50/tabla_anillos.csv` (también como hoja de cálculo en Claude)
- `scripts/tabla_anillos.py` (tabla) y `scripts/figura_topologias.py --patron … --por-figura 5` (figuras)

Para repetir todo en Ubuntu:

```
cd simulacion/circuitos/09_anillos_N1_50
bash corre_anillos.sh 1 50            # usa todos los núcleos; N grandes tardan (ver abajo)
python3 ../../scripts/tabla_anillos.py -o ../../resultados/09_anillos_N1_50/tabla_anillos.csv
python3 ../../scripts/figura_topologias.py --patron "anillo_N*.cir" --por-figura 5 -o ../../resultados/09_anillos_N1_50/anillos.png
```

## Resultados

1. **N = 2, 3 y 4: sincronización completa** (E/A ≈ 10⁻⁹, R = 1). Igual que en `07_topologias`.
2. **N ≥ 5: siempre "misma frecuencia, desfasados"** (enganche de fase). Todos oscilan a ~1137,2 Hz,
   pero cada uno con un desfase fijo respecto de sus vecinos. No aparece ningún N "sin sincronía"
   hasta 50: el PLV mínimo baja lentamente (0,999 en N = 5 → 0,95 en N = 50), justo en el umbral.
3. **El patrón es fuente–sumidero, no una onda que gira** (vueltas de fase q = 0 en todos).
   Un oscilador va adelante (la "fuente"), el atraso crece hacia ambos lados del anillo y los dos
   frentes se encuentran en el lado opuesto (el "sumidero"). En las figuras se ve como bandas en "V"
   o en zig-zag en el espacio-tiempo.
4. **El desfase total crece con N**: rango de fase 35° (N = 5) → 147° (N = 10) → ~290° (N = 19)
   → ~420° (N = 40) → 590° (N = 50). Entre vecinos el desfase se satura en unos **58–65°** desde N ≈ 22.
   Por eso el orden R cae (0,97 en N = 5 → entre 0,13 y 0,36 desde N ≈ 35) aunque sigan enganchados.
5. **Δf crece con N** (≈0,0003 Hz en N = 5 → 0,32 Hz en N = 50): en los anillos grandes la frecuencia
   todavía no es exactamente la misma en todos; es el primer síntoma de que el enganche se debilita.
6. **El oscilador que va adelante depende de las condiciones iniciales**: es el 6 para N = 7–21,
   el 20–21 para N = 22–32, el 31 para N = 33–34 y el 32 para N = 35–50. Como el oscilador k parte siempre del mismo estado,
   el patrón lo "elige" el estado inicial. Con otra semilla el patrón puede ser otro.
7. **Los anillos grandes no habían terminado de asentarse**: E/A en los últimos 100 ms es algo mayor
   que en la ventana completa y R algo menor (N = 50: E/A 0,546 → 0,587; R 0,14 → 0,09). Coincide con
   lo esperado: el modo más lento del anillo tiene λ₁ = 2 − 2·cos(2π/N) ≈ (2π/N)², así que el tiempo
   para ordenarse crece como N². Para los N grandes, 4 s probablemente no alcanzan para el estado final.

## Cómo se relaciona con la teoría

- Los modos de un anillo de osciladores idénticos son ondas de Fourier e^{2πikj/N}, con autovalor
  λ_k = 2 − 2·cos(2πk/N). q = k sería una onda que gira k veces; aquí no apareció ninguna (q = 0).
- Rand, *Nonlinear Vibrations*, cap. 11.2: cadena de N osciladores de fase (matriz tridiagonal).
  Es el caso abierto; el anillo la vuelve circulante.
- Gambuzza, Minati y Frasca 2020: observan ondas viajeras, sincronización global y quimeras en anillos
  electrónicos.
- Heagy, Carroll y Pecora, PRL 74, 4185 (1995): inestabilidad de tamaño en anillos (no está en la carpeta).

## Tiempo de cómputo

El costo crece casi como N^1,7 (N = 6: 1,3 min; N = 22: 15 min; N = 48: 41 min, con KLU y 2 corridas a la vez en la nube),
por la estructura de la matriz (nodos de alimentación compartidos por todos los opamps). Con 16
corridas simultáneas en el PC, cada una va bastante más lenta (N = 36: 6,2 h).
