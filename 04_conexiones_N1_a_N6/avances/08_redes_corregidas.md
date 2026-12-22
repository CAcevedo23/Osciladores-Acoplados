# Redes corregidas de 5 y 6 osciladores, y total contra desfasado (21-12-2026)

![Conexiones](../resultados/png/total_vs_desfasado/conexiones_corregidas.png)

| Red | Conexiones | Circuitos (9V y 15V) |
|---|---|---|
| N = 5 | lazo 1→2→4→3→1, 5⇄1, 5⇄2 y, nuevas, **5→3 y 5→4** | `t5_corregida` |
| N = 6, un sentido | cada oscilador i envía a i+1 y a i−2 | `t6_un_sentido` |
| N = 6, ambos sentidos | las mismas doce parejas, en ambos sentidos | `t6_ambos_sentidos` |

Las conexiones están en `01_programas_python/generar/redes.py`. En "ambos sentidos" cada oscilador necesita cuatro restadores en vez de dos.

## Total contra desfasado

Resistencias ideales, R4 = 43 kΩ, Rc = 50 MΩ. Entre una columna y otra solo cambia la carga inicial de los condensadores.

![Resumen](../resultados/png/total_vs_desfasado/resumen_total_vs_desfasado.png)

- **Total:** todas las señales son la misma curva, y una contra otra dan una recta.
- **Desfasados:** misma frecuencia, pero unos hacen el pico alto cuando otros hacen el bajo, y además se adelantan o atrasan algunos grados. Una contra otra dan lazos.

Detalle: [N = 5](../resultados/png/total_vs_desfasado/total_vs_desfasado_5.png) · [N = 6, un sentido](../resultados/png/total_vs_desfasado/total_vs_desfasado_6u.png) · [N = 6, ambos sentidos](../resultados/png/total_vs_desfasado/total_vs_desfasado_6b.png)

Arranques al azar (±0,3 V) que terminan en sincronización total, método rápido:

| Red | 50 MΩ (400 arranques) | 20 MΩ (200) | 10 MΩ (200) |
|---|---|---|---|
| N = 5 corregida | 8 % | 100 % | 100 % |
| N = 6, un sentido | 6 % | 90 % | 100 % |
| N = 6, ambos sentidos | 50 % | 100 % | 100 % |

En las redes corregidas no apareció la onda que da la vuelta al anillo de 6.

## Correrlo en ngspice

```
cd 04_conexiones_N1_a_N6/circuitos/cir/total_vs_desfasado
ls *.cir | xargs -P 4 -I{} ngspice -b {}
cd ../../../../01_programas_python/experimentos
python3 total_vs_desfasado.py compara --dat ../../04_conexiones_N1_a_N6/circuitos/cir/total_vs_desfasado
python3 total_vs_desfasado.py figuras --dat ../../04_conexiones_N1_a_N6/circuitos/cir/total_vs_desfasado --salida figuras_ngspice
```

`compara` pone ngspice al lado del método rápido; `figuras --dat` hace las mismas figuras con los datos de ngspice. Los arranques se eligieron lejos de los bordes: mover cada carga ±5 mV no cambia el final.

**Pendiente:** estas redes todavía no se han corrido en ngspice. Los Monte Carlo, el R de quiebre y la multiestabilidad de N = 5 y N = 6 siguen hechos con las redes anteriores.
