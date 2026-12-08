"""Revisa el Templo (Subida 1): aire o agua de la obra que toca terreno natural bajo tierra (fugas)."""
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
ini = (0 + r.OX, T.HOND_FONDO + r.OY, 7 + r.OZ)
vis = np.zeros(W.shape, dtype=bool)
vis[ini] = True
q = deque([ini])
while q:
    i, j, k = q.popleft()
    for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        a, b, c = i + di, j + dj, k + dk
        if 0 <= a < W.shape[0] and 0 <= b < W.shape[1] and 0 <= c < W.shape[2] and not vis[a, b, c] and hueco_o_paso[a, b, c]:
            vis[a, b, c] = True
            q.append((a, b, c))
atrio = vis[T.A_CX + r.OX, T.A_PISO + 1 + r.OY, T.A_CZ + 6 + r.OZ]
reja = vis[0 + r.OX, T.A_PISO + 1 + r.OY, T.REJA_Z - 1 + r.OZ]
print("Atrio alcanzable:", "si" if atrio else "NO", " reja alcanzable:", "si" if reja else "NO")
