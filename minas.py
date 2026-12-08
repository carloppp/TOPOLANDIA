"""Constructor de Las Minas Olvidadas, versión esculpida (v0.5).

Se modela todo en una rejilla de vóxeles (numpy) con coordenadas relativas al punto
donde Carlo corre /function topos:admin/construir/minas (origen = sus pies; el suelo
queda en y=-1). Ejes: x = este, z = sur, y = arriba.

1. Montaña de la Bocamina (mapa de alturas con ruido, roca mezclada, pasto y flores).
2. Cuevas y túneles de forma orgánica: superelipsoides y tubos deformados con ruido 3D,
   con piso plano para caminar.
3. Paredes: dos capas de decoración con texturas por manchas de ruido y, detrás, una
   capa de barreras (solo bajo tierra).
4. Detalles fieles a la guía de estilo: marcos con tornapuntas, plataformas, rieles con
   curvas, tuberías de cobre, grúa, arco de la Puerta Sellada y el esqueleto minero.
5. Se convierte a comandos: fill por cajas (mallado voraz) + setblock para lo frágil.
"""
import math
import random

import numpy as np

SEMILLA = 1214
R = random.Random(SEMILLA)
LIMITE = 32768

# Rejilla relativa
X0, X1 = -84, 84
Y0, Y1 = -112, 64
Z0, Z1 = -80, 76
NX, NY, NZ = X1 - X0 + 1, Y1 - Y0 + 1, Z1 - Z0 + 1
OX, OY, OZ = -X0, -Y0, -Z0

PAL = ["<sin tocar>"]
_PAL_ID = {}


def bid(nombre):
    i = _PAL_ID.get(nombre)
    if i is None:
        i = len(PAL)
        PAL.append(nombre)
        _PAL_ID[nombre] = i
    return i


W = np.zeros((NX, NY, NZ), dtype=np.int16)      # bloque final por celda (0 = no tocar)
AIRE_C = np.zeros((NX, NY, NZ), dtype=bool)     # aire excavado de la mina
EST = np.zeros((NX, NY, NZ), dtype=np.int8)     # estilo de la zona (para texturas)
MONTE = np.zeros((NX, NY, NZ), dtype=bool)      # celdas que son cuerpo de la montaña
AIRE = bid("minecraft:air")
BARRERA = bid("minecraft:barrier")

ENT = []        # comandos de entidades (relativos al origen)
PUERTAS = {}
ZONA_PUERTA = {}   # caja de bloques que no se pueden picar alrededor de cada puerta (tabique y marco)
ITEM_SNBT = {"placa_1": '{id:"minecraft:paper",count:1}'}
OCUPADO = set()  # celdas reservadas por escaleras/estructuras (el relieve no las toca)


def dentro(x, y, z):
    return X0 <= x <= X1 and Y0 <= y <= Y1 and Z0 <= z <= Z1


def put(x, y, z, bloque):
    if dentro(x, y, z):
        W[x + OX, y + OY, z + OZ] = bid(bloque)


def get(x, y, z):
    if not dentro(x, y, z):
        return "<fuera>"
    return PAL[W[x + OX, y + OY, z + OZ]]


def es_aire(x, y, z):
    return dentro(x, y, z) and W[x + OX, y + OY, z + OZ] == AIRE


def es_solido(x, y, z):
    if not dentro(x, y, z):
        return True
    n = PAL[W[x + OX, y + OY, z + OZ]]
    return n not in ("minecraft:air", "<sin tocar>") and not _fragil(n)


def caja(x1, y1, z1, x2, y2, z2, bloque):
    x1, x2 = sorted((x1, x2)); y1, y2 = sorted((y1, y2)); z1, z2 = sorted((z1, z2))
    W[x1 + OX:x2 + OX + 1, y1 + OY:y2 + OY + 1, z1 + OZ:z2 + OZ + 1] = bid(bloque)


def ocupar(x1, y1, z1, x2, y2, z2):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                OCUPADO.add((x, y, z))


def _c(v):
    return f"~{v}" if v != 0 else "~"


def ent(x, y, z, cmd):
    ENT.append(f"execute positioned {_c(x)} {_c(y)} {_c(z)} run {cmd}")


def ancla(x, y, z, *tags):
    t = ",".join(f'"{s}"' for s in ("topos_ancla", "topos_minas_obj") + tags)
    ent(x, y, z, f"summon minecraft:marker ~0.5 ~ ~0.5 {{Tags:[{t}]}}")


def emboscada(x, y, z, nivel):
    ancla(x, y, z, "topos_emboscada", f"topos_{nivel}")


def contenedor(x, y, z, nivel, tipo="chest", facing="north"):
    if tipo == "barrel":
        put(x, y, z, f'minecraft:barrel[facing=up]{{LootTable:"topos:minas/{nivel}"}}')
    else:
        put(x, y, z, f'minecraft:chest[facing={facing}]{{LootTable:"topos:minas/{nivel}"}}')
    OCUPADO.add((x, y, z))


def vagoneta(x, y, z, nivel):
    ent(x, y, z, f'summon minecraft:chest_minecart ~0.5 ~ ~0.5 {{LootTable:"topos:minas/{nivel}",Tags:["topos_minas_obj","topos_vagoneta"]}}')


# ---------------------------------------------------------------------------
# Ruido 3D (valor, interpolación trilineal suave) sobre toda la rejilla
# ---------------------------------------------------------------------------
_rng = np.random.default_rng(SEMILLA)


def _suave(t):
    return t * t * (3 - 2 * t)


def ruido(escala, octavas=2):
    total = np.zeros((NX, NY, NZ), dtype=np.float32)
    amp, norm, esc = 1.0, 0.0, float(escala)
    for _ in range(octavas):
        gx, gy, gz = int(NX / esc) + 3, int(NY / esc) + 3, int(NZ / esc) + 3
        lat = _rng.uniform(-1, 1, (gx, gy, gz)).astype(np.float32)
        xs = np.arange(NX) / esc; ys = np.arange(NY) / esc; zs = np.arange(NZ) / esc
        xi, yi, zi = xs.astype(int), ys.astype(int), zs.astype(int)
        xf = _suave(xs - xi)[:, None, None].astype(np.float32)
        yf = _suave(ys - yi)[None, :, None].astype(np.float32)
        zf = _suave(zs - zi)[None, None, :].astype(np.float32)

        def L(dx, dy, dz):
            return lat[np.ix_(xi + dx, yi + dy, zi + dz)]
        c0 = (L(0, 0, 0) * (1 - xf) + L(1, 0, 0) * xf) * (1 - yf) + (L(0, 1, 0) * (1 - xf) + L(1, 1, 0) * xf) * yf
        c1 = (L(0, 0, 1) * (1 - xf) + L(1, 0, 1) * xf) * (1 - yf) + (L(0, 1, 1) * (1 - xf) + L(1, 1, 1) * xf) * yf
        total += amp * (c0 * (1 - zf) + c1 * zf)
        norm += amp
        amp *= 0.5
        esc /= 2.0
    return total / norm


N_FORMA = ruido(7)      # deforma paredes
N_TEX = ruido(4)        # manchas de textura
N_MANCHA = ruido(9, 1)  # sculk / musgo


def _sub(x1, y1, z1, x2, y2, z2):
    x1, y1, z1 = max(x1, X0), max(y1, Y0), max(z1, Z0)
    x2, y2, z2 = min(x2, X1), min(y2, Y1), min(z2, Z1)
    sl = (slice(x1 + OX, x2 + OX + 1), slice(y1 + OY, y2 + OY + 1), slice(z1 + OZ, z2 + OZ + 1))
    xs = np.arange(x1, x2 + 1)[:, None, None]
    ys = np.arange(y1, y2 + 1)[None, :, None]
    zs = np.arange(z1, z2 + 1)[None, None, :]
    return sl, xs, ys, zs


ESTILOS_ID = {"piedra": 1, "pizarra": 2, "toba": 3, "ceniza": 4, "sculk": 5, "arena": 6}


def _excavar(sl, mask, estilo):
    AIRE_C[sl] |= mask
    e = EST[sl]
    e[mask] = ESTILOS_ID[estilo]


def caverna(cx, yf, cz, rx, rz, alto, estilo="pizarra", amp=0.16, p=2.6, techo_amp=0.15, min_r=0.0):
    """Cueva de piso plano (yf = nivel donde se camina). Superelipsoide deformada con ruido.
    min_r: fracción del radio que nunca se deforma hacia adentro."""
    m = 1 + amp
    sl, xs, ys, zs = _sub(int(cx - rx * m) - 1, yf, int(cz - rz * m) - 1,
                          int(cx + rx * m) + 1, yf + int(alto * (1 + techo_amp)) + 1, int(cz + rz * m) + 1)
    n = N_FORMA[sl]
    rh = ((np.abs(xs - cx) / rx) ** p + (np.abs(zs - cz) / rz) ** p) ** (1 / p)
    lim = np.maximum(1 + amp * n, min_r)
    h = (ys - yf).astype(np.float32)
    techo = alto * (1 + techo_amp * n) * np.clip(1 - (rh / lim) ** 5, 0, 1) ** 0.3
    mask = (rh <= lim) & (h >= 0) & (h <= techo)
    _excavar(sl, mask, estilo)


def tubo(camino, ancho=3.4, alto=5.6, estilo="pizarra", amp=0.2):
    """Túnel a lo largo de puntos de piso (x, y, z), con sección de arco irregular."""
    hc = alto * 0.40
    rh = alto - hc
    for (px, py, pz) in camino:
        r = int(ancho * (1 + amp)) + 2
        sl, xs, ys, zs = _sub(px - r, py, pz - r, px + r, py + int(alto * 1.3) + 1, pz + r)
        n = N_FORMA[sl]
        d = np.sqrt((xs - px) ** 2 + (zs - pz) ** 2)
        rw = ancho * (1 + amp * n)
        rv = rh * (1 + amp * 0.8 * n)
        mask = ((d / rw) ** 2 + ((ys - py - hc) / rv) ** 2 <= 1) & (ys >= py)
        _excavar(sl, mask, estilo)


def excavar_caja(x1, y1, z1, x2, y2, z2, estilo="pizarra"):
    sl, xs, ys, zs = _sub(min(x1, x2), min(y1, y2), min(z1, z2), max(x1, x2), max(y1, y2), max(z1, z2))
    _excavar(sl, np.ones(AIRE_C[sl].shape, dtype=bool), estilo)


def _dedup(c):
    out = []
    for p in c:
        if not out or out[-1] != p:
            out.append(p)
    return out


def recta(a, b):
    """Camino 4-conexo recto (mismo y) entre dos puntos (x, y, z)."""
    (x1, y, z1), (x2, _, z2) = a, b
    n = max(abs(x2 - x1), abs(z2 - z1), 1)
    out = [(x1, y, z1)]
    px, pz = x1, z1
    for i in range(1, n + 1):
        tx = round(x1 + (x2 - x1) * i / n)
        tz = round(z1 + (z2 - z1) * i / n)
        if tx != px and tz != pz:
            out.append((tx, y, pz))
        px, pz = tx, tz
        out.append((px, y, pz))
    return _dedup(out)


def curva(puntos, y, cerrada=True):
    """Camino 4-conexo suave (Catmull-Rom) por puntos de control (x, z)."""
    out = []
    n = len(puntos)
    rango = range(n) if cerrada else range(n - 1)
    for i in rango:
        def P(k):
            if cerrada:
                return puntos[k % n]
            return puntos[min(max(k, 0), n - 1)]
        p0, p1, p2, p3 = P(i - 1), P(i), P(i + 1), P(i + 2)
        seg = int(max(abs(p2[0] - p1[0]), abs(p2[1] - p1[1])) * 3) + 4
        for k in range(seg + (0 if cerrada or i < n - 2 else 1)):
            t = k / seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            z = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            c = (round(x), y, round(z))
            if out and c[0] != out[-1][0] and c[2] != out[-1][2]:
                out.append((c[0], y, out[-1][2]))
            out.append(c)
    if cerrada and out and out[0][0] != out[-1][0] and out[0][2] != out[-1][2]:
        out.append((out[0][0], y, out[-1][2]))
    return _dedup(out)


def rampa(a, eje, signo, y_fin, llano=0):
    """Camino recto que baja 1 bloque por paso desde a hasta y_fin (y luego 'llano' pasos planos)."""
    x, y, z = a
    out = [(x, y, z)]
    while y > y_fin:
        x, z = (x + signo, z) if eje == "x" else (x, z + signo)
        y -= 1
        out.append((x, y, z))
    for _ in range(llano):
        x, z = (x + signo, z) if eje == "x" else (x, z + signo)
        out.append((x, y, z))
    return out


