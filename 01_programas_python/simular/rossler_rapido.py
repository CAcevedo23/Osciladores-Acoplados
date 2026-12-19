#!/usr/bin/env python3
"""
rossler_rapido.py - Simula N osciladores de Rossler acoplados SIN ngspice.

Usa numpy y, si encuentra gcc, un bucle en C que da lo mismo mucho mas rapido (variable MOTOR).

Idea: ngspice resuelve en cada paso todos los nodos del circuito (unos 80 por oscilador, con el macromodelo
de cada opamp). Si los opamps se toman como ideales, cada oscilador queda en 3 ecuaciones:

  C dx/dt = -( y/R1 + z/R2 + x/R3 )
  C dy/dt = -( inv/R7 + y/R13 + s/Rc )      inv = -( x R6/R5 + y R6/R4 )
  C dz/dt = -( g/R11 + z/R12 )              g   = -R10 * I_diodo(x)
  s = -Rsf * suma_j c_ij/Rs_ij              c_ij = y_j Rcg/(Rcb+Rcg) (1+Rcf/Rca) - y_i Rcf/Rca

La corriente del diodo con su divisor R8-R9 tiene solucion exacta (funcion omega de Wright), asi que no hay
que iterar. Se integra con Runge-Kutta de orden 4 a paso fijo, muchas placas a la vez.

Las resistencias se leen del mismo netlist que escribe gen_ring.py: mismas placas Monte Carlo que en ngspice.

El offset de los opamps se agrega con con_offsets().
Que NO incluye: ancho de banda ni saturacion de los opamps. Por eso se contrasta contra ngspice.
"""
import ctypes, hashlib, os, re, shutil, subprocess, tempfile
import numpy as np

IS, N_D, RS_D = 2.52e-9, 1.752, 0.568              # 1N4148 de models.lib
VT = 8.617333e-5 * 300.15 * N_D                    # 27 grados, como ngspice
UN = {"meg": 1e6, "g": 1e9, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}

# tabla de omega(L): w + ln w = L
_L0, _H = -60.0, 0.004
_L = np.arange(_L0, 120, _H)
_w = np.where(_L < 1, np.exp(np.minimum(_L, 1)) / (1 + np.exp(np.minimum(_L, 1))), np.maximum(_L - np.log(np.maximum(_L, 1)), 0.5))
for _ in range(40):
    _w = np.maximum(_w - (_w + np.log(_w) - _L) / (1 + 1 / _w), 1e-30)


def omega(L):
    q = (L - _L0) / _H
    k = q.astype(np.int64)
    np.clip(k, 0, _w.size - 2, out=k)
    a = _w[k]
    return a + (q - k) * (_w[k + 1] - a)


C_FUENTE = r"""
#include <math.h>
#include <stdlib.h>
/* Runge-Kutta 4 de B placas de N osciladores. p: (B, N, 12) coeficientes; J, W: conexiones (N, G) y (B, N, G). */
static double L0, H; static const double *T; static long nT;
static inline double om(double L){ double q=(L-L0)/H; long k=(long)q; if(k<0)k=0; if(k>nT-2)k=nT-2; return T[k]+(q-k)*(T[k+1]-T[k]); }
static void f(int N,int G,const double*p,const long*J,const double*W,const double*s,double*d){
  for(int i=0;i<N;i++){ const double*c=p+12*i; double x=s[3*i],y=s[3*i+1],z=s[3*i+2];
    double a=c[3]*x+c[4]*y; for(int g=0;g<G;g++) a+=W[i*G+g]*s[3*J[i*G+g]+1];
    d[3*i]=c[0]*x+c[1]*y+c[2]*z+c[10]; d[3*i+1]=a+c[11]; d[3*i+2]=c[5]*z+c[6]*om(c[7]+c[8]*x)-c[9]; } }
void simula(int B,int N,int G,const double*p,const long*J,const double*W,double*S,long n,long n0,long cada,double dt,
            const double*tab,long nt,double l0,double h,float*out){
  T=tab;nT=nt;L0=l0;H=h; int m=3*N; double*k=malloc(5*m*sizeof(double)),*a=k,*b=k+m,*c=k+2*m,*d=k+3*m,*u=k+4*m;
  for(int q=0;q<B;q++){ double*s=S+(long)q*m; const double*pq=p+(long)q*N*12,*Wq=W+(long)q*N*G; long r=0;
    for(long t=0;t<=n;t++){
      if(t>=n0&&(t-n0)%cada==0){ float*o=out+(r*B+q)*m; for(int i=0;i<m;i++)o[i]=(float)s[i]; r++; }
      f(N,G,pq,J,Wq,s,a); for(int i=0;i<m;i++)u[i]=s[i]+dt/2*a[i];
      f(N,G,pq,J,Wq,u,b); for(int i=0;i<m;i++)u[i]=s[i]+dt/2*b[i];
      f(N,G,pq,J,Wq,u,c); for(int i=0;i<m;i++)u[i]=s[i]+dt*c[i];
      f(N,G,pq,J,Wq,u,d); for(int i=0;i<m;i++)s[i]+=dt/6*(a[i]+2*b[i]+2*c[i]+d[i]); } }
  free(k); }
"""


