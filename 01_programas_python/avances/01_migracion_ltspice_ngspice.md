> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Migración LTspice → ngspice · Osciladores de Rössler (Heagy–Carroll–Pecora 1994)

Origen: `roessler_with_coupler2.asc` (3 osciladores acoplados en y). Probado en **ngspice-42**.

## Uso

```bash
cd circuitos/01_un_oscilador
ngspice -b roessler_1osc.cir                        # escribe roessler_1osc.dat (t, x, y, z)
ngspice roessler_1osc.cir                           # interactivo; luego: plot v(y) vs v(x)
python ../../scripts/sweep_r4.py 30 48 0.25         # barrido de R4 (kΩ): inicio fin paso

# convertir otro esquemático de LTspice (desde la carpeta donde quieras el .cir)
python ../../scripts/asc2ngspice.py otro.asc -o otro.cir --include ../models.lib
```

`asc2ngspice.py` también sirve para regenerar el netlist desde el `.asc`, pero solo traduce el circuito: el bloque `.control` hay que agregarlo a mano. Los `.cir` entregados ya lo incluyen.

## Cambios respecto de LTspice

1. **Opamp.** El `ADTL082` de LTspice viene de su biblioteca interna y no está disponible en ngspice. Se usa el macromodelo TL082 de TI (el que sugiere el esquemático: TL082CD). El orden de pines es el mismo (In+, In−, V+, V−, OUT), y `ADTL082` queda definido como alias. El ADTL082 real es algo más rápido (≈5 MHz y 20 V/µs, frente a ≈3 MHz y 13 V/µs del TL082), así que la posición exacta de las bifurcaciones puede correrse un poco respecto de LTspice.
2. **1N4148.** Es el mismo modelo de `standard.dio` de LTspice, sin los campos informativos (`Iave`, `Vpk`, `mfg`, `type`).
3. **`.tran 0 1.0s 0.01s 0.00001s`** pasa a ser `.tran 10u 1 0.01 10u`. En ngspice el paso no puede ser 0.
4. **Nombres.** `R5-osc1` pasa a `R5_osc1`, y los opamps llevan el prefijo `X` (subcircuitos).

## Hallazgos en el esquemático original

**a) El acoplador está en realimentación positiva.** En cada `U_coupler*`, la resistencia de 1k que sale de la salida va a **In+**, junto con y_j y la de tierra. In− solo recibe y_i, sin realimentación. El bloque funciona como comparador: en ngspice los acopladores quedan clavados en −7,48 V y el sumador en +7,48 V durante toda la simulación. Cada oscilador recibe entonces una corriente **constante** de ≈150 nA a través de los 50 MΩ, no un acoplamiento proporcional a y_j − y_i.
La corrección (archivo `_fixed`) lleva esa resistencia a In−, de modo que el restador entrega y_j − y_i. Con eso se verificó `coup = y_j − y_i` con un error menor que 1 mV, y el sumador da −(c1 + c2). El resultado neto es un acoplamiento **difusivo**: dy_i/dt ∝ +Σ(y_j − y_i).
*Sobre la nota "How can we change the sign of the coupling?":* para invertir el signo basta con intercambiar y_i e y_j en las entradas del restador, o eliminar la inversión del sumador.

**b) Nombres cruzados.** El bloque de opamps `Ux_osc2…` produce `x_osc3/y_osc3/z_osc3`, y el bloque `Ux_osc3…` produce `x_osc2…`. No afecta la simulación.

**c) R4 distinto en cada oscilador:** 43k (osc1), 41k (bloque `y_osc2`, R37) y 40k (bloque `y_osc3`, R13). Se mantuvieron tal cual.

**d) Condiciones iniciales.** El `.ic` original fija solo el osc1. Para osc2 y osc3, el punto DC que encuentra ngspice cae en el **equilibrio exterior** (y ≈ −2 V), que es inestable. Desde ahí, la trayectoria puede ir al atractor o escapar a saturación, según cualquier corriente pequeña (en el archivo fiel la salvan los 150 nA del comparador). Por eso el archivo `_fixed` fija `.ic` en los 3 osciladores. **Recomendación para el generador:** fijar siempre `.ic` en todos los osciladores.

## Validación del oscilador individual (TL082)

Ruta de duplicación de período al bajar R4:

| R4 | Régimen |
|---|---|
| ≳ 46k | período 1 |
| ≈ 38,5k – 45,8k | período 2 |
| ≈ 36,6k – 38,4k | período 4 (y P8 muy cerca del borde) |
| ≲ 36,3k | caos, con ventanas periódicas entre ≈32k y 34k |

Con este modelo, **los valores del esquemático (40–43k) dan período 2, no caos.** Esto vale tanto para el oscilador aislado como para el circuito acoplado, así que no lo provoca el acoplador. Si en el experimento se observa caos con R4 ≈ 40–43k, la diferencia probablemente viene de las tolerancias de R y C y del opamp real. Eso es justamente lo que estudian los objetivos 7–11.

Detalles del barrido: 0,4 s por punto, con los primeros 0,15 s descartados y paso máximo de 5 µs. "Distintos" cuenta los máximos que difieren en más de 1 mV.

## Pendiente para cerrar el objetivo 1 (equivalencia LTspice ↔ ngspice)

Exportar desde LTspice (*File → Export data as text*) `V(x_osc1)`, `V(y_osc1)` y `V(z_osc1)` para R4 = 43k y otro valor (por ejemplo 35,5k), y compararlos con ngspice. Como el sistema es caótico, la comparación se hace con período, amplitudes, máximos locales y diagrama de fase, no punto a punto.


## Comparación directa con LTspice (cierra el objetivo 1)

Se leyó tu `roessler_with_coupler2.raw` (LTspice 26, ADTL082) y se comparó con el mismo circuito en ngspice (TL082). Figura: `resultados/validacion/ltspice_vs_ngspice_y_formas_segun_R4.png`.

| Oscilador | R4 | LTspice (ADTL082) | ngspice (TL082) |
|---|---|---|---|
| osc 1 | 43k | período 2, f = 1133,2 Hz | período 2, f = 1140,0 Hz (*) |
| osc 2 | 41k | período 2, f = 1126,0 Hz, x máx 0,272–0,394 V | período 2, f = 1125,7 Hz, x máx 0,272–0,395 V |
| osc 3 | 40k | período 2, f = 1121,7 Hz, x máx 0,264–0,399 V | período 2, f = 1121,5 Hz, x máx 0,264–0,399 V |

(*) El osc 1 difiere un poco porque en ngspice el `.ic` fija también las entradas de los integradores (ver la nota sobre condiciones iniciales); en LTspice solo se fijó x, y, z.

Además, tu corrida de LTspice del esquemático generado `ltspice/01_un_oscilador/01_un_oscilador.asc` (R4 = 43k) dio período 2, con x máx entre 0,299 y 0,373 V y f = 1136,8 Hz. ngspice da 0,298–0,374 V y 1136,6 Hz.

**Conclusión:** LTspice con el ADTL082 y ngspice con el TL082 dan el mismo comportamiento, y en los osciladores 2 y 3 las órbitas coinciden punto a punto. **Tu simulación original nunca fue caótica:** con R4 = 40–43k los tres osciladores están en período 2. La nota del esquemático ("Chaos: R4 = 33 → 48k") no se cumple con ninguno de los dos modelos. El caos aparece por debajo de ~36k.
