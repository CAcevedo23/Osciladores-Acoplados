#!/usr/bin/env python3
"""
ngspice_pares.py - Repite en ngspice las MISMAS corridas de pares_monte_carlo.py (placa, R4, carga inicial y offsets) y las compara par por par.

Cada corrida queda en un archivo aparte (ng_<red>_<variante>_<Rc>_<k>.json), asi se puede cortar y seguir: lo ya corrido se salta.

  python3 ngspice_pares.py --salida carpeta --redes 2,3,4 --variantes normal,mc_azar --rc 50 --desde 1 --hasta 50 --nucleos 2
  python3 ngspice_pares.py --salida carpeta --junta      # escribe ngspice_vs_rapido.csv
"""
import argparse, csv, glob, json, os, re, subprocess, sys, tempfile, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import gen_ring
import pares_monte_carlo as pm
import compara_arranques as ca
from redes import REDES

MODELOS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models.lib"))
CERO = np.array([0.0, 0.0, 0.0])                              # ngspice ya deja el empujon de 1,35 mV al soltar los .ic


def netlist(red, var, Rc, k, T, paso="10u"):
    N, top = REDES[red]; R4, tol = "43k", 0
    if var != "normal":
        q = pm.placa(red, k, Rc)
        if q is None: return None
        R4, tol = ",".join(f"{r:.0f}" for r in q[0]["R4"]), .01
    s = gen_ring.build(N, R4=R4, Rc=f"{Rc}Meg", topology=top, tol=tol, mc_seed=k, sweep="Rc", tstop=f"{T:g}", models=MODELOS)
    X0 = np.random.default_rng([N, k]).uniform(-.3, .3, (N, 3)) if var in ("normal", "mc_azar") else np.tile(CERO, (N, 1))
    for i, (x, y, z) in enumerate(X0, 1): s, n = re.subn(rf"V\(x{i}\)=\S+ V\(y{i}\)=\S+ V\(z{i}\)=\S+", f"V(x{i})={x:.9g} V(y{i})={y:.9g} V(z{i})={z:.9g}", s); assert n == 1
    if var == "mc_opamps":
        v = pm.offsets(N, k)["off"]; L = []
        for l in s.splitlines():
            m = re.match(r"XU(x|y|z|8|4|s|c)_(\S+) (\S+) (.*)", l)
            if m:
                t, q, mas, resto = m.groups(); i = [int(u) - 1 for u in q.split("_")]
                o = v["res"][i[0], i[1]] if t == "c" else v[{"8": "inv", "4": "dio", "s": "sum"}.get(t, t)][i[0]]
                L += [f"XU{t}_{q} vof_{t}_{q} {resto}", f"Vof_{t}_{q} vof_{t}_{q} {mas} DC {o:.9g}"]
            else: L.append(l)
        s = "\n".join(L)
    s = re.sub(r"(?ms)^\.control.*?^\.endc[^\n]*", "", s); s = re.sub(r"(?im)^\.(tran|save|probe).*$", "", s); s = re.sub(r"(?im)^\.end\s*$", "", s)
    return s + f"\n.save {' '.join(f'v({c}{i})' for i in range(1, N + 1) for c in 'xyz')}\n.tran {paso} {T:g} {T - .2:g} {paso}\n.end\n"


def lee_raw(f, N, paso=4e-5):
    b = open(f, "rb").read(); i = b.index(b"Binary:\n") + 8; h = b[:i].decode("latin1"); nv, M = (int(re.search(rf"No\. {w}: *(\d+)", h).group(1)) for w in ("Variables", "Points"))
    nom = [n.lower() if n.lower().startswith("v(") else f"v({n.lower()})" for n in re.findall(r"(?m)^\t\d+\t(\S+)\t", h)]; a = np.frombuffer(b, "<f8", nv * M, i).reshape(M, nv); t = np.arange(a[0, 0], a[-1, 0], paso)
    return t, np.stack([np.interp(t, a[:, 0], a[:, nom.index(f"v({c}{i})")]) for i in range(1, N + 1) for c in "xyz"], -1).reshape(len(t), 1, N, 3)


