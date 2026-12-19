# Simulaciones y avances

**Oscilador trabado (19-12-2026).** El circuito tiene un segundo equilibrio en x = 0,49 V, y = −2,31 V, z = 1,13 V. Si un oscilador parte más allá de ese punto, los opamps se saturan (y ≈ −12,7 V con ±15 V) y deja de oscilar. N = 3, R4 = 43/41/40 kΩ, ±15 V, ngspice, 0,3 s:

| Parten trabados | Rc de 10 kΩ a 2 MΩ | Rc de 10 y 50 MΩ |
|---|---|---|
| ninguno | oscilan los 3 | oscilan los 3 |
| uno | oscilan los 3: los otros dos lo destraban | ese queda trabado, los otros 2 oscilan |
| dos | **no oscila ninguno**: arrastran al tercero | quedan trabados esos 2, el otro oscila |
| tres | no oscila ninguno | no oscila ninguno |

- Es una forma de que N = 3 deje de oscilar con Rc bajo, como ve RO. **No explica todo:** no da un borde entre 100 y 300 kΩ ni el oscilador distinto con 200 kΩ.
- **Cómo comprobarlo:** cuando no oscile, medir con voltímetro la salida y de cada oscilador. Cerca de −12,7 V está trabado; cerca de 0 V la causa es otra. Después, apagar y prender la fuente y ver si vuelve.

**Antes:** el barrido de Rc con el acoplador corregido se sincroniza en todo 100 kΩ – 1 MΩ; se pierde entre 24,5 y 24,6 MΩ. Un offset de 3 mV en los opamps no explica la falla.

**Falta:** repetir esta tabla con las condiciones exactas de RO.

Detalle: [barrido de Rc](04_barrido_rc.md), [límite 23–25 MΩ](05_limite_sincronizacion.md).
