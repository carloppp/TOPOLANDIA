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

# Subida 2: la caja ya incluye la Galería, las dos alas obligatorias y la Cripta.
# Los niveles profundos crecerán hacia y=-95 y z>170 en la siguiente subida.
CAJA = (-110, -124, -24, 110, 16, 190)
HOND_FONDO = -10
# Atrio
A_CX, A_CZ, A_PISO, A_ALTO, A_R = 0, 34, -52, 22, 22
A_AGUA = -38                                   # última capa de agua del Atrio (arriba queda aire)
ATRIO = (A_CX - A_R, A_PISO, A_CZ - A_R, A_CX + A_R, A_PISO + A_ALTO, A_CZ + A_R)
POZO = (0, 22)                                 # (x, z) del pozo de bajada al Atrio
# Entrada: plano de barreras en la puerta del frontón; se abre con admin/dia/14 (templo/reja/abrir)
ENTRADA = (-3, HOND_FONDO, 9, 3, HOND_FONDO + 7, 9)
# Reja: plano de barras en el túnel del fondo sur del Atrio
REJA_Z = 60
REJA = (-6, A_PISO, REJA_Z, 6, A_PISO + 8, REJA_Z)
LOOT_T1 = "topos:templo/t1"
LOOT_T2 = "topos:templo/t2"
LOOT_T3 = "topos:templo/t3"
LOOT_T4 = "topos:templo/t4"

