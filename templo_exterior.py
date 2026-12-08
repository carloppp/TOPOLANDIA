"""Exterior del Templo Ahogado: pantano ampliado, calzada, frontón monumental en gradas y dos torres.

Lo usa `templo.construir()` después de excavar el interior. Todo es relativo al ancla del Templo (el admin parado
en el pantano): y=0 es el primer aire sobre el agua; x = este, z = sur. Las medidas salen de las constantes de
`templo.py` (PANTANO, CALZADA, FRONTON, TORRES, ENTRADA) y se pasan en `t`.
"""
import math

import numpy as np

AGUA_ARRIBA, AGUA_ABAJO = -1, -3        # el agua del pantano (3 de hondo); el fondo va en -4
CIELO = 30                              # se limpia hasta esta altura sobre el pantano (árboles, lomas)

_PISO_PANTANO = ["minecraft:mud", "minecraft:mud", "minecraft:clay", "minecraft:gravel", "minecraft:packed_mud"]
_ISLA = ["minecraft:moss_block", "minecraft:grass_block", "minecraft:mud", "minecraft:moss_block"]
_MURO = ["minecraft:mud_bricks", "minecraft:mud_bricks", "minecraft:packed_mud", "minecraft:mossy_stone_bricks",
         "minecraft:cracked_stone_bricks"]
_CALZADA = ["minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:mossy_stone_bricks",
            "minecraft:cracked_stone_bricks", "minecraft:chiseled_stone_bricks"]
_TORRE = ["minecraft:mossy_stone_bricks", "minecraft:mud_bricks", "minecraft:mossy_stone_bricks",
          "minecraft:cracked_stone_bricks"]


def _azar(r, lista):
    return lista[int(r.rng.integers(0, len(lista)))]


def _macizo(r, x1, y1, z1, x2, y2, z2, lista):
    """Llena la caja con bloques de `lista` sin tapar nada que el interior ya excavó (AIRE_C)."""
    for x in range(x1, x2 + 1):
        for y in range(y1, y2 + 1):
            for z in range(z1, z2 + 1):
                if r.dentro(x, y, z) and not r.AIRE_C[x + r.OX, y + r.OY, z + r.OZ]:
                    r.put(x, y, z, _azar(r, lista))


def _en_pantano(t, x, z, ruido):
    cx, cz, rx, rz = t.PANTANO
    return ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1.0 + 0.22 * ruido


def _agua_permitida(t, x, z):
    """Nunca hay agua sobre el interior: detrás de la fachada (z > frente - 2) solo lejos del eje."""
    return z < t.FRONTON[2] - 2 or abs(x) > 34


def pantano(r, t):
    cx, cz, rx, rz = t.PANTANO
    ny = r.OY
    for x in range(cx - rx - 8, cx + rx + 9):
        for z in range(cz - rz - 8, cz + rz + 9):
            if not r.dentro(x, 0, z):
                continue
            n = float(r.N_FORMA[x + r.OX, ny, z + r.OZ])
            if not _en_pantano(t, x, z, n):
                continue
            r.caja(x, 0, z, x, CIELO, z, "minecraft:air")
            isla = float(r.N_MANCHA[x + r.OX, ny, z + r.OZ]) > 0.42 or not _agua_permitida(t, x, z)
            if isla:
                for y in range(-4, 0):                     # sin tapar túneles del interior
                    if not r.AIRE_C[x + r.OX, y + r.OY, z + r.OZ]:
                        r.put(x, y, z, "minecraft:mud")
                r.put(x, 0, z, _azar(r, _ISLA))
                if r.rng.random() < 0.08:
                    r.put(x, 1, z, "minecraft:moss_carpet")
            else:
                r.put(x, -4, z, _azar(r, _PISO_PANTANO))
                r.caja(x, AGUA_ABAJO, z, x, AGUA_ARRIBA, z, "minecraft:water")
                if r.rng.random() < 0.05:
                    r.put(x, AGUA_ABAJO, z, "minecraft:seagrass")