def corre(red, var, Rc, k, salida, paso="10u"):
    f = os.path.join(salida, f"ng_{red}_{var}_{Rc}_{k}.json")
    if os.path.exists(f): return None
    N = REDES[red][0]; s = netlist(red, var, Rc, k, pm.TT[Rc], paso)
    if s is None: return None
    with tempfile.TemporaryDirectory() as d:
        open(d + "/a.cir", "w").write(s); t0 = time.time(); r = subprocess.run(["ngspice", "-b", "-r", "a.raw", "a.cir"], cwd=d, capture_output=True, text=True); dt = time.time() - t0
        try: t, X = lee_raw(d + "/a.raw", N)
        except Exception as e: print("FALLO", red, var, Rc, k, e, (r.stdout + r.stderr)[-300:], flush=True); return None
    m = pm.mide(t, X, list(pm.conectados(red))); json.dump({"segundos": round(dt, 1), "f": np.mean([pm.rr.frecuencia(t, X[:, 0, i, 0] - X[:, 0, i, 0].mean()) for i in range(N)]), **{c: v[0].tolist() for c, v in zip(("EA", "EA_sin_nivel", "desfase", "al_reves", "df"), m)}}, open(f + ".t", "w")); os.replace(f + ".t", f); return dt


def junta(salida, rapido):
    R = {}
    for r in csv.DictReader(open(rapido)): R[r["red"], r["variante"], r["Rc_Mohm"], r["repeticion"], r["par"]] = r
    with open(os.path.join(salida, "ngspice_vs_rapido.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("red variante Rc_Mohm repeticion par conexion EA_ngspice EA_rapido desfase_ngspice desfase_rapido al_reves_ngspice al_reves_rapido estado_ngspice estado_rapido f_ngspice_Hz segundos_ngspice".split())
        for f in sorted(glob.glob(os.path.join(salida, "corridas", "ng_*.json"))):
            red, var, Rc, k = re.match(r"ng_([^_]+)_(.+)_(\d+)_(\d+)\.json", os.path.basename(f)).groups(); j = json.load(open(f)); E, rev, df = (np.array(j[c]) for c in ("EA", "al_reves", "df")); est = pm.estado(E, rev, df)
            for c, ((a, b), con) in enumerate(pm.conectados(red).items()):
                r = R[red, var, Rc, k, f"{a}-{b}"]; w.writerow([red, var, Rc, k, f"{a}-{b}", con, f"{E[c]:.5f}", r["EA"], f"{j['desfase'][c]:.2f}", r["desfase_grados"], int(rev[c]), r["al_reves"], est[c], r["estado"], f"{j['f']:.3f}", j["segundos"]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default="."); ap.add_argument("--redes", default="2,3,4,5,6u,6b"); ap.add_argument("--variantes", default="normal,mc_azar,mc_0V,mc_opamps"); ap.add_argument("--rc", default="50,20,10,2")
    ap.add_argument("--desde", type=int, default=1); ap.add_argument("--hasta", type=int, default=50); ap.add_argument("--nucleos", type=int, default=2); ap.add_argument("--junta", action="store_true"); ap.add_argument("--rapido"); a = ap.parse_args()
    if a.junta: junta(a.salida, a.rapido or os.path.join(a.salida, "..", "pares", "pares_redes_corregidas.csv")); sys.exit()
    d = os.path.join(a.salida, "corridas"); os.makedirs(d, exist_ok=True)
    C = [(r, v, int(c), k) for k in range(a.desde, a.hasta + 1) for c in a.rc.split(",") for v in a.variantes.split(",") for r in a.redes.split(",")]; t0 = time.time()
    with ThreadPoolExecutor(a.nucleos) as p:
        for n, dt in enumerate(p.map(lambda c: corre(*c, d), C), 1):
            if n % 20 == 0: print(n, "de", len(C), f"{time.time() - t0:.0f} s", flush=True)
