#!/usr/bin/env python3
"""
ring2asc.py - Genera esquemáticos de LTspice (.asc) para N osciladores de Rössler acoplados,
con el MISMO circuito que gen_ring.py (para ngspice), para poder verlos y revisarlos.

La celda de cada oscilador es el dibujo del oscilador 1 de roessler_with_coupler2.asc
(el esquemático original), replicado N veces. Las conexiones entre osciladores se hacen
con etiquetas (y1, y2, ...), igual que en el original.

Diferencias con el original:
  - Acoplador corregido (por defecto): la resistencia de realimentación del restador
    (R3_coupler) va de la salida a In- (dibujada sobre el opamp). En el original iba a In+.
    Con --coupler original se deja como estaba.
  - Las entradas inversoras de los integradores llevan etiqueta (nx_i, ny_i, nz_i),
    porque el .ic las fija en 0 V (igual que en los netlists de ngspice).
  - Con N=1 no hay acopladores; con N=2 cada oscilador tiene un solo vecino.

Opamp: --opamp ADTL082 (por defecto) usa el modelo interno de LTspice, como el original.
       --opamp TL082 usa el mismo macromodelo que ngspice (requiere models_ltspice.lib
       en la misma carpeta que el .asc); sirve para comparar LTspice y ngspice 1 a 1.

Ejemplos:
  python ring2asc.py -N 3 --R4 43k,41k,40k --Rc 50Meg -o n3.asc
  python ring2asc.py -N 6 --R4 43k -o n6.asc
  python ring2asc.py -N 3 --R4 43k,41k,40k --step "100k 200k 1Meg 25Meg" -o barrido.asc
"""
import argparse
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from gen_ring import neighbors, fmt_list   # misma topología y mismos valores que ngspice

