> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# 11 · Límites de ngspice: ¿cuántos osciladores aguanta el espacio-tiempo?

**Respuesta corta:** hasta N = 400 osciladores (anillos Monte Carlo, resistencias al 1 %), ngspice
siempre entrega un espacio-tiempo que oscila: **nunca un bloque de un solo color**. Lo que se rompe
antes es otra cosa:

1. **El lenguaje de control de ngspice no evalúa una línea de más de ~1000 palabras**, y casi siempre
   lo hace en silencio (a lo más "no such variable"). En nuestros netlists eso pasaba en:
   - la suma de la amplitud A (≈ 6N palabras) → **desde N ≈ 167 no se calculaban E/A ni el régimen**;
   - `linearize` con las 3N señales (≈ 3N palabras) → **desde N ≈ 333 el .dat salía sin recortar**,
     con el arranque incluido (la amplitud aparente sube de 0,91 a 1,04 V).
   Las dos cosas quedaron **corregidas en `gen_ring.py`**: las sumas se hacen por trozos de 100
   términos y `linearize` va sin lista (probado con 6000 señales). `wrdata` y `.save` no tienen ese
   límite (probados con 6000).
2. **El tiempo de cómputo**: crece como ~N^1,6–1,8 hasta N = 200 y mucho más rápido después.
   Simular 4 s (como las topologías) tomaría **~12 h con N = 200 y ~7 días con N = 400** en un núcleo.
3. **La memoria no es límite**: 264 MB con N = 400.

![Límites de ngspice](../resultados/png/limites/limites_ngspice.png)

## Mediciones (12 ms simulados, paso máximo 10 µs, KLU, 2 núcleos en la nube)

| N | circuitos MC | tiempo (mediana) | memoria | espacio-tiempo | horas estimadas para 4 s |
|---|---|---|---|---|---|
| 3 | 3 | 0,17 s | — | oscila | 0,02 |
| 25 | 3 | 3,9 s | 33 MB | oscila | 0,36 |
| 50 | 3 | 12,6 s | 39 MB | oscila | 1,2 |
| 100 | 3 | 43 s | 65 MB | oscila | 4,0 |
| 200 | 3 | 135 s | 119 MB | oscila | 12,5 |
| 400 | 1 | 1859 s (31 min) | 264 MB | oscila | 172 (~7 días) |

"Un solo color" = desviación estándar de todo el bloque y(oscilador, tiempo) de los últimos 10 ms
menor que 0,01 V. En todos los casos fue ~0,28–0,31 V. Las horas para 4 s se estiman como
(segundos por paso de la corrida de 12 ms, con el arranque incluido) × 400 000 pasos.
La fila de N = 400 se midió antes de corregir `linearize`, así que su amplitud (1,04 V) incluye el
arranque; el tiempo de cómputo no cambia.

## Cómo repetirlo

```
cd simulacion/circuitos/11_limites_ngspice
cp ../models.lib .
python3 ../../scripts/limites_ngspice.py --N 25 50 100 200 --tol 1% --replicas 3 --csv limites.csv
python3 ../../scripts/limites_ngspice.py --N 400 --tol 1% --replicas 1 --csv limites.csv --guardar-dat
```

Cada corrida agrega una fila a la tabla (si se corta, al relanzar sigue donde quedó) y deja
`*_errores.txt` con los mensajes de ngspice.

## Lo que falta

- N = 800 y más: con la tendencia actual, solo 12 ms simulados tomarían horas. Se puede probar
  con 1–2 ms para ver si ngspice siquiera arranca.
- El salto de costo entre N = 200 y 400 (de ~N^1,7 a ~N^3,8) no está explicado; puede ser memoria
  caché o el orden que elige KLU.
- El tiempo físico para que un anillo grande se ordene crece como N² (doc 09), así que 4 s no
  alcanzan para N grandes aunque el cómputo fuera rápido.

## Convergencia: desde qué N falla (18-12-2026)

![Convergencia](../resultados/png/limites/convergencia_ngspice.png)

- **Al inicio no falla hasta N = 3200** (saltando el punto de partida con `uic`) ni hasta N = 800 (calculándolo). El trabajo no depende de N: 29 iteraciones para el punto de partida y unas 500 para los primeros 5 µs.
- **Lo que limita el arranque es el tiempo:** el punto de partida toma 4,5 min con N = 400 y 49 min con N = 800. Con `uic`, N = 3200 toma 46 min para 5 µs.
- **Durante la simulación (8,7 ms) sí hay fallas de Newton:** 0 a 2 con N = 50 a 200; 1 y 17 con N = 300; 1 y 2 con 400; 7 con 500; 9 con 600; 117 con 800. Nunca se detuvo del todo.
- **Remedio probado en la placa de N = 300 que se trababa:** `.options abstol=1e-10 vntol=1e-5` baja de 17 fallas a 0. La señal cambia como máximo 5 mV (0,5 % de la amplitud). Subir `itl4` a 200 no sirve.
- Datos: `trabas_por_N.csv` y `arranque_por_N.csv`. Hay una sola placa con 500, 600 y 800, así que esos números pueden variar.

## Hasta N = 6400 (19-12-2026)

La lentitud del arranque venía de búsquedas lineales dentro de ngspice (fuentes de control, condiciones iniciales y modelos), no del circuito. Con ngspice 42 recompilado (`circuitos/11_limites_ngspice/ngspice42_busquedas_rapidas.patch`) y los modelos DX/JX compartidos (`models_gp.lib`), el resultado es idéntico al original en las pruebas (N = 25 y 800 contra ngspice original; N = 3200 al compartir modelos).

| N | Iteraciones en 0,1 ms, con `uic` | Iteraciones en 0,1 ms, con punto de partida | Memoria |
|---|---|---|---|
| 25 | 765 | 952 | 19 MB |
| 800 | 784 | 978 | 0,33 GB |
| 3200 | 783 | 995 | 1,4 GB |
| 6400 | 760 (19 min) | 981 (25 min) | 2,9 GB |

- **N = 6400 converge desde el inicio de las dos formas.** El trabajo no aumenta con N. N = 12800 quedó a medias (iba en 3,5 µs, sin fallar); usaba 6,5 GB.
- **Remedio confirmado con N = 800:** `abstol=1e-10 vntol=1e-5` baja de 117 fallas a 0 en 8,7 ms y la señal x cambia como máximo 4,5 mV. Con el ngspice recompilado tomó 8 minutos.
- **Cuidado:** reemplazar las fuentes POLY del TL082 por fuentes lineales equivalentes da la misma señal en los primeros microsegundos, pero empeora mucho la convergencia (se traba ya con N = 100). No usarlo.
- Pendiente: N = 12800 y más, y 6400 por varios ms.
