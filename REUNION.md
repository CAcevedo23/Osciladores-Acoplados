# Avances para la reunión (21-12-2026)

Resumen corto con las figuras. El detalle está en el [README principal](README.md).

E/A = error medio entre osciladores dividido por la amplitud; bajo 0,05 cuenta como sincronizado. Rc = resistencia de acople (más chica, acople más fuerte).

---

## 1. Monte Carlo de N = 1 a 6

Resistencias al 1 %, R4 ajustado, 200 placas por N.

![Arranques](02_montecarlo_N1_a_N6/resultados/png/carga_inicial/arranques.png)

- Con Rc = 2 MΩ pasan por promedio 74 a 94 % de las placas, pero por **peor par** solo 74, 66, 46, 26 y 26 % (N = 2 a 6). **El promedio engaña.**
- Los pares que se sincronizan bien no arrastran a los demás.

![Pares](02_montecarlo_N1_a_N6/resultados/png/pares/pares_mandan.png)

- Con más osciladores cuesta más: el R de quiebre baja de 46 MΩ (N = 2) a 20 MΩ (N = 6).

![R de quiebre](10_R_quiebre_segun_N/resultados/png/r_quiebre_vs_N.png)

→ [Detalle](02_montecarlo_N1_a_N6/avances/README.md) · [R de quiebre](10_R_quiebre_segun_N/avances/README.md)

---

## 2. Condiciones iniciales

### En ngspice: fijar o no `.ic`

| Forma de partir | Desde dónde parte | Qué pasa |
|---|---|---|
| `.ic` cargado | 0,05 a 0,15 V | oscila de inmediato |
| `.ic` en 0 V | 0 V y un empujón de 1,35 mV, casi igual en todos | llega a 0,2 V en 7 ms |
| sin `.ic`, con `uic` | 0,01 mV | llega a 0,2 V en 13 ms |
| **sin `.ic`** | **x = 0,49 V, y = −2,31 V, z = 1,13 V** | **puede no oscilar nunca** |

Sin `.ic`, ngspice cae en un segundo equilibrio y satura los opamps: con componentes ideales no osciló ninguno, y en 12 placas de N = 6 a 50 MΩ los seis oscilaron solo en 2. **Hay que fijar siempre `.ic`.**

![Condiciones iniciales](02_montecarlo_N1_a_N6/resultados/png/condiciones_iniciales/condiciones_iniciales.png)

### Cargados contra descargados

200 placas por N, las mismas en los tres arranques. Porcentaje que pasa por promedio / por peor par:

| Rc | N | Descargados (0 V) | Cargados nº 1 (0,05 a 0,15 V) | Cargados al azar (±0,3 V) |
|---|---|---|---|---|
| 2 MΩ | 2 | 74 / 74 | 74 / 74 | 74 / 74 |
| 2 MΩ | 3 | 88 / 66 | 88 / 66 | 88 / 66 |
| 2 MΩ | 4 | 90 / 46 | 90 / 46 | 90 / 46 |
| 2 MΩ | 5 | 87 / 26 | 87 / 26 | 87 / 26 |
| 2 MΩ | 6 | 94 / 26 | 94 / 26 | 87 / 24 |
| 10 MΩ | 2 | 50 / 50 | 50 / 50 | 50 / 50 |
| 10 MΩ | 3 | 47 / 24 | 47 / 24 | 47 / 24 |
| 10 MΩ | 4 | 40 / 11 | 40 / 11 | 40 / 11 |
| 10 MΩ | 5 | 24 / 3 | 21 / 3 | 22 / 2 |
| 10 MΩ | 6 | 34 / 1 | 31 / 1 | 28 / 1 |
| 50 MΩ | 2 | 46 / 46 | 46 / 46 | 28 / 28 |
| 50 MΩ | 3 | 34 / 18 | 24 / 12 | 14 / 6 |
| 50 MΩ | 4 | 26 / 6 | 26 / 6 | 5 / 0 |
| 50 MΩ | 5 | 12 / 1 | 0 / 0 | 1 / 0 |
| 50 MΩ | 6 | 15 / 1 | 2 / 0 | 1 / 0 |

