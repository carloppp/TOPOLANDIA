"""Campamento de Topolandia (spawn): se construye por código alrededor del jugador.

Origen = bloque donde están los pies del admin (y=0). El suelo queda en y=-1.
Devuelve listas de comandos relativos (~x ~y ~z) para ejecutar 'at' el marcador de origen.
"""
import random

R = 24          # radio de la explanada (49x49)
SPAWN = (0, 0, 16)
ANCLAS = {"cartografo": (12, 0, -10), "calderero": (-12, 0, -10)}

_rng = random.Random(1412)


def _c(x, y, z):
    return f"~{x} ~{y} ~{z}"


class Obra:
    def __init__(self):
        self.cmds = []

    def fill(self, x1, y1, z1, x2, y2, z2, b, extra=""):
        self.cmds.append(f"fill {_c(x1, y1, z1)} {_c(x2, y2, z2)} {b}{(' ' + extra) if extra else ''}")

    def set(self, x, y, z, b):
        self.cmds.append(f"setblock {_c(x, y, z)} {b}")


def _terreno(o):
    # Limpia el aire de encima (árboles, terreno) y nivela
    for y1, y2 in ((0, 10), (11, 21), (22, 30)):
        o.fill(-R, y1, -R, R, y2, R, "minecraft:air")
    for b in ("#minecraft:air", "minecraft:water", "minecraft:lava"):
        o.fill(-R, -6, -R, R, -2, R, "minecraft:dirt", f"replace {b}")
    o.fill(-R, -1, -R, R, -1, R, "minecraft:grass_block")
    # Algo de hierba alta y flores para que no se vea liso
    for _ in range(140):
        x, z = _rng.randint(-R + 1, R - 1), _rng.randint(-R + 1, R - 1)
        if abs(x) < 9 and abs(z) < 9 or abs(x) <= 2 or abs(z) <= 2:
            continue
        o.set(x, 0, z, _rng.choice(["minecraft:short_grass"] * 5 + ["minecraft:fern", "minecraft:poppy",
                                                                    "minecraft:dandelion", "minecraft:cornflower"]))


def _plaza(o):
    piso = ["minecraft:stone_bricks"] * 4 + ["minecraft:cracked_stone_bricks", "minecraft:mossy_stone_bricks",
                                             "minecraft:polished_andesite", "minecraft:cobblestone"]
    for x in range(-8, 9):
        for z in range(-8, 9):
            d = (x * x + z * z) ** 0.5
            if d <= 7.4:
                o.set(x, -1, z, "minecraft:cobblestone" if d > 6.5 else _rng.choice(piso))
    # Caminos de 3 hacia los cuatro lados
    for t in range(8, R + 1):
        for w in (-1, 0, 1):
            for x, z in ((w, t), (w, -t), (t, w), (-t, w)):
                o.set(x, -1, z, "minecraft:coarse_dirt" if _rng.random() < 0.18 else "minecraft:dirt_path")
    # Fogata central con bancas de tronco
    o.set(0, -1, 0, "minecraft:cobblestone")
    o.set(0, 0, 0, "minecraft:campfire[lit=true]")
    for x, z, ax in ((0, -3, "x"), (0, 3, "x"), (-3, 0, "z"), (3, 0, "z")):
        for k in (-1, 0, 1):
            dx, dz = (k, 0) if ax == "x" else (0, k)
            o.set(x + dx, 0, z + dz, f"minecraft:stripped_spruce_log[axis={ax}]")
    # Faroles altos en el borde de la plaza
    for x, z in ((5, 5), (-5, 5), (5, -5), (-5, -5)):
        o.set(x, 0, z, "minecraft:stone_brick_wall[up=true]")
        o.fill(x, 1, z, x, 2, z, "minecraft:spruce_fence")
        o.set(x, 3, z, "minecraft:lantern[hanging=false]")


def _techo_a(o, x1, x2, z1, z2, y, lana, eje="z"):
    """Techo a dos aguas de lana sobre un rectángulo. eje = dirección de la cumbrera."""
    if eje == "z":
        a, b = x1, x2
        while a <= b:
            o.fill(a, y, z1, a, y, z2, lana)
            o.fill(b, y, z1, b, y, z2, lana)
            a, b, y = a + 1, b - 1, y + 1
    else:
        a, b = z1, z2
        while a <= b:
            o.fill(x1, y, a, x2, y, a, lana)
            o.fill(x1, y, b, x2, y, b, lana)
            a, b, y = a + 1, b - 1, y + 1


