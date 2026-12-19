# Osciladores de Rössler acoplados

Simulación del circuito de Heagy, Carroll y Pecora (1994) con 1 a 6 osciladores y en anillos grandes, en ngspice y con un programa propio, para compararla con las placas reales.

Cada carpeta tiene cuatro partes:

- `objetivos/`: qué se quiere lograr.
- `avances/`: qué simulaciones se hicieron y qué dieron.
- `circuitos/`: `cir/` (ngspice) y, cuando existen, `asc/` (LTspice).
- `resultados/`: separados por tipo en `png/` (figuras), `csv/` (tablas), `txt/`, `json/`…

| Carpeta | Qué contiene |
|---|---|
| [01_programas_python](01_programas_python) | Los programas que generan, corren y miden las simulaciones |
| [02_montecarlo_N1_a_N6](02_montecarlo_N1_a_N6) | Las conexiones de 1 a 6 osciladores con resistencias y opamps sorteados, y los patrones según la carga inicial |
| [03_exponente_lyapunov](03_exponente_lyapunov) | Cálculo del mayor exponente de Lyapunov |
| [04_conexiones_N1_a_N6](04_conexiones_N1_a_N6) | Las seis formas de conectar los osciladores que pidió JC, con resistencias ideales |
| [05_limite_ngspice_anillos](05_limite_ngspice_anillos) | Hasta cuántos osciladores en anillo llega ngspice, y un método propio más rápido |
| [06_espacio_tiempo_barrido_R4](06_espacio_tiempo_barrido_R4) | Cómo cambia el espacio-tiempo al subir R4 |
| [07_datos_RO](07_datos_RO) | Mediciones de RO en las placas |
| [08_barrido_R4](08_barrido_R4) | Qué hacen 1 a 6 osciladores al subir R4 |
| [09_replicar_resultados_RO](09_replicar_resultados_RO) | Intentos de llegar a lo mismo que mide RO |
| [10_R_quiebre_segun_N](10_R_quiebre_segun_N) | El Rc donde se pierde la sincronía, según cuántos osciladores hay |

## Cómo correr

```
pip install -r 01_programas_python/requirements.txt
cd 04_conexiones_N1_a_N6/circuitos/cir/9V
ngspice t6_anillo.cir
```

ngspice se corre desde la carpeta del circuito, porque cada `.cir` busca `models.lib` (en la raíz) con una ruta relativa. Los `.dat`, `.raw` y `.log` que genera no se suben: `.gitignore` los deja fuera y se pueden volver a generar.

## Palabras que se repiten / Glosario:

- **E/A**: distancia media entre dos osciladores dividida por la amplitud. Bajo 0,05 se cuentan como sincronizados.
- **Peor par**: una placa pasa solo si todos sus pares conectados están bajo 0,05. El promedio esconde a los pares que fallan.
- **Placa**: un sorteo de resistencias al 1 % (3 sigma). La placa k usa siempre la semilla k.
- **Multiestabilidad**: el mismo circuito, con los mismos componentes, puede terminar en varios estados. La carga inicial elige en cuál.
- **JC** y **RO**: abreviaturas de las personas del proyecto. JC pidió cómo conectar los osciladores y RO mide en las placas.
- **R4**: resistencia de control de cada oscilador. **Rc**: resistencia de acoplamiento; más baja acopla más fuerte.
