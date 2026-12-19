# Simulaciones y avances

R4 = 43 kΩ, Rc = 50 MΩ, 4 s, arranque nº 1:

| N | Conexión | Resultado |
|---|---|---|
| 1 | solo | período 2, 1136,4 Hz |
| 2 | 1⇄2 | se sincroniza |
| 3 | todos con todos | se sincroniza |
| 4 | cuadrado 1⇄2⇄4⇄3⇄1 | se sincroniza |
| 5 | lazo 1→2→4→3→1 y 5⇄1, 5⇄2 | misma frecuencia, desfasados (E/A 0,24) |
| 6 | anillo | misma frecuencia, desfasados (E/A 0,34) |

±9 V y ±15 V dan lo mismo. En N = 5 y 6 el resultado depende del arranque: con los condensadores en 0 V el de 6 sí se sincroniza (ver carpeta 02).

Detalle: [07_topologias.md](07_topologias.md).
