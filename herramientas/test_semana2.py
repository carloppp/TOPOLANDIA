"""Pruebas de la semana 2 (sin pytest): python herramientas/test_semana2.py [filtro]

Importa el generador (que arma G.PACKS al importarse) y revisa el contenido generado.
"""
import contextlib
import io
import os
import sys
import traceback

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
with contextlib.redirect_stdout(io.StringIO()):
    import generar_datapacks as G  # noqa: E402


def archivo(pack, ruta):
    assert pack in G.PACKS, f"no existe el pack {pack}"
    assert ruta in G.PACKS[pack], f"no existe {pack}/{ruta}"
    return G.PACKS[pack][ruta]


def fun(pack, nombre):
    return archivo(pack, f"data/topos/function/{nombre}.mcfunction")


# --- Task 1 -----------------------------------------------------------------
def test_pack_semana2_existe():
    assert '"min_format": 121' in archivo("topos_semana2", "pack.mcmeta")
    assert "topos:semana2/segundo" in archivo("topos_semana2", "data/topos/tags/function/segundo.json")
    assert "topos:semana2/load" in archivo("topos_semana2", "data/minecraft/tags/function/load.json")
    assert "topos:semana2/diagnostico" in archivo("topos_semana2", "data/topos/tags/function/diagnostico.json")
    assert "topos:semana2/al_cambiar_dia" in archivo("topos_semana2", "data/topos/tags/function/dia.json")
    assert "function #topos:dia" in fun("topos_core", "admin/dia/3")


# --- Task 2 -----------------------------------------------------------------
def test_dias_8_a_14_existen():
    for d in range(8, 15):
        t = fun("topos_core", f"admin/dia/{d}")
        assert f"scoreboard players set #dia topos {d}" in t


def test_dia_8_aplica_semana2_y_7_la_quita():
    assert "function topos:admin/semana/aplicar2" in fun("topos_core", "admin/dia/8")
    t7 = fun("topos_core", "admin/dia/7")
    assert "function topos:admin/semana/aplicar1" in t7
    a1 = fun("topos_core", "admin/semana/aplicar1")
    assert "difficulty normal" in a1 and "keep_inventory true" in a1
    assert 'datapack disable "file/topos_semana2.zip"' in a1
    a2 = fun("topos_core", "admin/semana/aplicar2")
    assert "difficulty hard" in a2 and "keep_inventory false" in a2
    assert a2.strip().endswith('datapack enable "file/topos_semana2.zip"')  # el enable recarga: va último


def test_diario_hasta_dia_14():
    t = fun("topos_core", "npc/cartografo/dar_libro")
    for d in range(1, 15):
        assert f"matches {d} run return run function topos:npc/cartografo/libro/{d}" in t
    # el día manda; el Capataz solo cambia el libro del día 7 (ruling de la Task 2)
    assert all("matches 7" in l for l in t.splitlines() if "capataz_vencido" in l)
    for d in range(8, 15):
        assert f'Diario · Día {d}' in fun("topos_core", f"npc/cartografo/libro/{d}")


# --- Task 3 -----------------------------------------------------------------
def test_modificadores_s2():
    t = fun("topos_semana2", "semana2/modificar")
    assert 'max_health modifier add topos:s2_vida 0.25 add_multiplied_base' in t
    assert 'attack_damage modifier add topos:s2_dano 0.15 add_multiplied_base' in t
    assert "tag @s add topos_s2" in t
    seg = fun("topos_semana2", "semana2/segundo")
    assert "@e[type=#topos:hostiles_s2,tag=!topos_s2" in seg


def test_perlas():
    # Spec (cambio de Carlo, 8 dic): las Perlas solo salen de la Marea viva; nada de guardianes,
    # monumentos ni ahogados élite.
    assert "perla_abisal" in G.ITEMS
    for pack, files in G.PACKS.items():
        assert "data/minecraft/loot_table/entities/guardian.json" not in files, pack
        assert not any("ahogado_elite" in p or "monumento" in p for p in files), pack
    assert "monumento" not in fun("topos_core", "npc/cartografo/libro/9")
    assert "Marea viva" in fun("topos_core", "npc/cartografo/libro/9")