def _compila():
    gcc = shutil.which("gcc")
    if not gcc or os.environ.get("ROSSLER_MOTOR") == "numpy":
        return None
    d = os.path.join(tempfile.gettempdir(), f"rossler_{os.getuid() if hasattr(os, 'getuid') else 0}"); os.makedirs(d, exist_ok=True)
    so = os.path.join(d, hashlib.md5((C_FUENTE + "v2").encode()).hexdigest() + ".so")
    if not os.path.exists(so):
        c = f"{so}.{os.getpid()}"
        open(c + ".c", "w").write(C_FUENTE)
        if subprocess.run([gcc, "-O3", "-march=native", "-shared", "-fPIC", c + ".c", "-o", c, "-lm"]).returncode:
            return None
        os.replace(c, so)
    return ctypes.CDLL(so)


_lib = _compila()
MOTOR = "C" if _lib else "numpy"


def ohm(t, Rc):
    t = t.strip().lower()
    if t.startswith("{"):
        m = re.match(r"\{rcval\*?([\d.]*)\}", t)
        return Rc * float(m.group(1) or 1)
    for u in ("meg", "g", "k", "m", "u", "n", "p"):
        if t.endswith(u):
            return float(t[:-len(u)]) * UN[u]
    return float(t)


def leer_netlist(texto, N, Rc=None):
    """Devuelve {nombre: arreglo(N)} y la matriz de acoplamiento K (N x N): corriente hacia y_i = K y."""
    if Rc is None:
        Rc = ohm(re.search(r"\.param Rcval=(\S+)", texto).group(1), 0)
    r4v = re.search(r"\.param R4val=(\S+)", texto).group(1)
    e = {}
    for m in re.finditer(r"(?m)^(R\w+) \S+ \S+ (\S+)", texto):
        v = r4v if m.group(2).lower() == "{r4val}" else m.group(2)
        e[m.group(1)] = ohm(v, Rc)
    p = {k: np.array([e[f"{k}_{i}"] for i in range(1, N + 1)]) for k in
         ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13")}
    K = np.zeros((N, N))
    for k in e:
        if k.startswith("Rca_"):
            i, j = map(int, k.split("_")[1:])
            t = f"_{i}_{j}"
            g = e[f"Rsf_{i}"] / e["Rs" + t] / e[f"Rcoup_{i}"]
            K[i - 1, j - 1] += g * e["Rcg" + t] / (e["Rcb" + t] + e["Rcg" + t]) * (1 + e["Rcf" + t] / e["Rca" + t])
            K[i - 1, i - 1] -= g * e["Rcf" + t] / e["Rca" + t]
    return p, K


def con_offsets(p, K, v):
    """Agrega la tension de offset de los opamps. v: diccionario con arreglos (N,) en volts:
    x, y, z (integradores), inv (inversor U8), dio (etapa del diodo U4), res (restadores, (N, vecinos)) y sum (sumador)."""
    q = dict(p); N = len(p["R1"]); cero = np.zeros(N); g = lambda k: np.asarray(v.get(k, cero), float)
    gr = (K - np.diag(np.diag(K)) != 0).sum(1); Gc = np.where(gr > 0, -np.diag(K) / np.maximum(gr, 1), 0)     # 1/Rc de cada oscilador
    res = np.asarray(v.get("res", np.zeros((N, 1))), float); res = np.array([res[i, :gr[i]].sum() for i in range(N)])
    inv = g("inv") * (1 + p["R6"] / p["R5"] + p["R6"] / p["R4"])
    s = g("sum") * (1 + gr) - 2 * res
    q["ox"] = g("x") * (1 / p["R1"] + 1 / p["R2"] + 1 / p["R3"])
    q["oy"] = g("y") * (1 / p["R7"] + 1 / p["R13"] + Gc) - inv / p["R7"] - s * Gc
    q["oz"] = g("z") * (1 / p["R11"] + 1 / p["R12"])
    q["og"] = g("dio")
    return q, K


def simular(placas, X0, T, dt=5e-6, guardar_desde=0.0, cada=2, C=1e-9):
    """placas: lista de (p, K), todas con el mismo N. X0: (B, N, 3) voltajes iniciales.
    Devuelve t (M) y X (M, B, N, 3) en simple precision."""
    P = {k: np.array([q[0][k] for q in placas]) for k in placas[0][0]}
    K = np.array([q[1] for q in placas])
    N = K.shape[1]
    # acoplamiento por lista de conexiones (sirve igual para N = 6 que para un anillo de 6400)
    ii, jj = np.nonzero(np.any(K != 0, axis=0))
    ac = [(ii == i).nonzero()[0] for i in range(N)]
    grado = max(len(a) for a in ac) if len(ii) else 0
    J = np.zeros((N, max(grado, 1)), int); W = np.zeros((K.shape[0], N, max(grado, 1)))
    for i, a in enumerate(ac):
        for q, r in enumerate(a):
            J[i, q] = jj[r]; W[:, i, q] = K[:, i, jj[r]]
    a11, a12, a13 = -1 / P["R3"] / C, -1 / P["R1"] / C, -1 / P["R2"] / C
    a21 = P["R6"] / P["R5"] / P["R7"] / C
    a22 = P["R6"] / P["R4"] / P["R7"] / C - 1 / P["R13"] / C
    a33 = -1 / P["R12"] / C
    Rt = P["R8"] * P["R9"] / (P["R8"] + P["R9"]) + RS_D
    div = P["R9"] / (P["R8"] + P["R9"]) / VT
    L1 = np.log(IS * Rt / VT) + IS * Rt / VT
    gz, g0 = P["R10"] / P["R11"] / C * VT / Rt, P["R10"] / P["R11"] / C * IS
    W = W / C
    # tension de offset de cada opamp (con_offsets): corrientes constantes en cada integrador
    O = {k: P.get(k, 0.0) for k in ("ox", "oy", "oz", "og")}
    bx, by = O["ox"] / C, O["oy"] / C
    L1 = L1 - O["og"] / VT
    g0 = g0 + O["og"] / P["R11"] / C - O["oz"] / C

    n = int(round(T / dt)); n0 = int(round(guardar_desde / dt)); h = dt / 2
    if _lib:
        B, G = K.shape[0], J.shape[1]
        p = np.stack(np.broadcast_arrays(a11, a12, a13, a21, a22, a33, gz, L1, div, g0, bx, by), -1).astype(float).copy()
        S = np.ascontiguousarray(np.array(X0, float)); M = (n - n0) // cada + 1
        out = np.empty((M, B, N, 3), np.float32); W = np.ascontiguousarray(W); J = np.ascontiguousarray(J.astype(ctypes.c_long))
        v = lambda q: q.ctypes.data_as(ctypes.c_void_p); L, D = ctypes.c_long, ctypes.c_double
        _lib.simula(B, N, G, v(p), v(J), v(W), v(S), L(n), L(n0), L(cada), D(dt), v(_w), L(_w.size), D(_L0), D(_H), v(out))
        return (n0 + cada * np.arange(M)) * dt, out

    def f(x, y, z):
        dy = a21 * x + a22 * y + by
        for q in range(grado):
            dy = dy + W[:, :, q] * y[:, J[:, q]]
        return a11 * x + a12 * y + a13 * z + bx, dy, a33 * z + gz * omega(L1 + div * x) - g0

    x, y, z = (np.array(X0[..., v], float) for v in range(3))
    sal, ts = [], []
    for k in range(n + 1):
        if k >= n0 and (k - n0) % cada == 0:
            sal.append(np.stack([x, y, z], -1).astype(np.float32)); ts.append(k * dt)
        a = f(x, y, z)
        b = f(x + h * a[0], y + h * a[1], z + h * a[2])
        c = f(x + h * b[0], y + h * b[1], z + h * b[2])
        d = f(x + dt * c[0], y + dt * c[1], z + dt * c[2])
        x = x + dt / 6 * (a[0] + 2 * b[0] + 2 * c[0] + d[0])
        y = y + dt / 6 * (a[1] + 2 * b[1] + 2 * c[1] + d[1])
        z = z + dt / 6 * (a[2] + 2 * b[2] + 2 * c[2] + d[2])
    return np.array(ts), np.array(sal)


def error_pares(X, pares):
    """E/A de cada par (i, j desde 1): misma definicion que mide_peor_par.py. X: (M, B, N, 3) -> (B, pares)."""
    A = np.sqrt(X.astype(float).var(axis=0).sum(-1).mean(-1))
    return np.stack([np.linalg.norm(X[:, :, i - 1] - X[:, :, j - 1], axis=-1).mean(0) / A for i, j in pares], 1)


def frecuencia(t, x):
    """Frecuencia media de x (M,) por cruces por cero de subida."""
    k = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]
    tc = t[k] - x[k] * (t[k + 1] - t[k]) / (x[k + 1] - x[k])
    return (len(tc) - 1) / (tc[-1] - tc[0]) if len(tc) > 1 else np.nan
