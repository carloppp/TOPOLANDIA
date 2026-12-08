"""Los tres focos de corrupción de la semana 2: miniarenas hundidas, orgánicas, construidas con escultor.Rejilla.

Cada foco es un claro hundido de ~40 bloques con una terraza alrededor, tres rampas de entrada y su pieza
central (raíces de mangle, pirámide de lodo, esqueleto gigante). El ancla del foco (topos_a_foco_<id>) queda
al centro, a nivel del suelo; el piso de la arena está en y=-6 relativo (bloque de piso en -7).
"""
import math

import escultor as E

PISO = -6                         # primer bloque de aire del piso de la arena
CAJA = (-28, -14, -28, 28, 24, 28)
RADIO_OLAS = 11                   # anillo donde aparecen los monstruos


def _nucleo_cmds(y):
    """Núcleo verde (vidrio verde y luz verdosa) de 5×5×5 con base en y."""
    return [f"fill ~-2 ~{y} ~-2 ~2 ~{y + 4} ~2 minecraft:green_stained_glass",
            f"fill ~-1 ~{y + 1} ~-1 ~1 ~{y + 3} ~1 minecraft:verdant_froglight"]


def _romper_cmds(y):
    return [f"fill ~-2 ~{y} ~-2 ~2 ~{y + 4} ~2 minecraft:air",
            f"particle minecraft:block{{block_state:\"minecraft:green_stained_glass\"}} ~ ~{y + 2} ~ 1.5 1.5 1.5 0 120 force",
            f"particle minecraft:explosion ~ ~{y + 2} ~ 1 1 1 0 4 force",
            "playsound minecraft:block.glass.break master @a[distance=..48] ~ ~ ~ 2 0.6",
            "playsound minecraft:entity.elder_guardian.curse master @a[distance=..48] ~ ~ ~ 1 1.4"]


def bola(r, cx, cy, cz, rad, bloque, prob=1.0, solo_vacio=False):
    """Esfera de `bloque`; con `prob` < 1 queda salpicada. `solo_vacio`: no pisa lo ya puesto."""
    n = int(rad) + 1
    for x in range(-n, n + 1):
        for y in range(-n, n + 1):
            for z in range(-n, n + 1):
                if x * x + y * y + z * z > rad * rad:
                    continue
                X, Y, Z = int(round(cx + x)), int(round(cy + y)), int(round(cz + z))
                if not r.dentro(X, Y, Z):
                    continue
                if prob < 1.0 and r.rng.random() > prob:
                    continue
                if solo_vacio and r.get(X, Y, Z) not in ("<sin tocar>", "minecraft:air"):
                    continue
                r.put(X, Y, Z, bloque)


def arco(r, a, b, alto, rad, bloque, pasos=None):
    """Arco (parábola) de `a` a `b` que sube `alto` bloques en el medio, de grosor `rad`."""
    (x1, y1, z1), (x2, y2, z2) = a, b
    n = pasos or int(math.dist(a, b) * 1.5) + 2
    out = []
    for i in range(n + 1):
        t = i / n
        p = (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + alto * math.sin(math.pi * t), z1 + (z2 - z1) * t)
        bola(r, *p, rad, bloque)
        out.append(p)
    return out


class Foco:
    def __init__(self, fid, nombre, dia, estilo, semilla, arbol):
        self.ID, self.NOMBRE, self.DIA, self.ESTILO, self.ARBOL = fid, nombre, dia, estilo, arbol
        self.CAJA = CAJA
        self.CENTRO = (0, PISO, 0)
        self.NUCLEO_Y = PISO            # base del núcleo (relativa al ancla)
        self._semilla = semilla
        self._pasos = None

    # La forma común: claro hundido con terraza y tres rampas
    def _arena(self, r):
        r.caverna(0, PISO + 3, 0, 22, 21, 6, estilo=self.ESTILO, amp=0.22, p=2.2)    # terraza
        r.caverna(0, PISO, 0, 17, 16, 10, estilo=self.ESTILO, amp=0.25, p=2.0)       # arena
        for ang in (20, 140, 260):
            a = math.radians(ang)
            fuera = (round(26 * math.cos(a)), 0, round(26 * math.sin(a)))
            dentro = (round(14 * math.cos(a)), PISO, round(14 * math.sin(a)))
            r.tubo([fuera, dentro], ancho=5, alto=6, estilo=self.ESTILO, amp=0.25)

    def esculpir(self, r):
        raise NotImplementedError

    def rejilla(self):
        r = E.Rejilla(*(self.CAJA[i] for i in (0, 3, 1, 4, 2, 5)), semilla=self._semilla,
                      etiqueta=f"topos_obra_foco_{self.ID}")
        self._arena(r)
        r.cascara(barreras_bajo=-999)
        self.esculpir(r)
        return r

    def pasos(self):
        if self._pasos is None:
            r = self.rejilla()
            self._pasos = r.pasos() + [self.nucleo()]
        return self._pasos

    def nucleo(self):
        return _nucleo_cmds(self.NUCLEO_Y)

    def romper(self):
        return _romper_cmds(self.NUCLEO_Y)

    def puntos_olas(self):
        """Seis puntos (dx, dy, dz) donde aparecen los monstruos."""
        return [(round(RADIO_OLAS * math.cos(math.radians(a))), PISO, round(RADIO_OLAS * math.sin(math.radians(a))))
                for a in range(30, 360, 60)]


