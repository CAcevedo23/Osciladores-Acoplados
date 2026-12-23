# Mediciones con osciloscopio, 3 osciladores

51 registros de tres canales (uno por oscilador) y un espectro, tomados entre julio y diciembre de 2026.

| Archivo | Contenido |
|---|---|
| `julio_2026.zip` | 5 registros y 1 espectro, resistencia de acople alta y baja |
| `barrido_X_9_sep.zip` | Señal x, 220, 300, 470 y 680 kΩ |
| `barrido_X.zip` | Señal x, de 0 Ω a 1 MΩ, y dos pruebas |
| `barrido_Z.zip` | Señal z, de 0 Ω a 1 MΩ, y 26 MΩ |
| `tabla_mediciones.csv` | Fecha, duración, pico a pico de cada canal y lectura de la fuente, por registro |

La resistencia es la que dice el nombre de cada archivo. Los datos están como los guardó el osciloscopio; solo se quitaron las dos líneas con el nombre y el número de serie del equipo. Los datos empiezan después de la línea `Time (s),Channel 1 (V),...`.

## Qué se ve

![Total contra desfasado](png/reales_total_vs_desfasado.png)

Sincronización total, desfasados y uno distinto, en tres registros.

![Cuándo hay caos](png/caos_mediciones.png)

A 470 kΩ los picos no se repiten y forman una curva, igual que en la simulación caótica. Lo mismo ocurre a 300 kΩ el 9 de septiembre.

![Medido contra simulado](png/caos_medido_vs_simulado.png)

Con todo llevado a su pico a pico, la curva de picos medida se aparta 7,3 % de ngspice y 7,2 % del método rápido; los dos simuladores se apartan 0,9 % entre sí.

## La fuente al comparar con la simulación

Los encabezados guardan lo pedido a la fuente (±15 V, límite de 50 mA) y lo que ella leyó. En casi todos los registros la corriente leída está en el límite y el voltaje leído es menor que 15 V. Algunas lecturas del lado positivo no son creíbles (0 V, 430 V y 850 V), así que conviene tomarlas como un aviso y no como el voltaje exacto. Las simulaciones usan una fuente ideal.
