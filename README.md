# Osciladores de Rössler acoplados

Simulación del circuito de Heagy, Carroll y Pecora (1994) con 1 a 6 osciladores y en anillos grandes, en ngspice y con un programa propio.

> Este repositorio es la parte de **simulación** del proyecto: todo lo que sigue sale de simulaciones. La parte experimental la lleva RO, con hasta 6 osciladores en las placas actuales. El significado de E/A, Rc, R4 y otras palabras está en el [glosario](#palabras-que-se-repiten--glosario).

## Lo más importante

**1. El mismo circuito puede terminar en varios estados, y la carga inicial de los condensadores elige en cuál (multiestabilidad).**
Pasa también con componentes reales: con Rc = 50 MΩ, 68 de 75 placas sorteadas tienen más de un estado final. Con más osciladores hay más estados; con un acoplamiento más fuerte, menos.
→ [Multiestabilidad](02_montecarlo_N1_a_N6/avances/multiestabilidad.md) · [Catálogo de patrones de N = 1 a 6](02_montecarlo_N1_a_N6/avances/patrones_carga_inicial.md)

![Patrones finales de 2 a 6 osciladores](02_montecarlo_N1_a_N6/resultados/png/estados_iniciales/catalogo_patrones.png)

*Cada dibujo es un estado final posible. Azul y naranja van a la misma frecuencia, pero hacen el pico alto en turnos distintos.*

**2. Con más osciladores cuesta más mantenerlos juntos.**
El Rc donde se pierde la frecuencia común baja de 46 MΩ (N = 2) a 20 MΩ (N = 6) y 11 MΩ (anillo de 20). N = 5 es más frágil que N = 6 porque su lazo va en un solo sentido.
→ [R de quiebre según N](10_R_quiebre_segun_N/avances/README.md)

![R de quiebre según N](10_R_quiebre_segun_N/resultados/png/r_quiebre_vs_N.png)

**3. El offset de los opamps separa a los osciladores más que las resistencias al 1 %.**
Con Rc = 2 MΩ el error E/A sube de 0,03 a 0,12, aunque todos siguen a la misma frecuencia. Cerca de la mitad es solo un corrimiento del nivel medio. Supone offsets de 5 mV; con 1 mV o menos el efecto es chico.
→ [Monte Carlo de opamps](02_montecarlo_N1_a_N6/avances/montecarlo_opamps.md)

**4. Con condensadores al 5 % la frecuencia común se pierde mucho antes que con resistencias u opamps.**
Al 1 % equivalen a las resistencias al 1 %. Al 5 % la frecuencia se dispersa 3,6 veces más, el R de quiebre baja unas 5 veces (N = 6: de 28 a 6 MΩ) y ajustar R4 ya no alcanza a igualar frecuencias; hasta 2 % sí alcanza.
→ [Monte Carlo de condensadores](02_montecarlo_N1_a_N6/avances/montecarlo_condensadores.md)

**5. Los pares que se sincronizan bien no arrastran a los demás.**
Son pares con componentes parecidos. El promedio esconde a los que fallan, así que hay que mirar el peor par.
→ [Pares sincronizados](02_montecarlo_N1_a_N6/avances/README.md#3-los-pares-sincronizados-dictan-el-comportamiento-19-12-2026)

**6. R4 decide qué hace cada oscilador, y también cuánto importa la carga inicial.**
Sobre unos 45 kΩ todos los picos son iguales; entre 38 y 45 kΩ se alternan uno alto y uno bajo; bajo 36,5 kΩ aparece caos por tramos. Desde 46 kΩ la carga inicial deja de importar para N = 2 a 5.
→ [Barrido de R4](08_barrido_R4/avances/README.md) · [R4 y carga inicial](02_montecarlo_N1_a_N6/avances/README.md#4-efecto-de-r4-sobre-la-carga-inicial-19-12-2026) · [Espacio-tiempo](06_espacio_tiempo_barrido_R4/avances/README.md) · [Exponente de Lyapunov](03_exponente_lyapunov/avances/README.md)

**7. Un oscilador puede quedar trabado, y dos trabados detienen al tercero.**
Si parte con demasiada carga, sus opamps se saturan y deja de oscilar. Con tres osciladores y Rc de hasta 2 MΩ, dos trabados bastan para que no oscile ninguno.
→ [Osciladores trabados y barrido de Rc](09_replicar_resultados_RO/avances/README.md)

**8. Hay un programa propio miles de veces más rápido que ngspice, con casi los mismos resultados.**
En 350 circuitos al azar coincide con ngspice en 206 de 210 hasta N = 7, en 76 de 90 de N = 8 a 10, y en 42 de 50 con Rc = 50 MΩ. En los anillos de 1 a 50 osciladores coincide en 49 de 50, con 24 s de cálculo contra 56 horas de ngspice. En varios de los distintos el que fallaba era ngspice, por su paso de tiempo. No sirve para osciladores trabados, porque no satura los opamps.
→ [Validación con 350 comparaciones](05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md) · [Nube contra PC](05_limite_ngspice_anillos/avances/nube_vs_pc.md) · [Límites de ngspice](05_limite_ngspice_anillos/avances/README.md)

## Qué falta

- ~~Calcular el exponente de Lyapunov a lo largo del barrido de R4.~~ Listo: [cuándo hay caos](03_exponente_lyapunov/avances/04_cuando_hay_caos.md).

## Carpetas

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
| [08_barrido_R4](08_barrido_R4) | Qué hacen 1 a 6 osciladores al subir R4 |
| [09_replicar_resultados_RO](09_replicar_resultados_RO) | Simulaciones de 3 osciladores para entender lo que observó RO: barrido de Rc y osciladores trabados |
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
