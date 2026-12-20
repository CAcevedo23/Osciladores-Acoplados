# Multiestabilidad: una misma placa, varios estados finales (19-12-2026)

> Cifras del 20-12-2026, con el [método propio corregido](../../05_limite_ngspice_anillos/avances/validacion_metodo_rapido.md#qué-se-le-corrigió-al-método).

**Multiestabilidad** es que un circuito, con los mismos componentes, pueda terminar en más de un estado estable. La carga inicial de los condensadores elige en cuál. El [catálogo de patrones](patrones_carga_inicial.md) lo mostró con componentes ideales; aquí se prueba si sigue pasando en placas con componentes reales.

Cada placa sorteada se partió 100 veces con cargas al azar (±0,3 V en cada condensador) y se contó en cuántos estados distintos termina. Son 15 placas por N y por variante, con R4 = 43 kΩ ajustado para igualar frecuencias. Programa `multiestabilidad.py`, método propio.

![Estados por placa](../resultados/png/multiestabilidad/multiestabilidad.png)

## Qué dio

**Sí: las placas con componentes reales también son multiestables.** Placas con más de un estado final, de 15:

| Rc | Variante | N = 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| 50 MΩ | resistencias | 11 | 15 | 15 | 15 | 15 |
| 50 MΩ | resistencias y opamps | 10 | 14 | 15 | 15 | 14 |
| 20 MΩ | resistencias | 8 | 8 | 15 | 15 | 15 |
| 20 MΩ | resistencias y opamps | 6 | 5 | 14 | 15 | 14 |
| 10 MΩ | resistencias | 0 | 0 | 2 | 8 | 14 |
| 10 MΩ | resistencias y opamps | 0 | 0 | 4 | 11 | 12 |

1. **El número de estados crece rápido con N.** Con 50 MΩ la mediana va de 2 (N = 2) a unos 20 (N = 6).
2. **Acoplar más fuerte los borra**, y en las redes chicas primero: con 10 MΩ, N = 2 y 3 ya tienen un solo estado, y N = 6 todavía tiene 3 o 4 (mediana).
3. **Los opamps casi no cambian cuántos estados hay.** Sí cambian cuánto se separan los osciladores dentro de cada uno.
4. **Los componentes dispares no siempre quitan estados.** Con 50 MΩ suelen quitar. Con 10 MΩ, N = 5 ideal tiene uno solo y las placas sorteadas llegan a 11.
5. **Cada estado es muy repetible:** dentro de un mismo estado, el E/A cambia típicamente menos de 0,0001 entre un arranque y otro. Por eso basta el E/A para saber en cuál cayó.

## N = 5 también tiene una onda

El catálogo la había contado como picos al revés. La fase da una vuelta al lazo 1→2→4→3, siempre en el mismo sentido, y el E/A pasa de 1. Con componentes ideales aparece en cerca de 3 % de los arranques a 50 MΩ y en ninguno a 20 MΩ. En placas con resistencias y opamps aparece en 3, 2,8 y 0,9 % (50, 20 y 10 MΩ).

## Contraste con ngspice

Placa 1 de N = 4, Rc = 20 MΩ, resistencias al 1 %. El método propio encuentra cuatro estados, y **ngspice llega a los cuatro** cambiando solo la carga inicial:

| Estado | E/A ngspice | E/A método propio (antes de corregirlo) |
|---|---|---|
| A | 0,035 | 0,035 |
| B | 0,191 | 0,190 |
| C | 0,196 | 0,197 |
| D | 0,252 | 0,251 |

De 10 arranques, 9 terminan en el mismo estado con los dos métodos. El otro va a C con uno y a A con el otro, igual que pasó con el [anillo de 3](../../05_limite_ngspice_anillos/avances/nube_vs_pc.md): los estados son los mismos, pero el borde entre uno y otro se corre un poco.

## Límites

- **El conteo es un mínimo.** Con 100 arranques faltan los estados raros, sobre todo en N = 6 a 50 MΩ. El caso ideal de la figura usa 400 arranques y encuentra 65; con 100 encontraría unos 41.
- Simular el doble de tiempo no cambió ningún estado en las 6 placas revisadas.
- Dos de las 75 placas con opamps a 50 MΩ no enganchan en frecuencia con ninguna carga (el 0 de la figura).
- El offset de los opamps es un supuesto: sigma de 5 mV.
- No se sortean los condensadores. El método no satura los opamps, así que no ve el estado trabado (carpeta 09).

```
cd 01_programas_python/experimentos
python3 multiestabilidad.py --salida ../../02_montecarlo_N1_a_N6/resultados/csv/multiestabilidad
```