# (centro x, piso y, centro z, radio x, radio z, alto)
GALERIA = (0, -48, 82, 31, 17, 16)
ALAS = {
    "hundida": (-52, -56, 116, 29, 24, 22),
    "seca": (52, -56, 116, 29, 24, 22),
}
CRIPTA = (0, -64, 158, 27, 22, 24)
SALIDA_PROFUNDA = (0, -66, 174)
# Dos entradas laterales a la Cripta y el sello sur que custodia el Guardián.
SELLOS_CRIPTA = [(-19, -64, 139, -10, -54, 139), (10, -64, 139, 19, -54, 139)]
SELLO_GUARDIAN = (-4, -64, 174, 4, -53, 174)
NIVELES_PROFUNDOS = {
    "raices": (-58, -80, 150, 32, 28, 27),
    "lodo": (58, -91, 120, 32, 28, 27),
    "huesos": (58, -102, 58, 30, 25, 26),
    "camara": (-42, -114, 58, 34, 29, 31),
}
# Mecánica de los niveles: al romper el núcleo de un nivel se abre su sello de bajada (barreras en el túnel
# hacia el siguiente) y la reaparición del grupo pasa a la entrada del nivel siguiente.
SELLOS_NIVEL = {
    "raices": (0, -98, 122, 1, -74, 146),        # túnel Raíces -> Lodo, a medio camino (corta en x)
    "lodo": (46, -108, 89, 70, -84, 89),         # túnel Lodo -> Huesos (corta en z)
    "huesos": (5, -124, 44, 6, -88, 72),         # túnel Huesos -> Cámara (corta en x)
}
NUCLEOS = {
    "raices": ((-58, -77, 150), "minecraft:verdant_froglight"),
    "lodo": ((58, -86, 120), "minecraft:ochre_froglight"),
    "huesos": ((58, -101, 53), "minecraft:pearlescent_froglight"),
}
# Reaparición (pies del jugador) que se fija al pasar cada puerta: al vencer al Guardián y al limpiar cada nivel.
REAPARICION = {
    "guardian": (-48, -80, 150),
    "raices": (34, -91, 120),
    "lodo": (57, -102, 76),
    "huesos": (-16, -114, 58),
}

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
    # Galería seca y bifurcación. El túnel sube por encima del nivel del agua antes de abrirse.
    gx, gy, gz, grx, grz, gh = GALERIA
    r.tubo([(0, A_PISO, REJA_Z), (0, -50, 69), (0, gy, gz - grz + 3)], ancho=11, alto=10,
           estilo="prismarina", amp=0.12, agua_hasta=A_AGUA)
    r.caverna(gx, gy, gz, grx, grz, gh, estilo="templo", amp=0.12, p=3.2, techo_amp=0.08)
    # Dos alas paralelas: la izquierda inundada, la derecha seca.
    hx, hy, hz, hrx, hrz, hh = ALAS["hundida"]
    sx, sy, sz, srx, srz, sh = ALAS["seca"]
    r.tubo([(-15, gy, gz + 5), (-31, -52, 96), (hx, hy, hz - hrz + 4)], ancho=11, alto=10,
           estilo="prismarina", amp=0.14, agua_hasta=-42)
    r.caverna(hx, hy, hz, hrx, hrz, hh, estilo="prismarina", amp=0.15, p=2.7, techo_amp=0.12,
              agua_hasta=-42)
    r.tubo([(15, gy, gz + 5), (31, -52, 96), (sx, sy, sz - srz + 4)], ancho=11, alto=10,
           estilo="templo", amp=0.14)
    r.caverna(sx, sy, sz, srx, srz, sh, estilo="templo", amp=0.15, p=2.7, techo_amp=0.12)
    # Ambas alas desembocan ante la misma Cripta; ninguna puede omitirse en la mecánica final.
    cx, cy, cz, crx, crz, ch = CRIPTA
    r.tubo([(hx, hy, hz + hrz - 4), (-34, -60, 143), (-14, cy, cz - crz + 3)], ancho=11, alto=10,
           estilo="prismarina", amp=0.12, agua_hasta=-54)
    r.tubo([(sx, sy, sz + srz - 4), (34, -60, 143), (14, cy, cz - crz + 3)], ancho=11, alto=10,
           estilo="templo", amp=0.12)
    r.caverna(cx, cy, cz, crx, crz, ch, estilo="templo", amp=0.13, p=2.5, techo_amp=0.14)
    r.tubo([(0, cy, cz + crz - 4), SALIDA_PROFUNDA], ancho=13, alto=11, estilo="templo", amp=0.12)
    # Descenso profundo: vuelve sobre la planta del Templo, pero varios estratos por debajo.
    rx, ry, rz, rrx, rrz, rh = NIVELES_PROFUNDOS["raices"]
    lx, ly, lz, lrx, lrz, lh = NIVELES_PROFUNDOS["lodo"]
    hx2, hy2, hz2, hrx2, hrz2, hh2 = NIVELES_PROFUNDOS["huesos"]
    mx, my, mz, mrx, mrz, mh = NIVELES_PROFUNDOS["camara"]
    r.tubo([SALIDA_PROFUNDA, (-20, -71, 181), (-43, -77, 174), (rx, ry, rz + rrz - 4)],
           ancho=13, alto=12, estilo="templo", amp=0.13)
    r.caverna(rx, ry, rz, rrx, rrz, rh, estilo="templo", amp=0.17, p=2.35, techo_amp=0.18)
    r.tubo([(rx + rrx - 5, ry, rz), (-18, -84, 135), (20, -88, 132), (lx - lrx + 5, ly, lz)],
           ancho=13, alto=12, estilo="templo", amp=0.15)
    r.caverna(lx, ly, lz, lrx, lrz, lh, estilo="templo", amp=0.17, p=2.4, techo_amp=0.16)
    r.tubo([(lx, ly, lz - lrz + 5), (lx, -96, 91), (hx2, hy2, hz2 + hrz2 - 4)],
           ancho=13, alto=12, estilo="templo", amp=0.15)
    r.caverna(hx2, hy2, hz2, hrx2, hrz2, hh2, estilo="templo", amp=0.16, p=2.45, techo_amp=0.16)
    r.tubo([(hx2 - hrx2 + 5, hy2, hz2), (18, -106, 58), (-8, -110, 58), (mx + mrx - 5, my, mz)],
           ancho=15, alto=13, estilo="templo", amp=0.14)
    r.caverna(mx, my, mz, mrx, mrz, mh, estilo="prismarina", amp=0.14, p=2.7, techo_amp=0.18)


