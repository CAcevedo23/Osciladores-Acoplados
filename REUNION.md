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

**En ngspice:** sin `.ic` puede no oscilar nunca (cae en un segundo equilibrio y satura los opamps). Hay que fijar siempre `.ic`.

![Condiciones iniciales](02_montecarlo_N1_a_N6/resultados/png/condiciones_iniciales/condiciones_iniciales.png)

**Cargados contra descargados:** hasta 5 MΩ da casi lo mismo; con 50 MΩ el arranque decide. Lo que importa es que todos partan parecidos.

**Por qué:** cada oscilador alterna un pico alto y uno bajo. Una diferencia de 20 mV en la carga inicial basta para que dos osciladores queden con los picos al revés.

![Mapa de carga](02_montecarlo_N1_a_N6/resultados/png/estados_iniciales/mapa_carga_N1.png)

→ [Detalle](02_montecarlo_N1_a_N6/avances/patrones_carga_inicial.md)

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

---

## Para conversar

- ¿Qué tolerancia tienen los condensadores de las placas? ¿Se pueden medir y emparejar?
- ¿Cómo se fija la carga inicial antes de medir en el experimental?
- ¿Seguir con N grande o profundizar en N = 1 a 6?
- Siguiente paso propuesto: exponente de Lyapunov a lo largo de R4.