# --- Task 4 -----------------------------------------------------------------
def test_set_marea():
    s = G.SETS["marea"]
    assert sum(s["armadura"]) == 24 and sum(s["dureza"]) == 18
    assert s["precio"] == [4, 7, 5, 4]  # Núcleos de Mar: 20 = 100 Perlas por set (spec: Marea viva)
    b = fun("topos_core", "armaduras/bonus")
    for e in ("water_breathing", "dolphins_grace"):
        assert f"effect give @a[tag=topos_set_marea] minecraft:{e}" in b
    assert "modifier add topos:set_marea 8 add_value" in b


def test_rayo_cualquier_set():
    t = fun("topos_semana1", "semana1/rayo")
    assert 'topos_set:"cobre"' in t and 'topos_set:"marea"' in t


def test_pescadora_por_dia():
    assert "npc/pescadora/al_muelle" in fun("topos_core", "admin/dia/8")
    assert "kill @e[tag=topos_pescadora]" in fun("topos_core", "admin/dia/7")
    assert "function topos:admin/habilitar_marea" in fun("topos_core", "admin/dia/11")
    assert "deshabilitar_marea" in fun("topos_core", "admin/dia/10")
    assert "cod" not in fun("topos_core", "npc/pescadora/aparecer_basico")  # sin pescado: rompe el espejo


def test_pescadora_da_nucleos_de_mar():
    base, comps = G.ITEMS["nucleo_mar"]
    assert comps["minecraft:item_model"] == '"minecraft:prismarine_shard"'
    assert base not in ("minecraft:prismarine_shard",)  # no se fabrica ni se coloca: base de game master
    b = fun("topos_core", "npc/pescadora/aparecer_basico")
    assert 'topos:"nucleo_mar"' in b and 'topos:"nucleo"' not in b
    assert b.count('topos:"perla_abisal"') == 1 and "count:5" in b
    c = fun("topos_core", "npc/pescadora/aparecer_completo")
    assert c.count('topos:"nucleo_mar"') == 1 + 6  # el cambio de Perlas + 4 piezas + espada + pico
    assert 'topos_herramienta:"marea_espada"' in c and 'topos_herramienta:"marea_pico"' in c
    assert 'topos_herramienta:"cobre_espada"' in c and 'topos_herramienta:"cobre_pico"' in c


def test_herramientas_de_marea():
    for k in ("espada", "pico"):
        base, comps = G.ITEMS[f"marea_{k}"]
        assert "prismarine_crystals" in comps["minecraft:repairable"]
        assert comps["minecraft:max_damage"] == "3000"
    assert "submerged_mining_speed" in G.ITEMS["marea_pico"][1]["minecraft:attribute_modifiers"]
    assert "attack_damage" in G.ITEMS["marea_espada"][1]["minecraft:attribute_modifiers"]
    assert "marea_espada" in fun("topos_core", "admin/dar/set_marea")


def test_lore_corto_en_armaduras_y_herramientas():
    import re
    for prefijo in ("cobre", "marea"):
        for pieza, *_ in G.PIEZAS:
            lore_item = G.ITEMS[f"{prefijo}_{pieza}"][1]["minecraft:lore"]
            textos = re.findall(r'text:"([^"]*)"', lore_item)
            assert len(textos) == 1 and len(textos[0]) <= 38
        for herramienta in ("espada", "pico"):
            lore_item = G.ITEMS[f"{prefijo}_{herramienta}"][1]["minecraft:lore"]
            textos = re.findall(r'text:"([^"]*)"', lore_item)
            assert len(textos) == 1 and len(textos[0]) <= 28


def test_pescadora_en_el_estanque_del_campamento():
    import campamento as CAMP
    x, y, z = CAMP.MUELLE
    assert "topos_a_pescadora" not in fun("topos_core", "admin/dia/8")
    m = fun("topos_core", "npc/pescadora/al_muelle")
    assert f"positioned ~{x + 0.5} ~{y} ~{z + 0.5}" in m and "topos_camp_origen" in m
    assert "npc/pescadora/aparecer" in m
    assert "data/topos/function/admin/ancla/pescadora.mcfunction" not in G.PACKS["topos_core"]
    f = fun("topos_core", "campamento/construir/fin")
    assert "matches 8.. run function topos:npc/pescadora/al_muelle" in f
    # el muelle: tablones bajo sus pies dentro del estanque
    ex, ez, er = CAMP.ESTANQUE
    assert z == ez and ex - er - 2 <= x <= ex


