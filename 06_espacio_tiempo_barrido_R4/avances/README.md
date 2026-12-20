# Simulaciones y avances

![Espacio-tiempo](../resultados/png/espacio_tiempo_R4.png)

Placa Monte Carlo 1, Rc = 2 MΩ, condensadores en 0 V, método propio. Los datos (recalculados el 20-12-2026 con el método corregido; la figura es la anterior y se ve igual) están en `resultados/npz/espacio_tiempo_R4.npz`.

- 31 y 34 kΩ: el patrón no se repite de un ciclo al siguiente (zona de caos o de períodos largos) y los bordes entre osciladores se corren.
- 37 a 43 kΩ: se alternan una banda intensa y una débil.
- 46 y 50 kΩ: todas las bandas son iguales, una vuelta por ciclo.

**Falta:** repetirlo en ngspice para algunos valores (los `.cir` están en `circuitos/cir/`, sin correr) y con Rc = 50 MΩ.
