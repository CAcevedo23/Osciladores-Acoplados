#!/usr/bin/env python3
"""
gen_ring.py - Generador de netlists ngspice para N osciladores de Rössler acoplados
(circuito de Heagy, Carroll y Pecora 1994; misma celda que roessler_with_coupler2.asc).

Cada oscilador i tiene:
  - el núcleo x, y, z (4 integradores/inversores + diodo), con R4 = resistencia de control;
  - un restador por cada vecino j: c_ij = y_j - y_i;
  - un sumador inversor s_i = -sum_j c_ij, inyectado al integrador de y por R_coupling.
  Resultado: dy_i/dt  ∝  ... + (1 / Rc C) * sum_j (y_j - y_i)   (acoplamiento difusivo)

Topologías: ring (vecinos i-1 e i+1, como en HCP 1994; para N=3 coincide con
todos-con-todos, que es el .asc original) o all (todos con todos).

El netlist es plano: los componentes se llaman <nombre>_<i> (p. ej. R4_3, C2_5),
lo que deja cada resistencia accesible para barridos y Monte Carlo.

Ejemplos:
  python gen_ring.py -N 5 -o ring5.cir
  python gen_ring.py -N 6 --R4 43k --Rc 50Meg --tstop 0.5 -o ring6.cir
  python gen_ring.py -N 3 --R4 43k,41k,40k --coupler original -o ring3_orig.cir
"""
import argparse
import random


def fmt_list(s, n, name):
    v = [t.strip() for t in str(s).split(",")]
    if len(v) == 1:
        v = v * n
    if len(v) != n:
        raise SystemExit(f"--{name}: se esperaban 1 o {n} valores, llegaron {len(v)}")
    return v


def parse_graph(spec, n):
    """Conexiones escritas a mano. 'a-b' = en ambos sentidos; 'a>b' = b recibe la señal de a
    (a no recibe la de b). Ej.: "1>2,2>4,4>3,3>1,1-5,2-5". Devuelve {i: [fuentes de i]}."""
    src = {i: [] for i in range(1, n + 1)}
    for e in spec.replace(" ", "").split(","):
        if not e:
            continue
        if "-" in e:
            a, b = map(int, e.split("-")); pairs = [(a, b), (b, a)]
        elif ">" in e:
            a, b = map(int, e.split(">")); pairs = [(a, b)]
        else:
            raise SystemExit(f"Conexión no válida: '{e}' (usa 'a-b' o 'a>b')")
        for a, b in pairs:
            if not (1 <= a <= n and 1 <= b <= n) or a == b:
                raise SystemExit(f"Conexión fuera de rango: '{e}' (N={n})")
            if a not in src[b]:
                src[b].append(a)
    return src


def neighbors(i, n, topology):
    """Osciladores cuya señal y recibe el oscilador i (índices 1..n), sin repetir.
    topology: 'ring' (i-1 e i+1), 'all' (todos) o una lista de conexiones (ver parse_graph)."""
    if n == 1:
        return []
    if topology == "ring":
        nb = [(i - 2) % n + 1, i % n + 1]       # i-1, i+1
    elif topology == "all":
        nb = [j for j in range(1, n + 1) if j != i]
    else:
        return parse_graph(topology, n)[i]
    out = []
    for j in nb:
        if j != i and j not in out:
            out.append(j)
    return out


UNIDADES = {"meg": 1e6, "g": 1e9, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}


def a_ohm(v):
    """'200k' -> 200000.0, '50Meg' -> 5e7."""
    t = str(v).strip().lower()
    for suf in ("meg", "g", "k", "m", "u", "n", "p"):
        if t.endswith(suf):
            return float(t[: -len(suf)]) * UNIDADES[suf]
    return float(t)