# --- Task 5 -----------------------------------------------------------------
def test_senales2_por_dia():
    t = fun("topos_semana2", "senales2/segundo")
    orden = ["matches 8..", "agua_podrida", "matches 9..", "niebla", "matches 11..", "creeper",
             "matches 12..", "jala", "matches 13..", "charcos_reloj"]
    pos = [t.index(x) for x in orden]
    assert pos == sorted(pos)
    assert "topos:senales2/segundo" in fun("topos_semana2", "semana2/segundo")


def test_senales2_lejos_de_las_obras():
    for nombre in ("agua_podrida_jugador", "niebla_jugador", "jala", "charco_jugador"):
        t = fun("topos_semana2", f"senales2/{nombre}")
        assert "topos_camp_origen" in t and "topos_minas_origen" in t, nombre


def test_senales2_admin_ver():
    t = fun("topos_semana1", "admin/senales/ver")
    assert "Noche de Marea" in t and "Creepers cargados" in t


# --- Task 6 -----------------------------------------------------------------
def test_noche_de_marea():
    r = fun("topos_semana2", "marea_noche/revisar")
    assert "#dia topos matches 10" in r and "#dia topos matches 12" in r
    assert "#hora ls matches 12200..12900" in r
    e = fun("topos_semana2", "marea_noche/empezar")
    assert "gamerule minecraft:players_sleeping_percentage 101" in e
    j = fun("topos_semana2", "marea_noche/tick_jugador")
    assert "#mn_total topos matches 30.." in j  # tope total
    assert "topos_camp_origen" in j and "topos_minas_origen" in j
    assert "players_sleeping_percentage 30" in fun("topos_semana2", "marea_noche/terminar")
    assert "#mn_hecha topos 0" in fun("topos_semana2", "semana2/al_cambiar_dia")


# --- Task 6b: Marea viva ------------------------------------------------------
def test_marea_viva():
    r = fun("topos_semana2", "marea_viva/revisar")
    assert "unless score #dia topos matches 9.." in r.splitlines()[0]
    a = fun("topos_semana2", "marea_viva/abrir")
    assert "topos_a_remolino" not in a          # spec: sin anclas
    h = fun("topos_semana2", "marea_viva/abrir_aqui")
    assert "tellraw @a" in h and "Marea viva" in h
    c = fun("topos_semana2", "marea_viva/almeja/abrir")
    assert "scoreboard players add #perlas_total topos" in c
    g = fun("topos_semana2", "marea_viva/gigante/clic")
    assert "topos_mv_g1" in g and "topos_mv_g2" in g  # dos jugadores en menos de 1 s
    e = fun("topos_semana2", "marea_viva/espejo")
    assert "topos_perlas" in e and "#perlas_total" in e
    assert "kill @e[tag=topos_mv_almeja]" in fun("topos_semana2", "marea_viva/cerrar")
    assert "admin/ancla/remolino" not in "".join(G.PACKS["topos_core"])


def test_marea_viva_doble_en_noche_de_marea():
    c = fun("topos_semana2", "marea_viva/almeja/abrir")
    assert "if score #mn_activa topos matches 1 run scoreboard players add #perlas_total topos" in c


def test_marea_viva_doble_de_almejas_y_perlas():
    poner = fun("topos_semana2", "marea_viva/poner_todo")
    assert poner.count("marea_viva/almeja/probar") >= 8   # 6 chicas + 2 gigantes con alternativas
    chica = fun("topos_semana2", "marea_viva/almeja/abrir")
    gigante = fun("topos_semana2", "marea_viva/gigante/abrir")
    assert "#perlas_total topos 2" in chica
    assert "#perlas_total topos 4" in gigante


def test_marea_viva_almeja_pide_cuatro_clics_bajo_el_agua():
    clic = fun("topos_semana2", "marea_viva/almeja/clic")
    assert "unless block ~ ~1.6 ~ minecraft:water" in clic and "topos_mv_quien" in clic
    assert "topos_mv_clic" in clic and "matches ..3" in clic
    assert "random value 1..100" in clic and "matches ..35" in clic
    assert "marea_viva/almeja/abrir" in clic


