# Nube contra PC (20-12-2026)

Los mismos anillos (`circuitos/cir/anillos_N1_50`, Rc = 50 MΩ, R4 = 43 kΩ, 4 s de simulación) corridos de tres formas:

| Corrida | Computador | N |
|---|---|---|
| ngspice con KLU | PC (Ryzen 9 5900HX, Ubuntu) | 1 a 50 |
| ngspice con KLU | nube (2 núcleos Xeon de 2,1 GHz) | 1 a 6 |
| método propio, `rossler_rapido.py` | nube | 1 a 50 |

![Nube contra PC](../resultados/png/nube_vs_pc/nube_vs_pc.png)

## Qué dio

- **El computador no cambia el resultado.** ngspice da lo mismo en el PC y en la nube: de N = 1 a 6 el E/A difiere en 0,0003 o menos.
- **El método propio da lo mismo que ngspice en 49 de los 50 anillos.** La mayor diferencia de E/A es 0,010 (N = 43 y 50). De N = 41 a 50 el E/A va de 0,53 a 0,59: enganchados en frecuencia (diferencia de 0,2 Hz o menos) pero no sincronizados, con la fase recorriendo unos 410 a 590° a lo largo del anillo. Es la versión corregida del método ([validación](validacion_metodo_rapido.md)).
- **N = 3 es el distinto:** en ngspice los tres quedan juntos (E/A = 0), en el PC y en la nube; con el método propio, uno queda con los picos al revés (E/A = 0,24). ngspice con paso de 1 y 2 µs da lo mismo, así que aquí el que se desvía es el método propio: ese arranque está justo en un borde del [mapa de carga inicial](../../02_montecarlo_N1_a_N6/avances/patrones_carga_inicial.md). Moviendo las cargas solo ±0,5 mV, el método propio (versión anterior) pasaba a "todos juntos" en 33 % de los casos. En un borde así, cualquier diferencia mínima entre métodos decide el final.
- **Lo que ahorra tiempo es el método, no la máquina.** Sumando los tiempos de N = 1 a 50, ngspice ocupó 200 674 s (56 horas) en el PC y el método propio 24 s en la nube. Como corrían varios a la vez, en el reloj fue bastante menos.

## Cómo leer los tiempos

No sirven para decir qué computador es más rápido. En el PC corrieron 10 anillos a la vez (N = 1 a 10) y después de a 4 (N = 11 a 50), y cada uno se demora más cuando comparte la máquina. En la nube corrieron de a uno. Por eso la nube aparece algo más rápida de N = 1 a 6, y por eso baja el tiempo entre N = 10 y 11. N = 4 tardó 422 s en el PC, más que N = 10; en la nube no pasó (90 s) y no se buscó la causa.

**Correr de a 4 puede no convenir.** N = 21 y 22 quedaron al final, corriendo de a 2, y tardaron 719 y 926 s. N = 23, de a 4, tardó 3265 s: más del triple. En la tanda siguiente no se repitió tan claro: N = 31 y 32, los últimos, tardaron 5029 y 5302 s, contra 6300 a 7400 s de los demás (y 15 173 s N = 36, sin explicación). El PC pudo estar ocupado en otra cosa. En la última tanda se repitió: N = 41 y 42, los últimos, de a 2, tardaron 3154 y 3356 s, contra 8400 a 10 200 s de N = 43 a 50.

## Cómo repetirlo

```
cd 05_limite_ngspice_anillos/circuitos/cir/anillos_N1_50
bash corre_anillos.sh 41 50 4
python3 ../../../../01_programas_python/medir/compara_anillos.py --todos
```

`compara_anillos.py` deja `comparacion_anillos.csv`, y `nube_vs_pc.py` hace la figura con las dos tablas de `resultados/csv/nube_vs_pc/`.