def con_tol(nominal, p):
    """Valor de una resistencia con tolerancia (Monte Carlo): normal con 3 sigma = tol.
    Sin --tol devuelve el valor nominal tal cual."""
    tol = p.get("_tol", 0)
    if not tol:
        return nominal
    f = 1 + p["_rng"].gauss(0, tol / 3)
    if str(nominal).startswith("{"):                # parámetro (p. ej. {Rcval}): se multiplica
        return "{" + nominal.strip("{}") + f"*{f:.6f}" + "}"
    return f"{a_ohm(nominal) * f:.6g}"


def cell(i, R4, Rc, nbrs, coupler, p):
    """Netlist de un oscilador. p = diccionario de valores nominales.
    Con Monte Carlo (p['_tol'] > 0) cada resistencia fija recibe su propio valor sorteado;
    R4 (el potenciómetro, ajustado a mano) queda tal cual."""
    T = lambda v: con_tol(v, p)
    s = [f"* ---------------- oscilador {i}  (R4 = {R4}, Rc = {Rc}) ----------------"]
    # integrador x:  x' = -(y/R1 + z/R2 + x/R3)/C1
    s += [f"XUx_{i} 0 nx_{i} V+ V- x{i} {p['opamp']}",
          f"R1_{i} nx_{i} y{i} {T(p['R1'])}",
          f"R2_{i} nx_{i} z{i} {T(p['R2'])}",
          f"R3_{i} x{i} nx_{i} {T(p['R3'])}",
          f"C1_{i} x{i} nx_{i} {p['C']}"]
    # inversor: inv = -(x*R6/R5 + y*R6/R4)
    s += [f"XU8_{i} 0 ninv_{i} V+ V- inv_{i} {p['opamp']}",
          f"R5_{i} ninv_{i} x{i} {T(p['R5'])}",
          f"R4_{i} ninv_{i} y{i} {R4}",
          f"R6_{i} inv_{i} ninv_{i} {T(p['R6'])}"]
    # integrador y (+ entrada de acoplamiento)
    s += [f"XUy_{i} 0 ny_{i} V+ V- y{i} {p['opamp']}",
          f"R7_{i} ny_{i} inv_{i} {T(p['R7'])}",
          f"R13_{i} y{i} ny_{i} {T(p['R13'])}",
          f"C2_{i} y{i} ny_{i} {p['C']}"]
    # no linealidad (diodo) e integrador z
    s += [f"R8_{i} x{i} nd_{i} {T(p['R8'])}",
          f"R9_{i} nd_{i} 0 {T(p['R9'])}",
          f"D1_{i} nd_{i} ng_{i} {p['diode']}",
          f"XU4_{i} 0 ng_{i} V+ V- g_{i} {p['opamp']}",
          f"R10_{i} g_{i} ng_{i} {T(p['R10'])}",
          f"XUz_{i} 0 nz_{i} V+ V- z{i} {p['opamp']}",
          f"R11_{i} nz_{i} g_{i} {T(p['R11'])}",
          f"R12_{i} z{i} nz_{i} {T(p['R12'])}",
          f"C3_{i} z{i} nz_{i} {p['C']}"]
    if not nbrs:
        return s
    # restadores c_ij = y_j - y_i
    for j in nbrs:
        t = f"{i}_{j}"
        fb_node = f"cm_{t}" if coupler == "fixed" else f"cp_{t}"   # original: realimentación a In+
        s += [f"XUc_{t} cp_{t} cm_{t} V+ V- c_{t} {p['opamp']}",
              f"Rca_{t} cm_{t} y{i} {T(p['Rk'])}",
              f"Rcf_{t} c_{t} {fb_node} {T(p['Rk'])}",
              f"Rcb_{t} cp_{t} y{j} {T(p['Rk'])}",
              f"Rcg_{t} cp_{t} 0 {T(p['Rk'])}"]
    # sumador inversor s_i = -sum c_ij  e inyección en el integrador y
    s += [f"XUs_{i} 0 ns_{i} V+ V- s_{i} {p['opamp']}",
          f"Rsf_{i} s_{i} ns_{i} {T(p['Rk'])}"]
    for j in nbrs:
        s.append(f"Rs_{i}_{j} ns_{i} c_{i}_{j} {T(p['Rk'])}")
    s.append(f"Rcoup_{i} ny_{i} s_{i} {T(Rc)}")
    return s


