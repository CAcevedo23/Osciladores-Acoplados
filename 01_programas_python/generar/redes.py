#!/usr/bin/env python3
"""
redes.py - Las redes del proyecto, con nombre. Un solo lugar para las conexiones que usan todos los programas nuevos.

'a-b' = en ambos sentidos; 'a>b' = b recibe la senal de a (la misma notacion de gen_ring.py --topology).

  5    corregida el 21-12-2026: el lazo 1>2>4>3>1 y el centro 5 en ambos sentidos con 1 y 2, MAS 5>3 y 5>4 en un solo sentido
  6u   digrafo C2xA4 de seis nodos: cada oscilador i envia a i+1 y a i-2. Todas las flechas en un solo sentido
  6b   las mismas doce parejas de 6u, cada una en ambos sentidos
  5_anterior, 6_anillo   las que se usaron hasta el 20-12-2026, para poder repetir resultados
"""
REDES = {
    "2": (2, "1-2"),
    "3": (3, "1-2,1-3,2-3"),
    "4": (4, "1-2,2-4,4-3,3-1"),
    "5": (5, "1>2,2>4,4>3,3>1,1-5,2-5,5>3,5>4"),
    "6u": (6, "1>2,2>3,3>4,4>5,5>6,6>1,1>5,2>6,3>1,4>2,5>3,6>4"),
    "6b": (6, "1-2,2-3,3-4,4-5,5-6,6-1,1-5,2-6,3-1,4-2,5-3,6-4"),
    "5_anterior": (5, "1>2,2>4,4>3,3>1,1-5,2-5"),
    "6_anillo": (6, "1-2,2-3,3-4,4-5,5-6,6-1"),
}