def _galeria_y_alas(r):
    """Decoración construible de la bifurcación, pedestales y anclas de las dos llaves."""
    gx, gy, gz, grx, _, gh = GALERIA
    # Galería: ritmo de columnas, cadenas y luz de alma.
    for x in range(-24, 25, 8):
        for z in (gz - 8, gz + 8):
            r.caja(x, gy, z, x + 1, gy + 9, z + 1, "minecraft:mossy_stone_bricks")
            r.put(x, gy + 4, z - (1 if z > gz else -1), "minecraft:soul_lantern[hanging=true]")
            r.put(x, gy + 5, z - (1 if z > gz else -1), "minecraft:chain")
    r.caja(gx - 3, gy - 1, gz - 2, gx + 3, gy - 1, gz + 2, "minecraft:chiseled_stone_bricks")
    for x, z in ((-24, gz - 5), (24, gz - 5), (-24, gz + 5), (24, gz + 5)):
        r.put(x, gy, z, f'minecraft:chest[facing=north]{{LootTable:"{LOOT_T1}"}}')
    # Ala Hundida: raíces, luces de piso y una fosa de burbujas que obliga a nadar con cuidado.
    hx, hy, hz, hrx, hrz, _ = ALAS["hundida"]
    for x in range(hx - 20, hx + 21, 8):
        r.put(x, hy - 1, hz, "minecraft:sea_lantern")
    for x, z in ((hx - 15, hz - 10), (hx + 14, hz - 4), (hx - 9, hz + 9), (hx + 12, hz + 12)):
        for y in range(hy, hy + 10):
            if r.get(x, y, z) == "minecraft:water":
                r.put(x, y, z, "minecraft:mangrove_roots[waterlogged=true]")
    for x in range(hx - 4, hx + 5, 2):
        r.put(x, hy - 1, hz + 3, "minecraft:magma_block")
    # Pedestal izquierdo y ancla de la mitad de llave.
    r.caja(hx - 2, hy, hz + 15, hx + 2, hy + 1, hz + 18, "minecraft:oxidized_cut_copper")
    r.put(hx, hy + 2, hz + 16, "minecraft:waxed_oxidized_copper_grate[waterlogged=true]")
    r.ancla(hx, hy + 3, hz + 16, "topos_a_llave_hundida")
    # Ala Seca: balcones de mangle, telarañas y piso de lodo interrumpido.
    sx, sy, sz, srx, srz, _ = ALAS["seca"]
    for lado in (-1, 1):
        bx = sx + lado * 19
        r.caja(bx - 2, sy + 7, sz - 14, bx + 2, sy + 7, sz + 14, "minecraft:mangrove_planks")
        r.caja(bx - 2, sy + 8, sz - 14, bx - 2 if lado < 0 else bx + 2, sy + 9, sz + 14,
               "minecraft:mangrove_fence")
    for x, z in ((sx - 12, sz - 8), (sx + 9, sz - 2), (sx - 4, sz + 8), (sx + 14, sz + 11)):
        r.caja(x - 2, sy - 1, z - 2, x + 2, sy - 1, z + 2, "minecraft:mud")
    for x, y, z in ((sx - 18, sy + 5, sz - 12), (sx + 17, sy + 8, sz), (sx - 7, sy + 11, sz + 13)):
        r.put(x, y, z, "minecraft:cobweb")
    r.caja(sx - 2, sy, sz + 15, sx + 2, sy + 1, sz + 18, "minecraft:oxidized_cut_copper")
    r.put(sx, sy + 2, sz + 16, "minecraft:waxed_oxidized_copper_grate")
    r.ancla(sx, sy + 3, sz + 16, "topos_a_llave_seca")


def _cripta(r):
    """Cripta circular con sarcófagos, puerta de dos llaves y ancla del Guardián Mohoso."""
    cx, cy, cz, _, _, _ = CRIPTA
    for a in range(0, 360, 45):
        x = round(cx + 17 * math.cos(math.radians(a)))
        z = round(cz + 14 * math.sin(math.radians(a)))
        r.caja(x - 2, cy, z - 1, x + 2, cy + 1, z + 1, "minecraft:mossy_stone_bricks")
        r.caja(x - 1, cy + 2, z, x + 1, cy + 2, z, "minecraft:chiseled_stone_bricks")
    r.caja(cx - 8, cy, cz + 17, cx + 8, cy + 12, cz + 20, "minecraft:deepslate_bricks")
    r.caja(cx - 4, cy + 1, cz + 16, cx + 4, cy + 8, cz + 20, "minecraft:barrier")
    for x in (-2, 2):
        r.put(cx + x, cy + 5, cz + 15, "minecraft:oxidized_copper_bulb[lit=false]")
    for x1, y1, z1, x2, y2, z2 in SELLOS_CRIPTA:
        r.caja(x1, y1, z1, x2, y2, z2, "minecraft:barrier")
    r.caja(*SELLO_GUARDIAN, "minecraft:barrier")
    r.caja(cx - 3, cy, cz - 1, cx + 3, cy, cz + 3, "minecraft:moss_block")
    r.ancla(cx, cy + 1, cz + 1, "topos_a_guardian_mohoso")


