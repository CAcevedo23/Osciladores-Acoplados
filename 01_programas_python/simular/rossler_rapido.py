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
Desde el 19-12-2026 incluye el ancho de banda de los opamps y la carga almacenada del diodo, a primer orden y sin ajustar
nada: los valores salen de models.lib. Baja la diferencia de frecuencia con ngspice de 0,33 % a menos de 0,01 % (con ngspice a
paso fino, 2 us). ROSSLER_BANDA=0 vuelve a opamps infinitamente rapidos, como en los resultados anteriores a esa fecha.

Desde el 21-12-2026 busca parecerse lo mas posible a ngspice:
  - integra con la regla del trapecio y el mismo paso maximo de .tran (dt), asi reproduce tambien el error de paso de ngspice;
  - satura los opamps, asi que sirve para saber que osciladores quedan trabados (no su voltaje exacto: da -13,48 V con +-15 V
    donde ngspice da entre -8,5 y -12,7 V);
  - el ancho de banda sale del par de entrada del TL082.
ROSSLER_METODO=rk4 vuelve a Runge-Kutta. Sin gcc no hay trapecio ni saturacion, y el programa lo avisa.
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


# Desde el 21-12-2026 el bucle en C integra ANCHO placas a la vez (instrucciones vectoriales) y reparte los grupos entre los
# nucleos (OpenMP). Son las mismas ecuaciones y el mismo paso. OMP_NUM_THREADS=1 usa un solo nucleo.
ANCHO = 8
C_CAB = r"""
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef double V __attribute__((vector_size(8*ANCHO)));
typedef long long VI __attribute__((vector_size(8*ANCHO)));
typedef double D;
static double L0, H; static const double *T; static long nT;
static inline D omD(D L){ D q=(L-L0)/H; long k=(long)q; if(k<0)k=0; if(k>nT-2)k=nT-2; return T[k]+(q-k)*(T[k+1]-T[k]); }
static inline V omV(V L){ V q=(L-L0)/H,a,b; VI k=__builtin_convertvector(q,VI); VI u=k<0; k&=~u; u=k>nT-2; k=(k&~u)|((nT-2)&u);
  for(int l=0;l<ANCHO;l++){ a[l]=T[k[l]]; b[l]=T[k[l]+1]; } return a+(q-__builtin_convertvector(k,V))*(b-a); }
#define siD(m,a,b) ((m)?(a):(b))
#define siV(m,a,b) ({ VI k_=(VI)(m); (V)((k_&(VI)(a))|(~k_&(VI)(b))); })
static void*pide(size_t n){ void*q=0; return posix_memalign(&q,64,n?n:64)?0:q; }
"""
# Un grupo de placas de N osciladores. TT = D (una placa) o V (ANCHO placas).
# p: (N, 12) coeficientes; J, W: vecinos (N, G) y sus corrientes; WP: (N, G), la y propia en cada restador;
# e: (N, 15) = tinv c14 | gx tx | gy ty ts | gz tz | vtr tt cj vt | rg r11c   (ancho de banda, primer orden)
# q: (N, 8) = Vs | 1/R13C | tope de inv | tope de g | tope del sumador | y los tres 1/RC con que un nodo inversor suelto se corre
# Saturacion: el estado es la tension u del condensador (salida menos nodo inversor). Si |u| < Vs el nodo inversor esta en 0 V y la
# salida es u; si no, la salida queda en +-Vs y el nodo inversor se despega (n = +-Vs - u) y resta corriente por sus entradas.
C_NUCLEO = r"""
static inline TT topeTT(TT a,TT m){ a=siTT(a>m,m,a); return siTT(a<-m,-m,a); }
static inline void fTT(int N,int G,const TT*p,const TT*e,const TT*q,const long*J,const TT*W,const TT*WP,const TT*s,TT*d,TT*Y0){
  TT*w=Y0+3*N,*o=w+N,*Y=e?Y0:d; for(int i=0;i<3*N;i++) o[i]=topeTT(s[i],q[8*(i/3)]);
  for(int i=0;i<N;i++){ const TT*c=p+12*i,*h=q+8*i; TT x=o[3*i],y=o[3*i+1],z=o[3*i+2]; w[i]=omTT(c[7]+c[8]*x); TT u=0*x;
    for(int g=0;g<G;g++) u+=topeTT(W[i*G+g]*o[3*J[i*G+g]+1]+WP[i*G+g]*y,W[i*G+g]*h[0]);
    TT inv=topeTT(c[3]*x+(c[4]+h[1])*y,h[2]),dio=c[6]*w[i]-c[9]; dio=siTT(dio>h[3],h[3],dio);
    Y[3*i]=c[0]*s[3*i]+c[1]*y+c[2]*z+c[10]+(x-s[3*i])*h[5]; Y[3*i+1]=inv-h[1]*s[3*i+1]+topeTT(u,h[4])+c[11]+(y-s[3*i+1])*h[6]; Y[3*i+2]=c[5]*s[3*i+2]+dio+(z-s[3*i+2])*h[7]; }
  if(e) for(int i=0;i<N;i++){ const TT*c=p+12*i,*q=e+15*i; TT X=Y0[3*i],Yy=Y0[3*i+1],Z=Y0[3*i+2],u=0*X; for(int g=0;g<G;g++) u+=W[i*G+g]*Y0[3*J[i*G+g]+1]+WP[i*G+g]*Yy;
    TT m=1/(1+w[i]),w1=w[i]*m*c[8]*X,I1=q[9]*w1,Q=q[10]*I1+q[11]*q[12]*c[8]*X*m,ng=q[13]*I1;
    TT dx=X-q[2]*X-q[3]*(c[0]*X+c[1]*Yy+c[2]*Z), dy=Yy-q[0]*(c[3]*X+q[1]*Yy)-q[6]*u-q[4]*Yy-q[5]*(c[3]*X+c[4]*Yy+u),
       dz=Z+c[6]*(Q*m/q[9]-w[i]*m*ng/q[12])-ng*q[14]-q[7]*Z-q[8]*(c[5]*Z+c[6]*w1), r=0*X;
    for(int k=0;k<3;k++){ TT z=o[3*i+k]-s[3*i+k]; r+=z*z; }                  /* saturado: sin la correccion de atraso */
    d[3*i]=siTT(r>0,X,dx); d[3*i+1]=siTT(r>0,Yy,dy); d[3*i+2]=siTT(r>0,Z,dz); } }
static void grupoTT(int q0,int L,int B,int N,int G,const double*p0,const double*e0,const double*h0,const long*J,const double*W0,const double*WP0,double*S,long n,long n0,long cada,double dt,int trap,float*out){
  int m=3*N; TT*M=pide((size_t)(39*N+2*N*G+13*m)*sizeof(TT)),*p=M,*e=p+12*N,*q=e+15*N,*W=q+8*N,*WP=W+N*G,*s=WP+N*G,*a=s+m,*b=a+m,*c=b+m,*d=c+m,*u=d+m,*Y0=u+m;
#define CARGA(X,X0,K) for(int k=0;k<(K);k++) for(int l=0;l<L;l++) ((double*)(X+k))[l]=X0[(size_t)(q0+l)*(K)+k];
#define F(x,y) fTT(N,G,p,e,q,J,W,WP,x,y,Y0)
  CARGA(p,p0,12*N) CARGA(q,h0,8*N) CARGA(W,W0,N*G) CARGA(WP,WP0,N*G) CARGA(s,S,m) if(e0){ CARGA(e,e0,15*N) } else e=0;
  if(trap){ F(s,a); for(int i=0;i<m;i++) b[i]=a[i]; }
  long r=0; for(long t=0;t<=n;t++){
      if(t>=n0&&(t-n0)%cada==0){ for(int i=0;i<m;i++) u[i]=topeTT(s[i],q[8*(i/3)]); for(int l=0;l<L;l++){ float*o=out+((size_t)r*B+q0+l)*m; for(int i=0;i<m;i++)o[i]=(float)((double*)(u+i))[l]; } r++; }
      if(trap){ /* s1 = s + dt/2 (F(s) + F(s1)), como ngspice. Parte de una prediccion y se corrige hasta que no cambie */
        for(int i=0;i<m;i++){ u[i]=s[i]+dt*(1.5*a[i]-.5*b[i]); b[i]=a[i]; }
        for(int k=0;k<60;k++){ F(u,c); double z=0; for(int i=0;i<m;i++){ TT j=s[i]+dt/2*(a[i]+c[i])-u[i]; if(i%3==1) j/=1+dt/2*G*q[8*(i/3)+4]/q[8*(i/3)]; u[i]+=j; for(int l=0;l<L;l++){ double x=fabs(((double*)&j)[l]); if(x>z)z=x; } } if(z<1e-10) break; }
        for(int i=0;i<m;i++){ s[i]=u[i]; a[i]=c[i]; } continue; }
      F(s,a); for(int i=0;i<m;i++)u[i]=s[i]+dt/2*a[i];
      F(u,b); for(int i=0;i<m;i++)u[i]=s[i]+dt/2*b[i];
      F(u,c); for(int i=0;i<m;i++)u[i]=s[i]+dt*c[i];
      F(u,d); for(int i=0;i<m;i++)s[i]+=dt/6*(a[i]+2*b[i]+2*c[i]+d[i]); }
#undef F
  free(M); }
"""
C_FIN = r"""
void simula(int B,int N,int G,const double*p,const double*e,const double*q,const long*J,const double*W,const double*WP,double*S,long n,long n0,long cada,double dt,int trap,
            const double*tab,long nt,double l0,double h,float*out){
  T=tab;nT=nt;L0=l0;H=h; int g=B/ANCHO,tot=g+B%ANCHO;
  #pragma omp parallel for schedule(dynamic)
  for(int k=0;k<tot;k++){ if(k<g) grupoV(k*ANCHO,ANCHO,B,N,G,p,e,q,J,W,WP,S,n,n0,cada,dt,trap,out); else grupoD(g*ANCHO+k-g,1,B,N,G,p,e,q,J,W,WP,S,n,n0,cada,dt,trap,out); } }
"""
C_FUENTE = (C_CAB + C_NUCLEO.replace("TT", "D") + C_NUCLEO.replace("TT", "V") + C_FIN).replace("ANCHO", str(ANCHO))


