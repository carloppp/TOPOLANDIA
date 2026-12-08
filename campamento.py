"""Campamento de Topolandia (spawn) y su entorno, construidos por código (v0.8.5).

Origen = bloque de los pies del admin (y=0). El suelo del campamento queda en y=-1.
Se modela todo en una grilla de vóxeles (disco de radio RT) y se convierte en comandos
fill/setblock relativos (~x ~y ~z) que se ejecutan 'at' el marcador de origen.

Contenido:
- Empalizada redonda (radio ~RC) con 4 torres de vigía y puertas al norte, sur y oeste.
- Plaza central orgánica con hoguera mayor sobre un estrado, bancas y tótems con faroles de cobre.
- Torre del Cartógrafo (redonda, techo cónico de pizarra), Forja del Calderero (horno de
  ladrillo con chimenea, taller con techo de cobre), Almacén, carpas alrededor de una fogata,
  granja, puestos de mercado y tablón de bienvenida junto al spawn.
- Entorno: colinas suaves, bosque, estanque con muelle, camino minero con rieles hasta el
  Pozo Viejo (tapiado), aserradero al oeste, mirador al este, camino de faroles al sur.
"""
import math
import random

import numpy as np

RT = 60              # radio total de la obra (121x121)
RC = 30              # radio de la empalizada
SPAWN = (0, 0, 22)
ANCLAS = {"cartografo": (14, 0, -14), "calderero": (-11, 0, -11), "cajero": (-31, 0, 40), "buzon": (-4, 0, 25)}
YMIN, YMAX = -6, 40

_rng = random.Random(1412)


# ----------------------------------------------------------------------------- ruido
def _h(ix, iz, s):
    n = (int(ix) * 374761393 + int(iz) * 668265263 + int(s) * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def ruido(x, z, esc, s=0):
    fx, fz = x / esc, z / esc
    ix, iz = math.floor(fx), math.floor(fz)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)
    a = _h(ix, iz, s) + (_h(ix + 1, iz, s) - _h(ix, iz, s)) * tx
    b = _h(ix, iz + 1, s) + (_h(ix + 1, iz + 1, s) - _h(ix, iz + 1, s)) * tx
    return a + (b - a) * tz


def fbm(x, z, esc, s=0):
    return ruido(x, z, esc, s) * 0.6 + ruido(x, z, esc / 2, s + 7) * 0.3 + ruido(x, z, esc / 4, s + 13) * 0.1


def _ss(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mc(b):
    return b if ":" in b else "minecraft:" + b


# ----------------------------------------------------------------------------- modelo
# Bloques que necesitan apoyo o son fluidos: se colocan después de todos los sólidos.
FRAGILES = ("lantern", "torch", "carpet", "rail", "ladder", "sign", "_bed", "door", "grass", "fern",
            "poppy", "dandelion", "cornflower", "daisy", "bluet", "allium", "tulip", "lily", "sugar_cane", "wheat",
            "carrots", "potatoes", "beetroots", "bush", "leaf_litter", "wildflowers", "water", "lava", "cobweb",
            "candle", "chain", "campfire", "sweet_berry", "lever", "pressure_plate")


class Mundo:
    def __init__(self):
        self.W = 2 * RT + 1
        self.Hh = YMAX - YMIN + 1
        self.v = np.full((self.W, self.Hh, self.W), -1, dtype=np.int16)
        self.pal = []
        self.idx = {}
        self.ocup = np.zeros((self.W, self.W), dtype=bool)     # columnas con construcción
        self.extra = []      # (orden, cmd): carteles, camas, plantas dobles
        self.arboles = []    # (x, y, z, feature)
        self.hmap = np.full((self.W, self.W), -1, dtype=np.int16)

    @staticmethod
    def dentro(x, z):
        return x * x + z * z <= RT * RT

    def _i(self, b):
        b = mc(b)
        if b not in self.idx:
            self.idx[b] = len(self.pal)
            self.pal.append(b)
        return self.idx[b]

    def set(self, x, y, z, b, marcar=True):
        if not (-RT <= x <= RT and -RT <= z <= RT and YMIN <= y <= YMAX) or not self.dentro(x, z):
            return
        self.v[x + RT, y - YMIN, z + RT] = self._i(b)
        if marcar and "air" not in b:
            self.ocup[x + RT, z + RT] = True

    def get(self, x, y, z):
        if not (-RT <= x <= RT and -RT <= z <= RT and YMIN <= y <= YMAX):
            return None
        i = self.v[x + RT, y - YMIN, z + RT]
        return None if i < 0 else self.pal[i]

    def fill(self, x1, y1, z1, x2, y2, z2, b, marcar=True):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    self.set(x, y, z, b, marcar)

    def suelo(self, x, z):
        return int(self.hmap[x + RT, z + RT])

    def libre(self, x, z, r=0):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                X, Z = x + dx + RT, z + dz + RT
                if not (0 <= X < self.W and 0 <= Z < self.W) or self.ocup[X, Z]:
                    return False
        return True

    def cmd(self, orden, c):
        self.extra.append((orden, c))

    def doble(self, x, y, z, b):
        """Plantas de dos mitades: abajo y luego arriba."""
        if self.get(x, y + 1, z) != "minecraft:air":
            return
        self.cmd(y, f"setblock ~{x} ~{y} ~{z} {mc(b)}[half=lower]")
        self.cmd(y, f"setblock ~{x} ~{y + 1} ~{z} {mc(b)}[half=upper]")

    def cama(self, x, y, z, facing, color):
        dx, dz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[facing]
        self.set(x, y, z, "minecraft:air")
        self.set(x + dx, y, z + dz, "minecraft:air")
        self.cmd(y + 0.5, f"setblock ~{x} ~{y} ~{z} minecraft:{color}_bed[facing={facing},part=foot]")
        self.cmd(y + 0.5, f"setblock ~{x + dx} ~{y} ~{z + dz} minecraft:{color}_bed[facing={facing},part=head]")
        self.ocup[x + RT, z + RT] = True

    def cartel(self, x, y, z, bloque, lineas, color=None, glow=False):
        m = ",".join('"' + t.replace('"', "'") + '"' for t in (list(lineas) + ["", "", "", ""])[:4])
        extra = (f'color:"{color}",' if color else "") + ("has_glowing_text:1b," if glow else "")
        self.set(x, y, z, "minecraft:air")
        self.cmd(y + 0.9, f"setblock ~{x} ~{y} ~{z} {mc(bloque)}{{front_text:{{{extra}messages:[{m}]}}}}")
        self.ocup[x + RT, z + RT] = True

    def arbol(self, x, z, feature):
        self.arboles.append((x, self.suelo(x, z) + 1, z, feature))


# ----------------------------------------------------------------------------- terreno
def _dist_seg(px, pz, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    L = vx * vx + vz * vz
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * vx + (pz - az) * vz) / L))
    return math.hypot(px - (ax + t * vx), pz - (az + t * vz))


# Caminos: (puntos, semiancho). Se dibujan con un leve serpenteo.
CAMINOS_INT = [
    ([(0, 9), (1, 16), (0, 24), (0, 31)], 2.2),          # plaza -> puerta sur (spawn)
    ([(0, -9), (-1, -18), (0, -26), (0, -31)], 2.0),     # plaza -> puerta norte
    ([(6, -7), (9, -10), (11, -11)], 1.6),               # plaza -> torre del Cartógrafo
    ([(-6, -7), (-8, -9), (-10, -10)], 1.6),              # plaza -> forja
    ([(-9, 2), (-14, 4), (-17, 5)], 1.5),                 # plaza -> almacén
    ([(-12, 3), (-20, 1), (-31, 0)], 1.5),               # -> puerta oeste
    ([(8, 4), (11, 8), (13, 10)], 1.4),                  # plaza -> fogata de las carpas
    ([(-5, 9), (-8, 14), (-9, 19)], 1.3),                # plaza -> granja
]
CAMINOS_EXT = [
    ([(0, -31), (1, -36), (0, -43)], 2.2),     # camino minero al Pozo Viejo
    ([(0, 31), (-1, 40), (1, 49), (0, 60)], 2.4),        # camino de llegada (sur)
    ([(-31, 0), (-37, 3), (-42, 4)], 1.8),               # aserradero
    ([(1, -35), (12, -33), (24, -29), (34, -22), (40, -15)], 1.3),   # sendero al mirador
    ([(2, 42), (14, 39), (24, 34), (29, 31)], 1.2),      # sendero al estanque
    ([(0, 41), (-3, 41)], 1.8),                           # al Salón de la Fortuna (casino)
]
ESTANQUE = (38, 28, 6.5)
# Zonas protegidas (modo aventura para jugadores en survival): (x, y, z, radio)
# El campamento entero (empalizada y torres) y las obras de afuera. El bosque y las colinas no.
POZO = (0, -49)           # centro del montículo del Pozo Viejo
MIRADOR = (44, -14)
ASERRADERO = (-45, 6)
CASINO_CAJA = (-34, -8, 33, 48)   # Salón de la Fortuna: x1, x2, z1, z2 (muros)
CASINO = (-21, 40)
# Tragamonedas: (x0, z de la fila trasera, hacia dónde mira). Solo en los muros laterales (norte y sur),
# 4 por lado entre los postes de abeto; el centro queda libre y el Cajero al fondo (oeste).
CASINO_POSTES = (-34, -28, -23, -18, -13, -8)
MAQUINAS = ([(x0, 34, "south") for x0 in (-27, -22, -17, -12)]
            + [(x0, 47, "north") for x0 in (-27, -22, -17, -12)])
ZONAS = [(0, 0, 0, 35), (CASINO[0], 1, CASINO[1], 18), (POZO[0], 2, POZO[1] + 1, 14), (ASERRADERO[0], 0, ASERRADERO[1] + 1, 11),
         (MIRADOR[0], 8, MIRADOR[1], 11), (ESTANQUE[0] - 5, 0, ESTANQUE[1], 5), (5, 1, 55, 3)]


def _terreno(m):
    W = m.W
    segs = []
    for pts, w in CAMINOS_INT + CAMINOS_EXT:
        for a, b in zip(pts, pts[1:]):
            segs.append((a, b, w))
    m.camino = np.full((W, W), 99.0, dtype=np.float32)
    m.zona = {}
    for X in range(W):
        x = X - RT
        for Z in range(W):
            z = Z - RT
            r = math.hypot(x, z)
            if r > RT:
                continue
            serp = (ruido(x, z, 9, 3) - 0.5) * 1.6
            d = min(_dist_seg(x + serp, z, ax, az, bx, bz) - w for (ax, az), (bx, bz), w in segs)
            m.camino[X, Z] = d
            # Colinas fuera de la empalizada, que vuelven a nivel en el borde
            colina = _ss(RC + 3, RC + 13, r) * (1 - _ss(RT - 9, RT - 1, r))
            h = colina * (fbm(x, z, 22, 5) * 8.0 - 1.4)
            h *= 1.0 + 0.6 * _ss(-10, -40, z)       # más altas al norte (bosque)
            h *= 1.0 - 0.5 * _ss(20, 45, z)         # suaves al sur (llegada)
            h = -1 + max(0.0, h) * _ss(0.5, 5.0, d)
            for (cx, cz, rr, base) in ((MIRADOR[0], MIRADOR[1], 4, 2), (ASERRADERO[0], ASERRADERO[1], 9, -1),
                                       (CASINO[0], CASINO[1], 16, -1)):
                dd = math.hypot(x - cx, z - cz)
                if dd < rr + 5:
                    t = _ss(rr, rr + 5, dd)
                    h = base * (1 - t) + h * t
            ex, ez, er = ESTANQUE
            de = math.hypot(x - ex, (z - ez) * 1.25) - er * (0.85 + 0.3 * ruido(x, z, 4, 21))
            m.zona[(x, z)] = de
            if de < 3:
                h = min(h, -1)
            hi = int(round(h))
            if de < 0:
                hi = -2 - min(2, int(-de))
            m.hmap[X, Z] = hi


