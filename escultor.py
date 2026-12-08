"""Motor de escultura en vóxeles para las obras de TOPOS (semana 2 en adelante).

Es el mismo motor de `minas.py` (rejilla numpy, ruido 3D, cavernas y túneles orgánicos, cáscara con
texturas por manchas y mallado a comandos fill/setblock), pero como clase: cada obra (focos, Templo)
tiene su propia rejilla y no toca a las Minas, que siguen con su motor propio.

Coordenadas relativas al origen (donde se para el admin; el suelo queda en y=-1). x = este, z = sur.
"""
import numpy as np

LIMITE = 32768

FRAGILES = ("stairs", "slab", "fence", "rail", "lantern", "chain", "ladder", "candle", "cobweb", "lever", "sign",
            "torch", "dripstone", "cluster", "vein", "skull", "pressure_plate", "iron_bars", "_wall", "bed", "campfire",
            "short_grass", "fern", "bush", "vine", "allium", "tall_grass", "chest", "barrel", "cauldron", "water",
            "lava", "glow_lichen", "seagrass", "kelp", "lily_pad", "roots", "propagule", "moss_carpet", "button",
            "sea_pickle", "coral", "door", "trapdoor", "banner", "pot", "bars")
PRIORIDAD = ("fence", "_wall", "log", "planks", "stairs", "slab", "iron_bars", "chain", "ladder", "rail",
             "lantern", "candle", "sign", "chest", "barrel", "water", "lava")


def _m(*n):
    return ["minecraft:" + b for b in n]


# Paletas por estilo: muro, piso, techo (manchas de ruido) y relleno detrás
ESTILOS = {
    "templo": dict(muro=_m("mossy_stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_cobblestone",
                           "mossy_stone_bricks", "chiseled_stone_bricks", "tuff_bricks"),
                   piso=_m("mossy_stone_bricks", "stone_bricks", "polished_andesite", "mossy_cobblestone", "packed_mud"),
                   techo=_m("mossy_stone_bricks", "stone_bricks", "cracked_stone_bricks", "moss_block"),
                   relleno="minecraft:stone"),
    "barro": dict(muro=_m("mud_bricks", "packed_mud", "mud_bricks", "mossy_cobblestone", "mud_bricks", "brown_terracotta"),
                  piso=_m("packed_mud", "mud", "mud_bricks", "coarse_dirt"),
                  techo=_m("mud_bricks", "packed_mud", "mangrove_roots"),
                  relleno="minecraft:packed_mud"),
    "prismarina": dict(muro=_m("dark_prismarine", "prismarine_bricks", "prismarine", "dark_prismarine", "mossy_stone_bricks"),
                       piso=_m("prismarine_bricks", "dark_prismarine", "mossy_stone_bricks", "sand"),
                       techo=_m("dark_prismarine", "prismarine_bricks", "prismarine"),
                       relleno="minecraft:stone"),
    "hueso": dict(muro=_m("bone_block", "tuff", "calcite", "bone_block", "smooth_basalt"),
                  piso=_m("tuff", "coarse_dirt", "bone_block", "gravel"),
                  techo=_m("tuff", "bone_block", "calcite"),
                  relleno="minecraft:tuff"),
}
ESTILO_ID = {n: i + 1 for i, n in enumerate(ESTILOS)}


def fragil(n):
    return any(s in n for s in FRAGILES)


def _c(v):
    return f"~{v}" if v != 0 else "~"


def _suave(t):
    return t * t * (3 - 2 * t)


