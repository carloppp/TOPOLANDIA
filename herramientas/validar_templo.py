"""Revisa el Templo: fugas y recorrido desde la entrada hasta las dos alas y la Cripta."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import templo as T  # noqa: E402

r = T.construir()
W, OY = r.W, r.OY
hueco = (W == r.AIRE) | (W == r.AGUA)
ter = W == 0
fug = 0
for ax in range(3):
    for d in (1, -1):
        m = hueco & np.roll(ter, d, axis=ax)
        ys = np.argwhere(m)[:, 1] - OY
        fug += int((ys < -3).sum())
print("fugas bajo tierra:", fug)
pasos = r.pasos()
print("pasos:", len(pasos), " comandos:", sum(len(p) for p in pasos))
# Recorrido: desde la puerta del frontón, por aire o agua (6 vecinos), ¿se llega al fondo del Atrio y a la reja?
from collections import deque  # noqa: E402

hueco_o_paso = hueco | np.vectorize(lambda n: "ladder" in n or "kelp" in n or "roots" in n and "mangrove_roots" not in n)(
    np.array(r.PAL, dtype=object))[W]
# Para validar el recorrido final, los sellos de progreso se consideran abiertos.
SELLOS = T.SELLOS_CRIPTA + [T.SELLO_GUARDIAN, T.ENTRADA] + list(T.SELLOS_NIVEL.values())
base_paso = hueco_o_paso.copy()
for x1, y1, z1, x2, y2, z2 in SELLOS:
    hueco_o_paso[x1 + r.OX:x2 + r.OX + 1, y1 + r.OY:y2 + r.OY + 1, z1 + r.OZ:z2 + r.OZ + 1] = True
ini = (T.INICIO[0] + r.OX, T.INICIO[1] + r.OY, T.INICIO[2] + r.OZ)


def recorrer(paso):
    vis = np.zeros(W.shape, dtype=bool)
    vis[ini] = True
    q = deque([ini])
    while q:
        i, j, k = q.popleft()
        for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            a, b, c = i + di, j + dj, k + dk
            if 0 <= a < W.shape[0] and 0 <= b < W.shape[1] and 0 <= c < W.shape[2] and not vis[a, b, c] and paso[a, b, c]:
                vis[a, b, c] = True
                q.append((a, b, c))
    return vis


def nivel_alcanzable(vis, nombre):
    x, y, z, *_resto = T.NIVELES_PROFUNDOS[nombre]
    return any(vis[x + dx + r.OX, y + 1 + r.OY, z + dz + r.OZ]
               for dx in range(-20, 21) for dz in range(-20, 21)
               if 0 <= x + dx + r.OX < W.shape[0] and 0 <= z + dz + r.OZ < W.shape[2])


vis = recorrer(hueco_o_paso)
atrio = vis[T.A_CX + r.OX, T.A_PISO + 1 + r.OY, T.A_CZ + 6 + r.OZ]
reja = vis[0 + r.OX, T.A_PISO + 1 + r.OY, T.REJA_Z - 1 + r.OZ]
print("Atrio alcanzable:", "si" if atrio else "NO", " reja alcanzable:", "si" if reja else "NO")
zonas = {
    "Galeria": T.GALERIA[:3],
    "Ala Hundida": T.ALAS["hundida"][:3],
    "Ala Seca": T.ALAS["seca"][:3],
    "Cripta": T.CRIPTA[:3],
}
for nombre, (x, y, z) in zonas.items():
    ok = vis[x + r.OX, y + 1 + r.OY, z + r.OZ]
    print(f"{nombre} alcanzable:", "si" if ok else "NO")
for nombre in T.NIVELES_PROFUNDOS:
    print(f"Nivel {nombre} alcanzable:", "si" if nivel_alcanzable(vis, nombre) else "NO")
for nombre, (x, y, z) in T.REAPARICION.items():
    print(f"Reaparicion {nombre} alcanzable:", "si" if vis[x + r.OX, y + r.OY, z + r.OZ] else "NO")
# Cada sello de bajada, cerrado (los demás abiertos), corta el paso al nivel siguiente.
_sig = {"raices": "lodo", "lodo": "huesos", "huesos": "camara"}
for nombre, (x1, y1, z1, x2, y2, z2) in T.SELLOS_NIVEL.items():
    paso = hueco_o_paso.copy()
    paso[x1 + r.OX:x2 + r.OX + 1, y1 + r.OY:y2 + r.OY + 1, z1 + r.OZ:z2 + r.OZ + 1] =         base_paso[x1 + r.OX:x2 + r.OX + 1, y1 + r.OY:y2 + r.OY + 1, z1 + r.OZ:z2 + r.OZ + 1]
    v = recorrer(paso)
    print(f"Sello {nombre} cierra:", "si" if nivel_alcanzable(v, nombre) and not nivel_alcanzable(v, _sig[nombre]) else "NO")