DEFAULTS = dict(R1="200k", R2="100k", R3="2000k", R5="10k", R6="10k", R7="100k",
                R8="10k", R9="68k", R10="150k", R11="100k", R12="100k", R13="5000k",
                C="1n", Rk="1k", opamp="TL082", diode="1N4148")


def control_single(t0, tstop, outdat, resumen, sweep_param, sweep_values, save_last):
    """Un solo oscilador: no hay sincronización que medir. Frecuencia, amplitud y gráficos."""
    L = [".control", "set nomoremode", "set wr_singlescale", "set wr_vecnames", "option numdgt=7",
         f"set lista = ( {' '.join(sweep_values)} )",
         f"let tini = {t0}", f"let tfin = {0.999*float(tstop):g}",
         f"echo \"=== Resumen: 1 oscilador, barrido de {sweep_param} ===\" > {resumen}",
         "set tabla = ( )", "let corrida = 0",
         "foreach valor $lista",
         f"  alterparam {sweep_param} = $valor", "  reset",
         "  if corrida > 0", "    destroy all", "  end",
         "  run", "  let corrida = corrida + 1",
         "  meas tran ta when v(x1)=0 rise=2 td=$&tini",
         "  meas tran tb when v(x1)=0 rise=102 td=$&tini",
         "  let f1 = 100/(tb-ta)",
         "  meas tran xmax max v(x1) from=$&tini to=$&tfin",
         "  meas tran xmin min v(x1) from=$&tini to=$&tfin",
         "  meas tran ymax max v(y1) from=$&tini to=$&tfin",
         "  meas tran zmax max v(z1) from=$&tini to=$&tfin",
         "  echo",
         f"  echo \"------------- {sweep_param} = $valor -------------\"",
         "  echo \"Frecuencia (Hz):\" $&f1",
         "  echo \"x entre\" $&xmin \"y\" $&xmax \"V;  max y =\" $&ymax \"V;  max z =\" $&zmax \"V\"",
         f"  echo \"{sweep_param}=$valor  f=$&f1  xmin=$&xmin  xmax=$&xmax  ymax=$&ymax  zmax=$&zmax\" >> {resumen}",
         f"  set tabla = ( $tabla \"{sweep_param}=$valor  f=$&f1  xmax=$&xmax  zmax=$&zmax\" )",
         "end", "echo", f"echo \"=============== RESUMEN (tambien en {resumen}) ===============\"",
         "foreach fila $tabla", "  echo $fila", "end", ""]
    if outdat and save_last:
        # igual que con N > 1: solo los últimos save_last segundos, a paso uniforme
        L += [f"* ---- datos: solo los últimos {save_last} s, a paso uniforme",
              "set ptran = $curplot", "linearize v(x1) v(y1) v(z1)", "set plin = $curplot",
              "let dtl = time[1] - time[0]", "let n2 = length(time) - 1",
              f"let n1 = n2 - floor({save_last}/dtl)", "set i1 = \"$&n1\"", "set i2 = \"$&n2\"",
              "setplot new", "let tiempo = {$plin}.time[{$i1},{$i2}]"]
        L += [f"let {v}1 = {{$plin}}.v({v}1)[{{$i1}},{{$i2}}]" for v in "xyz"]
        L += ["setscale tiempo", f"wrdata {outdat} x1 y1 z1", "setplot $ptran", ""]
    elif outdat:
        L += [f"wrdata {outdat} v(x1) v(y1) v(z1)", ""]
    L += ["if $?batchmode", "  echo \"(modo batch: sin graficos)\"", "else",
          "  let tw = tfin - 0.01",
          "  plot v(x1) v(y1) v(z1) xlimit $&tw $&tfin title 'x, y, z: ultimos 10 ms'",
          "  plot v(y1) vs v(x1) retraceplot title 'Diagrama de fase x-y'",
          "end", ".endc"]
    return L


