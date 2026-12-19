#!/usr/bin/env python3
"""
asc2ngspice.py - Convierte un esquemático LTspice (.asc) en un netlist de ngspice.

Lee la geometría del .asc (WIRE, FLAG, IOPIN, SYMBOL, TEXT), reconstruye las
redes por coordenadas (incluidas las uniones en T) y emite un netlist con los
modelos que ngspice entiende.

Símbolos soportados: res, cap, voltage, diode y opamps de 5 pines del tipo
OpAmps\\ADTL082 / opamp2 (In+, In-, V+, V-, OUT). Se agregan más en SYMBOLS.

Uso:
    python asc2ngspice.py circuito.asc -o circuito.cir \
        --opamp-model TL082 --include modelos.lib
"""
import argparse
import re
import sys
from collections import OrderedDict

# Pines de cada símbolo en coordenadas locales (orientación R0), en el orden
# de nodos que espera SPICE.
SYMBOLS = {
    "res":     {"prefix": "R", "pins": [(16, 16), (16, 96)]},
    "cap":     {"prefix": "C", "pins": [(16, 0), (16, 64)]},
    "voltage": {"prefix": "V", "pins": [(0, 16), (0, 96)]},           # +, -
    "diode":   {"prefix": "D", "pins": [(16, 0), (16, 64)]},          # A, K
    # Opamp de 5 pines (opamp2.asy, ADTL082.asy, TL082...): orden de nodos
    # de la subckt: In+  In-  V+  V-  OUT
    "opamp5":  {"prefix": "X", "pins": [(-32, 80), (-32, 48), (0, 32), (0, 96), (32, 64)]},
}
OPAMP_NAMES = {"adtl082", "tl082", "tl081", "tl084", "opamp2", "lt1001", "universalopamp2"}