def _compila():
    gcc = shutil.which("gcc")
    if not gcc or os.environ.get("ROSSLER_MOTOR") == "numpy":
        return None
    d = os.path.join(tempfile.gettempdir(), f"rossler_{os.getuid() if hasattr(os, 'getuid') else 0}"); os.makedirs(d, exist_ok=True)
    so = os.path.join(d, hashlib.md5((C_FUENTE + "v6").encode()).hexdigest() + ".so")
    if not os.path.exists(so):
        c = f"{so}.{os.getpid()}"
        with open(c + ".c", "w") as h:
            h.write(C_FUENTE)
        for op in (["-fopenmp"], []):                       # sin OpenMP funciona igual, en un nucleo
            if not subprocess.run([gcc, "-O3", "-march=native", "-shared", "-fPIC", "-w", *op, c + ".c", "-o", c, "-lm"], capture_output=bool(op)).returncode:
                break
        else:
            return None
        os.replace(c, so)
    return ctypes.CDLL(so)


_lib = _compila()
MOTOR = "C" if _lib else "numpy"
if MOTOR == "numpy" and os.environ.get("ROSSLER_MOTOR") != "numpy":
    print("rossler_rapido: no se pudo compilar el bucle en C; se usa numpy, mucho mas lento, con Runge-Kutta y sin saturacion")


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
    m = re.search(r"(?m)^V1 V\+ 0 ([\d.]+)", texto); p["Vs"] = np.full(N, (float(m.group(1)) if m else 9.0) - CAIDA)
    K = np.zeros((N, N))
    for k in e:
        if k.startswith("Rca_"):
            i, j = map(int, k.split("_")[1:])
            t = f"_{i}_{j}"
            g = e[f"Rsf_{i}"] / e["Rs" + t] / e[f"Rcoup_{i}"]
            K[i - 1, j - 1] += g * e["Rcg" + t] / (e["Rcb" + t] + e["Rcg" + t]) * (1 + e["Rcf" + t] / e["Rca" + t])
            K[i - 1, i - 1] -= g * e["Rcf" + t] / e["Rca" + t]
    return p, K