# ---------------------------------------------------------------------------
# Paletas por estilo (1 piedra, 2 pizarra, 3 toba, 4 ceniza, 5 sculk, 6 arena)
# ---------------------------------------------------------------------------
def _m(*n):
    return ["minecraft:" + b for b in n]


PALETAS = {
    1: dict(muro=_m("stone", "andesite", "cobblestone", "stone_bricks", "mossy_cobblestone", "tuff", "mossy_stone_bricks"),
            piso=_m("cobblestone", "andesite", "coarse_dirt", "stone", "mossy_cobblestone"),
            techo=_m("stone", "andesite", "cobblestone"),
            esc=_m("cobblestone_stairs", "stone_brick_stairs", "andesite_stairs", "mossy_cobblestone_stairs"),
            losa=_m("cobblestone_slab", "andesite_slab", "stone_brick_slab")),
    2: dict(muro=_m("cobbled_deepslate", "deepslate", "deepslate_bricks", "cracked_deepslate_bricks", "deepslate_tiles",
                    "tuff", "polished_deepslate", "cobbled_deepslate"),
            piso=_m("cobbled_deepslate", "cobblestone", "deepslate_tiles", "cobbled_deepslate", "tuff"),
            techo=_m("deepslate", "cobbled_deepslate", "tuff"),
            esc=_m("cobbled_deepslate_stairs", "deepslate_brick_stairs", "deepslate_tile_stairs", "tuff_stairs"),
            losa=_m("cobbled_deepslate_slab", "deepslate_brick_slab", "tuff_slab")),
    3: dict(muro=_m("tuff", "tuff_bricks", "polished_tuff", "chiseled_tuff", "tuff", "deepslate_bricks"),
            piso=_m("polished_tuff", "tuff_bricks", "tuff"),
            techo=_m("tuff", "chiseled_tuff_bricks", "tuff_bricks"),
            esc=_m("tuff_stairs", "tuff_brick_stairs", "polished_tuff_stairs"),
            losa=_m("tuff_slab", "tuff_brick_slab")),
    4: dict(muro=_m("blackstone", "basalt", "polished_blackstone_bricks", "cracked_polished_blackstone_bricks",
                    "smooth_basalt", "blackstone", "gilded_blackstone"),
            piso=_m("basalt", "blackstone", "smooth_basalt", "magma_block", "blackstone"),
            techo=_m("blackstone", "basalt", "deepslate"),
            esc=_m("blackstone_stairs", "polished_blackstone_brick_stairs"),
            losa=_m("blackstone_slab", "polished_blackstone_brick_slab")),
    5: dict(muro=_m("deepslate", "sculk", "cobbled_deepslate", "smooth_basalt", "deepslate_tiles", "sculk"),
            piso=_m("sculk", "deepslate", "sculk", "cobbled_deepslate"),
            techo=_m("deepslate", "sculk", "smooth_basalt"),
            esc=_m("cobbled_deepslate_stairs", "deepslate_tile_stairs"),
            losa=_m("cobbled_deepslate_slab",)),
    6: dict(muro=_m("cobbled_deepslate", "deepslate", "deepslate_tiles", "cobbled_deepslate", "deepslate_bricks", "tuff"),
            piso=_m("cobbled_deepslate", "deepslate_tiles", "polished_deepslate", "cobbled_deepslate"),
            techo=_m("deepslate", "cobbled_deepslate", "sculk"),
            esc=_m("cobbled_deepslate_stairs", "deepslate_tile_stairs"),
            losa=_m("cobbled_deepslate_slab", "deepslate_tile_slab")),
}

FRAGILES = ("stairs", "slab", "fence", "rail", "lantern", "chain", "ladder", "candle", "cobweb", "lever", "sign",
            "torch", "dripstone", "cluster", "vein", "skull", "pressure_plate", "iron_bars", "_wall", "bed", "campfire",
            "short_grass", "fern", "bush", "vine", "allium", "tall_grass", "lightning_rod", "chest", "barrel", "anvil",
            "cauldron", "lodestone", "bulb", "blast_furnace", "crafting_table", "smithing_table", "sensor", "water",
            "lava", "scaffolding", "glow_lichen")


def _fragil(n):
    return any(s in n for s in FRAGILES)


# ---------------------------------------------------------------------------
# 1. Montaña de la Bocamina
# ---------------------------------------------------------------------------
G = -50   # piso de las Galerías
D = -60   # piso del Depósito
V = -60   # piso de las Vías
FO = -80  # piso de la Fosa
A = -95   # piso de la Arena
ALTURA = {}


def altura_montana(x, z):
    r = math.hypot(x, z * 1.1)
    RMAX = 47
    if r > RMAX:
        h = 0.0
    else:
        h = 47 * (1 - r / RMAX) ** 1.3
        h += 3.5 * math.sin(x * 0.21 + 1.3) * math.cos(z * 0.17 + 0.4) + 2.2 * math.sin((x + z) * 0.11)
        h += 1.6 * math.sin(x * 0.53) * math.sin(z * 0.47)
        h *= min(1.0, (RMAX - r) / 6)
    # Cara de la Bocamina: acantilado de roca al sur
    if -13 <= x <= 13 and 24 <= z <= 39:
        borde = 14 + 2 * math.sin(x * 0.7) - max(0, abs(x) - 8) * 1.6
        h = max(h, borde)
    return max(0, int(round(h)))