def rotate(x, y, rot):
    """Transformación de orientación LTspice (R0, R90, R180, R270, M0, M90...)."""
    mirror = rot.startswith("M")
    ang = int(rot[1:])
    if mirror:
        x = -x
    for _ in range(ang // 90):
        x, y = -y, x
    return x, y


def si_value(v):
    """Normaliza valores LTspice a sintaxis ngspice (µ->u, 'Meg', etc.)."""
    v = v.strip().replace("µ", "u").replace("μ", "u")
    return v


def ltspice_unit_to_float(v):
    m = re.fullmatch(r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*([a-zA-Z]*)", v.strip())
    if not m:
        raise ValueError(v)
    num, suf = float(m.group(1)), m.group(2).lower()
    mult = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "": 1, "m": 1e-3,
            "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
    for k in sorted(mult, key=len, reverse=True):
        if suf.startswith(k):
            return num * mult[k]
    return num


class DSU:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def on_segment(pt, a, b):
    (x, y), (x1, y1), (x2, y2) = pt, a, b
    if (x2 - x1) * (y - y1) != (y2 - y1) * (x - x1):
        return False
    return min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2)


def parse_asc(text):
    wires, flags, symbols, texts = [], [], [], []
    cur = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        tok = line.split()
        kw = tok[0]
        if kw == "WIRE":
            x1, y1, x2, y2 = map(int, tok[1:5])
            wires.append(((x1, y1), (x2, y2)))
        elif kw == "FLAG":
            flags.append(((int(tok[1]), int(tok[2])), tok[3]))
        elif kw == "SYMBOL":
            cur = {"type": tok[1], "pos": (int(tok[2]), int(tok[3])), "rot": tok[4], "attr": {}}
            symbols.append(cur)
        elif kw == "SYMATTR" and cur is not None:
            cur["attr"][tok[1]] = line.split(None, 2)[2] if len(tok) > 2 else ""
        elif kw == "TEXT":
            # TEXT x y align size ;comentario  |  !directiva
            m = re.match(r"TEXT\s+\S+\s+\S+\s+\S+\s+\S+\s+([;!])(.*)", line)
            if m:
                texts.append((m.group(1), m.group(2).replace("\\n", "\n")))
    return wires, flags, symbols, texts


def classify(sym_type):
    base = sym_type.replace("\\\\", "\\").split("\\")[-1].lower()
    if base in SYMBOLS:
        return base
    if base in OPAMP_NAMES:
        return "opamp5"
    raise KeyError(f"Símbolo no soportado: {sym_type}")


def sanitize(name):
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def build_netlist(asc_text, opamp_model="TL082", title=None, extra_includes=(),
                  inline_models=True):
    wires, flags, symbols, texts = parse_asc(asc_text)
    dsu = DSU()
    points = set()
    for a, b in wires:
        dsu.union(a, b)
        points.update([a, b])

    # Pines de componentes
    comp_pins = []
    for s in symbols:
        kind = classify(s["type"])
        pins = []
        for (px, py) in SYMBOLS[kind]["pins"]:
            rx, ry = rotate(px, py, s["rot"])
            pins.append((s["pos"][0] + rx, s["pos"][1] + ry))
        comp_pins.append((s, kind, pins))
        points.update(pins)
    for pt, _ in flags:
        points.add(pt)

    # Uniones en T: un punto que cae en medio de un cable se conecta a él
    for pt in points:
        for a, b in wires:
            if pt != a and pt != b and on_segment(pt, a, b):
                dsu.union(pt, a)

    # Nombres de red a partir de FLAG (0 = tierra). Flags con el mismo
    # nombre unen redes aunque no haya cable (p.ej. y_osc2 entre osciladores).
    by_name = {}
    for pt, name in flags:
        if name in by_name:
            dsu.union(by_name[name], pt)
        else:
            by_name[name] = pt
    net_name = {}
    for pt, name in flags:
        r = dsu.find(pt)
        if r in net_name and net_name[r] != name:
            # Dos etiquetas distintas sobre la misma red: preferimos tierra
            if name == "0" or net_name[r] == "0":
                net_name[r] = "0"
            continue
        net_name[r] = name

    auto = [0]

    def net_of(pt):
        r = dsu.find(pt)
        if r not in net_name:
            auto[0] += 1
            net_name[r] = f"N{auto[0]:03d}"
        return net_name[r]

    lines = []
    lines.append(f"* {title or 'Convertido desde LTspice con asc2ngspice.py'}")
    for kind, t in texts:
        if kind == ";":
            for l in t.splitlines():
                lines.append(f"* {l}")
    lines.append("")

    used_names = set()
    warnings = []
    elem_lines = []
    for s, kind, pins in comp_pins:
        inst = s["attr"].get("InstName", "U?")
        nodes = [net_of(p) for p in pins]
        prefix = SYMBOLS[kind]["prefix"]
        name = sanitize(inst)
        if not name.upper().startswith(prefix):
            name = prefix + name
        if name.lower() in used_names:
            name = name + "_dup"
        used_names.add(name.lower())
        # Pines que no tocan ninguna otra cosa -> aviso
        for p, n in zip(pins, nodes):
            if n.startswith("N") and sum(1 for q in points if dsu.find(q) == dsu.find(p)) <= 1:
                warnings.append(f"{inst}: pin en {p} sin conexión")
        if kind == "opamp5":
            elem_lines.append(f"{name} {' '.join(nodes)} {opamp_model}")
        else:
            val = si_value(s["attr"].get("Value", ""))
            elem_lines.append(f"{name} {' '.join(nodes)} {val}")
    lines += elem_lines
    lines.append("")

    for inc in extra_includes:
        lines.append(f".include {inc}")

    # Directivas: traducción de .tran de LTspice a ngspice
    for kind, t in texts:
        if kind != "!":
            continue
        for d in t.splitlines():
            d = d.strip()
            if d.lower().startswith(".tran"):
                d = translate_tran(d)
            lines.append(d)
    lines.append(".end")
    return "\n".join(lines) + "\n", warnings


def translate_tran(d):
    """LTspice: .tran Tstep Tstop [Tstart [dTmax]]  ->  ngspice: .tran tstep tstop [tstart [tmax]].
    Tstep=0 no es válido en ngspice; se usa dTmax (o Tstop/1e5)."""
    tok = d.split()
    args = [a for a in tok[1:] if not a.lower().startswith(("uic", "startup", "steady", "nodiscard"))]
    flags = [a for a in tok[1:] if a not in args]
    if len(args) == 1:
        args = ["0"] + args
    tstep, tstop = args[0], args[1]
    tstart = args[2] if len(args) > 2 else "0"
    tmax = args[3] if len(args) > 3 else None
    if ltspice_unit_to_float(tstep.rstrip("sS") or "0") == 0:
        tstep = tmax if tmax else f"{ltspice_unit_to_float(tstop.rstrip('sS')) / 1e5:g}"
    out = [".tran", tstep, tstop, tstart] + ([tmax] if tmax else [])
    return " ".join(out + [f for f in flags if f.lower() == "uic"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("asc")
    ap.add_argument("-o", "--out")
    ap.add_argument("--opamp-model", default="TL082")
    ap.add_argument("--include", action="append", default=[])
    a = ap.parse_args()
    with open(a.asc, encoding="utf-8", errors="replace") as f:
        txt = f.read()
    net, warns = build_netlist(txt, a.opamp_model, extra_includes=a.include)
    for w in warns:
        print("AVISO:", w, file=sys.stderr)
    if a.out:
        with open(a.out, "w") as f:
            f.write(net)
    else:
        sys.stdout.write(net)


if __name__ == "__main__":
    main()
