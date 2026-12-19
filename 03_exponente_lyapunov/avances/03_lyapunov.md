> Nota: este documento se escribió con la estructura anterior (`simulacion/circuitos/…`, `scripts/…`). Los programas están ahora en `01_programas_python/`, agrupados por función; los circuitos, en `circuitos/cir/` y las figuras, en `resultados/png/` de cada tema.

# Exponente de Lyapunov (`lyapunov.py`)

## Cómo se usa

```bash
pip install -r requirements.txt                       # (desde la carpeta simulacion)
python scripts/lyapunov.py --test                     # validación con el Rössler matemático

cd circuitos/01_un_oscilador
ngspice -b lyap_r35_5k.cir                            # genera lyap_r35_5k.dat (unos 5 s)
python ../../scripts/lyapunov.py lyap_r35_5k.dat               # -> lambda, gráfico .png y .json
python ../../scripts/lyapunov.py lyap_r35_5k.dat --var y       # solo la señal y (como en un experimento)
python ../../scripts/lyapunov.py datos.dat --fit 0.5 10        # ventana de ajuste manual, en períodos

cd ../03_anillos
python ../../scripts/lyapunov.py n6.dat --osc 3       # un oscilador del anillo
python ../../scripts/lyapunov.py n6.dat --osc all     # el sistema acoplado completo (18 dimensiones)
```

En VS Code: abre la carpeta `simulacion` y ejecuta los comandos de arriba en la terminal integrada (`Ctrl+ñ`). Si quieres usar F5, crea la carpeta `.vscode`, copia dentro `launch_vscode.json` con el nombre `launch.json`, elige una configuración en *Run and Debug* y pulsa F5. La configuración "Archivo .dat abierto en el editor" analiza el archivo que tengas activo. Los `.dat` aparecen después de correr el `.cir` correspondiente en ngspice.

Salida: λ en 1/s y **por ciclo** (λ·T, comparable entre circuitos), la ventana de ajuste, R² y el régimen, además de `<datos>_lyapunov.png` (curva de divergencia y espacio de fase) y `_lyapunov.json`.

## Qué hace (método de Rosenstein, 1993)

1. **Espacio de fase.** Usa (x, y, z) del oscilador si están disponibles, o coordenadas de retardo de una sola señal, [s(t), s(t+τ), s(t+2τ)], con τ en el primer mínimo de la información mutua. Esto último es lo que se usa en el laboratorio cuando se mide una sola variable.
2. **Vecinos.** Para 4000 puntos al azar busca su vecino más cercano en el espacio de fase, descartando los que están a menos de un período en el tiempo (ventana de Theiler).
3. **Divergencia.** Sigue la distancia d(k) entre ambos durante 40 períodos y promedia ⟨ln d(k)⟩.
4. **Ajuste.** λ es la pendiente de la zona lineal, desde 0,5 períodos hasta que la curva recorre el 60 % del camino hacia la saturación (el tamaño del atractor). Se puede fijar a mano con `--fit`.
5. **Clasificación.** Si la curva se **estanca muy por debajo de la saturación**, los "vecinos" están en la misma órbita periódica y solo crece el ruido numérico, así que λ = 0. Sin este criterio, una órbita periódica daría un λ positivo falso.

## Validación

| Caso | λ obtenido | Referencia |
|---|---|---|
| Rössler matemático, a = b = 0,2, c = 5,7 | 0,069 por unidad de tiempo | 0,0714 (literatura) |
| Rössler matemático, c = 4 (período 2) | 0 | 0 |
| Circuito ngspice, R4 = 35,5k, con (x, y, z) | **175 ± 3 1/s** (0,159 por ciclo) | **178 1/s** midiendo directamente la separación de 12 pares de trayectorias de ngspice con una perturbación inicial de 10 µV |
| Ídem, solo y con retardos | 180 1/s | (igual que arriba) |
| Circuito, R4 = 43k (período 2) y 37k (período 4) | 0 | 0 |
| Anillos N = 3 y N = 6, R4 = 43k, 50 MΩ (sistema completo) | 0 | No caótico: los deslizamientos de fase de N = 3 son movimiento cuasiperiódico |

Notas:
- Para un λ estable, simula **al menos 1–2 s** (≥ 1000 ciclos) y descarta el transitorio (`--skip`).
- El método de Rosenstein suele subestimar λ en unos pocos por ciento.
- En datos experimentales con ruido, la curva no parte desde tan abajo y la zona lineal es más corta. Revisa el gráfico y, si hace falta, ajusta la ventana con `--fit`.