class Rejilla:
    def __init__(self, x0, x1, y0, y1, z0, z1, semilla, etiqueta=None):
        """`etiqueta`: tag que llevan todas las anclas de esta obra (la obra las borra al reconstruir)."""
        self.etiqueta = etiqueta
        self.X0, self.X1, self.Y0, self.Y1, self.Z0, self.Z1 = x0, x1, y0, y1, z0, z1
        self.NX, self.NY, self.NZ = x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1
        self.OX, self.OY, self.OZ = -x0, -y0, -z0
        self.PAL = ["<sin tocar>"]
        self._pal_id = {}
        self.W = np.zeros((self.NX, self.NY, self.NZ), dtype=np.int16)
        self.AIRE_C = np.zeros(self.W.shape, dtype=bool)   # aire excavado (o agua si está en AGUA_C)
        self.AGUA_C = np.zeros(self.W.shape, dtype=bool)   # parte del excavado que va inundada
        self.EST = np.zeros(self.W.shape, dtype=np.int8)
        self.ENT = []
        self.rng = np.random.default_rng(semilla)
        self.AIRE = self.bid("minecraft:air")
        self.AGUA = self.bid("minecraft:water")
        self.BARRERA = self.bid("minecraft:barrier")
        self.N_FORMA = self.ruido(7)
        self.N_TEX = self.ruido(4)
        self.N_MANCHA = self.ruido(9, 1)

    # --- básicos ---------------------------------------------------------
    def bid(self, nombre):
        i = self._pal_id.get(nombre)
        if i is None:
            i = len(self.PAL)
            self.PAL.append(nombre)
            self._pal_id[nombre] = i
        return i

    def dentro(self, x, y, z):
        return self.X0 <= x <= self.X1 and self.Y0 <= y <= self.Y1 and self.Z0 <= z <= self.Z1

    def put(self, x, y, z, bloque):
        if self.dentro(x, y, z):
            self.W[x + self.OX, y + self.OY, z + self.OZ] = self.bid(bloque)

    def get(self, x, y, z):
        if not self.dentro(x, y, z):
            return "<fuera>"
        return self.PAL[self.W[x + self.OX, y + self.OY, z + self.OZ]]

    def es_aire(self, x, y, z):
        return self.dentro(x, y, z) and self.W[x + self.OX, y + self.OY, z + self.OZ] in (self.AIRE, self.AGUA)

    def caja(self, x1, y1, z1, x2, y2, z2, bloque):
        x1, x2 = sorted((x1, x2)); y1, y2 = sorted((y1, y2)); z1, z2 = sorted((z1, z2))
        x1, y1, z1 = max(x1, self.X0), max(y1, self.Y0), max(z1, self.Z0)
        x2, y2, z2 = min(x2, self.X1), min(y2, self.Y1), min(z2, self.Z1)
        if x1 > x2 or y1 > y2 or z1 > z2:
            return
        self.W[x1 + self.OX:x2 + self.OX + 1, y1 + self.OY:y2 + self.OY + 1, z1 + self.OZ:z2 + self.OZ + 1] = self.bid(bloque)

    def ent(self, x, y, z, cmd):
        self.ENT.append(f"execute positioned {_c(x)} {_c(y)} {_c(z)} run {cmd}")

    def ancla(self, x, y, z, *tags):
        base = ("topos_ancla_s2",) + ((self.etiqueta,) if self.etiqueta else ())
        t = ",".join(f'"{s}"' for s in base + tags)
        self.ent(x, y, z, f"summon minecraft:marker ~0.5 ~ ~0.5 {{Tags:[{t}]}}")

    # --- ruido ----------------------------------------------------------
    def ruido(self, escala, octavas=2):
        NX, NY, NZ = self.NX, self.NY, self.NZ
        total = np.zeros((NX, NY, NZ), dtype=np.float32)
        amp, norm, esc = 1.0, 0.0, float(escala)
        for _ in range(octavas):
            gx, gy, gz = int(NX / esc) + 3, int(NY / esc) + 3, int(NZ / esc) + 3
            lat = self.rng.uniform(-1, 1, (gx, gy, gz)).astype(np.float32)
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

    # --- excavación orgánica ----------------------------------------------
    def _sub(self, x1, y1, z1, x2, y2, z2):
        x1, y1, z1 = max(x1, self.X0), max(y1, self.Y0), max(z1, self.Z0)
        x2, y2, z2 = min(x2, self.X1), min(y2, self.Y1), min(z2, self.Z1)
        sl = (slice(x1 + self.OX, x2 + self.OX + 1), slice(y1 + self.OY, y2 + self.OY + 1),
              slice(z1 + self.OZ, z2 + self.OZ + 1))
        xs = np.arange(x1, x2 + 1)[:, None, None]
        ys = np.arange(y1, y2 + 1)[None, :, None]
        zs = np.arange(z1, z2 + 1)[None, None, :]
        return sl, xs, ys, zs

    def _excavar(self, sl, mask, estilo, agua_hasta=None, ys=None):
        self.AIRE_C[sl] |= mask
        e = self.EST[sl]
        e[mask] = ESTILO_ID[estilo]
        w = self.W[sl]
        w[mask] = self.AIRE
        if agua_hasta is not None:
            m2 = mask & (ys <= agua_hasta)
            self.AGUA_C[sl] |= m2
            w[m2] = self.AGUA

    def caverna(self, cx, yf, cz, rx, rz, alto, estilo="templo", amp=0.16, p=2.6, techo_amp=0.15, min_r=0.0,
                agua_hasta=None):
        """Sala de piso plano (yf = nivel del piso): superelipsoide deformada con ruido."""
        m = 1 + amp
        sl, xs, ys, zs = self._sub(int(cx - rx * m) - 1, yf, int(cz - rz * m) - 1,
                                   int(cx + rx * m) + 1, yf + int(alto * (1 + techo_amp)) + 1, int(cz + rz * m) + 1)
        n = self.N_FORMA[sl]
        rh = ((np.abs(xs - cx) / rx) ** p + (np.abs(zs - cz) / rz) ** p) ** (1 / p)
        lim = np.maximum(1 + amp * n, min_r)
        h = (ys - yf).astype(np.float32)
        techo = alto * (1 + techo_amp * n) * np.clip(1 - (rh / lim) ** 5, 0, 1) ** 0.3
        mask = (rh <= lim) & (h >= 0) & (h <= techo)
        self._excavar(sl, mask, estilo, agua_hasta, ys)

    def tubo(self, camino, ancho=7.0, alto=7.0, estilo="templo", amp=0.2, agua_hasta=None):
        """Túnel por puntos de piso (x, y, z) unidos en línea, sección de arco irregular. `ancho` es el diámetro en el piso."""
        if len(camino) > 1:
            camino = self.curva(camino)
        radio = ancho / 2.0
        hc = alto * 0.40
        rh = alto - hc
        for (px, py, pz) in camino:
            r = int(radio * (1 + amp)) + 2
            sl, xs, ys, zs = self._sub(px - r, py, pz - r, px + r, py + int(alto * 1.3) + 1, pz + r)
            n = self.N_FORMA[sl]
            d = np.sqrt((xs - px) ** 2 + (zs - pz) ** 2)
            rw = radio * (1 + amp * np.abs(n)) + 0.5      # el ruido solo ensancha: nunca queda más angosto
            rv = rh * (1 + amp * 0.8 * n)
            mask = ((d / rw) ** 2 + ((ys - py - hc) / rv) ** 2 <= 1) & (ys >= py)
            mask |= (d <= rw) & (ys >= py) & (ys <= py + hc)   # paredes rectas hasta media altura: piso ancho
            self._excavar(sl, mask, estilo, agua_hasta, ys)

    @staticmethod
    def recta(a, b):
        """Camino de puntos (cada bloque) entre dos puntos (x, y, z), con la y interpolada."""
        (x1, y1, z1), (x2, y2, z2) = a, b
        n = max(abs(x2 - x1), abs(z2 - z1), abs(y2 - y1), 1)
        return [(round(x1 + (x2 - x1) * i / n), round(y1 + (y2 - y1) * i / n), round(z1 + (z2 - z1) * i / n))
                for i in range(n + 1)]

    def curva(self, puntos):
        out = []
        for a, b in zip(puntos, puntos[1:]):
            out += self.recta(a, b)
        return out

    # --- cáscara: textura de paredes, relleno y barreras --------------------
    def _dil(self, m):
        d = m.copy()
        for ax in range(3):
            d |= np.roll(m, 1, axis=ax) | np.roll(m, -1, axis=ax)
        return d

    def _dil_est(self, e):
        d = e.copy()
        for ax in range(3):
            for s in (1, -1):
                r = np.roll(e, s, axis=ax)
                d = np.where(d == 0, r, d)
        return d

    def cascara(self, barreras_bajo=-3, sobre_suelo=False):
        """Pone textura a lo que rodea lo excavado. Bajo `barreras_bajo` agrega una capa de barreras
        para que no se pueda picar hacia afuera. `sobre_suelo`: texturiza también lo que está arriba del suelo."""
        aire = self.AIRE_C
        ys = (np.arange(self.NY) - self.OY)[None, :, None]
        c1 = self._dil(aire) & ~aire
        c2 = self._dil(aire | c1) & ~(aire | c1)
        c3 = self._dil(aire | c1 | c2) & ~(aire | c1 | c2)
        if not sobre_suelo:
            c1 &= ys <= -1
            c2 &= ys <= -1
        c3 &= ys <= barreras_bajo
        e1 = self._dil_est(self.EST)
        e2 = self._dil_est(e1)
        self.W[aire] = self.AIRE
        self.W[self.AGUA_C] = self.AGUA
        self.W[c3] = self.BARRERA
        for nombre, sid in ESTILO_ID.items():
            pal = ESTILOS[nombre]
            self.W[c2 & (e2 == sid)] = self.bid(pal["relleno"])
            es = e1 == sid
            piso = c1 & np.roll(aire, -1, axis=1)
            techo = c1 & np.roll(aire, 1, axis=1)
            muro = c1 & ~piso & ~techo
            azar = self.rng.random(self.W.shape) < 0.06
            for parte, lista in ((muro, pal["muro"]), (piso, pal["piso"]), (techo, pal["techo"])):
                m = parte & es
                if not m.any():
                    continue
                ids = np.array([self.bid(b) for b in lista], dtype=np.int16)
                q = np.clip(((self.N_TEX + 0.55) / 1.1 * len(lista)).astype(int), 0, len(lista) - 1)
                q2 = self.rng.integers(0, len(lista), self.W.shape)
                sel = np.where(azar, q2, q)
                self.W[m] = ids[sel[m]]
            if nombre in ("templo", "prismarina"):
                self.W[muro & es & (self.N_MANCHA > 0.45)] = self.bid("minecraft:moss_block")

    # --- a comandos ---------------------------------------------------------
    def _mallado(self, mask):
        NX, NY, NZ = self.NX, self.NY, self.NZ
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

    def _cmd(self, caja, bloque):
        i, j, k, i2, j2, k2 = caja
        x, y, z = i - self.OX, j - self.OY, k - self.OZ
        x2, y2, z2 = i2 - self.OX, j2 - self.OY, k2 - self.OZ
        if (x, y, z) == (x2, y2, z2):
            return (1, f"setblock {_c(x)} {_c(y)} {_c(z)} {bloque}")
        vol = (x2 - x + 1) * (y2 - y + 1) * (z2 - z + 1)
        return (vol, f"fill {_c(x)} {_c(y)} {_c(z)} {_c(x2)} {_c(y2)} {_c(z2)} {bloque}")

    @staticmethod
    def _prio(n):
        for i, s in enumerate(PRIORIDAD):
            if s in n:
                return i
        return len(PRIORIDAD) - 3

    def comandos(self):
        barrera, solidos, aire, agua, fragiles = [], [], [], [], []
        for i in np.unique(self.W):
            if i == 0:
                continue
            n = self.PAL[i]
            if i == self.BARRERA:
                barrera += [self._cmd(c, n) for c in self._mallado(self.W == i)]
            elif i == self.AIRE:
                aire += [self._cmd(c, n) for c in self._mallado(self.W == i)]
            elif i == self.AGUA:        # en cajas, después de muros y aire (ya hay dónde contenerla)
                agua += [self._cmd(c, n) for c in self._mallado(self.W == i)]
            elif fragil(n):
                for (a, b, c) in np.argwhere(self.W == i):
                    orden = -b if ("vine" in n or "chain" in n or "roots" in n) else b
                    fragiles.append((self._prio(n), orden,
                                     (1, f"setblock {_c(a - self.OX)} {_c(b - self.OY)} {_c(c - self.OZ)} {n}")))
            else:
                solidos += [self._cmd(c, n) for c in self._mallado(self.W == i)]
        fragiles.sort(key=lambda t: (t[0], t[1]))
        return barrera, solidos, aire, agua, [f[2] for f in fragiles], [(1, e) for e in self.ENT]

    def pasos(self, max_bloques=120000, max_cmds=600):
        out = []
        for g in self.comandos():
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
