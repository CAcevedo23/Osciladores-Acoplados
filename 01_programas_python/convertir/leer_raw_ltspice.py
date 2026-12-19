#!/usr/bin/env python3
"""leer_raw_ltspice.py - Lee un archivo .raw de LTspice (transitorio, binario) en Python.
Uso: from leer_raw_ltspice import read_ltspice_raw; info, nombres, datos = read_ltspice_raw("archivo.raw")
      datos[:, 0] = tiempo; datos[:, nombres.index("V(x1)")] = señal."""
import numpy as np
def read_ltspice_raw(path):
    b=open(path,'rb').read()
    # cabecera en UTF-16LE hasta "Binary:\n"
    key='Binary:\n'.encode('utf-16-le'); i=b.index(key); hdr=b[:i].decode('utf-16-le'); data=b[i+len(key):]
    lines=hdr.splitlines(); info={}; vars_=[]
    k=0
    while k<len(lines):
        l=lines[k]
        if l.startswith('Variables:'):
            k+=1
            while k<len(lines) and lines[k].startswith(('\t',' ')):
                p=lines[k].split(); vars_.append(p[1]); k+=1
            continue
        if ':' in l:
            a,v=l.split(':',1); info[a.strip()]=v.strip()
        k+=1
    nv=int(info['No. Variables']); npnt=int(info['No. Points']); flags=info.get('Flags','')
    if 'double' in flags:
        arr=np.frombuffer(data,dtype='<f8',count=nv*npnt).reshape(npnt,nv)
    else:
        rec=np.dtype([('t','<f8')]+[(f'v{j}','<f4') for j in range(nv-1)])
        a=np.frombuffer(data,dtype=rec,count=npnt)
        arr=np.column_stack([a['t']]+[a[f'v{j}'] for j in range(nv-1)])
    arr[:,0]=np.abs(arr[:,0])   # LTspice marca algunos tiempos con signo negativo
    return info,vars_,arr