def _suelo_material(m, x, z):
    d = m.camino[x + RT, z + RT]
    r = math.hypot(x, z)
    n = ruido(x, z, 5, 40)
    q = _h(x, z, 123)
    if d < 0:
        if q < 0.12:
            return "minecraft:coarse_dirt"
        if q < 0.19:
            return "minecraft:gravel" if r > RC else "minecraft:packed_mud"
        return "minecraft:dirt_path"
    if d < 0.8 and q < 0.5:
        return "minecraft:coarse_dirt" if q < 0.3 else "minecraft:dirt_path"
    if r > RC + 2:
        if z < -34 and n > 0.62:
            return "minecraft:podzol"
        if n < 0.12:
            return "minecraft:coarse_dirt"
        if z < -20 and abs(x) > 20 and 0.44 < n < 0.5:
            return "minecraft:moss_block"
    return "minecraft:grass_block"


def _llenar_terreno(m):
    W = m.W
    AIR, DIRT = m._i("air"), m._i("dirt")
    for X in range(W):
        x = X - RT
        for Z in range(W):
            z = Z - RT
            if not m.dentro(x, z):
                continue
            h = m.suelo(x, z)
            col = m.v[X, :, Z]
            col[:] = AIR
            col[:h - YMIN] = DIRT
            col[h - YMIN] = m._i(_suelo_material(m, x, z))
            de = m.zona[(x, z)]
            if de < 0:          # estanque: agua a ras del suelo (y=-1)
                col[h - YMIN] = m._i("sand" if de > -1.2 else "gravel")
                for y in range(h + 1, 0):
                    col[y - YMIN] = m._i("water")
            elif de < 1.3 and h <= -1:
                col[h - YMIN] = m._i("sand" if ruido(x, z, 3, 2) > .4 else "gravel")


# ----------------------------------------------------------------------------- utilidades de obra
def _techo_dos_aguas(m, x1, x2, z1, z2, y, esc, lleno, eje="z", vol=1):
    """Techo de escaleras a dos aguas. eje = dirección de la cumbrera; vol = alero."""
    if eje == "z":
        a, b = x1 - vol, x2 + vol
        while a <= b:
            if a == b:
                m.fill(a, y, z1 - vol, a, y, z2 + vol, lleno)
                break
            m.fill(a, y, z1 - vol, a, y, z2 + vol, f"{esc}[facing=east,half=bottom]")
            m.fill(b, y, z1 - vol, b, y, z2 + vol, f"{esc}[facing=west,half=bottom]")
            if b - a == 1:
                break
            a, b, y = a + 1, b - 1, y + 1
    else:
        a, b = z1 - vol, z2 + vol
        while a <= b:
            if a == b:
                m.fill(x1 - vol, y, a, x2 + vol, y, a, lleno)
                break
            m.fill(x1 - vol, y, a, x2 + vol, y, a, f"{esc}[facing=south,half=bottom]")
            m.fill(x1 - vol, y, b, x2 + vol, y, b, f"{esc}[facing=north,half=bottom]")
            if b - a == 1:
                break
            a, b, y = a + 1, b - 1, y + 1
    return y


def _hacia(dx, dz):
    if abs(dx) >= abs(dz):
        return "east" if dx > 0 else "west"
    return "south" if dz > 0 else "north"


def _cono(m, cx, cz, y0, r0, paso, esc, lleno):
    """Techo cónico: anillos que se cierran, con escaleras mirando al centro."""
    y, r = y0, r0
    while r > 0.7:
        celdas = {(x, z) for x in range(int(cx - r - 1), int(cx + r + 2)) for z in range(int(cz - r - 1), int(cz + r + 2))
                  if math.hypot(x - cx, z - cz) <= r}
        for (x, z) in celdas:
            borde = any((x + a, z + b) not in celdas for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            m.set(x, y, z, f"{esc}[facing={_hacia(cx - x, cz - z)},half=bottom]" if borde else lleno)
        y += 1
        r -= paso
    m.set(cx, y, cz, lleno)
    return y + 1


def _piedra(x, y, z, paleta):
    return mc(paleta[int(_h(x * 7 + y, z * 3 - y, 99) * len(paleta)) % len(paleta)])


PIEDRA = ["stone_bricks"] * 4 + ["mossy_stone_bricks", "cracked_stone_bricks", "cobblestone", "andesite", "tuff"]
PIEDRA_OSC = ["deepslate_bricks"] * 3 + ["cracked_deepslate_bricks", "cobbled_deepslate", "deepslate_tiles", "polished_deepslate"]
DIRS = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}


def _farol(m, x, z, y=0, lado="east", cobre=True):
    """Poste de tronco con brazo y farol colgante."""
    m.set(x, y - 1, z, "minecraft:cobblestone", marcar=False)
    m.fill(x, y, z, x, y + 3, z, "minecraft:spruce_log[axis=y]")
    dx, dz = DIRS[lado]
    m.set(x + dx, y + 3, z + dz, "minecraft:spruce_fence")
    m.set(x + dx, y + 2, z + dz, "minecraft:lantern[hanging=true]" if cobre else "minecraft:lantern[hanging=true]")
    m.set(x, y + 4, z, "minecraft:spruce_slab[type=bottom]")


# ----------------------------------------------------------------------------- campamento
def _plaza(m):
    pal = ["stone_bricks", "stone_bricks", "polished_andesite", "cracked_stone_bricks", "mossy_stone_bricks",
           "andesite", "tuff_bricks"]
    for x in range(-13, 14):
        for z in range(-13, 14):
            d = math.hypot(x, z)
            lim = 9.5 + 2.2 * (ruido(x, z, 5, 8) - 0.5) * 2
            if d > lim:
                continue
            q = _h(x, z, 7)
            if d > lim - 1.6 and q < 0.55:
                b = ["cobblestone", "gravel", "coarse_dirt", "mossy_cobblestone"][int(q * 7.2) % 4]
            elif d > lim - 2.5:
                b = ["cobblestone", "andesite", "stone_bricks", "mossy_cobblestone"][int(q * 4) % 4]
            else:
                b = _piedra(x, 0, z, pal)
            m.set(x, -1, z, b, marcar=False)
            m.ocup[x + RT, z + RT] = True       # sin pasto sobre la plaza
    # Rosa de los vientos de cobre
    for ang in range(0, 360, 45):
        for k in (5, 6, 7) if ang % 90 == 0 else (5, 6):
            x, z = round(math.cos(math.radians(ang)) * k), round(math.sin(math.radians(ang)) * k)
            m.set(x, -1, z, "minecraft:waxed_cut_copper" if ang % 90 == 0 else "minecraft:waxed_exposed_cut_copper", marcar=False)
    # Estrado de la Hoguera Mayor
    for x in range(-4, 5):
        for z in range(-4, 5):
            d = math.hypot(x, z)
            if d <= 2.6:
                m.set(x, 0, z, "minecraft:chiseled_stone_bricks" if (x + z) % 2 == 0 else "minecraft:polished_andesite")
            elif d <= 3.6:
                m.set(x, 0, z, f"minecraft:stone_brick_stairs[facing={_hacia(-x, -z)},half=bottom]")
    for x in (-1, 0, 1):
        for z in (-1, 0, 1):
            m.set(x, 1, z, "minecraft:campfire[lit=true,signal_fire=false]")
    m.set(0, 0, 0, "minecraft:hay_block[axis=y]")
    m.set(0, 1, 0, "minecraft:campfire[lit=true,signal_fire=true]")
    # Bancas de tronco en arco
    for ang in (22, 68, 112, 158, 202, 248, 292, 338):
        a = math.radians(ang)
        x, z = round(math.cos(a) * 5.8), round(math.sin(a) * 5.8)
        eje = "z" if abs(math.cos(a)) > abs(math.sin(a)) else "x"
        for k in (-1, 0, 1):
            dx, dz = (0, k) if eje == "z" else (k, 0)
            if m.get(x + dx, 0, z + dz) == "minecraft:air":
                m.set(x + dx, 0, z + dz, f"minecraft:stripped_spruce_log[axis={eje}]")
    # Tótems con faroles de cobre en las diagonales
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        x, z = 7 * sx, 7 * sz
        m.set(x, -1, z, "minecraft:stone_bricks", marcar=False)
        m.set(x, 0, z, "minecraft:chiseled_stone_bricks")
        m.fill(x, 1, z, x, 4, z, "minecraft:stripped_dark_oak_log[axis=y]")
        m.set(x, 5, z, "minecraft:dark_oak_planks")
        for dx, dz in DIRS.values():
            m.set(x + dx, 5, z + dz, f"minecraft:dark_oak_stairs[facing={_hacia(-dx, -dz)},half=top]")
            m.set(x + dx, 4, z + dz, "minecraft:lantern[hanging=true]")
        m.set(x, 6, z, "minecraft:lightning_rod[facing=up]")
    for x, z, b in ((3, 8, "potted_fern"), (-3, 8, "barrel[facing=up]"), (8, -2, "decorated_pot[facing=west]"),
                    (-8, 2, "potted_red_tulip")):
        if m.get(x, 0, z) == "minecraft:air":
            m.set(x, 0, z, "minecraft:" + b)