TEMPLATE = """WIRE 784 -400 176 -400
WIRE 656 -352 640 -352
WIRE 784 -352 784 -400
WIRE 784 -352 720 -352
WIRE 544 -256 512 -256
WIRE 640 -256 640 -352
WIRE 640 -256 624 -256
WIRE 656 -256 640 -256
WIRE 784 -256 784 -352
WIRE 784 -256 736 -256
WIRE 544 -160 528 -160
WIRE 640 -160 640 -256
WIRE 640 -160 624 -160
WIRE 688 -160 640 -160
WIRE 784 -144 784 -256
WIRE 784 -144 752 -144
WIRE 688 -128 640 -128
WIRE 640 -112 640 -128
WIRE 528 -64 528 -160
WIRE 832 -64 528 -64
WIRE 208 -48 -496 -48
WIRE 512 -48 512 -256
WIRE 512 -48 208 -48
WIRE 784 -48 512 -48
WIRE 672 16 656 16
WIRE 784 16 784 -48
WIRE 784 16 752 16
WIRE 0 32 -48 32
WIRE 112 32 80 32
WIRE 560 32 112 32
WIRE 656 32 656 16
WIRE 656 32 640 32
WIRE -496 112 -496 -48
WIRE -400 112 -496 112
WIRE -272 112 -320 112
WIRE 208 112 208 -48
WIRE 224 112 208 112
WIRE 400 112 304 112
WIRE 416 112 400 112
WIRE 512 112 496 112
WIRE 656 112 656 32
WIRE 688 112 656 112
WIRE 784 112 784 16
WIRE 784 112 752 112
WIRE -176 128 -208 128
WIRE -144 128 -176 128
WIRE -48 128 -48 32
WIRE -48 128 -64 128
WIRE 16 128 -48 128
WIRE -272 144 -304 144
WIRE 112 144 112 32
WIRE 112 144 80 144
WIRE 16 160 -16 160
WIRE -16 176 -16 160
WIRE 176 208 176 -400
WIRE 304 208 176 208
WIRE 400 208 400 112
WIRE 400 208 384 208
WIRE 416 208 400 208
WIRE 512 208 512 112
WIRE 560 208 512 208
WIRE 656 208 656 112
WIRE 656 208 640 208
WIRE 688 208 656 208
WIRE 512 224 512 208
WIRE 512 224 480 224
WIRE 784 224 784 112
WIRE 784 224 752 224
WIRE -400 240 -432 240
WIRE -304 240 -304 144
WIRE -304 240 -320 240
WIRE -272 240 -304 240
WIRE -176 240 -176 128
WIRE -176 240 -192 240
WIRE 416 240 384 240
WIRE 688 240 656 240
WIRE 384 256 384 240
WIRE 656 256 656 240
WIRE -400 320 -432 320
WIRE -304 320 -304 240
WIRE -304 320 -320 320
WIRE -432 336 -432 320
WIRE 672 352 656 352
WIRE 784 352 736 352
WIRE -496 432 -496 112
WIRE -400 432 -496 432
WIRE -272 432 -320 432
WIRE -176 448 -208 448
WIRE -144 448 -176 448
WIRE -48 448 -48 128
WIRE -48 448 -64 448
WIRE 400 448 384 448
WIRE 512 448 480 448
WIRE 656 448 656 352
WIRE 672 448 656 448
WIRE 784 448 784 352
WIRE 784 448 752 448
WIRE 832 448 832 -64
WIRE 832 448 784 448
WIRE -272 464 -304 464
WIRE 176 464 176 208
WIRE 288 544 176 544
WIRE 384 544 384 448
WIRE 384 544 352 544
WIRE 416 544 384 544
WIRE 512 544 512 448
WIRE 560 544 512 544
WIRE 656 544 656 448
WIRE 656 544 640 544
WIRE 688 544 656 544
WIRE -400 560 -432 560
WIRE -304 560 -304 464
WIRE -304 560 -320 560
WIRE -272 560 -304 560
WIRE -176 560 -176 448
WIRE -176 560 -192 560
WIRE 512 560 512 544
WIRE 512 560 480 560
WIRE 784 560 784 448
WIRE 784 560 752 560
WIRE 416 576 384 576
WIRE 688 576 656 576
WIRE 384 592 384 576
WIRE 656 592 656 576
WIRE -400 640 -432 640
WIRE -304 640 -304 560
WIRE -304 640 -320 640
WIRE -432 656 -432 640
WIRE 176 656 176 624
FLAG 384 256 0
FLAG 384 592 0
FLAG 656 592 0
FLAG 656 256 0
FLAG 176 656 0
FLAG 448 192 V+
FLAG 720 -176 V+
FLAG 720 192 V+
FLAG 448 528 V+
FLAG 720 528 V+
FLAG 448 256 V-
FLAG 720 256 V-
FLAG 720 -112 V-
FLAG 720 592 V-
FLAG 448 592 V-
FLAG 640 -112 0
FLAG 784 -144 {x}
IOPIN 784 -144 Out
FLAG 784 224 {y}
IOPIN 784 224 Out
FLAG 784 560 {z}
IOPIN 784 560 Out
FLAG -16 176 0
FLAG 48 112 V+
FLAG 48 176 V-
FLAG -240 96 V+
FLAG -240 160 V-
FLAG -432 336 0
FLAG -432 240 {nb1}
IOPIN -432 240 In
FLAG -240 416 V+
FLAG -240 480 V-
FLAG -432 656 0
FLAG -432 560 {nb2}
IOPIN -432 560 In
SYMBOL res 640 -272 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R1{s}
SYMATTR Value 200k
SYMBOL res 640 -176 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R2{s}
SYMATTR Value 100k
SYMBOL res 752 -272 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R3{s}
SYMATTR Value 2000k
SYMBOL res 400 192 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R5{s}
SYMATTR Value 10k
SYMBOL res 512 96 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R6{s}
SYMATTR Value 10k
SYMBOL res 656 192 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R7{s}
SYMATTR Value 100k
SYMBOL res 160 448 R0
SYMATTR InstName R8{s}
SYMATTR Value 10k
SYMBOL res 160 528 R0
SYMATTR InstName R9{s}
SYMATTR Value 68k
SYMBOL res 496 432 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R10{s}
SYMATTR Value 150k
SYMBOL res 656 528 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R11{s}
SYMATTR Value 100k
SYMBOL res 768 432 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R12{s}
SYMATTR Value 100k
SYMBOL cap 720 -368 R90
WINDOW 0 0 32 VBottom 2
WINDOW 3 32 32 VTop 2
SYMATTR InstName C1{s}
SYMATTR Value 1n
SYMBOL cap 752 96 R90
WINDOW 0 0 32 VBottom 2
WINDOW 3 32 32 VTop 2
SYMATTR InstName C2{s}
SYMATTR Value 1n
SYMBOL cap 736 336 R90
WINDOW 0 0 32 VBottom 2
WINDOW 3 32 32 VTop 2
SYMATTR InstName C3{s}
SYMATTR Value 1n
SYMBOL diode 288 560 R270
WINDOW 0 32 32 VTop 2
WINDOW 3 0 32 VBottom 2
SYMATTR InstName D1{s}
SYMATTR Value 1N4148
SYMBOL res 768 0 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R13{s}
SYMATTR Value 5000k
SYMBOL res 208 128 R270
WINDOW 0 32 56 VTop 2
WINDOW 3 0 56 VBottom 2
SYMATTR InstName R4{s}
SYMATTR Value 43k
SYMBOL res 656 16 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R_coupling{s}
SYMATTR Value 50000k
SYMBOL res -48 112 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R2_coupler1{s}
SYMATTR Value 1k
SYMBOL res 96 16 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R1_sum{s}
SYMATTR Value 1k
SYMBOL res -304 96 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R1_coupler1{s}
SYMATTR Value 1k
SYMBOL res -176 224 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R3_coupler1{s}
SYMATTR Value 1k
SYMBOL res -304 224 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R4_coupler1{s}
SYMATTR Value 1k
SYMBOL res -304 304 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R5_coupler1{s}
SYMATTR Value 1k
SYMBOL res -48 432 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R2_coupler2{s}
SYMATTR Value 1k
SYMBOL res -304 416 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R1_coupler2{s}
SYMATTR Value 1k
SYMBOL res -176 544 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R3_coupler2{s}
SYMATTR Value 1k
SYMBOL res -304 544 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R4_coupler2{s}
SYMATTR Value 1k
SYMBOL res -304 624 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R5_coupler2{s}
SYMATTR Value 1k
SYMBOL OpAmps\\ADTL082 720 -208 R0
SYMATTR InstName Ux{s}
SYMBOL OpAmps\\ADTL082 720 160 R0
SYMATTR InstName Uy{s}
SYMBOL OpAmps\\ADTL082 720 496 R0
SYMATTR InstName Uz{s}
SYMBOL OpAmps\\ADTL082 448 496 R0
SYMATTR InstName U4{s}
SYMBOL OpAmps\\ADTL082 48 80 R0
SYMATTR InstName U_sum{s}
SYMBOL OpAmps\\ADTL082 -240 64 R0
SYMATTR InstName U_coupler1{s}
SYMBOL OpAmps\\ADTL082 -240 384 R0
SYMATTR InstName U_coupler2{s}
SYMBOL OpAmps\\ADTL082 448 160 R0
SYMATTR InstName U8{s}"""

