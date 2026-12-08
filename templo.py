"""El Templo Ahogado, Subida 1: exterior (hondonada con la marea y el frontón), bajada y Atrio inundado.

Origen = ancla `topos_templo_origen`, en el pantano; y=0 es el primer aire sobre el agua (el agua del pantano
queda en y=-1). x = este, z = sur. El plan 2 agrega el interior (Nave, alas, Cripta, Cámara) sobre este mismo
origen, hacia abajo y al sur; la reja del fondo del Atrio es donde empieza la Nave.

  hondonada ovalada (40 × 34, fondo en y=-10) con escalinata de piedra musgosa al norte
  frontón (templo medio hundido) al sur de la hondonada; su puerta da a una bajada en espiral
  la bajada termina en un pozo sobre el Atrio: se cae al agua y se sube por una escalera en un pilar
  Atrio: cisterna ovalada ~45 × 45, piso y=-52, techo hasta ~-30, inundada hasta y=-38
  reja de barras en el túnel del fondo sur del Atrio (sellada hasta el día 14)
  marea: tres capas de agua de 3 bloques en la hondonada (y -9..-1) que tapan la puerta del frontón
"""
import math

import escultor as E

CAJA = (-30, -60, -24, 30, 16, 66)
HOND_FONDO = -10
# Atrio
A_CX, A_CZ, A_PISO, A_ALTO, A_R = 0, 34, -52, 22, 22
A_AGUA = -38                                   # última capa de agua del Atrio (arriba queda aire)
ATRIO = (A_CX - A_R, A_PISO, A_CZ - A_R, A_CX + A_R, A_PISO + A_ALTO, A_CZ + A_R)
POZO = (0, 22)                                 # (x, z) del pozo de bajada al Atrio
# Marea: de arriba abajo, tres capas de la hondonada (la de abajo llega al fondo, y=-10). MAREA son los límites
# de cada capa; el agua se pone solo en el aire esculpido de la hondonada (marea_cajas), nunca en el pantano.
_CAPAS = [(-3, -1), (-6, -4), (-10, -7)]
MAREA = [(-24, a, -22, 24, b, 14) for (a, b) in _CAPAS]
# Sello de la puerta del frontón: prismarina mientras quede marea (así el agua no baja por la bajada)
SELLO = (-3, HOND_FONDO, 9, 3, HOND_FONDO + 7, 9)
# Reja: plano de barras en el túnel del fondo sur del Atrio
REJA_Z = 60
REJA = (-6, A_PISO, REJA_Z, 6, A_PISO + 8, REJA_Z)
LOOT_T1 = "topos:templo/t1"

_r = None


def _f(r, x, y, z, bloque, solo_hueco=False):
    if solo_hueco and not r.es_aire(x, y, z):
        return
    r.put(x, y, z, bloque)


def _excavar(r):
    # Hondonada: el fondo en -10, abierta al cielo
    r.caverna(0, HOND_FONDO, -3, 20, 17, 14, estilo="templo", amp=0.18, p=2.3)
    # Bajada en espiral desde la puerta del frontón hasta el pozo sobre el Atrio (7 de ancho, piso que baja suave)
    camino = [(0, HOND_FONDO, 9), (0, HOND_FONDO, 20), (13, -13, 26), (15, -16, 38), (5, -19, 47),
              (-11, -21, 42), (-12, -22, 28), (POZO[0], -22, POZO[1])]
    r.tubo(camino, ancho=7, alto=7, estilo="templo", amp=0.18)
    # Atrio inundado
    r.caverna(A_CX, A_PISO, A_CZ, A_R, A_R - 1, A_ALTO, estilo="prismarina", amp=0.14, p=2.2, techo_amp=0.12,
              agua_hasta=A_AGUA)
    # Pozo: del piso de la bajada al aire del Atrio
    r.caverna(POZO[0], A_AGUA, POZO[1], 3, 3, -22 - A_AGUA + 1, estilo="templo", amp=0.1, p=2.0, techo_amp=0.0,
              min_r=1.0, agua_hasta=A_AGUA)
    # Túnel del fondo sur (donde empezará la Nave): inundado, termina en roca
    r.tubo([(0, A_PISO, A_CZ + A_R - 6), (0, A_PISO, REJA_Z + 3)], ancho=9, alto=8, estilo="prismarina", amp=0.12,
           agua_hasta=A_AGUA)