def test_marea_viva_almeja_se_cierra_y_barra_termina():
    tick = fun("topos_semana2", "marea_viva/tick")
    cerrar = fun("topos_semana2", "marea_viva/almeja/cerrar_sola")
    assert "distance=..6" in tick and "topos_mv_sola" in tick
    assert "topos_mv_sola=100.." in tick and "marea_viva/almeja/cerrar_sola" in tick
    assert "scoreboard players set @s topos_mv_clic 0" in cerrar
    abrir = fun("topos_semana2", "marea_viva/almeja/abrir")
    assert "scoreboard players add #mv_abiertas topos 1" in abrir
    calma = fun("topos_semana2", "marea_viva/comprobar_fin")
    assert "#mv_abiertas topos = #mv_puestas topos" in calma
    assert "bossbar set topos:mareaviva visible false" in calma
    assert "abrieron todas las almejas" in calma


def test_marea_viva_se_apaga_antes_del_9():
    assert "unless score #dia topos matches 9.. if score #mv_activa topos matches 1 run function topos:marea_viva/cerrar" in \
        fun("topos_semana2", "semana2/al_cambiar_dia")


def test_escultor_tubo_ancho():
    import escultor as E
    r = E.Rejilla(-20, 20, -10, 10, -20, 20, semilla=1)
    r.tubo([(-15, 0, 0), (15, 0, 0)], ancho=7, alto=7, estilo="templo")
    aire = r.W[r.OX, r.OY + 1, :] == r.AIRE
    assert aire.sum() >= 7


def test_escultor_cascara_y_pasos():
    import escultor as E
    r = E.Rejilla(-20, 20, -15, 5, -20, 20, semilla=2)
    r.caverna(0, -10, 0, 8, 8, 6, estilo="prismarina")
    r.cascara()
    pasos = r.pasos()
    assert pasos and all(len(p) <= 600 for p in pasos)
    todo = "\n".join(c for p in pasos for c in p)
    assert "minecraft:barrier" in todo and "minecraft:air" in todo and "prismarine" in todo


def test_obra_generica():
    import re
    t = fun("topos_semana2", "admin/construir/templo")
    assert "forceload add" in t
    fl = re.search(r"forceload add (.*)", t).group(1).split()
    assert len(fl) == 4, fl          # columnas: x1 z1 x2 z2
    assert "schedule function topos:templo/construir/" in fun("topos_semana2", "templo/construir/medir")


def test_templo_exterior():
    import templo as T
    T.construir()
    assert not hasattr(T, "MAREA")
    x1, y1, z1, x2, y2, z2 = T.ATRIO
    assert x2 - x1 >= 40 and z2 - z1 >= 40 and y2 - y1 >= 20     # cisterna ~45x45, techo 22
    d = fun("topos_semana2", "semana2/al_cambiar_dia")
    assert "if score #dia topos matches 14.. run function topos:templo/reja/abrir" in d
    assert "unless score #dia topos matches 14.. run function topos:templo/reja/cerrar" in d


def test_templo_dos_alas_y_cripta():
    import templo as T
    assert set(T.ALAS) == {"hundida", "seca"}
    ah = T.ALAS["hundida"]
    aseca = T.ALAS["seca"]
    assert ah[0] < 0 < aseca[0]                    # rutas paralelas a ambos lados
    assert ah[3] >= 24 and aseca[3] >= 24          # salas grandes, no cajas pequeñas
    assert T.CRIPTA[2] > ah[1] and T.CRIPTA[2] > aseca[1]  # ambas avanzan hacia la misma Cripta
    r = T.rejilla()
    for x, y, z in (T.GALERIA[:3], ah[:3], aseca[:3], T.CRIPTA[:3]):
        assert r.es_aire(x, y + 1, z), (x, y, z)
    assert any("topos_a_llave_hundida" in e for e in r.ENT)
    assert any("topos_a_llave_seca" in e for e in r.ENT)
    assert any("topos_a_guardian_mohoso" in e for e in r.ENT)


def test_templo_llaves_y_guardian_mohoso():
    carga = fun("topos_semana2", "semana2/load")
    for score in ("#llave_hundida", "#llave_seca", "#guardian_mohoso"):
        assert score in carga
    tick = fun("topos_semana2", "semana2/segundo")
    assert "templo/llaves/tick" in tick and "templo/guardian/revisar" in tick
    abrir = fun("topos_semana2", "templo/cripta/abrir")
    assert "#llave_hundida topos matches 1" in abrir
    assert "#llave_seca topos matches 1" in abrir
    assert "minecraft:air replace minecraft:barrier" in abrir
    invocar = fun("topos_semana2", "templo/guardian/invocar")
    assert "El Guardián Mohoso" in invocar and "max_health" in invocar
    completar = fun("topos_semana2", "templo/guardian/completar")
    assert "#guardian_mohoso topos 2" in completar
    assert "minecraft:air replace minecraft:barrier" in completar