CAIDA = 1.52                                       # los opamps saturan a 1,52 V de la alimentacion (macromodelo TL082: 7,48 V con 9 V)
# Ganancia por ancho de banda del TL082 de models.lib, en rad/s: gm RD GA / C2. gm sale del par de entrada (JFET: BETA = 270,1u, ISS/2 =
# 97,5u): gm = 2 sqrt(BETA ISS/2) = 324,6 uS, y gm RD = 1,1475. Hasta el 21-12-2026 se usaba GA/C2 (3 MHz), que supone gm RD = 1.
WT = 2 * np.sqrt(270.1e-6 * 97.5e-6) * 3.536e3 * 282.8e-6 / 15e-12
RO_NOM = 150.0                                      # RO1; RO2 queda dentro del lazo que cierra C2
TT, CJ = 20e-9, 4e-12                              # 1N4148: tiempo de transito y capacidad


def banda(P, K, C):
    """Coeficientes del atraso de cada opamp a primer orden en 1/WT (ver C_NUCLEO). Sin parametros ajustados.
    P puede traer gbw_x, gbw_y, gbw_z, gbw_inv, gbw_dio, gbw_acop (ancho de banda relativo al del modelo) y RO por oscilador."""
    d = np.arange(K.shape[1]); Kd = -K[:, d, d]; n = (np.where(d[:, None] == d, 0, K) != 0).sum(2); R = {k: v for k, v in P.items()}; sale = (np.where(d[:, None] == d, 0, K) != 0).sum(1)     # la salida y carga 2k por senal que recibe y 2k por la que envia
    w = lambda q: 1 / WT / P.get("gbw_" + q, 1.0); RO = P.get("RO", RO_NOM)
    lx, lz = 1 + RO * (1 / R["R5"] + 1 / (R["R8"] + R["R9"])), 1 + RO / R["R2"]
    ly = 1 + RO * (1 / R["R4"] + 1 / R["R1"] + (n + sale) / 2e3); li = 1 + RO * (1 / R["R7"] + 1 / R["R6"]); lg = 1 + RO * (1 / R["R11"] + 1 / R["R10"])
    Rt = R["R8"] * R["R9"] / (R["R8"] + R["R9"]) + RS_D; Gc = np.where(n > 0, Kd / np.maximum(n, 1), 0)
    gx = lx * w("x") / C * (1 / R["R1"] + 1 / R["R2"] + 1 / R["R3"]); gy = ly * w("y") / C * (1 / R["R7"] + 1 / R["R13"] + Gc); gz = lz * w("z") / C * (1 / R["R11"] + 1 / R["R12"]); u = np.ones_like(gx)
    return np.stack([li * w("inv") * (1 + R["R6"] / R["R5"] + R["R6"] / R["R4"]), R["R6"] / R["R4"] / R["R7"] / C, gx, lx * w("x"), gy, ly * w("y"), w("acop") * (2 * (1 + 2 * RO / 1e3) + (1 + n) * (1 + RO / 1e3 + RO / R["R7"])),
                     gz, lz * w("z"), VT / Rt, TT * u, CJ * u, VT * u, R["R10"] * lg * w("dio"), 1 / R["R11"] / C], -1).astype(float)