def montana():
    for x in range(-50, 51):
        for z in range(-50, 51):
            ALTURA[(x, z)] = altura_montana(x, z)
    for (x, z), h in ALTURA.items():
        if h <= 0:
            continue
        vec = [ALTURA.get((x + dx, z + dz), 0) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        empinado = max(abs(h - v) for v in vec) > 2
        ys = np.arange(-3, h)
        n = N_TEX[x + OX, ys + OY, z + OZ]
        col = np.full(len(ys), bid("minecraft:stone"), dtype=np.int16)
        col[n < -0.3] = bid("minecraft:andesite")
        col[(n > 0.05) & (n < 0.3)] = bid("minecraft:tuff")
        sup = ys > h - 5
        col[(n > 0.3) & sup] = bid("minecraft:mossy_cobblestone")
        col[(n > 0.3) & ~sup] = bid("minecraft:andesite")
        col[(n > -0.12) & (n < 0.05) & sup] = bid("minecraft:cobblestone")
        W[x + OX, -3 + OY:h + OY, z + OZ] = col
        MONTE[x + OX, -3 + OY:h + OY, z + OZ] = True
        nm = N_MANCHA[x + OX, h + OY, z + OZ]
        if not empinado:
            put(x, h - 2, z, "minecraft:dirt")
            put(x, h - 1, z, "minecraft:moss_block" if nm > 0.45 else
                ("minecraft:coarse_dirt" if nm < -0.55 else "minecraft:grass_block"))
            r = R.random()
            if r < 0.045 and h > 3 and not (-15 <= x <= 15 and z > 20):
                ENT.append(f"place feature minecraft:spruce {_c(x)} {_c(h)} {_c(z)}")
            elif r < 0.17:
                put(x, h, z, R.choice(["minecraft:short_grass", "minecraft:short_grass", "minecraft:fern",
                                       "minecraft:sweet_berry_bush[age=3]", "minecraft:allium"]))
            elif r < 0.20:
                put(x, h, z, "minecraft:tall_grass[half=lower]"); put(x, h + 1, z, "minecraft:tall_grass[half=upper]")
        else:
            if nm > 0.3:
                put(x, h - 1, z, "minecraft:mossy_cobblestone")
            if R.random() < 0.3 and max(vec) > h:
                put(x, h, z, R.choice(["minecraft:cobblestone_slab[type=bottom]", "minecraft:andesite_slab[type=bottom]",
                                       "minecraft:stone_slab[type=bottom]", "minecraft:mossy_cobblestone_slab[type=bottom]"]))
    # camino de grava gruesa, pasto alto y flores frente a la Bocamina (como la guía)
    for x in range(-15, 16):
        for z in range(40, 66):
            if abs(x) <= 2 and z <= 47:     # más allá lo hace la costura siguiendo el terreno real
                put(x, -1, z, "minecraft:coarse_dirt" if R.random() < 0.7 else "minecraft:gravel")
                caja(x, 0, z, x, 2, z, "minecraft:air")
                continue
            if z > 47:
                continue
            r = R.random()
            if r < 0.22:
                b = R.choice(["minecraft:short_grass", "minecraft:fern", "minecraft:allium", "minecraft:short_grass",
                              "minecraft:tall_grass[half=lower]"])
                put(x, 0, z, b)
                if b.endswith("lower]"):
                    put(x, 1, z, "minecraft:tall_grass[half=upper]")
            elif r < 0.27 and abs(x) > 5:
                put(x, 0, z, R.choice(["minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:andesite"]))
                if R.random() < 0.5:
                    put(x, 1, z, "minecraft:mossy_cobblestone_slab[type=bottom]")


# ---------------------------------------------------------------------------
# 3. Cáscara: dos capas de decoración + barreras
# ---------------------------------------------------------------------------
def _dil(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]
    o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    o[:, :, 1:] |= m[:, :, :-1]; o[:, :, :-1] |= m[:, :, 1:]
    return o


def _dil_est(e):
    o = e.copy()
    for sl_a, sl_b in (((slice(1, None),), (slice(None, -1),)), ((slice(None, -1),), (slice(1, None),))):
        pass
    o[1:] = np.maximum(o[1:], e[:-1]); o[:-1] = np.maximum(o[:-1], e[1:])
    o[:, 1:] = np.maximum(o[:, 1:], e[:, :-1]); o[:, :-1] = np.maximum(o[:, :-1], e[:, 1:])
    o[:, :, 1:] = np.maximum(o[:, :, 1:], e[:, :, :-1]); o[:, :, :-1] = np.maximum(o[:, :, :-1], e[:, :, 1:])
    return o


RELLENO = {1: "minecraft:stone", 2: "minecraft:deepslate", 3: "minecraft:tuff", 4: "minecraft:blackstone",
           5: "minecraft:deepslate", 6: "minecraft:deepslate"}


def cascara():
    aire = AIRE_C
    ys = (np.arange(NY) - OY)[None, :, None]
    arriba = ys > -3          # sobre el nivel del suelo: solo se retexturiza la montaña
    c1 = _dil(aire) & ~aire
    c2 = _dil(aire | c1) & ~(aire | c1)
    c3 = _dil(aire | c1 | c2) & ~(aire | c1 | c2)
    c1 &= ~arriba | MONTE
    c2 &= ~arriba | MONTE
    zs = (np.arange(NZ) - OZ)[None, None, :]
    # bajo tierra: barreras en todo el contorno; sobre el suelo solo alrededor del Pozo (dentro de la montaña)
    c3 &= (ys <= -3) | (MONTE & (zs <= 13))
    e = EST.copy()
    e1 = _dil_est(e)
    e2 = _dil_est(e1)
    e3 = _dil_est(e2)
    W[aire] = AIRE
    # capa 3: barreras; capa 2: relleno
    W[c3] = BARRERA
    for s, b in RELLENO.items():
        W[c2 & (e2 == s)] = bid(b)
    # capa 1: textura por manchas
    piso = c1 & np.roll(aire, -1, axis=1)     # aire encima
    techo = c1 & np.roll(aire, 1, axis=1)     # aire debajo
    muro = c1 & ~piso & ~techo
    azar = _rng.random(W.shape) < 0.06
    for s, pal in PALETAS.items():
        es = e1 == s
        for parte, lista in ((muro, pal["muro"]), (piso, pal["piso"]), (techo, pal["techo"])):
            m = parte & es
            if not m.any():
                continue
            ids = np.array([bid(b) for b in lista], dtype=np.int16)
            q = np.clip(((N_TEX + 0.55) / 1.1 * len(lista)).astype(int), 0, len(lista) - 1)
            q2 = _rng.integers(0, len(lista), W.shape)
            sel = np.where(azar, q2, q)
            W[m] = ids[sel[m]]
        # sculk / musgo en manchas
        if s in (2, 5, 6):
            W[piso & es & (N_MANCHA > 0.32)] = bid("minecraft:sculk")
            W[muro & es & (N_MANCHA > 0.5)] = bid("minecraft:sculk")
        if s == 1:
            W[muro & es & (N_MANCHA > 0.35)] = bid("minecraft:mossy_cobblestone")


# ---------------------------------------------------------------------------
# Detalles genéricos
# ---------------------------------------------------------------------------
LINT = "minecraft:lantern[hanging=true]"
CADENA = "minecraft:iron_chain[axis=y]"
LOG_Y = "minecraft:dark_oak_log[axis=y]"
_DIRS = ((0, -1, "north"), (0, 1, "south"), (-1, 0, "west"), (1, 0, "east"))
_OPUESTO = {"north": "south", "south": "north", "east": "west", "west": "east"}


def libre(x, y, z):
    return es_aire(x, y, z) and (x, y, z) not in OCUPADO


def techo_sobre(x, y, z, maximo=40):
    """Última y de aire hacia arriba desde (x, y, z)."""
    t = y
    while t + 1 <= y + maximo and es_aire(x, t + 1, z):
        t += 1
    return t


def colgar(x, y_techo, z, largo):
    """Cadena desde el techo y farol al final."""
    for k in range(largo):
        if libre(x, y_techo - k, z):
            put(x, y_techo - k, z, CADENA)
    if libre(x, y_techo - largo, z):
        put(x, y_techo - largo, z, LINT)


def relieve(estilos=(1, 2, 3, 4, 5, 6)):
    """Zócalo irregular, biseles en el techo y colgantes. Respeta OCUPADO."""
    aire = W == AIRE
    est = EST
    frag = np.array([i for i, n in enumerate(PAL) if n == "minecraft:air" or _fragil(n)], dtype=np.int16)
    sol = ~np.isin(W, frag)
    lat = np.zeros_like(sol)
    lat[1:-1] = sol[2:] | sol[:-2]
    lat[:, :, 1:-1] |= sol[:, :, 2:] | sol[:, :, :-2]
    deb = np.zeros_like(sol); deb[:, 1:] = sol[:, :-1]
    enc = np.zeros_like(sol); enc[:, :-1] = sol[:, 1:]
    cand = aire & np.isin(est, list(estilos)) & ((lat & (deb ^ enc)) | (enc & ~deb))
    idx = np.argwhere(cand)
    for (i, j, k) in idx:
        x, y, z = i - OX, j - OY, k - OZ
        if (x, y, z) in OCUPADO:
            continue
        pal = PALETAS.get(int(est[i, j, k]))
        if not pal:
            continue
        abajo = es_solido(x, y - 1, z)
        arriba = es_solido(x, y + 1, z)
        lados = [(dx, dz, f) for dx, dz, f in _DIRS if es_solido(x + dx, y, z + dz)]
        r = R.random()
        if abajo and lados and not arriba:
            f = lados[0][2]
            if r < 0.16:
                put(x, y, z, f"{R.choice(pal['esc'])}[facing={f},half=bottom]")
            elif r < 0.24:
                put(x, y, z, R.choice(pal["losa"]) + "[type=bottom]")
            elif r < 0.27 and int(est[i, j, k]) in (2, 6):
                put(x, y, z, R.choice(["minecraft:candle[candles=3,lit=true]", "minecraft:candle[candles=2,lit=true]"]))
        elif arriba and lados and not abajo:
            if r < 0.4:
                put(x, y, z, f"{R.choice(pal['esc'])}[facing={lados[0][2]},half=top]")
            elif r < 0.43:
                put(x, y, z, "minecraft:cobweb")
        elif arriba and not lados and not abajo and r < 0.012:
            if int(est[i, j, k]) == 5:
                put(x, y, z, "minecraft:amethyst_cluster[facing=down]")
            elif es_aire(x, y - 1, z) and es_aire(x, y - 2, z):
                put(x, y, z, "minecraft:pointed_dripstone[vertical_direction=down,thickness=frustum]")
                put(x, y - 1, z, "minecraft:pointed_dripstone[vertical_direction=down,thickness=tip]")


def marco(x, y, z, eje, ancho_max=6, farol=True, madera="dark_oak"):
    """Marco de mina (postes + viga + tornapuntas) que se adapta a la forma del túnel.
    eje = dirección del túnel ('x' o 'z'); el marco cruza en el otro eje."""
    lx, lz = (0, 1) if eje == "x" else (1, 0)
    lados = []
    for s in (-1, 1):
        pos = None
        for d in range(1, ancho_max + 1):
            px, pz = x + lx * s * d, z + lz * s * d
            if all(es_aire(px, y + h, pz) for h in range(0, 3)):
                pos = d
            else:
                break
        if pos is None or pos < 2:
            return False
        lados.append(pos)
    izq, der = -lados[0], lados[1]
    tops = []
    for d in (izq, der):
        px, pz = x + lx * d, z + lz * d
        tops.append(techo_sobre(px, y, pz))
    b = min(tops)
    if b - y < 3:
        return False
    log = f"minecraft:{madera}_log"
    viga = f"{log}[axis={'z' if eje == 'x' else 'x'}]"
    for d in (izq, der):
        px, pz = x + lx * d, z + lz * d
        for h in range(y, b):
            put(px, h, pz, f"{log}[axis=y]")
            OCUPADO.add((px, h, pz))
        if es_aire(px, y - 1, pz) or not es_solido(px, y - 1, pz):
            put(px, y - 1, pz, "minecraft:polished_deepslate")
    for d in range(izq, der + 1):
        px, pz = x + lx * d, z + lz * d
        if es_aire(px, b, pz) or d in (izq, der):
            put(px, b, pz, viga)
            OCUPADO.add((px, b, pz))
        # relleno de tablones sobre la viga hasta la roca (si hay poco espacio)
        t = techo_sobre(px, b, pz, 3)
        if t - b <= 2:
            for h in range(b + 1, t + 1):
                put(px, h, pz, f"minecraft:{madera}_planks")
    fac = (("north", "south") if eje == "x" else ("west", "east"))
    for d, f in ((izq + 1, fac[0]), (der - 1, fac[1])):
        px, pz = x + lx * d, z + lz * d
        if es_aire(px, b - 1, pz):
            put(px, b - 1, pz, f"minecraft:{madera}_stairs[facing={f},half=top]")
            OCUPADO.add((px, b - 1, pz))
    if farol and es_aire(x, b - 1, z):
        put(x, b - 1, z, LINT)
        OCUPADO.add((x, b - 1, z))
    return True


def _dir(a, b):
    dx, dz = b[0] - a[0], b[2] - a[2]
    return {(0, -1): "north", (0, 1): "south", (1, 0): "east", (-1, 0): "west"}.get((dx, dz))


def rieles(camino, desde=0, hasta=None, saltar=()):
    c = camino[desde:hasta]
    for i, p in enumerate(c):
        if p in saltar:
            continue
        x, y, z = p
        if not es_aire(x, y, z) or not es_solido(x, y - 1, z):
            continue
        a = _dir(p, c[i - 1]) if i > 0 else None
        b = _dir(p, c[i + 1]) if i + 1 < len(c) else None
        if (i > 0 and c[i - 1][1] != y) or (i + 1 < len(c) and c[i + 1][1] != y):
            continue
        ds = {d for d in (a, b) if d}
        if ds <= {"north", "south"}:
            forma = "north_south"
        elif ds <= {"east", "west"}:
            forma = "east_west"
        else:
            ns = "north" if "north" in ds else "south"
            ew = "east" if "east" in ds else "west"
            forma = f"{ns}_{ew}"
        put(x, y, z, f"minecraft:rail[shape={forma}]")
        OCUPADO.add((x, y, z))


def marcos_camino(camino, cada=6, desfase=2, **kw):
    """Pone marcos a lo largo de un camino donde el tramo es recto."""
    n = len(camino)
    i = desfase
    while i < n - 2:
        a, b = camino[max(0, i - 3)], camino[min(n - 1, i + 3)]
        dx, dz = abs(b[0] - a[0]), abs(b[2] - a[2])
        if camino[i][1] == a[1] == b[1] and (dx >= 3 * max(dz, 1) or dz >= 3 * max(dx, 1)):
            eje = "x" if dx > dz else "z"
            if marco(*camino[i], eje, **kw):
                i += cada
                continue
        i += 1


def junto_a_muro(x, y, z, maximo=8):
    """Desde (x,y,z) camina hasta encontrar la celda de aire pegada al muro más cercano."""
    mejor = None
    for dx, dz, f in _DIRS:
        for d in range(0, maximo):
            px, pz = x + dx * d, z + dz * d
            if not es_aire(px, y, pz):
                break
            if es_solido(px + dx, y, pz + dz):
                if mejor is None or d < mejor[0]:
                    mejor = (d, px, pz, f)
                break
    return mejor


def en_piso(x, y, z, radio=4):
    """Celda de aire más cercana con piso sólido, al mismo nivel."""
    for r in range(0, radio + 1):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if max(abs(dx), abs(dz)) != r:
                    continue
                px, pz = x + dx, z + dz
                if libre(px, y, pz) and es_solido(px, y - 1, pz) and es_aire(px, y + 1, pz):
                    return px, y, pz
    return None


def tuberia(x, y, z):
    """Tubería de cobre como la de la guía: codo vertical pegado al muro."""
    m = junto_a_muro(x, y, z)
    if not m:
        return
    _, px, pz, f = m
    put(px, y, pz, "minecraft:copper_block")
    for h in range(1, 4):
        put(px, y + h, pz, "minecraft:lightning_rod[facing=up]")
    put(px, y + 4, pz, "minecraft:cut_copper")
    lx, lz = (1, 0) if f in ("north", "south") else (0, 1)
    eje = "east" if lx else "south"
    for k in range(1, 4):
        if es_aire(px + lx * k, y + 4, pz + lz * k):
            put(px + lx * k, y + 4, pz + lz * k, f"minecraft:lightning_rod[facing={eje}]")
    if es_aire(px + lx * 4, y + 4, pz + lz * 4):
        put(px + lx * 4, y + 4, pz + lz * 4, "minecraft:exposed_cut_copper")
    if es_aire(px - lx, y + 1, pz - lz):
        put(px - lx, y + 1, pz - lz, "minecraft:copper_bulb[lit=true]")
    for h in range(0, 5):
        OCUPADO.add((px, y + h, pz))


def puerta(nombre, x1, y1, z1, x2, y2, z2, vista="minecraft:iron_bars", eje_capa="z", muro="minecraft:deepslate_bricks",
           alcance=9):
    """Tabique de 2 bloques que cierra el túnel, con un hueco (la puerta) que se abre por comando.
    La caja dada es el hueco; el tabique se extiende por toda la sección del túnel."""
    x1, x2 = sorted((x1, x2)); y1, y2 = sorted((y1, y2)); z1, z2 = sorted((z1, z2))
    if eje_capa == "z":
        for z in range(z1, z2 + 1):
            for x in range(x1 - alcance, x2 + alcance + 1):
                for y in range(y1, y2 + alcance):
                    if es_aire(x, y, z) and not (x1 <= x <= x2 and y <= y2):
                        put(x, y, z, muro)
    else:
        for x in range(x1, x2 + 1):
            for z in range(z1 - alcance, z2 + alcance + 1):
                for y in range(y1, y2 + alcance):
                    if es_aire(x, y, z) and not (z1 <= z <= z2 and y <= y2):
                        put(x, y, z, muro)
    PUERTAS[nombre] = (x1, y1, z1, x2, y2, z2, vista, eje_capa)
    a = alcance
    if eje_capa == "z":
        ZONA_PUERTA[nombre] = (x1 - a, y1 - 4, z1 - 3, x2 + a, y2 + a, z2 + 3)
    else:
        ZONA_PUERTA[nombre] = (x1 - 3, y1 - 4, z1 - a, x2 + 3, y2 + a, z2 + a)
    caja(x1, y1, z1, x2, y2, z2, "minecraft:barrier")
    if eje_capa == "z":
        caja(x1, y1, z1, x2, y2, z1, vista)
    else:
        caja(x1, y1, z1, x1, y2, z2, vista)
    ocupar(x1 - 2, y1 - 1, z1 - 2, x2 + 2, y2 + 2, z2 + 2)


def _puerta_cmds(nombre, cerrar):
    x1, y1, z1, x2, y2, z2, vista, eje = PUERTAS[nombre]
    if not cerrar:
        return [f"fill {_c(x1)} {_c(y1)} {_c(z1)} {_c(x2)} {_c(y2)} {_c(z2)} minecraft:air"]
    out = [f"fill {_c(x1)} {_c(y1)} {_c(z1)} {_c(x2)} {_c(y2)} {_c(z2)} minecraft:barrier"]
    if eje == "z":
        out.append(f"fill {_c(x1)} {_c(y1)} {_c(z1)} {_c(x2)} {_c(y2)} {_c(z1)} {vista}")
    else:
        out.append(f"fill {_c(x1)} {_c(y1)} {_c(z1)} {_c(x1)} {_c(y2)} {_c(z2)} {vista}")
    return out


# ---------------------------------------------------------------------------
# Plano (ver docs/TOPOS-modelo-minas-olvidadas.docx y la guía de estilo)
# ---------------------------------------------------------------------------
PALANCAS = []          # (x, y, z, estado) de las dos palancas de la capilla
CAMINOS = {}           # caminos con nombre (para marcos, rieles y anclas)
POZO_OCUPADO = set()


def excavar_todo():
    # 1. Bocamina: túnel ancho dentro del acantilado
    CAMINOS["bocamina"] = recta((0, 0, 39), (0, 0, 11))
    tubo(CAMINOS["bocamina"], ancho=4.0, alto=6.6, estilo="piedra", amp=0.18)

    # 2. Pozo de Bajada: chimenea dentada alrededor de la escalera
    sl, xs, ys, zs = _sub(-17, G, -17, 17, 7, 17)
    n = N_FORMA[sl]
    rh = ((np.abs(xs) / 11.2) ** 4 + (np.abs(zs) / 11.2) ** 4) ** 0.25
    lim = 1 + 0.32 * (n + 1) / 2
    techo = 4 + 3 * n
    _excavar(sl, (rh <= lim) & (ys <= techo), "pizarra")

    # 3. Galerías: anillo irregular y ramales
    pts = []
    for k in range(10):
        a = k / 10 * 2 * math.pi
        r = 29 + R.uniform(-2.5, 2.5)
        pts.append((r * math.cos(a), r * math.sin(a)))
    CAMINOS["anillo"] = curva(pts, G)
    tubo(CAMINOS["anillo"], ancho=3.7, alto=6.0)
    for nombre, a, b in (("ramal_n", (0, G, -10), (0, G, -28)), ("ramal_o", (-10, G, 0), (-28, G, 0)),
                         ("ramal_s", (0, G, 10), (0, G, 28))):
        CAMINOS[nombre] = recta(a, b)
        tubo(CAMINOS[nombre], ancho=3.4, alto=5.6)
    # cuevas de botín
    for nombre, a, b, c in (("botin_n", (3, G, -29), (5, G, -42), (6, G, -48)),
                            ("botin_o", (-29, G, 9), (-42, G, 10), (-49, G, 10)),
                            ("botin_ne", (22, G, -19), (31, G, -30), (35, G, -35))):
        CAMINOS[nombre] = recta(a, b)
        tubo(CAMINOS[nombre], ancho=3.0, alto=5.0)
        caverna(c[0], G, c[2], 6, 5.5, 7)
    # capilla (rama en L)
    CAMINOS["capilla"] = recta((-24, G, -15), (-26, G, -26)) + recta((-26, G, -26), (-37, G, -26))[1:]
    tubo(CAMINOS["capilla"], ancho=3.0, alto=5.2)
    caverna(-47, G, -26, 7.5, 6.5, 9, estilo="toba", amp=0.12, min_r=0.85)

    # 4. Depósito
    CAMINOS["deposito_bajada"] = recta((28, G, 0), (33, G, 0)) + rampa((33, G, 0), "x", 1, D, llano=4)[1:]
    tubo(CAMINOS["deposito_bajada"], ancho=3.6, alto=6.0)
    caverna(56, D, 0, 14, 12.5, 13, amp=0.12, min_r=0.9)
    CAMINOS["deposito_salida"] = recta((56, D, 10), (56, D, 32))
    tubo(CAMINOS["deposito_salida"], ancho=3.6, alto=6.0)

    # 5. Vías colapsadas: túnel ancho y alto hacia el oeste, con grietas
    CAMINOS["vias"] = recta((56, V, 32), (56, V, 46)) + recta((56, V, 46), (-4, V, 46))[1:]
    tubo(CAMINOS["vias"], ancho=4.6, alto=9.0)
    for gx in (42, 28, 14):
        caverna(gx, V - 14, 46, 1.8, 6.5, 15, amp=0.1)

    # 6. Fosa de lava (y hueco para la escalera de piedra)
    caverna(-22, FO, 50, 20, 12, 27, estilo="ceniza", amp=0.14, min_r=0.92)
    excavar_caja(-24, FO, 43, -8, V + 3, 52, "ceniza")

    # 7. Vetas de sculk
    CAMINOS["vetas_1"] = recta((-36, FO, 56), (-44, FO, 56)) + rampa((-44, FO, 56), "x", -1, FO - 4, llano=4)[1:]
    tubo(CAMINOS["vetas_1"], ancho=3.4, alto=5.6, estilo="sculk")
    caverna(-61, FO - 4, 54, 8, 8, 10, estilo="sculk", amp=0.15)
    CAMINOS["vetas_2"] = rampa((-60, FO - 4, 47), "z", -1, FO - 9, llano=8)
    tubo(CAMINOS["vetas_2"], ancho=3.4, alto=5.6, estilo="sculk")
    caverna(-60, FO - 9, 22, 9, 8, 11, estilo="sculk", amp=0.15)
    CAMINOS["vetas_3"] = recta((-52, FO - 9, 18), (-47, FO - 9, 18)) + rampa((-47, FO - 9, 18), "x", 1, A, llano=0)[1:] \
        + recta((-41, A, 18), (-41, A, 8))[1:]
    tubo(CAMINOS["vetas_3"], ancho=3.4, alto=5.6, estilo="sculk")

    # 8. Antecámara de la Puerta Sellada y paso a la Arena
    caverna(-39, A, 0, 9, 9, 11, amp=0.12, min_r=0.9)
    CAMINOS["sellada"] = recta((-32, A, 0), (-19, A, 0))
    tubo(CAMINOS["sellada"], ancho=4.6, alto=9.0, amp=0.1)

    # 9. Arena del Capataz y nicho de la estatua
    caverna(2, A, 0, 22, 21, 28, estilo="arena", amp=0.12, p=2.8, min_r=0.95)
    caverna(18, A, 0, 16, 25, 37, estilo="arena", amp=0.08, techo_amp=0.03, min_r=0.95)
    for (cx, cz) in ((2, -24), (2, 24), (-12, -21)):
        caverna(cx, A, cz, 3.2, 3.2, 5, estilo="arena", amp=0.1, min_r=0.95)


# ---------------------------------------------------------------------------
def entrada():
    # Portal de vigas de roble oscuro con tornapuntas (como la guía)
    L = LOG_Y
    for x in (-5, 5):
        for z in (40, 42):
            caja(x, 0, z, x, 7, z, L)
    caja(-7, 8, 40, 7, 8, 40, "minecraft:dark_oak_log[axis=x]")
    caja(-7, 8, 42, 7, 8, 42, "minecraft:dark_oak_log[axis=x]")
    for x in (-5, 5):
        caja(x, 8, 41, x, 8, 41, "minecraft:dark_oak_log[axis=z]")
    caja(-6, 9, 40, 6, 9, 42, "minecraft:dark_oak_planks")
    for x in range(-7, 8):
        put(x, 9, 43, "minecraft:dark_oak_stairs[facing=north]")
        put(x, 10, 41, "minecraft:dark_oak_slab[type=bottom]")
    for z in (40, 42):
        put(-4, 7, z, "minecraft:dark_oak_stairs[facing=west,half=top]")
        put(4, 7, z, "minecraft:dark_oak_stairs[facing=east,half=top]")
        put(-3, 7, z, "minecraft:dark_oak_stairs[facing=west,half=top]")
        put(3, 7, z, "minecraft:dark_oak_stairs[facing=east,half=top]")
    put(0, 7, 41, CADENA); put(0, 6, 41, LINT)
    for (x, z) in ((-6, 40), (6, 40), (-6, 42), (6, 42)):
        for y in range(3, 8):
            if R.random() < 0.6:
                put(x, y, z, "minecraft:vine[" + ("east=true" if x < 0 else "west=true") + "]")
    ocupar(-7, 0, 39, 7, 10, 43)
    # enredaderas que cuelgan del acantilado
    for x in range(-13, 14):
        if abs(x) <= 7 or R.random() > 0.45:
            continue
        top = ALTURA.get((x, 39), 0) - 1
        largo = R.randint(2, 6)
        for y in range(top, max(0, top - largo), -1):
            if es_aire(x, y, 40) or get(x, y, 40) == "<sin tocar>":
                put(x, y, 40, "minecraft:vine[north=true]")
    # marcos interiores y rieles
    marcos_camino(CAMINOS["bocamina"], cada=5, desfase=4)
    rieles_b = [(0, 0, z) for z in range(56, 19, -1)]
    for (x, y, z) in rieles_b:
        if z >= 40:
            put(x, y, z, "minecraft:rail[shape=north_south]")
        elif es_aire(x, y, z):
            put(x, y, z, "minecraft:rail[shape=north_south]")
    vagoneta(0, 0, 50, "t1")
    # Ascensor roto y puerta del Pozo (64 de hierro)
    puerta("pozo", -2, 0, 15, 2, 4, 16, muro="minecraft:stone_bricks")
    for x in (-3, 3):
        caja(x, 0, 17, x, 5, 17, LOG_Y)
    caja(-3, 5, 17, 3, 5, 17, "minecraft:dark_oak_log[axis=x]")
    put(-2, 4, 17, "minecraft:dark_oak_stairs[facing=west,half=top]")
    put(2, 4, 17, "minecraft:dark_oak_stairs[facing=east,half=top]")
    put(0, 4, 18, LINT)
    ancla(0, 0, 20, "topos_a_ascensor")
    put(0, -1, 20, "minecraft:iron_block")
    put(0, 0, 20, "minecraft:heavy_weighted_pressure_plate")
    put(2, 0, 21, "minecraft:oak_sign[rotation=8]{front_text:{messages:[\"\",\"Ascensor roto\",\"64 de hierro\",\"\"]}}")
    ocupar(-3, 0, 14, 3, 6, 22)


def campamento():
    for cx, cz, lana in ((-10, 50, "minecraft:white_wool"), (9, 51, "minecraft:brown_wool"), (-9, 59, "minecraft:white_wool")):
        caja(cx - 2, -1, cz - 2, cx + 2, -1, cz + 2, "minecraft:coarse_dirt")
        for x in range(cx - 2, cx + 3):
            for z in range(cz - 2, cz + 3):
                if x in (cx - 2, cx + 2) or z in (cz - 2, cz + 2):
                    put(x, 0, z, lana)
        caja(cx - 1, 1, cz - 2, cx + 1, 1, cz + 2, lana)
        put(cx, 2, cz - 2, lana); put(cx, 2, cz, lana); put(cx, 2, cz + 2, lana)
        caja(cx - 1, 0, cz - 1, cx + 1, 0, cz + 1, "minecraft:air")
        caja(cx, 0, cz - 2, cx, 1, cz - 2, "minecraft:air")
        put(cx - 1, 0, cz + 1, "minecraft:white_bed[facing=north,part=foot]")
        put(cx - 1, 0, cz, "minecraft:white_bed[facing=north,part=head]")
        contenedor(cx + 1, 0, cz + 1, "t1", "barrel")
    put(0, 0, 60, "minecraft:campfire[lit=true]")
    for x, z in ((-2, 60), (2, 60), (0, 62)):
        put(x, 0, z, "minecraft:spruce_log[axis=x]")
    put(5, 0, 57, "minecraft:crafting_table"); put(6, 0, 57, "minecraft:anvil[facing=north]")
    put(4, 0, 61, "minecraft:smithing_table")
    contenedor(7, 0, 61, "t1", "chest", "west")
    for x in (-12, -6, 6, 12):
        put(x, 0, 46, "minecraft:dark_oak_fence"); put(x, 1, 46, "minecraft:lantern")
    # (El Calderero ahora vive en el Campamento del spawn: ver campamento.py)


def escalera_pozo():
    """Escalera de madera en espiral pegada a la roca: 3 de ancho, barandal y descansos."""
    PL = "minecraft:dark_oak_planks"
    ESC = "minecraft:dark_oak_stairs"
    VALLA = "minecraft:dark_oak_fence"
    caja(-5, -1, 6, 3, -1, 9, PL)
    for x in range(-5, 4):
        put(x, 0, 6, VALLA)
    # pasarela desde el túnel de la Bocamina hasta el descanso
    for z in range(10, 16):
        for x in range(-3, 4):
            if es_aire(x, -1, z):
                put(x, -1, z, PL)
        for x in (-4, 4):
            if es_aire(x, 0, z) and es_aire(x, -1, z):
                put(x, -1, z, "minecraft:dark_oak_log[axis=z]")
                put(x, 0, z, VALLA)
    ocupar(-4, -1, 10, 4, 3, 15)
    lados = {
        "S": (lambda a: [(a, 7), (a, 8), (a, 9)], lambda a: (a, 6), "west"),
        "E": (lambda a: [(7, a), (8, a), (9, a)], lambda a: (6, a), "south"),
        "N": (lambda a: [(a, -7), (a, -8), (a, -9)], lambda a: (a, -6), "east"),
        "W": (lambda a: [(-7, a), (-8, a), (-9, a)], lambda a: (-6, a), "north"),
    }
    esquinas = {"SE": (6, 9, 6, 9), "NE": (6, 9, -9, -6), "NW": (-9, -6, -9, -6), "SW": (-9, -6, 6, 9)}
    vuelta = [("E", range(5, -6, -1)), ("NE", None), ("N", range(5, -6, -1)), ("NW", None),
              ("W", range(-5, 6)), ("SW", None), ("S", range(-5, 6)), ("SE", None)]
    ruta = [("S", range(4, 6)), ("SE", None)] + vuelta * 3
    y = -1
    paso = 0
    descansos = []
    for nombre, rango in ruta:
        if y <= G - 1:
            break
        if rango is None:
            x1, x2, z1, z2 = esquinas[nombre]
            caja(x1, y, z1, x2, y, z2, PL)
            ocupar(x1, y, z1, x2, y + 3, z2)
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    for yy in range(y, y + 4):
                        POZO_OCUPADO.add((x, yy, z))
            # vigas desde el descanso hasta la roca
            sx = 1 if x1 > 0 else -1
            sz = 1 if z1 > 0 else -1
            for d in range(1, 7):
                cx, cz = 9 * sx + d * sx, 9 * sz
                if not es_aire(cx, y, cz):
                    break
                put(cx, y, cz, "minecraft:dark_oak_log[axis=x]")
            descansos.append((nombre, y))
            continue
        cruz, interior, fac = lados[nombre]
        for a in rango:
            if y <= G - 1:
                break
            for (x, z) in cruz(a):
                put(x, y, z, f"{ESC}[facing={fac}]")
                put(x, y - 1, z, PL)
                ocupar(x, y - 1, z, x, y + 3, z)
                for yy in range(y - 1, y + 4):
                    POZO_OCUPADO.add((x, yy, z))
            ix, iz = interior(a)
            put(ix, y, iz, PL); put(ix, y + 1, iz, VALLA)
            OCUPADO.add((ix, y, iz)); OCUPADO.add((ix, y + 1, iz))
            if paso % 4 == 0:
                # poste que baja y tornapuntas
                for h in range(1, 4):
                    if es_aire(ix, y - h, iz):
                        put(ix, y - h, iz, LOG_Y)
            if paso % 6 == 3:
                put(ix, y + 2, iz, "minecraft:lantern")
            mx, mz = cruz(a)[1]
            if paso in (12, 34):
                ancla(mx, y + 1, mz, "topos_trampa")
            paso += 1
            y -= 1
    for (x, z) in ((6, 6), (6, -6), (-6, -6), (-6, 6)):
        caja(x, G, z, x, 6, z, LOG_Y)
        ocupar(x, G, z, x, 6, z)
    signo = {"SE": (1, 1), "NE": (1, -1), "NW": (-1, -1), "SW": (-1, 1)}
    for i, (nombre, yy) in enumerate(descansos[:4]):
        sx, sz = signo[nombre]
        if i in (0, 2):
            contenedor(9 * sx, yy + 1, 9 * sz, "t1" if i == 0 else "t2", "barrel")
            put(9 * sx, yy + 2, 9 * sz, "minecraft:lantern")
        else:
            emboscada(8 * sx, yy + 1, 8 * sz, "t1" if i == 1 else "t2")


def pozo():
    escalera_pozo()
    # jaula del ascensor atascada a media altura
    caja(-2, -21, -2, 2, -21, 2, "minecraft:dark_oak_slab[type=top]")
    for x in range(-2, 3):
        for z in range(-2, 3):
            if abs(x) == 2 or abs(z) == 2:
                put(x, -20, z, "minecraft:iron_bars"); put(x, -19, z, "minecraft:iron_bars")
    caja(-2, -18, -2, 2, -18, 2, "minecraft:dark_oak_slab[type=bottom]")
    for (x, z) in ((-2, -2), (2, 2), (-2, 2), (2, -2)):
        for y in range(-17, 5):
            if es_aire(x, y, z):
                put(x, y, z, CADENA)
    contenedor(0, -20, 0, "t2")
    ocupar(-3, -22, -3, 3, 5, 3)
    # cadenas con faroles a distintas alturas
    for (x, z, largo) in ((4, -3, 9), (-4, 3, 16), (3, 4, 24), (-3, -4, 30), (0, 5, 12), (5, 0, 20), (-5, -1, 36)):
        t = techo_sobre(x, -10, z, 30)
        colgar(x, t, z, largo)
    # escalera de mano en la roca (detalle)
    for y in range(-30, -12):
        m = junto_a_muro(-9, y, 0, 8)
        if m and m[3] == "west":
            put(m[1], y, m[2], "minecraft:ladder[facing=east]")
    caja(-1, G - 1, -1, 1, G - 1, 1, "minecraft:water")
    ocupar(-1, G, -1, 1, G, 1)


def galerias():
    ani = CAMINOS["anillo"]
    marcos_camino(ani, cada=7)
    for k in ("ramal_n", "ramal_o", "ramal_s", "botin_n", "botin_o", "botin_ne", "capilla"):
        marcos_camino(CAMINOS[k], cada=5, desfase=3)
    rieles(ani)
    for k in ("ramal_n", "ramal_o", "ramal_s"):
        rieles(CAMINOS[k], desde=1, hasta=-2)
    # tuberías de cobre en el anillo
    n = len(ani)
    for i in range(5, n, n // 6):
        x, y, z = ani[i]
        tuberia(x, y, z)
    # vagonetas, barriles, trampas y emboscadas a lo largo del anillo
    for j, frac in enumerate((0.05, 0.22, 0.39, 0.56, 0.73, 0.9)):
        x, y, z = ani[int(frac * n)]
        vagoneta(x, y, z, "t2")
    for frac in (0.13, 0.47, 0.64, 0.97):
        x, y, z = ani[int(frac * n)]
        m = junto_a_muro(x, y, z)
        if m:
            contenedor(m[1], y, m[2], "t2", "barrel")
            if es_aire(m[1], y + 1, m[2]):
                contenedor(m[1], y + 1, m[2], "t1", "barrel")
    for frac in (0.31, 0.6, 0.83):
        x, y, z = ani[int(frac * n)]
        ancla(x, y, z, "topos_trampa")
    for frac in (0.1, 0.35, 0.68, 0.8):
        x, y, z = ani[int(frac * n)]
        emboscada(x, y, z, "t2")
    # cuevas de botín
    for (cx, cz) in ((6, -48), (-49, 10), (35, -35)):
        p = en_piso(cx, G, cz, 3)
        if p:
            contenedor(*p, "t2", "chest", "south")
        for _ in range(3):
            q = en_piso(cx + R.randint(-4, 4), G, cz + R.randint(-4, 4), 2)
            if q:
                contenedor(*q, "t2", "barrel")
        t = techo_sobre(cx, G, cz)
        colgar(cx, t, cz, 2)
    emboscada(4, G, -44, "t2")


def capilla():
    cam = CAMINOS["capilla"]
    # tabique secreto de toba (de fuera parece un muro)
    puerta("capilla", -40, G, -27, -39, G + 3, -25, vista="minecraft:tuff_bricks", eje_capa="x", muro="minecraft:tuff_bricks")
    # pista
    m = junto_a_muro(-30, G, -26)
    if m:
        put(m[1], G, m[2], "minecraft:oak_sign[rotation=4]{front_text:{messages:[\"\",\"16 palancas\",\"abren la capilla\",\"\"]}}")
        OCUPADO.add((m[1], G, m[2]))
    # interior: altar de toba, bancas, velas y vitral
    cx, cz = -48, -26
    caja(cx - 3, G - 1, cz - 2, cx - 1, G - 1, cz + 2, "minecraft:chiseled_tuff_bricks")
    caja(cx - 2, G, cz - 1, cx - 2, G, cz + 1, "minecraft:polished_tuff")
    put(cx - 2, G + 1, cz, 'minecraft:chest[facing=east]{Items:[{Slot:13b,' + ITEM_SNBT["placa_1"][1:] + ']}')
    put(cx - 2, G + 1, cz - 1, "minecraft:candle[candles=4,lit=true]")
    put(cx - 2, G + 1, cz + 1, "minecraft:candle[candles=4,lit=true]")
    for x in range(cx + 1, cx + 6, 2):
        for z in (cz - 3, cz - 2, cz + 2, cz + 3):
            if es_aire(x, G, z):
                put(x, G, z, "minecraft:dark_oak_stairs[facing=west]")
    for (x, z) in ((cx - 4, cz - 4), (cx - 4, cz + 4), (cx + 3, cz - 5), (cx + 3, cz + 5)):
        if es_aire(x, G, z):
            caja(x, G, z, x, techo_sobre(x, G, z), z, "minecraft:tuff_brick_wall")
    m = junto_a_muro(cx - 3, G + 3, cz)
    if m:
        for dz in (-1, 0, 1):
            put(m[1] - 1, G + 3, m[2] + dz, "minecraft:purple_stained_glass")
            put(m[1] - 1, G + 4, m[2] + dz, "minecraft:purple_stained_glass")
    ocupar(cx - 4, G - 1, cz - 5, cx + 6, G + 6, cz + 5)
    colgar(cx, techo_sobre(cx, G, cz), cz, 3)
    for (x, z) in ((cx + 4, cz - 4), (cx + 4, cz + 4)):
        p = en_piso(x, G, z, 2)
        if p:
            contenedor(*p, "t3", "barrel")
    emboscada(cx + 3, G, cz, "t3")


def deposito():
    # puerta de las Galerías: la bajada al Depósito se abre al recoger la Placa 1 (capilla)
    puerta("galerias", 31, G, -2, 32, G + 4, 2, eje_capa="x", muro="minecraft:deepslate_bricks")
    marcos_camino(CAMINOS["deposito_bajada"], cada=5)
    marcos_camino(CAMINOS["deposito_salida"], cada=5, desfase=12)
    cx = 56
    # pilares y vigas (como la guía)
    cols = [(x, z) for x in (48, 56, 64) for z in (-6, 6)]
    techo = {}
    for (x, z) in cols:
        t = techo_sobre(x, D, z)
        techo[(x, z)] = t
        caja(x, D, z, x, t, z, LOG_Y)
        put(x, D - 1, z, "minecraft:polished_deepslate")
        ocupar(x, D, z, x, t, z)
    yb = D + 9
    for z in (-6, 6):
        for x in range(48, 65):
            if es_aire(x, yb, z):
                put(x, yb, z, "minecraft:dark_oak_log[axis=x]")
        for x in (48, 56, 64):
            for s, f in ((-1, "west"), (1, "east")):
                if es_aire(x + s, yb - 1, z):
                    put(x + s, yb - 1, z, f"minecraft:dark_oak_stairs[facing={_OPUESTO[f]},half=top]")
    for x in (48, 56, 64):
        for z in range(-6, 7):
            if es_aire(x, yb, z):
                put(x, yb, z, "minecraft:dark_oak_log[axis=z]")
    ocupar(46, yb - 1, -7, 66, yb, 7)
    for (x, z) in ((52, -6), (60, -6), (52, 6), (60, 6), (48, 0), (64, 0), (52, 0), (60, 0)):
        colgar(x, yb - 1, z, 1 + (x + z) % 3)
    # grúa / andamio central al fondo
    gx, gz = 63, 0
    for (x, z) in ((gx - 1, gz - 1), (gx + 1, gz - 1), (gx - 1, gz + 1), (gx + 1, gz + 1)):
        caja(x, D, z, x, D + 8, z, LOG_Y)
    caja(gx - 1, D + 4, gz - 1, gx + 1, D + 4, gz + 1, "minecraft:dark_oak_planks")
    caja(gx - 2, D + 9, gz, gx + 2, D + 9, gz, "minecraft:dark_oak_log[axis=x]")
    caja(gx - 6, D + 9, gz, gx - 3, D + 9, gz, "minecraft:dark_oak_log[axis=x]")
    caja(gx - 6, D + 5, gz, gx - 6, D + 8, gz, CADENA)
    put(gx - 6, D + 4, gz, "minecraft:barrel[facing=down]")
    put(gx, D + 5, gz, "minecraft:lantern")
    for y in range(D, D + 4):
        put(gx - 2, y, gz, "minecraft:ladder[facing=west]")
    ocupar(gx - 7, D, gz - 2, gx + 2, D + 9, gz + 2)
    # barriles y cofres apilados junto a los muros
    for (x, z) in ((44, -9), (44, 9), (60, -11), (52, 11), (66, 7), (66, -7), (50, -11), (62, 10)):
        m = junto_a_muro(x, D, z, 6)
        if not m:
            continue
        _, px, pz, f = m
        contenedor(px, D, pz, "t3", "barrel")
        if es_aire(px, D + 1, pz):
            put(px, D + 1, pz, "minecraft:barrel[facing=up]")
        lx, lz = (1, 0) if f in ("north", "south") else (0, 1)
        if es_aire(px + lx, D, pz + lz):
            contenedor(px + lx, D, pz + lz, "t3", "chest", _OPUESTO[f])
        if es_aire(px - lx, D, pz - lz):
            put(px - lx, D, pz - lz, "minecraft:barrel[facing=up]")
    ancla(cx, D, 0, "topos_a_oleada")
    rieles(CAMINOS["deposito_salida"], desde=4)
    # puerta de la salida al sur (se abre al vencer las oleadas)
    puerta("deposito", 54, D, 17, 58, D + 4, 18, muro="minecraft:deepslate_bricks")
    for x in (53, 59):
        caja(x, D, 16, x, D + 5, 16, LOG_Y)
    caja(53, D + 5, 16, 59, D + 5, 16, "minecraft:dark_oak_log[axis=x]")
    put(56, D + 4, 15, LINT)


def vias():
    cam = CAMINOS["vias"]
    marcos_camino(cam, cada=8, desfase=4, ancho_max=7)
    grietas = []
    for gx in (42, 28, 14):
        grietas += [(x, V, 46) for x in range(gx - 3, gx + 4)]
    rieles(cam, saltar=set(grietas))
    # puentes: roto, pilares, losas
    caja(41, V - 1, 45, 43, V - 1, 45, "minecraft:dark_oak_planks"); put(42, V - 1, 45, "minecraft:air")
    put(42, V - 1, 46, "minecraft:dark_oak_slab[type=top]")
    for x in (27, 29):
        for z in (44, 48):
            t = V - 1
            while es_aire(x, t, z) and t > V - 15:
                put(x, t, z, LOG_Y); t -= 1
    caja(27, V - 1, 44, 29, V - 1, 48, "minecraft:dark_oak_slab[type=top]")
    caja(13, V - 1, 45, 15, V - 1, 47, "minecraft:dark_oak_slab[type=top]")
    put(14, V - 1, 46, "minecraft:air")
    for gx in (42, 28, 14):
        for z in range(40, 53):
            m = None
            if es_aire(gx + 1, V - 8, z) and es_solido(gx + 2, V - 8, z):
                for y in range(V - 14, V):
                    if es_aire(gx + 1, y, z) and es_solido(gx + 2, y, z):
                        put(gx + 1, y, z, "minecraft:ladder[facing=west]")
                break
    for (x, z) in ((36, 46), (20, 45), (6, 47)):
        ancla(x, V, z, "topos_trampa")
    for (x, z) in ((50, 46), (34, 46), (22, 46), (4, 46)):
        emboscada(x, V, z, "t3")
    for (x, z) in ((54, 50), (2, 42), (32, 42)):
        p = en_piso(x, V, z, 3)
        if p:
            contenedor(*p, "t3", "barrel" if x != 54 else "chest")
    vagoneta(30, V, 46, "t3")
    ent(18, V, 46, "summon minecraft:minecart ~0.5 ~ ~0.5 {Rotation:[90f,0f]}")


def fosa():
    # repisa desde las Vías
    for x in range(-8, 0):
        for z in range(42, 51):
            if es_aire(x, V, z):
                put(x, V - 1, z, "minecraft:dark_oak_planks")
                OCUPADO.add((x, V - 1, z))
    for z in range(47, 51):
        if es_aire(-8, V, z):
            put(-8, V, z, "minecraft:dark_oak_fence")
    for (x, z) in ((-8, 42), (-8, 50), (-3, 50)):
        t = V - 2
        while es_aire(x, t, z) and t >= FO:
            put(x, t, z, LOG_Y); t -= 1
    # escalera de piedra: tramo 1 al oeste, descanso, tramo 2 al este
    PIEDRA = "minecraft:polished_blackstone_bricks"
    ESCN = "minecraft:polished_blackstone_brick_stairs"
    y = V - 1
    for k in range(12):
        x = -9 - k
        caja(x, FO - 1, 43, x, y - 1, 45, PIEDRA)
        caja(x, y, 43, x, y, 45, f"{ESCN}[facing=east]")
        caja(x, y + 1, 43, x, y + 4, 45, "minecraft:air")
        if k % 3 == 0:
            put(x, y + 1, 46, "minecraft:polished_blackstone_wall")
        y -= 1
    caja(-24, FO - 1, 43, -21, y, 52, PIEDRA)
    caja(-24, y + 1, 43, -21, y + 4, 52, "minecraft:air")
    put(-22, y + 1, 52, "minecraft:lantern")
    for k in range(8):
        x = -20 + k
        caja(x, FO - 1, 50, x, y - 1, 52, PIEDRA)
        caja(x, y, 50, x, y, 52, f"{ESCN}[facing=west]")
        caja(x, y + 1, 50, x, y + 4, 52, "minecraft:air")
        y -= 1
    ocupar(-25, FO - 1, 42, -8, V + 4, 53)
    # lago de lava al sur
    for x in range(-44, 1):
        for z in range(56, 66):
            if es_aire(x, FO, z) and es_solido(x, FO - 1, z):
                put(x, FO - 1, z, "minecraft:lava")
    # fundición (oeste)
    fx1, fx2, fz1, fz2 = -38, -28, 43, 53
    for x in range(fx1, fx2 + 1):
        for z in range(fz1, fz2 + 1):
            borde = x in (fx1, fx2) or z in (fz1, fz2)
            for y in range(FO, FO + 6):
                if borde:
                    put(x, y, z, "minecraft:polished_blackstone_bricks" if R.random() > 0.2 else
                        "minecraft:cracked_polished_blackstone_bricks")
            put(x, FO + 6, z, "minecraft:blackstone_slab[type=bottom]" if not borde else "minecraft:polished_blackstone")
            put(x, FO - 1, z, "minecraft:polished_blackstone")
    caja(fx2, FO, 47, fx2, FO + 3, 49, "minecraft:air")
    caja(fx1, FO, 47, fx1, FO + 3, 49, "minecraft:air")
    caja(fx1 + 2, FO + 1, fz1, fx1 + 4, FO + 3, fz1, "minecraft:iron_bars")
    for (x, z) in ((-36, 45), (-36, 51)):
        put(x, FO, z, "minecraft:blast_furnace[facing=east,lit=true]")
        put(x, FO + 1, z, "minecraft:blast_furnace[facing=east,lit=true]")
    # chimenea
    caja(-37, FO + 7, 44, -35, FO + 16, 46, "minecraft:polished_blackstone_bricks")
    caja(-36, FO + 7, 45, -36, FO + 16, 45, "minecraft:air")
    put(-36, FO + 6, 45, "minecraft:magma_block")
    put(-30, FO, 45, "minecraft:lava_cauldron")
    put(-30, FO, 51, "minecraft:anvil[facing=north]")
    ocupar(fx1 - 1, FO - 1, fz1 - 1, fx2 + 1, FO + 17, fz2 + 1)
    for (x, z) in ((-33, 44), (-33, 52)):
        colgar(x, FO + 5, z, 1)
    ancla(-33, FO, 48, "topos_a_fundidor")
    contenedor(-30, FO, 52, "t4", "chest", "north")
    p = en_piso(-5, FO, 46, 4)
    if p:
        contenedor(*p, "t4", "barrel")
    for (x, z) in ((-12, 46), (-24, 56), (-40, 50)):
        p = en_piso(x, FO, z, 3)
        if p:
            emboscada(*p, "t4")
    for (x, z) in ((-12, 44), (-26, 47), (-6, 56), (-38, 58), (-18, 60)):
        colgar(x, techo_sobre(x, FO, z, 30), z, R.randint(4, 10))


def vetas():
    # puerta de la Fosa: el paso a las Vetas se abre al recoger la Placa 3 (Fundidor)
    puerta("fosa", -43, FO - 1, 54, -42, FO + 3, 58, eje_capa="x", muro="minecraft:polished_blackstone_bricks")
    for k in ("vetas_1", "vetas_2", "vetas_3"):
        marcos_camino(CAMINOS[k], cada=6, desfase=2)
    for (cx, y, cz, r) in ((-61, FO - 4, 54, 8), (-60, FO - 9, 22, 9)):
        S = 0
        for _ in range(40):
            x, z = cx + R.randint(-r, r), cz + R.randint(-r, r)
            if es_aire(x, y, z) and es_solido(x, y - 1, z) and (x, y, z) not in OCUPADO:
                put(x, y - 1, z, "minecraft:sculk")
                if R.random() < 0.15:
                    put(x, y, z, "minecraft:sculk_sensor")
                elif R.random() < 0.25:
                    put(x, y, z, "minecraft:amethyst_cluster[facing=up]")
        for _ in range(4):
            x, z = cx + R.randint(-r + 2, r - 2), cz + R.randint(-r + 2, r - 2)
            colgar(x, techo_sobre(x, y, z), z, R.randint(1, 4))
        p = en_piso(cx - 3, y, cz + 3, 3)
        if p:
            contenedor(*p, "t4")
    emboscada(-60, FO - 4, 52, "t4")
    emboscada(-58, FO - 9, 22, "t4")
    emboscada(-54, FO - 9, 15, "t4")
    vagoneta(-55, FO - 9, 18, "t4")


def puerta_sellada():
    # Tabique de piedra con la reja (5 de ancho, 5 de alto)
    puerta("sellada", -27, A, -2, -26, A + 4, 2, eje_capa="x", muro="minecraft:deepslate_bricks", alcance=10)
    X = -28
    # muro de sillería alrededor del arco (cara oeste)
    for x in (X, X - 1):
        for z in range(-7, 8):
            for y in range(A, A + 14):
                if es_aire(x, y, z) and (abs(z) >= 5 or y >= A + 8):
                    put(x, y, z, R.choice(["minecraft:deepslate_bricks", "minecraft:deepslate_bricks",
                                           "minecraft:cracked_deepslate_bricks", "minecraft:deepslate_tiles"]))
    # pilares gruesos con basa y capitel
    for x in (X, X - 1):
        for z in (-4, -3, 3, 4):
            for y in range(A, A + 8):
                b = "minecraft:polished_deepslate" if z in (-3, 3) else "minecraft:deepslate_tiles"
                if y == A:
                    b = "minecraft:polished_deepslate"
                if y == A + 7:
                    b = "minecraft:chiseled_deepslate"
                put(x, y, z, b)
    for z in (-4, -3, 3, 4):
        put(X - 2, A, z, "minecraft:deepslate_tile_stairs[facing=east]")
        put(X - 2, A + 7, z, "minecraft:deepslate_tile_stairs[facing=east,half=top]")
    # dintel, arco y piedra angular
    for x in (X, X - 1):
        for z in range(-2, 3):
            put(x, A + 6, z, "minecraft:deepslate_tiles")
            put(x, A + 7, z, "minecraft:deepslate_bricks")
    put(X - 1, A + 7, 0, "minecraft:chiseled_deepslate")
    put(X - 1, A + 8, 0, "minecraft:chiseled_deepslate")
    put(X - 2, A + 8, 0, "minecraft:deepslate_tile_stairs[facing=east,half=top]")
    for x in (X, X - 1):
        put(x, A + 5, -2, "minecraft:deepslate_tile_stairs[facing=north,half=top]")
        put(x, A + 5, 2, "minecraft:deepslate_tile_stairs[facing=south,half=top]")
        for z in (-1, 0, 1):
            put(x, A + 5, z, "minecraft:deepslate_tile_slab[type=top]")
    for z in range(-5, 6):
        put(X - 2, A + 6, z, "minecraft:deepslate_brick_stairs[facing=east,half=top]") if abs(z) <= 2 else None
    # faroles con cadena a los lados
    for z in (-5, 5):
        t = techo_sobre(X - 3, A, z, 12)
        colgar(X - 3, t, z, max(1, t - (A + 4)))
    # tres pedestales con placa
    for z in (-2, 0, 2):
        put(-31, A, z, "minecraft:polished_deepslate")
        put(-31, A + 1, z, "minecraft:heavy_weighted_pressure_plate")
    caja(-32, A - 1, -3, -30, A - 1, 3, "minecraft:deepslate_tiles")
    ocupar(-33, A - 1, -7, -26, A + 9, 7)
    ancla(-33, A, 0, "topos_a_puerta_minas")
    ancla(-41, A, 0, "topos_punto")
    for (x, z) in ((-44, -5), (-44, 5), (-37, -7), (-37, 7)):
        colgar(x, techo_sobre(x, A, z, 14), z, R.randint(2, 4))
    marcos_camino(CAMINOS["sellada"][9:], cada=4, desfase=1)


def arena():
    # balcones de madera a lo largo de los muros norte y sur (como la guía)
    YB = A + 8
    for s in (-1, 1):
        f_muro = "north" if s < 0 else "south"
        bordes = {}
        for x in range(-13, 16):
            zw = None
            for z in range(0, 30):
                zz = s * z
                if not es_aire(x, YB, zz):
                    zw = zz - s
                    break
            if zw is None:
                continue
            bordes[x] = zw
            for d in range(0, 3):
                put(x, YB, zw - s * d, "minecraft:dark_oak_planks")
                OCUPADO.add((x, YB, zw - s * d))
            put(x, YB + 1, zw - s * 3, "minecraft:dark_oak_fence")
            put(x, YB - 1, zw - s * 3, "minecraft:dark_oak_log[axis=x]")
            OCUPADO.add((x, YB + 1, zw - s * 3))
        for x in (-10, -4, 2, 8, 14):
            if x in bordes:
                ancla(x, YB + 1, bordes[x] - s, "topos_arquero")
        for x in range(-12, 16, 5):
            if x not in bordes:
                continue
            zp = bordes[x] - s * 3
            for y in range(A, YB - 1):
                put(x, y, zp, LOG_Y)
            put(x, YB - 2, zp + s, f"minecraft:dark_oak_stairs[facing={_OPUESTO[f_muro]},half=top]")
            put(x - 1, YB - 2, zp, "minecraft:dark_oak_stairs[facing=east,half=top]")
            put(x + 1, YB - 2, zp, "minecraft:dark_oak_stairs[facing=west,half=top]")
            put(x, YB + 2, zp, "minecraft:dark_oak_fence")
            put(x, YB + 3, zp, "minecraft:lantern")
            put(x, A - 1, zp, "minecraft:polished_deepslate")
            ocupar(x - 1, A, zp - 1, x + 1, YB + 3, zp + 1)
    # piso de combate plano: sin zócalo, escalones ni pilas en la capa base (el relieve respeta OCUPADO)
    for x in range(-26, 18):
        for z in range(-28, 29):
            for y in (A, A + 1):
                if es_aire(x, y, z):
                    OCUPADO.add((x, y, z))
    for (x, z) in ((-8, -8), (-8, 8), (8, -8), (8, 8), (0, -12), (0, 12), (-14, 0)):
        colgar(x, techo_sobre(x, A, z, 30), z, R.randint(6, 12))
    # nichos de la cuadrilla
    for (x, z) in ((2, -24), (2, 24), (-12, -21)):
        ancla(x, A, z, "topos_nicho")
    ancla(0, A, 0, "topos_a_arena_capataz")
    for x in range(-20, 12, 5):
        for z in range(-20, 21, 5):
            if es_aire(x, A, z) and es_solido(x, A - 1, z):
                put(x, A, z, "minecraft:light[level=13]")
                OCUPADO.add((x, A, z))
    # faroles en el piso junto a los muros laterales
    for s_ in (-1, 1):
        for x in range(-12, 16, 5):
            ultimo = None
            for d in range(8, 30):
                if not es_aire(x, A, s_ * d):
                    break
                ultimo = s_ * d
            if ultimo is not None and es_aire(x, A, ultimo) and es_solido(x, A - 1, ultimo):
                put(x, A, ultimo, "minecraft:lantern")
                OCUPADO.add((x, A, ultimo))
    estatua()


# ---------------------------------------------------------------------------
# El esqueleto minero gigante (fondo de la Arena, mirando al oeste)
# u = z (izquierda del jugador = norte), v = altura sobre el piso, x = profundidad
# ---------------------------------------------------------------------------
HUESO = "minecraft:bone_block[axis=y]"


def _px(u, v, x1, x2, bloque, forzar=True):
    for x in range(x1, x2 + 1):
        if forzar or es_aire(x, A + v, u):
            put(x, A + v, u, bloque)
            OCUPADO.add((x, A + v, u))


def _linea(u1, v1, u2, v2, x1, x2, bloque, grosor=1):
    n = max(abs(u2 - u1), abs(v2 - v1), 1)
    for i in range(n + 1):
        u = round(u1 + (u2 - u1) * i / n)
        v = round(v1 + (v2 - v1) * i / n)
        for du in range(grosor):
            for dv in range(grosor):
                _px(u + du, v + dv, x1, x2, bloque)


def estatua():
    """El Capataz de piedra: torso gigante tras un muro, casco de oro con lámpara, ojos que
    brillan bajo una ceja ceñuda, una garra sobre el muro y el pico alzado. Mira al oeste."""
    FX = 19  # cara frontal
    OSC = "minecraft:polished_blackstone"
    # nada de estalactitas ni cadenas delante de la estatua
    ocupar(FX - 7, A + 5, -22, FX + 14, A + 45, 22)
    # Muro bajo de ladrillo (la estatua sale de detrás) con almenas y velas
    for u in range(-17, 18):
        alto = 3 if abs(u) < 14 else 2
        for v in range(0, alto + 1):
            _px(u, v, FX, FX + 10, R.choice(["minecraft:deepslate_bricks", "minecraft:cracked_deepslate_bricks",
                                             "minecraft:deepslate_tiles", "minecraft:polished_deepslate"]))
        if abs(u) < 14 and u % 3 == 0:
            _px(u, 4, FX, FX, "minecraft:deepslate_brick_wall")
    for u in range(-15, 16):
        put(FX - 2, A, u, "minecraft:deepslate_brick_wall")
        put(FX - 2, A + 1, u, "minecraft:deepslate_brick_wall" if u % 4 else "minecraft:chiseled_deepslate")
        OCUPADO.add((FX - 2, A, u)); OCUPADO.add((FX - 2, A + 1, u))
        if u % 4 == 0:
            put(FX - 2, A + 2, u, "minecraft:candle[candles=4,lit=true]")
    # Columna y costillas (anchas, curvadas hacia delante)
    for v in range(4, 16):
        _px(-1, v, FX + 3, FX + 6, HUESO); _px(0, v, FX + 3, FX + 6, HUESO)
    for v, ancho in ((5, 6), (7, 7), (9, 8), (11, 9), (13, 9)):
        for u in range(-ancho, ancho + 1):
            prof = FX + 1 if abs(u) >= ancho - 1 else (FX + 2 if abs(u) >= ancho - 3 else FX + 3)
            _px(u, v, prof, prof + 1, "minecraft:bone_block[axis=z]")
        for u in (-ancho, ancho):
            _px(u, v + 1, FX + 1, FX + 2, HUESO)
    # Hombros anchos con hombreras de hierro oscuro
    for u in range(-13, 14):
        _px(u, 15, FX + 2, FX + 5, "minecraft:bone_block[axis=z]")
    for side in (-1, 1):
        for du in range(10, 16):
            for v in (15, 16, 17):
                if du + (v - 15) <= 16:
                    _px(side * du, v, FX + 1, FX + 6, OSC if v > 15 else HUESO)
        _px(side * 12, 18, FX + 2, FX + 4, "minecraft:polished_blackstone_wall")
    for v in (16, 17):
        _px(-2, v, FX + 3, FX + 6, HUESO); _px(1, v, FX + 3, FX + 6, HUESO)
        _px(-1, v, FX + 3, FX + 6, HUESO); _px(0, v, FX + 3, FX + 6, HUESO)
    # Cráneo grande y anguloso (14 de ancho, 12 de alto)
    ancho_v = {18: 4, 19: 5, 20: 6, 21: 7, 22: 7, 23: 7, 24: 7, 25: 7, 26: 7, 27: 6, 28: 6, 29: 5}
    for v, a in ancho_v.items():
        for u in range(-a, a):
            _px(u, v, FX + 1, FX + 9, HUESO)
    # pómulos marcados
    for u in (-7, 6):
        _px(u, 22, FX, FX, HUESO); _px(u, 23, FX, FX, HUESO)
    # mandíbula abierta: dientes arriba y abajo, boca negra
    for u in range(-5, 5):
        _px(u, 21, FX + 1, FX + 1, "minecraft:bone_block[axis=y]" if u % 2 == 0 else "minecraft:air")
        _px(u, 20, FX + 1, FX + 2, "minecraft:air")
        _px(u, 20, FX + 3, FX + 3, "minecraft:black_concrete")
        _px(u, 21, FX + 2, FX + 2, "minecraft:black_concrete")
        _px(u, 19, FX + 1, FX + 1, "minecraft:bone_block[axis=y]" if u % 2 else "minecraft:air")
        _px(u, 19, FX + 2, FX + 2, "minecraft:black_concrete")
    # nariz: triángulo invertido
    for (u, v) in ((-1, 22), (0, 22), (-2, 23), (-1, 23), (0, 23), (1, 23)):
        _px(u, v, FX + 1, FX + 1, "minecraft:air"); _px(u, v, FX + 2, FX + 2, "minecraft:black_concrete")
    # cuencas inclinadas (ceño): más altas por fuera, bajan hacia el centro
    cuencas = [(-6, 25), (-6, 26), (-5, 24), (-5, 25), (-5, 26), (-4, 24), (-4, 25), (-4, 26), (-3, 24), (-3, 25),
               (-2, 24)]
    for (u, v) in cuencas + [(-1 - u, v) for (u, v) in cuencas]:
        _px(u, v, FX + 1, FX + 1, "minecraft:air")
        _px(u, v, FX + 2, FX + 2, "minecraft:black_concrete")
    for (u, v) in ((-4, 25), (-5, 25), (3, 25), (4, 25)):
        _px(u, v, FX + 2, FX + 2, "minecraft:magma_block")
    # ceja de hueso que sobresale y da sombra
    ceja = [(-7, 27), (-6, 27), (-5, 27), (-4, 26), (-3, 26), (-2, 25), (-1, 25)]
    for (u, v) in ceja + [(-1 - u, v) for (u, v) in ceja]:
        _px(u, v, FX, FX, HUESO)
    # Casco de minero de oro con ala ancha y lámpara
    for u in range(-9, 9):
        _px(u, 30, FX - 1, FX + 10, "minecraft:gold_block")
    for v, a in ((31, 7), (32, 7), (33, 6), (34, 5)):
        for u in range(-a, a):
            _px(u, v, FX, FX + 9, "minecraft:gold_block" if v < 34 else "minecraft:raw_gold_block")
    for u in range(-7, 7):
        _px(u, 31, FX - 1, FX - 1, "minecraft:raw_gold_block" if u % 3 else "minecraft:gold_block")
    for (u, v) in ((-1, 32), (0, 32), (-1, 33), (0, 33)):
        _px(u, v, FX - 2, FX - 1, "minecraft:ochre_froglight")
    for (u, v) in ((-2, 32), (1, 32), (-2, 33), (1, 33), (-1, 34), (0, 34), (-1, 31), (0, 31)):
        _px(u, v, FX - 2, FX - 1, "minecraft:iron_block")
    # Brazo izquierdo (norte): baja y clava la garra sobre el muro, inclinado hacia la arena
    _linea(-13, 15, -16, 10, FX + 2, FX + 4, HUESO, 2)
    _linea(-16, 10, -13, 5, FX + 1, FX + 2, HUESO, 2)
    for u in range(-15, -9):
        _px(u, 4, FX - 2, FX + 1, HUESO)
    for u in (-15, -13, -11):
        _px(u, 3, FX - 2, FX - 2, "minecraft:bone_block[axis=y]")
        _px(u, 2, FX - 3, FX - 3, "minecraft:bone_block[axis=y]")
        OCUPADO.add((FX - 3, A + 2, u))
    # Brazo derecho (sur): alzado, con el pico sobre la cabeza
    _linea(13, 15, 17, 20, FX + 2, FX + 4, HUESO, 2)
    _linea(17, 20, 14, 26, FX + 1, FX + 2, HUESO, 2)
    for (u, v) in ((12, 26), (13, 26), (14, 27), (15, 27), (13, 27), (14, 28), (12, 27)):
        _px(u, v, FX, FX + 2, HUESO)
    # Pico: mango largo de roble oscuro inclinado y cabeza de hierro sobre el casco
    _linea(16, 21, 11, 35, FX, FX + 1, "minecraft:dark_oak_log[axis=y]", 1)
    _linea(17, 21, 12, 35, FX, FX + 1, "minecraft:dark_oak_log[axis=y]", 1)
    cabeza = [(2, 33), (3, 34), (4, 35), (5, 35), (6, 36), (7, 36), (8, 36), (9, 36), (10, 36), (11, 36),
              (12, 36), (13, 36), (14, 35), (15, 35), (16, 34), (17, 33), (18, 32)]
    for (u, v) in cabeza:
        _px(u, v, FX - 1, FX + 1, "minecraft:iron_block")
        _px(u, v - 1, FX - 1, FX, "minecraft:polished_andesite")
    for (u, v) in ((1, 32), (19, 31)):
        _px(u, v, FX - 1, FX, "minecraft:iron_block")
    # la estatua queda en penumbra: solo velas en el muro y la lámpara del casco


# ---------------------------------------------------------------------------
# Armado
# ---------------------------------------------------------------------------
_HECHO = []


N_PALANCAS = 16


def _zona1(x, y, z):
    """Primera zona: Bocamina, Pozo de Bajada y Galerías (sin la capilla ni la bajada al Depósito)."""
    if -7 <= x <= 7 and 11 <= z <= 40 and -1 <= y <= 8:
        return "bocamina"
    if abs(x) <= 17 and abs(z) <= 17 and G + 1 <= y <= -3:
        return "pozo"
    if G <= y <= G + 5 and x * x + z * z <= 62 * 62:
        if x <= -37 and -36 <= z <= -16:
            return None          # interior de la capilla
        if x >= 30 and abs(z) <= 5:
            return None          # bajada al Depósito
        return "galerias"
    return None


def esconder_palancas():
    """16 palancas en muros de la primera zona, en rincones poco visibles y repartidas."""
    cupo = {"galerias": 16}
    dirs = ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south"))
    aire = W == AIRE
    cand = {k: [] for k in cupo}
    idx = np.argwhere(aire)
    for i, j, k in idx:
        x, y, z = int(i) - OX, int(j) - OY, int(k) - OZ
        zona = _zona1(x, y, z)
        if zona not in cupo or (x, y, z) in OCUPADO:
            continue
        if zona == "pozo" and not any((x + a, y + b, z + c) in POZO_OCUPADO
                                      for a in range(-3, 4) for b in range(-2, 3) for c in range(-3, 4)):
            continue            # en el Pozo: solo junto a la escalera, para que se alcance
        # a 1 o 2 bloques del piso
        if not (es_solido(x, y - 1, z) or (es_aire(x, y - 1, z) and es_solido(x, y - 2, z))):
            continue
        for dx, dz, f in dirs:
            n = get(x + dx, y, z + dz)
            if n in ("minecraft:barrier", "<sin tocar>", "<fuera>") or not es_solido(x + dx, y, z + dz):
                continue
            if any(t in n for t in ("stairs", "slab", "_wall", "fence", "bars", "glass", "leaves", "lantern", "chain",
                                    "chest", "barrel", "door", "trapdoor", "sculk_vein", "dripstone", "web")):
                continue
            # escondite: pocas celdas de aire alrededor (rincones, huecos, detrás de cosas)
            sub = aire[max(i - 2, 0):i + 3, max(j - 1, 0):j + 2, max(k - 2, 0):k + 3]
            cand[zona].append((int(sub.sum()), x, y, z, f))
            break
    elegidas = []
    for zona, n in cupo.items():
        lista = sorted(cand[zona])
        lista = lista[:max(n * 12, len(lista) // 4)]   # los rincones más cerrados
        R.shuffle(lista)
        tomadas = []
        for c in sorted(lista, key=lambda c: c[0]):
            if len(tomadas) >= n:
                break
            if all((c[1] - t[1]) ** 2 + (c[2] - t[2]) ** 2 + (c[3] - t[3]) ** 2 >= 14 ** 2 for t in tomadas + elegidas):
                tomadas.append(c)
        for c in lista:      # si faltan, se relaja la distancia
            if len(tomadas) >= n:
                break
            if c not in tomadas and all((c[1] - t[1]) ** 2 + (c[3] - t[3]) ** 2 >= 8 ** 2 for t in tomadas + elegidas):
                tomadas.append(c)
        elegidas += tomadas
    for (_s, x, y, z, f) in elegidas:
        put(x, y, z, f"minecraft:lever[face=wall,facing={f},powered=false]")
        OCUPADO.add((x, y, z))
        PALANCAS.append((x, y, z, f"face=wall,facing={f}"))


def _zonas_abiertas():
    """Componentes conexas de aire de la mina con todas las puertas cerradas."""
    from collections import deque
    abierto = AIRE_C.copy()
    for (x1, y1, z1, x2, y2, z2, _v, _e) in PUERTAS.values():
        abierto[x1 + OX:x2 + OX + 1, y1 + OY:y2 + OY + 1, z1 + OZ:z2 + OZ + 1] = False
    for (x1, y1, z1, x2, y2, z2) in ZONA_PUERTA.values():
        sub = W[x1 + OX:x2 + OX + 1, y1 + OY:y2 + OY + 1, z1 + OZ:z2 + OZ + 1]
        a = abierto[x1 + OX:x2 + OX + 1, y1 + OY:y2 + OY + 1, z1 + OZ:z2 + OZ + 1]
        a &= ~np.isin(sub, [bid(m) for m in MUROS_PUERTA])
    L = np.zeros(W.shape, dtype=np.int16)
    n = 0
    for semilla in map(tuple, np.argwhere(abierto)):
        if L[semilla]:
            continue
        n += 1
        L[semilla] = n
        q = deque([semilla])
        while q:
            i, j, k = q.popleft()
            for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                a, b, c = i + di, j + dj, k + dk
                if 0 <= a < NX and 0 <= b < NY and 0 <= c < NZ and abierto[a, b, c] and not L[a, b, c]:
                    L[a, b, c] = n
                    q.append((a, b, c))
    return L, abierto


def separar_zonas():
    """Barreras entre zonas distintas: aunque se pueda picar, no se pasa de una zona a otra
    sin abrir su puerta. Se crece cada zona 3 capas dentro de la roca; donde dos zonas se
    encuentran (a 2 o más bloques de su aire) se pone barrera."""
    L, abierto = _zonas_abiertas()
    tam = np.bincount(L.ravel())
    chicas = np.nonzero(tam < 300)[0]
    L[np.isin(L, chicas)] = 0
    paso = np.zeros(W.shape, dtype=np.int8)
    choque = np.zeros(W.shape, dtype=bool)
    roca = ~abierto
    for st in range(1, 4):
        mx = np.zeros_like(L); mn = np.full_like(L, 32767)
        for ax in range(3):
            for d in (1, -1):
                v = np.roll(L, d, axis=ax)
                mx = np.maximum(mx, v)
                mn = np.minimum(mn, np.where(v > 0, v, 32767))
        nuevo = roca & (L == 0) & (mx > 0)
        L[nuevo] = mx[nuevo]
        paso[nuevo] = st
        choque |= nuevo & (mn != mx)
    # celdas de roca con vecino de otra zona
    for ax in range(3):
        for d in (1, -1):
            v = np.roll(L, d, axis=ax)
            choque |= roca & (L > 0) & (v > 0) & (v != L)
    libre = np.ones(W.shape, dtype=bool)
    for (x1, y1, z1, x2, y2, z2) in ZONA_PUERTA.values():
        libre[x1 + OX:x2 + OX + 1, y1 + OY:y2 + OY + 1, z1 + OZ:z2 + OZ + 1] = False
    # la capa 3 se repone donde la decoración (vigas, postes, relieve) la tapó
    ys = (np.arange(NY) - OY)[None, :, None]
    zs = (np.arange(NZ) - OZ)[None, None, :]
    capa3 = roca & (paso == 3) & (L > 0) & libre & ((ys <= -3) | (MONTE & (zs <= 13)))
    W[capa3 & (W != BARRERA) & (W != 0)] = BARRERA
    marcar = choque & (paso >= 2) & libre
    W[marcar] = BARRERA
    SEPARACION.append(int(marcar.sum()))
    SEPARACION.append(int((choque & (paso == 1) & libre).sum()))


SEPARACION = []
MUROS_PUERTA = ("minecraft:deepslate_bricks", "minecraft:stone_bricks", "minecraft:tuff_bricks",
                "minecraft:polished_blackstone_bricks", "minecraft:iron_bars", "minecraft:barrier")


def iluminar(cada=5, nivel=12):
    """Luz invisible a ras de piso en toda la mina (bloques light: no tapan la vista ni se pueden
    romper en supervivencia). La estatua del Capataz queda en penumbra."""
    aire = W == AIRE
    piso = aire & np.roll(W != AIRE, 1, axis=1) & AIRE_C
    xs = (np.arange(NX) - OX)[:, None, None]
    ys = (np.arange(NY) - OY)[None, :, None]
    zs = (np.arange(NZ) - OZ)[None, None, :]
    rejilla = ((xs + ys) % cada == 0) & ((zs + 2 * ys) % cada == 0)
    x1, y1, z1, x2, y2, z2 = ESTATUA_CAJA
    estatua = (xs >= x1) & (xs <= x2) & (ys >= y1) & (ys <= y2) & (zs >= z1) & (zs <= z2)
    m = piso & rejilla & ~estatua & (ys <= 2)
    for (i, j, k) in np.argwhere(m):
        x, y, z = int(i) - OX, int(j) - OY, int(k) - OZ
        if (x, y, z) not in OCUPADO:
            put(x, y, z, f"minecraft:light[level={nivel}]")


def construir():
    if _HECHO:
        return
    _HECHO.append(1)
    montana()
    excavar_todo()
    cascara()
    entrada()
    campamento()
    pozo()
    galerias()
    capilla()
    deposito()
    vias()
    fosa()
    vetas()
    puerta_sellada()
    arena()
    relieve()
    esconder_palancas()
    iluminar()
    separar_zonas()


# Caja protegida (relativa al origen): montaña + campamento + toda la mina
CAJA = (-80, -100, -78, 80, 62, 74)
# Estatua del Capataz (oro, hierro, carbón): nadie puede picar cerca de ella
ESTATUA_CAJA = (8, A - 2, -24, 34, A + 40, 24)

PRIORIDAD = ("fence", "_wall", "log", "planks", "stairs", "slab", "iron_bars", "chain", "ladder", "lightning_rod",
             "rail", "lantern", "candle", "lever", "sign", "chest", "barrel", "water", "lava")


def _prio(n):
    for i, s in enumerate(PRIORIDAD):
        if s in n:
            return i
    return len(PRIORIDAD) - 3


def _mallado(mask):
    """Cajas (en índices) que cubren la máscara: mallado voraz con límite de volumen."""
    cajas = []
    vis = np.zeros(mask.shape, dtype=bool)
    for (i, j, k) in np.argwhere(mask):
        if vis[i, j, k]:
            continue
        k2 = k
        while k2 + 1 < NZ and mask[i, j, k2 + 1] and not vis[i, j, k2 + 1]:
            k2 += 1
        lk = k2 - k + 1
        i2 = i
        while i2 + 1 < NX and (i2 - i + 2) * lk <= LIMITE and mask[i2 + 1, j, k:k2 + 1].all() \
                and not vis[i2 + 1, j, k:k2 + 1].any():
            i2 += 1
        li = i2 - i + 1
        j2 = j
        while j2 + 1 < NY and li * lk * (j2 - j + 2) <= LIMITE and mask[i:i2 + 1, j2 + 1, k:k2 + 1].all() \
                and not vis[i:i2 + 1, j2 + 1, k:k2 + 1].any():
            j2 += 1
        vis[i:i2 + 1, j:j2 + 1, k:k2 + 1] = True
        cajas.append((i, j, k, i2, j2, k2))
    return cajas


def _cmd(caja, bloque):
    i, j, k, i2, j2, k2 = caja
    x, y, z = i - OX, j - OY, k - OZ
    x2, y2, z2 = i2 - OX, j2 - OY, k2 - OZ
    if (x, y, z) == (x2, y2, z2):
        return (1, f"setblock {_c(x)} {_c(y)} {_c(z)} {bloque}")
    vol = (x2 - x + 1) * (y2 - y + 1) * (z2 - z + 1)
    return (vol, f"fill {_c(x)} {_c(y)} {_c(z)} {_c(x2)} {_c(y2)} {_c(z2)} {bloque}")


def comandos():
    construir()
    usados = np.unique(W)
    barrera, solidos, aire, fragiles = [], [], [], []
    for i in usados:
        if i == 0:
            continue
        n = PAL[i]
        if i == BARRERA:
            barrera += [_cmd(c, n) for c in _mallado(W == i)]
        elif i == AIRE:
            aire += [_cmd(c, n) for c in _mallado(W == i)]
        elif _fragil(n):
            for (a, b, c) in np.argwhere(W == i):
                orden = -b if ("dripstone" in n or "vine" in n) else b   # lo que cuelga: de arriba hacia abajo
                fragiles.append((_prio(n), orden, (1, f"setblock {_c(a - OX)} {_c(b - OY)} {_c(c - OZ)} {n}")))
        else:
            solidos += [_cmd(c, n) for c in _mallado(W == i)]
    fragiles.sort(key=lambda t: (t[0], t[1]))
    return barrera, solidos, aire, [f[2] for f in fragiles], [(1, e) for e in ENT]


def pasos(max_bloques=120000, max_cmds=600):
    grupos = comandos()
    out = []
    for g in grupos:
        actual, vol = [], 0
        for peso, c in g:
            if actual and (vol + peso > max_bloques or len(actual) >= max_cmds):
                out.append(actual)
                actual, vol = [], 0
            actual.append(c)
            vol += peso
        if actual:
            out.append(actual)
    return out
