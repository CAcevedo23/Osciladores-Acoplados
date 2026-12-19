# Simulaciones y avances

El programa `../../01_programas_python/medir/compara_RO.py` ya lee los CSV del osciloscopio (columnas `Source, CH1, CH2` y una segunda fila con unidades). Se probó con un archivo inventado con ese formato, no con datos reales.

```
python3 compara_RO.py ../../07_datos_RO/resultados/csv/ARCHIVO.CSV --modo xy --R4 43k -o ../../07_datos_RO/resultados/png/ARCHIVO.png
python3 compara_RO.py ARCHIVO.CSV --modo par --N 3 --par 1 2 --variable x --Rc 300k --R4 43k,41k,40k -o par12.png
```

**Qué pedirle a RO con cada archivo:** N y conexión, Rc, R4 de cada oscilador, alimentación (±9 o ±15 V), qué señal va en CH1 y en CH2, y si apagó la fuente entre una medición y otra.

**Lo que ya contó (N = 3, 0 a 1 MΩ):** no oscilan con 0 y 100 kΩ, uno distinto con 200 kΩ y franjas parejas en x desde unos 300 kΩ.