def _torre_cartografo(m):
    cx, cz = 15, -15
    hacia_plaza = math.atan2(-cz, -cx)
    R0, R1 = 5.4, 6.2

    def dif_ang(x, z, ref):
        ang = math.atan2(z - cz, x - cx)
        return abs((ang - ref + math.pi) % (2 * math.pi) - math.pi)
    for x in range(cx - 8, cx + 9):
        for z in range(cz - 8, cz + 9):
            d = math.hypot(x - cx, z - cz)
            if d > R1 + 1.0:
                continue
            m.set(x, -1, z, _piedra(x, -1, z, PIEDRA), marcar=False)
            dif = dif_ang(x, z, hacia_plaza)
            if d <= R0 - 1:
                m.set(x, -1, z, "minecraft:spruce_planks" if (x + z) % 3 else "minecraft:dark_oak_planks", marcar=False)
                m.fill(x, 0, z, x, 3, z, "minecraft:air")
                m.set(x, 4, z, "minecraft:spruce_planks")
                m.fill(x, 5, z, x, 10, z, "minecraft:air")
            elif d <= R0:
                for y in range(0, 4):
                    abierta = dif < 0.42 and y <= 2
                    ventana = y in (1, 2) and (abs(dif - 1.6) < 0.15 or abs(dif - 2.6) < 0.15)
                    b = "minecraft:air" if abierta else ("minecraft:brown_stained_glass" if ventana else _piedra(x, y, z, PIEDRA))
                    m.set(x, y, z, b)
            if R0 - 1 < d <= R1:
                ang = math.degrees(math.atan2(z - cz, x - cx)) % 45
                m.set(x, 4, z, "minecraft:stripped_spruce_log[axis=y]" if d > R1 - 0.7 else "minecraft:spruce_planks")
                if d > R1 - 1:
                    for y in range(5, 11):
                        if ang < 7:
                            b = "minecraft:stripped_spruce_log[axis=y]"
                        elif y in (5, 10):
                            b = "minecraft:spruce_planks"
                        elif y in (7, 8) and 18 < ang < 30:
                            b = "minecraft:light_blue_stained_glass"
                        else:
                            b = "minecraft:calcite"
                        m.set(x, y, z, b)
                else:
                    m.fill(x, 5, z, x, 10, z, "minecraft:air")
    # Techo cónico de pizarra y aguja de cobre
    y = _cono(m, cx, cz, 11, 7.6, 0.62, "minecraft:deepslate_tile_stairs", "minecraft:deepslate_tiles")
    m.fill(cx, y, cz, cx, y + 1, cz, "minecraft:copper_chain[axis=y]")
    m.set(cx, y + 2, cz, "minecraft:lightning_rod[facing=up]")
    for ang in range(15, 360, 60):
        a = math.radians(ang)
        x, z = round(cx + math.cos(a) * 6.9), round(cz + math.sin(a) * 6.9)
        if "stairs" in (m.get(x, 11, z) or "") and m.get(x, 10, z) == "minecraft:air":
            m.set(x, 10, z, "minecraft:lantern[hanging=true]")
    # Interior: estantes curvos, mesa de mapas, atril, escalera de mano
    for x in range(cx - 5, cx + 6):
        for z in range(cz - 5, cz + 6):
            d = math.hypot(x - cx, z - cz)
            dif = dif_ang(x, z, hacia_plaza)
            if R0 - 2 < d <= R0 - 1 and dif > 1.0 and x != cx:
                m.set(x, 0, z, "minecraft:bookshelf")
                m.set(x, 1, z, "minecraft:bookshelf" if dif > 1.9 else f"minecraft:chiseled_bookshelf[facing={_hacia(cx - x, cz - z)}]")
    m.set(cx + 2, 0, cz - 1, "minecraft:cartography_table")
    m.set(cx + 2, 0, cz, "minecraft:lectern[facing=west]")
    m.set(cx + 2, 1, cz - 1, "minecraft:candle[candles=3,lit=true]")
    m.fill(cx - 1, -1, cz - 1, cx + 1, -1, cz + 1, "minecraft:red_terracotta", marcar=False)
    m.set(cx, -1, cz, "minecraft:waxed_cut_copper", marcar=False)
    m.set(cx, 3, cz, "minecraft:lantern[hanging=true]")
    for y in range(0, 5):
        m.set(cx, y, cz - 5, _piedra(cx, y, cz - 5, PIEDRA))
        m.set(cx, y, cz - 4, "minecraft:ladder[facing=south]")
    m.fill(cx, 5, cz - 5, cx, 6, cz - 5, "minecraft:calcite")
    m.set(cx, 5, cz - 4, "minecraft:ladder[facing=south]")
    # Piso alto: sala de mapas
    m.set(cx + 3, 5, cz + 1, "minecraft:cartography_table")
    m.set(cx + 3, 5, cz + 2, "minecraft:barrel[facing=up]")
    m.set(cx - 3, 5, cz + 2, "minecraft:chest[facing=east]")
    m.fill(cx - 1, 5, cz - 1, cx + 1, 5, cz + 1, "minecraft:brown_carpet")
    m.set(cx, 9, cz, "minecraft:lantern[hanging=true]")
    m.set(cx, 10, cz, "minecraft:iron_chain[axis=y]")
    # Cartel
    sx, sz = round(cx + math.cos(hacia_plaza) * 8), round(cz + math.sin(hacia_plaza) * 8)
    m.set(sx + 2, 0, sz, "minecraft:spruce_fence")
    m.cartel(sx + 2, 1, sz, "minecraft:spruce_sign[rotation=2]", ["", "Torre del", "Cartógrafo", ""])


