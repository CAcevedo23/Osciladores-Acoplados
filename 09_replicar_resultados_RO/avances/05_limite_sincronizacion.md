> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Límite de sincronización entre 23 y 25 MΩ · 3 osciladores

El barrido grueso (`04_barrido_rc.md`) mostró sincronía en 23 MΩ y ya no en 25 MΩ. Aquí se afina ese intervalo **en pasos de 100 kΩ**.

**Circuito:** el mismo de antes, con 3 osciladores (R4 = 43k / 41k / 40k), el acoplador corregido y el mismo Rc en los tres.

## Archivos

- `circuitos/05_limite_23M_25M/lim01_23.0M.cir` … `lim21_25.0M.cir`: 21 circuitos (23,0; 23,1; … ; 25,0 MΩ).
  - Simulan **20 s** y miden entre 4 y 20 s, así que los 4 primeros segundos se descartan como transitorio.
  - Para no generar archivos enormes, el `.dat` guarda **solo el último segundo**, remuestreado a paso uniforme (~15 MB). Las mediciones de ngspice sí usan toda la ventana de 16 s.
  - Cada uno tarda unos 5–7 minutos.
- `resultados/05_limite_23M_25M/`:
  - `tabla_limite.csv`
  - `limite_23M_25M.png`
  - las figuras espacio-temporales de 24,5 MΩ y 24,6 MΩ.

```bash
cd circuitos/05_limite_23M_25M
ngspice -b lim16_24.5M.cir          # último valor sincronizado
ngspice -b lim17_24.6M.cir          # primer valor sin sincronía
# los 21 en paralelo (Ubuntu/WSL):
ls lim*.cir | xargs -P $(nproc) -I{} sh -c 'ngspice -b {} > {}.log 2>&1'
```

## Por qué simulaciones largas

Cerca del límite la pérdida de sincronía es **intermitente**: los osciladores pasan largos ratos casi enganchados y de vez en cuando uno desliza un ciclo completo. Justo pasado el límite, esos deslizamientos ocurren cada ~1 s o más, así que una simulación de 1 s puede no ver ninguno y clasificar mal el caso. Por eso todos los valores se simularon primero con 4 s, y la zona del límite (24,3–24,8 MΩ) además con 20 s.

## Resultados

| Archivo | Rc | E/A | R | PLV mín. | Δf (Hz) | Régimen |
|---|---|---|---|---|---|---|
| lim01–lim13 | 23,0 – 24,2 MΩ | 0,81 → 0,92 | 0,86 → 0,81 | 1,000 | < 0,001 | enganche de fase (4 s) |
| lim14 | 24,3 MΩ | 0,956 | 0,795 | 1,000 | 0,0002 | enganche de fase (20 s) |
| lim15 | 24,4 MΩ | 0,974 | 0,788 | 1,000 | 0,0005 | enganche de fase (20 s) |
| **lim16** | **24,5 MΩ** | **0,994** | **0,775** | **1,000** | **0,0007** | **enganche de fase, el último (20 s)** |
| **lim17** | **24,6 MΩ** | **1,013** | **0,751** | **0,916** | **0,83** | **sin sincronía, el primero (20 s)** |
| lim18 | 24,7 MΩ | 1,013 | 0,638 | 0,716 | 1,18 | sin sincronía (20 s) |
| lim19 | 24,8 MΩ | 1,013 | 0,743 | 0,836 | 1,46 | sin sincronía (20 s) |
| lim20 | 24,9 MΩ | 1,013 | 0,740 | 0,846 | 1,69 | sin sincronía (4 s) |
| lim21 | 25,0 MΩ | 1,016 | 0,745 | 0,830 | 1,75 | sin sincronía (4 s) |

La tabla completa, con los valores de 4 s y de 20 s lado a lado, está en `resultados/05_limite_23M_25M/tabla_limite.csv`. Donde hay corridas de 4 s y de 20 s, ambas dan el mismo régimen.

## Conclusión

**El límite de sincronización está entre 24,5 y 24,6 MΩ: R_quiebre ≈ 24,55 ± 0,05 MΩ** para N = 3 con R4 = 43k/41k/40k (modelo TL082).

- En 24,5 MΩ la diferencia de frecuencias medida es 0,0007 Hz: en 16 s se desliza solo 0,01 de ciclo, o sea, ningún deslizamiento real.
- En 24,6 MΩ la diferencia salta a 0,83 Hz, unos 13 ciclos deslizados en 16 s.
- La figura espacio-temporal de 24,6 MΩ muestra cómo se pierde: los osciladores 2 y 3 (41k y 40k, los más parecidos) siguen enganchados entre sí. Es el oscilador 1 (43k, el de frecuencia más distinta) el que se suelta y desliza un ciclo cada ~1,2 s. Entre deslizamientos, el error E/A y el orden R vuelven casi a los valores del estado enganchado.
- Δf salta de ~0 a 0,83 Hz en solo 100 kΩ. Para ver la forma exacta de la transición (en teoría, Δf crece como la raíz de la distancia al límite) habría que afinar entre 24,5 y 24,6 MΩ, por ejemplo en pasos de 10 kΩ.
- **Precisión:** el número exacto depende del modelo del opamp y de los valores nominales. Con las tolerancias reales de las resistencias el límite se moverá; estimar cuánto es tarea del Monte Carlo (objetivos 8–11).

En la convención del objetivo 12, este valor es el primer punto de la curva **R_quiebre(N = 3) ≈ 24,55 MΩ**. Para N = 5 y N = 6 se puede usar el mismo procedimiento: un barrido grueso con `gen_ring.py --sweep Rc` y luego uno fino con `--tstop 20`.