def suma(var, terminos, ind="  ", trozo=100, sufijo=""):
    """let var = (t1 + t2 + ...) en trozos de 'trozo' términos.
    ngspice no evalúa una línea de control de más de ~1000 palabras ("no such variable"),
    lo que rompía las métricas desde N ~ 167. Partida en trozos funciona para cualquier N."""
    terminos = list(terminos)
    if len(terminos) <= trozo:
        return [f"{ind}let {var} = ({' + '.join(terminos)}){sufijo}"]
    L = [f"{ind}let {var} = 0"]
    for k in range(0, len(terminos), trozo):
        L.append(f"{ind}let {var} = {var} + ({' + '.join(terminos[k:k + trozo])})")
    if sufijo:
        L.append(f"{ind}let {var} = {var}{sufijo}")
    return L


def control_block(N, pairs, sweep_param, sweep_values, t0, tstop, ncic, outdat, resumen="resumen.txt", save_last=None):
    """Bloque .control con mediciones espacio-temporales en lenguaje nativo de ngspice."""
    np_ = len(pairs)
    if np_ == 0:
        return control_single(t0, tstop, outdat, resumen, sweep_param, sweep_values, save_last)
    L = [".control",
         "set nomoremode",
         "set wr_singlescale", "set wr_vecnames", "option numdgt=7",
         "",
         "* ===================== PARÁMETROS DE LA CORRIDA (editables) =====================",
         f"* Lista de valores de {sweep_param} a simular. Un solo valor = una corrida;",
         f"* varios valores = barrido. Ejemplo: set lista = ( 46k 43k 40k 37k 35k )",
         f"set lista = ( {' '.join(sweep_values)} )",
         "* tini: inicio de la ventana de medición (descarta el transitorio)",
         f"let tini = {t0}",
         "* tfin: fin de la ventana (un poco antes de tstop)",
         f"let tfin = {0.999*float(tstop):g}",
         "* ncic: ciclos usados para medir fases",
         f"let ncic = {ncic}",
         "let mypi = 3.14159265",
         "",
         "echo",
         f"echo \"=== Resumen: N={N}  barrido de {sweep_param} ===\" > {resumen}",
         "let corrida = 0",
         "set tabla = ( )",
         "foreach valor $lista",
         f"  alterparam {sweep_param} = $valor",
         "  reset",
         "  if corrida > 0",
         "    destroy all",
         "  end",
         "  run",
         "  let corrida = corrida + 1",
         "",
         "  * ---- 1) frecuencia media de cada oscilador: 100 cruces de x_i por cero (subida)"]
    L += ["  * estimación de cuántos ciclos caben en la ventana (con margen del 10%)",
          "  meas tran tq0 when v(x1)=0 rise=1 td=$&tini",
          "  meas tran tq1 when v(x1)=0 rise=11 td=$&tini",
          "  let ncyc = floor(0.9*(tfin-tini)/((tq1-tq0)/10))",
          "  let paso = floor((ncyc-2)/ncic)",
          "  if paso < 1",
          "    let paso = 1",
          "  end"]
    for i in range(1, N + 1):
        L += [f"  meas tran ta{i} when v(x{i})=0 rise=1 td=$&tini",
              f"  meas tran tb{i} when v(x{i})=0 rise=$&ncyc td=$&tini",
              f"  let per{i} = (tb{i}-ta{i})/(ncyc-1)",
              f"  let f{i} = 1/per{i}"]
    L += ["", "  * ---- 2) amplitud RMS del atractor (sin la media), A"]
    terms = []
    for i in range(1, N + 1):
        for v in "xyz":
            L += [f"  meas tran av_{v}{i} avg v({v}{i}) from=$&tini to=$&tfin",
                  f"  meas tran rm_{v}{i} rms v({v}{i}) from=$&tini to=$&tfin"]
            terms.append(f"rm_{v}{i}^2-av_{v}{i}^2")
    L += suma("A2", terms) + [f"  let A = sqrt(A2/{N})"]
    L += ["", "  * ---- 3) error de sincronización entre vecinos: e_ij(t) = |X_i - X_j|, X=(x,y,z)"]
    for (i, j) in pairs:
        L += [f"  let e_{i}_{j} = sqrt((v(x{i})-v(x{j}))^2+(v(y{i})-v(y{j}))^2+(v(z{i})-v(z{j}))^2)",
              f"  meas tran Em_{i}_{j} avg e_{i}_{j} from=$&tini to=$&tfin"]
    L += suma("Et", (f"e_{i}_{j}" for i, j in pairs), sufijo=f"/{np_}")
    L += suma("EA", (f"Em_{i}_{j}" for i, j in pairs), sufijo=f"/{np_}/A")
    L += ["",
          "  * ---- 4) fases. En cada cruce por cero de x1 (fase de referencia = 0) se busca el",
          "  *      siguiente cruce de x_j: phi_j = -2*pi*(t_j - t_ref)/T_j. Los ncic cruces",
          "  *      de referencia se reparten en toda la ventana.",
          "  *      Con eso: PLV y desfase medio por par de vecinos, y orden de Kuramoto R.",
          "  let rsum = 0"]
    for (i, j) in pairs:
        L += [f"  let c_{i}_{j} = 0", f"  let s_{i}_{j} = 0"]
    L += ["  let k = 1", "  while k <= ncic",
          "    let rk = 1 + (k-1)*paso",
          "    meas tran tref when v(x1)=0 rise=$&rk td=$&tini",
          "    let ph1 = 0"]
    for j in range(2, N + 1):
        L += [f"    meas tran tc{j} when v(x{j})=0 rise=1 td=$&tref",
              f"    let ph{j} = -2*mypi*(tc{j}-tref)/per{j}"]
    L += suma("rc", (f"cos(ph{j})" for j in range(1, N + 1)), ind="    ")
    L += suma("rs", (f"sin(ph{j})" for j in range(1, N + 1)), ind="    ")
    L += [f"    let rsum = rsum + sqrt(rc^2+rs^2)/{N}"]
    for (i, j) in pairs:
        L += [f"    let c_{i}_{j} = c_{i}_{j} + cos(ph{j}-ph{i})",
              f"    let s_{i}_{j} = s_{i}_{j} + sin(ph{j}-ph{i})"]
    L += ["    let k = k + 1", "  end", "  let R = rsum/ncic"]
    for (i, j) in pairs:
        L += [f"  let plv_{i}_{j} = sqrt(c_{i}_{j}^2+s_{i}_{j}^2)/ncic",
              f"  let dphi_{i}_{j} = atan(s_{i}_{j}/(c_{i}_{j}+1e-30))",
              f"  if c_{i}_{j} < 0",
              f"    if s_{i}_{j} >= 0",
              f"      let dphi_{i}_{j} = dphi_{i}_{j} + mypi",
              "    else",
              f"      let dphi_{i}_{j} = dphi_{i}_{j} - mypi",
              "    end",
              "  end"]
    L += ["", "  * ---- 5) resumen de esta corrida",
          f"  let fv = unitvec({N})"]
    for i in range(1, N + 1):
        L.append(f"  let fv[{i-1}] = f{i}")
    L += [f"  let pv = unitvec({np_})"]
    for k, (i, j) in enumerate(pairs):
        L.append(f"  let pv[{k}] = plv_{i}_{j}")
    L += ["  let fmax = vecmax(fv)", "  let fmin = vecmin(fv)", "  let df = fmax - fmin",
          "  let plvmin = vecmin(pv)",
          "  echo",
          f"  echo \"------------- {sweep_param} = $valor -------------\"",
          "  echo \"Frecuencias (Hz):\" $&fv",
          "  echo \"Dispersion de frecuencias df (Hz):\" $&df",
          "  echo \"Amplitud RMS A (V):\" $&A",
          "  echo \"Error de sincronizacion E/A:\" $&EA",
          "  echo \"Orden de Kuramoto R:\" $&R"]
    for (i, j) in pairs:
        L.append(f"  echo \"Par {i}-{j}:  PLV =\" $&plv_{i}_{j} \"  desfase (rad) =\" $&dphi_{i}_{j}")
    L += ["  if EA < 0.05",
          "    echo \"=> REGIMEN: sincronizacion completa\"",
          "    set regimen = sincronizacion_completa",
          "  else",
          "    if plvmin > 0.95",
          "      echo \"=> REGIMEN: enganche de fase (misma frecuencia, desfases fijos)\"",
          "      set regimen = enganche_de_fase",
          "    else",
          "      echo \"=> REGIMEN: sin sincronia (las fases se deslizan)\"",
          "      set regimen = sin_sincronia",
          "    end",
          "  end",
          f"  echo \"{sweep_param}=$valor  E/A=$&EA  R=$&R  PLVmin=$&plvmin  df=$&df  $regimen\" >> {resumen}",
          f"  set tabla = ( $tabla \"{sweep_param}=$valor  E/A=$&EA  R=$&R  PLVmin=$&plvmin  df=$&df  $regimen\" )",
          "end",
          "",
          "echo",
          f"echo \"=============== RESUMEN (tambien en {resumen}) ===============\"",
          "foreach fila $tabla",
          "  echo $fila",
          "end",
          ""]
    if outdat:
        vecs = " ".join(f"v(x{i}) v(y{i}) v(z{i})" for i in range(1, N + 1))
        if save_last:
            # Simulación larga: se mide sobre toda la ventana, pero el .dat guarda solo los
            # últimos save_last segundos, remuestreados a paso uniforme (archivo mucho más chico).
            names = " ".join(f"x{i} y{i} z{i}" for i in range(1, N + 1))
            L += [f"* ---- datos de la última corrida: solo los últimos {save_last} s, a paso uniforme",
                  "set ptran = $curplot",
                  # sin lista: con más de ~1000 señales en la línea, ngspice no hace nada y no avisa
                  "linearize",
                  "set plin = $curplot",
                  "let dtl = time[1] - time[0]",
                  f"let n2 = length(time) - 1",
                  f"let n1 = n2 - floor({save_last}/dtl)",
                  "set i1 = \"$&n1\"",
                  "set i2 = \"$&n2\"",
                  "setplot new",
                  "let tiempo = {$plin}.time[{$i1},{$i2}]"]
            for i in range(1, N + 1):
                for v in "xyz":
                    L.append(f"let {v}{i} = {{$plin}}.v({v}{i})[{{$i1}},{{$i2}}]")
            L += ["setscale tiempo",
                  f"wrdata {outdat} {names}",
                  "setplot $ptran", ""]
        else:
            L += ["* ---- datos de la última corrida (para Python o Excel)",
                  f"wrdata {outdat} {vecs}", ""]
    off = " ".join(f"v(y{i})+{1.2*(i-1):.1f}" for i in range(1, N + 1))
    L += ["* ---- gráficos de la última corrida (solo en modo interactivo)",
          "if $?batchmode",
          "  echo \"(modo batch: sin graficos)\"",
          "else",
          "  let tw = tfin - 0.02",
          f"  plot {off} xlimit $&tw $&tfin ylimit -0.8 {1.2*(N-1)+0.6:.1f} title 'Espacio-tiempo: y_i(t) desplazadas 1.2 V (osc 1 abajo)'",
          "  let EAmedia = Et*0 + EA",
          "  plot Et/A EAmedia xlimit $&tw $&tfin title 'Error de sincronizacion E(t)/A, ultimos 20 ms (azul = promedio)'",
          "  plot v(y1) vs v(x1) retraceplot title 'Diagrama de fase osc 1'",
          "end",
          ".endc"]
    return L