def con_opamps(p, K, d):
    """Opamps con datos propios. d: {dato: {opamp: arreglo (N,)}}; opamp = x, y, z, inv, dio, sum y res (N, N; [i, j] = restador de i para j).
      off   offset (V), ver con_offsets        gbw   ancho de banda relativo (acop = restadores y sumador juntos)
      a0    ganancia de lazo abierto (V/V)      ib    corriente de entrada (A)
      cmrr  1/CMRR con signo, solo en res: los demas tienen In+ en 0 V
      ro    {"": resistencia de salida (ohm)}   vs    {"": tension a la que satura (V)}"""
    p = {k: np.array(v, float) for k, v in p.items()}; K = K.copy(); N = len(K); no = ~np.eye(N, dtype=bool); gr = ((K != 0) & no).sum(1); Gc = np.where(gr > 0, -np.diag(K) / np.maximum(gr, 1), 0)
    if "a0" in d:
        e = {k: 1 / v for k, v in d["a0"].items()}; R = dict(p); Rt = R["R8"] * R["R9"] / (R["R8"] + R["R9"]) + RS_D
        p["R3"] = 1 / (1 / R["R3"] + e["x"] * (1 / R["R1"] + 1 / R["R2"] + 1 / R["R3"])); p["R12"] = 1 / (1 / R["R12"] + e["z"] * (1 / R["R11"] + 1 / R["R12"]))
        p["R13"] = 1 / (1 / R["R13"] + e["y"] * (1 / R["R7"] + 1 / R["R13"] + Gc)); p["R6"] = R["R6"] / (1 + e["inv"] * (1 + R["R6"] / R["R5"] + R["R6"] / R["R4"])); p["R10"] = R["R10"] / (1 + e["dio"] * (1 + R["R10"] / Rt))
        g = 1 - 2 * e["res"]; propio = -(np.where(no & (K != 0), g, 0).sum(1) / np.maximum(gr, 1)) * Gc * gr; K = np.where(no, K * g, 0); K[np.arange(N), np.arange(N)] = propio; K *= (1 - (1 + gr) * e["sum"])[:, None]
    if "cmrr" in d: K = np.where(no, K * (1 + d["cmrr"]["res"]), K)
    if "gbw" in d: p.update({"gbw_" + k: v for k, v in d["gbw"].items()})
    if "ro" in d: p["RO"] = d["ro"][""]
    if "vs" in d: p["Vs"] = d["vs"][""]
    if "off" in d:
        v = dict(d["off"]); r = v.pop("res"); v["res"] = np.stack([np.concatenate([r[i][(K[i] != 0) & no[i]], np.zeros(N)])[:N] for i in range(N)]); p, K = con_offsets(p, K, v)
    if "ib" in d:
        b = d["ib"]; cero = np.zeros(N)
        for k, u in (("ox", b["x"]), ("oy", b["y"] - b["inv"] * p["R6"] / p["R7"]), ("oz", b["z"] - b["dio"] * p["R10"] / p["R11"])): p[k] = p.get(k, cero) + u
        p.setdefault("og", cero)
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