def _forja_calderero(m):
    cx, cz = -14, -13
    for x in range(cx - 10, cx + 10):
        for z in range(cz - 9, cz + 9):
            d = math.hypot((x - cx) / 1.15, z - cz)
            if d <= 7.5 + 1.5 * ruido(x, z, 4, 31):
                m.set(x, -1, z, _piedra(x, -1, z, PIEDRA_OSC + ["polished_blackstone_bricks"]), marcar=False)
                m.ocup[x + RT, z + RT] = True
    # Horno colmena de ladrillo (atrás, noroeste)
    kx, kz = cx - 4, cz - 3
    for x in range(kx - 5, kx + 6):
        for z in range(kz - 5, kz + 6):
            for y in range(0, 6):
                d = math.sqrt((x - kx) ** 2 + ((y + 0.3) * 1.15) ** 2 + (z - kz) ** 2)
                if d <= 4.3:
                    if d > 3.2:
                        m.set(x, y, z, "minecraft:bricks" if _h(x, z + y, 5) > 0.2 else "minecraft:mud_bricks")
                    else:
                        m.set(x, y, z, "minecraft:air")
    # Boca del horno hacia el sureste
    for y in (0, 1):
        for k in (0, 1, 2):
            m.set(kx + 2 + k, y, kz + 2, "minecraft:air")
            m.set(kx + 2, y, kz + 2 + k, "minecraft:air")
            m.set(kx + 3, y, kz + 3, "minecraft:air")
    m.fill(kx - 1, -1, kz - 1, kx + 1, -1, kz + 1, "minecraft:magma_block", marcar=False)
    m.set(kx, 0, kz, "minecraft:lava_cauldron")
    m.set(kx - 1, 0, kz, "minecraft:blast_furnace[facing=east,lit=true]")
    m.set(kx, 0, kz - 1, "minecraft:blast_furnace[facing=south,lit=true]")
    # Chimenea alta
    for y in range(3, 17):
        for x in range(kx - 1, kx + 2):
            for z in range(kz - 1, kz + 2):
                borde = x != kx or z != kz
                m.set(x, y, z, ("minecraft:bricks" if y < 15 else "minecraft:polished_blackstone_bricks") if borde else "minecraft:air")
    m.set(kx, 2, kz, "minecraft:hay_block[axis=y]")
    m.set(kx, 3, kz, "minecraft:campfire[lit=true,signal_fire=true]")
    for x, z in ((kx - 2, kz), (kx + 2, kz), (kx, kz - 2), (kx, kz + 2)):
        m.set(x, 14, z, "minecraft:polished_blackstone_bricks")
        m.set(x, 15, z, "minecraft:polished_blackstone_brick_wall[up=true]")
    # Taller abierto con techo de cobre
    x1, x2, z1, z2 = cx - 1, cx + 6, cz - 2, cz + 5
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2), (x1, (z1 + z2) // 2), (x2, (z1 + z2) // 2)):
        m.set(x, 0, z, "minecraft:polished_deepslate")
        m.fill(x, 1, z, x, 4, z, "minecraft:stripped_dark_oak_log[axis=y]")
    m.fill(x1, 5, z1, x2, 5, z1, "minecraft:dark_oak_log[axis=x]")
    m.fill(x1, 5, z2, x2, 5, z2, "minecraft:dark_oak_log[axis=x]")
    m.fill(x1, 5, z1 + 1, x1, 5, z2 - 1, "minecraft:dark_oak_log[axis=z]")
    m.fill(x2, 5, z1 + 1, x2, 5, z2 - 1, "minecraft:dark_oak_log[axis=z]")
    top = _techo_dos_aguas(m, x1, x2, z1, z2, 6, "minecraft:waxed_cut_copper_stairs", "minecraft:waxed_cut_copper", eje="z")
    mid = (x1 + x2) // 2
    m.fill(mid, top, z1 - 1, mid + 1, top, z2 + 1, "minecraft:waxed_cut_copper")
    m.set(mid, top + 1, z1 - 1, "minecraft:lightning_rod[facing=up]")
    m.set(mid, top + 1, z2 + 1, "minecraft:lightning_rod[facing=up]")
    # Puesto de trabajo
    m.set(cx + 1, 0, cz - 1, "minecraft:anvil[facing=east]")
    m.set(cx + 3, 0, cz - 1, "minecraft:smithing_table")
    m.set(cx + 4, 0, cz - 1, "minecraft:grindstone[face=floor,facing=south]")
    m.set(cx + 5, 0, cz - 1, "minecraft:water_cauldron[level=3]")
    m.set(cx + 5, 0, cz + 1, "minecraft:barrel[facing=up]")
    m.set(cx + 5, 0, cz + 2, "minecraft:barrel[facing=west]")
    m.set(cx + 5, 1, cz + 1, "minecraft:raw_copper_block")
    for x, z, b in ((cx + 5, cz + 4, "waxed_copper_block"), (cx + 4, cz + 4, "waxed_exposed_copper"),
                    (cx + 5, cz + 3, "waxed_weathered_copper"), (cx, cz + 4, "waxed_oxidized_copper")):
        m.set(x, 0, z, "minecraft:" + b)
    m.set(cx + 5, 1, cz + 4, "minecraft:lightning_rod[facing=up]")
    m.set(cx, 1, cz + 4, "minecraft:lightning_rod[facing=up]")
    m.set(cx + 2, 4, cz + 1, "minecraft:copper_chain[axis=y]")
    m.set(cx + 2, 3, cz + 1, "minecraft:lantern[hanging=true]")
    m.set(cx + 4, 4, cz + 3, "minecraft:lantern[hanging=true]")
    for x, z, y in ((cx - 7, cz + 3, 0), (cx - 6, cz + 3, 0), (cx - 7, cz + 4, 0), (cx - 7, cz + 3, 1)):
        m.set(x, y, z, "minecraft:copper_ore" if y == 0 else "minecraft:raw_copper_block")
    m.set(cx - 6, 0, cz + 4, "minecraft:coal_block")
    m.set(cx + 2, 0, cz + 7, "minecraft:spruce_fence")
    m.cartel(cx + 2, 1, cz + 7, "minecraft:spruce_sign[rotation=0]", ["", "Forja del", "Calderero", "Cobre Cargado"])


def _almacen(m):
    """Almacén largo (este-oeste) con entramado, techo de dos aguas y portón al norte."""
    cx, cz = -17, 10
    x1, x2, z1, z2 = cx - 6, cx + 6, cz - 4, cz + 4
    m.fill(x1 - 1, -1, z1 - 1, x2 + 1, -1, z2 + 1, "minecraft:cobblestone", marcar=False)
    m.fill(x1 + 1, -1, z1 + 1, x2 - 1, -1, z2 - 1, "minecraft:spruce_planks", marcar=False)
    m.ocup[x1 - 1 + RT:x2 + 2 + RT, z1 - 1 + RT:z2 + 2 + RT] = True
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                m.set(x, 0, z, _piedra(x, 0, z, ["cobblestone", "mossy_cobblestone", "stone_bricks", "andesite"]))
                m.fill(x, 1, z, x, 3, z, "minecraft:spruce_planks")
            else:
                m.fill(x, 0, z, x, 8, z, "minecraft:air")
    for z in (z1, z2):
        for x in range(x1, x2 + 1, 4):
            m.fill(x, 0, z, x, 3, z, "minecraft:stripped_spruce_log[axis=y]")
        m.fill(x1, 4, z, x2, 4, z, "minecraft:stripped_spruce_log[axis=x]")
        for x in (x1 + 2, x1 + 6, x1 + 10):
            m.set(x, 2, z, "minecraft:glass")
    for x in (x1, x2):
        m.fill(x, 0, z1, x, 3, z1, "minecraft:stripped_spruce_log[axis=y]")
        m.fill(x, 0, z2, x, 3, z2, "minecraft:stripped_spruce_log[axis=y]")
        m.fill(x, 4, z1 + 1, x, 4, z2 - 1, "minecraft:stripped_spruce_log[axis=z]")
        for k in range(1, 4):
            m.fill(x, 4 + k, z1 + k, x, 4 + k, z2 - k, "minecraft:dark_oak_planks")
        m.set(x, 2, cz, "minecraft:glass")
        m.set(x, 6, cz, "minecraft:glass")
    # Portón hacia el camino (norte) con faroles
    m.fill(cx - 1, 0, z1, cx + 1, 2, z1, "minecraft:air")
    m.fill(cx - 1, 3, z1, cx + 1, 3, z1, "minecraft:stripped_spruce_log[axis=x]")
    for x in (cx - 2, cx + 2):
        m.fill(x, 0, z1 - 1, x, 2, z1 - 1, "minecraft:spruce_fence")
        m.set(x, 3, z1 - 1, "minecraft:lantern[hanging=false]")
    m.fill(cx - 1, -1, z1 - 3, cx + 1, -1, z1 - 1, "minecraft:dirt_path", marcar=False)
    _techo_dos_aguas(m, x1, x2, z1, z2, 5, "minecraft:spruce_stairs", "minecraft:spruce_planks", eje="x")
    for x in range(x1 + 1, x2):
        m.set(x, 0, z2 - 1, "minecraft:chest[facing=north]" if x % 2 else "minecraft:barrel[facing=north]")
    m.set(x1 + 1, 0, z1 + 1, "minecraft:crafting_table")
    m.set(x1 + 1, 0, z1 + 2, "minecraft:furnace[facing=east]")
    m.set(x1 + 1, 0, z1 + 3, "minecraft:smoker[facing=east]")
    m.set(x2 - 1, 0, z1 + 1, "minecraft:stonecutter[facing=west]")
    m.set(x2 - 1, 0, z1 + 2, "minecraft:loom[facing=west]")
    m.set(x2 - 1, 0, z1 + 3, "minecraft:enchanting_table")
    for x in (cx - 3, cx + 3):
        m.set(x, 7, cz, "minecraft:iron_chain[axis=y]")
        m.set(x, 6, cz, "minecraft:lantern[hanging=true]")
    m.set(cx + 4, 0, z1 - 2, "minecraft:spruce_fence")
    m.cartel(cx + 4, 1, z1 - 2, "minecraft:spruce_sign[rotation=8]", ["", "Almacén", "del grupo", ""])
    for k, x in enumerate(range(x2 + 1, x2 + 3)):
        m.fill(x, 0, z1 + 1, x, 0, z1 + 3, "minecraft:spruce_log[axis=z]")
        m.set(x, 1, z1 + 2, "minecraft:spruce_log[axis=z]") if k == 0 else None


def _carpa(m, cx, cz, abre, lana):
    """Carpa de lana a dos aguas (9 de ancho x 7 de fondo), abierta hacia 'abre', 3 camas."""
    dirs = {"south": ((1, 0), (0, -1)), "north": ((-1, 0), (0, 1)), "east": ((0, -1), (-1, 0)), "west": ((0, 1), (1, 0))}
    (ux, uz), (vx, vz) = dirs[abre]

    def P(u, v):
        return cx + u * ux + v * vx, cz + u * uz + v * vz
    atras = {"south": "north", "north": "south", "east": "west", "west": "east"}[abre]
    color = lana.replace("minecraft:", "").replace("_wool", "")
    eje_u = "x" if ux else "z"
    for u in range(-4, 5):
        for v in range(-3, 4):
            x, z = P(u, v)
            m.set(x, -1, z, "minecraft:spruce_planks" if abs(u) < 4 else f"minecraft:stripped_spruce_log[axis={'z' if ux else 'x'}]", marcar=False)
            alto = 4 - abs(u)
            m.set(x, alto, z, lana)
            for y in range(0, alto):
                m.set(x, y, z, lana if v == 3 else "minecraft:air")
            m.set(x, alto + 1, z, "minecraft:air")
    # Cumbrera de tronco que sobresale y postes de entrada
    for v in range(-4, 5):
        x, z = P(0, v)
        m.set(x, 4, z, f"minecraft:stripped_spruce_log[axis={'z' if ux else 'x'}]")
    for u in (-3, 3):
        x, z = P(u, -3)
        m.set(x, 1, z, "minecraft:air")
        m.set(x, 0, z, "minecraft:spruce_fence")
    x, z = P(0, -4)
    m.set(x, -1, z, "minecraft:spruce_planks", marcar=False)
    m.fill(x, 0, z, x, 3, z, "minecraft:spruce_fence")
    m.set(x, 2, z, "minecraft:spruce_fence")
    x, z = P(0, 0)
    m.set(x, 3, z, "minecraft:lantern[hanging=true]")
    for u in (-2, 0, 2):
        x, z = P(u, 1)
        m.cama(x, 0, z, atras, color)
    x, z = P(0, -1)
    m.set(x, 0, z, f"minecraft:{color}_carpet")
    x, z = P(-3, 2)
    m.set(x, 0, z, "minecraft:barrel[facing=up]")
    x, z = P(3, 2)
    m.set(x, 0, z, f"minecraft:chest[facing={abre}]")
    _ = eje_u


def _carpas(m):
    fx, fz = 15, 10
    for x in range(fx - 2, fx + 3):
        for z in range(fz - 2, fz + 3):
            d = math.hypot(x - fx, z - fz)
            if d <= 2.3:
                m.set(x, -1, z, "minecraft:cobblestone" if d > 1 else "minecraft:magma_block", marcar=False)
    m.set(fx, 0, fz, "minecraft:campfire[lit=true]")
    for x, z, eje in ((fx - 2, fz, "z"), (fx + 2, fz, "z"), (fx, fz + 2, "x")):
        m.set(x, 0, z, f"minecraft:stripped_spruce_log[axis={eje}]")
    _carpa(m, fx, fz - 7, "south", "minecraft:white_wool")
    _carpa(m, fx + 6, fz + 1, "west", "minecraft:light_gray_wool")
    _carpa(m, fx - 2, fz + 8, "north", "minecraft:brown_wool")
    _carpa(m, 24, -2, "west", "minecraft:green_wool")


def _granja(m):
    gx, gz, gr = -14, 21, 6.8
    for x in range(-22, -5):
        for z in range(13, 30):
            d = math.hypot(x - gx, (z - gz) * 1.1)
            if d > gr:
                continue
            m.ocup[x + RT, z + RT] = True
            borde = any(math.hypot(x + a - gx, (z + b - gz) * 1.1) > gr for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if borde:
                m.set(x, -1, z, "minecraft:coarse_dirt", marcar=False)
                m.set(x, 0, z, "minecraft:spruce_fence")
                continue
            if z == gz:
                m.set(x, -1, z, "minecraft:water")
                continue
            m.set(x, -1, z, "minecraft:farmland[moisture=7]", marcar=False)
            c = "wheat" if z < gz - 2 else ("carrots" if z < gz else ("potatoes" if z < gz + 3 else "beetroots"))
            m.set(x, 0, z, f"minecraft:{c}[age={3 if c == 'beetroots' else 7}]")
    ex = max(x for x in range(-22, -5) if math.hypot(x - gx, 0) <= gr)
    m.set(ex, -1, gz, "minecraft:spruce_planks", marcar=False)
    m.set(ex, 0, gz, "minecraft:spruce_fence_gate[facing=east]")
    m.set(gx, -1, gz - 4, "minecraft:dirt", marcar=False)
    m.fill(gx, 0, gz - 4, gx, 1, gz - 4, "minecraft:spruce_fence")
    m.set(gx, 2, gz - 4, "minecraft:hay_block[axis=y]")
    m.set(gx, 3, gz - 4, "minecraft:carved_pumpkin[facing=east]")
    m.set(gx - 1, 2, gz - 4, "minecraft:spruce_fence")
    m.set(gx + 1, 2, gz - 4, "minecraft:spruce_fence")
    m.set(ex + 1, 0, gz + 2, "minecraft:composter[level=4]")
    m.set(ex + 1, 0, gz + 3, "minecraft:hay_block[axis=x]")


def _mercado(m):
    for cx, cz, c1, c2 in ((-7, 12, "red_wool", "white_wool"), (5, 13, "blue_wool", "yellow_wool")):
        for dx in (-2, 2):
            for dz in (-1, 1):
                m.fill(cx + dx, 0, cz + dz, cx + dx, 2, cz + dz, "minecraft:spruce_fence")
        for dx in range(-3, 4):
            c = c1 if dx % 2 == 0 else c2
            m.set(cx + dx, 3, cz - 2, "minecraft:" + c)
            m.fill(cx + dx, 3, cz - 1, cx + dx, 3, cz + 1, "minecraft:" + c)
            m.set(cx + dx, 4, cz, "minecraft:" + c)
        for dx in (-1, 0, 1):
            m.set(cx + dx, 0, cz - 1, "minecraft:barrel[facing=up]" if dx == 0 else "minecraft:spruce_trapdoor[facing=south,half=top,open=false]")
        m.set(cx - 1, 1, cz - 1, "minecraft:decorated_pot[facing=south]")
        m.set(cx + 1, 1, cz - 1, "minecraft:flower_pot")
        m.set(cx, 0, cz + 1, "minecraft:barrel[facing=north]")
        m.set(cx + 1, 0, cz + 1, "minecraft:pumpkin")
        m.set(cx - 1, 0, cz + 1, "minecraft:melon")
        m.set(cx, 2, cz, "minecraft:lantern[hanging=true]")


# Letreros del tablón (sin revelar el plan de la semana)
PLAN = [
    ("", "Bienvenidos", "a Topolandia", ""),
    ("", "Pásenla", "bien", ""),
    ("", "Hablen con el", "Cartógrafo", "cada día"),
    ("", "Su Diario", "les dirá", "qué hacer"),
    ("", "No bajen", "solos", ""),
    ("", "Cuiden el", "Campamento", ""),
    ("", "Suerte,", "aventureros", ""),
]


def _tablon(m):
    """Tablón de bienvenida junto al spawn (al oeste del camino, mirando al este)."""
    x = -5
    for z in (17, 22):
        m.set(x, -1, z, "minecraft:cobblestone", marcar=False)
        m.fill(x, 0, z, x, 3, z, "minecraft:spruce_log[axis=y]")
    m.fill(x, 0, 18, x, 2, 21, "minecraft:spruce_planks")
    m.fill(x, 3, 18, x, 3, 21, "minecraft:stripped_spruce_log[axis=z]")
    m.fill(x - 1, 4, 16, x + 1, 4, 23, "minecraft:spruce_slab[type=bottom]")
    m.set(x + 1, 3, 17, "minecraft:lantern[hanging=true]")
    m.set(x + 1, 3, 22, "minecraft:lantern[hanging=true]")
    huecos = [(2, 18), (2, 19), (2, 20), (2, 21), (1, 18), (1, 19), (1, 20), (1, 21)]
    for (y, z), lineas in zip(huecos, [("", "TOPOLANDIA", "Campamento", "")] + PLAN):
        m.cartel(x + 1, y, z, "minecraft:spruce_wall_sign[facing=east]", lineas)
    m.set(SPAWN[0], -1, SPAWN[2], "minecraft:chiseled_stone_bricks", marcar=False)
    for dx, dz in DIRS.values():
        m.set(SPAWN[0] + dx, -1, SPAWN[2] + dz, "minecraft:polished_andesite", marcar=False)


def _buzon(m):
    """Buzón del Diario junto al tablón (v0.9.12): poste de abeto, caja de madera con tapa y cartel."""
    x, z = ANCLAS["buzon"][0], ANCLAS["buzon"][2]
    m.set(x, -1, z, "minecraft:cobblestone", marcar=False)
    m.set(x, 0, z, "minecraft:spruce_fence")
    m.set(x, 1, z, "minecraft:stripped_spruce_wood[axis=x]")
    m.set(x, 2, z, "minecraft:spruce_slab[type=bottom]")
    m.set(x, 1, z - 1, "minecraft:lever[face=wall,facing=north,powered=false]")
    m.cartel(x + 1, 1, z, "minecraft:spruce_wall_sign[facing=east]", ["✉ BUZÓN ✉", "Diario", "del día", "clic derecho"], color="dark_red")


def _radio_empalizada(ang):
    cerca = min(abs((ang - a + math.pi) % (2 * math.pi) - math.pi) for a in (math.pi / 2, -math.pi / 2, math.pi))
    amp = _ss(0.1, 0.35, cerca)
    return RC + amp * 3.2 * (ruido(math.cos(ang) * 30 + 40, math.sin(ang) * 30 + 40, 11, 17) - 0.5)


def _torre_vigia(m, cx, cz, alto=6, base=0, ent=None):
    """Torre de piedra 5x5 con plataforma, baranda y techo piramidal."""
    ent = ent or _hacia(-cx, -cz)
    for x in range(cx - 2, cx + 3):
        for z in range(cz - 2, cz + 3):
            m.fill(x, -1, z, x, base - 1, z, "minecraft:cobblestone", marcar=False)
            borde = abs(x - cx) == 2 or abs(z - cz) == 2
            for y in range(base, base + alto):
                m.set(x, y, z, _piedra(x, y, z, PIEDRA) if borde else "minecraft:air")
            m.set(x, base + alto, z, "minecraft:spruce_planks")
            m.fill(x, base + alto + 1, z, x, base + alto + 4, z, "minecraft:air")
    dx, dz = DIRS[ent]
    m.fill(cx + 2 * dx, base, cz + 2 * dz, cx + 2 * dx, base + 1, cz + 2 * dz, "minecraft:air")
    lx, lz = cx - dx, cz - dz
    for y in range(base, base + alto + 1):
        m.set(lx, y, lz, f"minecraft:ladder[facing={ent}]")
    for ax, az in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        if (ax, az) != (2 * dx, 2 * dz):
            m.set(cx + ax, base + alto - 2, cz + az, "minecraft:iron_bars")
    for x in range(cx - 2, cx + 3):
        for z in range(cz - 2, cz + 3):
            if abs(x - cx) == 2 and abs(z - cz) == 2:
                m.fill(x, base + alto + 1, z, x, base + alto + 3, z, "minecraft:stripped_spruce_log[axis=y]")
            elif abs(x - cx) == 2 or abs(z - cz) == 2:
                m.set(x, base + alto + 1, z, "minecraft:spruce_fence")
    y, r = base + alto + 4, 3
    while r >= 0:
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                if r > 0 and (abs(x - cx) == r or abs(z - cz) == r):
                    m.set(x, y, z, f"minecraft:spruce_stairs[facing={_hacia(cx - x, cz - z)},half=bottom]")
                else:
                    m.set(x, y, z, "minecraft:spruce_planks")
        y, r = y + 1, r - 1
    m.set(cx, y, cz, "minecraft:spruce_fence")
    m.set(cx, y + 1, cz, "minecraft:lightning_rod[facing=up]")
    m.set(cx, base + alto + 3, cz, "minecraft:lantern[hanging=true]")


def _empalizada(m):
    torres = []
    for ang in (20, 160, 200, 340):
        a = math.radians(ang)
        rr = _radio_empalizada(a)
        torres.append((round(math.cos(a) * rr), round(math.sin(a) * rr)))
    for x in range(-RC - 4, RC + 5):
        for z in range(-RC - 4, RC + 5):
            d = math.hypot(x, z)
            rr = _radio_empalizada(math.atan2(z, x))
            if abs(d - rr) > 0.6:
                continue
            if (abs(x) <= 2 and abs(z) > 20) or (abs(z) <= 1 and x < -20):
                continue        # puertas sur, norte y oeste
            if any(abs(x - tx) <= 2 and abs(z - tz) <= 2 for tx, tz in torres):
                continue
            alto = 4 + (1 if _h(x, z, 77) > 0.5 else 0)
            m.set(x, -1, z, "minecraft:coarse_dirt", marcar=False)
            for y in range(0, alto):
                m.set(x, y, z, "minecraft:spruce_log[axis=y]" if _h(x, z + y, 3) > 0.25 else "minecraft:stripped_spruce_log[axis=y]")
            m.set(x, alto, z, "minecraft:spruce_fence")
            if _h(x, z, 91) < 0.06:
                m.set(x, alto + 1, z, "minecraft:lantern[hanging=false]")
    for tx, tz in torres:
        _torre_vigia(m, tx, tz)
    # Puerta oeste (postigo)
    px = -RC
    for z in (-2, 2):
        m.set(px, -1, z, "minecraft:cobblestone", marcar=False)
        m.fill(px, 0, z, px, 5, z, "minecraft:stripped_spruce_log[axis=y]")
    m.fill(px, 4, -1, px, 4, 1, "minecraft:spruce_log[axis=z]")
    m.fill(px, 5, -3, px, 5, 3, "minecraft:spruce_slab[type=bottom]")
    m.set(px, 3, 0, "minecraft:lantern[hanging=true]")
    # Portadas norte y sur
    for pz in (RC, -RC):
        s = 1 if pz > 0 else -1
        for x0 in (3, -3):
            sx = 1 if x0 > 0 else -1
            for k in (0, 1):
                xx = x0 + sx * k
                for zz in (pz - s, pz, pz + s):
                    m.set(xx, -1, zz, "minecraft:stone_bricks", marcar=False)
                    top = 6 if zz == pz else 4
                    for y in range(0, top + 1):
                        m.set(xx, y, zz, _piedra(xx, y, zz, PIEDRA))
            m.set(x0 + sx, 7, pz, "minecraft:lantern[hanging=false]")
            m.set(x0, 7, pz, "minecraft:stone_brick_wall[up=true]")
        m.fill(-2, 5, pz, 2, 5, pz, "minecraft:stripped_dark_oak_log[axis=x]")
        m.fill(-2, 6, pz, 2, 6, pz, "minecraft:dark_oak_planks")
        m.fill(-3, 7, pz, 3, 7, pz, "minecraft:dark_oak_slab[type=bottom]")
        m.set(-3, 7, pz, "minecraft:stone_brick_wall[up=true]")
        m.set(3, 7, pz, "minecraft:stone_brick_wall[up=true]")
        for x in (-1, 1):
            m.set(x, 4, pz, "minecraft:lantern[hanging=true]")
        fuera = "south" if s > 0 else "north"
        adentro = "north" if s > 0 else "south"
        m.cartel(0, 6, pz + s, f"minecraft:dark_oak_wall_sign[facing={fuera}]",
                 ["", "TOPOLANDIA", "Campamento" if s > 0 else "Puerta norte", ""])
        m.cartel(0, 6, pz - s, f"minecraft:dark_oak_wall_sign[facing={adentro}]",
                 ["", "Hacia el", "valle" if s > 0 else "Pozo Viejo", ""])


def _faroles(m):
    for x, z, lado in ((3, 16, "west"), (-3, 27, "east"), (3, -16, "west"), (-3, -24, "east"),
                       (-10, 6, "east"), (-24, -3, "south"), (11, 5, "north"), (8, -13, "south"), (-8, -12, "south")):
        if m.libre(x, z) and m.camino[x + RT, z + RT] > 0.3:
            _farol(m, x, z, lado=lado)
    for z in range(36, 58, 7):
        x = 4 if (z // 7) % 2 else -4
        if m.libre(x, z):
            _farol(m, x, z, y=m.suelo(x, z) + 1, lado="west" if x > 0 else "east", cobre=False)


# ----------------------------------------------------------------------------- entorno
def _roca(m, cx, cz, r, paleta, cobre=0.0, alto=1.0):
    y0 = m.suelo(cx, cz)
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for z in range(int(cz - r - 1), int(cz + r + 2)):
            for y in range(y0 - 1, y0 + int(r * alto) + 2):
                d = math.sqrt((x - cx) ** 2 + ((y - y0) / alto) ** 2 + (z - cz) ** 2)
                if d <= r * (0.8 + 0.4 * _h(x, z + y, 61)):
                    b = paleta[int(_h(x, y * 5, z) * len(paleta)) % len(paleta)]
                    if cobre and _h(z, x, y) < cobre:
                        b = "copper_ore"
                    m.set(x, y, z, "minecraft:" + b)


def _pozo_viejo(m):
    """Montículo rocoso al norte con la boca de una mina vieja, tapiada."""
    cx, cz = POZO
    paleta = ["stone", "stone", "andesite", "tuff", "cobblestone", "diorite", "stone"]
    for x in range(cx - 14, cx + 15):
        for z in range(cz - 12, cz + 10):
            if not m.dentro(x, z):
                continue
            d = math.hypot((x - cx) / 1.25, z - cz)
            alt = 9.5 * (1 - min(1.0, d / 9.5) ** 1.6) + 2.5 * (ruido(x, z, 4, 55) - 0.5)
            if alt <= 0.5:
                continue
            base = m.suelo(x, z)
            top = max(base, -1 + int(alt))
            for y in range(base, top):
                b = paleta[int(_h(x, y * 3, z) * len(paleta)) % len(paleta)]
                if _h(z, y, x) < 0.07:
                    b = "copper_ore"
                m.set(x, y, z, "minecraft:" + b, marcar=False)
            if top > base:
                m.set(x, top, z, "minecraft:grass_block" if ruido(x, z, 3, 9) > 0.45 else "minecraft:mossy_cobblestone", marcar=False)
                m.hmap[x + RT, z + RT] = top
                m.ocup[x + RT, z + RT] = True
    # Boca de la mina (mirando al sur) con entibado
    zb = cz + 7
    for z in range(cz - 2, zb + 1):
        for x in range(-2, 3):
            m.fill(x, 0, z, x, 4, z, "minecraft:air")
            m.set(x, -1, z, "minecraft:gravel" if abs(x) == 2 else "minecraft:cobblestone", marcar=False)
            m.hmap[x + RT, z + RT] = -1
    for z in range(zb, cz - 2, -3):
        m.fill(-2, 0, z, -2, 3, z, "minecraft:stripped_dark_oak_log[axis=y]")
        m.fill(2, 0, z, 2, 3, z, "minecraft:stripped_dark_oak_log[axis=y]")
        m.fill(-2, 4, z, 2, 4, z, "minecraft:dark_oak_log[axis=x]")
    m.set(0, 3, zb, "minecraft:lantern[hanging=true]")
    m.fill(-2, 0, cz - 3, 2, 5, cz - 3, "minecraft:stone")
    m.fill(-1, 0, cz - 2, 1, 3, cz - 2, "minecraft:dark_oak_planks")
    m.set(0, 2, cz - 2, "minecraft:iron_bars")
    m.set(-1, 3, cz - 1, "minecraft:cobweb")
    m.set(2, 0, cz - 1, "minecraft:cobweb")
    m.cartel(0, 3, cz - 1, "minecraft:dark_oak_wall_sign[facing=south]", ["Pozo Viejo", "CERRADO", "por derrumbe", ""])
    # Rieles desde la puerta norte hasta la boca, con marcos de mina
    for z in range(cz - 1, -RC - 1):
        m.set(1, -1, z, "minecraft:gravel", marcar=False)
        m.set(1, 0, z, "minecraft:rail[shape=north_south]")
    for z in range(-RC - 6, zb, -6):
        m.fill(-2, 0, z, -2, 3, z, "minecraft:stripped_dark_oak_log[axis=y]")
        m.fill(3, 0, z, 3, 3, z, "minecraft:stripped_dark_oak_log[axis=y]")
        m.fill(-2, 4, z, 3, 4, z, "minecraft:dark_oak_log[axis=x]")
        m.set(0, 3, z, "minecraft:lantern[hanging=true]")
    # Malacate sobre el montículo
    hx, hz = cx + 6, cz - 2
    hy = m.suelo(hx, hz)
    for dx in (-1, 1):
        m.fill(hx + dx, hy + 1, hz, hx + dx, hy + 6, hz, "minecraft:stripped_spruce_log[axis=y]")
    m.fill(hx - 1, hy + 7, hz, hx + 1, hy + 7, hz, "minecraft:spruce_log[axis=x]")
    m.fill(hx, hy + 4, hz, hx, hy + 6, hz, "minecraft:iron_chain[axis=y]")
    m.set(hx, hy + 3, hz, "minecraft:lantern[hanging=true]")
    # Carretillas de mineral abandonadas
    for x, z in ((-6, cz + 10), (6, cz + 12)):
        y = m.suelo(x, z) + 1
        m.set(x, y, z, "minecraft:barrel[facing=up]")
        m.set(x + 1, y, z, "minecraft:raw_copper_block")
        m.set(x, y + 1, z, "minecraft:copper_ore")


def _aserradero(m):
    cx, cz = ASERRADERO
    x1, x2, z1, z2 = cx - 3, cx + 3, cz - 6, cz - 2
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            m.set(x, -1, z, "minecraft:coarse_dirt" if _h(x, z, 2) < 0.5 else "minecraft:packed_mud", marcar=False)
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        m.fill(x, 0, z, x, 3 if z == z1 else 2, z, "minecraft:spruce_log[axis=y]")
    m.fill(x1 - 1, 4, z1 - 1, x2 + 1, 4, z1, "minecraft:spruce_slab[type=bottom]")
    m.fill(x1 - 1, 3, z1 + 1, x2 + 1, 3, z2 + 1, "minecraft:spruce_slab[type=top]")
    m.fill(x1 + 1, 0, z1, x2 - 1, 2, z1, "minecraft:spruce_planks")
    m.set(cx, 0, z1 + 1, "minecraft:stonecutter[facing=south]")
    m.set(cx - 1, 0, z1 + 1, "minecraft:crafting_table")
    m.set(cx + 1, 0, z1 + 1, "minecraft:barrel[facing=up]")
    m.set(cx, 2, z1 + 2, "minecraft:lantern[hanging=true]")
    for (px, pz, eje, n) in ((cx - 6, cz + 2, "z", 4), (cx + 3, cz + 2, "x", 3), (cx - 1, cz + 6, "x", 3)):
        for capa in range(n):
            for k in range(n - capa):
                for l in range(3):
                    if eje == "z":
                        b = "spruce_log" if (k + capa) % 3 else "oak_log"
                        m.set(px + k + capa // 2, capa, pz + l, f"minecraft:{b}[axis=z]")
                    else:
                        b = "spruce_log" if (k + capa) % 3 else "birch_log"
                        m.set(px + l, capa, pz + k + capa // 2, f"minecraft:{b}[axis=x]")
    for x, z in ((cx + 6, cz - 1), (cx - 7, cz - 3), (cx + 5, cz + 9), (cx - 3, cz + 11), (cx + 8, cz + 5)):
        if m.libre(x, z):
            m.set(x, m.suelo(x, z) + 1, z, "minecraft:spruce_log[axis=y]")
    m.set(cx + 1, 0, cz, "minecraft:stripped_oak_log[axis=y]")
    m.set(x2 + 2, 0, cz, "minecraft:spruce_fence")
    m.cartel(x2 + 2, 1, cz, "minecraft:spruce_sign[rotation=4]", ["", "Aserradero", "", ""])


def _estanque(m):
    ex, ez, er = ESTANQUE
    for x in range(int(ex - er - 4), int(ex + er + 5)):
        for z in range(int(ez - er - 4), int(ez + er + 5)):
            if not m.dentro(x, z) or (x, z) not in m.zona:
                continue
            de = m.zona[(x, z)]
            if de < -1 and _h(x, z, 8) < 0.12:
                m.set(x, 0, z, "minecraft:lily_pad", marcar=False)
            if 0 <= de < 1.3 and _h(x, z, 4) < 0.35:
                if any(m.zona.get((x + a, z + b), 9) < 0 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    m.set(x, -1, z, "minecraft:sand", marcar=False)
                    m.fill(x, 0, z, x, int(_h(z, x, 4) * 3), z, "minecraft:sugar_cane")
    # Muelle de tablones desde la orilla oeste
    x0 = int(ex - er * 0.9) - 2
    for x in range(x0, x0 + 6):
        for z in (ez - 1, ez, ez + 1):
            m.set(x, -1, z, "minecraft:spruce_planks", marcar=False)
            m.set(x, 0, z, "minecraft:air")
        if x - x0 >= 2:
            for z in (ez - 1, ez + 1):
                m.fill(x, -4, z, x, -2, z, "minecraft:spruce_log[axis=y]") if (x - x0) % 2 == 0 else None
    for z in (ez - 1, ez + 1):
        m.set(x0 + 5, 0, z, "minecraft:spruce_fence")
        m.set(x0 + 5, 1, z, "minecraft:lantern[hanging=false]")


def _mirador(m):
    cx, cz = MIRADOR
    for x in range(cx - 4, cx + 5):
        for z in range(cz - 4, cz + 5):
            if m.suelo(x, z) < 2:
                m.fill(x, m.suelo(x, z), z, x, 1, z, "minecraft:dirt", marcar=False)
                m.set(x, 2, z, "minecraft:grass_block", marcar=False)
                m.hmap[x + RT, z + RT] = 2
    _torre_vigia(m, cx, cz, alto=9, base=3, ent="west")
    # escalones de tierra hasta la entrada (oeste)
    for k, y in ((3, 2), (4, 2), (5, 1), (6, 0)):
        for z in (cz - 1, cz, cz + 1):
            m.fill(cx - k, YMIN, z, cx - k, y - 1, z, "minecraft:dirt", marcar=False)
            m.set(cx - k, y, z, "minecraft:dirt_path", marcar=False)
            m.fill(cx - k, y + 1, z, cx - k, y + 3, z, "minecraft:air")
            m.hmap[cx - k + RT, z + RT] = y
    m.ocup[cx - 6 + RT:cx + 5 + RT, cz - 4 + RT:cz + 5 + RT] = True


def maquina_partes(x0, zb, f):
    """(x de la palanca, z del frente, x de los 3 rodillos) de una tragamonedas.
    La palanca queda a la derecha de quien juega."""
    if f == "south":
        return x0 + 3, zb + 1, [x0, x0 + 1, x0 + 2]
    return x0, zb - 1, [x0 + 1, x0 + 2, x0 + 3]


def _maquina(m, x0, zb, f, luz):
    """Tragamonedas en nicho (diseño de Carlo, v0.9.3): marco de troncos de roble oscuro con alero de abeto y ménsulas,
    letrero TRAGAMONEDAS, farol colgando a la izquierda, franjas de cobre cortado (cincelado en las puntas) arriba y abajo
    de los 3 rodillos sobre calcita, panel negro con la palanca y una lámpara de cobre encima, postes con base de ladrillo.
    v0.9.4: rodillos y palanca a la altura de la cabeza del jugador (y=1)."""
    xl, zf, rodillos = maquina_partes(x0, zb, f)
    atras = "north" if f == "south" else "south"
    zd = zf + (1 if f == "south" else -1)          # una fila más hacia el pasillo (alero y ménsulas)
    izq = rodillos[0] if f == "south" else rodillos[2]
    x2 = CASINO_CAJA[1]
    for x in range(x0, x0 + 4):
        punta = x in (x0, x0 + 3)
        cobre = "minecraft:waxed_chiseled_copper" if punta else "minecraft:waxed_cut_copper"
        m.set(x, 0, zb, "minecraft:stone_bricks")
        m.set(x, 0, zf, cobre)
        m.set(x, 1, zb, "minecraft:calcite" if x in rodillos else "minecraft:polished_blackstone")
        m.set(x, 1, zf, "minecraft:air")
        m.set(x, 2, zb, "minecraft:dark_oak_planks")
        m.set(x, 2, zf, luz if x == xl else cobre)
        m.set(x, 3, zb, "minecraft:dark_oak_planks")
        m.set(x, 3, zf, "minecraft:air")
        m.set(x, 4, zb, "minecraft:air")
        m.set(x, 4, zf, "minecraft:spruce_planks")
        m.set(x, 5, zb, "minecraft:air")
        m.set(x, 5, zf, "minecraft:spruce_slab[type=bottom]")
        m.set(x, 6, zf, "minecraft:air")
    # Postes de roble oscuro a los lados, con base de ladrillo y ménsulas bajo el alero
    for x in (x0 - 1, x0 + 4):
        if x >= x2:
            continue
        for z in (zb, zf):
            m.set(x, 0, z, "minecraft:stone_bricks")
            m.fill(x, 1, z, x, 3, z, "minecraft:dark_oak_log[axis=y]")
        m.set(x, 4, zf, "minecraft:spruce_planks")
        m.set(x, 0, zd, f"minecraft:stone_brick_stairs[facing={atras},half=bottom]")
        m.set(x, 3, zd, f"minecraft:spruce_stairs[facing={atras},half=top]")
    # Alero de abeto que sobresale hacia el pasillo
    for x in range(x0 - 1, x0 + 5):
        if x < x2:
            m.set(x, 4, zd, f"minecraft:spruce_stairs[facing={atras},half=bottom]")
    m.set(izq, 3, zf, "minecraft:lantern[hanging=true]")
    m.set(xl, 1, zf, f"minecraft:lever[face=wall,facing={f},powered=false]")
    m.cartel(rodillos[1], 3, zf, f"minecraft:oak_wall_sign[facing={f}]", ["", "TRAGAMONEDAS", "1 ficha", ""], color="black")


# Basureros: tolvas (se abren o se les tira la basura encima). Cada segundo se vacían (marcadores topos_basurero).
# Solo en el casino (pedido de Carlo, v0.9.2): el Campamento ya no tiene basureros.
BASUREROS = [(-9, 37), (-9, 43), (-29, 45)]


def _basureros(m):
    m.basureros = []
    for x, z in BASUREROS:
        y = 0 if (CASINO_CAJA[0] <= x <= CASINO_CAJA[1] and CASINO_CAJA[2] <= z <= CASINO_CAJA[3]) else m.suelo(x, z) + 1
        m.set(x, y, z, "minecraft:air")
        m.set(x, y + 1, z, "minecraft:air")
        m.cmd(y + 0.5, f'setblock ~{x} ~{y} ~{z} minecraft:hopper[facing=down,enabled=true]'
                       '{CustomName:{text:"Basurero",color:"dark_green"}}')
        m.ocup[x + RT, z + RT] = True
        m.basureros.append((x, y, z))


def _casino(m):
    """Salón de la Fortuna: gran galpón minero (27x16) de piedra, entramado de abeto y techo de pizarra,
    con cerchas a la vista. Tragamonedas en los muros laterales, pasillo central libre y el Cajero al fondo."""
    x1, x2, z1, z2 = CASINO_CAJA
    cz = (z1 + z2) // 2
    # Plataforma y piso: piedra afuera, tablas de abeto adentro con alfombra central
    for x in range(x1 - 1, x2 + 6):
        for z in range(z1 - 1, z2 + 2):
            m.set(x, -1, z, _piedra(x, -1, z, ["cobblestone", "stone_bricks", "andesite", "mossy_cobblestone"]), marcar=False)
    m.ocup[x1 - 2 + RT:x2 + 7 + RT, z1 - 2 + RT:z2 + 3 + RT] = True
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            borde = x in (x1, x2) or z in (z1, z2)
            if not borde:
                m.set(x, -1, z, "minecraft:dark_oak_planks" if z in (z1 + 1, z2 - 1) or x == x1 + 1 else "minecraft:spruce_planks", marcar=False)
                m.fill(x, 0, z, x, 16, z, "minecraft:air")
                continue
            poste = (x in CASINO_POSTES and z in (z1, z2)) or (x in (x1, x2) and z in (z1, z2, cz - 3, cz + 3))
            m.set(x, 0, z, _piedra(x, 0, z, PIEDRA))
            for y in range(1, 6):
                m.set(x, y, z, "minecraft:stripped_spruce_log[axis=y]" if poste else "minecraft:spruce_planks")
            m.set(x, 6, z, "minecraft:stripped_spruce_log[axis=x]" if z in (z1, z2) else "minecraft:stripped_spruce_log[axis=z]")
    # Zócalo de piedra más alto en los muros largos (detrás de las máquinas no se ve, en los huecos sí)
    for x in range(x1 + 1, x2):
        for z in (z1, z2):
            if x not in CASINO_POSTES:
                m.set(x, 1, z, _piedra(x, 1, z, PIEDRA))
    # Ventanas altas entre los postes (sobre las máquinas)
    for a, b in zip(CASINO_POSTES[:-1], CASINO_POSTES[1:]):
        for z in (z1, z2):
            m.fill(a + 2, 5, z, b - 2, 5, z, "minecraft:glass_pane[east=true,west=true]")
    # Remate de los muros largos bajo el alero
    for z in (z1, z2):
        m.fill(x1, 7, z, x2, 7, z, "minecraft:dark_oak_planks")
    # Techo de pizarra a dos aguas (cumbrera este-oeste) con hastiales de tablas oscuras
    _techo_dos_aguas(m, x1, x2, z1, z2, 7, "minecraft:deepslate_tile_stairs", "minecraft:deepslate_tiles", eje="x")
    for x in (x1, x2):
        for k in range(0, 8):
            m.fill(x, 7 + k, z1 + k + 1, x, 7 + k, z2 - k - 1, "minecraft:dark_oak_planks")
        m.fill(x, 9, cz - 1, x, 10, cz + 1, "minecraft:glass_pane[north=true,south=true]")
    # Cerchas a la vista sobre cada poste, con faroles colgando
    for x in CASINO_POSTES[1:-1]:
        m.fill(x, 6, z1 + 1, x, 6, z2 - 1, "minecraft:stripped_spruce_log[axis=z]")
        for k in range(1, 4):
            m.set(x, 6 + k, z1 + k, "minecraft:spruce_stairs[facing=south,half=top]")
            m.set(x, 6 + k, z2 - k, "minecraft:spruce_stairs[facing=north,half=top]")
        m.fill(x, 7, cz, x, 13, cz, "minecraft:stripped_spruce_log[axis=y]")
        for z in (cz - 3, cz + 3):
            m.set(x, 5, z, "minecraft:lantern[hanging=true]")
    m.fill(x1 + 1, 14, cz, x2 - 1, 14, cz, "minecraft:stripped_spruce_log[axis=x]")
    for x in range((x1 + x2) // 2 - 10, x2, 5):
        m.fill(x + 2, 9, cz, x + 2, 13, cz, "minecraft:waxed_copper_chain[axis=y]")
        m.set(x + 2, 8, cz, "minecraft:lantern[hanging=true]")
    # Alfombra del pasillo: de la puerta al mostrador del Cajero
    for x in range(x1 + 4, x2):
        for z in range(cz - 2, cz + 3):
            m.set(x, 0, z, "minecraft:red_carpet" if abs(z - cz) <= 1 else "minecraft:brown_carpet")
    # Entrada este: portón de 3 con dintel, alero y faroles de cobre
    m.fill(x2, 0, cz - 1, x2, 3, cz + 1, "minecraft:air")
    m.fill(x2, 4, cz - 2, x2, 4, cz + 2, "minecraft:stripped_spruce_log[axis=z]")
    for z in (cz - 2, cz + 2):
        m.fill(x2, 0, z, x2, 3, z, "minecraft:stripped_spruce_log[axis=y]")
        m.fill(x2 + 2, 0, z, x2 + 2, 3, z, "minecraft:spruce_fence")
        m.set(x2 + 2, 4, z, "minecraft:spruce_planks")
        m.set(x2 + 3, 0, z, "minecraft:barrel[facing=up]")
        m.set(x2 + 3, 1, z, "minecraft:lantern[hanging=false]")
    m.fill(x2 + 1, 5, cz - 3, x2 + 3, 5, cz + 3, "minecraft:spruce_slab[type=bottom]")
    m.fill(x2 + 1, 4, cz - 1, x2 + 2, 4, cz + 1, "minecraft:spruce_slab[type=top]")
    m.fill(x2 + 1, -1, cz - 1, x2 + 5, -1, cz + 1, "minecraft:dirt_path", marcar=False)
    m.set(x2 + 1, 4, cz - 2, "minecraft:lantern[hanging=true]")
    m.set(x2 + 1, 4, cz + 2, "minecraft:lantern[hanging=true]")
    m.cartel(x2 + 1, 7, cz + 1, "minecraft:spruce_wall_sign[facing=east]", ["", "SALÓN DE LA", "", ""], color="gold", glow=True)
    m.cartel(x2 + 1, 7, cz, "minecraft:spruce_wall_sign[facing=east]", ["", "FORTUNA", "", ""], color="yellow", glow=True)
    m.cartel(x2 + 1, 7, cz - 1, "minecraft:spruce_wall_sign[facing=east]", ["", "1 ficha", "= 1 tirada", ""], color="gold", glow=True)
    # Vagoneta de mina decorativa junto a la entrada
    m.fill(x2 + 1, 0, cz + 4, x2 + 4, 0, cz + 4, "minecraft:rail[shape=east_west]")
    m.set(x2 + 5, 0, cz + 4, "minecraft:gold_block")
    m.set(x2 + 5, 1, cz + 4, "minecraft:candle[candles=4,lit=true]")
    # Tragamonedas en los muros laterales
    luces = ["minecraft:waxed_copper_bulb[lit=true,powered=false]", "minecraft:waxed_exposed_copper_bulb[lit=true,powered=false]"]
    for i, (x0, zb, f) in enumerate(MAQUINAS):
        _maquina(m, x0, zb, f, luces[i % len(luces)])
    # Mostrador del Cajero, al centro del fondo
    kx, kz = ANCLAS["cajero"][0], ANCLAS["cajero"][2]
    mx = kx + 1
    m.set(mx, 0, kz - 3, "minecraft:barrel[facing=east]")
    m.set(mx, 0, kz + 3, "minecraft:barrel[facing=east]")
    m.fill(mx, 0, kz - 2, mx, 0, kz + 2, "minecraft:stripped_dark_oak_log[axis=z]")
    for z in (kz - 2, kz + 2):
        m.set(mx, 1, z, "minecraft:spruce_slab[type=bottom]")
    m.set(mx, 1, kz - 3, "minecraft:candle[candles=3,lit=true]")
    m.set(mx, 1, kz + 3, "minecraft:decorated_pot[facing=east]")
    for z in range(kz - 2, kz + 3):
        m.set(kx, 0, z, "minecraft:air")
    # Detrás: estantes con barriles, cofre, oro y el letrero
    for z in range(kz - 4, kz + 5):
        m.set(x1 + 1, 0, z, "minecraft:barrel[facing=east]" if abs(z - kz) > 1 else "minecraft:gold_block")
        m.set(x1 + 1, 1, z, "minecraft:spruce_slab[type=bottom]" if abs(z - kz) > 1 else "minecraft:air")
    m.set(x1 + 1, 0, kz, "minecraft:chest[facing=east]")
    m.set(x1 + 1, 1, kz - 1, "minecraft:candle[candles=2,lit=true]")
    m.set(x1 + 1, 1, kz + 1, "minecraft:candle[candles=2,lit=true]")
    m.cartel(x1 + 1, 3, kz, "minecraft:spruce_wall_sign[facing=east]", ["CAJERO", "1 diamante", "= 3 fichas", ""], color="gold", glow=True)
    for z in (kz - 3, kz + 3):
        m.set(x1 + 1, 2, z, "minecraft:lantern[hanging=false]")
    m.fill(x1, 2, kz - 4, x1, 3, kz - 3, "minecraft:glass_pane[north=true,south=true]")
    m.fill(x1, 2, kz + 3, x1, 3, kz + 4, "minecraft:glass_pane[north=true,south=true]")


def _cartel_llegada(m):
    x, z = 5, 55
    y = m.suelo(x, z) + 1
    m.set(x, y - 1, z, "minecraft:cobblestone", marcar=False)
    m.fill(x, y, z, x, y + 2, z, "minecraft:spruce_log[axis=y]")
    m.set(x, y + 3, z, "minecraft:lantern[hanging=false]")
    m.cartel(x, y + 1, z + 1, "minecraft:spruce_wall_sign[facing=south]", ["Campamento de", "TOPOLANDIA", "siga el camino", "al norte"])


def _vegetacion(m):
    W = m.W
    rng = random.Random(77)
    # Árboles fuera de la empalizada
    for x in range(-RT + 3, RT - 2, 4):
        for z in range(-RT + 3, RT - 2, 4):
            x2, z2 = x + rng.randint(-1, 1), z + rng.randint(-1, 1)
            r = math.hypot(x2, z2)
            if r < RC + 6 or r > RT - 3:
                continue
            dens = fbm(x2, z2, 18, 70) + 0.25 * _ss(-20, -40, z2) + 0.1 * _ss(-20, -40, x2) - 0.3 * _ss(25, 45, z2)
            if dens < 0.52 or m.camino[x2 + RT, z2 + RT] < 4:
                continue
            if m.zona.get((x2, z2), 9) < 4 or not m.libre(x2, z2, 3):
                continue
            if z2 < -25:
                f = rng.choice(["spruce", "spruce", "spruce", "fancy_oak", "oak"])
            elif x2 > 20:
                f = rng.choice(["birch", "birch", "fancy_oak", "oak"])
            else:
                f = rng.choice(["oak", "fancy_oak", "fancy_oak", "birch", "spruce"])
            m.arbol(x2, z2, "minecraft:" + f)
            m.ocup[max(0, x2 + RT - 2):x2 + RT + 3, max(0, z2 + RT - 2):z2 + RT + 3] = True
    for x, z in ((-7, -22), (7, -24), (-25, -8), (25, -8), (-23, 23), (22, 22), (-9, 27), (6, 25)):
        if m.libre(x, z, 2) and m.camino[x + RT, z + RT] > 2:
            m.arbol(x, z, "minecraft:oak")
            m.ocup[x + RT - 1:x + RT + 2, z + RT - 1:z + RT + 2] = True
    for x, z in ((-38, -30), (30, -42), (-50, 22), (46, 8)):
        if m.libre(x, z, 4):
            m.arbol(x, z, "minecraft:fallen_" + ("spruce" if z < 0 else "oak") + "_tree")
            m.ocup[x + RT - 3:x + RT + 4, z + RT - 3:z + RT + 4] = True
    for (x, z, r, cob) in ((-36, -18, 2.2, 0.08), (34, 12, 1.6, 0), (-30, 40, 1.8, 0), (22, 48, 1.4, 0),
                           (-46, -36, 2.6, 0.05), (48, 22, 1.6, 0.1), (-12, -40, 1.5, 0.12), (14, -46, 2.0, 0.1),
                           (-52, -8, 2.0, 0.06), (40, -34, 1.8, 0.08)):
        if m.libre(x, z, int(r) + 1) and m.camino[x + RT, z + RT] > r + 2:
            _roca(m, x, z, r, ["cobblestone", "mossy_cobblestone", "andesite", "stone", "tuff"], cobre=cob, alto=0.8)
            m.ocup[x + RT - int(r) - 1:x + RT + int(r) + 2, z + RT - int(r) - 1:z + RT + int(r) + 2] = True
    flores = ["poppy", "dandelion", "cornflower", "oxeye_daisy", "azure_bluet", "allium"]
    lados = ["north", "south", "east", "west"]
    for X in range(W):
        x = X - RT
        for Z in range(W):
            z = Z - RT
            if not m.dentro(x, z) or m.ocup[X, Z] or m.camino[X, Z] < 0.6:
                continue
            h = m.suelo(x, z)
            if m.get(x, h, z) not in ("minecraft:grass_block", "minecraft:podzol", "minecraft:moss_block"):
                continue
            if m.get(x, h + 1, z) != "minecraft:air":
                continue
            dentro = math.hypot(x, z) < RC - 1
            if rng.random() > (0.2 if dentro else 0.5):
                continue
            q = rng.random()
            prado = ruido(x, z, 7, 90)
            p = (x, h + 1, z)
            if not dentro and z > 15 and prado > 0.55 and q < 0.35:
                m.set(*p, f"minecraft:wildflowers[flower_amount={rng.randint(2, 4)},facing={rng.choice(lados)}]", marcar=False)
            elif q < 0.08:
                m.set(*p, "minecraft:" + rng.choice(flores), marcar=False)
            elif q < 0.14 and not dentro:
                m.doble(x, h + 1, z, "minecraft:tall_grass")
            elif q < 0.18 and not dentro and z < 0:
                m.doble(x, h + 1, z, "minecraft:large_fern")
            elif q < 0.24 and not dentro:
                m.set(*p, "minecraft:" + rng.choice(["fern", "bush", "firefly_bush"]), marcar=False)
            elif q < 0.28 and not dentro and z < -20:
                m.set(*p, f"minecraft:leaf_litter[segment_amount={rng.randint(1, 4)},facing={rng.choice(lados)}]", marcar=False)
            elif q < 0.29 and not dentro and z > 0:
                m.set(*p, "minecraft:sweet_berry_bush[age=3]", marcar=False)
            else:
                m.set(*p, "minecraft:short_grass", marcar=False)


# ----------------------------------------------------------------------------- mallado a comandos
def _rects_capa(capa):
    """Rectángulos voraces de una capa 2D (valores >= 0)."""
    W0, W1 = capa.shape
    vis = capa < 0
    out = []
    for X in range(W0):
        for Z in range(W1):
            if vis[X, Z]:
                continue
            mt = capa[X, Z]
            z2 = Z
            while z2 + 1 < W1 and not vis[X, z2 + 1] and capa[X, z2 + 1] == mt:
                z2 += 1
            x2 = X
            while x2 + 1 < W0 and not vis[x2 + 1, Z:z2 + 1].any() and np.all(capa[x2 + 1, Z:z2 + 1] == mt):
                x2 += 1
            vis[X:x2 + 1, Z:z2 + 1] = True
            out.append((int(mt), X, Z, x2, z2))
    return out


def _mallar(m, frag):
    """[(y1, volumen, cmd)] para los materiales frágiles o no frágiles, con fusión vertical."""
    es_frag = np.array([any(k in b for k in FRAGILES) for b in m.pal], dtype=bool)
    res, abiertos = [], {}
    for yi in range(m.Hh):
        capa = m.v[:, yi, :].copy()
        ok = capa >= 0
        sel = np.zeros_like(ok)
        sel[ok] = es_frag[capa[ok]] == frag
        capa[~sel] = -1
        nuevos = {}
        for k in _rects_capa(capa):
            area = (k[3] - k[1] + 1) * (k[4] - k[2] + 1)
            if k in abiertos and (yi - abiertos[k] + 1) * area <= 32768:
                nuevos[k] = abiertos.pop(k)
            else:
                nuevos[k] = yi
        for k, y0 in abiertos.items():
            res.append(_emit(m, k, y0, yi - 1))
        abiertos = nuevos
    for k, y0 in abiertos.items():
        res.append(_emit(m, k, y0, m.Hh - 1))
    res.sort(key=lambda t: (t[0], t[2]))
    return res


def _emit(m, k, y0, y1):
    mat, X, Z, X2, Z2 = k
    b = m.pal[mat]
    a, c, a2, c2 = X - RT, Z - RT, X2 - RT, Z2 - RT
    Y0, Y1 = y0 + YMIN, y1 + YMIN
    vol = (a2 - a + 1) * (c2 - c + 1) * (Y1 - Y0 + 1)
    cmd = f"setblock ~{a} ~{Y0} ~{c} {b}" if vol == 1 else f"fill ~{a} ~{Y0} ~{c} ~{a2} ~{Y1} ~{c2} {b}"
    return (Y0, vol, cmd)


def _rects_disco(r):
    W = 2 * r + 1
    capa = np.full((W, W), -1, dtype=np.int16)
    for X in range(W):
        for Z in range(W):
            if (X - r) ** 2 + (Z - r) ** 2 <= r * r:
                capa[X, Z] = 0
    return [(X - r, Z - r, X2 - r, Z2 - r) for (_, X, Z, X2, Z2) in _rects_capa(capa)]


def modelo():
    global _rng
    _rng = random.Random(1412)
    m = Mundo()
    _terreno(m)
    _llenar_terreno(m)
    _plaza(m)
    _empalizada(m)
    _torre_cartografo(m)
    _forja_calderero(m)
    _almacen(m)
    _carpas(m)
    _granja(m)
    _mercado(m)
    _tablon(m)
    _buzon(m)
    _pozo_viejo(m)
    _aserradero(m)
    _estanque(m)
    _mirador(m)
    _cartel_llegada(m)
    _casino(m)
    _basureros(m)
    _faroles(m)
    _vegetacion(m)
    return m


BASUREROS_XYZ = []   # lo llena construir() (alturas reales de los basureros)
COSTURA_ANCHO = 15
COSTURA = []         # (x, z, altura del borde, peso 0..1000): franja que une el disco con el terreno real


def _costura(m):
    """Columnas de la franja exterior al disco. En el juego cada una se lleva de la altura del borde
    del Campamento (peso 0) a la del terreno real (peso 1000) con una curva suave."""
    out = []
    R2 = RT + COSTURA_ANCHO
    for x in range(-R2, R2 + 1):
        for z in range(-R2, R2 + 1):
            r = math.hypot(x, z)
            if x * x + z * z <= RT * RT or r > R2:
                continue
            t = (r - RT) / COSTURA_ANCHO
            w = int(round(t * t * (3 - 2 * t) * 1000))
            if w >= 1000:
                continue
            ex, ez = round(x * RT / r), round(z * RT / r)
            while ex * ex + ez * ez > RT * RT:
                ex, ez = round(ex * 0.98), round(ez * 0.98)
            out.append((x, z, m.suelo(ex, ez) + 1, w))
    return out


def construir(max_cmds=900, max_vol=250000):
    m = modelo()
    BASUREROS_XYZ[:] = m.basureros
    COSTURA[:] = _costura(m)
    pasos = []
    # 1) bajo el modelo: rellenar cuevas, valles, agua y lava hasta 30 bloques abajo (nada queda flotando)
    #    y despejar 60 bloques sobre el modelo (lomas del terreno real que quedarían cortadas en el aire)
    base = []
    for (a, c, a2, c2) in _rects_disco(RT):
        area = (a2 - a + 1) * (c2 - c + 1)
        dh = max(1, 32768 // area)
        for y in range(YMIN - 30, YMIN, dh):
            for b in ("#minecraft:air", "minecraft:water", "minecraft:lava"):
                base.append(f"fill ~{a} ~{y} ~{c} ~{a2} ~{min(y + dh - 1, YMIN - 1)} ~{c2} minecraft:dirt replace {b}")
        for y in range(YMAX + 1, YMAX + 61, dh):
            base.append(f"fill ~{a} ~{y} ~{c} ~{a2} ~{min(y + dh - 1, YMAX + 60)} ~{c2} minecraft:air")
    actual, vol = [], 0
    for c in base:
        t = [int(v[1:] or 0) for v in c.split()[1:7]]
        v = (abs(t[3] - t[0]) + 1) * (abs(t[4] - t[1]) + 1) * (abs(t[5] - t[2]) + 1)
        if actual and vol + v > max_vol:
            pasos.append(actual)
            actual, vol = [], 0
        actual.append(c)
        vol += v
    pasos.append(actual)
    # 2) sólidos y aire (de abajo hacia arriba), 3) frágiles, 4) sueltos (carteles, camas), 5) árboles
    bloques = _mallar(m, False) + _mallar(m, True)
    sueltos = [c for _, c in sorted(m.extra, key=lambda t: t[0])]
    arboles = [f"place feature {f} ~{x} ~{y} ~{z}" for (x, y, z, f) in m.arboles]
    actual, vol = [], 0
    for (_, v, c) in bloques:
        if actual and (len(actual) >= max_cmds or vol + v > max_vol):
            pasos.append(actual)
            actual, vol = [], 0
        actual.append(c)
        vol += v
    for c in sueltos + arboles:
        if len(actual) >= max_cmds:
            pasos.append(actual)
            actual = []
        actual.append(c)
    if actual:
        pasos.append(actual)
    return pasos


if __name__ == "__main__":
    import time
    t = time.time()
    ps = construir()
    print(len(ps), "pasos", sum(len(p) for p in ps), "comandos", round(time.time() - t, 1), "s")