DX, DY = 1650, 1300            # separación entre celdas en el esquemático

# Corrección del restador (coordenadas de la plantilla): se quita R3_coupler (realimentación
# a In+) y se redibuja entre la salida y In-, sobre el opamp.
FIX_REMOVE_WIRES = {
    1: ["WIRE -272 240 -304 240", "WIRE -176 240 -176 128", "WIRE -176 240 -192 240"],
    2: ["WIRE -272 560 -304 560", "WIRE -176 560 -176 448", "WIRE -176 560 -192 560"],
}
FIX_ADD = {
    1: ("SYMBOL res -176 32 R90", ["WIRE -272 48 -272 112", "WIRE -192 48 -176 48", "WIRE -176 48 -176 128"]),
    2: ("SYMBOL res -176 352 R90", ["WIRE -272 368 -272 432", "WIRE -192 368 -176 368", "WIRE -176 368 -176 448"]),
}
COUPLER_PARTS = {1: ["U_coupler1", "R1_coupler1", "R2_coupler1", "R3_coupler1", "R4_coupler1", "R5_coupler1"],
                 2: ["U_coupler2", "R1_coupler2", "R2_coupler2", "R3_coupler2", "R4_coupler2", "R5_coupler2"]}
DY_RESTADOR = 320              # alto de un restador: el 3 y el 4 son copias del 2, mas abajo
SUM_PARTS = ["U_sum", "R1_sum", "R_coupling"]
PINS = {"res": [(16, 16), (16, 96)], "cap": [(16, 0), (16, 64)], "diode": [(16, 0), (16, 64)],
        "voltage": [(0, 16), (0, 96)], "opamp": [(-32, 80), (-32, 48), (0, 32), (0, 96), (32, 64)]}