def _nenufares(r, t, n=220):
    cx, cz, rx, rz = t.PANTANO
    puestos = 0
    for _ in range(n * 6):
        if puestos >= n:
            break
        x, z = cx + int(r.rng.integers(-rx, rx + 1)), cz + int(r.rng.integers(-rz, rz + 1))
        if r.get(x, AGUA_ARRIBA, z) == "minecraft:water" and r.get(x, 0, z) == "minecraft:air":
            r.put(x, 0, z, "minecraft:lily_pad")
            puestos += 1


def _mangle(r, x, z, alto, grueso):
    base = AGUA_ABAJO
    tope = base + alto
    g = grueso - 1
    r.caja(x, base, z, x + g, tope, z + g, "minecraft:mangrove_log")
    # Raíces en arco desde el tronco hasta el fondo del agua
    for k in range(6):
        a = 2 * math.pi * k / 6 + float(r.rng.random()) * 0.6
        d = 4 + float(r.rng.random()) * 2.5
        p0 = (x, base + 4 + int(r.rng.integers(0, 2)), z)
        p1 = (round(x + d * 0.55 * math.cos(a)), base + 3, round(z + d * 0.55 * math.sin(a)))
        p2 = (round(x + d * math.cos(a)), base - 1, round(z + d * math.sin(a)))
        for bx, by, bz in r.curva([p0, p1, p2]):
            if r.get(bx, by, bz) in ("minecraft:air", "minecraft:water", "minecraft:mud", "minecraft:clay",
                                     "minecraft:gravel", "minecraft:packed_mud", "minecraft:seagrass"):
                r.put(bx, by, bz, "minecraft:mangrove_roots")
    # Copa: elipsoide de hojas con ramas
    rx, ry = 5 + grueso, 3
    for dx in range(-rx, rx + 1):
        for dy in range(-ry, ry + 1):
            for dz in range(-rx, rx + 1):
                e = (dx / rx) ** 2 + (dy / ry) ** 2 + (dz / rx) ** 2
                if e <= 1.0 and r.rng.random() < 0.88 - 0.25 * e:
                    if r.get(x + dx, tope + dy, z + dz) == "minecraft:air":
                        r.put(x + dx, tope + dy, z + dz, "minecraft:mangrove_leaves[persistent=true]")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r.caja(x + dx * 2, tope - 1, z + dz * 2, x + dx * 3, tope - 1, z + dz * 3, "minecraft:mangrove_log")


def _mangles(r, t, n=16):
    cx, cz, rx, rz = t.PANTANO
    puestos = []
    for _ in range(n * 30):
        if len(puestos) >= n:
            break
        x, z = cx + int(r.rng.integers(-rx + 6, rx - 5)), cz + int(r.rng.integers(-rz + 6, rz - 5))
        if abs(x) <= 12 or (abs(x) <= 40 and z > t.FRONTON[2] - 12):
            continue                                    # lejos de la calzada, la fachada y las torres
        if r.get(x, AGUA_ARRIBA, z) != "minecraft:water":
            continue
        if any((x - a) ** 2 + (z - b) ** 2 < 14 ** 2 for a, b in puestos):
            continue
        puestos.append((x, z))
        grande = r.rng.random() < 0.35
        _mangle(r, x, z, 14 + int(r.rng.integers(0, 4)) if grande else 9 + int(r.rng.integers(0, 4)), 2 if grande else 1)


