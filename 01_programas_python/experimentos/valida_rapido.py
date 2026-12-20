#!/usr/bin/env python3
"""
valida_rapido.py - El mismo circuito en ngspice y en el metodo rapido, muchas veces, con todo sorteado.

Cada caso (N, repeticion) sortea: resistencias al 1 % (3 sigma), R4 comun entre 38k y 50k, Rc entre 1 y 20 Mohm (parejo en
logaritmo) y la carga inicial de cada condensador entre -0,3 y 0,3 V. Los dos metodos reciben el mismo .cir, simulan 0,4 s y se
miden los ultimos 0,1 s. N = 2 a 6 usa las conexiones de la carpeta 04 y N = 7 en adelante, anillos.

  python3 valida_rapido.py --reps 100 --salida validacion.csv        (si se corta, sigue donde quedo)

Con --Rc 50 usa siempre ese Rc (Mohm), las placas con R4 ajustado de compara_arranques.py (N = 2 a 6) y 2 s por caso: las
condiciones en que aparecen mas estados finales. --paso es el paso maximo de ngspice (10u el de siempre, 2u a 4u para arbitrar).

Columnas: f (Hz, promedio), amp (V pico a pico de x, promedio), EA (por par conectado, separados por ;), deriva (Hz, mayor
diferencia de frecuencia entre pares conectados) y segundos, con sufijo _ng (ngspice) y _ra (metodo rapido).
"""
import argparse, csv, os, re, subprocess, sys, tempfile, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(AQUI, "..", d) for d in ("generar", "simular", "experimentos", "medir")]
from multiprocessing import Pool
import numpy as np
import gen_ring
import rossler_rapido as rr
import compara_arranques as ca

T, DESDE = 0.4, 0.3
PASO = "10u"
MODELOS = os.path.abspath(os.path.join(AQUI, "..", "..", "models.lib"))
CAB = "N rep Rc_ohm R4_ohm f_ng f_ra amp_ng amp_ra EA_ng EA_ra deriva_ng deriva_ra seg_ng seg_ra".split()


def pares(N): return [] if N == 1 else ca.PARES[N] if N <= 6 else [(i, i % N + 1) for i in range(1, N + 1)]


def caso(N, k, Rc=None):
    if Rc:                                                                     # placa k con R4 ajustado y Rc fijo, en Mohm
        while ca.placa(N, k) is None: k += 1000
        return ca.placa(N, k, f"{Rc}Meg")[0], Rc * 10 ** 6, "ajustado", np.random.default_rng([2027, N, k]).uniform(-0.3, 0.3, (N, 3))
    r = np.random.default_rng([2026, N, k]); Rc = float(np.exp(r.uniform(np.log(1e6), np.log(20e6)))); R4 = float(r.uniform(38e3, 50e3)); X0 = r.uniform(-0.3, 0.3, (N, 3))
    net = gen_ring.build(N, R4=f"{R4:.1f}", Rc=f"{Rc:.0f}", topology=ca.TOP[N] if 2 <= N <= 6 else "ring", tol=0.01, mc_seed=1000 * N + k, sweep="R4")
    return net, round(Rc), round(R4, 1), X0


def circuito(net, N, X0, raw_opts=True):
    s = re.sub(r"(?sm)^\.control.*?^\.endc", "", net); s = re.sub(r"(?m)^\.(tran|save|include|end\b|options klu).*$", "", s)
    for i in range(N):
        s, n = re.subn(rf"V\(x{i+1}\)=\S+ V\(y{i+1}\)=\S+ V\(z{i+1}\)=\S+", "V(x%d)=%.12g V(y%d)=%.12g V(z%d)=%.12g" % (i + 1, X0[i, 0], i + 1, X0[i, 1], i + 1, X0[i, 2]), s); assert n == 1
    v = " ".join(f"v({c}{i+1})" for i in range(N) for c in "xyz")
    return s + f"\n.include {MODELOS}\n.tran 20u {T} {DESDE} {PASO}\n.save {v}\n.options klu\n.end\n"


