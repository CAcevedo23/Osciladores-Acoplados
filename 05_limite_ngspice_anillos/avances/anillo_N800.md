> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Anillo de 800 osciladores

Rc = 2 MΩ, resistencias al 1 % (mc_seed 1), R4 ajustado, arranque al azar (seed 1), ±9 V. Simulado 8,7 ms de 20: la corrida se cortó por un reinicio de la máquina, no por un error de ngspice.

- Los 800 oscilan: 1134 a 1144 Hz, amplitud de x de 0,615 a 0,728 V.
- E/A medio por par: mediana 0,059, peor 0,191 (par 501-502). 318 pares bajo 0,05; 100 sobre 0,1 (marcados en la figura).
- Aparecen zonas que alternan el pico alto y el bajo al revés (456 y 344 osciladores).
- En 82 osciladores R4 quedó en el tope (39k o 45k) y no alcanza a igualar la frecuencia; los pares que los incluyen tienen más error (mediana 0,078 contra 0,056).

## Problemas de ngspice
1. El punto de operación inicial es muy lento (N = 400: 4,5 min; N = 800: 49 min), pero sí converge, en 29 iteraciones. Solución: `.tran ... uic`.
2. El paso se redujo mucho cerca de 3,5, 7,0-7,5 y 8,25 ms por falta de convergencia del método de Newton (117 intentos fallidos); siguió solo. Remedio probado con N = 300: `.options abstol=1e-10 vntol=1e-5`.
3. Una primera corrida, con el método normal, llegó a 15 ms casi detenida y no había guardado datos. Usar `-r` para guardar mientras avanza.

Correr: `ngspice -b -r salida.raw anillo_N800.cir` (alrededor de 1 h para 9 ms).