def _carpa_cartografo(o):
    cx, cz = 12, -12
    x1, x2, z1, z2 = cx - 4, cx + 4, cz - 4, cz + 4
    o.fill(x1, -1, z1, x2, -1, z2, "minecraft:spruce_planks")
    o.fill(x1 + 1, -1, z1 + 1, x2 - 1, -1, z2 - 1, "minecraft:dark_oak_planks")
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2), (cx, z1)):
        o.fill(x, 0, z, x, 2, z, "minecraft:spruce_log")
    # Lona: pared trasera (norte) cerrada, laterales a media altura, frente (sur) abierto
    o.fill(x1 + 1, 0, z1, x2 - 1, 2, z1, "minecraft:white_wool")
    o.fill(x1, 1, z1 + 1, x1, 2, z2 - 1, "minecraft:white_wool")
    o.fill(x2, 1, z1 + 1, x2, 2, z2 - 1, "minecraft:white_wool")
    _techo_a(o, x1, x2, z1 - 1, z2 + 1, 3, "minecraft:brown_wool", eje="z")
    # Interior: mesa de cartografía, atril, estantes con mapas
    o.fill(x1 + 1, 0, z1 + 1, x2 - 1, 0, z1 + 1, "minecraft:bookshelf")
    o.set(cx - 2, 1, z1 + 1, "minecraft:bookshelf")
    o.set(cx + 2, 1, z1 + 1, "minecraft:bookshelf")
    o.set(cx, 0, cz - 1, "minecraft:cartography_table")
    o.set(cx - 1, 0, cz - 1, "minecraft:lectern[facing=south]")
    o.set(cx + 1, 0, cz - 1, "minecraft:barrel[facing=up]")
    o.set(cx + 3, 0, cz + 2, "minecraft:chest[facing=west]")
    o.set(cx - 3, 0, cz + 2, "minecraft:loom")
    o.fill(cx - 1, 0, cz, cx + 1, 0, cz + 2, "minecraft:red_carpet")
    o.set(cx, 3, cz, "minecraft:lantern[hanging=true]")
    o.fill(cx, 4, cz, cx, 6, cz, "minecraft:iron_chain[axis=y]")
    # Letrero
    o.set(cx + 2, 0, z2 + 1, "minecraft:spruce_fence")
    o.set(cx + 2, 1, z2 + 1, 'minecraft:spruce_sign[rotation=0]{front_text:{messages:["","El Cartógrafo","Mapas e historia",""]}}')


def _forja_calderero(o):
    cx, cz = -12, -12
    x1, x2, z1, z2 = cx - 4, cx + 4, cz - 4, cz + 4
    o.fill(x1, -1, z1, x2, -1, z2, "minecraft:deepslate_tiles")
    o.fill(x1 + 1, -1, z1 + 1, x2 - 1, -1, z2 - 1, "minecraft:waxed_cut_copper")
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        o.fill(x, 0, z, x, 3, z, "minecraft:deepslate_brick_wall[up=true]")
    # Pared trasera de ladrillo y techo de cobre
    o.fill(x1 + 1, 0, z1, x2 - 1, 3, z1, "minecraft:bricks")
    o.fill(x1 - 1, 4, z1 - 1, x2 + 1, 4, z2 + 1, "minecraft:waxed_cut_copper_slab[type=bottom]")
    o.fill(x1, 4, z1, x2, 4, z2, "minecraft:waxed_cut_copper")
    # Chimenea
    o.fill(x1, 0, z1 - 1, x1 + 2, 8, z1 + 1, "minecraft:bricks")
    o.fill(x1 + 1, 1, z1, x1 + 1, 8, z1, "minecraft:air")
    o.set(x1 + 1, 0, z1, "minecraft:campfire[lit=true]")
    o.fill(x1 + 1, 0, z1 + 1, x1 + 1, 1, z1 + 1, "minecraft:air")
    # Puesto de trabajo
    o.set(cx - 1, 0, z1 + 1, "minecraft:blast_furnace[facing=south]")
    o.set(cx, 0, z1 + 1, "minecraft:blast_furnace[facing=south]")
    o.set(cx + 2, 0, z1 + 1, "minecraft:lava_cauldron")
    o.set(cx + 3, 0, z1 + 1, "minecraft:water_cauldron[level=3]")
    o.set(cx - 1, 0, cz, "minecraft:anvil[facing=east]")
    o.set(cx + 1, 0, cz, "minecraft:smithing_table")
    o.set(cx + 3, 0, cz + 1, "minecraft:grindstone[face=floor,facing=south]")
    o.set(cx - 3, 0, cz + 2, "minecraft:waxed_copper_block")
    o.set(cx - 3, 1, cz + 2, "minecraft:lightning_rod")
    o.set(cx + 3, 0, cz + 3, "minecraft:barrel[facing=up]")
    o.set(cx, 3, cz, "minecraft:lantern[hanging=true]")
    o.set(cx - 2, 0, z2 + 1, "minecraft:spruce_fence")
    o.set(cx - 2, 1, z2 + 1, 'minecraft:spruce_sign[rotation=0]{front_text:{messages:["","El Calderero","Forja de","Cobre Cargado"]}}')


