# Nube contra PC (19-12-2026)

Los mismos anillos (`circuitos/cir/anillos_N1_50`, Rc = 50 MΩ, R4 = 43 kΩ, 4 s de simulación) corridos de tres formas:

| Corrida | Computador | N |
|---|---|---|
| ngspice con KLU | PC (Ryzen 9 5900HX, Ubuntu) | 1 a 30 |
| ngspice con KLU | nube (2 núcleos Xeon de 2,1 GHz) | 1 a 6 |
| método propio, `rossler_rapido.py` | nube | 1 a 50 |

![Nube contra PC](../resultados/png/nube_vs_pc/nube_vs_pc.png)

## Qué dio

- **El computador no cambia el resultado.** ngspice da lo mismo en el PC y en la nube: de N = 1 a 6 el E/A difiere en 0,0003 o menos.
- **El método propio da lo mismo que ngspice en 29 de los 30 anillos.** La mayor diferencia de E/A es 0,0054. De N = 20 a 30 el método propio da siempre un poco más (0,003 a 0,005).
- **N = 3 es el distinto:** en ngspice los tres quedan juntos (E/A = 0), en el PC y en la nube; con el método propio, uno queda con los picos al revés (E/A = 0,24). No es un error de cálculo: ese arranque está justo en un borde del [mapa de carga inicial](../../02_montecarlo_N1_a_N6/avances/patrones_carga_inicial.md). Moviendo las cargas solo ±0,5 mV, el método propio pasa a "todos juntos" en 33 % de los casos. En un borde así, cualquier diferencia mínima entre métodos decide el final.
- **Lo que ahorra tiempo es el método, no la máquina.** Sumando los tiempos de N = 1 a 30, ngspice ocupó 46 700 s (13 horas) en el PC y el método propio 4 s en la nube. Como corrían varios a la vez, en el reloj fueron unas 3 horas y media.

## Cómo leer los tiempos

No sirven para decir qué computador es más rápido. En el PC corrieron 10 anillos a la vez (N = 1 a 10) y después de a 4 (N = 11 a 30), y cada uno se demora más cuando comparte la máquina. En la nube corrieron de a uno. Por eso la nube aparece algo más rápida de N = 1 a 6, y por eso baja el tiempo entre N = 10 y 11. N = 4 tardó 422 s en el PC, más que N = 10; en la nube no pasó (90 s) y no se buscó la causa.

**Correr de a 4 puede no convenir.** N = 21 y 22 quedaron al final, corriendo de a 2, y tardaron 719 y 926 s. N = 23, de a 4, tardó 3265 s: más del triple. Es una sola observación y el PC pudo estar ocupado en otra cosa, pero vale la pena probar una tanda con 2 núcleos.

## Qué falta

- N = 31 a 50 en ngspice en el PC. El método propio ya los tiene calculados.

## Cómo repetirlo

```
cd 05_limite_ngspice_anillos/circuitos/cir/anillos_N1_50
bash corre_anillos.sh 31 50 4
python3 ../../../../01_programas_python/medir/compara_anillos.py --todos
```

`compara_anillos.py` deja `comparacion_anillos.csv`, y `nube_vs_pc.py` hace la figura con las dos tablas de `resultados/csv/nube_vs_pc/`.