def test_templo_niveles_profundos_y_camara():
    import templo as T
    assert list(T.NIVELES_PROFUNDOS) == ["raices", "lodo", "huesos", "camara"]
    pisos = [T.NIVELES_PROFUNDOS[n][1] for n in T.NIVELES_PROFUNDOS]
    assert pisos == sorted(pisos, reverse=True) and len(set(pisos)) == 4
    for nombre, (x, y, z, rx, rz, alto) in T.NIVELES_PROFUNDOS.items():
        assert rx >= 27 and rz >= 22 and alto >= 24, nombre
        assert T.CAJA[0] <= x - rx and x + rx <= T.CAJA[3]
        assert T.CAJA[1] <= y and y + alto <= T.CAJA[4]
        assert T.CAJA[2] <= z - rz and z + rz <= T.CAJA[5]
    r = T.rejilla()
    for nombre, (x, y, z, *_resto) in T.NIVELES_PROFUNDOS.items():
        assert any(r.es_aire(x + dx, y + 1, z + dz) for dx in range(-20, 21) for dz in range(-20, 21)), nombre
        assert any(f"topos_a_nivel_{nombre}" in e for e in r.ENT), nombre


def test_templo_cofres_progresivos_con_perlas():
    import templo as T
    pasos = "\n".join(c for paso in T.pasos() for c in paso)
    for nivel in range(1, 5):
        assert pasos.count(f'LootTable:"topos:templo/t{nivel}"') >= 4
        tabla = archivo("topos_semana2", f"data/topos/loot_table/templo/t{nivel}.json")
        if nivel >= 2:
            assert "perla_abisal" in tabla
    assert 'minecraft:netherite_scrap' in archivo("topos_semana2", "data/topos/loot_table/templo/t4.json")


def test_templo_sin_fugas():
    import subprocess
    r = subprocess.run([sys.executable, "herramientas/validar_templo.py"], capture_output=True, text=True)
    assert "fugas bajo tierra: 0" in r.stdout, r.stdout + r.stderr
    assert "Atrio alcanzable: si  reja alcanzable: si" in r.stdout, r.stdout
    for zona in ("Galeria", "Ala Hundida", "Ala Seca", "Cripta"):
        assert f"{zona} alcanzable: si" in r.stdout, r.stdout
    for zona in ("raices", "lodo", "huesos", "camara"):
        assert f"Nivel {zona} alcanzable: si" in r.stdout, r.stdout
    for zona in ("guardian", "raices", "lodo", "huesos"):
        assert f"Reaparicion {zona} alcanzable: si" in r.stdout, r.stdout
    for zona in ("raices", "lodo", "huesos"):
        assert f"Sello {zona} cierra: si" in r.stdout, r.stdout


def test_templo_reintenta_si_no_esta_cargado():
    assert "unless loaded" in fun("topos_semana2", "templo/reja/abrir")
    seg = fun("topos_semana2", "semana2/segundo")
    assert "if score #dia topos matches 14.. unless score #reja_ap topos matches 1 run function topos:templo/reja/abrir" in seg
    fin = fun("topos_semana2", "templo/construir/fin")
    assert "tag @e[type=minecraft:marker,tag=topos_templo_origen,limit=1] add topos_a_templo" in fin
    assert "store result score #templo_x topos" in fin and "forceload add ~ ~" in fin


def test_escultor_agua_en_rellenos():
    import escultor as E
    r = E.Rejilla(-10, 10, -15, 0, -10, 10, semilla=3)
    r.caverna(0, -12, 0, 6, 6, 8, estilo="templo", agua_hasta=-8)
    r.cascara()
    todo = [c for p in r.pasos() for c in p]
    assert any(c.startswith("fill") and c.endswith("minecraft:water") for c in todo)
    assert sum(1 for c in todo if c.startswith("setblock") and c.endswith("minecraft:water")) < 40


def test_casino_perlas():
    assert "perla_abisal" in fun("topos_core", "casino/premio/perlas")
    assert any("#dia topos matches 9.." in l and "casino/premio/perlas" in l
               for p, t in G.PACKS["topos_core"].items() if "casino" in p for l in t.splitlines())
    d = fun("topos_semana2", "semana2/al_cambiar_dia")
    assert "kill @e[tag=topos_rotulo_marea]" in d and "function topos:casino/rotulo_marea" in d