def calzada(r, t):
    x1, z1, x2, z2 = t.CALZADA
    for z in range(z1, z2 + 1):
        r.caja(x1 - 1, -4, z, x2 + 1, -1, z, "minecraft:mossy_cobblestone")
        for x in range(x1 - 1, x2 + 2):
            r.put(x, 0, z, _azar(r, _CALZADA))
        r.caja(x1, 1, z, x2, 14, z, "minecraft:air")
        if z % 3:
            r.put(x1 - 1, 1, z, "minecraft:mossy_stone_brick_wall")
            r.put(x2 + 1, 1, z, "minecraft:mossy_stone_brick_wall")
    # Pilares hundidos cada 8, con farol de alma colgando de una cadena sobre la calzada
    for z in range(z1 + 2, z2 - 2, 8):
        for lado in (-1, 1):
            px = (x2 + 2) if lado > 0 else (x1 - 2)
            r.caja(px, -5, z, px, 6, z, "minecraft:mossy_stone_bricks")
            r.put(px, 7, z, "minecraft:chiseled_stone_bricks")
            ax = px - lado
            r.put(ax, 7, z, "minecraft:dark_prismarine_slab[type=bottom]")
            r.put(ax, 6, z, "minecraft:chain")
            r.put(ax, 5, z, "minecraft:soul_lantern[hanging=true]")


def fronton(r, t):
    x1, y1, z1, x2, y2, z2 = t.FRONTON
    # Gradas: (encoge por lado, sube hasta y, retrocede en z)
    gradas = [(0, 12, 0), (3, 19, 2), (6, 25, 4), (9, 30, 6)]
    yb = y1
    for enc, ytop, atras in gradas:
        _macizo(r, x1 + enc, yb, z1 + atras, x2 - enc, ytop, z2, _MURO)
        # Cornisa de prismarina oscura que sobresale un bloque al frente y a los lados
        r.caja(x1 + enc - 1, ytop, z1 + atras - 1, x2 - enc + 1, ytop, z1 + atras - 1, "minecraft:dark_prismarine")
        r.caja(x1 + enc - 1, ytop, z1 + atras, x1 + enc - 1, ytop, z2, "minecraft:dark_prismarine")
        r.caja(x2 - enc + 1, ytop, z1 + atras, x2 - enc + 1, ytop, z2, "minecraft:dark_prismarine")
        r.caja(x1 + enc, ytop - 1, z1 + atras, x2 - enc, ytop - 1, z1 + atras, "minecraft:mossy_stone_bricks")
        yb = ytop + 1
    # Frontón triangular de prismarina con el ojo de linterna de mar
    hw0 = (x2 - x1) // 2 - 9
    zf = z1 + gradas[-1][2]
    for k, y in enumerate(range(yb, y2 + 1)):
        hw = hw0 - 2 * k
        if hw < 0:
            break
        r.caja(-hw, y, zf, hw, y, z2 - 2, "minecraft:dark_prismarine")
        r.caja(-hw + 1, y, zf, hw - 1, y, zf, "minecraft:prismarine_bricks")
        r.put(-hw - 1, y, zf, "minecraft:dark_prismarine_stairs[facing=east]")
        r.put(hw + 1, y, zf, "minecraft:dark_prismarine_stairs[facing=west]")
    r.put(0, yb + 2, zf, "minecraft:sea_lantern")
    # Columnas al frente de la primera grada
    for cxc in (-18, -13, -9, 8, 12, 17):
        r.caja(cxc, y1, z1 - 2, cxc + 1, 11, z1 - 1, "minecraft:mossy_stone_bricks")
        r.caja(cxc, 11, z1 - 2, cxc + 1, 11, z1 - 1, "minecraft:chiseled_stone_bricks")
        r.caja(cxc, y1, z1 - 2, cxc + 1, 0, z1 - 1, "minecraft:chiseled_stone_bricks")
    r.caja(x1, 12, z1 - 2, x2, 12, z1 - 1, "minecraft:dark_prismarine")       # arquitrabe
    # Marco de la puerta, dintel y faroles en cadenas a los lados
    r.caja(-6, 0, z1, 6, 13, z1, "minecraft:chiseled_stone_bricks")
    r.caja(-6, 13, z1 - 1, 6, 13, z1 - 1, "minecraft:dark_prismarine")
    for lado in (-1, 1):
        for cz in (z1 - 1, z1 - 2):
            r.put(lado * 6, 11, cz, "minecraft:chain")
            r.put(lado * 6, 10, cz, "minecraft:chain")
            r.put(lado * 6, 9, cz, "minecraft:soul_lantern[hanging=true]")
    # Enredaderas colgando del arquitrabe y de las cornisas (lado sur del bloque = la fachada)
    for _ in range(70):
        x = int(r.rng.integers(x1, x2 + 1))
        if abs(x) <= 7:
            continue
        ytop = int(r.rng.choice([11, 18, 24]))
        zc = z1 - 3 if ytop == 11 else z1 + {18: 1, 24: 3}[ytop]
        for y in range(ytop, ytop - int(r.rng.integers(2, 7)), -1):
            if r.get(x, y, zc) == "minecraft:air" and r.get(x, y, zc + 1) != "minecraft:air":
                r.put(x, y, zc, "minecraft:vine[south=true]")
    # Puerta (9 x 11), vestíbulo y escalinata que baja hasta la bajada en espiral (z=9, y=-10)
    r.caja(-4, 1, z1 - 1, 4, 11, -2, "minecraft:air")
    r.caja(-4, 0, z1, 4, 0, -2, "minecraft:chiseled_stone_bricks")
    for z in range(z1 + 1, -2, 3):
        r.put(0, 0, z, "minecraft:sea_lantern")
    _macizo(r, -6, -13, -1, 6, -1, 11, ["minecraft:mossy_stone_bricks", "minecraft:stone_bricks",
                                         "minecraft:cracked_stone_bricks"])
    for z in range(-1, 10):
        piso = -1 - z
        r.caja(-4, piso - 1, z, 4, piso - 1, z, "minecraft:mossy_stone_bricks")
        for x in range(-4, 5):
            r.put(x, piso, z, "minecraft:mossy_stone_brick_stairs[facing=north]")
        r.caja(-4, piso + 1, z, 4, piso + 9, z, "minecraft:air")
    for z in range(0, 10, 3):
        for lado in (-1, 1):
            r.put(lado * 5, -z + 5, z, "minecraft:soul_lantern[hanging=true]")
            r.put(lado * 5, -z + 6, z, "minecraft:chain")


