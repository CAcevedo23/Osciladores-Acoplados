> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Barrido de la resistencia de acoplamiento Rc · 3 osciladores

**Circuito:** 3 osciladores con los valores de R4 del esquemático (43k / 41k / 40k), acoplador corregido (restador y_j − y_i) y Rc igual en los tres. Se simula 1 s y se mide entre 0,2 y 1 s.

**Valores de Rc:** de 100 kΩ a 1 MΩ en pasos de 100 kΩ, luego de 2 en 2 MΩ (3, 5, 7 … MΩ) hasta el primer valor en el que el análisis espacio-temporal ya no encuentra sincronía: **25 MΩ**. Para confirmar, se simuló también de 27 a 41 MΩ, y en todos esos valores sigue sin haber sincronía.

## Archivos

- `circuitos/04_barrido_rc_3osc/rc01_100k.cir` … `rc22_25M.cir`: un circuito por valor de Rc, numerado en orden.
- `circuitos/04_barrido_rc_3osc/barrido_rc_completo.cir`: los 22 valores en una sola ejecución de ngspice (unos 7–8 min). Al final imprime la tabla e incluye `barrido_rc_completo_resumen.txt`.
- `resultados/04_barrido_rc_3osc/`:
  - `tabla_barrido_rc.csv`: separada por `;`, se abre directo en Excel.
  - `barrido_rc_3osc.png`: las métricas en función de Rc.
  - figuras espacio-temporales de 1 MΩ, 23 MΩ y 25 MΩ.

```bash
cd circuitos/04_barrido_rc_3osc
ngspice rc10_1M.cir                       # un valor, con gráficos
ngspice -b barrido_rc_completo.cir        # todo el barrido, solo números
python ../../scripts/analyze_st.py rc22_25M.dat -o rc22_25M      # figura espacio-temporal
```

## Resultados (medidos en ngspice; verificados con `analyze_st.py`)

| Archivo | Rc | E/A | R (Kuramoto) | PLV mín. | Δf (Hz) | Régimen |
|---|---|---|---|---|---|---|
| rc01 | 100 kΩ | 0,004 | 1,000 | 1,000 | 0 | sincronización completa |
| rc02 | 200 kΩ | 0,008 | 1,000 | 1,000 | 0 | sincronización completa |
| rc03 | 300 kΩ | 0,011 | 1,000 | 1,000 | 0 | sincronización completa |
| rc04 | 400 kΩ | 0,013 | 1,000 | 1,000 | 0 | sincronización completa |
| rc05 | 500 kΩ | 0,014 | 1,000 | 1,000 | 0 | sincronización completa |
| rc06 | 600 kΩ | 0,016 | 1,000 | 1,000 | 0 | sincronización completa |
| rc07 | 700 kΩ | 0,017 | 1,000 | 1,000 | 0 | sincronización completa |
| rc08 | 800 kΩ | 0,019 | 1,000 | 1,000 | 0 | sincronización completa |
| rc09 | 900 kΩ | 0,021 | 1,000 | 1,000 | 0 | sincronización completa |
| rc10 | 1 MΩ | 0,022 | 1,000 | 1,000 | 0 | sincronización completa |
| rc11 | 3 MΩ | 0,070 | 0,999 | 1,000 | 0 | enganche de fase |
| rc12 | 5 MΩ | 0,125 | 0,998 | 1,000 | 0 | enganche de fase |
| rc13 | 7 MΩ | 0,184 | 0,995 | 1,000 | 0 | enganche de fase |
| rc14 | 9 MΩ | 0,244 | 0,990 | 1,000 | 0 | enganche de fase |
| rc15 | 11 MΩ | 0,307 | 0,983 | 1,000 | 0 | enganche de fase |
| rc16 | 13 MΩ | 0,373 | 0,974 | 1,000 | 0 | enganche de fase |
| rc17 | 15 MΩ | 0,443 | 0,963 | 1,000 | 0 | enganche de fase |
| rc18 | 17 MΩ | 0,517 | 0,948 | 1,000 | 0 | enganche de fase |
| rc19 | 19 MΩ | 0,598 | 0,929 | 1,000 | 0 | enganche de fase |
| rc20 | 21 MΩ | 0,691 | 0,902 | 1,000 | 0 | enganche de fase |
| rc21 | 23 MΩ | 0,811 | 0,861 | 1,000 | 0 | enganche de fase (último) |
| **rc22** | **25 MΩ** | **1,033** | **0,745** | **0,863** | **1,46** | **sin sincronía** |
| (confirmación) | 27–41 MΩ | 1,06–1,20 | 0,62–0,72 | 0,21–0,65 | 4–9 | sin sincronía |

## Interpretación

- **Sincronización completa** hasta ~1–2 MΩ: las tres trayectorias son prácticamente idénticas (E/A ≤ 0,02). El límite de 0,05 en E/A es un criterio práctico, así que la frontera exacta entre 1 y 3 MΩ depende de ese umbral.
- **Enganche de fase** de ~3 a 23 MΩ: los tres osciladores mantienen exactamente la misma frecuencia (Δf = 0, PLV = 1), pero sus formas de onda se van diferenciando (E/A crece) y aparecen desfases fijos (R baja de 1 a 0,86).
- **Pérdida de sincronía entre 23 y 25 MΩ:** las frecuencias se separan (1,5 Hz en 25 MΩ, hasta unos 8 Hz en 40 MΩ, que es el desajuste natural entre R4 = 43k y 40k), el PLV cae y las fases empiezan a deslizarse. Desde aquí, el análisis espacio-temporal ya no encuentra relación entre los osciladores.
- **Robustez:** 23 MΩ y 25 MΩ se repitieron con otras condiciones iniciales (`--seed 7`) y dieron el mismo régimen.
- **Para comparar:** tu esquemático usa 50 MΩ, que está bien dentro de la zona sin sincronía. El acoplamiento efectivo es ≈ R7/Rc = 100 kΩ/Rc: el umbral de ~24 MΩ corresponde a ≈ 0,004.
- **Para R_quiebre(N) (objetivo 12):** el mismo procedimiento con `gen_ring.py -N 5` o `-N 6`. Con osciladores distintos entre sí (R4 diferentes), el umbral depende de cuánto difieren sus frecuencias naturales.