- **Hasta 5 MΩ da casi lo mismo** partir cargado o descargado: el acople borra el estado inicial.
- **Con 50 MΩ el arranque decide**, sobre todo en N = 5 y 6.
- **Lo que importa no es tener carga, sino que todos partan parecidos.**

### Por qué: los picos al revés

Cada oscilador alterna un pico alto y uno bajo. En un oscilador solo, el mapa de carga inicial es una espiral con bordes bruscos: 20 mV de diferencia bastan para cambiar de pico.

![Mapa de carga](02_montecarlo_N1_a_N6/resultados/png/estados_iniciales/mapa_carga_N1.png)

¿Cuánto se tienen que parecer las cargas? Dos osciladores sueltos, con cada condensador movido al azar en ±δ alrededor de un mismo punto. Porcentaje de pares con los picos al revés (50 % es azar puro):

| δ | Punto de partida al azar | Alrededor de 0 V |
|---|---|---|
| ±1 mV | 0,8 % | 49 % |
| ±10 mV | 9 % | 50 % |
| ±30 mV | 24 % | 49 % |
| ±100 mV | 47 % | 49 % |
| ±300 mV | 49 % | 50 % |

Partir de 0 V con ruido distinto en cada oscilador es lanzar una moneda: cerca de 0 V la espiral se aprieta.

→ [Tablas completas: cargados y descargados](02_montecarlo_N1_a_N6/avances/README.md#1-condensadores-cargados-o-descargados-19-12-2026) · [Condiciones iniciales en ngspice](02_montecarlo_N1_a_N6/avances/README.md#2-condiciones-iniciales-fijas-o-no-en-ngspice-19-12-2026) · [Patrones según la carga inicial](02_montecarlo_N1_a_N6/avances/patrones_carga_inicial.md) · [Efecto de R4](02_montecarlo_N1_a_N6/avances/README.md#4-efecto-de-r4-sobre-la-carga-inicial-19-12-2026)

---

## 3. Multiestabilidad

La misma placa termina en estados distintos según la carga inicial. Los estados son pocos y siempre los mismos: 2 (N = 2 y 3), 4 (N = 4), 16 más una onda (N = 5), 8 más una onda (N = 6).

![Catálogo de patrones](02_montecarlo_N1_a_N6/resultados/png/estados_iniciales/catalogo_patrones.png)

- Con componentes reales y 50 MΩ, 71 de 75 placas tienen más de un estado.
- Acoplar más fuerte los borra, primero en las redes chicas.
- ngspice llega a los mismos 4 estados de una placa de N = 4.

![Multiestabilidad](02_montecarlo_N1_a_N6/resultados/png/multiestabilidad/multiestabilidad.png)

→ [Detalle](02_montecarlo_N1_a_N6/avances/multiestabilidad.md)

---

## 4. Componentes reales: opamps y condensadores

**Offset de opamps** (5 mV, supuesto): con 2 MΩ el E/A sube de 0,03 a 0,12, aunque todos siguen a la misma frecuencia.

![Opamps](02_montecarlo_N1_a_N6/resultados/png/opamps/opamps_montecarlo.png)

**Condensadores:** al 1 % pesan como las resistencias al 1 %; al 5 % la frecuencia se dispersa 15 Hz, el R de quiebre baja unas 5 veces y ajustar R4 ya no alcanza. Conviene usarlos al 2 % o mejor.

![Condensadores](02_montecarlo_N1_a_N6/resultados/png/condensadores/condensadores.png)

→ [Opamps](02_montecarlo_N1_a_N6/avances/montecarlo_opamps.md) · [Condensadores](02_montecarlo_N1_a_N6/avances/montecarlo_condensadores.md)

---

## 5. Cómo se simuló todo esto

Un programa propio que coincide con ngspice en 49 de 50 anillos (N = 1 a 50): 24 s contra 56 horas de ngspice.

![Nube contra PC](05_limite_ngspice_anillos/resultados/png/nube_vs_pc/nube_vs_pc.png)

→ [Validación](05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md) · [Nube contra PC](05_limite_ngspice_anillos/avances/nube_vs_pc.md)

