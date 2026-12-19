# Simulaciones y avances

![Barrido](../resultados/png/barrido_R4.png)

Método propio, Rc = 2 MΩ, 50 placas por punto y el mismo R4 en todos (sin ajustarlo para igualar frecuencias).

- **Un oscilador:** una vuelta sobre 45,3 kΩ, dos vueltas entre 38,4 y 45,3 kΩ, caos por tramos bajo 36,5 kΩ. ngspice había dado los mismos bordes (45,8 y 38,5 kΩ).
- **Red:** desde 37 kΩ, subir R4 casi no cambia cuántas placas se sincronizan. Bajo 35 kΩ varía mucho y en 30 kΩ casi ninguna lo logra.
- **N pesa más que R4:** con 43 kΩ pasan 62, 42, 22, 6 y 4 % de las placas para N = 2 a 6.

Tablas: `bifurcacion_N1.csv` y `sincronia_vs_R4.csv`.