def _decorar_niveles_profundos(r):
    """Hitos visuales de Raíces, Lodo, Huesos y la arena final."""
    # Raíces: columnas orgánicas que bajan del techo y núcleo verde central.
    x, y, z, rx, rz, alto = NIVELES_PROFUNDOS["raices"]
    for dx, dz, grosor in ((-18, -12, 2), (17, -9, 2), (-10, 13, 3), (15, 14, 2), (0, -18, 2)):
        for yy in range(y, y + alto - 2):
            desvio = round(math.sin((yy - y) * 0.45 + dx) * 1.5)
            r.caja(x + dx + desvio - grosor // 2, yy, z + dz - grosor // 2,
                   x + dx + desvio + grosor // 2, yy, z + dz + grosor // 2, "minecraft:mangrove_roots")
    r.caja(x - 3, y, z - 3, x + 3, y + 2, z + 3, "minecraft:moss_block")
    r.put(x, y + 3, z, "minecraft:verdant_froglight")
    r.ancla(x, y + 1, z, "topos_a_nivel_raices")
    for a in range(0, 360, 45):
        cx, cz = round(x + 23 * math.cos(math.radians(a))), round(z + 19 * math.sin(math.radians(a)))
        r.put(cx, y, cz, f'minecraft:chest[facing=north]{{LootTable:"{LOOT_T2}"}}')
    # Lodo: pirámide escalonada, charcos y piso lento.
    x, y, z, rx, rz, alto = NIVELES_PROFUNDOS["lodo"]
    for k in range(5):
        r.caja(x - 12 + 2 * k, y + k, z - 10 + 2 * k, x + 12 - 2 * k, y + k,
               z + 10 - 2 * k, "minecraft:mud_bricks" if k % 2 else "minecraft:packed_mud")
    for dx, dz in ((-20, -12), (19, -10), (-18, 13), (20, 12)):
        r.caja(x + dx - 4, y - 1, z + dz - 3, x + dx + 4, y - 1, z + dz + 3, "minecraft:mud")
        r.caja(x + dx - 2, y, z + dz - 1, x + dx + 2, y, z + dz + 1, "minecraft:water")
    r.put(x, y + 5, z, "minecraft:ochre_froglight")
    r.ancla(x, y + 6, z, "topos_a_nivel_lodo")
    for a in range(22, 382, 45):
        cx, cz = round(x + 24 * math.cos(math.radians(a))), round(z + 19 * math.sin(math.radians(a)))
        r.put(cx, y, cz, f'minecraft:chest[facing=north]{{LootTable:"{LOOT_T3}"}}')
    # Huesos: costillas monumentales y cráneo/altar del Pescador Hueco.
    x, y, z, rx, rz, alto = NIVELES_PROFUNDOS["huesos"]
    for dz in (-15, -9, -3, 3, 9, 15):
        for dx in range(-19, 20):
            altura = max(0, 13 - abs(dx) // 2)
            if altura > 2:
                r.put(x + dx, y + altura, z + dz, "minecraft:bone_block[axis=x]")
        for lado in (-1, 1):
            r.caja(x + lado * 19, y, z + dz, x + lado * 19, y + 5, z + dz, "minecraft:bone_block")
    r.caja(x - 6, y, z - 5, x + 6, y + 5, z + 3, "minecraft:bone_block")
    r.caja(x - 3, y + 1, z - 6, x + 3, y + 3, z - 5, "minecraft:air")
    r.put(x - 3, y + 4, z - 6, "minecraft:soul_lantern")
    r.put(x + 3, y + 4, z - 6, "minecraft:soul_lantern")
    r.ancla(x, y + 1, z + 8, "topos_a_nivel_huesos")
    for a in range(0, 360, 45):
        cx, cz = round(x + 22 * math.cos(math.radians(a))), round(z + 18 * math.sin(math.radians(a)))
        r.put(cx, y, cz, f'minecraft:chest[facing=north]{{LootTable:"{LOOT_T4}"}}')
    # Cámara: estanque central y mangle gigante que domina la arena.
    x, y, z, rx, rz, alto = NIVELES_PROFUNDOS["camara"]
    for dx in range(-11, 12):
        for dz in range(-9, 10):
            if (dx / 11) ** 2 + (dz / 9) ** 2 <= 1:
                r.put(x + dx, y - 1, z + dz, "minecraft:mud")
                r.put(x + dx, y, z + dz, "minecraft:water")
    for yy in range(y, y + 23):
        ancho = 3 if yy < y + 12 else 2
        r.caja(x - ancho, yy, z - ancho, x + ancho, yy, z + ancho, "minecraft:mangrove_log[axis=y]")
    for dx, dz in ((-9, -7), (9, -7), (-9, 7), (9, 7)):
        for bx, by, bz in r.curva([(x, y + 4, z), (x + dx, y + 9, z + dz), (x + 2 * dx, y + 15, z + 2 * dz)]):
            r.caja(bx - 1, by, bz - 1, bx + 1, by + 1, bz + 1, "minecraft:mangrove_log")
    for dx in range(-18, 19):
        for dy in range(0, 7):
            for dz in range(-16, 17):
                if (dx / 18) ** 2 + ((dy - 3) / 4) ** 2 + (dz / 16) ** 2 <= 1:
                    r.put(x + dx, y + 19 + dy, z + dz, "minecraft:mangrove_leaves[persistent=true]")
    for dx, dz in ((-24, -19), (24, -19), (-24, 19), (24, 19)):
        r.put(x + dx, y, z + dz, "minecraft:cauldron")
        r.put(x + dx, y - 1, z + dz, "minecraft:soul_campfire[lit=true]")
    r.ancla(x, y + 1, z + 14, "topos_a_nivel_camara")
    for a in range(22, 382, 45):
        cx, cz = round(x + 27 * math.cos(math.radians(a))), round(z + 22 * math.sin(math.radians(a)))
        r.put(cx, y, cz, f'minecraft:chest[facing=north]{{LootTable:"{LOOT_T4}"}}')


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


def _sellar_entrada(r):
    x1, y1, z1, x2, y2, z2 = ENTRADA
    for x in range(x1, x2 + 1):
        for y in range(y1, y2 + 1):
            for z in range(z1, z2 + 1):
                if r.get(x, y, z) == "minecraft:air":
                    r.put(x, y, z, "minecraft:barrier")


def _sellar_niveles(r):
    for nivel, (x1, y1, z1, x2, y2, z2) in SELLOS_NIVEL.items():
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    if r.get(x, y, z) in ("minecraft:air", "minecraft:water"):
                        r.put(x, y, z, "minecraft:barrier")
    for (x, y, z), bloque in NUCLEOS.values():
        r.put(x, y, z, bloque)


def puntos_olas(nivel, n=8):
    """Puntos (dx, dy, dz) relativos al núcleo del nivel donde aparecen las oleadas: aire con piso, a 10-16 bloques."""
    import math as _m
    r = rejilla()
    (nx, ny, nz), _ = NUCLEOS[nivel]
    piso = NIVELES_PROFUNDOS[nivel][1]
    out = []
    for k in range(n):
        a = 2 * _m.pi * k / n
        for rad in (12, 14, 10, 16):
            x, z = nx + round(rad * _m.cos(a)), nz + round(rad * _m.sin(a))
            hecho = False
            for y in range(piso - 2, piso + 8):
                if r.es_aire(x, y, z) and r.es_aire(x, y + 1, z) and not r.es_aire(x, y - 1, z)                         and r.get(x, y - 1, z) != "minecraft:water":
                    out.append((x - nx, y - ny, z - nz))
                    hecho = True
                    break
            if hecho:
                break
    return out


def construir():
    """Arma la rejilla del Templo (Subida 1) y la deja en el módulo (`templo._r`)."""
    global _r
    r = E.Rejilla(CAJA[0], CAJA[3], CAJA[1], CAJA[4], CAJA[2], CAJA[5], semilla=1408, etiqueta="topos_obra_templo")
    _excavar(r)
    r.cascara(barreras_bajo=-12)
    _hondonada(r)
    _fronton(r)
    _sellar_entrada(r)
    _atrio(r)
    _galeria_y_alas(r)
    _cripta(r)
    _decorar_niveles_profundos(r)
    _sellar_niveles(r)
    _r = r
    return r


def pasos():
    return (_r or construir()).pasos()


def rejilla():
    return _r or construir()