def test_marea_viva_busca_agua_honda_cerca_de_un_jugador():
    j = fun("topos_semana2", "marea_viva/buscar/jugador")
    assert "in minecraft:overworld" in j and "gamemode=!spectator" in j and "sort=random" in j
    assert "El mar está quieto esta noche" in j            # sin más jugadores: aviso, sin bucle
    p = fun("topos_semana2", "marea_viva/buscar/paso")
    assert "#mv_int topos matches 12.." in p               # tope de intentos por jugador
    en = fun("topos_semana2", "marea_viva/buscar/en")
    assert "unless loaded ~ ~ ~" in en and "positioned over ocean_floor" in en
    assert "if block ~ ~6 ~ minecraft:water" in en
    assert "topos_camp_origen,distance=..70" in en and "topos_minas_origen,distance=..120" in en
    assert "marea_viva/buscar/paso" in fun("topos_semana2", "marea_viva/revisar")


# --- Revisión final ---------------------------------------------------------
def test_revision_perla_no_colocable():
    assert "structure_void" not in "".join(G.PACKS["topos_core"].values())
    assert "structure_void" not in "".join(G.PACKS["topos_semana2"].values())


def test_revision_almejas_viejas_no_pagan():
    t = fun("topos_semana2", "marea_viva/tick")
    assert "unless score @s topos_mv_id = #mv_id topos" in t.splitlines()[1]
    assert "scoreboard players add #mv_id topos 1" in fun("topos_semana2", "marea_viva/abrir_aqui")


def test_revision_pocion_del_botin():
    import json
    t = json.loads(G.PACKS["topos_semana2"]["data/topos/loot_table/templo/t1.json"])
    pociones = [e for p in t["pools"] for e in p["entries"] if e.get("name") == "minecraft:potion"]
    assert pociones and all(e.get("modifier", {}).get("type") == "minecraft:set_potion" for e in pociones)


def test_predicados_formato_26():
    import json
    for pack, files in G.PACKS.items():
        for ruta, t in files.items():
            if "/predicate/" in ruta:
                d = json.loads(t)
                assert "type" in d and "condition" not in d, (pack, ruta)


def test_cofre_del_cartografo_se_repone():
    t = fun("topos_core", "buzon/segundo")
    assert ("unless entity @e[type=minecraft:interaction,tag=topos_buzon] "
            "at @e[type=minecraft:marker,tag=topos_a_buzon,limit=1] run function topos:buzon/aparecer") in t


def test_sin_focos_ni_marea_por_tercios():
    # Spec de la dungeon (8 dic): los focos de superficie y la marea que baja por tercios se quitan.
    import templo as T
    for pack, files in G.PACKS.items():
        for ruta, txt_ in files.items():
            assert "/focos/" not in ruta and "/foco_" not in ruta and "templo/marea" not in ruta, ruta
            assert "#marea topos" not in txt_ and "#foco_" not in txt_, ruta
    for nombre in ("MAREA", "SELLO", "marea_cajas"):
        assert not hasattr(T, nombre), nombre
    for d in (10, 11, 12):
        assert "foco" not in " ".join(G.DIAS[d][2]).lower(), d
        assert "foco" not in fun("topos_core", f"npc/cartografo/libro/{d}").lower(), d
    assert not any("foco" in a[1] for a in G.AYUDA)
    # El Pescador Hueco se muda al nivel de Huesos
    assert "max_health" in fun("topos_semana2", "templo/huesos/pescador")
    assert "function topos:templo/huesos/barra" in fun("topos_semana2", "semana2/segundo")
    # La entrada del Templo queda sellada con barreras hasta el día 14, junto con la reja
    assert "minecraft:air replace minecraft:barrier" in fun("topos_semana2", "templo/reja/abrir")
    assert "minecraft:barrier replace minecraft:air" in fun("topos_semana2", "templo/reja/cerrar")