BANDA = os.environ.get("ROSSLER_BANDA", "1") != "0"    # False: opamps infinitamente rapidos (como antes del 19-12-2026)


METODO = os.environ.get("ROSSLER_METODO", "trapecio")  # "trapecio": la regla de ngspice; "rk4": Runge-Kutta, como antes del 21-12-2026


def simular(placas, X0, T, dt=5e-6, guardar_desde=0.0, cada=2, C=1e-9, metodo=None):
    """placas: lista de (p, K), todas con el mismo N. X0: (B, N, 3) voltajes iniciales.
    Devuelve t (M) y X (M, B, N, 3) en simple precision.

    metodo="trapecio" con dt = paso maximo de .tran reproduce tambien el error de paso de ngspice. metodo="rk4" da la solucion sin
    ese error, comparable con ngspice a paso muy fino."""
    metodo = metodo or METODO
    if metodo not in ("trapecio", "rk4"): raise ValueError(metodo)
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
    E = np.ascontiguousarray(banda(P, K, C)) if BANDA else None
    # tension de offset de cada opamp (con_offsets): corrientes constantes en cada integrador
    O = {k: P.get(k, 0.0) for k in ("ox", "oy", "oz", "og")}
    bx, by = O["ox"] / C, O["oy"] / C
    L1 = L1 - O["og"] / VT
    g0 = g0 + O["og"] / P["R11"] / C - O["oz"] / C

    n = int(round(T / dt)); n0 = int(round(guardar_desde / dt)); h = dt / 2
    if _lib:
        # vecinos sin la diagonal: cada restador se satura por separado, y la diagonal (y propia) se reparte entre ellos
        B = K.shape[0]; d = np.arange(N); viz = [[j for j in jj[a] if j != i] for i, a in enumerate(ac)]; G = max(1, max(map(len, viz)))
        J = np.zeros((N, G), int); W = np.zeros((B, N, G)); WP = np.zeros((B, N, G))
        for i, a in enumerate(viz):
            for q, j in enumerate(a): J[i, q] = j; W[:, i, q] = K[:, i, j] / C; WP[:, i, q] = K[:, i, i] / C / len(a)
        Vs = np.broadcast_to(np.asarray(P.get("Vs", 1e9), float), P["R1"].shape); Gc = W.max(2)
        Q = np.stack([Vs, 1 / P["R13"] / C, Vs / P["R7"] / C, Vs / P["R11"] / C, Vs * Gc, -(a12 + a13), 1 / P["R7"] / C + Gc, 1 / P["R11"] / C], -1).astype(float)
        p = np.stack(np.broadcast_arrays(a11, a12, a13, a21, a22, a33, gz, L1, div, g0, bx, by), -1).astype(float).copy()
        S = np.ascontiguousarray(np.array(X0, float)); M = (n - n0) // cada + 1
        out = np.empty((M, B, N, 3), np.float32); W = np.ascontiguousarray(W); J = np.ascontiguousarray(J.astype(ctypes.c_long))
        v = lambda q: q.ctypes.data_as(ctypes.c_void_p); L, D = ctypes.c_long, ctypes.c_double
        _lib.simula(B, N, G, v(p), v(E) if BANDA else None, v(Q), v(J), v(W), v(WP), v(S), L(n), L(n0), L(cada), D(dt), ctypes.c_int(metodo == "trapecio"), v(_w), L(_w.size), D(_L0), D(_H), v(out))
        return (n0 + cada * np.arange(M)) * dt, out

    def f(x, y, z):
        dy = a21 * x + a22 * y + by
        for q in range(grado):
            dy = dy + W[:, :, q] * y[:, J[:, q]]
        w = omega(L1 + div * x); X, Y, Z = a11 * x + a12 * y + a13 * z + bx, dy, a33 * z + gz * w - g0
        if not BANDA: return X, Y, Z
        q = E.transpose(2, 0, 1); u = sum((W[:, :, k] * Y[:, J[:, k]] for k in range(grado)), 0 * Y)       # igual que en C_NUCLEO
        m = 1 / (1 + w); w1 = w * m * div * X; I1 = q[9] * w1; Q = q[10] * I1 + q[11] * q[12] * div * X * m; ng = q[13] * I1
        return (X - q[2] * X - q[3] * (a11 * X + a12 * Y + a13 * Z), Y - q[0] * (a21 * X + q[1] * Y) - q[6] * u - q[4] * Y - q[5] * (a21 * X + a22 * Y + u),
                Z + gz * (Q * m / q[9] - w * m * ng / q[12]) - ng * q[14] - q[7] * Z - q[8] * (a33 * Z + gz * w1))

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