def lee_raw(f, N):
    h, q = open(f, "rb").read().split(b"Binary:\n", 1); n = int(re.search(rb"No. Variables:\s*(\d+)", h).group(1)); nom = re.findall(rb"\n\t\d+\t(\S+)", h)
    a = np.frombuffer(q[:len(q) // (8 * n) * 8 * n], float).reshape(-1, n); u = np.arange(DESDE, T - 1e-9, 2e-5)
    return u, np.stack([np.interp(u, a[:, 0], a[:, nom.index(f"v({c}{i+1})".encode())]) for i in range(N) for c in "xyz"], -1).reshape(len(u), N, 3)


def mide(t, X, N):
    f = [rr.frecuencia(t, X[:, i, 0] - X[:, i, 0].mean()) for i in range(N)]; x = X[..., 0] - X[..., 0].mean(0); m = len(t) // 2; w = np.hanning(m)[:, None]
    ph = [np.angle((x[a:a + m] * w * np.exp(-2j * np.pi * np.mean(f) * t[a:a + m])[:, None]).sum(0)) for a in (0, m)]; g = ph[1] - ph[0]
    P = pares(N); e = rr.error_pares(X[:, None], P)[0] if P else np.zeros(0)
    d = max([abs(np.angle(np.exp(1j * (g[i - 1] - g[j - 1])))) / (2 * np.pi * m * (t[1] - t[0])) for i, j in P] or [0.0])
    return np.mean(f), np.ptp(X[..., 0], axis=0).mean(), e, d


def tarea(a):
    global T, DESDE, PASO
    N, k, ng, fijo, PASO = a; net, Rc, R4, X0 = caso(N, k, fijo)
    if fijo: T, DESDE = 2.0, 1.9
    with tempfile.TemporaryDirectory() as d:
        c, r = os.path.join(d, "c.cir"), os.path.join(d, "c.raw"); open(c, "w", encoding="utf-8").write(circuito(net, N, X0)); t0 = time.time()
        p = subprocess.run([ng, "-b", "-r", r, c], capture_output=True, text=True); sn = time.time() - t0
        try: A = mide(*lee_raw(r, N), N)
        except Exception as e: return [N, k, Rc, R4, "fallo", repr(e)[:80] + p.stderr[-80:].replace("\n", " ")] + [""] * 8
    t0 = time.time(); t, X = rr.simular([rr.leer_netlist(net, N)], X0[None], T, dt=1e-5, guardar_desde=DESDE, cada=2); sr = time.time() - t0; B = mide(t[:-1], X[:-1, 0].astype(float), N)
    j = lambda e: ";".join(f"{v:.5f}" for v in e)
    return [N, k, Rc, R4, f"{A[0]:.3f}", f"{B[0]:.3f}", f"{A[1]:.5f}", f"{B[1]:.5f}", j(A[2]), j(B[2]), f"{A[3]:.4f}", f"{B[3]:.4f}", f"{sn:.2f}", f"{sr:.4f}"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default="validacion.csv"); ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--N", type=int, nargs="+", default=list(range(1, 11))); ap.add_argument("--Rc", type=int, help="fijo, en Mohm"); ap.add_argument("--paso", default="10u"); ap.add_argument("--nucleos", type=int, default=2); ap.add_argument("--ngspice", default="ngspice"); a = ap.parse_args()
    hecho = set()
    if os.path.exists(a.salida): hecho = {(int(r["N"]), int(r["rep"])) for r in csv.DictReader(open(a.salida))}
    L = [(N, k, a.ngspice, a.Rc, a.paso) for k in range(1, a.reps + 1) for N in a.N if (N, k) not in hecho]; nuevo = not hecho
    with open(a.salida, "a", newline="") as f, Pool(a.nucleos) as p:
        w = csv.writer(f)
        if nuevo: w.writerow(CAB)
        for q, r in enumerate(p.imap_unordered(tarea, L)): w.writerow(r); f.flush(); print(q + 1, "de", len(L), r[:2], r[-2:], flush=True)
