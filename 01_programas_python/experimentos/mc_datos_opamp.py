#!/usr/bin/env python3
"""
mc_datos_opamp.py - Que dato del opamp mueve mas el resultado. Se sortea UN dato a la vez y los demas quedan nominales.

Limites de la hoja de datos del TL082C (Texas Instruments, +-15 V, 25 C). Donde hay tipico y limite, el limite queda a 3 sigma:
  offset                     normal, sigma 5 mV, tope 15 mV (igual que mc_opamps.py)
  corriente de entrada       tipico 50 pA, maximo 400 pA (log-normal)
  ganancia de lazo abierto   tipico 200 V/mV, minimo 25 V/mV (log-normal)
  CMRR                       tipico 100 dB, minimo 70 dB (log-normal, signo al azar)
  tension de saturacion      1,5 a 3 V bajo la alimentacion (uniforme)
SUPUESTOS, porque la hoja no da limites: ancho de banda +-30 % y resistencia de salida +-30 % (3 sigma).
Para comparar: resistencias al 1 % con R4 = 43k sin ajustar.

  datos_opamp_N1.csv     un oscilador, 500 sorteos por dato
  datos_opamp_donde.csv  un oscilador, el offset en un solo opamp a la vez
  datos_opamp_redes.csv  redes de N = 2 a 6 desde 0 V
"""
import argparse, csv, os, sys, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("generar", "simular", "experimentos")]
import numpy as np
import pares_monte_carlo as pm
import rossler_rapido as rr
import compara_arranques as ca
from redes import REDES

DATOS = ("offset", "banda", "ganancia", "corriente", "cmrr", "salida", "saturacion")
VCC = 9.0


def sortea(dato, N, k, solo=None):
    """Datos de los opamps de una placa. solo: aplicar el offset a un unico opamp."""
    r = np.random.default_rng([k, 7]); z = lambda *a: np.clip(r.normal(0, 1, a), -3, 3); T = lambda g: {**{c: g(N) for c in pm.CLAVES}, "res": g(N, N)}
    logn = lambda tip, lim: (lambda *a: tip * (lim / tip) ** (z(*a) / 3))
    if dato == "offset":
        o = T(lambda *a: 5e-3 * z(*a)); return {"off": {c: v if solo in (None, c) else 0 * v for c, v in o.items()}}
    if dato == "corriente": return {"ib": T(logn(50e-12, 400e-12))}
    if dato == "ganancia": return {"a0": T(logn(200e3, 25e3))}
    if dato == "cmrr": m = 10 ** (-logn(100., 70.)(N, N) / 20); return {"cmrr": {"res": m * r.choice([-1, 1], (N, N))}}
    if dato == "saturacion": return {"vs": {"": VCC - r.uniform(1.5, 3, N)}}
    if dato == "banda": return {"gbw": {c: 1 + .1 * z(N) for c in ("x", "y", "z", "inv", "dio", "acop")}}
    if dato == "salida": return {"ro": {"": 150 * (1 + .1 * z(N))}}
    if dato == "todos": q = {}; [q.update(sortea(d, N, k)) for d in DATOS]; return q
    raise ValueError(dato)


def arma(red, dato, k, Rc, solo=None):
    if dato == "resistencias 1%":
        N, top = REDES[red]; return rr.leer_netlist(pm.gen_ring.build(N, R4="43k", Rc=f"{Rc}Meg", topology=top, tol=.01, mc_seed=k, sweep="Rc"), N)
    q = pm.ideal(red, Rc); return q if dato == "nada" else rr.con_opamps(*q, sortea(dato, len(q[1]), k, solo))


def uno(P, T=1.2):
    """Osciladores sueltos: frecuencia, pico a pico y nivel medio de x, y, z, y mayor pendiente de x, y, z (V/us)."""
    t, X = rr.simular(P, np.tile([-.2, -.15, .1], (len(P), 1, 1)), T, dt=1e-5, guardar_desde=T - .4, cada=1); X = X[:, :, 0].astype(float)
    return np.array([[rr.frecuencia(t, x[:, 0] - x[:, 0].mean()), *np.ptp(x, 0), *x.mean(0), np.abs(np.diff(x, axis=0)).max() / 10] for x in X.transpose(1, 0, 2)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--salida", default="."); ap.add_argument("--placas", type=int, default=60); ap.add_argument("--redes", help="ej.: 5,6u"); a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    def lote(red, dato, ks, Rc, solo=None): return [arma(red, dato, k, Rc, solo) for k in ks]
    rr_uno = {"1": (1, "")}; REDES.update(rr_uno); cab = "sorteo f_Hz x_pp_V y_pp_V z_pp_V x_medio_V y_medio_V z_medio_V pendiente_max_V_us".split()
    with open(os.path.join(a.salida, "datos_opamp_N1.csv"), "w", newline="") as f1, open(os.path.join(a.salida, "datos_opamp_donde.csv"), "w", newline="") as f2:
        w1, w2 = csv.writer(f1), csv.writer(f2); w1.writerow(["dato", *cab]); w2.writerow(["opamp", *cab])
        for d in ("nada", *DATOS, "todos", "resistencias 1%"):
            n = 1 if d == "nada" else 500
            for k0 in range(1, n + 1, 100): w1.writerows([d, k0 + b, *(f"{v:.5f}" for v in r)] for b, r in enumerate(uno(lote("1", d, range(k0, min(k0 + 100, n + 1)), 50))))
        for o in pm.CLAVES[:5]:
            w2.writerows([o, 1 + b, *(f"{v:.5f}" for v in r)] for b, r in enumerate(uno(lote("1", "offset", range(1, 201), 50, o))))
    print("un oscilador listo", flush=True)
    with open(os.path.join(a.salida, "datos_opamp_redes.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow("red dato Rc_Mohm placa EA_peor_par EA_peor_par_sin_nivel df_max_Hz osciladores_al_reves".split())
        for Rc, T in ((2, 2.0), (10, 3.0)):
            for red in pm.ORDEN if a.redes is None else a.redes.split(","):
                t0 = time.time(); N = REDES[red][0]; pares = list(pm.conectados(red)); casos = [(d, k) for d in (*DATOS, "todos", "resistencias 1%") for k in range(1, a.placas + 1)]
                for i in range(0, len(casos), a.placas):                    # un dato por tanda
                    c = casos[i:i + a.placas]; t, X = rr.simular([arma(red, d, k, Rc) for d, k in c], np.tile([-0.115e-3, 1.353e-3, 0.578e-3], (len(c), N, 1)), T, dt=1e-5, guardar_desde=T - .15, cada=4)
                    E, E0, des, rev, df = pm.mide(t, X, pares); w.writerows([red, d, Rc, k, f"{E[b].max():.5f}", f"{E0[b].max():.5f}", f"{df[b].max():.4f}", int(rev[b].any())] for b, (d, k) in enumerate(c))
                fo.flush(); print(Rc, red, f"{time.time() - t0:.0f} s", flush=True)