class Raices(Foco):
    """Raíces de mangle enormes que se arquean sobre un núcleo verde, con musgo y raíces colgando."""
    def esculpir(self, r):
        for i in range(7):
            a = math.radians(i * 360 / 7 + 10)
            base = (16 * math.cos(a), PISO - 1, 16 * math.sin(a))
            tope = (1.5 * math.cos(a), PISO + 6, 1.5 * math.sin(a))
            pts = arco(r, base, tope, 9 + (i % 3) * 2, 1.4, "minecraft:mangrove_log")
            for (x, y, z) in pts[::3]:
                bola(r, x, y, z, 2.4, "minecraft:mangrove_roots", prob=0.35, solo_vacio=True)
            for (x, y, z) in pts[2::5]:                       # raíces colgando
                if y > PISO + 4:
                    for k in range(1, 3 + int(r.rng.integers(0, 3))):
                        if r.get(round(x), round(y) - k - 1, round(z)) == "minecraft:air":
                            r.put(round(x), round(y) - k - 1, round(z), "minecraft:hanging_roots" if k > 1 else "minecraft:mangrove_roots")
        bola(r, 0, PISO + 7, 0, 3.2, "minecraft:mangrove_roots", prob=0.7, solo_vacio=True)
        for _ in range(40):                                   # musgo en el piso
            x, z = (int(v) for v in r.rng.integers(-15, 16, 2))
            if x * x + z * z < 200 and r.get(x, PISO, z) == "minecraft:air" and r.get(x, PISO - 1, z) != "minecraft:air":
                r.put(x, PISO - 1, z, "minecraft:moss_block")
                r.put(x, PISO, z, "minecraft:moss_carpet")


class Lodo(Foco):
    """Pirámide escalonada de lodo y ladrillo de barro, con el núcleo en la cima; el piso es lodo que frena."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.NUCLEO_Y = PISO + 8

    def esculpir(self, r):
        lado = 8
        for k in range(4):
            y = PISO + 2 * k
            h = lado - 2 * k
            r.caja(-h, y, -h, h, y + 1, h, "minecraft:mud_bricks")
            for _ in range(h * 3):                            # parches de lodo empacado
                x, z = (int(v) for v in r.rng.integers(-h, h + 1, 2))
                r.put(x, y + int(r.rng.integers(0, 2)), z, "minecraft:packed_mud")
        for s in (-1, 1):                                     # escaleras en dos caras
            for k in range(8):
                r.put(s * (lado + 1 - k), PISO + k, 0, "minecraft:mud_brick_stairs[facing=" + ("west" if s > 0 else "east") + "]")
        # Piso de lodo en toda la arena (frena), fuera de la pirámide
        piso = r.OY + PISO - 1
        for x in range(-17, 18):
            for z in range(-17, 18):
                if lado + 1 < max(abs(x), abs(z)) and x * x + z * z <= 17 * 17:
                    if r.get(x, PISO, z) == "minecraft:air" and r.get(x, PISO - 1, z) not in ("minecraft:air", "<sin tocar>"):
                        r.W[x + r.OX, piso, z + r.OZ] = r.bid("minecraft:mud")


class Huesos(Foco):
    """Esqueleto gigante medio enterrado: columna, costillas abiertas y un cráneo con ojos verdes."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.NUCLEO_Y = PISO

    def esculpir(self, r):
        for x in range(-13, 10):                              # columna
            bola(r, x, PISO, 0, 1.3, "minecraft:bone_block")
        for x in (-11, -8, -5, 4, 7):                         # costillas (abiertas arriba, el núcleo queda a la vista)
            for s in (-1, 1):
                for i in range(22):
                    f = i / 21 * 1.25
                    r.put(x, round(PISO + 9 * math.sin(f)), round(s * 7.5 * math.cos(f)), "minecraft:bone_block")
                    r.put(x, round(PISO + 9 * math.sin(f)) + 1, round(s * 7.5 * math.cos(f)), "minecraft:bone_block")
        bola(r, 15, PISO + 3, 0, 5.0, "minecraft:bone_block")  # cráneo
        bola(r, 15, PISO + 3, 0, 3.6, "minecraft:air")
        for z in (-2, 2):                                     # cuencas con luz verde
            bola(r, 19, PISO + 4, z, 1.3, "minecraft:air")
            r.put(18, PISO + 4, z, "minecraft:verdant_froglight")
        r.caja(17, PISO, -2, 20, PISO + 1, 2, "minecraft:air")   # mandíbula abierta
        for _ in range(60):                                   # huesos sueltos y toba en el piso
            x, z = (int(v) for v in r.rng.integers(-16, 17, 2))
            if x * x + z * z < 240 and r.get(x, PISO, z) == "minecraft:air":
                r.put(x, PISO - 1, z, "minecraft:bone_block" if r.rng.random() < 0.5 else "minecraft:tuff")


FOCOS = {
    "raices": Raices("raices", "Foco de Raíces", 10, "barro", 101, "minecraft:mangrove"),
    "lodo": Lodo("lodo", "Foco de Lodo", 11, "barro", 202, "minecraft:mangrove"),
    "huesos": Huesos("huesos", "Foco de Huesos", 12, "hueso", 303, "minecraft:oak"),
}