def rot(x, y, r):
    if r.startswith("M"):
        x = -x
    for _ in range(int(r[1:]) // 90):
        x, y = -y, x
    return x, y


def parse_blocks(text):
    blocks, cur = [], None
    for l in text.splitlines():
        k = l.split()[0]
        if k == "SYMBOL":
            cur = [l]; blocks.append(cur)
        elif k in ("WINDOW", "SYMATTR") and cur is not None:
            cur.append(l)
        else:
            cur = None; blocks.append([l])
    return blocks


def inst(b):
    for l in b:
        if l.startswith("SYMATTR InstName"):
            return l.split(None, 2)[2]
    return None


def kind(b):
    t = b[0].split()[1].lower()
    return "opamp" if "adtl082" in t or "opamp" in t else t


def pins(b):
    t = b[0].split(); x, y, r = int(t[2]), int(t[3]), t[4]
    return [(x + rot(px, py, r)[0], y + rot(px, py, r)[1]) for px, py in PINS[kind(b)]]


def prune(blocks):
    """Quita cables y etiquetas que quedaron colgando tras eliminar componentes."""
    while True:
        pts = {}
        for b in blocks:
            if b[0].startswith("SYMBOL"):
                for p in pins(b):
                    pts[p] = pts.get(p, 0) + 2
        wires = [b for b in blocks if b[0].startswith("WIRE")]
        for w in wires:
            x1, y1, x2, y2 = map(int, w[0].split()[1:5])
            for p in [(x1, y1), (x2, y2)]:
                pts[p] = pts.get(p, 0) + 1
        def on_wire(p, me):
            for w in wires:
                if w is me: continue
                x1, y1, x2, y2 = map(int, w[0].split()[1:5])
                if (x2 - x1) * (p[1] - y1) == (y2 - y1) * (p[0] - x1) and min(x1, x2) <= p[0] <= max(x1, x2) and min(y1, y2) <= p[1] <= max(y1, y2):
                    return True
            return False
        flags = {}
        for b in blocks:
            if b[0].startswith("FLAG"):
                t = b[0].split(); flags[(int(t[1]), int(t[2]))] = 1
        new, changed = [], False
        for b in blocks:
            t = b[0].split()
            if t[0] == "WIRE":
                ends = [(int(t[1]), int(t[2])), (int(t[3]), int(t[4]))]
                dangling = any(pts.get(p, 0) <= 1 and p not in flags and not on_wire(p, b) for p in ends)
                if dangling:
                    changed = True; continue
            if t[0] in ("FLAG", "IOPIN"):
                p = (int(t[1]), int(t[2]))
                if pts.get(p, 0) == 0 and not on_wire(p, None):
                    changed = True; continue
            new.append(b)
        blocks = new
        if not changed:
            return blocks


def cell(i, nb, R4, Rc, coupler, opamp):
    s = TEMPLATE.replace("{s}", f"_osc{i}").replace("{x}", f"x{i}").replace("{y}", f"y{i}").replace("{z}", f"z{i}")
    s = s.replace("{nb1}", f"y{nb[0]}" if len(nb) > 0 else "NB1").replace("{nb2}", f"y{nb[1]}" if len(nb) > 1 else "NB2")
    blocks = parse_blocks(s)
    drop = set()
    if len(nb) < 2:
        drop |= {p + f"_osc{i}" for p in COUPLER_PARTS[2]}
    if len(nb) < 1:
        drop |= {p + f"_osc{i}" for p in COUPLER_PARTS[1] + SUM_PARTS}
    if coupler == "fixed":
        for k in (1, 2):
            if f"U_coupler{k}_osc{i}" in drop:
                continue
            rm = set(FIX_REMOVE_WIRES[k])
            blocks = [b for b in blocks if b[0] not in rm and inst(b) != f"R3_coupler{k}_osc{i}"]
            sym, ws = FIX_ADD[k]
            blocks.append([sym, "WINDOW 0 0 56 VBottom 2", "WINDOW 3 32 56 VTop 2",
                           f"SYMATTR InstName R3_coupler{k}_osc{i}", "SYMATTR Value 1k"])
            blocks += [[w] for w in ws]
    blocks = [b for b in blocks if inst(b) not in drop]
    if len(nb) > 2:
        blocks += restadores_extra(blocks, nb, i)
    blocks = prune(blocks)
    # valores y modelo
    out = []
    for b in blocks:
        n = inst(b)
        if n == f"R4_osc{i}":
            b = [l if not l.startswith("SYMATTR Value") else f"SYMATTR Value {R4}" for l in b]
        if n == f"R_coupling_osc{i}":
            b = [l if not l.startswith("SYMATTR Value") else f"SYMATTR Value {Rc}" for l in b]
        if kind(b) == "opamp" and b[0].startswith("SYMBOL") and opamp != "ADTL082":
            # mismo dibujo y mismos pines (In- arriba, In+ abajo), símbolo genérico opamp2
            t = b[0].split()
            b = [f"SYMBOL OpAmps\\opamp2 {t[2]} {t[3]} {t[4]}"] + b[1:] + [f"SYMATTR Value {opamp}"]
        out.append(b)
    # etiquetas en las entradas de los integradores (para el .ic)
    out += [[f"FLAG 688 -160 nx_{i}"], [f"FLAG 688 208 ny_{i}"], [f"FLAG 688 544 nz_{i}"]]
    return out


def restadores_extra(blocks, nb, i):
    """Restadores 3, 4, ... para redes con mas de dos vecinos (6b): copias del 2, unidas a las mismas dos barras
    verticales (y propia, x = -496, y entrada del sumador, x = -48)."""
    barras = {"WIRE -496 432 -496 112", "WIRE -48 448 -48 128"}
    partes = {p + f"_osc{i}" for p in COUPLER_PARTS[2]}
    def es_del_2(b):
        t = b[0].split()
        if t[0] == "SYMBOL": return inst(b) in partes
        if t[0] == "WIRE": return b[0] not in barras and max(int(t[1]), int(t[3])) <= -48 and min(int(t[2]), int(t[4])) >= 352
        return t[0] in ("FLAG", "IOPIN") and int(t[1]) <= -240 and int(t[2]) >= 416
    base, out = [b for b in blocks if es_del_2(b)], []
    for k in range(3, len(nb) + 1):
        d = (k - 2) * DY_RESTADOR
        for b in shift(base, 0, d):
            b = [l.replace("coupler2_", f"coupler{k}_") for l in b]
            if b[0].startswith("FLAG") and b[0].endswith(f" y{nb[1]}"):
                b[0] = b[0].rsplit(" ", 1)[0] + f" y{nb[k - 1]}"
            out.append(b)
        out += [[f"WIRE -496 {432 + d} -496 {432 + d - DY_RESTADOR}"], [f"WIRE -48 {448 + d} -48 {448 + d - DY_RESTADOR}"]]
    return out


def shift(blocks, dx, dy):
    res = []
    for b in blocks:
        t = b[0].split()
        if t[0] == "WIRE":
            x1, y1, x2, y2 = map(int, t[1:5]); l = f"WIRE {x1+dx} {y1+dy} {x2+dx} {y2+dy}"
        elif t[0] in ("FLAG", "IOPIN"):
            l = f"{t[0]} {int(t[1])+dx} {int(t[2])+dy} " + " ".join(t[3:])
        elif t[0] == "SYMBOL":
            l = f"SYMBOL {t[1]} {int(t[2])+dx} {int(t[3])+dy} {t[4]}"
        else:
            l = b[0]
        res.append([l] + b[1:])
    return res


def build(N, R4="43k", Rc="50Meg", topology="ring", coupler="fixed", tstop="1", tstart="0.01",
          tmax="10u", seed=1, ic_amp=0.1, opamp="ADTL082", step=None, title=None, vcc="9"):
    R4s = fmt_list(R4, N, "R4")
    r4_uniform = len(set(R4s)) == 1
    cols = 1 if N == 1 else (2 if N <= 4 else 3)
    blocks = []
    nmax = max(len(neighbors(i, N, topology)) for i in range(1, N + 1))
    DY = globals()["DY"] + max(0, nmax - 2) * DY_RESTADOR
    for i in range(1, N + 1):
        r, c = divmod(i - 1, cols)
        R4v = "{R4val}" if r4_uniform else R4s[i - 1]
        blocks += shift(cell(i, neighbors(i, N, topology), R4v, "{Rcval}", coupler, opamp), c * DX, r * DY)
    # fuentes de alimentación
    blocks += [["SYMBOL voltage -880 -400 R0", "SYMATTR InstName V1", f"SYMATTR Value {vcc}"],
               ["FLAG -880 -384 V+"], ["FLAG -880 -304 0"],
               ["SYMBOL voltage -720 -400 R0", "SYMATTR InstName V2", f"SYMATTR Value {vcc}"],
               ["FLAG -720 -384 0"], ["FLAG -720 -304 V-"]]
    # directivas
    rng = random.Random(seed)              # mismas condiciones iniciales que gen_ring.py
    ics = []
    for i in range(1, N + 1):
        x, y = (ic_amp * (1 + 0.5 * rng.uniform(-1, 1)) for _ in range(2))
        ics.append(f".ic V(x{i})={x:.4f} V(y{i})={y:.4f} V(z{i})={ic_amp:.4f} V(nx_{i})=0 V(ny_{i})=0 V(nz_{i})=0")
    Rc0 = Rc if not step else step.split()[0]
    d = [f".param R4val={R4s[0] if r4_uniform else '43k'} Rcval={Rc0}",
         f".tran 0 {tstop} {tstart} {tmax}"]
    if step:
        d.append(f".step param Rcval list {step}")
        # con .step se guardan solo x, y, z (si no, LTspice guarda todos los nodos de todos los pasos)
        d.append(".save " + " ".join(f"V(x{i}) V(y{i}) V(z{i})" for i in range(1, N + 1)))
    if opamp != "ADTL082":
        d.append(".include models_ltspice.lib")
    d += ics
    texts = [[f"TEXT -900 -620 Left 2 ;{title or f'Red de {N} osciladores de Rossler (HCP 1994) - generado por ring2asc.py'}\\n"
             f"topologia={topology}  acoplador={coupler}  opamp={opamp}  R4={','.join(R4s)}  alimentacion=+-{vcc} V\\n"
             f"Etiquetas: x_i, y_i, z_i = salidas; y_j en la entrada de un restador = vecino j; nx/ny/nz = entradas de integradores"],
             [f"TEXT -900 -520 Left 2 !" + "\\n".join(d)]]
    head = ["Version 4", f"SHEET 1 {max(2800, 1500 + cols * DX)} {max(1900, 900 + ((N - 1) // cols + 1) * DY)}"]
    return "\n".join(head + [l for b in texts + blocks for l in b]) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-N", type=int, required=True)
    ap.add_argument("--R4", default="43k")
    ap.add_argument("--Rc", default="50Meg")
    ap.add_argument("--topology", default="ring",
                    help="ring | all | lista de conexiones como en gen_ring.py ('a-b', 'a>b')")
    ap.add_argument("--coupler", choices=["fixed", "original"], default="fixed")
    ap.add_argument("--opamp", choices=["ADTL082", "TL082"], default="ADTL082")
    ap.add_argument("--vcc", default="9", help="alimentación ±V (original: 9; circuitos reales: 15)")
    ap.add_argument("--tstop", default="1")
    ap.add_argument("--tstart", default="0.01")
    ap.add_argument("--tmax", default="10u")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--step", default=None, help='lista de valores de Rc para .step, p. ej. "100k 1Meg 25Meg"')
    ap.add_argument("--title", default=None)
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    txt = build(a.N, a.R4, a.Rc, a.topology, a.coupler, a.tstop, a.tstart, a.tmax, seed=a.seed,
                opamp=a.opamp, step=a.step, title=a.title, vcc=a.vcc)
    txt.encode("ascii")
    with open(a.out, "w", encoding="ascii", newline="\r\n") as f:
        f.write(txt)
    print(f"{a.out}: {a.N} osciladores, {txt.count('SYMBOL ')} componentes")


if __name__ == "__main__":
    main()