def _hondonada(r):
    # Parapeto alrededor de la hondonada (para que el agua del pantano no se cuele cuando baja la marea)
    yb = r.OY - 2
    capa = r.AIRE_C[:, yb, :]
    cerca = capa.copy()
    for dx in (-2, -1, 0, 1, 2):
        for dz in (-2, -1, 0, 1, 2):
            cerca |= __import__("numpy").roll(__import__("numpy").roll(capa, dx, 0), dz, 1)
    borde = cerca & ~capa
    piedras = ["minecraft:mossy_stone_bricks", "minecraft:mud_bricks", "minecraft:mossy_cobblestone",
               "minecraft:cracked_stone_bricks", "minecraft:packed_mud"]
    for (i, k) in __import__("numpy").argwhere(borde):
        x, z = i - r.OX, k - r.OZ
        alto = 1 if r.N_TEX[i, r.OY, k] > 0.1 else 0
        for y in range(-3, alto + 1):
            r.put(x, y, z, piedras[int(r.rng.integers(0, len(piedras)))])
    # Escalinata de piedra musgosa al norte, del borde al fondo
    for k in range(10):
        z = -19 + k
        y = -1 - k
        r.caja(-5, HOND_FONDO - 1, z, 5, y - 1, z, "minecraft:mossy_stone_bricks")
        for x in range(-5, 6):
            r.put(x, y, z, "minecraft:mossy_stone_brick_stairs[facing=north]")
        r.caja(-5, y + 1, z, 5, y + 4, z, "minecraft:air")
    for x in (-6, 6):                                  # barandas
        for k in range(10):
            r.put(x, -1 - k, -19 + k, "minecraft:mossy_stone_brick_wall")
    # Linternas de mar y lirios hundidos en el fondo
    for _ in range(14):
        x, z = int(r.rng.integers(-16, 17)), int(r.rng.integers(-16, 8))
        if r.es_aire(x, HOND_FONDO, z) and not r.es_aire(x, HOND_FONDO - 1, z):
            r.put(x, HOND_FONDO - 1, z, "minecraft:sea_lantern")