def test_templo_niveles_nucleo_oleadas_sello_y_reaparicion():
    import templo as T
    for nid in ("raices", "lodo", "huesos"):
        f = f"templo/nivel/{nid}"
        r = fun("topos_semana2", f"{f}/revisar")
        assert "unless score #dia topos matches 14.." in r.splitlines()[0]
        assert "distance=..12" in r and f"function topos:{f}/iniciar" in r
        av = fun("topos_semana2", f"{f}/avanzar")
        assert "distance=..40" in av and f"function topos:{f}/reiniciar" in av
        assert f"#nvo_{nid} topos matches 4.. run return run function topos:{f}/completar" in av
        for n in (1, 2, 3):
            assert "team join topos_foco" in fun("topos_semana2", f"{f}/ola{n}")
        c = fun("topos_semana2", f"{f}/completar")
        assert f"#nv_{nid} topos matches 1 run return 0" in c.splitlines()[0]
        assert f"scoreboard players set #nv_{nid} topos 1" in c and "spawnpoint @a" in c
        x, y, z = T.REAPARICION[nid]
        assert f"positioned ~{x} ~{y} ~{z} run spawnpoint @a" in c
        ap = fun("topos_semana2", f"{f}/aplicar")
        x1, y1, z1, x2, y2, z2 = T.SELLOS_NIVEL[nid]
        caja = f"~{x1} ~{y1} ~{z1} ~{x2} ~{y2} ~{z2}"
        assert "unless loaded" in ap
        assert f"if score #nv_{nid} topos matches 1 at" in ap and f"fill {caja} minecraft:air replace minecraft:barrier" in ap
        assert f"unless score #nv_{nid} topos matches 1 at" in ap and f"fill {caja} minecraft:barrier replace minecraft:air" in ap
        (nx, ny, nz), bloque = T.NUCLEOS[nid]
        assert f"setblock ~{nx} ~{ny} ~{nz} {bloque}" in ap and f"setblock ~{nx} ~{ny} ~{nz} minecraft:air" in ap
        assert f"scoreboard players operation #nv_{nid}_ap topos = #nv_{nid} topos" in ap
        seg = fun("topos_semana2", "semana2/segundo")
        assert f"unless score #nv_{nid}_ap topos = #nv_{nid} topos run function topos:{f}/aplicar" in seg
        assert f"function topos:{f}/revisar" in seg
        d = fun("topos_semana2", "semana2/al_cambiar_dia")
        assert f"unless score #dia topos matches 14.. run function topos:{f}/rearmar" in d
        assert f"function topos:{f}/rearmar" in fun("topos_semana2", "templo/reiniciar")
        assert f"function topos:{f}/completar" in fun("topos_semana2", f"admin/templo/nivel/{nid}/limpiar")
    assert "function topos:templo/huesos/pescador" in fun("topos_semana2", "templo/nivel/huesos/ola3")
    gx, gy, gz = T.REAPARICION["guardian"]
    assert f"positioned ~{gx} ~{gy} ~{gz} run spawnpoint @a" in fun("topos_semana2", "templo/guardian/completar")