def _carpa_dormir(o, cx, cz, lana):
    """Carpa de 5 de ancho (x) por 5 de fondo (z), abierta al sur, con 2 camas."""
    x1, x2, z1, z2 = cx - 2, cx + 2, cz - 2, cz + 2
    o.fill(x1, -1, z1, x2, -1, z2, "minecraft:spruce_planks")
    _techo_a(o, x1, x2, z1, z2, 0, lana, eje="z")
    o.fill(x1 + 1, 0, z1, x2 - 1, 0, z1, lana)            # trasera
    o.set(cx, 1, z1, lana)
    o.fill(x1 + 1, 0, z1 + 1, x2 - 1, 0, z2, "minecraft:air")
    o.fill(cx, 1, z1 + 1, cx, 1, z2, "minecraft:air")
    color = lana.split(":")[1].replace("_wool", "")
    for x in (cx - 1, cx + 1):
        o.set(x, 0, z1 + 2, f"minecraft:{color}_bed[facing=north,part=foot]")
        o.set(x, 0, z1 + 1, f"minecraft:{color}_bed[facing=north,part=head]")
    o.set(cx, 0, z1 + 1, "minecraft:lantern[hanging=false]")


def _dormitorios(o):
    lanas = ["minecraft:white_wool", "minecraft:light_gray_wool", "minecraft:brown_wool",
             "minecraft:green_wool", "minecraft:blue_wool", "minecraft:red_wool"]
    sitios = [(11, 4), (17, 4), (11, 12), (17, 12), (11, 19), (17, 19)]
    for (x, z), l in zip(sitios, lanas):
        _carpa_dormir(o, x, z, l)


def _almacen(o):
    cx, cz = -14, 10
    x1, x2, z1, z2 = cx - 5, cx + 5, cz - 4, cz + 4
    o.fill(x1, -1, z1, x2, -1, z2, "minecraft:cobblestone")
    o.fill(x1 + 1, -1, z1 + 1, x2 - 1, -1, z2 - 1, "minecraft:spruce_planks")
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        o.fill(x, 0, z, x, 3, z, "minecraft:stripped_spruce_log")
    o.fill(x1 + 1, 0, z1, x2 - 1, 3, z1, "minecraft:spruce_planks")       # pared norte
    o.fill(x1, 0, z1 + 1, x1, 3, z2 - 1, "minecraft:spruce_planks")       # pared oeste
    o.fill(x1 + 1, 0, z2, x2 - 1, 3, z2, "minecraft:spruce_planks")       # pared sur
    o.fill(x1 + 2, 1, z2, x1 + 3, 2, z2, "minecraft:glass_pane[east=true,west=true]")
    o.fill(x1 - 1, 4, z1 - 1, x2 + 1, 4, z2 + 1, "minecraft:dark_oak_slab[type=bottom]")
    o.fill(x1, 4, z1, x2, 4, z2, "minecraft:dark_oak_planks")
    # Cofres comunitarios (vacíos), barriles, mesas
    for x in range(x1 + 1, x1 + 7, 2):
        o.set(x, 0, z1 + 1, "minecraft:chest[facing=south]")
    for z in range(z1 + 2, z2):
        o.set(x1 + 1, 0, z, "minecraft:barrel[facing=east]")
    o.set(x2 - 1, 0, z1 + 1, "minecraft:crafting_table")
    o.set(x2 - 2, 0, z1 + 1, "minecraft:furnace[facing=south]")
    o.set(x2 - 3, 0, z1 + 1, "minecraft:smoker[facing=south]")
    o.set(x2 - 1, 0, z2 - 1, "minecraft:enchanting_table")
    o.set(cx, 3, cz, "minecraft:lantern[hanging=true]")
    o.set(x2 + 1, 0, cz - 2, "minecraft:spruce_fence")
    o.set(x2 + 1, 1, cz - 2, 'minecraft:spruce_sign[rotation=12]{front_text:{messages:["","Almacén","del grupo",""]}}')


