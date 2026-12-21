# Simulaciones y avances

**ngspice**
- Parte sin fallar hasta N = 6400 (recompilado). El límite es el tiempo, no la memoria.
- Durante la simulación aparecen fallas de Newton desde N ≈ 300; `.options abstol=1e-10 vntol=1e-5` las elimina.

**Método propio (`rossler_rapido.py`), 19-12-2026**
- Cada oscilador queda en 3 ecuaciones en vez de todos los nodos del circuito. La corriente del diodo tiene solución exacta, así que no hay que iterar. Se integra con Runge-Kutta 4.
- Contraste con ngspice en 200 placas (N = 2, 3, 5 y 6, Rc = 2 MΩ): el E/A de cada par tiene correlación de 0,9998 o más, con diferencia máxima de 0,0014. Pasan las mismas placas, salvo 2 de N = 5 que están en el límite.
- 50 placas de 6 osciladores por 0,3 s tomaban 0,4 s con la primera versión; la corregida tarda cerca del doble. ngspice tarda 11 s en una sola.
- Anillos grandes: 0,1 s de 800 osciladores toma 0,8 s, y de 6400, 3,3 s (Rc = 2 MΩ, arranque al azar). Con ngspice, 8,7 ms de 800 tomaron 8 minutos.
- **Corregido el 20-12-2026:** ahora incluye el ancho de banda de los opamps y la frecuencia coincide con ngspice (antes daba 3,8 Hz más).
- **Diferencia conocida:** no incluye la saturación de los opamps: no sirve para estudiar osciladores trabados (carpeta 09).

**Validación con 350 comparaciones, 20-12-2026**
- Hasta N = 7 coinciden 206 de 210; de N = 8 a 10, 76 de 90; a 50 MΩ con N = 2 a 6, 42 de 50. En varios de los distintos el que fallaba era ngspice, por su paso de 10 µs. [Detalle y figura](validacion_metodo_rapido.md).

**Nube contra PC, 20-12-2026**
- ngspice da lo mismo en el PC y en la nube (N = 1 a 6), y el método propio coincide con ngspice en 49 de 50 anillos. El distinto, N = 3, parte justo en un borde del mapa de carga inicial. [Detalle y figura](nube_vs_pc.md).

Detalle: [límites de ngspice](11_limites_ngspice.md), [anillos de 1 a 50](09_anillos_N1_50.md), [anillo de 800](anillo_N800.md), [análisis espacio-temporal](02_anillos_espacio_temporal.md).