def build(N, R4="43k", Rc="50Meg", topology="ring", coupler="fixed", tstop="1",
          tstart="0", tmax="10u", seed=1, ic_amp=0.1, models="models.lib",
          outdat=None, vsupply=9, extra=None, sweep="R4", t0=None, ncic=50, save_last="auto",
          tol=0.0, mc_seed=None):
    p = dict(DEFAULTS, **(extra or {}))
    if tol:
        p["_tol"] = tol
        p["_rng"] = random.Random(mc_seed)
    R4s = fmt_list(R4, N, "R4")
    Rcs = fmt_list(Rc, N, "Rc")
    # Si R4 o Rc son iguales para todos, se usan parámetros (.param) editables
    r4_uniform = len(set(R4s)) == 1
    rc_uniform = len(set(Rcs)) == 1
    R4node = ["{R4val}"] * N if r4_uniform else R4s
    Rcnode = ["{Rcval}"] * N if rc_uniform else Rcs
    rng = random.Random(seed)
    kind_txt = "Anillo" if topology == "ring" else ("Red todos-con-todos" if topology == "all" else "Red")
    L = [f"* {kind_txt} de {N} osciladores de Rössler (HCP 1994) - generado por gen_ring.py",
         f"* topologia={topology} acoplador={coupler} R4={','.join(R4s)} Rc={','.join(Rcs)} seed={seed} alimentacion=+-{vsupply} V",
         *([f"* Monte Carlo: tolerancia {tol * 100:g} % (3 sigma) en todas las resistencias fijas, R4 fija, mc_seed={mc_seed}"] if tol else []),
         "*",
         "* Para cambiar valores: edita las líneas .param, o la lista del bloque .control",
         "* (barrido con alterparam). Uso:  ngspice este_archivo.cir",
         ""]
    L.append(f".param R4val={R4s[0] if r4_uniform else '43k'}   $ resistencia de control (si es igual en todos)")
    L.append(f".param Rcval={Rcs[0] if rc_uniform else '50Meg'}   $ resistencia de acoplamiento")
    L += [f"V1 V+ 0 {vsupply}", f"V2 0 V- {vsupply}", ""]
    for i in range(1, N + 1):
        L += cell(i, R4node[i - 1], Rcnode[i - 1], neighbors(i, N, topology), coupler, p) + [""]
    L.append(f".include {models}")
    # Las entradas inversoras de los integradores (nx, ny, nz) también se fijan en 0 V:
    # si no, el punto de operación deja el capacitor cargado con otra tensión y la
    # salida salta (hasta ~ -6 V) apenas empieza la simulación.
    for i in range(1, N + 1):
        x, y = (ic_amp * (1 + 0.5 * rng.uniform(-1, 1)) for _ in range(2))
        L.append(f".ic V(x{i})={x:.4f} V(y{i})={y:.4f} V(z{i})={ic_amp:.4f} V(nx_{i})=0 V(ny_{i})=0 V(nz_{i})=0")
    tstop_f = float(tstop)
    t0 = t0 if t0 is not None else round(0.2 * tstop_f, 6)
    if float(tstart) == 0:
        tstart = f"{0.9 * t0:g}"   # no se guarda el transitorio (gráficos y datos más limpios)
    L.append(f".tran {tmax} {tstop} {tstart} {tmax}")
    L.append(".save " + " ".join(f"v(x{i}) v(y{i}) v(z{i})" for i in range(1, N + 1)))
    pairs = sorted({tuple(sorted((i, j))) for i in range(1, N + 1) for j in neighbors(i, N, topology)})
    sp = {"R4": "R4val", "Rc": "Rcval"}[sweep]
    if sweep == "R4" and not r4_uniform:
        raise SystemExit("Para barrer R4 con alterparam, R4 debe ser igual en todos (o usa --sweep Rc)")
    if sweep == "Rc" and not rc_uniform:
        raise SystemExit("Para barrer Rc, Rc debe ser igual en todos")
    val = R4s[0] if sweep == "R4" else Rcs[0]
    tstop_f = float(tstop)
    t0 = t0 if t0 is not None else round(0.2 * tstop_f, 6)
    res = (outdat.rsplit(".", 1)[0] if outdat else f"ring{N}") + "_resumen.txt"
    if save_last == "auto":
        save_last = 1 if tstop_f > 2 else None   # simulaciones largas: solo el último segundo
    L += control_block(N, pairs, sp, [val], t0, tstop, ncic, outdat, res, save_last)
    L.append(".end")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-N", type=int, required=True)
    ap.add_argument("--R4", default="43k", help="un valor o lista separada por comas (uno por oscilador)")
    ap.add_argument("--Rc", default="50Meg", help="resistencia de acoplamiento; un valor o lista")
    ap.add_argument("--topology", default="ring",
                    help="ring | all | lista de conexiones: 'a-b' en ambos sentidos, 'a>b' (b recibe de a). "
                         "Ej.: --topology \"1>2,2>4,4>3,3>1,1-5,2-5\"")
    ap.add_argument("--vcc", type=float, default=9, help="alimentación ±V de los opamps (original: 9; circuitos reales: 15)")
    ap.add_argument("--coupler", choices=["fixed", "original"], default="fixed",
                    help="fixed: restador correcto; original: como está dibujado en el .asc (realimentación a In+)")
    ap.add_argument("--tstop", default="1")
    ap.add_argument("--tstart", default="0", help="desde cuándo guardar datos (s); 0 = 90%% de t0")
    ap.add_argument("--t0", type=float, default=None, help="inicio de la ventana de medición (por defecto 20%% de tstop)")
    ap.add_argument("--ncic", type=int, default=50, help="ciclos usados para medir fases")
    ap.add_argument("--sweep", choices=["R4", "Rc"], default="R4", help="parámetro que recorre la lista del .control")
    ap.add_argument("--guardar-ultimos", type=float, default=None,
                    help="segundos finales que se escriben en el .dat (por defecto: todo si tstop <= 2 s; 1 s si es más largo)")
    ap.add_argument("--tmax", default="10u")
    ap.add_argument("--seed", type=int, default=1, help="semilla de las condiciones iniciales")
    ap.add_argument("--tol", default="0", help="Monte Carlo: tolerancia de las resistencias fijas, p. ej. 1%% o 0.01 (3 sigma). R4 no se sortea")
    ap.add_argument("--mc-seed", type=int, default=None, help="semilla del sorteo de resistencias (una por circuito)")
    ap.add_argument("--models", default="../models.lib", help="ruta a models.lib vista desde la carpeta donde se correrá ngspice")
    ap.add_argument("--dat", default=None, help="archivo de datos (por defecto: nombre del netlist con .dat)")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    import os
    # Por defecto, los datos quedan junto al netlist con el mismo nombre (.dat).
    # Las rutas dentro del netlist son relativas a la carpeta desde donde se ejecuta ngspice.
    dat = a.dat or os.path.splitext(os.path.basename(a.out))[0] + ".dat"
    net = build(a.N, a.R4, a.Rc, a.topology, a.coupler, a.tstop, a.tstart, a.tmax,
                seed=a.seed, models=a.models, outdat=dat, vsupply=f"{a.vcc:g}", sweep=a.sweep, t0=a.t0, ncic=a.ncic,
                save_last=a.guardar_ultimos if a.guardar_ultimos else "auto",
                tol=float(a.tol.rstrip("%")) / (100 if a.tol.endswith("%") else 1), mc_seed=a.mc_seed)
    open(a.out, "w").write(net)
    print(f"{a.out}: {a.N} osciladores, {net.count(chr(10)+'X')} opamps")


if __name__ == "__main__":
    main()