def torres(r, t):
    for (tx, tz, alto) in t.TORRES:
        for y in range(-5, alto + 1):
            rad = 4.6 if y < alto - 4 else 5.6
            for dx in range(-6, 7):
                for dz in range(-6, 7):
                    d = math.hypot(dx, dz)
                    if d > rad:
                        continue
                    if y >= alto - 4 and y < alto:
                        b = "minecraft:dark_prismarine" if d > rad - 1.2 else "minecraft:prismarine_bricks"
                    elif y == alto:
                        b = "minecraft:dark_prismarine" if (d > rad - 1.2 and (dx + dz) % 2 == 0) else None
                        if b is None:
                            continue
                    else:
                        b = _azar(r, _TORRE)
                    r.put(tx + dx, y, tz + dz, b)
            # Ventanas de linterna de mar mirando al pantano (norte)
            if y % 7 == 3 and 0 < y < alto - 6:
                r.put(tx, y, tz - 5, "minecraft:sea_lantern")
        for dx, dz in ((4, 0), (-4, 0), (0, 4), (0, -4)):
            r.put(tx + dx, alto + 1, tz + dz, "minecraft:soul_lantern")
        r.put(tx, alto + 1, tz, "minecraft:sea_lantern")
        for _ in range(30):                               # enredaderas en la cara norte
            dx = int(r.rng.integers(-3, 4))
            y0 = int(r.rng.integers(8, alto - 6))
            x, z = tx + dx, tz - 6
            while r.get(x, y0, z + 1) == "minecraft:air" and z < tz:
                z += 1
            for y in range(y0, y0 - int(r.rng.integers(3, 9)), -1):
                if r.get(x, y, z) == "minecraft:air" and r.get(x, y, z + 1) != "minecraft:air":
                    r.put(x, y, z, "minecraft:vine[south=true]")


def construir(r, t):
    pantano(r, t)
    _mangles(r, t)
    calzada(r, t)
    torres(r, t)
    fronton(r, t)
    _nenufares(r, t)