def _fronton(r):
    """Templo medio hundido: cuerpo de barro, techo a dos aguas de prismarina oscura, columnas musgosas."""
    z1, z2 = 9, 18
    r.caja(-11, HOND_FONDO - 1, z1, 11, 5, z2, "minecraft:mud_bricks")
    for _ in range(160):                                  # parches de musgo y grietas
        x, y, z = int(r.rng.integers(-11, 12)), int(r.rng.integers(HOND_FONDO, 6)), int(r.rng.integers(z1, z2 + 1))
        r.put(x, y, z, ["minecraft:packed_mud", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks"][int(r.rng.integers(0, 3))])
    r.caja(-11, 5, z1, 11, 5, z2, "minecraft:chiseled_stone_bricks")        # cornisa
    for k in range(6):                                    # techo a dos aguas (y frontón triangular)
        y, hw = 6 + k, 10 - 2 * k
        r.caja(-hw, y, z1 - 1, hw, y, z2 + 1, "minecraft:dark_prismarine")
        r.put(-hw - 1, y, z1 - 1, "minecraft:dark_prismarine_stairs[facing=east]")
        r.put(hw + 1, y, z1 - 1, "minecraft:dark_prismarine_stairs[facing=west]")
        if hw > 2:
            r.caja(-hw + 1, y, z1 - 1, hw - 1, y, z1 - 1, "minecraft:prismarine_bricks")
    r.put(0, 9, z1 - 1, "minecraft:sea_lantern")          # ojo del frontón
    for x in (-9, -5, 4, 8):                             # columnas
        r.caja(x, HOND_FONDO, z1 - 3, x + 1, 4, z1 - 2, "minecraft:mossy_stone_bricks")
        r.caja(x, 4, z1 - 3, x + 1, 4, z1 - 2, "minecraft:chiseled_stone_bricks")
        r.caja(x, HOND_FONDO, z1 - 3, x + 1, HOND_FONDO, z1 - 2, "minecraft:chiseled_stone_bricks")
    r.caja(-11, 5, z1 - 3, 11, 5, z1 - 2, "minecraft:dark_prismarine")     # arquitrabe
    # Puerta y pasillo hasta la bajada
    r.caja(-3, HOND_FONDO, z1, 3, HOND_FONDO + 6, z2, "minecraft:air")
    r.caja(-2, HOND_FONDO + 7, z1, 2, HOND_FONDO + 7, z2, "minecraft:air")
    r.caja(-3, HOND_FONDO - 1, z1, 3, HOND_FONDO - 1, z2, "minecraft:chiseled_stone_bricks")
    for z in range(z1 + 2, z2, 4):                        # linternas de mar en el piso del pasillo
        r.put(0, HOND_FONDO - 1, z, "minecraft:sea_lantern")
    # Escalones a la puerta
    r.caja(-4, HOND_FONDO, z1 - 1, 4, HOND_FONDO, z1 - 1, "minecraft:air")


def _atrio(r):
    np = __import__("numpy")
    # Pilares de piedra musgosa en anillo, del piso al techo
    for k in range(7):
        a = math.radians(k * 360 / 7 + 15)
        cx, cz = round(A_CX + 14 * math.cos(a)), round(A_CZ + 14 * math.sin(a))
        if abs(cx - POZO[0]) < 5 and abs(cz - POZO[1]) < 5:
            continue
        for y in range(A_PISO - 1, A_PISO + A_ALTO + 4):
            hueco = any(r.es_aire(cx + dx, y, cz + dz) for dx in (0, 1) for dz in (0, 1))
            if not hueco and y > A_PISO + 2:
                break
            for dx in (0, 1):
                for dz in (0, 1):
                    r.put(cx + dx, y, cz + dz, "minecraft:mossy_stone_bricks" if (y + k) % 5 else "minecraft:chiseled_stone_bricks")
    # Ídolo al centro: pedestal, cuerpo de prismarina oscura y cabeza con ojos de linterna de mar
    r.caja(A_CX - 2, A_PISO, A_CZ - 2, A_CX + 2, A_PISO + 1, A_CZ + 2, "minecraft:chiseled_stone_bricks")
    r.caja(A_CX - 1, A_PISO + 2, A_CZ - 1, A_CX + 1, A_PISO + 5, A_CZ + 1, "minecraft:dark_prismarine")
    r.caja(A_CX - 1, A_PISO + 6, A_CZ - 1, A_CX + 1, A_PISO + 8, A_CZ + 1, "minecraft:mossy_stone_bricks")
    r.put(A_CX - 1, A_PISO + 7, A_CZ - 2, "minecraft:sea_lantern")
    r.put(A_CX + 1, A_PISO + 7, A_CZ - 2, "minecraft:sea_lantern")
    for x in (A_CX - 2, A_CX + 2):                        # brazos
        r.caja(x, A_PISO + 3, A_CZ, x, A_PISO + 5, A_CZ, "minecraft:prismarine_bricks")
    # Linternas de mar en el piso y algas
    piso = A_PISO - 1
    for _ in range(30):
        x, z = int(r.rng.integers(A_CX - 18, A_CX + 19)), int(r.rng.integers(A_CZ - 18, A_CZ + 19))
        if r.es_aire(x, A_PISO, z) and not r.es_aire(x, piso, z):
            r.put(x, piso, z, "minecraft:sea_lantern")
    for _ in range(90):
        x, z = int(r.rng.integers(A_CX - 19, A_CX + 20)), int(r.rng.integers(A_CZ - 19, A_CZ + 20))
        if r.get(x, A_PISO, z) == "minecraft:water" and not r.es_aire(x, piso, z):
            for k in range(int(r.rng.integers(2, 8))):
                if r.get(x, A_PISO + k + 1, z) != "minecraft:water":
                    break
                r.put(x, A_PISO + k, z, "minecraft:kelp_plant")
    # Raíces colgando del techo (en el aire de arriba)
    for _ in range(140):
        x, z = int(r.rng.integers(A_CX - 18, A_CX + 19)), int(r.rng.integers(A_CZ - 18, A_CZ + 19))
        col = r.W[x + r.OX, :, z + r.OZ]
        aire = np.where(col == r.AIRE)[0]
        if not len(aire):
            continue
        top = int(aire.max()) - r.OY
        if r.es_aire(x, top + 1, z) or top + 1 > A_PISO + A_ALTO + 6:
            continue
        r.put(x, top + 1, z, "minecraft:mangrove_roots")
        for k in range(int(r.rng.integers(1, 5))):
            if r.get(x, top - k, z) != "minecraft:air":
                break
            r.put(x, top - k, z, "minecraft:hanging_roots")
    # Dos columnas de burbujas (arena de almas en el piso): suben al aire de arriba
    for x in (A_CX - 10, A_CX + 10):
        r.put(x, piso, A_CZ + 6, "minecraft:soul_sand")
        r.put(x, piso - 1, A_CZ + 6, "minecraft:chiseled_stone_bricks")
    # Escalera para salir: pilar al borde del pozo con escalera del agua hasta la bajada
    px, pz = POZO[0], POZO[1] + 3
    for y in range(A_PISO - 1, -22):                   # el tope del pilar queda al nivel del piso de la bajada
        r.put(px, y, pz, "minecraft:mossy_stone_bricks")
    for y in range(A_AGUA - 2, -22):
        wl = "true" if y <= A_AGUA else "false"
        r.put(px, y, pz - 1, f"minecraft:ladder[facing=north,waterlogged={wl}]")
    # Cofres T1 entre raíces, en el piso del Atrio (bajo el agua)
    for (x, z, f) in ((A_CX - 15, A_CZ - 4, "east"), (A_CX + 15, A_CZ + 5, "west"), (A_CX + 4, A_CZ + 16, "north"),
                      (A_CX - 6, A_CZ + 15, "north")):
        for dy in range(0, 4):
            if r.es_aire(x, A_PISO + dy, z) and not r.es_aire(x, A_PISO + dy - 1, z):
                r.put(x, A_PISO + dy, z, f'minecraft:chest[facing={f},waterlogged=true]{{LootTable:"{LOOT_T1}"}}')
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if r.get(x + dx, A_PISO + dy, z + dz) == "minecraft:water":
                        r.put(x + dx, A_PISO + dy, z + dz, "minecraft:mangrove_roots[waterlogged=true]")
                break
    # Reja de barras en el túnel del fondo (cerrada); detrás, roca hasta que llegue la Nave
    x1, y1, z1, x2, y2, z2 = REJA
    for x in range(x1, x2 + 1):
        for y in range(y1, y2 + 1):
            if r.get(x, y, REJA_Z) == "minecraft:water":
                r.put(x, y, REJA_Z, "minecraft:iron_bars[waterlogged=true]")
    r.caja(-6, A_PISO - 1, REJA_Z - 1, 6, A_PISO - 1, REJA_Z + 1, "minecraft:chiseled_stone_bricks")


def construir():
    """Arma la rejilla del Templo (Subida 1) y la deja en el módulo (`templo._r`)."""
    global _r
    r = E.Rejilla(CAJA[0], CAJA[3], CAJA[1], CAJA[4], CAJA[2], CAJA[5], semilla=1408, etiqueta="topos_obra_templo")
    _excavar(r)
    r.cascara(barreras_bajo=-12)
    _hondonada(r)
    _fronton(r)
    _atrio(r)
    _r = r
    return r


def pasos():
    return (_r or construir()).pasos()


def rejilla():
    return _r or construir()


def marea_cajas():
    """Por capa (de arriba abajo): cajas (x1, y1, z1, x2, y2, z2) que cubren solo el aire de la hondonada."""
    import numpy as np
    r = rejilla()
    xs = (np.arange(r.NX) - r.OX)[:, None, None]
    ys = (np.arange(r.NY) - r.OY)[None, :, None]
    zs = (np.arange(r.NZ) - r.OZ)[None, None, :]
    base = (r.W == r.AIRE) & r.AIRE_C & (zs <= 14) & ~((np.abs(xs) <= 3) & (zs >= 9))
    out = []
    for (a, b) in _CAPAS:
        cajas = r._mallado(base & (ys >= a) & (ys <= b))
        out.append([(i - r.OX, j - r.OY, k - r.OZ, i2 - r.OX, j2 - r.OY, k2 - r.OZ) for (i, j, k, i2, j2, k2) in cajas])
    return out