def test_madre_del_pantano():
    assert "topos:semana2/tick" in archivo("topos_semana2", "data/minecraft/tags/function/tick.json")
    t = fun("topos_semana2", "semana2/tick")
    assert "if score #madre topos matches 1 run function topos:templo/madre/tick" in t
    # Se despierta en la Cámara el día 14, con Huesos limpio, cuando alguien llega al centro
    r = fun("topos_semana2", "templo/madre/revisar")
    assert "unless score #dia topos matches 14.." in r.splitlines()[0]
    assert "#nv_huesos topos matches 1" in r and "distance=..14" in r and "topos:templo/madre/despertar" in r
    assert "function topos:templo/madre/revisar" in fun("topos_semana2", "semana2/segundo")
    # Vida: una reserva en scoreboard, 144 por jugador (1.440 para 10), con mínimo
    i = fun("topos_semana2", "templo/madre/iniciar")
    assert "scoreboard players set #k topos 144" in i and "#madre_vida topos *= #k topos" in i
    assert "bossbar set topos:madre visible true" in i
    inv = fun("topos_semana2", "templo/madre/invocar")
    assert "summon minecraft:witch" in inv and '{id:"minecraft:scale",base:3' in inv
    assert "Passengers:[" in inv and "block_display" in inv           # vestido de raíces y hojas
    assert "team join topos_madre" in inv
    v = fun("topos_semana2", "templo/madre/vida")
    assert "data modify entity @s Health set value 1024f" in v
    tk = fun("topos_semana2", "templo/madre/tick")
    assert "#madre_vida topos matches ..0 run return run function topos:templo/madre/victoria" in tk
    c4 = fun("topos_semana2", "templo/madre/cada4")
    assert "#madre_fase topos matches 1 if score #pct topos matches ..66 run return run function topos:templo/madre/fase2" in c4
    assert "#madre_fase topos matches 2 if score #pct topos matches ..33 run return run function topos:templo/madre/fase3" in c4
    # Fase 1: brujas; fase 2: inunda zonas marcadas (y las vacía); fase 3: dos copias falsas
    assert "summon minecraft:witch" in fun("topos_semana2", "templo/madre/brujas")
    assert "minecraft:water replace minecraft:air" in fun("topos_semana2", "templo/madre/zona_inundar")
    assert "minecraft:air replace minecraft:water" in fun("topos_semana2", "templo/madre/zona_vaciar")
    f3 = fun("topos_semana2", "templo/madre/fase3")
    assert f3.count("function topos:templo/madre/copia") == 2
    assert "topos_madre_copia" in fun("topos_semana2", "templo/madre/copia")
    re_ = fun("topos_semana2", "templo/madre/reiniciar")
    assert "function topos:templo/madre/zona_vaciar" in re_ and "kill @e[tag=topos_madre_esbirro]" in re_
    # Victoria: Fragmento de Marea real, marca de vencida y recompensa por jugador
    vic = fun("topos_semana2", "templo/madre/victoria")
    assert "fragmento_marea" in vic and "scoreboard players set #madre_vencida topos 1" in vic
    assert "function topos:templo/madre/recompensa" in vic
    assert 'topos:"fragmento_marea"' in G.ITEMS["fragmento_marea"][1]["minecraft:custom_data"]
    assert "topos:templo/madre/iniciar" in fun("topos_semana2", "admin/jefe/madre")
    assert "topos:templo/madre/reiniciar" in fun("topos_semana2", "admin/jefe/madre_cancelar")


def test_templo_entrada_monumental_y_pantano():
    # Spec de la dungeon, "Escala": pantano de ~120, calzada, frontón ~45 x 35 en gradas, dos torres de ~40.
    import templo as T
    cx, cz, rx, rz = T.PANTANO
    assert rx >= 55 and rz >= 40
    x1, y1, z1, x2, y2, z2 = T.FRONTON
    assert x2 - x1 + 1 >= 45 and y2 >= 33
    assert len(T.TORRES) == 2 and all(alto >= 38 for (_x, _z, alto) in T.TORRES)
    assert sorted(x for (x, _z, _a) in T.TORRES) == [-28, 28]
    assert T.CAJA[4] >= max(alto for (_x, _z, alto) in T.TORRES)
    cx1, cz1, cx2, cz2 = T.CALZADA
    assert cx2 - cx1 + 1 == 9 and cz2 - cz1 >= 30 and cz2 <= z1 + 1
    r = T.rejilla()
    # Calzada firme sobre el agua, agua del pantano a los lados, puerta de 9 x 11 abierta (salvo el sello)
    for z in range(cz1 + 2, cz2, 6):
        assert not r.es_aire(0, 0, z) and r.es_aire(0, 1, z), z
    assert sum(r.get(x, -1, z) == "minecraft:water" for x in range(-40, -10, 3) for z in range(-50, -12, 3)) > 40
    for y in range(1, 12):
        for x in range(-4, 5):
            assert r.es_aire(x, y, z1 - 1) or r.get(x, y, z1 - 1) == "minecraft:barrier", (x, y)
    ex1, ey1, ez1, ex2, ey2, ez2 = T.ENTRADA
    assert ex2 - ex1 + 1 == 9 and ey2 - ey1 + 1 == 11
    todo = "\n".join(c for paso in T.pasos() for c in paso)
    for b in ("minecraft:lily_pad", "minecraft:mangrove_log", "minecraft:mangrove_roots", "minecraft:chain",
              "minecraft:soul_lantern[hanging=true]", "minecraft:dark_prismarine", "minecraft:mud_bricks",
              "minecraft:vine"):
        assert b in todo, b
    assert not hasattr(T, "_hondonada")


def main():
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and filtro in n]
    fallas = 0
    for nombre, prueba in pruebas:
        try:
            prueba()
            print(f"PASS {nombre}")
        except Exception:
            fallas += 1
            print(f"FAIL {nombre}")
            traceback.print_exc(limit=-1)
    print(f"{len(pruebas) - fallas}/{len(pruebas)} pasaron")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