# Letreros del arco (sin revelar el plan de la semana)
PLAN = [
    ("", "Bienvenidos", "a Topolandia", ""),
    ("", "Pásenla", "bien", ""),
    ("", "Hablen con el", "Cartógrafo", "cada día"),
    ("", "Su Diario", "les dirá", "qué hacer"),
    ("", "No bajen", "solos", ""),
    ("", "Cuiden el", "Campamento", ""),
    ("", "Suerte,", "aventureros", ""),
]


def _tablon(o):
    """Arco de entrada con tablón de anuncios, al sur de la plaza. El camino pasa por debajo."""
    z = 12
    for x in (-5, -2, 2, 5):
        o.fill(x, 0, z, x, 3, z, "minecraft:spruce_log")
    for xa, xb in ((-4, -3), (3, 4)):
        o.fill(xa, 0, z, xb, 0, z, "minecraft:stripped_spruce_log[axis=x]")
        o.fill(xa, 1, z, xb, 2, z, "minecraft:spruce_planks")
    o.fill(-5, 4, z, 5, 4, z, "minecraft:spruce_planks")
    o.fill(-6, 5, z, 6, 5, z, "minecraft:spruce_slab[type=bottom]")
    o.fill(-1, 0, z, 1, 3, z, "minecraft:air")
    o.set(0, 3, z + 1, 'minecraft:spruce_wall_sign[facing=south]{front_text:{messages:["","TOPOLANDIA","Semana 1",""]}}')
    o.set(0, 3, z - 1, 'minecraft:spruce_wall_sign[facing=north]{front_text:{messages:["","Campamento","de Topolandia",""]}}')
    huecos = ((-4, 2), (-3, 2), (3, 2), (4, 2), (-4, 1), (-3, 1), (3, 1))
    for (x, y), lineas in zip(huecos, PLAN):
        m = ",".join(f'"{t}"' for t in lineas)
        o.set(x, y, z + 1, f"minecraft:spruce_wall_sign[facing=south]{{front_text:{{messages:[{m}]}}}}")
    for x in (-3, 3):
        o.set(x, 3, z, "minecraft:lantern[hanging=true]")


def _cerca(o):
    """Cerca perimetral con portones en los caminos y faroles."""
    for t in range(-R, R + 1):
        for (x, z, eje) in ((t, -R, "x"), (t, R, "x"), (-R, t, "z"), (R, t, "z")):
            if abs(t) <= 1:
                gate = "minecraft:spruce_fence_gate[facing=north]" if eje == "x" else "minecraft:spruce_fence_gate[facing=east]"
                o.set(x, 0, z, gate)
                continue
            esquina = abs(x) == R and abs(z) == R
            if esquina:
                o.set(x, 0, z, "minecraft:spruce_log")
                o.set(x, 1, z, "minecraft:lantern[hanging=false]")
                continue
            if eje == "x":
                st = "minecraft:spruce_fence[east=true,west=true]"
            else:
                st = "minecraft:spruce_fence[north=true,south=true]"
            o.set(x, 0, z, st)
            if t % 8 == 0:
                o.set(x, 1, z, "minecraft:lantern[hanging=false]")


def _detalles(o):
    for x, z in ((6, 16), (-6, 17), (20, -2), (-20, -3), (3, -20), (-4, -21)):
        o.set(x, 0, z, "minecraft:hay_block")
    for x, z in ((7, 16), (-20, 2), (19, -20)):
        o.set(x, 0, z, "minecraft:barrel[facing=up]")
    for x, z in ((-3, 20), (4, 21), (21, 16), (-21, -16)):
        o.set(x, 0, z, "minecraft:composter")
    # Punto de reaparición marcado
    o.set(SPAWN[0], -1, SPAWN[2], "minecraft:chiseled_stone_bricks")


def construir():
    o = Obra()
    _terreno(o)
    pasos = [list(o.cmds)]
    o.cmds = []
    _plaza(o)
    _carpa_cartografo(o)
    _forja_calderero(o)
    _dormitorios(o)
    _almacen(o)
    _tablon(o)
    _cerca(o)
    _detalles(o)
    pasos.append(list(o.cmds))
    return pasos
