#!/usr/bin/env python3
"""Genera los datapacks de TOPOS (Topolandia) para Minecraft Java 26.3 (formato 121).

Uso: python3 generar_datapacks.py <carpeta_salida>
Crea <salida>/topos_core.zip, <salida>/topos_semana1.zip y <salida>/topos_semana2.zip (y las carpetas sin comprimir).

Todo el contenido vive en el namespace `topos`. El core nunca llama directamente a
funciones de las semanas: usa los tags #topos:segundo y #topos:diagnostico, que cada
pack semanal amplía. Así, desactivar una semana no rompe el core.
"""
import json
import math
import os
import shutil
import sys
import zipfile

FORMATO = 121
VERSION = "0.10.20"

PACKS = {}


def f(pack, path, content):
    PACKS.setdefault(pack, {})[path] = content


def fn(pack, name, lines):
    """Función mcfunction en data/topos/function/<name>.mcfunction"""
    if isinstance(lines, str):
        text = lines.strip("\n") + "\n"
    else:
        text = "\n".join(lines) + "\n"
    f(pack, f"data/topos/function/{name}.mcfunction", text)


def js(pack, path, obj):
    f(pack, path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def tag_fn(pack, ns, name, values):
    js(pack, f"data/{ns}/tags/function/{name}.json", {"values": values})


# ---------------------------------------------------------------------------
# Objetos personalizados (una sola definición, varios formatos)
# ---------------------------------------------------------------------------
def txt(text, color=None, italic=None, bold=None):
    parts = [f'text:"{text}"']
    if color:
        parts.append(f'color:"{color}"')
    if italic is not None:
        parts.append(f"italic:{'true' if italic else 'false'}")
    if bold is not None:
        parts.append(f"bold:{'true' if bold else 'false'}")
    return "{" + ",".join(parts) + "}"


def lore(*lines):
    return "[" + ",".join(txt(t, c, italic=False) for t, c in lines) + "]"


ITEMS = {}


def item(key, base, comps):
    ITEMS[key] = (base, comps)


item("engranaje", "minecraft:jigsaw", {
    "minecraft:item_model": '"minecraft:copper_nugget"',
    "minecraft:item_name": txt("Engranaje del Minero Perdido", "#C9783E"),
    "minecraft:lore": lore(("Lo sueltan los Mineros Perdidos (casco de cobre)", "gray"),
                           ("que rondan bajo tierra.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"engranaje"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"uncommon"',
})
item("nucleo", "minecraft:structure_block", {
    "minecraft:item_model": '"minecraft:echo_shard"',
    "minecraft:item_name": txt("Núcleo de Cobre Cargado", "gold"),
    "minecraft:lore": lore(("Cobre oxidado y un engranaje perdido.", "gray"),
                           ("El Calderero lo cambia por armadura.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"nucleo"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"rare"',
})
# Semana 2 (v0.10.15): la Pescadora cambia 5 Perlas por un Núcleo de Mar; con ellos forja lo de Marea
item("nucleo_mar", "minecraft:chain_command_block", {
    "minecraft:item_model": '"minecraft:prismarine_shard"',
    "minecraft:item_name": txt("Núcleo de Mar", "#3FB8AF"),
    "minecraft:lore": lore(("Cinco Perlas Abisales prensadas por la Pescadora.", "gray"),
                           ("Con ellos forja la armadura y las herramientas de Marea.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"nucleo_mar"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"rare"',
})
# Semana 2 (v0.10.2): base que no se puede fabricar ni colocar en survival, como el Engranaje
item("perla_abisal", "minecraft:command_block", {
    "minecraft:item_model": '"minecraft:heart_of_the_sea"',
    "minecraft:item_name": txt("Perla Abisal", "#3FB8AF"),
    "minecraft:lore": lore(("Sale de las almejas de la Marea viva.", "gray"),
                           ("Lo que encuentra uno, lo reciben todos.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"perla_abisal"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"rare"',
})
item("ficha", "minecraft:jigsaw", {
    "minecraft:item_model": '"minecraft:gold_nugget"',
    "minecraft:item_name": txt("Ficha de oro", "gold"),
    "minecraft:lore": lore(("Moneda del Casino.", "gray"),
                           ("Una ficha = una tirada.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"ficha"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"uncommon"',
})
for i, nombre in ((1, "del Norte"), (2, "del Río"), (3, "de la Raíz")):
    item(f"placa_{i}", "minecraft:paper", {
        "minecraft:item_name": txt(f"Placa {nombre}", "yellow"),
        "minecraft:item_model": '"minecraft:heavy_weighted_pressure_plate"',
        "minecraft:lore": lore((f"Placa {i} de 3. Llévala a la entrada", "gray"),
                               ("sellada de las Minas Olvidadas.", "gray")),
        "minecraft:custom_data": f'{{topos:"placa_{i}"}}',
        "minecraft:max_stack_size": "1",
        "minecraft:rarity": '"rare"',
    })
item("fragmento_piedra", "minecraft:paper", {
    "minecraft:item_name": txt("Fragmento de Piedra", "gold", bold=True),
    "minecraft:item_model": '"minecraft:disc_fragment_5"',
    "minecraft:lore": lore(("Primer fragmento de la Llave de Topos.", "gray"),
                           ("Lo soltó el Capataz Hueco.", "gray")),
    "minecraft:custom_data": '{topos:"fragmento_piedra"}',
    "minecraft:max_stack_size": "1",
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"epic"',
    "minecraft:damage_resistant": '{types:"#minecraft:is_fire"}',
})
item("fragmento_marea", "minecraft:paper", {
    "minecraft:item_name": txt("Fragmento de Marea", "dark_aqua", bold=True),
    "minecraft:item_model": '"minecraft:heart_of_the_sea"',
    "minecraft:lore": lore(("Segundo fragmento de la Llave de Topos.", "gray"),
                           ("Lo soltó la Madre del Pantano.", "gray")),
    "minecraft:custom_data": '{topos:"fragmento_marea"}',
    "minecraft:max_stack_size": "1",
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"epic"',
    "minecraft:damage_resistant": '{types:"#minecraft:is_fire"}',
})

# Armaduras. (pieza, base vanilla, slot, armadura, dureza, durabilidad)
PIEZAS = [
    ("casco", "helmet", "head", "Casco"),
    ("peto", "chestplate", "chest", "Peto"),
    ("grebas", "leggings", "legs", "Grebas"),
    ("botas", "boots", "feet", "Botas"),
]
SETS = {
    "cobre": {
        "nombre": "de Cobre Cargado", "color": "#E0884A",
        "armadura": [3, 9, 7, 3], "dureza": [4, 4, 4, 4],
        "durabilidad": [470, 680, 640, 555],
        "trim": '{material:"minecraft:copper",pattern:"minecraft:bolt"}',
        "repara": "minecraft:copper_block",
        "bonus": "Prisa I · +2♥ · Antirrayos",
        "precio": [3, 6, 5, 3],
    },
    # Semana 2 (v0.10.3). Precio en Núcleos de Mar (5 Perlas cada uno): 20 = 100 Perlas por set (spec: Marea viva)
    "marea": {
        "nombre": "de Marea", "color": "#3FB8AF",
        "armadura": [4, 10, 7, 3], "dureza": [4.5, 4.5, 4.5, 4.5],
        "durabilidad": [520, 760, 710, 615],
        "trim": '{material:"minecraft:diamond",pattern:"minecraft:tide"}',
        "repara": "minecraft:prismarine_crystals",
        "bonus": "Respiración · Delfín · +4♥",
        "precio": [4, 7, 5, 4],
    },
}


def armor_item(set_id, idx):
    s = SETS[set_id]
    pieza, base, slot, nombre = PIEZAS[idx]
    mods = []
    for tipo, val in (("armor", s["armadura"][idx]), ("armor_toughness", s["dureza"][idx]),
                      ("knockback_resistance", 0.1)):
        mods.append(f'{{type:"minecraft:{tipo}",amount:{val},id:"topos:{set_id}_{pieza}_{tipo}",'
                    f'operation:"add_value",slot:"{slot}"}}')
    comps = {
        "minecraft:item_name": txt(f"{nombre} {s['nombre']}", s["color"]),
        "minecraft:lore": lore((s["bonus"], "gray")),
        "minecraft:custom_data": f'{{topos_set:"{set_id}",topos_pieza:"{pieza}"}}',
        "minecraft:attribute_modifiers": "[" + ",".join(mods) + "]",
        "minecraft:max_damage": str(s["durabilidad"][idx]),
        "minecraft:trim": s["trim"],
        "minecraft:repairable": f'{{items:"{s["repara"]}"}}',
        "minecraft:rarity": '"epic"',
    }
    return f"minecraft:netherite_{base}", comps


for set_id in SETS:
    for i, p in enumerate(PIEZAS):
        item(f"{set_id}_{p[0]}", *armor_item(set_id, i))


# Herramientas de Cobre Cargado (mejores que netherita: espada 10 de daño vs 8, pico 12 de velocidad vs 9)
def _mod(tipo, val, mid):
    return (f'{{type:"minecraft:{tipo}",amount:{val},id:"minecraft:{mid}",'
            f'operation:"add_value",slot:"mainhand"}}')


HERRAMIENTAS_COBRE = {
    # clave: (base netherita, nombre, daño extra, velocidad de ataque, lore, precio en núcleos)
    "espada": ("sword", "Espada de Cobre Cargado", 9, -2.4,
               "10 de daño", 6),
    "pico": ("pickaxe", "Pico de Cobre Cargado", 6, -2.8,
             "Minería rápida", 5),
}


# Semana 2 (v0.10.15): se forjan con Núcleos de Mar y la misma herramienta de Cobre Cargado
HERRAMIENTAS_MAREA = {
    "espada": ("sword", "Espada de Marea", 10, -2.4, "11 de daño", 6),
    "pico": ("pickaxe", "Pico de Marea", 6, -2.8, "Minería rápida bajo el agua", 5),
}
HERRAMIENTAS = {"cobre": (HERRAMIENTAS_COBRE, "2500", 12), "marea": (HERRAMIENTAS_MAREA, "3000", 14)}


def herramienta(set_, clave):
    tabla, durabilidad, rapidez = HERRAMIENTAS[set_]
    base, nombre, dano, vel, linea, _ = tabla[clave]
    mods = [_mod("attack_damage", dano, "base_attack_damage"), _mod("attack_speed", vel, "base_attack_speed")]
    if set_ == "marea" and clave == "pico":
        # bajo el agua pica igual que en seco (base 0,2 + 0,8)
        mods.append(_mod("submerged_mining_speed", 0.8, "topos_marea_pico"))
    comps = {
        "minecraft:item_name": txt(nombre, SETS[set_]["color"]),
        "minecraft:lore": lore((linea, "gray")),
        "minecraft:custom_data": f'{{topos_herramienta:"{set_}_{clave}"}}',
        "minecraft:attribute_modifiers": "[" + ",".join(mods) + "]",
        "minecraft:max_damage": durabilidad,
        "minecraft:repairable": f'{{items:"{SETS[set_]["repara"]}"}}',
        "minecraft:rarity": '"epic"',
    }
    if clave == "pico":
        comps["minecraft:tool"] = ('{rules:[{blocks:"#minecraft:incorrect_for_netherite_tool",correct_for_drops:false},'
                                   f'{{blocks:"#minecraft:mineable/pickaxe",speed:{rapidez}.0f,correct_for_drops:true}}],'
                                   'default_mining_speed:1.0f,damage_per_block:1}')
    return f"minecraft:netherite_{base}", comps


for _s, (_tabla, _, _) in HERRAMIENTAS.items():
    for _k in _tabla:
        item(f"{_s}_{_k}", *herramienta(_s, _k))


def give(key, n=1, target="@s"):
    base, comps = ITEMS[key]
    c = ",".join(f"{k}={v}" for k, v in comps.items())
    return f"give {target} {base}[{c}] {n}"


def stack_snbt(key, n=1):
    base, comps = ITEMS[key]
    c = ",".join(f'"{k}":{v}' for k, v in comps.items())
    return f'{{id:"{base}",count:{n},components:{{{c}}}}}'


def summon_item(key, n=1, pos="~ ~ ~", extra=""):
    e = f",{extra}" if extra else ""
    return f"summon minecraft:item {pos} {{Item:{stack_snbt(key, n)}{e}}}"


def has_item(key, slot="container.*"):
    return f'items entity @s {slot} *[minecraft:custom_data~{{topos:"{key}"}}]'


def cost(key, n):
    """Precio de aldeano. La base (jigsaw/structure_block) no se consigue en survival
    y solo un op puede colocarla, así que el precio no depende de los componentes."""
    base, comps = ITEMS[key]
    # Se listan nombre, modelo y datos para que el aldeano muestre el objeto real (el Engranaje,
    # el Núcleo) y no el bloque base. El aldeano exige que esos componentes coincidan exactamente.
    keys = ("minecraft:item_name", "minecraft:item_model", "minecraft:custom_data")
    c = ",".join(f'"{k}":{comps[k]}' for k in keys if k in comps)
    return f'{{id:"{base}",count:{n},components:{{{c}}}}}'


def trade(buy, sell, buy_b=None):
    b = f",buyB:{buy_b}" if buy_b else ""
    return (f"{{buy:{buy}{b},sell:{sell},maxUses:999999,uses:0,rewardExp:0b,xp:0,"
            f"priceMultiplier:0f,demand:0,specialPrice:0}}")


PREFIX = '{text:"[TOPOS] ",color:"gold"}'


def msg(target, text, color="yellow"):
    return f'tellraw {target} [{PREFIX},{txt(text, color)}]'


# ---------------------------------------------------------------------------
# topos_core
# ---------------------------------------------------------------------------
C = "topos_core"
js(C, "pack.mcmeta", {"pack": {
    "description": [{"text": "TOPOS core", "color": "gold"},
                    {"text": f" v{VERSION}\nReglas, anclas, NPCs, armaduras y diario", "color": "gray"}],
    "min_format": FORMATO, "max_format": FORMATO}})
tag_fn(C, "minecraft", "load", ["topos:load", "topos:casino/load"])
tag_fn(C, "topos", "segundo", ["topos:dia/segundo", "topos:buzon/segundo", "topos:campamento/sin_explosiones", "topos:campamento/basureros",
                               "topos:casino/monedas"])
tag_fn(C, "topos", "diagnostico", [])
# Cada pack semanal se engancha aquí para reaccionar al cambio de día (admin/dia/N lo llama al final)
tag_fn(C, "topos", "dia", [])

fn(C, "load", [
    "scoreboard objectives add topos dummy",
    "scoreboard objectives add topos_t dummy",
    "scoreboard players set #2 topos 2",
    "scoreboard players set #1000 topos 1000",
    "scoreboard objectives add topos_alt dummy",
    "scoreboard objectives add topos_diario dummy",
    "scoreboard objectives add topos_diario_dia dummy",
    "scoreboard objectives add topos_salio minecraft.custom:minecraft.leave_game",
    'bossbar add topos:buzon {text:"✦ Tu Diario de hoy te espera en el cofre de la Torre del Cartógrafo",color:"gold"}',
    'bossbar set topos:buzon name {text:"✦ Tu Diario de hoy te espera en el cofre de la Torre del Cartógrafo",color:"gold"}',
    "bossbar set topos:buzon color yellow",
    "bossbar set topos:buzon max 1",
    "bossbar set topos:buzon value 1",
    "scoreboard players set #4 topos 4",
    "scoreboard players set #64 topos 64",
    "scoreboard players set #160 topos 160",
    "scoreboard players set #240 topos 240",
    "scoreboard players set #400 topos 400",
    "scoreboard players set #100 topos 100",
    "execute unless score #acto topos matches 0.. run scoreboard players set #acto topos 0",
    "execute unless score #semana topos matches 0.. run scoreboard players set #semana topos 0",
    "team add topos_npc",
    "team modify topos_npc collisionRule never",
    "schedule function topos:bucle/segundo 20t replace",
    f'tellraw @a[gamemode=creative] [{PREFIX},{txt(f"topos_core v{VERSION} cargado.", "gray")}]',
])

fn(C, "bucle/segundo", [
    "advancement grant @a only topos:diario/raiz",
    "function topos:diario/sincronizar",
    "function topos:armaduras/bonus",
    "function #topos:segundo",
    "schedule function topos:bucle/segundo 20t replace",
])

# --- Bonus de set ----------------------------------------------------------
def set_check(set_id):
    conds = " ".join(f'if items entity @s armor.{s} *[minecraft:custom_data~{{topos_set:"{set_id}"}}]'
                     for s in ("head", "chest", "legs", "feet"))
    return f"execute as @a {conds} run tag @s add topos_set_{set_id}"


fn(C, "armaduras/bonus", [
    "# Cobre Cargado: Prisa I y +2 corazones con el set completo",
    "tag @a remove topos_set_cobre",
    set_check("cobre"),
    "effect give @a[tag=topos_set_cobre] minecraft:haste 3 0 true",
    "execute as @a[tag=topos_set_cobre] run attribute @s minecraft:max_health modifier add topos:set_cobre 4 add_value",
    "execute as @a[tag=!topos_set_cobre] run attribute @s minecraft:max_health modifier remove topos:set_cobre",
    "# Marea (v0.10.3): Respiración, Gracia del delfín y +4 corazones con el set completo",
    "tag @a remove topos_set_marea",
    set_check("marea"),
    "effect give @a[tag=topos_set_marea] minecraft:water_breathing 3 0 true",
    "effect give @a[tag=topos_set_marea] minecraft:dolphins_grace 3 0 true",
    "execute as @a[tag=topos_set_marea] run attribute @s minecraft:max_health modifier add topos:set_marea 8 add_value",
    "execute as @a[tag=!topos_set_marea] run attribute @s minecraft:max_health modifier remove topos:set_marea",
])

# --- Anclas ----------------------------------------------------------------
ANCLAS = {
    "puerta_minas": "Entrada sellada de las Minas. Jugadores con placas a 4 bloques las entregan; al abrir quita barreras a 6 bloques.",
    "ascensor": "Punto de entrega de hierro (a 1,5 bloques). Al juntar 64 quita las barreras a 6 bloques.",
    "oleada": "Centro de la sala del depósito. Las oleadas empiezan cuando alguien se acerca a 8 bloques.",
    "deposito": "Puerta que se abre al terminar las oleadas (barreras a 6 bloques).",
    "arena_capataz": "Centro de la arena del Capataz Hueco (radio de 25 bloques).",
    "calderero": "Dónde aparece el Calderero al terminar el Campamento.",
}
for a, desc in ANCLAS.items():
    fn(C, f"admin/ancla/{a}", [
        f"# {desc}",
        f"kill @e[type=minecraft:marker,tag=topos_a_{a}]",
        f'summon minecraft:marker ~ ~ ~ {{Tags:["topos_ancla","topos_a_{a}"]}}',
        msg("@s", f"Ancla '{a}' colocada aquí.", "green"),
        "particle minecraft:happy_villager ~ ~1 ~ 0.3 0.5 0.3 0 20",
    ])
fn(C, "admin/ancla/trampa", [
    "# Trampa de grava: puedes poner varias. Se dispara a 1,5 bloques y se rearma en 2 minutos.",
    'summon minecraft:marker ~ ~ ~ {Tags:["topos_ancla","topos_trampa"]}',
    msg("@s", "Trampa de grava colocada aquí (necesita 4 bloques de aire encima).", "green"),
])
fn(C, "admin/ancla/nicho", [
    "# Nicho de la arena: ahí salen los capataces de cuadrilla en la fase III. Pon 3.",
    'summon minecraft:marker ~ ~ ~ {Tags:["topos_ancla","topos_nicho"]}',
    msg("@s", "Nicho colocado aquí.", "green"),
])
fn(C, "admin/ancla/quitar_trampa", [
    "kill @e[type=minecraft:marker,tag=topos_trampa,sort=nearest,limit=1,distance=..5]",
    msg("@s", "Quité la trampa más cercana (a 5 bloques o menos).", "green"),
])
fn(C, "admin/ancla/mostrar", [
    "execute at @e[type=minecraft:marker,tag=topos_ancla] run particle minecraft:end_rod ~ ~0.5 ~ 0.1 1 0.1 0 30 force @s",
    msg("@s", "Partículas en cada ancla cargada.", "green"),
])

# Abrir puertas: quita barreras y deepslate reforzado alrededor del ancla
fn(C, "abrir", [
    "fill ~-6 ~-4 ~-6 ~6 ~6 ~6 minecraft:air replace minecraft:barrier",
    "fill ~-6 ~-4 ~-6 ~6 ~6 ~6 minecraft:air replace minecraft:reinforced_deepslate",
    "playsound minecraft:block.iron_door.open master @a ~ ~ ~ 2 0.6",
    "playsound minecraft:block.anvil.land master @a ~ ~ ~ 1 0.5",
    "particle minecraft:poof ~ ~1 ~ 2 2 2 0.02 80 force",
])
for a in ("puerta_minas", "ascensor", "deposito"):
    fn(C, f"admin/abrir/{a}", [
        f"execute unless entity @e[type=minecraft:marker,tag=topos_a_{a}] run return run "
        + msg("@s", f"No encuentro el ancla '{a}' (¿no existe o está lejos?).", "red"),
        f"execute at @e[type=minecraft:marker,tag=topos_a_{a},limit=1] run function topos:abrir",
    ])

# --- Admin general ---------------------------------------------------------
fn(C, "admin/iniciar_campana", [
    "# Día 1. Úsalo una sola vez, con el grupo conectado.",
    "scoreboard players set #acto topos 1",
    "scoreboard players set #semana topos 1",
    "difficulty normal",
    "gamerule minecraft:keep_inventory true",
    "gamerule minecraft:players_sleeping_percentage 30",
    "gamerule minecraft:show_advancement_messages false",
    "advancement grant @a only topos:diario/raiz",
    'title @a times 20 80 30',
    'title @a title {text:"Acto I",color:"gold",bold:true}',
    'title @a subtitle {text:"El valle despierta",color:"gray"}',
    "execute as @a at @s run playsound minecraft:event.raid.horn master @s ~ ~ ~ 1 1",
])
# Reglas de cada semana. admin/dia/N las aplica solas (v0.10.1); admin/semana1|2 quedan como atajo.
fn(C, "admin/semana/aplicar1", [
    "scoreboard players set #semana topos 1",
    "execute if score #acto topos matches 2.. run scoreboard players set #acto topos 1",
    "difficulty normal",
    "gamerule minecraft:keep_inventory true",
    'datapack disable "file/topos_semana2.zip"',
])
fn(C, "admin/semana/aplicar2", [
    "# Requiere topos_semana2.zip en la carpeta datapacks.",
    "scoreboard players set #semana topos 2",
    "scoreboard players set #acto topos 2",
    "difficulty hard",
    "gamerule minecraft:keep_inventory false",
    "# Al activar el pack se recargan los datapacks: después de cargar, la semana 2 se pone al día con #dia",
    "schedule function topos:dia/despues_de_cargar 20t replace",
    'datapack enable "file/topos_semana2.zip"',
])
fn(C, "dia/despues_de_cargar", ["function #topos:dia"])
fn(C, "admin/semana1", [
    "function topos:admin/semana/aplicar1",
    msg("@s", "Semana 1 aplicada: Normal y keep_inventory activado.", "green"),
])
fn(C, "admin/semana2", [
    msg("@s", "Semana 2 aplicada: Hard y sin keep_inventory.", "green"),
    "function topos:admin/semana/aplicar2",
])
fn(C, "admin/semana3", [
    "scoreboard players set #semana topos 3",
    "scoreboard players set #acto topos 3",
    "difficulty hard",
    "gamerule minecraft:keep_inventory false",
    'datapack enable "file/topos_semana3.zip"',
    msg("@s", "Semana 3 aplicada.", "green"),
])
fn(C, "admin/tormenta", [
    "weather thunder 600s",
    'title @a actionbar {text:"⚡ Se acerca una tormenta... ⚡",color:"aqua"}',
    "execute as @a at @s run playsound minecraft:entity.lightning_bolt.thunder weather @s ~ ~ ~ 0.6 1",
    msg("@s", "Tormenta de 10 minutos iniciada.", "green"),
])
fn(C, "admin/objetivo/campamento", [
    "scoreboard players set #campamento topos 1",
    msg("@a", "¡El Campamento quedó listo! Y el Calderero ya llegó al valle.", "gold"),
    "execute at @e[type=minecraft:marker,tag=topos_a_calderero,limit=1] run function topos:npc/calderero/aparecer",
    "execute unless entity @e[type=minecraft:marker,tag=topos_a_calderero] run "
    + msg("@s", "No hay ancla 'calderero': ponlo tú con /function topos:admin/npc/calderero", "red"),
])
fn(C, "admin/npc/cartografo", ["function topos:npc/cartografo/aparecer", msg("@s", "Cartógrafo colocado aquí.", "green")])
fn(C, "admin/npc/calderero", ["function topos:npc/calderero/aparecer", msg("@s", "Calderero colocado aquí.", "green")])
fn(C, "admin/npc/quitar_cercano", [
    "kill @e[tag=topos_npc,distance=..3]",
    msg("@s", "Quité los NPC de TOPOS a 3 bloques o menos.", "green"),
])

for key in ITEMS:
    fn(C, f"admin/dar/{key}", [give(key)])
fn(C, "admin/dar/placas", [give("placa_1"), give("placa_2"), give("placa_3")])
fn(C, "admin/dar/set_cobre", [give(f"cobre_{p[0]}") for p in PIEZAS] + [give(f"cobre_{k}") for k in HERRAMIENTAS_COBRE])
fn(C, "admin/dar/set_marea", [give(f"marea_{p[0]}") for p in PIEZAS] + [give(f"marea_{k}") for k in HERRAMIENTAS_MAREA])
fn(C, "admin/dar/kit_prueba", [give("engranaje", 8), give("nucleo", 17), "give @s minecraft:oxidized_copper 32",
                               "give @s minecraft:netherite_helmet", "give @s minecraft:netherite_chestplate",
                               "give @s minecraft:netherite_leggings", "give @s minecraft:netherite_boots"])

fn(C, "admin/estado", [
    f'tellraw @s [{PREFIX},{{text:"Semana "}},{{score:{{name:"#semana",objective:"topos"}}}},'
    f'{{text:" · Acto "}},{{score:{{name:"#acto",objective:"topos"}}}}]',
    f'tellraw @s [{{text:"  Campamento: "}},{{score:{{name:"#campamento",objective:"topos"}}}},'
    f'{{text:"  Hierro: "}},{{score:{{name:"#hierro",objective:"topos"}}}},{{text:"/64"}},'
    f'{{text:"  Placas: "}},{{score:{{name:"#placas",objective:"topos"}}}},{{text:"/3"}}]',
    f'tellraw @s [{{text:"  Minas abiertas: "}},{{score:{{name:"#minas",objective:"topos"}}}},'
    f'{{text:"  Oleada: "}},{{score:{{name:"#oleada",objective:"topos"}}}},'
    f'{{text:"  Capataz vencido: "}},{{score:{{name:"#capataz_vencido",objective:"topos"}}}}]',
])

diag = [
    f'tellraw @s [{PREFIX},{txt(f"Diagnóstico. topos_core v{VERSION} responde.", "green")}]',
    "function topos:admin/estado",
    'tellraw @s {text:"Anclas (✔ cargada · ✘ falta o está lejos):",color:"gray"}',
]
for a in ANCLAS:
    diag.append(f'execute if entity @e[type=minecraft:marker,tag=topos_a_{a}] run tellraw @s {{text:"  ✔ {a}",color:"green"}}')
    diag.append(f'execute unless entity @e[type=minecraft:marker,tag=topos_a_{a}] run tellraw @s {{text:"  ✘ {a}",color:"red"}}')
diag += [
    "execute store result score #n topos if entity @e[type=minecraft:marker,tag=topos_trampa]",
    'tellraw @s [{text:"  Trampas cargadas: ",color:"gray"},{score:{name:"#n",objective:"topos"}}]',
    "function #topos:diagnostico",
    'tellraw @s {text:"Si falta algún pack o función, revisa el log (busca \\"topos\\").",color:"gray"}',
]
fn(C, "admin/diagnostico", diag)

fn(C, "admin/reiniciar_todo", [
    "# SOLO PARA PRUEBAS: borra el progreso de la campaña.",
    "scoreboard players reset * topos",
    "function topos:load",
    "advancement revoke @a from topos:diario/raiz",
    msg("@s", "Progreso de TOPOS reiniciado (solo pruebas).", "red"),
])

AYUDA = [
    ("Diagnóstico", "topos:admin/diagnostico"), ("Estado", "topos:admin/estado"),
    ("Construir el Campamento del spawn (en tus pies)", "topos:admin/construir/campamento"),
    ("Día 1..7 de la semana 1", "topos:admin/dia/"),
    ("Iniciar campaña (día 1)", "topos:admin/iniciar_campana"),
    ("Poner ancla", "topos:admin/ancla/"), ("Mostrar anclas", "topos:admin/ancla/mostrar"),
    ("Abrir puerta", "topos:admin/abrir/"), ("Poner NPC", "topos:admin/npc/"),
    ("Campamento listo", "topos:admin/objetivo/campamento"), ("Tormenta", "topos:admin/tormenta"),
    ("Día 3: habilitar armadura de Cobre Cargado", "topos:admin/habilitar_cobre"),
    ("Iniciar jefe", "topos:admin/jefe/"), ("Dar objetos", "topos:admin/dar/"),
    ("Cambiar semana", "topos:admin/semana"),
    # Semana 2 (las de construir/templo existen con topos_semana2 activo: día 8 en adelante)
    ("Semana 2: día 8..14", "topos:admin/dia/"),
    ("Semana 2: poner a la Pescadora en el muelle del estanque", "topos:npc/pescadora/al_muelle"),
    ("Semana 2: construir el Templo Ahogado (en el pantano, en tus pies)", "topos:admin/construir/templo"),
    ("Semana 2: entrada y reja del Templo, Guardián, reiniciar", "topos:admin/templo/"),
    ("Semana 2: la Madre del Pantano (iniciar o cancelar)", "topos:admin/jefe/madre"),
    ("Semana 2: ir al Templo", "topos:admin/construir/ir_templo"),
    ("Semana 2: cancelar una obra", "topos:admin/construir/cancelar_"),
    ("Día 11: habilitar armadura de Marea", "topos:admin/habilitar_marea"),
    ("Marea viva: abrir / cerrar (pruebas)", "topos:admin/marea_viva/"),
]
fn(C, "admin/ayuda", [f'tellraw @s [{PREFIX},{txt("Funciones de admin (clic para escribirlas):", "gold")}]'] + [
    f'tellraw @s {{text:"  • {t}",color:"aqua",click_event:{{action:"suggest_command",command:"/function {c}"}}}}'
    for t, c in AYUDA])

# --- NPCs ------------------------------------------------------------------
NPC_BASE = "NoAI:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b,CustomNameVisible:1b"
fn(C, "npc/cartografo/aparecer", [
    "kill @e[tag=topos_cartografo,distance=..3]",
    f'summon minecraft:villager ~ ~ ~ {{{NPC_BASE},CustomName:{txt("El Cartógrafo", "gold", bold=True)},'
    'Tags:["topos_npc","topos_cartografo"],Offers:{Recipes:[]},'
    'VillagerData:{type:"minecraft:plains",profession:"minecraft:cartographer",level:5}}',
    "team join topos_npc @e[tag=topos_cartografo,distance=..1]",
    "function topos:npc/cartografo/ofertas",
    'summon minecraft:text_display ~ ~2.8 ~ {Tags:["topos_npc","topos_cartografo"],billboard:"center",'
    'text:[{text:"✦ El Cartógrafo ✦",color:"gold",bold:true},{text:"\\nEl Diario está en el cofre que brilla",color:"gray",bold:false}],'
    'background:1073741824,shadow:1b}',
])
js(C, "data/topos/advancement/npc/cartografo.json", {
    "criteria": {"hablar": {"trigger": "minecraft:player_interacted_with_entity",
                            "conditions": {"entity": {"type": "minecraft:entity_properties", "entity": "this", "predicate": {"nbt": "{Tags:[\"topos_cartografo\"]}"}}}}},
    "rewards": {"function": "topos:npc/cartografo/hablar"},
})
fn(C, "npc/cartografo/hablar", [
    "advancement revoke @s only topos:npc/cartografo",
    "# El Diario ya no se comercia: está en el cofre de la Torre del Cartógrafo",
    "function topos:npc/cartografo/ofertas",
    'tellraw @s [{text:"El Cartógrafo: ",color:"gold"},{text:"¡Ey! Tu Diario está en el cofre que brilla, aquí al fondo de mi torre.",color:"yellow"}]',
    "execute at @e[type=minecraft:villager,tag=topos_cartografo,limit=1,sort=nearest] run particle minecraft:enchant ~ ~1.6 ~ 0.5 0.6 0.5 1 40",
])
fn(C, "npc/cartografo/progreso", [
    f'tellraw @s [{{text:"El Cartógrafo: ",color:"gold"}},{{text:"Hierro ",color:"gray"}},'
    f'{{score:{{name:"#hierro",objective:"topos"}}}},{{text:"/64 · Placas ",color:"gray"}},'
    f'{{score:{{name:"#placas",objective:"topos"}}}},{{text:"/3",color:"gray"}}]',
])


def dialog(name, title, paragraphs, boton="Entendido"):
    js(C, f"data/topos/dialog/cartografo/{name}.json", {
        "type": "minecraft:notice",
        "title": {"text": title, "color": "gold"},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": p}} for p in paragraphs],
        "action": {"label": {"text": boton}},
    })


dialog("antes", "El Cartógrafo", [
    "¡Ey! Llegaste temprano, ja.",
    "Esto arranca el lunes 14 de diciembre. Mientras tanto, ve calentando el pico.",
])
dialog("acto1", "El Cartógrafo · Acto I", [
    "¡Qué onda, monkeys! Bienvenidos a Topolandia. Debajo del valle hay un montón de túneles viejos, y allá en lo más hondo se abrió la Grieta.",
    "Cada noche la corrupción sube otro poquito. Lo único que la cierra es la Llave de Topos... que está partida en tres pedazos, cómo no.",
    "El primero lo tiene el Capataz Hueco, al fondo de las Minas Olvidadas.",
    "Primero armamos el Campamento al pie de la montaña. Después junten 64 lingotes de hierro para arreglar el ascensor de la Bocamina: con eso se abre el Pozo de Bajada.",
    "Abajo hay tres placas: una en una capilla escondida en las galerías, otra en la sala del depósito y la tercera la tiene el Fundidor, en la fosa. Llévenlas a la Puerta Sellada.",
])
dialog("acto1_minas", "El Cartógrafo · Las Minas", [
    "¡La Puerta Sellada ya está abierta! Bajen juntos y bien equipados, no se me pongan creativos.",
    "Atrás espera el Capataz Hueco. Sabe que ustedes son varios, así que va a cambiar de táctica tres veces.",
    "Y ojo con el techo: las vigas están podridas y la grava cae sin avisar.",
])
dialog("acto1_fin", "El Cartógrafo · Fragmento de Piedra", [
    "¡LO LOGRARON! El Fragmento de Piedra es nuestro. Qué equipo, de verdad.",
    "Pero ni se relajen tanto: la corrupción ya llegó al pantano. Pronto viene alguien del sur que conoce el camino al Templo Ahogado.",
], "¡Nos vemos!")

_TR_NUCLEO = [
    trade('{id:"minecraft:oxidized_copper",count:4}', stack_snbt("nucleo"), cost("engranaje", 1)),
    trade('{id:"minecraft:waxed_oxidized_copper",count:4}', stack_snbt("nucleo"), cost("engranaje", 1)),
]
_TR_COBRE = [
    trade(cost("nucleo", SETS["cobre"]["precio"][i]), stack_snbt(f"cobre_{p[0]}"), f'{{id:"minecraft:netherite_{p[1]}",count:1}}')
    for i, p in enumerate(PIEZAS)
] + [
    trade(cost("nucleo", h[5]), stack_snbt(f"cobre_{k}"), f'{{id:"minecraft:netherite_{h[0]}",count:1}}')
    for k, h in HERRAMIENTAS_COBRE.items()
]


def _calderero(trades):
    return [
        "kill @e[tag=topos_calderero,distance=..3]",
        f'summon minecraft:villager ~ ~ ~ {{{NPC_BASE},CustomName:{txt("El Calderero", "#E0884A", bold=True)},'
        'Tags:["topos_npc","topos_calderero"],'
        'VillagerData:{type:"minecraft:plains",profession:"minecraft:armorer",level:5},'
        "Offers:{Recipes:[" + ",".join(trades) + "]}}",
        "team join topos_npc @e[tag=topos_calderero,distance=..1]",
        "particle minecraft:wax_off ~ ~1 ~ 0.5 1 0.5 0 30",
    ]


fn(C, "npc/calderero/aparecer", [
    "# Antes del día 3 solo cambia núcleos (farmeo); la armadura de Cobre Cargado se habilita con admin/habilitar_cobre",
    "execute if score #cobre_ok topos matches 1 run return run function topos:npc/calderero/aparecer_completo",
    "function topos:npc/calderero/aparecer_basico",
])
fn(C, "npc/calderero/aparecer_basico", _calderero(_TR_NUCLEO))
fn(C, "npc/calderero/aparecer_completo", _calderero(_TR_NUCLEO + _TR_COBRE))
fn(C, "admin/habilitar_cobre", [
    "# Día 3: el Calderero empieza a forjar la armadura de Cobre Cargado",
    "scoreboard players set #cobre_ok topos 1",
    "execute as @e[type=minecraft:villager,tag=topos_calderero] at @s run function topos:npc/calderero/aparecer_completo",
    "title @a title {text:\"Cobre Cargado\",color:\"#E0884A\"}",
    'title @a subtitle {text:"El Calderero ya forja armadura, espada y pico",color:"gray"}',
    "execute as @a at @s run playsound minecraft:block.anvil.use master @s ~ ~ ~ 1 0.8",
])
fn(C, "admin/deshabilitar_cobre", [
    "scoreboard players set #cobre_ok topos 0",
    "execute as @e[type=minecraft:villager,tag=topos_calderero] at @s run function topos:npc/calderero/aparecer_basico",
    msg("@s", "Armadura de Cobre Cargado deshabilitada (el Calderero solo cambia núcleos).", "green"),
])

# --- La Pescadora (semana 2, v0.10.3) ----------------------------------------
# Días 8 a 10 solo prensa Perlas en Núcleos de Mar (sin pescado: rompería el espejo de Perlas del grupo).
# Desde el día 11 forja la armadura, la espada y el pico de Marea: Núcleos de Mar + la misma pieza de Cobre Cargado.
_TR_PERLA = [trade(cost("perla_abisal", 5), stack_snbt("nucleo_mar"))]
_TR_MAREA = [
    trade(cost("nucleo_mar", SETS["marea"]["precio"][i]), stack_snbt(f"marea_{p[0]}"), cost(f"cobre_{p[0]}", 1))
    for i, p in enumerate(PIEZAS)
] + [
    trade(cost("nucleo_mar", h[5]), stack_snbt(f"marea_{k}"), cost(f"cobre_{k}", 1))
    for k, h in HERRAMIENTAS_MAREA.items()
]


def _pescadora(trades):
    return [
        "kill @e[tag=topos_pescadora,distance=..3]",
        f'summon minecraft:villager ~ ~ ~ {{{NPC_BASE},CustomName:{txt("La Pescadora", "#3FB8AF", bold=True)},'
        'Tags:["topos_npc","topos_pescadora"],'
        'VillagerData:{type:"minecraft:swamp",profession:"minecraft:fisherman",level:5},'
        "Offers:{Recipes:[" + ",".join(trades) + "]}}",
        "team join topos_npc @e[tag=topos_pescadora,distance=..1]",
        "particle minecraft:dripping_water ~ ~1.5 ~ 0.5 0.6 0.5 0 30",
    ]


fn(C, "npc/pescadora/aparecer", [
    "execute if score #marea_ok topos matches 1 run return run function topos:npc/pescadora/aparecer_completo",
    "function topos:npc/pescadora/aparecer_basico",
])
fn(C, "npc/pescadora/aparecer_basico", _pescadora(_TR_PERLA))
fn(C, "npc/pescadora/aparecer_completo", _pescadora(_TR_PERLA + _TR_MAREA))
fn(C, "admin/habilitar_marea", [
    "# Día 11: la Pescadora forja la armadura de Marea",
    "scoreboard players set #marea_ok topos 1",
    "execute as @e[type=minecraft:villager,tag=topos_pescadora] at @s run function topos:npc/pescadora/aparecer_completo",
    'title @a title {text:"Marea",color:"#3FB8AF"}',
    'title @a subtitle {text:"La Pescadora ya forja la armadura de Marea",color:"gray"}',
    "execute as @a at @s run playsound minecraft:item.trident.return master @s ~ ~ ~ 1 0.8",
])
fn(C, "admin/deshabilitar_marea", [
    "scoreboard players set #marea_ok topos 0",
    "execute as @e[type=minecraft:villager,tag=topos_pescadora] at @s run function topos:npc/pescadora/aparecer_basico",
    msg("@s", "Armadura de Marea deshabilitada (la Pescadora solo prensa Perlas en Núcleos de Mar).", "green"),
])

# --- Campamento del spawn (se construye por código, ver campamento.py) -----------------
import campamento as CAMP  # noqa: E402

# --- Ajuste al terreno real ------------------------------------------------------------------
# Las obras (Campamento, montaña de las Minas) se adaptan al terreno del servidor:
#  1) medir: la altura del origen pasa a ser la MEDIANA del suelo real en el área (sonda + histograma);
#  2) costura: cada columna de una franja alrededor de la obra se lleva de la altura del borde de la
#     obra a la del terreno real con una curva suave (rellena con tierra o rebaja la loma), quita los
#     árboles cortados y vuelve a poner pasto, flores y algún árbol.
SONDA = "@e[type=minecraft:marker,tag=topos_sonda,limit=1]"
fn(C, "terreno/preparar", [
    "# Corre en el origen de la obra: limpia el histograma y deja la sonda",
    "scoreboard players reset * topos_alt",
    "scoreboard players set #n topos 0",
    "kill @e[type=minecraft:marker,tag=topos_sonda]",
    'summon minecraft:marker ~ ~ ~ {Tags:["topos_sonda"]}',
])
fn(C, "terreno/muestra", [
    "# Corre posicionado sobre el suelo real (positioned over motion_blocking_no_leaves)",
    f"tp {SONDA} ~ ~ ~",
    f"execute store result storage topos:terreno y int 1 run data get entity {SONDA} Pos[1]",
    "function topos:terreno/contar with storage topos:terreno",
    "scoreboard players add #n topos 1",
])
fn(C, "terreno/contar", ["$scoreboard players add #a$(y) topos_alt 1"])
fn(C, "terreno/mediana", [
    "# Deja en #oy la mediana de las alturas medidas",
    "scoreboard players operation #mit topos = #n topos",
    "scoreboard players operation #mit topos /= #2 topos",
    "scoreboard players set #acc topos 0",
    "scoreboard players set #oy topos -64",
    "data modify storage topos:terreno y set value -64",
    "function topos:terreno/mediana_paso with storage topos:terreno",
])
fn(C, "terreno/mediana_paso", [
    "$execute if score #a$(y) topos_alt matches 1.. run scoreboard players operation #acc topos += #a$(y) topos_alt",
    "execute if score #acc topos > #mit topos run return 1",
    "execute if score #oy topos matches 320.. run return 0",
    "scoreboard players add #oy topos 1",
    "execute store result storage topos:terreno y int 1 run scoreboard players get #oy topos",
    "function topos:terreno/mediana_paso with storage topos:terreno",
])
fn(C, "terreno/col", [
    "# Corre en el origen de la obra (#oy = su Y). x z: columna relativa; he: altura del borde (primer aire,",
    "# relativa); w: 0 = como el borde .. 1000 = como el terreno real; c: 1 si es camino.",
    "$data merge storage topos:terreno {x:$(x),z:$(z),c:$(c)}",
    "# Árboles de la columna fuera (si no, quedan troncos cortados)",
    "$fill ~$(x) ~-20 ~$(z) ~$(x) ~60 ~$(z) minecraft:air replace #minecraft:logs",
    "$fill ~$(x) ~-20 ~$(z) ~$(x) ~60 ~$(z) minecraft:air replace #minecraft:leaves",
    f"$execute positioned ~$(x) ~ ~$(z) positioned over motion_blocking_no_leaves run tp {SONDA} ~ ~ ~",
    f"execute store result score #hr topos run data get entity {SONDA} Pos[1]",
    "scoreboard players operation #hr topos -= #oy topos",
    "$scoreboard players set #h topos $(he)",
    "scoreboard players operation #d topos = #hr topos",
    "scoreboard players operation #d topos -= #h topos",
    "$scoreboard players set #w topos $(w)",
    "scoreboard players operation #d topos *= #w topos",
    "scoreboard players operation #d topos /= #1000 topos",
    "scoreboard players operation #h topos += #d topos",
    "execute store result storage topos:terreno h int 1 run scoreboard players get #h topos",
    "execute store result storage topos:terreno hr int 1 run scoreboard players get #hr topos",
    "scoreboard players operation #g topos = #h topos",
    "scoreboard players remove #g topos 1",
    "execute store result storage topos:terreno g int 1 run scoreboard players get #g topos",
    "scoreboard players remove #g topos 1",
    "execute store result storage topos:terreno g2 int 1 run scoreboard players get #g topos",
    "scoreboard players operation #h2 topos = #h topos",
    "scoreboard players add #h2 topos 2",
    "execute store result storage topos:terreno h2 int 1 run scoreboard players get #h2 topos",
    "execute if score #hr topos > #h topos run function topos:terreno/cortar with storage topos:terreno",
    "execute if score #hr topos < #h topos run function topos:terreno/rellenar with storage topos:terreno",
    "execute if data storage topos:terreno {c:1} run return run function topos:terreno/camino with storage topos:terreno",
    "execute unless score #hr topos = #h topos run function topos:terreno/decorar with storage topos:terreno",
])
fn(C, "terreno/cortar", [
    "# La loma real está más alta: se rebaja y queda pasto arriba",
    "$fill ~$(x) ~$(h) ~$(z) ~$(x) ~$(hr) ~$(z) minecraft:air",
    "$setblock ~$(x) ~$(g) ~$(z) minecraft:grass_block",
    "$setblock ~$(x) ~$(g2) ~$(z) minecraft:dirt",
])
fn(C, "terreno/rellenar", [
    "# El terreno real está más bajo: rampa de tierra con pasto",
    "$fill ~$(x) ~$(hr) ~$(z) ~$(x) ~$(g2) ~$(z) minecraft:dirt",
    "$setblock ~$(x) ~$(g) ~$(z) minecraft:grass_block",
])
fn(C, "terreno/camino", [
    "$setblock ~$(x) ~$(g) ~$(z) minecraft:coarse_dirt",
    "$fill ~$(x) ~$(h) ~$(z) ~$(x) ~$(h2) ~$(z) minecraft:air",
])
fn(C, "terreno/decorar", [
    "execute store result score #r topos run random value 1..100",
    "$execute if score #r topos matches 1..24 run setblock ~$(x) ~$(h) ~$(z) minecraft:short_grass",
    "$execute if score #r topos matches 25..26 run setblock ~$(x) ~$(h) ~$(z) minecraft:poppy",
    "$execute if score #r topos matches 27..28 run setblock ~$(x) ~$(h) ~$(z) minecraft:dandelion",
    "$execute if score #r topos matches 29 run setblock ~$(x) ~$(h) ~$(z) minecraft:fern",
    "$execute if score #r topos matches 30 run place feature $(a) ~$(x) ~$(h) ~$(z)",
])


def terreno_muestras(radio_min, radio_max, paso, esc_z=1.0):
    """Puntos (x, z) en una rejilla dentro del anillo, para medir la altura del suelo."""
    out = []
    for x in range(-radio_max, radio_max + 1, paso):
        for z in range(-radio_max, radio_max + 1, paso):
            if radio_min <= math.hypot(x, z * esc_z) <= radio_max:
                out.append((x, z))
    return out


def terreno_medir_cmds(origen, muestras):
    return ([f"execute at {origen} run function topos:terreno/preparar"]
            + [f"execute at {origen} positioned ~{x} ~ ~{z} positioned over motion_blocking_no_leaves run function topos:terreno/muestra"
               for (x, z) in muestras]
            + ["function topos:terreno/mediana"])


def terreno_costura(ns, origen, columnas, arbol, siguiente, por_paso=180, pack=None):
    """Crea <ns>/costura/cNNN con las columnas (x, z, he, w, c); la última agenda `siguiente`."""
    grupos = [columnas[i:i + por_paso] for i in range(0, len(columnas), por_paso)]
    for i, g in enumerate(grupos):
        sig = (f"schedule function topos:{ns}/costura/c{i + 1:03d} 3t replace" if i + 1 < len(grupos)
               else f"schedule function {siguiente} 3t replace")
        cab = [f"execute unless entity {origen} run return 0",
               f'data modify storage topos:terreno a set value "{arbol}"',
               f"execute store result score #oy topos run data get entity {origen} Pos[1]"]
        fn(pack or C, f"{ns}/costura/c{i:03d}", cab + [
            f"execute at {origen} run function topos:terreno/col {{x:{x},z:{z},he:{he},w:{w},c:{c}}}"
            for (x, z, he, w, c) in g] + [sig])
    return len(grupos)

CAMP_ORIGEN = "@e[type=minecraft:marker,tag=topos_camp_origen,limit=1]"
_mx, _my, _mz = CAMP.MUELLE
fn(C, "npc/pescadora/al_muelle", [
    "# Se pone sola en la punta del muelle del estanque del Campamento, mirando a la orilla",
    "kill @e[tag=topos_pescadora]",
    f"execute unless entity {CAMP_ORIGEN} run return run "
    + msg("@s", "No hay Campamento: la Pescadora vive en el muelle del estanque (admin/construir/campamento).", "red"),
    f"execute at {CAMP_ORIGEN} positioned ~{_mx + 0.5} ~{_my} ~{_mz + 0.5} run function topos:npc/pescadora/aparecer",
    f"execute at {CAMP_ORIGEN} positioned ~{_mx + 0.5} ~{_my} ~{_mz + 0.5} as @e[type=minecraft:villager,tag=topos_pescadora,distance=..1] run tp @s ~ ~ ~ 90 0",
])
_camp_pasos = CAMP.construir()
_BASU_MARCAS = [
    "# Quita los basureros viejos del Campamento (ahora solo hay en el casino)",
    f"execute at {CAMP_ORIGEN} positioned ~{CAMP.CASINO[0]} ~ ~{CAMP.CASINO[1]} as @e[type=minecraft:marker,tag=topos_basurero,distance=16..] at @s if block ~ ~ ~ minecraft:hopper run setblock ~ ~ ~ minecraft:air",
    "kill @e[type=minecraft:marker,tag=topos_basurero]"] + [
    f'execute at {CAMP_ORIGEN} run summon minecraft:marker ~{x + 0.5} ~{y} ~{z + 0.5} {{Tags:["topos_ancla_camp","topos_basurero"]}}'
    for (x, y, z) in CAMP.BASUREROS_XYZ]
for _i, _cmds in enumerate(_camp_pasos):
    _sig = ([f"schedule function topos:campamento/construir/p{_i + 1} 5t replace"] if _i + 1 < len(_camp_pasos)
            else ["schedule function topos:campamento/construir/fin 5t replace"])
    fn(C, f"campamento/construir/p{_i}", [f"execute at {CAMP_ORIGEN} run {c}" for c in _cmds] + _sig)
_CAMP_FL = CAMP.RT + CAMP.COSTURA_ANCHO + 2
_N_CAMP_COST = terreno_costura("campamento", CAMP_ORIGEN, [(x, z, he, w, 0) for (x, z, he, w) in CAMP.COSTURA],
                               "minecraft:oak", "topos:campamento/construir/p0")
fn(C, "campamento/construir/medir", [
    "# Pone el origen a la altura mediana del suelo real (así se rellena y se corta lo mínimo)",
    f"execute unless entity {CAMP_ORIGEN} run return 0",
] + terreno_medir_cmds(CAMP_ORIGEN, terreno_muestras(0, CAMP.RT, 6)) + [
    f"execute as {CAMP_ORIGEN} store result entity @s Pos[1] double 1 run scoreboard players get #oy topos",
    f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Suelo del Campamento: Y=",color:"gold"}},{{score:{{name:"#oy",objective:"topos"}},color:"aqua"}},{{text:" (mediana de ",color:"gold"}},{{score:{{name:"#n",objective:"topos"}},color:"aqua"}},{{text:" puntos)",color:"gold"}}]',
    "# Primero la costura (quita árboles del borde y une con el terreno), después el Campamento",
    "schedule function topos:campamento/costura/c000 5t replace",
])
_sx, _sy, _sz = CAMP.SPAWN
fn(C, "campamento/construir/fin", [
    f"execute at {CAMP_ORIGEN} run kill @e[type=minecraft:item,distance=..{CAMP.RT + 12}]",
    f"execute at {CAMP_ORIGEN} run forceload remove ~-{_CAMP_FL} ~-{_CAMP_FL} ~{_CAMP_FL} ~{_CAMP_FL}",
    "kill @e[type=minecraft:marker,tag=topos_sonda]",
    "kill @e[type=minecraft:marker,tag=topos_a_cartografo]",
    "kill @e[type=minecraft:marker,tag=topos_a_calderero]",
    "kill @e[type=minecraft:marker,tag=topos_a_spawn]",
    "kill @e[type=minecraft:marker,tag=topos_a_cajero]",
    "kill @e[type=minecraft:marker,tag=topos_a_buzon]",
    "kill @e[type=minecraft:marker,tag=topos_camp_zona]",
] + _BASU_MARCAS + [f'execute at {CAMP_ORIGEN} run summon minecraft:marker ~{x + 0.5} ~{y} ~{z + 0.5} {{Tags:["topos_ancla_camp","topos_camp_zona","topos_camp_zr{r}"]}}'
     for (x, y, z, r) in CAMP.ZONAS] + [f'execute at {CAMP_ORIGEN} run summon minecraft:marker ~{x + 0.5} ~{y} ~{z + 0.5} {{Tags:["topos_ancla_camp","topos_a_{n}"]}}'
     for n, (x, y, z) in CAMP.ANCLAS.items()] + [
    f'execute at {CAMP_ORIGEN} run summon minecraft:marker ~{_sx + 0.5} ~{_sy} ~{_sz + 0.5} {{Tags:["topos_ancla_camp","topos_a_spawn"]}}',
    f"execute at {CAMP_ORIGEN} run setworldspawn ~{_sx} ~{_sy} ~{_sz}",
    "# Sin aldeanos: el Cartógrafo y el cofre del Diario llegan el día 1 (admin/dia/1), el casino abre el día 2",
    "kill @e[tag=topos_cartografo]",
    "kill @e[tag=topos_buzon]",
    "execute if score #dia topos matches 1.. at @e[type=minecraft:marker,tag=topos_a_cartografo,limit=1] run function topos:npc/cartografo/aparecer",
    "execute if score #dia topos matches 1.. at @e[type=minecraft:marker,tag=topos_a_cartografo,limit=1] as @e[type=minecraft:villager,tag=topos_cartografo,distance=..1] run tp @s ~ ~ ~ 0 0",
    "execute if score #dia topos matches 1.. at @e[type=minecraft:marker,tag=topos_a_buzon,limit=1] run function topos:buzon/aparecer",
    "# El Calderero solo se queda si ya llegó (día 2 en adelante)",
    "kill @e[tag=topos_calderero]",
    "execute if score #dia topos matches 2.. at @e[type=minecraft:marker,tag=topos_a_calderero,limit=1] run function topos:npc/calderero/aparecer",
    "execute if score #dia topos matches 2.. at @e[type=minecraft:marker,tag=topos_a_calderero,limit=1] as @e[type=minecraft:villager,tag=topos_calderero,distance=..1] run tp @s ~ ~ ~ 0 0",
    "execute if score #dia topos matches 8.. run function topos:npc/pescadora/al_muelle",
    "function topos:casino/colocar",
    "execute if score #dia topos matches 2.. run function topos:casino/abrir",
    "execute unless score #dia topos matches 2.. run function topos:casino/cerrar",
    "scoreboard players set #camp_obra topos 0",
    msg("@a[gamemode=creative]", "Campamento listo. El spawn del mundo quedó junto a la puerta sur, frente al tablón.", "green"),
])
fn(C, "admin/construir/campamento", [
    f"# Construye el Campamento de Topolandia y su entorno ({2 * CAMP.RT + 1}x{2 * CAMP.RT + 1}) con centro en tus pies. Párate en terreno más o menos plano.",
    "# Si quedó una obra a medias, se cancela y se empieza de nuevo",
] + [f"schedule clear topos:campamento/construir/p{_i}" for _i in range(len(_camp_pasos))] + [
    f"schedule clear topos:campamento/costura/c{_i:03d}" for _i in range(_N_CAMP_COST)] + [
    "schedule clear topos:campamento/construir/medir",
    "schedule clear topos:campamento/construir/fin",
    "kill @e[type=minecraft:marker,tag=topos_camp_origen]",
    'execute align xyz run summon minecraft:marker ~ ~ ~ {Tags:["topos_camp_origen"]}',
    f"execute at {CAMP_ORIGEN} run forceload add ~-{_CAMP_FL} ~-{_CAMP_FL} ~{_CAMP_FL} ~{_CAMP_FL}",
    "scoreboard players set #camp_obra topos 1",
    msg("@s", "Construyendo el Campamento y su entorno... (unos 30 segundos, no te muevas). Se ajusta solo a la altura del terreno.", "gold"),
    "schedule function topos:campamento/construir/medir 40t replace",
])
fn(C, "admin/construir/ir_campamento", [f"tp @s {CAMP_ORIGEN}"])

# --- Casino ------------------------------------------------------------
# Tragamonedas: 1 Ficha de oro por tirada. Siempre hay premio. Cada tirada sale 3/3 (premio
# completo) o 2/3 (premio a medias). Cada categoría sortea entre varios premios. Sobre 1000:
#   (v0.9.2: cantidades en punto medio y lo mejor mucho más raro, para no romper la progresión)
#   minerales 3/3 300 · 2/3 180 | metales 3/3 190 · 2/3 130        (común 80 %)
#   libro encantado 3/3 70 · objeto de hierro encantado 2/3 60      (medio 13 %)
#   comida dorada 3/3 25 · 2/3 30 | tótem 3/3 5 · 2/3 3 diamantes 6  (raro 6.6 %)
#   épico 2/3 manzana de Notch + 1 fragmento de netherita 3 · 3/3 Núcleo 1 (0.4 %)
CASINO_TABLA = [  # (código, límite acumulado)
    (1, 300), (2, 480), (3, 670), (4, 800), (5, 870), (6, 930),
    (7, 955), (8, 985), (9, 990), (10, 996), (12, 999), (11, 1000)]
SIMBOLOS = ["minecraft:coal", "minecraft:iron_ingot", "minecraft:enchanted_book", "minecraft:golden_apple",
            "minecraft:totem_of_undying", "minecraft:echo_shard"]
GANADOR = "@a[tag=topos_ganador,limit=1]"
LIBROS = ['"minecraft:mending":1', '"minecraft:unbreaking":3', '"minecraft:efficiency":4', '"minecraft:fortune":2',
          '"minecraft:looting":2', '"minecraft:protection":3', '"minecraft:sharpness":4', '"minecraft:feather_falling":4',
          '"minecraft:silk_touch":1', '"minecraft:power":4', '"minecraft:respiration":3', '"minecraft:depth_strider":3',
          '"minecraft:infinity":1', '"minecraft:thorns":3', '"minecraft:sweeping_edge":3', '"minecraft:swift_sneak":2']
OBJETOS = [  # hierro con encantamientos medios (nada de diamante)
    'minecraft:iron_pickaxe[enchantments={"minecraft:efficiency":3,"minecraft:unbreaking":2}]',
    'minecraft:iron_sword[enchantments={"minecraft:sharpness":3,"minecraft:unbreaking":2}]',
    'minecraft:iron_axe[enchantments={"minecraft:efficiency":3,"minecraft:unbreaking":2}]',
    'minecraft:iron_helmet[enchantments={"minecraft:protection":2,"minecraft:respiration":1}]',
    'minecraft:iron_chestplate[enchantments={"minecraft:protection":2,"minecraft:unbreaking":2}]',
    'minecraft:iron_leggings[enchantments={"minecraft:protection":2,"minecraft:unbreaking":2}]',
    'minecraft:iron_boots[enchantments={"minecraft:feather_falling":2,"minecraft:protection":2}]',
    'minecraft:bow[enchantments={"minecraft:power":3,"minecraft:unbreaking":2}]',
    'minecraft:crossbow[enchantments={"minecraft:quick_charge":2,"minecraft:piercing":2}]',
    'minecraft:fishing_rod[enchantments={"minecraft:luck_of_the_sea":2,"minecraft:lure":2}]',
]
_CAS_FICHA = '*[minecraft:custom_data~{topos:"ficha"}]'

tag_fn(C, "minecraft", "tick", ["topos:campamento/proteger", "topos:casino/tick"])
fn(C, "casino/load", [
    "scoreboard objectives add casino dummy",
    "scoreboard objectives add casino_id dummy",
    "scoreboard objectives add casino_t dummy",
    "scoreboard objectives add casino_res dummy",
    "scoreboard objectives add casino_dir dummy",
    "scoreboard objectives add casino_pid dummy",
    "scoreboard players set #3 casino 3",
    "scoreboard players set #6 casino 6",
])
js(C, "data/topos/advancement/casino/palanca.json", {
    "criteria": {"palanca": {"trigger": "minecraft:player_interacted_with_entity",
                             "conditions": {"entity": {"type": "minecraft:entity_properties", "entity": "this",
                                                       "predicate": {"nbt": "{Tags:[\"topos_slot\"]}"}}}}},
    "rewards": {"function": "topos:casino/palanca"},
})
fn(C, "casino/palanca", [
    "advancement revoke @s only topos:casino/palanca",
    "tag @s add topos_click",
    "execute as @e[type=minecraft:interaction,tag=topos_slot,distance=..8] at @s if function topos:casino/es_mio run function topos:casino/intentar",
    "tag @s remove topos_click",
])
fn(C, "casino/es_mio", [
    "execute on target if entity @s[tag=topos_click] run return 1",
    "return 0",
])
fn(C, "casino/intentar", [
    "# Corre como la palanca (interaction) que tocó el jugador marcado topos_click",
    "data remove entity @s interaction",
    'execute if score @s casino_t matches 1.. run return run title @a[tag=topos_click] actionbar {text:"Paciencia, que esta máquina sigue girando...",color:"gray"}',
    f"execute store result score #f casino run clear @a[tag=topos_click,limit=1] {_CAS_FICHA} 0",
    "execute if score #f casino matches 0 run return run function topos:casino/sin_ficha",
    f"clear @a[tag=topos_click,limit=1] {_CAS_FICHA} 1",
    "# Cada jugador tiene un número (casino_pid); la máquina recuerda de quién es la tirada.",
    "# Así un jugador puede tener varias máquinas girando a la vez.",
    "execute unless score @a[tag=topos_click,limit=1] casino_pid matches 1.. run scoreboard players add #sig casino_pid 1",
    "execute unless score @a[tag=topos_click,limit=1] casino_pid matches 1.. run scoreboard players operation @a[tag=topos_click] casino_pid = #sig casino_pid",
    "scoreboard players operation @s casino_pid = @a[tag=topos_click,limit=1] casino_pid",
    "execute store result score #r casino run random value 1..1000",
] + [f"execute if score #r casino matches {lo}..{hi} run scoreboard players set @s casino_res {c}"
     for (c, hi), lo in zip(CASINO_TABLA, [1] + [h + 1 for _, h in CASINO_TABLA[:-1]])] + [
    "scoreboard players set @s casino_t 70",
    "execute if score @s casino_dir matches 0 run setblock ~ ~ ~ minecraft:lever[face=wall,facing=south,powered=true]",
    "execute if score @s casino_dir matches 1 run setblock ~ ~ ~ minecraft:lever[face=wall,facing=north,powered=true]",
    "playsound minecraft:block.lever.click block @a[distance=..12] ~ ~ ~ 1 0.8",
    "playsound minecraft:block.chain.place block @a[distance=..12] ~ ~ ~ 1 0.6",
])
fn(C, "casino/sin_ficha", [
    'title @a[tag=topos_click] actionbar {text:"¡Te falta una Ficha de oro! El Cajero te da 3 por 1 diamante",color:"red"}',
    "execute as @a[tag=topos_click] at @s run playsound minecraft:block.note_block.bass master @s ~ ~ ~ 1 0.6",
])
fn(C, "casino/tick", [
    "execute as @e[type=minecraft:interaction,tag=topos_slot,scores={casino_t=1..}] at @s run function topos:casino/maquina",
])
fn(C, "casino/maquina", [
    "scoreboard players remove @s casino_t 1",
    "scoreboard players operation #m casino_id = @s casino_id",
    "scoreboard players operation #res casino = @s casino_res",
    "# símbolo de la categoría (1..6); el tercer rodillo cambia si salió 2/3",
    "scoreboard players operation #sym casino = #res casino",
    "scoreboard players add #sym casino 1",
    "scoreboard players operation #sym casino /= #2 topos",
    "scoreboard players operation #medio casino = #res casino",
    "scoreboard players operation #medio casino %= #2 topos",
    "execute if score #res casino matches 11 run scoreboard players set #medio casino 1",
    "execute if score #res casino matches 12 run scoreboard players set #medio casino 0",
    "scoreboard players operation #sym3 casino = #sym casino",
    "execute if score #medio casino matches 0 run scoreboard players operation #sym3 casino %= #6 casino",
    "execute if score #medio casino matches 0 run scoreboard players add #sym3 casino 1",
    "scoreboard players operation #mod casino = @s casino_t",
    "scoreboard players operation #mod casino %= #3 casino",
    "execute if score #mod casino matches 0 if score @s casino_t matches 19.. run playsound minecraft:block.note_block.hat block @a[distance=..12] ~ ~ ~ 0.5 1.6",
    "execute if score #mod casino matches 0 if score @s casino_t matches 47.. as @e[type=minecraft:item_display,tag=topos_r1,distance=..5] if score @s casino_id = #m casino_id run function topos:casino/azar",
    "execute if score #mod casino matches 0 if score @s casino_t matches 33.. as @e[type=minecraft:item_display,tag=topos_r2,distance=..5] if score @s casino_id = #m casino_id run function topos:casino/azar",
    "execute if score #mod casino matches 0 if score @s casino_t matches 19.. as @e[type=minecraft:item_display,tag=topos_r3,distance=..5] if score @s casino_id = #m casino_id run function topos:casino/azar",
    "execute if score @s casino_t matches 46 as @e[type=minecraft:item_display,tag=topos_r1,distance=..5] if score @s casino_id = #m casino_id run function topos:casino/fijar",
    "execute if score @s casino_t matches 32 as @e[type=minecraft:item_display,tag=topos_r2,distance=..5] if score @s casino_id = #m casino_id run function topos:casino/fijar",
    "execute if score @s casino_t matches 18 as @e[type=minecraft:item_display,tag=topos_r3,distance=..5] if score @s casino_id = #m casino_id run function topos:casino/fijar3",
    "execute if score @s casino_t matches 46 run playsound minecraft:block.note_block.bell block @a[distance=..12] ~ ~ ~ 1 1.0",
    "execute if score @s casino_t matches 32 run playsound minecraft:block.note_block.bell block @a[distance=..12] ~ ~ ~ 1 1.2",
    "execute if score @s casino_t matches 18 run playsound minecraft:block.note_block.bell block @a[distance=..12] ~ ~ ~ 1 1.5",
    "execute if score @s casino_t matches 12 run function topos:casino/pagar",
])
fn(C, "casino/azar", ["execute store result score #s casino run random value 1..6"] + [
    f'execute if score #s casino matches {i + 1} run data modify entity @s item set value {{id:"{s}",count:1}}'
    for i, s in enumerate(SIMBOLOS)])
fn(C, "casino/fijar", [
    f'execute if score #sym casino matches {i + 1} run data modify entity @s item set value {{id:"{s}",count:1}}'
    for i, s in enumerate(SIMBOLOS)])
fn(C, "casino/fijar3", [
    f'execute if score #sym3 casino matches {i + 1} run data modify entity @s item set value {{id:"{s}",count:1}}'
    for i, s in enumerate(SIMBOLOS)])
fn(C, "casino/pagar", [
    "execute if score @s casino_dir matches 0 run setblock ~ ~ ~ minecraft:lever[face=wall,facing=south,powered=false]",
    "execute if score @s casino_dir matches 1 run setblock ~ ~ ~ minecraft:lever[face=wall,facing=north,powered=false]",
    "scoreboard players operation #pid casino = @s casino_pid",
    "scoreboard players reset @s casino_pid",
    "execute as @a if score @s casino_pid = #pid casino run tag @s add topos_ganador",
    "# Si el jugador se desconectó, el premio se pierde",
    "execute unless entity @a[tag=topos_ganador] run return 0",
    "# Semana 2 (v0.10.9): desde el día 9, un tercio de los premios de carbón pasan a ser Perlas Abisales",
    "scoreboard players set #pz casino 0",
    "execute if score #dia topos matches 9.. if score #res casino matches 1..2 store result score #pz casino run random value 1..3",
    "execute if score #pz casino matches 1 if score #res casino matches 1 run scoreboard players set #res casino 13",
    "execute if score #pz casino matches 1 if score #res casino matches 2 run scoreboard players set #res casino 14",
    "execute if score #dia topos matches 9.. if score #res casino matches 13 run function topos:casino/premio/perlas",
    "execute if score #dia topos matches 9.. if score #res casino matches 14 run function topos:casino/premio/perlas_medio",
    "execute if score #res casino matches 1 run function topos:casino/premio/carbon",
    "execute if score #res casino matches 2 run function topos:casino/premio/carbon_medio",
    "execute if score #res casino matches 3 run function topos:casino/premio/hierro",
    "execute if score #res casino matches 4 run function topos:casino/premio/hierro_medio",
    "execute if score #res casino matches 5 run function topos:casino/premio/libro",
    "execute if score #res casino matches 6 run function topos:casino/premio/objeto",
    "execute if score #res casino matches 7 run function topos:casino/premio/manzanas",
    "execute if score #res casino matches 8 run function topos:casino/premio/manzanas_medio",
    "execute if score #res casino matches 9 run function topos:casino/premio/totem",
    "execute if score #res casino matches 10 run function topos:casino/premio/diamante",
    "execute if score #res casino matches 11 run function topos:casino/premio/nucleo",
    "execute if score #res casino matches 12 run function topos:casino/premio/notch",
    "tag @a remove topos_ganador",
])


def _cas_aviso(texto, color, sonido, pitch, part):
    return [
        f'title {GANADOR} actionbar {{text:"{texto}",color:"{color}"}}',
        f"playsound {sonido} master @a[distance=..16] ~ ~ ~ 1 {pitch}",
        f"particle {part} ~ ~1 ~ 0.6 0.6 0.6 0.1 25",
    ]


def _cas_cantidad(item, lo, hi):
    return [f'data modify storage topos:casino i set value "{item}"',
            f"execute store result storage topos:casino n int 1 run random value {lo}..{hi}",
            "function topos:casino/dar with storage topos:casino"]


fn(C, "casino/dar", [f"$give {GANADOR} minecraft:$(i) $(n)"])


def _cas_premio(nombre, opciones, color, sonido, pitch, part):
    """Sortea una de las opciones: (comandos, texto). Cada opción es una función aparte."""
    cab = [f"execute store result score #s casino run random value 1..{len(opciones)}"]
    for k, (cmds, texto) in enumerate(opciones, start=1):
        fn(C, f"casino/premio/{nombre}_{k}", cmds + [f'title {GANADOR} actionbar {{text:"{texto}",color:"{color}"}}'])
        cab.append(f"execute if score #s casino matches {k} run function topos:casino/premio/{nombre}_{k}")
    fn(C, f"casino/premio/{nombre}", cab + [f"playsound {sonido} master @a[distance=..16] ~ ~ ~ 1 {pitch}",
                                             f"particle {part} ~ ~1 ~ 0.6 0.6 0.6 0.1 25"])


# Comunes: minerales y metales
_cas_premio("carbon", [
    (_cas_cantidad("coal", 14, 24), "¡3/3! Carbón"),
    (_cas_cantidad("copper_ingot", 14, 24), "¡3/3! Lingotes de cobre"),
    (_cas_cantidad("redstone", 14, 24), "¡3/3! Redstone"),
    (_cas_cantidad("lapis_lazuli", 14, 24), "¡3/3! Lapislázuli"),
    (_cas_cantidad("cooked_beef", 12, 18), "¡3/3! Filetes"),
], "gray", "minecraft:entity.experience_orb.pickup", 1, "minecraft:smoke")
_cas_premio("carbon_medio", [
    (_cas_cantidad("coal", 7, 12), "2/3: un poco de carbón"),
    (_cas_cantidad("copper_ingot", 7, 12), "2/3: un poco de cobre"),
    (_cas_cantidad("redstone", 7, 12), "2/3: un poco de redstone"),
    (_cas_cantidad("lapis_lazuli", 7, 12), "2/3: un poco de lapislázuli"),
    (_cas_cantidad("bread", 8, 12), "2/3: pan"),
], "gray", "minecraft:entity.experience_orb.pickup", 0.8, "minecraft:smoke")
_cas_premio("hierro", [
    (_cas_cantidad("iron_ingot", 7, 12), "¡3/3! Hierro"),
    (_cas_cantidad("gold_ingot", 7, 12), "¡3/3! Oro"),
    (_cas_cantidad("emerald", 5, 10), "¡3/3! Esmeraldas"),
    (_cas_cantidad("experience_bottle", 12, 20), "¡3/3! Frascos de experiencia"),
    (_cas_cantidad("ender_pearl", 3, 5), "¡3/3! Perlas de ender"),
], "white", "minecraft:entity.experience_orb.pickup", 1.2, "minecraft:crit")
_cas_premio("hierro_medio", [
    (_cas_cantidad("iron_ingot", 3, 6), "2/3: un poco de hierro"),
    (_cas_cantidad("gold_ingot", 3, 6), "2/3: un poco de oro"),
    (_cas_cantidad("emerald", 2, 5), "2/3: esmeraldas"),
    (_cas_cantidad("ender_pearl", 2, 2), "2/3: perlas de ender"),
    (_cas_cantidad("experience_bottle", 6, 10), "2/3: frascos de experiencia"),
], "white", "minecraft:entity.experience_orb.pickup", 1, "minecraft:crit")
# Medios: libros (3/3) y objetos encantados (2/3)
_cas_premio("libro", [([f"give {GANADOR} minecraft:enchanted_book[stored_enchantments={{{e}}}]"], "¡3/3! Libro encantado")
                      for e in LIBROS], "aqua", "minecraft:block.enchantment_table.use", 1, "minecraft:enchant")
_cas_premio("objeto", [([f"give {GANADOR} {o}"], "2/3: objeto encantado") for o in OBJETOS],
            "aqua", "minecraft:block.enchantment_table.use", 0.8, "minecraft:enchant")
# Raros: comida dorada, tótem, diamantes
_cas_premio("manzanas", [
    ([f"give {GANADOR} minecraft:golden_apple 5"], "¡3/3! 5 manzanas doradas"),
    ([f"give {GANADOR} minecraft:golden_apple 3", f"give {GANADOR} minecraft:golden_carrot 16"], "¡3/3! Manzanas y zanahorias doradas"),
], "gold", "minecraft:entity.player.levelup", 1, "minecraft:happy_villager")
_cas_premio("manzanas_medio", [
    ([f"give {GANADOR} minecraft:golden_apple 2"], "2/3: 2 manzanas doradas"),
    ([f"give {GANADOR} minecraft:golden_carrot 12"], "2/3: zanahorias doradas"),
    ([f"give {GANADOR} minecraft:ender_pearl 4"], "2/3: 4 perlas de ender"),
], "gold", "minecraft:entity.player.levelup", 0.8, "minecraft:happy_villager")
fn(C, "casino/premio/totem", [f"give {GANADOR} minecraft:totem_of_undying 1"] + _cas_aviso("¡3/3! Tótem de la inmortalidad", "yellow", "minecraft:item.totem.use", 1, "minecraft:totem_of_undying") + [
    f'tellraw @a [{PREFIX},{{selector:"{GANADOR}",color:"aqua"}},{{text:" ganó un Tótem en el Casino. ¡Qué suerte!",color:"yellow"}}]'])
fn(C, "casino/premio/diamante", [f"give {GANADOR} minecraft:diamond 3"] + _cas_aviso("2/3: ¡3 diamantes!", "aqua", "minecraft:entity.player.levelup", 1.3, "minecraft:wax_on") + [
    f'tellraw @a [{PREFIX},{{selector:"{GANADOR}",color:"aqua"}},{{text:" sacó dos tótems: 3 diamantes en el Casino.",color:"aqua"}}]'])
fn(C, "casino/premio/notch", [
    f"give {GANADOR} minecraft:enchanted_golden_apple 1",
    f"give {GANADOR} minecraft:netherite_scrap 1",
] + _cas_aviso("2/3 ÉPICO: manzana de Notch y un fragmento de netherita", "light_purple", "minecraft:ui.toast.challenge_complete", 1.2, "minecraft:totem_of_undying") + [
    f'tellraw @a [{PREFIX},{{selector:"{GANADOR}",color:"aqua"}},{{text:" sacó 2/3 épico: manzana de Notch y un fragmento de netherita.",color:"light_purple"}}]'])
fn(C, "casino/premio/nucleo", [give("nucleo", 1, GANADOR)] + _cas_aviso("¡¡3/3 ÉPICO!! Núcleo de Cobre Cargado", "gold", "minecraft:ui.toast.challenge_complete", 1, "minecraft:totem_of_undying") + [
    "particle minecraft:firework ~ ~2 ~ 1 1 1 0.2 80",
    "playsound minecraft:entity.firework_rocket.twinkle master @a[distance=..30] ~ ~ ~ 1 1",
    f'title @a title {{text:"¡JACKPOT!",color:"gold",bold:true}}',
    f'title @a subtitle [{{selector:"{GANADOR}",color:"aqua"}},{{text:" ganó un Núcleo",color:"gold"}}]',
    f'tellraw @a [{PREFIX},{{selector:"{GANADOR}",color:"aqua"}},{{text:" ¡se sacó un Núcleo de Cobre Cargado en el Casino!",color:"gold"}}]'])

fn(C, "casino/premio/perlas", [give("perla_abisal", 8, GANADOR)] + _cas_aviso("¡3/3 Marea! 8 Perlas Abisales", "dark_aqua", "minecraft:entity.player.levelup", 1.1, "minecraft:bubble_pop") + [
    f'tellraw @a [{PREFIX},{{selector:"{GANADOR}",color:"aqua"}},{{text:" sacó la Marea en el Casino: 8 Perlas Abisales.",color:"dark_aqua"}}]'])
fn(C, "casino/premio/perlas_medio", [give("perla_abisal", 3, GANADOR)] + _cas_aviso("2/3 Marea: 3 Perlas Abisales", "dark_aqua", "minecraft:entity.experience_orb.pickup", 1.1, "minecraft:bubble_pop"))
_m1x, _m1zb, _m1f = CAMP.MAQUINAS[0]
_m1zf = CAMP.maquina_partes(_m1x, _m1zb, _m1f)[1]
fn(C, "casino/rotulo_marea", [
    "# Rótulo 'Marea' sobre la tragamonedas 1 (desde el día 9; lo pone y lo quita semana2/al_cambiar_dia)",
    "kill @e[tag=topos_rotulo_marea]",
    f'execute at {CAMP_ORIGEN} run summon minecraft:text_display ~{_m1x + 2} ~6.6 ~{_m1zf + 0.5} '
    '{text:{text:"≈ Marea ≈",color:"dark_aqua",bold:true},billboard:"center",background:0,'
    'brightness:{sky:15,block:15},Tags:["topos_casino_ent","topos_rotulo_marea"]}',
])

# Cajero
fn(C, "npc/cajero/aparecer", [
    "kill @e[tag=topos_cajero,distance=..3]",
    f'summon minecraft:villager ~ ~ ~ {{{NPC_BASE},CustomName:{txt("El Cajero", "#E0884A", bold=True)},'
    'Tags:["topos_npc","topos_cajero"],'
    'VillagerData:{type:"minecraft:plains",profession:"minecraft:cleric",level:5},'
    "Offers:{Recipes:[" + trade('{id:"minecraft:diamond",count:1}', stack_snbt("ficha", 3)) + "]}}",
    "team join topos_npc @e[tag=topos_cajero,distance=..1]",
    "execute as @e[tag=topos_cajero,distance=..1] run tp @s ~ ~ ~ -90 0",
    "particle minecraft:wax_on ~ ~1 ~ 0.5 1 0.5 0 20",
])

# Entidades de las tragamonedas (rodillos y palanca). Las pone el fin del Campamento o admin/casino/colocar.
_cas_ent = ["kill @e[tag=topos_casino_ent]"]
for _n, (_x0, _zb, _f) in enumerate(CAMP.MAQUINAS, start=1):
    _xl, _zf, _rods = CAMP.maquina_partes(_x0, _zb, _f)
    _cas_ent.append(f'execute at {CAMP_ORIGEN} run summon minecraft:interaction ~{_xl + 0.5} ~1 ~{_zf + 0.5} '
                    f'{{width:0.8f,height:0.8f,response:1b,Tags:["topos_casino_ent","topos_slot","topos_slot_{_n}"]}}')
    for _i in range(3):
        _cas_ent.append(
            f'execute at {CAMP_ORIGEN} run summon minecraft:item_display ~{_rods[_i] + 0.5} ~1.5 ~{_zf + 0.5} '
            f'{{item:{{id:"{SIMBOLOS[(_i + _n) % 6]}",count:1}},billboard:"vertical",'
            'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.7f,0.7f,0.7f]},'
            f'Tags:["topos_casino_ent","topos_rod","topos_r{_i + 1}","topos_slot_{_n}"]}}')
    _cas_ent.append(
        f'execute at {CAMP_ORIGEN} run summon minecraft:item_display ~{_x0 + 2} ~5.8 ~{_zf + 0.5} '
        '{item:{id:"minecraft:gold_nugget",count:1,components:{"minecraft:enchantment_glint_override":true}},'
        'brightness:{sky:15,block:15},'
        'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.9f,0.9f,0.9f]},'
        'Tags:["topos_casino_ent","topos_moneda"]}')
    _cas_ent.append(f"scoreboard players set @e[tag=topos_slot_{_n}] casino_id {_n}")
    _cas_ent.append(f"scoreboard players set @e[tag=topos_slot_{_n},type=minecraft:interaction] casino_t 0")
    _cas_ent.append(f"scoreboard players set @e[tag=topos_slot_{_n},type=minecraft:interaction] casino_dir {0 if _f == 'south' else 1}")
_cas_ent += [
    "kill @e[tag=topos_cajero]",
    "scoreboard players set #giro casino 0",
    "execute if score #dia topos matches 2.. at @e[type=minecraft:marker,tag=topos_a_cajero,limit=1] run function topos:npc/cajero/aparecer",
    "execute if score #dia topos matches 9.. run function topos:casino/rotulo_marea",
]
fn(C, "casino/colocar", _cas_ent)
# Puerta del casino: tapiada con tablones hasta el día 2
_cx2 = CAMP.CASINO_CAJA[1]
_ccz = (CAMP.CASINO_CAJA[2] + CAMP.CASINO_CAJA[3]) // 2
fn(C, "casino/cerrar", [
    "kill @e[tag=topos_cajero]",
    f"execute at {CAMP_ORIGEN} run fill ~{_cx2} ~0 ~{_ccz - 1} ~{_cx2} ~3 ~{_ccz + 1} minecraft:spruce_planks",
    f"execute at {CAMP_ORIGEN} run setblock ~{_cx2 + 1} ~1 ~{_ccz} minecraft:spruce_wall_sign[facing=east]"
    '{front_text:{color:"red",has_glowing_text:1b,messages:["","CERRADO","Abre el martes",""]}}',
])
fn(C, "casino/abrir", [
    f"execute at {CAMP_ORIGEN} run setblock ~{_cx2 + 1} ~1 ~{_ccz} minecraft:air",
    f"execute at {CAMP_ORIGEN} run fill ~{_cx2} ~0 ~{_ccz - 1} ~{_cx2} ~3 ~{_ccz + 1} minecraft:air replace minecraft:spruce_planks",
    "execute unless entity @e[tag=topos_cajero] at @e[type=minecraft:marker,tag=topos_a_cajero,limit=1] run function topos:npc/cajero/aparecer",
])
_MONEDA_T = "right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.9f,0.9f,0.9f]"
fn(C, "casino/monedas", [
    "# Las fichas de oro sobre las tragamonedas giran (un cuarto de vuelta por segundo)",
    "execute unless entity @e[type=minecraft:item_display,tag=topos_moneda,limit=1] run return 0",
    "scoreboard players add #giro casino 1",
    "execute if score #giro casino matches 4.. run scoreboard players set #giro casino 0",
] + [f"execute if score #giro casino matches {k} as @e[type=minecraft:item_display,tag=topos_moneda] run data merge entity @s "
     f"{{start_interpolation:0,interpolation_duration:20,transformation:{{left_rotation:{r},{_MONEDA_T}}}}}"
     for k, r in enumerate(['[0f,0.0000f,0f,1.0000f]', '[0f,0.7071f,0f,0.7071f]', '[0f,1.0000f,0f,0.0000f]', '[0f,0.7071f,0f,-0.7071f]'])])
fn(C, "admin/casino/colocar", [
    f"execute unless entity {CAMP_ORIGEN} run return run " + msg("@s", "No encuentro el origen del Campamento: constrúyelo primero.", "red"),
    "kill @e[type=minecraft:marker,tag=topos_a_cajero]",
    f'execute at {CAMP_ORIGEN} run summon minecraft:marker ~{CAMP.ANCLAS["cajero"][0] + 0.5} ~0 ~{CAMP.ANCLAS["cajero"][2] + 0.5} {{Tags:["topos_ancla_camp","topos_a_cajero"]}}',
    "function topos:casino/colocar",
    msg("@s", "Tragamonedas y Cajero colocados.", "green"),
])
fn(C, "admin/casino/ir", [f'execute at {CAMP_ORIGEN} run tp @s ~{CAMP.CASINO_CAJA[1] + 6} ~ ~{(CAMP.CASINO_CAJA[2] + CAMP.CASINO_CAJA[3]) // 2} 90 0'])

# --- Protección del Campamento ---------------------------------------------------------
# Dentro de las zonas protegidas, los jugadores en survival pasan a modo aventura: pueden abrir
# cofres, usar mesas, dormir y hablar con los aldeanos, pero no romper ni poner bloques.
# Al salir vuelven a survival. Creativo/espectador y quien tenga la etiqueta topos_admin no cambian.
_CAMP_RADIOS = sorted({r for (_, _, _, r) in CAMP.ZONAS})
js(C, "data/topos/tags/entity_type/camp_explosivos.json", {"values": [
    "minecraft:creeper", "minecraft:enderman", "minecraft:tnt", "minecraft:tnt_minecart", "minecraft:end_crystal",
    "minecraft:wither_skull", "minecraft:fireball", "minecraft:small_fireball"]})
fn(C, "campamento/proteger", [
    "execute if score #camp_prot topos matches 0 run return 0",
    "execute as @a[gamemode=survival,tag=!topos_admin] at @s if function topos:campamento/en_zona run function topos:campamento/entrar",
    "execute as @a[gamemode=adventure,tag=topos_en_camp] at @s unless function topos:campamento/en_zona run function topos:campamento/salir",
    "execute as @a[tag=topos_en_camp,gamemode=!adventure] run tag @s remove topos_en_camp",
])
fn(C, "campamento/en_zona", [
    f"execute if entity @e[type=minecraft:marker,tag=topos_camp_zr{r},distance=..{r}] run return 1" for r in _CAMP_RADIOS
] + ["return 0"])
fn(C, "campamento/entrar", [
    "gamemode adventure @s",
    "tag @s add topos_en_camp",
    'title @s actionbar {text:"Estás en el Campamento: aquí no se rompe nada, pero cofres y aldeanos sí",color:"gold"}',
])
fn(C, "campamento/salir", [
    "gamemode survival @s",
    "tag @s remove topos_en_camp",
])
fn(C, "campamento/sin_explosiones", [
    f"execute at @e[type=minecraft:marker,tag=topos_camp_zr{r}] run kill @e[type=#topos:camp_explosivos,distance=..{r + 6}]" for r in _CAMP_RADIOS
])
fn(C, "campamento/basureros", [
    "# Vacía los basureros (tolvas) del Campamento y del casino",
    "execute as @e[type=minecraft:marker,tag=topos_basurero] at @s if block ~ ~ ~ minecraft:hopper run data remove block ~ ~ ~ Items",
])
fn(C, "admin/campamento/marcar_zonas", [
    "# Vuelve a poner las zonas protegidas sin reconstruir (usa el origen del Campamento ya construido)",
    "kill @e[type=minecraft:marker,tag=topos_camp_zona]",
] + [f'execute at {CAMP_ORIGEN} run summon minecraft:marker ~{x + 0.5} ~{y} ~{z + 0.5} {{Tags:["topos_ancla_camp","topos_camp_zona","topos_camp_zr{r}"]}}'
     for (x, y, z, r) in CAMP.ZONAS] + _BASU_MARCAS + [
    f'execute if entity {CAMP_ORIGEN} run ' + msg("@s", "Zonas protegidas y basureros del Campamento colocados.", "green"),
    f'execute unless entity {CAMP_ORIGEN} run ' + msg("@s", "No encuentro el origen del Campamento: constrúyelo primero.", "red"),
])
fn(C, "admin/campamento/proteccion_on", [
    "scoreboard players set #camp_prot topos 1",
    msg("@s", "Protección del Campamento ACTIVADA (survival -> aventura dentro).", "green"),
])
fn(C, "admin/campamento/proteccion_off", [
    "scoreboard players set #camp_prot topos 0",
    "execute as @a[tag=topos_en_camp] run function topos:campamento/salir",
    msg("@s", "Protección del Campamento DESACTIVADA.", "yellow"),
])
fn(C, "admin/campamento/soy_admin", [
    "tag @s add topos_admin",
    "execute if entity @s[tag=topos_en_camp] run function topos:campamento/salir",
    msg("@s", "Ya no te afecta la protección del Campamento (etiqueta topos_admin). Quítala con admin/campamento/no_soy_admin.", "green"),
])
fn(C, "admin/campamento/no_soy_admin", [
    "tag @s remove topos_admin",
    msg("@s", "Vuelves a estar sujeto a la protección del Campamento.", "green"),
])

# --- Semana 1 día por día ------------------------------------------------------------
DIAS = {
    1: ("Lunes 14", "Llegada al Campamento", [
        "¡Qué onda, monkeys! Bienvenidos a Topolandia. Este Campamento va a ser su casa las próximas tres semanas, así que pónganse cómodos.",
        "Les cuento rápido: debajo del valle hay túneles viejísimos, y en lo más hondo se abrió la Grieta. Cada noche la corrupción sube un poquito más.",
        "La única forma de cerrarla es la Llave de Topos, pero está partida en tres. El primer pedazo lo tiene el Capataz Hueco, al fondo de las Minas Olvidadas.",
        "Hoy tranquilos: agarren cama en las carpas, guarden lo de todos en el almacén y salgan a conocer el valle. Mañana llega el Calderero.",
    ]),
    2: ("Martes 15", "Mineros Perdidos", [
        "¡Buenas! El Calderero ya llegó y puso su forja aquí a la par de mi carpa.",
        "Bajo tierra andan los Mineros Perdidos: zombis y esqueletos con casco de cobre que nunca encontraron la salida. Pobres. Igual sueltan Engranajes, así que denles.",
        "Al Calderero le llevan 4 bloques de cobre oxidado y 1 Engranaje y les da un Núcleo de Cobre Cargado. Junten todos los que puedan, se los juro que valen la pena.",
        "Y chisme del día: ¡abrió el Casino, sobre el camino sur! El Cajero les cambia 1 diamante por 3 fichas de oro. Jueguen con cabeza, ¿va?",
    ]),
    3: ("Miércoles 16", "Cobre Cargado", [
        "¡Hoy sí! El Calderero ya forja el equipo de Cobre Cargado: armadura, espada y pico, mejor que la netherita.",
        "Cada pieza pide núcleos y la misma pieza en netherita. Con el set completo les da Prisa, dos corazones extra y los rayos ni les hacen cosquillas.",
        "Sigan cazando Mineros Perdidos, que los núcleos vuelan.",
    ]),
    4: ("Jueves 17", "Exploración", [
        "Día de paseo. El valle está lleno de ruinas, aldeas y fortalezas, y algunas esconden Núcleos en sus cofres.",
        "Eso sí, regresen antes de que oscurezca. Mañana el cielo se pone rojo y no quiero a nadie perdido.",
    ]),
    5: ("Viernes 18", "Luna de Sangre", [
        "Bueno, hoy se pone feo: esta noche sale la Luna de Sangre. Los no-muertos vienen más fuertes, caen oleadas y nadie duerme.",
        "A medianoche se despierta el Señor de la Sangre. Quédense juntos y cerquita del Campamento.",
        "Si llegan vivos al amanecer, hay premio. ¡Ustedes pueden!",
    ]),
    6: ("Sábado 19", "Preparación", [
        "¡Encontré la Bocamina de las Minas Olvidadas! Les apunté dónde está en el Diario. El ascensor está arruinado: llévenle 64 lingotes de hierro.",
        "Lo que hay abajo no perdona, en serio. Bajen con armadura y armas encantadas (netherita o Cobre Cargado), escudo y arco o ballesta con bastantes flechas.",
        "Lleven pociones de curación, regeneración, fuerza y resistencia al fuego, manzanas doradas y todos los tótems que tengan. Y comida buena, bloques y antorchas.",
        "Dejen en el Campamento lo que no quieran perder y repártanse las pociones. Mañana bajamos todos.",
    ]),
    7: ("Domingo 20", "Las Minas Olvidadas", [
        "Llegó el día, monkeys. Bajen juntos y nadie se me separa.",
        "Mucha suerte. Aquí los espero con la fogata encendida.",
    ]),
    # Semana 2 · La corrupción se extiende (v0.10.1)
    8: ("Lunes 21", "La Pescadora", [
        "¡Qué equipo, monkeys! El Fragmento de Piedra ya es nuestro. Pero la Grieta no se quedó quieta: la corrupción bajó al pantano.",
        "Llegó la Pescadora y se quedó en el muelle de nuestro estanque. Por cada 5 Perlas Abisales les da un Núcleo de Mar. Les apunté el pantano en el Diario.",
        "Ojo, que desde hoy el mundo pega más duro: los monstruos traen más vida y más fuerza, y si se mueren, se les cae todo. Cuídense entre ustedes.",
    ]),
    9: ("Martes 22", "Perlas Abisales", [
        "Desde hoy, cada noche sube la Marea viva: se abre un remolino en el agua y en el fondo aparecen almejas con Perlas Abisales. El chat les dice dónde.",
        "Lo bonito: cada Perla que abre uno, le llega a todos, hasta a los que no estén conectados. La almeja gigante solo abre si dos le dan clic a la vez.",
        "Chisme del día: el Casino ya paga Perlas. No se gasten todo, ¿va?",
    ]),
    10: ("Miércoles 23", "Noche de Marea", [
        "La Pescadora no deja de mirar el pantano. Dice que el agua está más verde cada día y que algo grande respira allá abajo.",
        "Esta noche sube la marea. El agua no es segura: de cualquier charco salen ahogados. Nadie duerme.",
        "Eso sí, en Noche de Marea las almejas de la Marea viva dan el doble. Valientes al agua, el resto cuidándoles la espalda.",
    ]),
    11: ("Jueves 24", "Marea", [
        "¡La Pescadora ya forja lo de Marea: armadura, espada y pico! Cada cosa pide Núcleos de Mar y la misma pieza de Cobre Cargado.",
        "Con el set completo respiran bajo el agua, nadan como delfines y tienen cuatro corazones extra. Y los rayos siguen sin hacerles nada.",
        "Junten Perlas en la Marea viva y cámbienlas por Núcleos de Mar con la Pescadora: con eso se paga todo.",
    ]),
    12: ("Viernes 25", "Noche de Marea", [
        "¡Encontramos el Templo Ahogado! Está hundido en el pantano y baja muchísimo: raíces, lodo, huesos... y al fondo, la Madre.",
        "Les dejé en el Diario dónde está. La entrada está sellada hasta el domingo: ese día bajamos todos.",
        "Y esta noche vuelve a subir la marea. Ya saben: lejos del agua y juntitos.",
    ]),
    13: ("Sábado 26", "Preparación", [
        "Mañana bajamos al Templo Ahogado. Adentro hay agua por todos lados, así que lleven la armadura de Marea o pociones de respiración.",
        "Lleven también pociones de curación y de visión nocturna, manzanas doradas, tótems, escudo, arco, comida buena y bloques.",
        "Adentro el Templo se parte en dos alas: van a tener que dividirse. Pónganse de acuerdo hoy en quién va a cada lado.",
    ]),
    14: ("Domingo 27", "El Templo Ahogado", [
        "Llegó el día. La reja del Templo está abierta.",
        "Al fondo los espera la Madre del Pantano. Traigan el Fragmento de Marea de regreso. ¡Suerte, monkeys!",
    ]),
}
# Señales de las Minas (dificultad que crece cada día; la mecánica está en topos_semana1, senales/*)
SENALES = {
    2: "Los Topos despertaron: si pican menas, a veces salen de la piedra. Y los Mineros Perdidos les apagan las antorchas.",
    3: "En tormenta, el metal jala rayos (el Cobre Cargado los aguanta). Y los zombis andan oxidados: pegan Debilidad.",
    4: "Los cofres de las ruinas tienen guardián. Y los zombis con pico ya cavan la piedra para alcanzarlos.",
    5: "En la Luna de Sangre nadie se cura solo, y la Luna marca a uno de ustedes.",
    6: "La tierra tiembla: cae grava y de las grietas salen esqueletos mineros.",
    # Semana 2 (las de la semana 1 siguen activas; la mecánica está en topos_semana2, senales2/*)
    8: "El agua está podrida: salen ahogados en ríos y pantanos, y algunos traen tridente.",
    9: "Niebla del pantano: de noche, en el pantano, la niebla los ciega un rato y las brujas andan de a dos.",
    10: "Noche de Marea: esta noche salen ahogados de cualquier agua y las brujas atacan de lejos. Nadie duerme.",
    11: "Creepers cargados: de vez en cuando sale uno con rayos encima. ¡Corran!",
    12: "El pantano jala: dentro del agua del pantano, los ahogados los arrastran para abajo. Y vuelve la Noche de Marea.",
    13: "Temblores de agua: bajo tierra se abren charcos con burbujas que jalan.",
}
SENALES_CORTAS = {
    2: "Topos al picar menas; antorchas apagadas",
    3: "Rayos al metal en tormenta; zombis dan Debilidad",
    4: "Cofres con guardián; zombis que cavan",
    5: "Luna: nadie se cura solo; el Marcado",
    6: "Temblores: grava y esqueletos",
    8: "Ahogados en ríos y pantanos, con tridente",
    9: "Niebla del pantano; brujas de a dos",
    10: "Noche de Marea (días 10 y 12)",
    11: "Creepers cargados",
    12: "El pantano jala hacia abajo",
    13: "Charcos con burbujas bajo tierra",
}
for _d, (_fecha, _tema, _pars) in DIAS.items():
    dialog(f"dia{_d}", f"El Cartógrafo · {_fecha}", _pars)
    _cmd = [
        f"# Día {_d} ({_fecha}): {_tema}",
        f"scoreboard players set #dia topos {_d}",
        "title @a times 20 80 30",
        f'title @a title {{text:"Día {_d}",color:"gold",bold:true}}',
        f'title @a subtitle {{text:"{_tema}",color:"gray"}}',
        "execute as @a at @s run playsound minecraft:event.raid.horn master @s ~ ~ ~ 0.8 1.2",
        "# En el chat solo se avisa del Diario nuevo (v0.9.13): noticias, Señales y Bocamina están en el Diario",
        msg("@a", "✦ ¡Hay un Diario nuevo esperándolos en la Torre del Cartógrafo!", "gold"),
    ]
    # Acumulativo (v0.9.10): cada día deja el mundo como si se hubieran jugado todos los anteriores,
    # y al volver atrás quita lo de los días posteriores. Así da igual el orden.
    _cmd = ["execute unless score #acto topos matches 1.. run function topos:admin/iniciar_campana",
            "scoreboard players set #campamento topos 1"] + _cmd
    _CALD = "execute at @e[type=minecraft:marker,tag=topos_a_calderero,limit=1]"
    # Día 1 en adelante: Cartógrafo y cofre del Diario. El casino (y su Cajero) abre el día 2.
    _cmd += ["execute unless entity @e[type=minecraft:villager,tag=topos_cartografo] at @e[type=minecraft:marker,tag=topos_a_cartografo,limit=1] run function topos:npc/cartografo/aparecer",
             "execute at @e[type=minecraft:marker,tag=topos_a_cartografo,limit=1] as @e[type=minecraft:villager,tag=topos_cartografo,distance=..1] run tp @s ~ ~ ~ 0 0",
             "execute at @e[type=minecraft:marker,tag=topos_a_buzon,limit=1] run function topos:buzon/aparecer"]
    if _d >= 2:
        _cmd += ["function topos:casino/abrir"]
    else:
        _cmd += ["function topos:casino/cerrar"]
    if _d >= 2:
        _cmd += [f"{_CALD} run function topos:npc/calderero/aparecer",
                 f"{_CALD} as @e[type=minecraft:villager,tag=topos_calderero,distance=..1] run tp @s ~ ~ ~ 0 0"]
    else:
        _cmd += ["kill @e[tag=topos_calderero]"]
    if _d == 3:
        _cmd += ["function topos:admin/habilitar_cobre"]
    elif _d > 3:
        _cmd += ["execute unless score #cobre_ok topos matches 1 run function topos:admin/habilitar_cobre"]
    else:
        _cmd += ["execute if score #cobre_ok topos matches 1 run function topos:admin/deshabilitar_cobre"]
    if _d >= 8:
        _cmd += ["function topos:npc/pescadora/al_muelle"]
    else:
        _cmd += ["kill @e[tag=topos_pescadora]"]
    if _d == 11:
        _cmd += ["function topos:admin/habilitar_marea"]
    elif _d > 11:
        _cmd += ["execute unless score #marea_ok topos matches 1 run function topos:admin/habilitar_marea"]
    else:
        _cmd += ["execute if score #marea_ok topos matches 1 run function topos:admin/deshabilitar_marea"]
    if _d == 5:
        _cmd += ["scoreboard players set #luna_dia5 topos 0",
                 msg("@s", "Esta noche (al atardecer) se activa la Luna de Sangre sola. Para forzarla ya: /function lunasangre:forzar", "gray")]
    if _d < 5:
        _cmd += ["# Si se vuelve atrás en plena Luna: la regeneración y el Marcado vuelven a la normalidad",
                 "execute if score #luna_senal topos matches 1 run gamerule minecraft:natural_health_regeneration true",
                 "execute if score #luna_senal topos matches 1 run effect clear @a[tag=topos_marcado] minecraft:glowing",
                 "tag @a remove topos_marcado",
                 "scoreboard players set #luna_senal topos 0"]
    # Día 6: la Bocamina (X Z) va en el Diario; /function topos:dia/revelar_bocamina la dice en el chat si hace falta
    _cmd += ["function topos:npc/cartografo/ofertas", "function #topos:dia"]
    # Semana (v0.10.1): del 8 en adelante Hard, sin keep_inventory y topos_semana2 activo; antes, la semana 1.
    # Va al final: activar/desactivar un pack recarga los datapacks.
    _cmd += ["function topos:admin/semana/aplicar2" if _d >= 8 else "function topos:admin/semana/aplicar1"]
    fn(C, f"admin/dia/{_d}", _cmd)

fn(C, "admin/dia/0", [
    "# Día 0: antes de la campaña. Sin Cartógrafo, sin cofre del Diario, casino cerrado, sin señales ni nada.",
    "scoreboard players set #dia topos 0",
    "scoreboard players set #acto topos 0",
    "kill @e[tag=topos_cartografo]",
    "kill @e[tag=topos_buzon]",
    "kill @e[tag=topos_calderero]",
    "kill @e[tag=topos_pescadora]",
    "execute if score #marea_ok topos matches 1 run function topos:admin/deshabilitar_marea",
    "function topos:casino/cerrar",
    "execute if score #cobre_ok topos matches 1 run function topos:admin/deshabilitar_cobre",
    "execute if score #luna_senal topos matches 1 run gamerule minecraft:natural_health_regeneration true",
    "tag @a remove topos_marcado",
    "scoreboard players set #luna_senal topos 0",
    "bossbar set topos:buzon visible false",
    "function #topos:dia",
    msg("@s", "Día 0: todo apagado. Con /function topos:admin/dia/1 empieza la campaña.", "green"),
    "function topos:admin/semana/aplicar1",
])

# --- Diario del Cartógrafo (libro que se actualiza cada día) -------------------------
def _pg(*partes):
    """Una página: lista de (texto, color, negrita)."""
    return "[" + ",".join(
        (p if p.startswith("{") else f'{{text:"{p}"}}') if isinstance(p, str) else
        f'{{text:"{p[0]}",color:"{p[1]}"' + (",bold:true" if len(p) > 2 and p[2] else "") + "}"
        for p in partes) + "]"


_SEMANA = _pg(("Semana 1\\n\\n", "dark_red", True),
              "Lun · Llegada\\nMar · Mineros Perdidos\\nMié · Cobre Cargado\\nJue · Exploración\\n"
              "Vie · Luna de Sangre\\nSáb · Preparación\\nDom · Las Minas")
LIBROS = {
    0: ("Antes de empezar", [_pg(("Diario\\n\\n", "dark_red", True), "¡Ey, llegaste temprano!\\n\\nEsto arranca el\\nlunes 14 de diciembre.\\n\\nNos vemos ese día.")]),
    1: ("Día 1 · Llegada", [_pg(("¡Bienvenidos a Topolandia!\\n\\n", "dark_red", True),
                               "Pásenla bien, monkeys. Esto va a estar buenísimo.\\n\\n",
                               ("— El Cartógrafo\\n\\n", "dark_gray"),
                               ("Mañana: llega el Calderero.", "dark_aqua", True))]),
    2: ("Día 2 · Mineros Perdidos", [_pg(("Día 2 · Mineros\\n\\n", "dark_red", True),
                                        "• Bajo tierra hay Mineros Perdidos (casco de cobre).\\n• Sueltan ",
                                        ("Engranajes", "gold"), ".\\n\\n", ("Calderero:\\n", "dark_aqua", True),
                                        "4 cobre oxidado\\n+ 1 Engranaje\\n= 1 ", ("Núcleo", "gold")),
                                    _pg(("Chisme del día\\n\\n", "dark_red", True), "¡Abrió el ", ("Casino", "gold"),
                                        ", sobre el camino sur!\\n\\n1 diamante = 3 fichas\\n1 ficha = 1 tirada\\n\\n",
                                        ("Jueguen con cabeza.", "dark_gray"))]),
    3: ("Día 3 · Cobre Cargado", [_pg(("Día 3 · Cobre\\n\\n", "dark_red", True),
                                     "¡Ya hay equipo de ", ("Cobre Cargado", "gold"),
                                     "! Armadura, espada y pico.\\n\\nPrecio: Núcleos\\n+ la pieza de netherita.\\n\\n",
                                     ("Set completo: Prisa\\ny +2 corazones.", "dark_gray"))]),
    4: ("Día 4 · Exploración", [_pg(("Día 4 · A pasear\\n\\n", "dark_red", True),
                                   "• Ruinas, aldeas y fortalezas por todo el valle.\\n• Sus cofres pueden traer ", ("Núcleos", "gold"), ".\\n\\n",
                                   ("Regresen antes de que oscurezca: mañana el cielo se pone rojo.", "dark_gray"))]),
    5: ("Día 5 · Luna de Sangre", [_pg(("Día 5 · Luna\\n\\n", "dark_red", True),
                                      "Hoy sale la\\n", ("Luna de Sangre", "red"), ".\\n\\n• Nadie duerme.\\n"
                                      "• A medianoche: Señor de la Sangre.\\n• Aguanten hasta el amanecer.")]),
    6: ("Día 6 · Preparación", [_pg(("Día 6 · A prepararse\\n\\n", "dark_red", True), ("Bocamina:\\n", "dark_aqua", True),
                                   "X ", '{score:{name:"#minas_x",objective:"topos"},color:"gold"}',
                                   "  Z ", '{score:{name:"#minas_z",objective:"topos"},color:"gold"}',
                                   "\\n\\n• 64 lingotes de hierro al ascensor.\\n\\n",
                                   ("Abajo no perdonan.\\nVayan bien equipados.", "dark_gray")),
                                _pg(("Lista de cosas:\\n\\n", "dark_red", True),
                                    "• Armadura y armas encantadas\\n• Escudo\\n• Arco y flechas\\n"
                                    "• Pociones: curación, fuerza, fuego\\n• Manzanas doradas\\n• Tótems\\n"
                                    "• Comida y bloques")]),
    7: ("Día 7 · Las Minas", [_pg(("Día 7\\n\\n", "dark_red", True),
                                 "¡Hoy bajamos!\\n\\nTodos juntos y nadie se separa.\\n\\n",
                                 ("Suerte, monkeys.", "dark_gray"))]),
    "acto1": ("Acto I completado", [_pg(("¡LO LOGRARON!\\n\\n", "dark_red", True),
                                       "El Fragmento de Piedra es nuestro. ¡Qué equipo!\\n\\n", ("Lo que sigue: el Templo Ahogado.", "dark_gray"))]),
    # Semana 2 (v0.10.1)
    8: ("Día 8 · La Pescadora", [_pg(("¡LO LOGRARON!\\n\\n", "dark_red", True),
                                    "El Fragmento de Piedra es nuestro. ¡Qué equipo!\\n\\n",
                                    ("Acto II\\nLa corrupción se extiende", "dark_aqua", True)),
                                _pg(("Día 8 · Pescadora\\n\\n", "dark_red", True), "En el muelle del estanque.\\n5 Perlas = 1 Núcleo de Mar.\\n\\n",
                                    ("Pantano:\\n", "dark_aqua", True),
                                    "X ", '{score:{name:"#templo_x",objective:"topos"},color:"gold"}',
                                    "  Z ", '{score:{name:"#templo_z",objective:"topos"},color:"gold"}',
                                    "\\n\\n• Monstruos más fuertes.\\n• Si mueren, se les cae todo.")]),
    9: ("Día 9 · Perlas Abisales", [_pg(("Día 9 · Perlas\\n\\n", "dark_red", True),
                                       ("Marea viva", "dark_aqua", True), "\\n\\nCada noche se abre un remolino. En el fondo hay almejas con ",
                                       ("Perlas Abisales", "dark_aqua"), ".\\n\\n• Lo que abre uno, le llega a todos.\\n"
                                       "• La gigante: dos jugadores a la vez."),
                                   _pg(("Chisme del día\\n\\n", "dark_red", True), "El ", ("Casino", "gold"),
                                       " ya paga Perlas.\\n\\n", ("No se gasten todo.", "dark_gray"))]),
    10: ("Día 10 · Noche de Marea", [_pg(("Día 10 · Marea\\n\\n", "dark_red", True),
                                        "Esta noche sube la marea.\\n\\n• Del agua salen ahogados.\\n• Nadie duerme.\\n"
                                        "• La Marea viva da el doble.\\n\\n",
                                        ("Juntitos y lejos del agua.", "dark_gray"))]),
    11: ("Día 11 · Marea", [_pg(("Día 11 · Marea\\n\\n", "dark_red", True),
                               "¡Ya hay armadura de ", ("Marea", "dark_aqua"), "!\\n\\nPrecio: Núcleos de Mar\\n+ la pieza de Cobre Cargado.\\n\\n",
                               ("Set completo: respirar bajo el agua, delfín y +4 corazones.", "dark_gray")),
                           _pg(("Núcleos de Mar\\n\\n", "dark_red", True), "5 Perlas = 1 Núcleo\\ncon la Pescadora.")]),
    12: ("Día 12 · Noche de Marea", [_pg(("Día 12 · El Templo\\n\\n", "dark_red", True),
                                        "Lo encontramos, hundido en el pantano.\\n\\n",
                                        ("Templo:\\n", "dark_aqua", True),
                                        "X ", '{score:{name:"#templo_x",objective:"topos"},color:"gold"}',
                                        "  Z ", '{score:{name:"#templo_z",objective:"topos"},color:"gold"}',
                                        "\\n\\n", ("La entrada abre el domingo.\\nEsta noche, otra marea.", "dark_gray"))]),
    13: ("Día 13 · Preparación", [_pg(("Día 13 · A prepararse\\n\\n", "dark_red", True),
                                     "• Armadura de Marea o pociones de respiración\\n• Curación y visión nocturna\\n"
                                     "• Manzanas doradas y tótems\\n• Escudo, arco, comida y bloques"),
                                 _pg(("Ojo\\n\\n", "dark_red", True), "El Templo se parte en dos alas.\\n\\n",
                                     ("Decidan hoy quién va a cada lado.", "dark_gray"))]),
    14: ("Día 14 · El Templo Ahogado", [_pg(("Día 14\\n\\n", "dark_red", True),
                                           "¡La reja está abierta!\\n\\nAl fondo, la ", ("Madre del Pantano", "dark_green"), ".\\n\\n",
                                           ("Suerte, monkeys.", "dark_gray"))]),
}
# Señales en el Diario (v0.9.13; semana 2 en v0.10.1): la nueva del día completa, y las anteriores que siguen activas
for _k in range(2, 15):
    _pags = []
    if _k in SENALES:
        _pags.append(_pg(("⚠ Señal nueva\\n\\n", "dark_red", True), SENALES[_k], ("\\n\\nEn el Campamento están a salvo.", "dark_gray")))
    _ant = [SENALES_CORTAS[_j] for _j in range(2, _k) if _j in SENALES_CORTAS]
    _todas = _k in (7, 14)
    for _i in range(0, len(_ant), 3):  # 3 por página para que no se corte
        _pags.append(_pg(("Señales activas\\n\\n" if _todas else "Siguen activas\\n\\n", "dark_red", True),
                         "\\n\\n".join("• " + t for t in _ant[_i:_i + 3])))
    LIBROS[_k] = (LIBROS[_k][0], LIBROS[_k][1] + _pags)
LORE = {
    2: "Ayer bajé a ver los túneles viejos y oí picos donde no había nadie. Los mineros que se perdieron hace años siguen allá abajo... y siguen chambeando.",
    3: "Dice el Calderero que el cobre de estas minas guarda la fuerza de las tormentas. Con los Núcleos puede forjar algo mejor que la netherita. Yo le creo.",
    4: "Antes de la Grieta, otros exploradores levantaron fortalezas y templos en el valle. Lo que dejaron en sus cofres nos puede salvar el pellejo.",
    5: "Los viejitos del valle cuentan que cuando la Grieta despierta, la luna se pone roja. Hoy salimos de dudas.",
    6: "¡Encontré la entrada a las Minas Olvidadas! Nadie que bajó volvió igual... pero nosotros somos más. Mañana bajamos.",
    7: "Algo nos espera al fondo de las minas. Nadie baja solo, ¿va?",
    8: "El Capataz no era el único despierto. Al caer, el agua del pantano se puso verde y la Pescadora vio luces bajo la marea.",
    9: "Las Perlas Abisales guardan el frío del fondo del mar. Solo suben cuando la marea está viva, de noche. La Pescadora dice que con ellas el agua deja de ser enemiga.",
    10: "La marea de esta noche no es agua nada más. Algo la empuja desde abajo, desde donde se hundió el Templo.",
    11: "La Pescadora me contó de la Madre del Pantano: una bruja que se quedó abajo cuando el Templo se hundió. Nunca salió.",
    12: "El Templo baja por raíces, lodo y huesos. Lo que hay hasta el fondo lleva siglos esperando.",
    13: "Mañana es el Templo. Si se separan, que sea en parejas. Y vuelvan todos.",
}
_LIBRO_SNBT = {}
for _k, (_tit, _pags) in LIBROS.items():
    _lore = [_pg((LORE[_k], "dark_gray"))] if _k in LORE else []
    _todas = _lore + _pags
    _LIBRO_SNBT[_k] = ('{id:"minecraft:written_book",count:1,components:{"minecraft:written_book_content":{'
                       + (f'title:"Diario · Día {_k}"' if isinstance(_k, int) and _k >= 1 else 'title:"Diario del Cartógrafo"')
                       + ',author:"El Cartógrafo",pages:[' + ",".join(_todas) + ']},'
                       '"minecraft:custom_data":{topos:"diario"},"minecraft:enchantment_glint_override":true,'
                       '"minecraft:lore":[{text:"Cada día hay uno nuevo en el cofre de la Torre del Cartógrafo",color:"gray",italic:false}]}}')
    fn(C, f"npc/cartografo/libro/{_k}", [
        "give @s minecraft:written_book[minecraft:written_book_content={"
        + (f'title:"Diario · Día {_k}"' if isinstance(_k, int) and _k >= 1 else 'title:"Diario del Cartógrafo"')
        + ',author:"El Cartógrafo",pages:[' + ",".join(_todas) + "]},"
        'minecraft:custom_data={topos:"diario"},minecraft:enchantment_glint_override=true,'
        'minecraft:lore=[{text:"Cada día hay uno nuevo en el cofre de la Torre del Cartógrafo",color:"gray",italic:false}]]',
    ])
fn(C, "npc/cartografo/dar_libro", [
    "# Reemplaza el Diario del jugador por el del día actual",
    'clear @s *[minecraft:custom_data~{topos:"diario"}]',
    "# El día manda (v0.10.1). Solo el día 7, si ya cayó el Capataz, toca el de \"Acto I completado\".",
    "execute if score #dia topos matches 7 if score #capataz_vencido topos matches 1 run return run function topos:npc/cartografo/libro/acto1",
] + [f"execute if score #dia topos matches {_d} run return run function topos:npc/cartografo/libro/{_d}" for _d in range(14, 0, -1)] + [
    "function topos:npc/cartografo/libro/0",
])
# El Cartógrafo no comercia (v0.9.12): el Diario se recoge en el cofre de la torre (v0.9.13). Esto limpia ofertas viejas.
fn(C, "npc/cartografo/ofertas", [
    "kill @e[type=minecraft:interaction,tag=topos_cartografo]",
    "execute as @e[type=minecraft:villager,tag=topos_cartografo] run data modify entity @s Offers.Recipes set value []",
])
# --- Cofre del Diario (Torre del Cartógrafo; internamente sigue llamándose "buzon") --------------------------------------------------------------
fn(C, "buzon/aparecer", [
    "kill @e[tag=topos_buzon,distance=..3]",
    "# El cofre (bloque) lo pone campamento.py; aquí: clic, contorno dorado brillante y rótulo",
    'summon minecraft:interaction ~ ~ ~ {width:1.02f,height:0.95f,response:1b,Tags:["topos_buzon"]}',
    'summon minecraft:item_display ~ ~0.44 ~ {Tags:["topos_buzon"],item:{id:"minecraft:chest",count:1},Rotation:[90f,0f],'
    'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.97f,0.97f,0.97f]},'
    'Glowing:1b,glow_color_override:16763904,brightness:{sky:15,block:15}}',
    'summon minecraft:text_display ~ ~1.45 ~ {Tags:["topos_buzon"],billboard:"center",'
    'text:[{text:"✦ Diario del día ✦",color:"gold",bold:true},{text:"\\nclic derecho",color:"gray",bold:false}],background:1073741824,shadow:1b}',
])
js(C, "data/topos/advancement/npc/buzon.json", {
    "criteria": {"abrir": {"trigger": "minecraft:player_interacted_with_entity",
                           "conditions": {"entity": {"type": "minecraft:entity_properties", "entity": "this", "predicate": {"nbt": "{Tags:[\"topos_buzon\"]}"}}}}},
    "rewards": {"function": "topos:buzon/abrir"},
})
fn(C, "buzon/abrir", [
    "advancement revoke @s only topos:npc/buzon",
    "execute unless score #dia topos matches 1.. run return run title @s actionbar {text:\"El cofre está vacío.\",color:\"gray\"}",
    'execute if score @s topos_diario_dia = #dia topos if items entity @s container.* *[minecraft:custom_data~{topos:"diario"}] run return run title @s actionbar {text:"Ya agarraste el Diario de hoy, tranqui.",color:"gray"}',
    "function topos:npc/cartografo/dar_libro",
    "scoreboard players operation @s topos_diario_dia = #dia topos",
    'title @s actionbar {text:"✦ ¡Diario de hoy en la mochila!",color:"gold"}',
    "playsound minecraft:item.book.page_turn master @s ~ ~ ~ 1 1",
    "playsound minecraft:block.chest.open master @s ~ ~ ~ 0.8 1.1",
    "execute at @e[type=minecraft:interaction,tag=topos_buzon,limit=1,sort=nearest] run particle minecraft:totem_of_undying ~ ~0.9 ~ 0.2 0.3 0.2 0.25 25",
])
fn(C, "buzon/segundo", [
    "# Barra de aviso arriba de la pantalla para quien no ha recogido el Diario de hoy",
    "execute unless score #dia topos matches 1.. run return run bossbar set topos:buzon visible false",
    "# Si admin/dia se corrió lejos del Campamento, el cofre no se pudo poner: se repone al cargarse",
    "execute unless entity @e[type=minecraft:interaction,tag=topos_buzon] at @e[type=minecraft:marker,tag=topos_a_buzon,limit=1] run function topos:buzon/aparecer",
    "tag @a remove topos_sin_diario",
    "execute as @a unless score @s topos_diario_dia = #dia topos run tag @s add topos_sin_diario",
    "bossbar set topos:buzon players",
    "execute if entity @a[tag=topos_sin_diario] run bossbar set topos:buzon players @a[tag=topos_sin_diario]",
    "bossbar set topos:buzon visible true",
    "# El cofre brilla (partículas doradas que suben)",
    "execute at @e[type=minecraft:interaction,tag=topos_buzon] run particle minecraft:end_rod ~ ~0.9 ~ 0.3 0.25 0.3 0.01 3",
    "execute at @e[type=minecraft:interaction,tag=topos_buzon] run particle minecraft:wax_on ~ ~0.7 ~ 0.4 0.3 0.4 0 4",
    "# Al entrar al juego, el Cartógrafo avisa que el cofre los espera",
    "execute as @a[tag=!topos_conocido] run function topos:buzon/aviso_entrada",
    "execute as @a[scores={topos_salio=1..}] run function topos:buzon/aviso_entrada",
])
fn(C, "buzon/aviso_entrada", [
    "tag @s add topos_conocido",
    "scoreboard players reset @s topos_salio",
    'execute if entity @s[tag=topos_sin_diario] run tellraw @s [{text:"El Cartógrafo: ",color:"gold"},{text:"¡Qué onda! Tu Diario de hoy está en el cofre que brilla de mi torre.",color:"yellow"}]',
])
fn(C, "dia/segundo", [
    "execute at @e[type=minecraft:villager,tag=topos_cartografo] run particle minecraft:enchant ~ ~1.9 ~ 0.4 0.5 0.4 0.6 6",
    "execute at @e[type=minecraft:villager,tag=topos_cartografo] run particle minecraft:end_rod ~ ~2.3 ~ 0.3 0.2 0.3 0 1",
    "execute if score #dia topos matches 5 unless score #luna_dia5 topos matches 1 run function topos:dia/luna",
])
fn(C, "dia/luna", [
    "# Día 5: al caer la tarde se garantiza la Luna de Sangre (pack LunaDeSangre, objetivo ls)",
    "# 26.3: la hora del día la lleva el pack LunaDeSangre en #hora ls (time query minecraft:day)",
    "execute unless score #hora ls matches 12200..12900 run return 0",
    "scoreboard players set #luna_dia5 topos 1",
    "scoreboard players set #aviso ls 1",
    'tellraw @a {text:"☾ El cielo se tiñe de rojo... prepárense. Esta noche nadie dormirá.",color:"red",italic:true}',
])
fn(C, "dia/revelar_bocamina", [
    "execute unless score #minas_x topos = #minas_x topos run return run " + msg("@a", "La Bocamina está al pie de la montaña. Pregúntenle al admin por el camino.", "gold"),
    f'tellraw @a [{PREFIX},{{text:"La Bocamina de las Minas Olvidadas está en X ",color:"gold"}},'
    '{score:{name:"#minas_x",objective:"topos"},color:"yellow"},{text:"  Z ",color:"gold"},'
    '{score:{name:"#minas_z",objective:"topos"},color:"yellow"},{text:" (a nivel del suelo).",color:"gold"}]',
])

# --- Núcleos en cofres de estructuras (vanilla y packs del servidor) -------------------
# Lista de tablas de cofre sacada de servidor/*.zip (Terralith, D&T, Incendium, t_and_t...) + vanilla.
_TABLAS_COFRES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tablas_cofres.json"), encoding="utf-8"))
PROB_NUCLEO_COFRE = 6  # % por cofre de estructura abierto por primera vez
# 26.3: la condición usa "loot_tables" (lista o tag). Se usa un tag con required:false para que
# no falle si un pack (Incendium, t_and_t...) no está cargado en ese mundo.
js(C, "data/topos/tags/loot_table/cofres_estructura.json", {
    "values": [{"id": t, "required": False} for t in _TABLAS_COFRES]})
js(C, "data/topos/advancement/cofres/nucleo.json", {
    "criteria": {"cofre": {"trigger": "minecraft:player_generates_container_loot",
                           "conditions": {"loot_tables": "#topos:cofres_estructura"}}},
    "rewards": {"function": "topos:cofres/nucleo"},
})
fn(C, "cofres/nucleo", [
    "advancement revoke @s only topos:cofres/nucleo",
    "execute store result score #r topos run random value 1..100",
    f"execute if score #r topos matches {PROB_NUCLEO_COFRE + 1}.. run return 0",
    give("nucleo"),
    msg("@s", "¡Encontraste un Núcleo de Cobre Cargado escondido en el cofre!", "gold"),
    "playsound minecraft:block.amethyst_block.chime master @s ~ ~ ~ 1 1.4",
])

# --- Diario de misión (advancements) ---------------------------------------
js(C, "data/topos/advancement/diario/raiz.json", {
    "display": {"icon": {"id": "minecraft:filled_map"}, "title": {"text": "La Llave de Topos", "color": "gold"},
                "description": {"text": "Reúnan los tres fragmentos y sellen la Grieta antes del día 21."},
                "background": "minecraft:gui/advancements/backgrounds/stone",
                "show_toast": False, "announce_to_chat": False},
    "criteria": {"hecho": {"trigger": "minecraft:impossible"}},
})
DIARIO = [  # id, padre, icono, título, descripción, condición, marco
    ("s1_campamento", "raiz", "minecraft:campfire", "El Campamento", "Lleguen al Campamento y hablen con el Cartógrafo.", "#campamento topos matches 1", "task"),
    ("s1_hierro", "s1_campamento", "minecraft:iron_ingot", "Ascensor reparado", "Entreguen 64 lingotes de hierro en el ascensor de la mina.", "#hierro topos matches 64..", "task"),
    ("s1_deposito", "s1_hierro", "minecraft:chest", "La sala del depósito", "Sobrevivan a las tres oleadas de mineros corruptos.", "#oleada topos matches 4", "task"),
    ("s1_placas", "s1_deposito", "minecraft:heavy_weighted_pressure_plate", "Las tres placas", "Recuperen las placas de la capilla, el depósito y la fundición, y pónganlas en la Puerta Sellada.", "#placas topos matches 3..", "task"),
    ("s1_minas", "s1_placas", "minecraft:iron_pickaxe", "La Puerta Sellada", "Abran el camino a la arena del Capataz.", "#minas topos matches 1", "goal"),
    ("s1_capataz", "s1_minas", "minecraft:netherite_pickaxe", "El Capataz Hueco", "Derroten al Capataz y recuperen el Fragmento de Piedra.", "#capataz_vencido topos matches 1", "challenge"),
]
sync = []
for aid, padre, icono, titulo, desc, cond, marco in DIARIO:
    js(C, f"data/topos/advancement/diario/{aid}.json", {
        "parent": f"topos:diario/{padre}",
        "display": {"icon": {"id": icono}, "title": {"text": titulo}, "description": {"text": desc},
                    "frame": marco, "show_toast": True, "announce_to_chat": False},
        "criteria": {"hecho": {"trigger": "minecraft:impossible"}},
    })
    sync.append(f"execute if score {cond} run advancement grant @a only topos:diario/{aid}")
fn(C, "diario/sincronizar", sync)

# ---------------------------------------------------------------------------
# topos_semana1
# ---------------------------------------------------------------------------
S = "topos_semana1"
js(S, "pack.mcmeta", {"pack": {
    "description": [{"text": "TOPOS semana 1", "color": "gold"},
                    {"text": f" v{VERSION}\nMinas Olvidadas y el Capataz Hueco", "color": "gray"}],
    "min_format": FORMATO, "max_format": FORMATO}})
tag_fn(S, "minecraft", "load", ["topos:semana1/load", "topos:senales/load"])
tag_fn(S, "minecraft", "tick", ["topos:semana1/tick"])
tag_fn(S, "topos", "segundo", ["topos:semana1/segundo", "topos:minas/segundo", "topos:senales/segundo"])
tag_fn(S, "topos", "diagnostico", ["topos:semana1/diagnostico"])
js(S, "data/topos/tags/block/pararrayos.json", {"values": [
    {"id": f"minecraft:{p}lightning_rod", "required": False} for p in (
        "", "exposed_", "weathered_", "oxidized_", "waxed_", "waxed_exposed_", "waxed_weathered_", "waxed_oxidized_")]})

fn(S, "semana1/load", [
    "scoreboard objectives add topos dummy",
    "scoreboard objectives add topos_t dummy",
    "# v0.9.14: el Capataz y su cuadrilla en un mismo equipo, para que no se peleen entre ellos",
    "# (la IA vanilla del esqueleto le devuelve el golpe a cualquier mob que lo lastime, p. ej. una flecha de un Arquero)",
    "team add topos_capataz",
    "team modify topos_capataz friendlyFire false",
    "team modify topos_capataz nametagVisibility always",
    "execute unless score #hierro topos matches 0.. run scoreboard players set #hierro topos 0",
    "execute unless score #placas topos matches 0.. run scoreboard players set #placas topos 0",
    "execute unless score #minas topos matches 0.. run scoreboard players set #minas topos 0",
    "execute unless score #oleada topos matches 0.. run scoreboard players set #oleada topos 0",
    "execute unless score #capataz topos matches 0.. run scoreboard players set #capataz topos 0",
    "execute unless score #capataz_vencido topos matches 0.. run scoreboard players set #capataz_vencido topos 0",
    "execute unless score #campamento topos matches 0.. run scoreboard players set #campamento topos 0",
    'bossbar add topos:capataz {text:"El Capataz Hueco",color:"gold"}',
    "bossbar set topos:capataz color yellow",
    "bossbar set topos:capataz style notched_10",
    "bossbar set topos:capataz visible false",
    'bossbar add topos:fundidor {text:"El Fundidor",color:"gold"}',
    "bossbar set topos:fundidor color red",
    "bossbar set topos:fundidor max 400",
    "bossbar set topos:fundidor visible false",
    "execute unless score #capilla topos matches 0.. run scoreboard players set #capilla topos 0",
    "execute unless score #fundidor topos matches 0.. run scoreboard players set #fundidor topos 0",
    f'tellraw @a[gamemode=creative] [{PREFIX},{txt(f"topos_semana1 v{VERSION} cargado.", "gray")}]',
])
fn(S, "semana1/diagnostico", [
    f'tellraw @s [{PREFIX},{txt(f"topos_semana1 v{VERSION} responde.", "green")}]',
    "execute store result score #n topos if entity @e[type=minecraft:zombie,tag=topos_minero]",
    'tellraw @s [{text:"  Mineros corruptos cargados: ",color:"gray"},{score:{name:"#n",objective:"topos"}}]',
])

fn(S, "semana1/tick", [
    "execute as @e[type=minecraft:lightning_bolt,tag=!topos_rayo] at @s run function topos:semana1/rayo",
    "execute if score #capataz topos matches 1 run function topos:semana1/capataz/tick",
])
fn(S, "semana1/segundo", [
    "# Antes del día 1 (día 0) no hay Mineros",
    "execute if score #dia topos matches 1.. as @e[type=minecraft:zombie,tag=!topos_visto] at @s run function topos:semana1/minero/revisar",
    "execute if score #dia topos matches 1.. as @e[type=minecraft:skeleton,tag=!topos_visto] at @s run function topos:semana1/perdido/revisar_esqueleto",
    "execute as @e[type=minecraft:marker,tag=topos_trampa] at @s run function topos:semana1/trampa/revisar",
    "execute if score #placas topos matches ..2 at @e[type=minecraft:marker,tag=topos_a_puerta_minas,limit=1] "
    "as @a[distance=..4,gamemode=!spectator] run function topos:semana1/placas/entregar",
    "execute if score #hierro topos matches ..63 at @e[type=minecraft:marker,tag=topos_a_ascensor,limit=1] "
    "as @a[distance=..1.5,gamemode=!spectator] run function topos:semana1/hierro/depositar",
    "execute if score #oleada topos matches 0 if score #hierro topos matches 64.. at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] "
    "if entity @a[distance=..8,gamemode=!spectator,gamemode=!creative] run function topos:semana1/oleada/iniciar",
    "execute if score #oleada topos matches 1..3 run function topos:semana1/oleada/revisar",
    "# Arena: con la Puerta Sellada abierta, el Capataz despierta cuando alguien entra al centro",
    "execute if score #minas topos matches 1 if score #capataz topos matches 0 unless score #capataz_vencido topos matches 1 "
    "at @e[type=minecraft:marker,tag=topos_a_arena_capataz,limit=1] if entity @a[distance=..14,gamemode=!spectator,gamemode=!creative] "
    "run function topos:semana1/capataz/despertar",
    "# Limpieza: un Capataz o sus esbirros fuera de combate (p. ej. tras reiniciar) desaparecen",
    "execute if score #capataz topos matches 0 run kill @e[tag=topos_capataz]",
    "execute if score #capataz topos matches 0 run kill @e[tag=topos_cap_esbirro]",
])

# --- Rayos (la armadura de Cobre Cargado protege) ---------------------------------------------------------
ITEM_SEGURO = "Invulnerable:1b,PickupDelay:10"
fn(S, "semana1/rayo_proteger", [
    "effect give @s minecraft:resistance 1 4 true",
    "effect give @s minecraft:fire_resistance 10 0 true",
])
fn(S, "semana1/rayo", [
    "tag @s add topos_rayo",
    "# Cobre Cargado: cualquier pieza protege del rayo (resistencia total 1 s y sin fuego)",
    'execute as @a[distance=..6] if items entity @s armor.* *[minecraft:custom_data~{topos_set:"cobre"}] run function topos:semana1/rayo_proteger',
    "# Marea (v0.10.3): también protege, para que cambiar de Cobre a Marea nunca castigue",
    'execute as @a[distance=..6] if items entity @s armor.* *[minecraft:custom_data~{topos_set:"marea"}] run function topos:semana1/rayo_proteger',
])

# --- Mineros Perdidos (sueltan Engranajes) ---
fn(S, "semana1/perdido/bajo_tierra", [
    "# Éxito si la entidad está bajo tierra: lejos de la superficie de su columna y por debajo de Y=50",
    "execute unless entity @s[y=-64,dy=114] run return fail",
    "execute positioned over motion_blocking_no_leaves if entity @s[distance=..4] run return fail",
    "return 1",
])
fn(S, "semana1/perdido/revisar_esqueleto", [
    "tag @s add topos_visto",
    "execute if data entity @s CustomName run return 0",
    "execute if entity @s[tag=topos_cap_esbirro] run return 0",
    "execute store result score #r topos run random value 1..100",
    "execute if score #r topos matches ..20 if function topos:semana1/perdido/bajo_tierra run function topos:semana1/perdido/convertir_esqueleto",
])
_PERDIDO_CASCO = 'head:{id:"minecraft:copper_helmet",count:1}'
fn(S, "semana1/perdido/convertir_zombi", [
    "data merge entity @s {CustomName:" + txt("Minero Perdido", "#C9783E") + ",CanPickUpLoot:0b,"
    'DeathLootTable:"topos:entidades/minero_perdido_zombi",'
    'equipment:{mainhand:{id:"minecraft:stone_pickaxe",count:1},' + _PERDIDO_CASCO + '},'
    "drop_chances:{mainhand:0.0f,head:0.0f}}",
    "tag @s add topos_perdido",
])
fn(S, "semana1/perdido/convertir_esqueleto", [
    "data merge entity @s {CustomName:" + txt("Minero Perdido", "#C9783E") + ",CanPickUpLoot:0b,"
    'DeathLootTable:"topos:entidades/minero_perdido_esqueleto",'
    "equipment:{" + _PERDIDO_CASCO + "},drop_chances:{head:0.0f}}",
    "tag @s add topos_perdido",
])
fn(S, "admin/prueba/minero_perdido", [
    'summon minecraft:zombie ~ ~ ~ {Tags:["topos_visto"]}',
    "execute as @e[type=minecraft:zombie,distance=..1,limit=1,sort=nearest] run function topos:semana1/perdido/convertir_zombi",
    'summon minecraft:skeleton ~2 ~ ~ {Tags:["topos_visto"]}',
    "execute positioned ~2 ~ ~ as @e[type=minecraft:skeleton,distance=..1,limit=1,sort=nearest] run function topos:semana1/perdido/convertir_esqueleto",
    msg("@s", "Dos Mineros Perdidos de prueba (zombi y esqueleto).", "green"),
])

# --- Mineros corruptos ----------------------------------------------------------
fn(S, "semana1/minero/revisar", [
    "tag @s add topos_visto",
    "execute if data entity @s CustomName run return 0",
    "# Bajo tierra, 1 de cada 5 es un Minero Perdido (suelta Engranajes)",
    "execute store result score #r topos run random value 1..100",
    "execute if score #r topos matches ..20 if function topos:semana1/perdido/bajo_tierra run return run function topos:semana1/perdido/convertir_zombi",
    "execute unless entity @s[y=-64,dy=104] run return 0",
    "execute store result score #r topos run random value 1..100",
    "execute if score #r topos matches ..35 run function topos:semana1/minero/convertir",
])
fn(S, "semana1/minero/convertir", [
    "data merge entity @s {CustomName:" + txt("Minero Corrupto", "dark_green") + ",CanPickUpLoot:0b,"
    'equipment:{mainhand:{id:"minecraft:iron_pickaxe",count:1},offhand:{id:"minecraft:raw_copper",count:3},'
    'head:{id:"minecraft:leather_helmet",count:1,components:{"minecraft:dyed_color":4673362}}},'
    "drop_chances:{mainhand:0.05f,offhand:1.0f,head:0.0f}}",
    "attribute @s minecraft:max_health base set 30",
    "attribute @s minecraft:attack_damage base set 4",
    "data modify entity @s Health set value 30f",
    "tag @s add topos_minero",
])
fn(S, "semana1/minero/nuevo", [
    "# Invoca un minero en la posición actual. Queda con la etiqueta topos_nuevo para que el llamador la use.",
    'summon minecraft:zombie ~ ~ ~ {Tags:["topos_visto","topos_nuevo"],PersistenceRequired:1b}',
    "execute as @e[type=minecraft:zombie,tag=topos_nuevo,distance=..1] run function topos:semana1/minero/convertir",
])
fn(S, "semana1/minero/veterano", [
    "function topos:semana1/minero/nuevo",
    "execute as @e[type=minecraft:zombie,tag=topos_nuevo,distance=..1] run function topos:semana1/minero/mejorar",
])
fn(S, "semana1/minero/mejorar", [
    "data merge entity @s {CustomName:" + txt("Minero Veterano", "dark_red") + ","
    'equipment:{mainhand:{id:"minecraft:diamond_pickaxe",count:1},chest:{id:"minecraft:iron_chestplate",count:1}},'
    "drop_chances:{mainhand:0.0f,chest:0.0f}}",
    "attribute @s minecraft:max_health base set 50",
    "attribute @s minecraft:attack_damage base set 7",
    "attribute @s minecraft:scale base set 1.2",
    "data modify entity @s Health set value 50f",
])
fn(S, "semana1/centinela", [
    'summon minecraft:skeleton ~ ~ ~ {Tags:["topos_visto","topos_nuevo"],PersistenceRequired:1b,CustomName:'
    + txt("Centinela de la Mina", "gray") + ',equipment:{head:{id:"minecraft:chainmail_helmet",count:1}},drop_chances:{head:0.0f}}',
])

# --- Trampas de grava -------------------------------------------------------------
fn(S, "semana1/trampa/revisar", [
    "execute if entity @s[tag=topos_disparada] run return run function topos:semana1/trampa/recargar",
    "execute if entity @a[distance=..1.5,gamemode=!spectator,gamemode=!creative] run function topos:semana1/trampa/disparar",
])
grava = 'summon minecraft:falling_block {pos} {{BlockState:"minecraft:gravel",Time:1,DropItem:1b,HurtEntities:1b,FallHurtAmount:2.0f,FallHurtMax:8}}'
fn(S, "semana1/trampa/disparar", [
    "tag @s add topos_disparada",
    "scoreboard players set @s topos_t 120",
    "playsound minecraft:block.gravel.break hostile @a ~ ~ ~ 2 0.5",
    "playsound minecraft:entity.zombie.break_wooden_door hostile @a ~ ~ ~ 1 0.6",
    "particle minecraft:falling_dust{block_state:\"minecraft:gravel\"} ~ ~4 ~ 1 0.2 1 0 40",
    'title @a[distance=..6] actionbar {text:"¡El techo se derrumba!",color:"red"}',
] + [grava.format(pos=f"~{dx} ~4 ~{dz}") for dx in (-1, "", 1) for dz in (-1, "", 1)])
fn(S, "semana1/trampa/recargar", [
    "scoreboard players remove @s topos_t 1",
    "# La grava que cayó se retira a los 6 s (para no bloquear el paso)",
    "execute if score @s topos_t matches 114 run fill ~-2 ~ ~-2 ~2 ~3 ~2 minecraft:air replace minecraft:gravel",
    "execute if score @s topos_t matches 114 run particle minecraft:falling_dust{block_state:\"minecraft:gravel\"} ~ ~1 ~ 1 0.5 1 0 30",
    "execute if score @s topos_t matches ..0 run tag @s remove topos_disparada",
])

# --- Placas ---------------------------------------------------------------------
pl = []
for i in (1, 2, 3):
    pl.append(f"execute unless score #placa{i} topos matches 1 if {has_item(f'placa_{i}')} run function topos:semana1/placas/p{i}")
    fn(S, f"semana1/placas/p{i}", [
        f'clear @s *[minecraft:custom_data~{{topos:"placa_{i}"}}] 1',
        f"scoreboard players set #placa{i} topos 1",
        "scoreboard players add #placas topos 1",
        f'tellraw @a [{PREFIX},{{selector:"@s",color:"aqua"}},{{text:" colocó una placa en la Puerta Sellada (",color:"yellow"}},'
        f'{{score:{{name:"#placas",objective:"topos"}},color:"yellow"}},{{text:"/3).",color:"yellow"}}]',
        "playsound minecraft:block.end_portal_frame.fill master @a ~ ~ ~ 1 0.8",
        "execute if score #placas topos matches 3.. run function topos:semana1/placas/abrir_minas",
    ])
fn(S, "semana1/placas/entregar", pl)
fn(S, "semana1/placas/abrir_minas", [
    "scoreboard players set #minas topos 1",
    "execute if entity @e[type=minecraft:marker,tag=topos_minas_origen] run function topos:minas/puerta/sellada/abrir",
    "execute unless entity @e[type=minecraft:marker,tag=topos_minas_origen] at @e[type=minecraft:marker,tag=topos_a_puerta_minas,limit=1] run function topos:abrir",
    'title @a title {text:"Las Minas Olvidadas",color:"gold"}',
    'title @a subtitle {text:"La Puerta Sellada se abrió. El Capataz espera.",color:"gray"}',
    "execute as @a at @s run playsound minecraft:block.end_portal.spawn master @s ~ ~ ~ 0.6 1",
])

# --- Hierro del ascensor ---------------------------------------------------------
fn(S, "semana1/hierro/depositar", [
    "execute store result score #tengo topos run clear @s minecraft:iron_ingot 0",
    "execute if score #tengo topos matches ..0 run return 0",
    "scoreboard players set #falta topos 64",
    "scoreboard players operation #falta topos -= #hierro topos",
    "scoreboard players operation #tengo topos < #falta topos",
    "execute store result storage topos:tmp n int 1 run scoreboard players get #tengo topos",
    "function topos:semana1/hierro/quitar with storage topos:tmp",
    "scoreboard players operation #hierro topos += #tengo topos",
    f'tellraw @a [{PREFIX},{{selector:"@s",color:"aqua"}},{{text:" entregó ",color:"yellow"}},'
    f'{{score:{{name:"#tengo",objective:"topos"}},color:"yellow"}},{{text:" de hierro. Ascensor: ",color:"yellow"}},'
    f'{{score:{{name:"#hierro",objective:"topos"}},color:"yellow"}},{{text:"/64",color:"yellow"}}]',
    "playsound minecraft:block.anvil.use master @a ~ ~ ~ 1 1.2",
    "execute if score #hierro topos matches 64.. run function topos:semana1/hierro/completo",
])
fn(S, "semana1/hierro/quitar", ["$clear @s minecraft:iron_ingot $(n)"])
fn(S, "semana1/hierro/completo", [
    "execute if entity @e[type=minecraft:marker,tag=topos_minas_origen] run function topos:minas/puerta/pozo/abrir",
    "execute unless entity @e[type=minecraft:marker,tag=topos_minas_origen] at @e[type=minecraft:marker,tag=topos_a_ascensor,limit=1] run function topos:abrir",
    msg("@a", "¡Arreglaron el ascensor de la mina! El Pozo de Bajada ya está abierto.", "gold"),
])

# --- Oleadas de la sala del depósito ---------------------------------------------
fn(S, "semana1/oleada/iniciar", [
    "scoreboard players set #oleada topos 1",
    'title @a[distance=..30] title {text:"Oleada 1",color:"red"}',
    "playsound minecraft:event.raid.horn hostile @a[distance=..40] ~ ~ ~ 1 1.3",
    "function topos:semana1/oleada/ola1",
])
OFF = ["~3 ~ ~", "~-3 ~ ~", "~ ~ ~3", "~ ~ ~-3", "~2 ~ ~2", "~-2 ~ ~-2"]


def ola(n, mineros, centinelas, veteranos):
    lines = []
    for i in range(mineros):
        lines.append(f"execute positioned {OFF[i % len(OFF)]} run function topos:semana1/minero/nuevo")
    for i in range(centinelas):
        lines.append(f"execute positioned {OFF[(i + 3) % len(OFF)]} run function topos:semana1/centinela")
    for i in range(veteranos):
        lines.append("function topos:semana1/minero/veterano")
    lines += ["tag @e[tag=topos_nuevo] add topos_oleada_mob", "tag @e[tag=topos_nuevo] remove topos_nuevo"]
    fn(S, f"semana1/oleada/ola{n}", lines)


ola(1, 4, 0, 0)
ola(2, 4, 2, 0)
ola(3, 5, 2, 1)
fn(S, "semana1/oleada/revisar", [
    "scoreboard players set #cerca topos 0",
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] if entity @a[distance=..30,gamemode=!spectator] run scoreboard players set #cerca topos 1",
    "execute if score #cerca topos matches 0 run return run function topos:semana1/oleada/reiniciar",
    "execute if entity @e[tag=topos_oleada_mob] run return 0",
    "scoreboard players add #oleada topos 1",
    "execute if score #oleada topos matches 4 run return run function topos:semana1/oleada/completar",
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] run function topos:semana1/oleada/siguiente",
])
fn(S, "semana1/oleada/siguiente", [
    'execute if score #oleada topos matches 2 run title @a[distance=..30] title {text:"Oleada 2",color:"red"}',
    'execute if score #oleada topos matches 3 run title @a[distance=..30] title {text:"Oleada final",color:"dark_red"}',
    "playsound minecraft:event.raid.horn hostile @a[distance=..40] ~ ~ ~ 1 1.3",
    "execute if score #oleada topos matches 2 run function topos:semana1/oleada/ola2",
    "execute if score #oleada topos matches 3 run function topos:semana1/oleada/ola3",
])
fn(S, "semana1/oleada/reiniciar", [
    "kill @e[tag=topos_oleada_mob]",
    "scoreboard players set #oleada topos 0",
    msg("@a", "Se salieron todos de la sala del depósito, así que las oleadas empiezan de nuevo.", "red"),
])
fn(S, "semana1/oleada/completar", [
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] run " + summon_item("placa_2", 1, "~ ~1 ~", "Invulnerable:1b"),
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] run " + summon_item("engranaje", 3, "~ ~1 ~", "Invulnerable:1b"),
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] run summon minecraft:item ~ ~1 ~ {Item:{id:\"minecraft:iron_block\",count:4},Invulnerable:1b}",
    'title @a[distance=..60] title {text:"Depósito despejado",color:"gold"}',
    msg("@a", "¡Limpiaron la sala del depósito! Ahí quedó la Placa del Río: quien la agarre abre el paso a las Vías.", "gold"),
])
fn(S, "admin/oleadas_reiniciar", [
    "kill @e[tag=topos_oleada_mob]",
    "scoreboard players set #oleada topos 0",
    msg("@s", "Oleadas reiniciadas.", "green"),
])

# --- El Capataz Hueco (v2: esqueleto, 4 fases, vida virtual) ---------------------------
# El jefe es un esqueleto con 1024 de vida real. Cada tick se mide el daño recibido,
# se resta de una "vida virtual" (#cap_vida) y se le devuelve la vida a 1024. Así la vida
# total no tiene el tope de 1024 de vanilla y escala con el número de jugadores.
ARENA = "@e[type=minecraft:marker,tag=topos_a_arena_capataz,limit=1]"
JEFE = "@e[type=minecraft:skeleton,tag=topos_capataz,limit=1]"
JUG = "@a[distance=..30,gamemode=!spectator,gamemode=!creative]"
VIDA_POR_JUGADOR = 500
VIDA_MINIMA = 2000

# Tiempos de recarga por fase (ticks): fase -> valor
CD = {
    "golpe": {1: 160, 2: 140, 3: 120, 4: 90},
    "embestida": {1: 300, 2: 260, 3: 220, 4: 160},
    "mineros": {1: 400, 2: 360, 3: 320, 4: 300},
    "derrumbe": {2: 240, 3: 200, 4: 160},
    "grito": {3: 500, 4: 400},
    "castigo": {3: 200, 4: 160},
}
DANO = {
    "golpe": {1: 20, 2: 24, 3: 28, 4: 34},
    "embestida": {1: 22, 2: 26, 3: 30, 4: 36},
    "derrumbe": {2: 16, 3: 18, 4: 22},
}


def reset_cd(nombre):
    return [f"execute if score #cap_fase topos matches {f} run scoreboard players set #cd_{nombre} topos {v}"
            for f, v in CD[nombre].items()]


def dano_fase(nombre):
    return [f"execute if score #cap_fase topos matches {f} run scoreboard players set #dmg topos {v}"
            for f, v in DANO[nombre].items()]


fn(S, "admin/jefe/capataz", [
    "execute if score #capataz topos matches 1 run return run " + msg("@s", "El Capataz ya está en combate.", "red"),
    f"execute unless entity {ARENA} run return run " + msg("@s", "Falta el ancla arena_capataz (o está lejos).", "red"),
    f"execute at {ARENA} run function topos:semana1/capataz/iniciar",
])
fn(S, "admin/jefe/capataz_cancelar", [
    "function topos:semana1/capataz/reiniciar",
    msg("@s", "Combate del Capataz cancelado.", "green"),
])
fn(S, "semana1/capataz/despertar", [
    f'tellraw @a [{PREFIX},{{selector:"@p[distance=..14,gamemode=!spectator,gamemode=!creative]",color:"aqua"}},{{text:" pisó la arena y despertó al Capataz Hueco.",color:"red"}}]',
    "function topos:semana1/capataz/iniciar",
])
fn(S, "semana1/capataz/iniciar", [
    "kill @e[tag=topos_capataz]",
    "kill @e[tag=topos_cap_esbirro]",
    "execute store result score #jug topos if entity @a[distance=..30,gamemode=!spectator]",
    "scoreboard players operation #cap_vida topos = #jug topos",
    f"scoreboard players set #k topos {VIDA_POR_JUGADOR}",
    "scoreboard players operation #cap_vida topos *= #k topos",
    f"execute if score #cap_vida topos matches ..{VIDA_MINIMA - 1} run scoreboard players set #cap_vida topos {VIDA_MINIMA}",
    "scoreboard players operation #cap_vmax topos = #cap_vida topos",
    "# Vida de cada capataz de cuadrilla: 60 + 15 por jugador",
    "scoreboard players operation #cuad_vida topos = #jug topos",
    "scoreboard players set #k topos 15",
    "scoreboard players operation #cuad_vida topos *= #k topos",
    "scoreboard players add #cuad_vida topos 60",
    "function topos:semana1/capataz/invocar",
    "scoreboard players set #cd_arqueros topos 100",
    "scoreboard players set #capataz topos 1",
    "scoreboard players set #cap_fase topos 1",
    "scoreboard players set #cap_escudo topos 0",
    "scoreboard players set #cap_vacio topos 0",
    "scoreboard players set #golpe_w topos 0",
    "scoreboard players set #cd_golpe topos 100",
    "scoreboard players set #cd_embestida topos 240",
    "scoreboard players set #cd_mineros topos 300",
    "scoreboard players set #cd_derrumbe topos 240",
    "scoreboard players set #cd_grito topos 500",
    "scoreboard players set #cd_castigo topos 200",
    "scoreboard players set #cd_aura topos 40",
    "execute store result bossbar topos:capataz max run scoreboard players get #cap_vmax topos",
    "execute store result bossbar topos:capataz value run scoreboard players get #cap_vida topos",
    'bossbar set topos:capataz name {text:"El Capataz Hueco · Fase I",color:"gold",bold:true}',
    "bossbar set topos:capataz color yellow",
    "bossbar set topos:capataz players @a[distance=..40]",
    "bossbar set topos:capataz visible true",
    "title @a[distance=..40] times 10 70 20",
    'title @a[distance=..40] title {text:"El Capataz Hueco",color:"gold",bold:true}',
    'title @a[distance=..40] subtitle {text:"Nadie sale de mi mina",color:"gray",italic:true}',
    "playsound minecraft:entity.wither.spawn hostile @a[distance=..40] ~ ~ ~ 0.8 0.7",
    "particle minecraft:large_smoke ~ ~1 ~ 1 2 1 0.05 200 force",
])
fn(S, "semana1/capataz/invocar", [
    'summon minecraft:skeleton ~ ~ ~ {CustomName:' + txt("El Capataz Hueco", "gold", bold=True)
    + ',CustomNameVisible:1b,PersistenceRequired:1b,CanPickUpLoot:0b,DeathLootTable:"minecraft:empty",'
    'Tags:["topos_jefe","topos_capataz"],'
    'equipment:{mainhand:{id:"minecraft:netherite_pickaxe",count:1,components:{"minecraft:enchantments":{"minecraft:sharpness":3}}},'
    'head:{id:"minecraft:chainmail_helmet",count:1}},'
    "drop_chances:{mainhand:0.0f,head:0.0f},"
    'attributes:[{id:"minecraft:max_health",base:1024},{id:"minecraft:scale",base:2.2},'
    '{id:"minecraft:knockback_resistance",base:1.0},{id:"minecraft:attack_damage",base:16},'
    '{id:"minecraft:armor",base:20},{id:"minecraft:armor_toughness",base:8},'
    '{id:"minecraft:movement_speed",base:0.28},{id:"minecraft:follow_range",base:48},'
    '{id:"minecraft:step_height",base:1.5}],Health:1024f}',
    "team join topos_capataz @e[tag=topos_capataz,team=!topos_capataz]",
])
fn(S, "semana1/capataz/tick", [
    "scoreboard players set #cerca topos 0",
    f"execute at {ARENA} if entity @a[distance=..30,gamemode=!spectator] run scoreboard players set #cerca topos 1",
    "execute if score #cerca topos matches 0 run return run function topos:semana1/capataz/sin_jugadores",
    "scoreboard players set #cap_vacio topos 0",
    "# Si el jefe desapareció sin morir (p. ej. /kill o vacío), vuelve al centro con la vida que tenía",
    f"execute unless entity {JEFE} at {ARENA} run function topos:semana1/capataz/invocar",
    f"execute as {JEFE} run function topos:semana1/capataz/vida",
    "execute if score #cap_vida topos matches ..0 run return run function topos:semana1/capataz/victoria",
    "scoreboard players add #cap_t topos 1",
    "scoreboard players operation #m topos = #cap_t topos",
    "scoreboard players operation #m topos %= #4 topos",
    "execute if score #m topos matches 0 run function topos:semana1/capataz/cada4",
    f"execute as {JEFE} at @s run function topos:semana1/capataz/habilidades",
    "execute as @e[type=minecraft:marker,tag=topos_derrumbe] at @s run function topos:semana1/capataz/derrumbe_tick",
    "execute as @e[type=minecraft:marker,tag=topos_embestida] at @s run function topos:semana1/capataz/embestida_tick",
])
fn(S, "semana1/capataz/vida", [
    "execute store result score #hp topos run data get entity @s Health",
    "scoreboard players set #d topos 1024",
    "scoreboard players operation #d topos -= #hp topos",
    "execute if score #cap_escudo topos matches 1 run scoreboard players set #d topos 0",
    "scoreboard players operation #cap_vida topos -= #d topos",
    "execute if score #d topos matches 1.. run data modify entity @s Health set value 1024f",
])
fn(S, "semana1/capataz/cada4", [
    "# v0.9.14: todo lo que invoca el Capataz entra a su equipo (aliados: no se eligen de objetivo)",
    "team join topos_capataz @e[tag=topos_capataz,team=!topos_capataz]",
    "team join topos_capataz @e[tag=topos_cap_esbirro,team=!topos_capataz]",
    "execute store result bossbar topos:capataz value run scoreboard players get #cap_vida topos",
    f"execute at {ARENA} run bossbar set topos:capataz players @a[distance=..40]",
    f"execute as {JEFE} at @s unless entity @e[type=minecraft:marker,tag=topos_a_arena_capataz,distance=..22] run tp @s {ARENA}",
    "scoreboard players operation #pct topos = #cap_vida topos",
    "scoreboard players operation #pct topos *= #100 topos",
    "scoreboard players operation #pct topos /= #cap_vmax topos",
    "execute if score #cap_fase topos matches 1 if score #pct topos matches ..75 run return run function topos:semana1/capataz/fase2",
    "execute if score #cap_fase topos matches 2 if score #pct topos matches ..50 run return run function topos:semana1/capataz/fase3",
    "execute if score #cap_escudo topos matches 1 unless entity @e[tag=topos_cuadrillero] run return run function topos:semana1/capataz/romper_escudo",
    "execute if score #cap_fase topos matches 3 if score #cap_escudo topos matches 2 if score #pct topos matches ..25 run function topos:semana1/capataz/fase4",
])
fn(S, "semana1/capataz/fase2", [
    "scoreboard players set #cap_fase topos 2",
    f"attribute {JEFE} minecraft:movement_speed base set 0.3",
    f"attribute {JEFE} minecraft:attack_damage base set 12",
    'bossbar set topos:capataz name {text:"El Capataz Hueco · Fase II",color:"gold",bold:true}',
    "bossbar set topos:capataz color pink",
    "scoreboard players set #cd_derrumbe topos 60",
    f'execute at {ARENA} run title @a[distance=..40] title {{text:"Fase II",color:"red"}}',
    f'execute at {ARENA} run title @a[distance=..40] subtitle {{text:"¡Mi mina se viene abajo!",color:"red"}}',
    f"execute at {JEFE} run particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1 force",
    f"execute at {JEFE} run playsound minecraft:entity.ravager.roar hostile @a[distance=..40] ~ ~ ~ 1 0.6",
    f"execute at {JEFE} positioned ~4 ~ ~ run function topos:semana1/centinela",
    f"execute at {JEFE} positioned ~-4 ~ ~ run function topos:semana1/centinela",
    "tag @e[tag=topos_nuevo] add topos_cap_esbirro",
    "tag @e[tag=topos_nuevo] remove topos_nuevo",
])
fn(S, "semana1/capataz/fase3", [
    "scoreboard players set #cap_fase topos 3",
    "scoreboard players set #cap_escudo topos 1",
    f"data merge entity {JEFE} {{Glowing:1b}}",
    'bossbar set topos:capataz name [{text:"Escudo del Capataz",color:"light_purple",bold:true},{text:" · derroten a los capataces de cuadrilla",color:"gray"}]',
    "bossbar set topos:capataz color purple",
    "execute store result storage topos:tmp vida int 1 run scoreboard players get #cuad_vida topos",
    "execute if entity @e[type=minecraft:marker,tag=topos_nicho] as @e[type=minecraft:marker,tag=topos_nicho,limit=3,sort=random] at @s run function topos:semana1/capataz/cuadrillero with storage topos:tmp",
    f"execute unless entity @e[type=minecraft:marker,tag=topos_nicho] at {JEFE} positioned ~8 ~ ~ run function topos:semana1/capataz/cuadrillero with storage topos:tmp",
    f"execute unless entity @e[type=minecraft:marker,tag=topos_nicho] at {JEFE} positioned ~-8 ~ ~ run function topos:semana1/capataz/cuadrillero with storage topos:tmp",
    f"execute unless entity @e[type=minecraft:marker,tag=topos_nicho] at {JEFE} positioned ~ ~ ~8 run function topos:semana1/capataz/cuadrillero with storage topos:tmp",
    "scoreboard players set #cd_grito topos 200",
    "scoreboard players set #cd_castigo topos 200",
    f'execute at {ARENA} run title @a[distance=..40] title {{text:"Fase III",color:"light_purple"}}',
    f'execute at {ARENA} run title @a[distance=..40] subtitle {{text:"El Capataz se protege: maten a su cuadrilla",color:"light_purple"}}',
    f"execute at {JEFE} run playsound minecraft:block.beacon.activate hostile @a[distance=..40] ~ ~ ~ 1 0.5",
])
fn(S, "semana1/capataz/cuadrillero", [
    '$summon minecraft:skeleton ~ ~ ~ {CustomName:' + txt("Capataz de Cuadrilla", "dark_purple")
    + ',CustomNameVisible:1b,PersistenceRequired:1b,CanPickUpLoot:0b,Glowing:1b,'
    'Tags:["topos_cuadrillero","topos_cap_esbirro"],'
    'equipment:{mainhand:{id:"minecraft:iron_axe",count:1},chest:{id:"minecraft:iron_chestplate",count:1}},'
    "drop_chances:{mainhand:0.0f,chest:0.0f},"
    'attributes:[{id:"minecraft:max_health",base:$(vida)},{id:"minecraft:scale",base:1.3},'
    '{id:"minecraft:attack_damage",base:8},{id:"minecraft:armor",base:10},{id:"minecraft:follow_range",base:40}],'
    "Health:$(vida)f}",
    "particle minecraft:witch ~ ~1 ~ 0.5 1 0.5 0 40 force",
])
fn(S, "semana1/capataz/romper_escudo", [
    "scoreboard players set #cap_escudo topos 2",
    f"data merge entity {JEFE} {{Glowing:0b}}",
    'bossbar set topos:capataz name {text:"El Capataz Hueco · Fase III",color:"gold",bold:true}',
    "bossbar set topos:capataz color red",
    f'execute at {ARENA} run title @a[distance=..40] title {{text:"¡El escudo cayó!",color:"gold"}}',
    f'execute at {ARENA} run title @a[distance=..40] subtitle {{text:""}}',
    f"execute at {JEFE} run playsound minecraft:block.beacon.deactivate hostile @a[distance=..40] ~ ~ ~ 1 0.6",
    f"execute at {JEFE} run particle minecraft:totem_of_undying ~ ~2 ~ 1 1 1 0.3 80 force",
])
fn(S, "semana1/capataz/fase4", [
    "scoreboard players set #cap_fase topos 4",
    f"attribute {JEFE} minecraft:movement_speed base set 0.34",
    f"attribute {JEFE} minecraft:attack_damage base set 16",
    f"attribute {JEFE} minecraft:scale base set 2.3",
    'bossbar set topos:capataz name {text:"El Capataz Hueco · FURIA",color:"dark_red",bold:true}',
    "bossbar set topos:capataz color red",
    "bossbar set topos:capataz style notched_20",
    f'execute at {ARENA} run title @a[distance=..40] title {{text:"FURIA",color:"dark_red",bold:true}}',
    f'execute at {ARENA} run title @a[distance=..40] subtitle {{text:"El Capataz no se rinde",color:"red"}}',
    f"execute at {JEFE} run particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 2 force",
    f"execute at {JEFE} run playsound minecraft:entity.wither.ambient hostile @a[distance=..40] ~ ~ ~ 1 0.5",
])
fn(S, "semana1/capataz/habilidades", [
    "# Recargas",
    "scoreboard players remove #cd_golpe topos 1",
    "scoreboard players remove #cd_embestida topos 1",
    "scoreboard players remove #cd_mineros topos 1",
    "execute if score #cap_fase topos matches 2.. run scoreboard players remove #cd_derrumbe topos 1",
    "execute if score #cap_fase topos matches 3.. run scoreboard players remove #cd_grito topos 1",
    "execute if score #cap_fase topos matches 3.. run scoreboard players remove #cd_castigo topos 1",
    "execute if score #cap_fase topos matches 4 run scoreboard players remove #cd_aura topos 1",
    "# Golpe sísmico: se queda quieto (aviso) y golpea a 5 bloques",
    "execute if score #golpe_w topos matches 1.. run function topos:semana1/capataz/golpe_carga",
    "execute if score #cd_golpe topos matches ..0 run function topos:semana1/capataz/aviso_golpe",
    "execute if score #cd_embestida topos matches ..0 run function topos:semana1/capataz/embestida",
    "execute if score #cd_mineros topos matches ..0 run function topos:semana1/capataz/invocar_mineros",
    "execute if score #cd_derrumbe topos matches ..0 run function topos:semana1/capataz/derrumbe",
    "execute if score #cd_grito topos matches ..0 run function topos:semana1/capataz/grito",
    "execute if score #cd_castigo topos matches ..0 run function topos:semana1/capataz/castigo",
    "execute if score #cd_aura topos matches ..0 run function topos:semana1/capataz/aura",
    "# Arqueros de los balcones: reaparecen en sus puestos cada 20 s",
    "scoreboard players remove #cd_arqueros topos 1",
    "execute if score #cd_arqueros topos matches ..0 run function topos:semana1/capataz/arqueros",
])
fn(S, "semana1/capataz/arqueros", [
    "scoreboard players set #cd_arqueros topos 400",
    "execute as @e[type=minecraft:marker,tag=topos_arquero] at @s unless entity @e[type=minecraft:skeleton,tag=topos_arquero_mob,distance=..3] run function topos:semana1/capataz/arquero",
])
fn(S, "semana1/capataz/arquero", [
    'summon minecraft:skeleton ~ ~ ~ {Tags:["topos_visto","topos_cap_esbirro","topos_arquero_mob"],PersistenceRequired:1b,'
    f'CustomName:{txt("Arquero de la Cuadrilla", "gray")},DeathLootTable:"minecraft:empty",'
    'equipment:{mainhand:{id:"minecraft:bow",count:1,components:{"minecraft:enchantments":{"minecraft:power":2}}},head:{id:"minecraft:leather_helmet",count:1}},'
    "drop_chances:{mainhand:0.0f,head:0.0f},"
    'attributes:[{id:"minecraft:max_health",base:24},{id:"minecraft:movement_speed",base:0.0},{id:"minecraft:follow_range",base:40},'
    '{id:"minecraft:knockback_resistance",base:1.0}],Health:24f}',
    "particle minecraft:large_smoke ~ ~1 ~ 0.3 0.6 0.3 0.01 12",
])
fn(S, "semana1/capataz/aviso_golpe", reset_cd("golpe") + [
    "scoreboard players set #golpe_w topos 30",
    "execute if score #cap_fase topos matches 4 run scoreboard players set #golpe_w topos 20",
    "effect give @s minecraft:slowness 2 9 true",
    "playsound minecraft:block.anvil.place hostile @a[distance=..30] ~ ~ ~ 1 0.5",
    'title @a[distance=..8] actionbar {text:"¡El Capataz levanta el pico! Aléjate",color:"gold"}',
])
fn(S, "semana1/capataz/golpe_carga", [
    "scoreboard players remove #golpe_w topos 1",
    "particle minecraft:dust{color:[1.0,0.45,0.0],scale:1.5} ~ ~0.2 ~ 2.5 0 2.5 0 16 force",
    "execute if score #golpe_w topos matches 0 run function topos:semana1/capataz/golpe",
])
fn(S, "semana1/capataz/golpe", dano_fase("golpe") + [
    "execute store result storage topos:tmp dmg int 1 run scoreboard players get #dmg topos",
    "execute as @a[distance=..5,gamemode=!spectator,gamemode=!creative] run function topos:semana1/capataz/danar with storage topos:tmp",
    "particle minecraft:explosion ~ ~0.5 ~ 2 0.2 2 0 12 force",
    'particle minecraft:block{block_state:"minecraft:deepslate"} ~ ~0.2 ~ 2.5 0.1 2.5 0 150 force',
    "playsound minecraft:entity.generic.explode hostile @a[distance=..30] ~ ~ ~ 1 0.7",
])
fn(S, "semana1/capataz/danar", [
    f"$damage @s $(dmg) minecraft:mob_attack by {JEFE}",
    "effect give @s minecraft:slowness 2 1",
])
fn(S, "semana1/capataz/embestida", reset_cd("embestida") + [
    f'execute as {JUG.replace("..30", "6..25")} at @s run summon minecraft:marker ~ ~ ~ {{Tags:["topos_embestida"]}}'.replace("gamemode=!creative]", "gamemode=!creative,sort=random,limit=1]"),
    "execute unless entity @e[type=minecraft:marker,tag=topos_embestida] run return 0",
    "playsound minecraft:entity.ravager.step hostile @a[distance=..30] ~ ~ ~ 1 0.5",
    'title @a[distance=..30] actionbar {text:"¡El Capataz va a embestir! Sal del círculo rojo",color:"red"}',
])
fn(S, "semana1/capataz/embestida_tick", [
    "scoreboard players add @s topos_t 1",
    "execute if score @s topos_t matches ..24 run particle minecraft:dust{color:[0.9,0.0,0.0],scale:2.0} ~ ~0.1 ~ 1.5 0 1.5 0 10 force",
    f"execute if score @s topos_t matches ..24 at {JEFE} facing entity @s feet run particle minecraft:crit ^ ^1 ^2 0.2 0.2 0.2 0 5 force",
    "execute if score @s topos_t matches 25.. run function topos:semana1/capataz/embestida_golpe",
])
fn(S, "semana1/capataz/embestida_golpe", dano_fase("embestida") + [
    f"tp {JEFE} @s",
    "execute store result storage topos:tmp dmg int 1 run scoreboard players get #dmg topos",
    "execute as @a[distance=..3,gamemode=!spectator,gamemode=!creative] run function topos:semana1/capataz/danar with storage topos:tmp",
    "particle minecraft:explosion ~ ~0.5 ~ 1 0.2 1 0 6 force",
    "playsound minecraft:entity.iron_golem.attack hostile @a[distance=..30] ~ ~ ~ 1.5 0.5",
    "kill @s",
])
fn(S, "semana1/capataz/invocar_mineros", reset_cd("mineros") + [
    "execute store result score #n topos if entity @e[tag=topos_cap_esbirro]",
    "execute if score #n topos matches 8.. run return 0",
    "execute positioned ~2 ~ ~ run function topos:semana1/minero/nuevo",
    "execute positioned ~-2 ~ ~ run function topos:semana1/minero/nuevo",
    "execute if score #cap_fase topos matches 2.. positioned ~ ~ ~2 run function topos:semana1/minero/nuevo",
    "execute if score #cap_fase topos matches 2.. positioned ~ ~ ~-2 run function topos:semana1/centinela",
    "execute if score #cap_fase topos matches 4 positioned ~2 ~ ~2 run function topos:semana1/minero/veterano",
    "tag @e[tag=topos_nuevo] add topos_cap_esbirro",
    "tag @e[tag=topos_nuevo] remove topos_nuevo",
    "playsound minecraft:entity.zombie.ambient hostile @a[distance=..30] ~ ~ ~ 1 0.5",
    'title @a[distance=..30] actionbar {text:"¡A trabajar, mineros!",color:"dark_green"}',
])
fn(S, "semana1/capataz/derrumbe", reset_cd("derrumbe") + [
    "scoreboard players set #n topos 3",
    "execute if score #cap_fase topos matches 3 run scoreboard players set #n topos 4",
    "execute if score #cap_fase topos matches 4 run scoreboard players set #n topos 5",
    f'execute if score #n topos matches 3 as {JUG.replace("..30", "..25")[:-1]},sort=random,limit=3] at @s run summon minecraft:marker ~ ~ ~ {{Tags:["topos_derrumbe"]}}',
    f'execute if score #n topos matches 4 as {JUG.replace("..30", "..25")[:-1]},sort=random,limit=4] at @s run summon minecraft:marker ~ ~ ~ {{Tags:["topos_derrumbe"]}}',
    f'execute if score #n topos matches 5 as {JUG.replace("..30", "..25")[:-1]},sort=random,limit=5] at @s run summon minecraft:marker ~ ~ ~ {{Tags:["topos_derrumbe"]}}',
    "playsound minecraft:block.gravel.break hostile @a[distance=..30] ~ ~ ~ 1.5 0.5",
])
fn(S, "semana1/capataz/derrumbe_tick", [
    "scoreboard players add @s topos_t 1",
    'execute if score @s topos_t matches ..39 run particle minecraft:falling_dust{block_state:"minecraft:gravel"} ~ ~4 ~ 1 0.2 1 0 3 force',
    "execute if score @s topos_t matches ..39 run particle minecraft:dust{color:[1.0,0.1,0.0],scale:1.0} ~ ~0.1 ~ 1 0 1 0 4 force",
    "execute if score @s topos_t matches 40.. run function topos:semana1/capataz/derrumbe_cae",
])
fn(S, "semana1/capataz/derrumbe_cae", dano_fase("derrumbe") + [
    'particle minecraft:block{block_state:"minecraft:gravel"} ~ ~1 ~ 1 1 1 0 80 force',
    "playsound minecraft:block.gravel.fall hostile @a[distance=..20] ~ ~ ~ 2 0.5",
    "playsound minecraft:entity.generic.explode hostile @a[distance=..20] ~ ~ ~ 0.6 1.4",
    "execute store result storage topos:tmp dmg int 1 run scoreboard players get #dmg topos",
    "execute as @a[distance=..2,gamemode=!spectator,gamemode=!creative] run function topos:semana1/capataz/danar_derrumbe with storage topos:tmp",
    "kill @s",
])
fn(S, "semana1/capataz/danar_derrumbe", ["$damage @s $(dmg) minecraft:falling_block"])
fn(S, "semana1/capataz/grito", reset_cd("grito") + [
    "playsound minecraft:entity.warden.roar hostile @a[distance=..40] ~ ~ ~ 1.5 0.7",
    "particle minecraft:sonic_boom ~ ~2 ~ 0 0 0 0 1 force",
    'title @a[distance=..30] actionbar {text:"¡El grito del Capataz apaga las luces!",color:"dark_purple"}',
    f"effect give {JUG} minecraft:darkness 6 0",
    f"effect give {JUG} minecraft:slowness 4 0",
    f"execute as {JUG} run damage @s 8 minecraft:sonic_boom by @e[type=minecraft:skeleton,tag=topos_capataz,limit=1]",
])
fn(S, "semana1/capataz/castigo", reset_cd("castigo") + [
    "# Castiga a quien se esconde lejos (a más de 18 bloques) dentro de la arena",
    f"execute at {ARENA} as @a[distance=..30,gamemode=!spectator,gamemode=!creative] at @s unless entity {JEFE.replace('limit=1', 'distance=..18')} run function topos:semana1/capataz/castigar",
])
fn(S, "semana1/capataz/castigar", [
    "damage @s 10 minecraft:magic",
    "effect give @s minecraft:glowing 5 0",
    "particle minecraft:soul ~ ~1 ~ 0.4 0.8 0.4 0.02 20 force",
    'title @s actionbar {text:"«No te escondas en mi mina»",color:"dark_purple",italic:true}',
])
fn(S, "semana1/capataz/aura", [
    "scoreboard players set #cd_aura topos 40",
    "particle minecraft:soul_fire_flame ~ ~0.3 ~ 2 0.1 2 0 40 force",
    "effect give @a[distance=..4,gamemode=!spectator,gamemode=!creative] minecraft:wither 4 2",
])
fn(S, "semana1/capataz/sin_jugadores", [
    "scoreboard players add #cap_vacio topos 1",
    "execute if score #cap_vacio topos matches 600.. run function topos:semana1/capataz/reiniciar",
])
fn(S, "semana1/capataz/reiniciar", [
    "scoreboard players set #capataz topos 0",
    "bossbar set topos:capataz visible false",
    "bossbar set topos:capataz style notched_10",
    "kill @e[tag=topos_capataz]",
    "kill @e[tag=topos_cap_esbirro]",
    "kill @e[type=minecraft:marker,tag=topos_derrumbe]",
    "kill @e[type=minecraft:marker,tag=topos_embestida]",
    msg("@a", "El Capataz Hueco se regresó a las sombras. Tranquilos, respiren y vuelvan cuando estén listos.", "red"),
])
fn(S, "semana1/capataz/victoria", [
    "scoreboard players set #capataz topos 0",
    "scoreboard players set #capataz_vencido topos 1",
    "bossbar set topos:capataz visible false",
    "bossbar set topos:capataz style notched_10",
    f"execute at {JEFE} run particle minecraft:explosion_emitter ~ ~1 ~ 1 1 1 0 3 force",
    "kill @e[tag=topos_capataz]",
    "kill @e[tag=topos_cap_esbirro]",
    "kill @e[type=minecraft:marker,tag=topos_derrumbe]",
    "kill @e[type=minecraft:marker,tag=topos_embestida]",
    "title @a times 10 100 30",
    'title @a title {text:"¡El Capataz Hueco cayó!",color:"gold",bold:true}',
    'title @a subtitle {text:"Primer fragmento de la Llave de Topos",color:"gray"}',
    "execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
    f"execute at {ARENA} as @a[distance=..30,gamemode=!spectator] run function topos:semana1/capataz/recompensa",
    f"execute at {ARENA} run " + summon_item("fragmento_piedra", 1, "~ ~1 ~", "Invulnerable:1b,Glowing:1b,PickupDelay:40"),
    f"execute at {ARENA} run particle minecraft:totem_of_undying ~ ~1 ~ 1 1 1 0.5 200 force",
])
fn(S, "semana1/capataz/recompensa", [
    give("engranaje", 6),
    give("nucleo", 2),
    "xp add @s 15 levels",
    msg("@s", "Recibiste 6 Engranajes, 2 Núcleos y 15 niveles.", "green"),
])


# --- Tablas de botín de las Minas (formato 26.3) ----------------------------------------
def _cnt(a, b):
    return {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": a, "max": b}}


def it(name, w, a=1, b=1):
    e = {"type": "minecraft:item", "name": name, "weight": w}
    if (a, b) != (1, 1):
        e["modifier"] = _cnt(a, b)
    return e


def libro(ench, lvl, w):
    return {"type": "minecraft:item", "name": "minecraft:book", "weight": w,
            "modifier": {"type": "minecraft:set_enchantments", "enchantments": {ench: lvl}}}


def custom(key, w, color, nombre):
    base = {"engranaje": "minecraft:jigsaw", "nucleo": "minecraft:structure_block",
            "perla_abisal": "minecraft:command_block"}[key]
    modelo = {"engranaje": "minecraft:copper_nugget", "nucleo": "minecraft:echo_shard",
              "perla_abisal": "minecraft:heart_of_the_sea"}[key]
    return {"type": "minecraft:item", "name": base, "weight": w, "modifier": {
        "type": "minecraft:set_components", "components": {
            "minecraft:item_name": {"text": nombre, "color": color},
            "minecraft:item_model": modelo,
            "minecraft:custom_data": {"topos": key},
            "minecraft:enchantment_glint_override": True,
            "minecraft:lore": [{"text": "Material de TOPOS", "color": "dark_aqua", "italic": False}]}}}


ESQ = lambda w: custom("engranaje", w, "#C9783E", "Engranaje del Minero Perdido")
NUC = lambda w: custom("nucleo", w, "gold", "Núcleo de Cobre Cargado")
VACIO = lambda w: {"type": "minecraft:empty", "weight": w}

BOTIN = {
    "t1": [
        (4, 6, [it("minecraft:iron_ingot", 20, 2, 6), it("minecraft:raw_copper", 20, 3, 9), it("minecraft:coal", 20, 4, 12),
                it("minecraft:bread", 15, 2, 5), it("minecraft:torch", 15, 6, 16), it("minecraft:rail", 10, 4, 12)]),
        (1, 1, [VACIO(80), it("minecraft:diamond_pickaxe", 8), it("minecraft:bucket", 12)]),
    ],
    "t2": [
        (4, 7, [it("minecraft:gold_ingot", 15, 2, 6), it("minecraft:redstone", 15, 4, 12), it("minecraft:lapis_lazuli", 15, 4, 12),
                it("minecraft:cooked_beef", 15, 3, 6), it("minecraft:iron_ingot", 15, 3, 8), it("minecraft:experience_bottle", 10, 2, 5),
                libro("minecraft:efficiency", 2, 5), libro("minecraft:protection", 2, 5), libro("minecraft:unbreaking", 2, 5)]),
        (1, 1, [VACIO(70), it("minecraft:diamond", 15, 1, 2), ESQ(15)]),
    ],
    "t3": [
        (5, 8, [it("minecraft:diamond", 15, 1, 3), it("minecraft:golden_apple", 10), it("minecraft:ender_pearl", 10, 1, 3),
                it("minecraft:experience_bottle", 15, 4, 8), it("minecraft:gold_ingot", 15, 4, 8), it("minecraft:cooked_beef", 10, 4, 8),
                libro("minecraft:efficiency", 4, 6), libro("minecraft:fortune", 2, 6), libro("minecraft:protection", 3, 6), libro("minecraft:sharpness", 3, 6)]),
        (1, 1, [VACIO(55), ESQ(30), it("minecraft:diamond_chestplate", 15)]),
    ],
    "t4": [
        (6, 9, [it("minecraft:diamond", 18, 3, 6), it("minecraft:golden_apple", 15, 1, 2), it("minecraft:ancient_debris", 10, 1, 2),
                it("minecraft:netherite_scrap", 6), it("minecraft:experience_bottle", 15, 6, 12), it("minecraft:ender_pearl", 10, 2, 4),
                libro("minecraft:fortune", 3, 6), libro("minecraft:unbreaking", 3, 6), libro("minecraft:sharpness", 5, 4)]),
        (1, 2, [VACIO(50), NUC(20), ESQ(20), it("minecraft:netherite_upgrade_smithing_template", 8), libro("minecraft:mending", 1, 6)]),
    ],
}
for tier, pools in BOTIN.items():
    js(S, f"data/topos/loot_table/minas/{tier}.json", {
        "type": "minecraft:chest",
        "pools": [{"rolls": {"type": "minecraft:uniform", "min": a, "max": b} if a != b else a, "entries": e} for a, b, e in pools],
    })
for _m in ("zombi", "esqueleto"):
    _vanilla = {"zombi": "minecraft:entities/zombie", "esqueleto": "minecraft:entities/skeleton"}[_m]
    js(S, f"data/topos/loot_table/entidades/minero_perdido_{_m}.json", {
        "type": "minecraft:entity",
        "pools": [
            {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": _vanilla}]},
            {"rolls": 1, "entries": [ESQ(1)]},
            {"rolls": 1, "entries": [VACIO(70), ESQ(30)]},
        ],
    })
# ---------------------------------------------------------------------------
# Señales de las Minas (v0.9.9): la dificultad sube cada día con mecánicas nuevas que se acumulan.
# Día 2 Topos + antorchas apagadas · Día 3 tormenta de cobre + herrumbre · Día 4 Guardián de la ruina
# + zombis que cavan · Día 5 sin regeneración en la Luna de Sangre + el Marcado.
_MENAS_C = ["coal_ore", "iron_ore", "copper_ore", "redstone_ore", "lapis_ore"]
_MENAS_V = ["gold_ore", "diamond_ore", "emerald_ore"]
_MENAS = [(m, 0) for m in _MENAS_C] + [(m, 1) for m in _MENAS_V]
_MENAS = _MENAS + [("deepslate_" + m, v) for m, v in _MENAS]
_NO_OBRAS = ("unless entity @e[type=minecraft:marker,tag=topos_camp_origen,distance=..70] "
             "unless entity @e[type=minecraft:marker,tag=topos_minas_origen,distance=..120]")
fn(S, "senales/load", [
    "scoreboard objectives add topos_topo dummy",
    "scoreboard objectives add topos_topov dummy",
] + [f"scoreboard objectives add t_{m} minecraft.mined:minecraft.{m}" for m, _ in _MENAS])
fn(S, "senales/segundo", [
    "execute unless score #dia topos matches 2.. run return 0",
    "function topos:senales/topos",
    "# Los Mineros Perdidos apagan las antorchas que tengan cerca (no en el Campamento ni en las Minas)",
    f"execute as @e[tag=topos_perdido] at @s {_NO_OBRAS} run function topos:senales/apagar",
    "execute unless score #dia topos matches 3.. run return 0",
    "execute if predicate topos:senales/tormenta as @a[gamemode=survival] at @s run function topos:senales/tormenta",
    "execute unless score #dia topos matches 4.. run return 0",
    "execute as @e[type=minecraft:zombie,tag=topos_perdido] at @s if entity @a[gamemode=survival,distance=..16] "
    f"{_NO_OBRAS} run function topos:senales/cavar",
    "execute as @e[type=minecraft:zombie,tag=topos_minero] at @s if entity @a[gamemode=survival,distance=..16] "
    f"{_NO_OBRAS} run function topos:senales/cavar",
    "execute unless score #dia topos matches 5.. run return 0",
    "function topos:senales/luna",
    "execute unless score #dia topos matches 6.. run return 0",
    "function topos:senales/temblor_reloj",
])
# --- Día 2: Topos ---
fn(S, "senales/topos", [
    "# Cuenta las menas picadas en el último segundo (comunes y valiosas)",
] + [f"execute as @a[scores={{t_{m}=1..}}] run scoreboard players operation @s {'topos_topov' if v else 'topos_topo'} += @s t_{m}" for m, v in _MENAS]
  + [f"scoreboard players reset @a t_{m}" for m, _ in _MENAS] + [
    "execute as @a[scores={topos_topov=1..}] at @s run function topos:senales/topo_tirar {p:20}",
    "execute as @a[scores={topos_topo=1..},tag=!topos_topo_ya] at @s run function topos:senales/topo_tirar {p:5}",
    "tag @a remove topos_topo_ya",
    "scoreboard players reset @a topos_topo",
    "scoreboard players reset @a topos_topov",
])
fn(S, "senales/topo_tirar", [
    "tag @s add topos_topo_ya",
    "execute store result score #r topos run random value 1..100",
    "$execute if score #r topos matches ..$(p) run function topos:senales/topo_salir",
])
_TOPO = ('summon minecraft:silverfish ~ ~ ~ {CustomName:' + txt("Topo", "#8B5A2B") + ',Tags:["topos_visto","topos_topo"]}')
fn(S, "senales/topo_salir", [
    _TOPO, _TOPO, _TOPO, _TOPO,
    "playsound minecraft:block.rooted_dirt.break hostile @a[distance=..16] ~ ~ ~ 1 0.5",
    "particle minecraft:block{block_state:\"minecraft:dirt\"} ~ ~0.5 ~ 0.6 0.4 0.6 0 40",
    'title @s actionbar {text:"¡Topos! Salieron de la piedra",color:"#8B5A2B"}',
])
fn(S, "senales/apagar", [
    "execute unless block ~ ~ ~ #minecraft:air run return 0",
    "fill ~-3 ~-1 ~-3 ~3 ~2 ~3 minecraft:air replace minecraft:torch",
    "fill ~-3 ~-1 ~-3 ~3 ~2 ~3 minecraft:air replace minecraft:wall_torch",
])
# --- Día 3: tormenta de cobre + herrumbre ---
js(S, "data/topos/predicate/senales/tormenta.json", {"type": "minecraft:weather_check", "thundering": True})
js(S, "data/topos/tags/item/conductor.json", {"values": [
    f"minecraft:{m}_{p}" for m in ("iron", "copper", "chainmail") for p in ("helmet", "chestplate", "leggings", "boots")
] + [f"minecraft:{m}_{p}" for m in ("iron", "copper") for p in ("sword", "pickaxe", "axe", "shovel", "hoe")]})
fn(S, "senales/tormenta", [
    "# A la intemperie y con metal encima: 1 de cada 45 segundos cae un rayo. El Cobre Cargado lo evita.",
    'execute if items entity @s armor.* *[minecraft:custom_data~{topos_set:"cobre"}] run return 0',
    'execute if items entity @s armor.* *[minecraft:custom_data~{topos_set:"marea"}] run return 0',
    "execute unless items entity @s armor.* #topos:conductor unless items entity @s weapon.* #topos:conductor run return 0",
    "execute positioned over motion_blocking unless entity @s[distance=..1.5] run return 0",
    "execute store result score #r topos run random value 1..45",
    "execute unless score #r topos matches 1 run return 0",
    'title @s actionbar {text:"El metal atrae al rayo...",color:"aqua"}',
    "summon minecraft:lightning_bolt ~ ~ ~",
])
js(S, "data/topos/advancement/senales/herrumbre.json", {
    "criteria": {"golpe": {"trigger": "minecraft:entity_hurt_player",
                           "conditions": {"damage": {"source_entity": {"entity_type": "minecraft:zombie"}}}}},
    "rewards": {"function": "topos:senales/herrumbre"},
})
fn(S, "senales/herrumbre", [
    "advancement revoke @s only topos:senales/herrumbre",
    "execute unless score #dia topos matches 3.. run return 0",
    "execute store result score #r topos run random value 1..100",
    "execute unless score #r topos matches ..30 run return 0",
    "effect give @s minecraft:weakness 6 0",
    'title @s actionbar {text:"Te oxidaron: Debilidad",color:"#6E9E7E"}',
    "particle minecraft:wax_off ~ ~1 ~ 0.4 0.6 0.4 0 15",
])
# --- Día 4: Guardián de la ruina + zombis que cavan ---
js(S, "data/topos/advancement/senales/cofre.json", {
    "criteria": {"cofre": {"trigger": "minecraft:player_generates_container_loot",
                           "conditions": {"loot_tables": "#topos:cofres_estructura"}}},
    "rewards": {"function": "topos:senales/cofre"},
})
fn(S, "senales/cofre", [
    "advancement revoke @s only topos:senales/cofre",
    "execute unless score #dia topos matches 4.. run return 0",
    "execute at @s if entity @e[type=minecraft:marker,tag=topos_camp_origen,distance=..70] run return 0",
    "execute at @s if entity @e[type=minecraft:marker,tag=topos_minas_origen,distance=..120] run return 0",
    "execute store result score #r topos run random value 1..100",
    "execute unless score #r topos matches ..25 run return 0",
    "execute at @s run function topos:senales/guardian",
])
fn(S, "senales/guardian", [
    'summon minecraft:vindicator ~ ~ ~ {CustomName:' + txt("Guardián de la Ruina", "dark_red", bold=True) + ','
    'PersistenceRequired:1b,Tags:["topos_visto","topos_guardian"],DeathLootTable:"topos:entidades/guardian_ruina",'
    'equipment:{mainhand:{id:"minecraft:iron_axe",count:1},head:{id:"minecraft:iron_helmet",count:1},'
    'chest:{id:"minecraft:iron_chestplate",count:1}},drop_chances:{mainhand:0.0f,head:0.0f,chest:0.0f}}',
    "execute as @e[type=minecraft:vindicator,tag=topos_guardian,distance=..1] run attribute @s minecraft:max_health base set 60",
    "execute as @e[type=minecraft:vindicator,tag=topos_guardian,distance=..1] run data modify entity @s Health set value 60f",
    "effect give @e[type=minecraft:vindicator,tag=topos_guardian,distance=..1] minecraft:glowing 30 0 true",
    "particle minecraft:soul ~ ~1 ~ 0.6 1 0.6 0.02 40",
    "playsound minecraft:entity.wither_skeleton.ambient hostile @a[distance=..20] ~ ~ ~ 1 0.5",
    'tellraw @a[distance=..30] {text:"Al abrir el cofre despertó el Guardián de la Ruina.",color:"dark_red",italic:true}',
])
js(S, "data/topos/loot_table/entidades/guardian_ruina.json", {
    "type": "minecraft:entity",
    "pools": [
        {"rolls": {"type": "minecraft:uniform", "min": 2, "max": 3},
         "entries": [it("minecraft:emerald", 30, 2, 6), it("minecraft:iron_ingot", 30, 3, 8), it("minecraft:gold_ingot", 20, 2, 5),
                     it("minecraft:experience_bottle", 20, 3, 6)]},
        {"rolls": 1, "entries": [VACIO(60), ESQ(40)]},
    ],
})
js(S, "data/topos/tags/block/cavable.json", {"values": [
    f"minecraft:{b}" for b in ("stone", "deepslate", "dirt", "coarse_dirt", "rooted_dirt", "gravel", "granite", "diorite",
                               "andesite", "tuff", "calcite", "netherrack", "sand", "clay", "grass_block", "mud")]})
fn(S, "senales/cavar", [
    "# Un zombi con pico rompe la piedra entre él y el jugador más cercano (1 vez cada ~2 s)",
    "execute store result score #r topos run random value 1..2",
    "execute unless score #r topos matches 1 run return 0",
    "execute facing entity @a[gamemode=survival,distance=..16,limit=1,sort=nearest] feet positioned ^ ^ ^1 run function topos:senales/cavar_aqui",
])
fn(S, "senales/cavar_aqui", [
    "execute if block ~ ~ ~ #topos:cavable run setblock ~ ~ ~ minecraft:air destroy",
    "execute if block ~ ~1 ~ #topos:cavable run setblock ~ ~1 ~ minecraft:air destroy",
])
# --- Día 5: Luna de Sangre sin regeneración + el Marcado ---
fn(S, "senales/luna", [
    "execute if score #activa ls matches 1 unless score #luna_senal topos matches 1 run function topos:senales/luna_empieza",
    "execute unless score #activa ls matches 1 if score #luna_senal topos matches 1 run function topos:senales/luna_termina",
    "execute unless score #luna_senal topos matches 1 run return 0",
    "execute unless entity @a[tag=topos_marcado,gamemode=survival] run function topos:senales/marcar",
    "effect give @a[tag=topos_marcado] minecraft:glowing 3 0 true",
    "scoreboard players add #marca_t topos 1",
    "execute if score #marca_t topos matches 12.. at @a[tag=topos_marcado,limit=1] run function topos:senales/marca_oleada",
])
fn(S, "senales/luna_empieza", [
    "scoreboard players set #luna_senal topos 1",
    "gamerule minecraft:natural_health_regeneration false",
    'tellraw @a {text:"La Luna de Sangre seca la sangre: esta noche nadie se cura solo.",color:"dark_red",italic:true}',
    "function topos:senales/marcar",
])
fn(S, "senales/luna_termina", [
    "scoreboard players set #luna_senal topos 0",
    "gamerule minecraft:natural_health_regeneration true",
    "effect clear @a[tag=topos_marcado] minecraft:glowing",
    "tag @a remove topos_marcado",
    'tellraw @a {text:"Amanece. Ya pueden curarse otra vez.",color:"gold",italic:true}',
])
fn(S, "senales/marcar", [
    "tag @a remove topos_marcado",
    "scoreboard players set #marca_t topos 0",
    "tag @r[gamemode=survival] add topos_marcado",
    'execute as @a[tag=topos_marcado] run tellraw @a [{selector:"@s",color:"red",bold:true},{text:" fue Marcado por la Luna: brilla y atrae a los monstruos. ¡Protéjanlo!",color:"dark_red"}]',
])
fn(S, "senales/marca_oleada", [
    "scoreboard players set #marca_t topos 0",
    'summon minecraft:zombie ~ ~ ~ {Tags:["topos_visto","topos_marca_mob"]}',
    'summon minecraft:zombie ~ ~ ~ {Tags:["topos_visto","topos_marca_mob"]}',
    "spreadplayers ~ ~ 4 10 false @e[type=minecraft:zombie,tag=topos_marca_mob,distance=..1]",
    "tag @e[type=minecraft:zombie,tag=topos_marca_mob] remove topos_marca_mob",
])
# --- Día 6: Temblores ---
fn(S, "senales/temblor_reloj", [
    "# Cada 8 a 12 minutos tiembla la tierra",
    "execute unless score #temblor_max topos matches 1.. store result score #temblor_max topos run random value 480..720",
    "scoreboard players add #temblor_t topos 1",
    "execute if score #temblor_t topos < #temblor_max topos run return 0",
    "scoreboard players set #temblor_t topos 0",
    "execute store result score #temblor_max topos run random value 480..720",
    "function topos:senales/temblor",
])
fn(S, "senales/temblor", [
    'tellraw @a {text:"La tierra tiembla... algo despierta bajo las Minas.",color:"dark_red",italic:true}',
    f"execute as @a[gamemode=survival] at @s {_NO_OBRAS} run function topos:senales/temblor_jugador",
])
_GRAVA = ('summon minecraft:falling_block ~{dx} ~6 ~{dz} {{BlockState:{{Name:"minecraft:gravel"}},Time:1,DropItem:1b,HurtEntities:1b,'
          'FallHurtAmount:2f,FallHurtMax:6}}')
fn(S, "senales/temblor_jugador", [
    "effect give @s minecraft:nausea 6 0 true",
    "effect give @s minecraft:slowness 4 1 true",
    "playsound minecraft:entity.warden.emerge hostile @s ~ ~ ~ 1 0.6",
    "playsound minecraft:block.basalt.break hostile @s ~ ~ ~ 1 0.5",
    "particle minecraft:block{block_state:\"minecraft:stone\"} ~ ~ ~ 4 0.3 4 0 200",
] + [f"execute positioned ~{dx} ~6 ~{dz} if block ~ ~ ~ #minecraft:air run " + _GRAVA.format(dx="", dz="").replace("~6", "~")
     for dx, dz in ((2, 1), (-2, 2), (1, -3), (-3, -1), (3, 3))] + [
    "# La grieta: sale una cuadrilla de esqueletos mineros (Mineros Perdidos, sueltan Engranajes)",
    'summon minecraft:skeleton ~ ~ ~ {Tags:["topos_visto","topos_grieta"]}',
    'summon minecraft:skeleton ~ ~ ~ {Tags:["topos_visto","topos_grieta"]}',
    'summon minecraft:skeleton ~ ~ ~ {Tags:["topos_visto","topos_grieta"]}',
    "execute as @e[type=minecraft:skeleton,tag=topos_grieta,distance=..1] run function topos:senales/grieta_minero",
    "spreadplayers ~ ~ 3 8 false @e[type=minecraft:skeleton,tag=topos_grieta,distance=..1]",
    "execute as @e[type=minecraft:skeleton,tag=topos_grieta] at @s run particle minecraft:block{block_state:\"minecraft:coarse_dirt\"} ~ ~0.5 ~ 0.4 0.4 0.4 0 30",
    "tag @e[type=minecraft:skeleton,tag=topos_grieta] remove topos_grieta",
])
fn(S, "senales/grieta_minero", [
    "function topos:semana1/perdido/convertir_esqueleto",
    'item replace entity @s weapon.mainhand with minecraft:stone_pickaxe',
    "data modify entity @s drop_chances.mainhand set value 0.0f",
])
fn(S, "admin/senales/temblor", ["function topos:senales/temblor"])
fn(S, "admin/senales/ver", [
    'tellraw @s [{text:"Señales activas (día ",color:"gold"},{score:{name:"#dia",objective:"topos"}},{text:"): ",color:"gold"},'
    '{text:"2 Topos y antorchas · 3 Tormenta de cobre y herrumbre · 4 Guardián y zombis que cavan · 5 Luna sin regeneración y el Marcado · 6 Temblores'
    ' · 8 Agua podrida · 9 Niebla del pantano y brujas de a dos · 10 y 12 Noche de Marea · 11 Creepers cargados · 12 El pantano jala · 13 Charcos que jalan",color:"gray"}]',
])
fn(S, "admin/senales/guardian", ["function topos:senales/guardian"])
fn(S, "admin/senales/topos", ["function topos:senales/topo_salir"])

fn(S, "admin/prueba/botin", [
    "# Pone 4 cofres de prueba (uno por nivel) en fila hacia el este",
] + [f'setblock ~{2 + 2 * i} ~ ~ minecraft:chest{{LootTable:"topos:minas/{t}"}}' for i, t in enumerate(BOTIN)] + [
    msg("@s", "4 cofres de prueba: T1, T2, T3 y T4 hacia el este. Ábrelos.", "green"),
])


# ---------------------------------------------------------------------------
# Las Minas Olvidadas: construcción por código, puertas, zona protegida,
# estatua protegida, emboscadas, palancas de la capilla, El Fundidor y punto de reaparición.
# ---------------------------------------------------------------------------
import re as _re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import minas as M  # noqa: E402

M.ITEM_SNBT["placa_1"] = stack_snbt("placa_1")
PASOS_MINAS = M.pasos()
ORIGEN = "@e[type=minecraft:marker,tag=topos_minas_origen,limit=1]"
EN_ORIGEN = f"execute at {ORIGEN} run "
X1, Y1, Z1, X2, Y2, Z2 = M.CAJA
CAJA_SEL = f"dx={X2 - X1},dy={Y2 - Y1},dz={Z2 - Z1}"
EN_CAJA = f"execute at {ORIGEN} positioned ~{X1} ~{Y1} ~{Z1} "

# Altura mínima y máxima relativa que toca la obra (para validar dónde se para Carlo)
_ys = []
for _paso in PASOS_MINAS:
    for _c in _paso:
        _m = _re.match(r"(?:fill|setblock) ~(-?\d*) ~(-?\d*) ~(-?\d*)(?: ~(-?\d*) ~(-?\d*) ~(-?\d*))?", _c)
        if _m:
            _ys.append(int(_m.group(2) or 0))
            if _m.group(5) is not None:
                _ys.append(int(_m.group(5) or 0))
Y_MIN_REL, Y_MAX_REL = min(_ys), max(_ys) + 20  # +20 de margen para los abetos
Y_ORIGEN_MIN = -64 - Y_MIN_REL
Y_ORIGEN_MAX = 319 - Y_MAX_REL
N = len(PASOS_MINAS)

fn(S, "admin/construir/minas", [
    "# Construye la montaña de la Bocamina y Las Minas Olvidadas con origen en tus pies.",
    "execute if score #minas_obra topos matches 1 run return run " + msg("@s", "Ya hay una construcción en curso. Espera a que termine.", "red"),
    "execute store result score #y topos run data get entity @s Pos[1]",
    f"execute unless score #y topos matches {Y_ORIGEN_MIN}..{Y_ORIGEN_MAX} run return run "
    f'tellraw @s [{PREFIX},{{text:"Párate entre Y={Y_ORIGEN_MIN} e Y={Y_ORIGEN_MAX}: la mina baja {-Y_MIN_REL} bloques y la montaña sube {Y_MAX_REL}.",color:"red"}}]',
    "# Borra la obra anterior (anclas, origen, mobs de emboscada) para no duplicar",
    "kill @e[type=minecraft:marker,tag=topos_ancla]",
    "kill @e[type=minecraft:chest_minecart,tag=topos_vagoneta]",
    "kill @e[type=minecraft:marker,tag=topos_minas_origen]",
    "kill @e[tag=topos_emb_mob]",
    "kill @e[tag=topos_fundidor]",
    'execute align xyz run summon minecraft:marker ~ ~ ~ {Tags:["topos_minas_origen"]}',
    "execute store result score #minas_x topos run data get entity @s Pos[0]",
    "execute store result score #minas_z topos run data get entity @s Pos[2]",
    EN_ORIGEN + "forceload add ~-82 ~-80 ~82 ~76",
    "scoreboard players set #minas_obra topos 1",
    "scoreboard players set #capilla topos 0",
    "scoreboard players set #fundidor topos 0",
    "scoreboard players set #obt1 topos 0",
    "scoreboard players set #obt2 topos 0",
    "scoreboard players set #obt3 topos 0",
    *[f"scoreboard players set #pal{_k} topos 0" for _k in range(1, len(M.PALANCAS) + 1)],
    "scoreboard players set #minas_construida topos 0",
    f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Construyendo Las Minas Olvidadas ({N} pasos). No te muevas lejos.",color:"gold"}}]',
    "scoreboard players set #minas_medir topos 1",
    "schedule function topos:minas/construir/medir 40t replace",
])
# Altura: la mediana del suelo real alrededor de la montaña (fuera de ella, para que al reconstruir
# no mida la propia montaña). reiniciar_todo no vuelve a medir: reconstruye en el mismo origen.
fn(S, "minas/construir/medir", [
    f"execute unless entity {ORIGEN} run return run scoreboard players set #minas_obra topos 0",
    "execute if score #minas_medir topos matches 1 run function topos:minas/construir/medir_suelo",
    "execute if score #minas_obra topos matches 0 run return 0",
    "# Quien esté bajo tierra en la obra sube al origen (el relleno lo enterraría)",
    f"execute at {ORIGEN} positioned ~-80 ~-104 ~-78 run tp @a[dx=160,dy=100,dz=152] {ORIGEN}",
    "schedule function topos:minas/construir/r000 5t replace",
])
fn(S, "minas/construir/medir_suelo", terreno_medir_cmds(ORIGEN, terreno_muestras(50, 66, 6, 1.1)) + [
    f"execute unless score #oy topos matches {Y_ORIGEN_MIN}..{Y_ORIGEN_MAX} run "
    f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"El suelo aquí está a Y=",color:"red"}},{{score:{{name:"#oy",objective:"topos"}},color:"aqua"}},'
    f'{{text:": la mina necesita suelo entre Y={Y_ORIGEN_MIN} e Y={Y_ORIGEN_MAX}. Obra cancelada.",color:"red"}}]',
    f"execute unless score #oy topos matches {Y_ORIGEN_MIN}..{Y_ORIGEN_MAX} run " + EN_ORIGEN + "forceload remove ~-82 ~-80 ~82 ~76",
    f"execute unless score #oy topos matches {Y_ORIGEN_MIN}..{Y_ORIGEN_MAX} run return run scoreboard players set #minas_obra topos 0",
    f"execute as {ORIGEN} store result entity @s Pos[1] double 1 run scoreboard players get #oy topos",
    f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Suelo de la Bocamina: Y=",color:"gold"}},{{score:{{name:"#oy",objective:"topos"}},color:"aqua"}},{{text:" (mediana de ",color:"gold"}},{{score:{{name:"#n",objective:"topos"}},color:"aqua"}},{{text:" puntos alrededor)",color:"gold"}}]',
])
# Costura alrededor del pie de la montaña (y del camino de la Bocamina, que sigue el terreno)
_min_cost = []
for _x in range(-64, 65):
    for _z in range(-60, 61):
        _rm = math.hypot(_x, _z * 1.1)
        _camino = abs(_x) <= 2 and 48 <= _z <= 58
        if _rm <= 47 or (_rm > 62 and not _camino):
            continue
        _t = min(1.0, (_rm - 47) / 15)
        _w = int(round(_t * _t * (3 - 2 * _t) * 1000))
        if _w >= 1000 and not _camino:
            continue
        _min_cost.append((_x, _z, 0, min(_w, 999), 1 if _camino else 0))
_N_MIN_COST = terreno_costura("minas", ORIGEN, _min_cost, "minecraft:spruce", "topos:minas/construir/p000", pack=S)
# Relleno previo: todo el aire, agua y lava bajo tierra de la caja vuelve a ser roca (v0.9.5: también acuíferos), así no quedan
# huecos de construcciones anteriores (la obra nueva vuelve a excavar lo que corresponde).
_rell = []
for _y in range(-104, -19, 32):
    for _x in range(-80, 81, 32):
        for _z in range(-78, 75, 32):
            _y2, _x2, _z2 = min(_y + 31, -20), min(_x + 31, 80), min(_z + 31, 74)
            for _q in ("#minecraft:air", "minecraft:water", "minecraft:lava"):
                _rell.append(f"fill ~{_x} ~{_y} ~{_z} ~{_x2} ~{_y2} ~{_z2} minecraft:deepslate replace {_q}")
# Bajo la montaña (y un poco más) hasta -4; afuera no, para no rellenar con pizarra los valles reales
for _x in range(-56, 57, 16):
    for _z in range(-52, 53, 16):
        if math.hypot(_x + 8, (_z + 8) * 1.1) <= 56:
            for _q in ("#minecraft:air", "minecraft:water", "minecraft:lava"):
                _rell.append(f"fill ~{_x} ~-19 ~{_z} ~{_x + 15} ~-4 ~{_z + 15} minecraft:stone replace {_q}")
_RPASO = 8
_rpasos = [_rell[i:i + _RPASO] for i in range(0, len(_rell), _RPASO)]
for _i, _cmds in enumerate(_rpasos):
    _sig = (f"schedule function topos:minas/construir/r{_i + 1:03d} 3t replace" if _i + 1 < len(_rpasos)
            else "schedule function topos:minas/costura/c000 3t replace")
    fn(S, f"minas/construir/r{_i:03d}", [
        f"execute unless score #minas_obra topos matches 1 run return 0",
        *[EN_ORIGEN + c for c in _cmds],
        _sig,
    ])
for i, paso in enumerate(PASOS_MINAS):
    sig = (f"schedule function topos:minas/construir/p{i + 1:03d} 3t replace" if i + 1 < N
           else "schedule function topos:minas/construir/fin 5t replace")
    fn(S, f"minas/construir/p{i:03d}", [
        f"execute unless entity {ORIGEN} run return run scoreboard players set #minas_obra topos 0",
        f"execute at {ORIGEN} unless loaded ~-80 ~ ~-78 run return run schedule function topos:minas/construir/p{i:03d} 10t replace",
        f"execute at {ORIGEN} unless loaded ~80 ~ ~74 run return run schedule function topos:minas/construir/p{i:03d} 10t replace",
        f"execute at {ORIGEN} unless loaded ~-80 ~ ~74 run return run schedule function topos:minas/construir/p{i:03d} 10t replace",
        f"execute at {ORIGEN} unless loaded ~80 ~ ~-78 run return run schedule function topos:minas/construir/p{i:03d} 10t replace",
        EN_ORIGEN + f"function topos:minas/construir/c{i:03d}",
        f'title @a[gamemode=creative] actionbar {{text:"Construyendo Las Minas: paso {i + 1}/{N}",color:"gold"}}',
        sig,
    ])
    fn(S, f"minas/construir/c{i:03d}", paso)
fn(S, "minas/limpiar", [
    "# Segunda pasada: grava de las trampas, bloques que caían y objetos sueltos dentro de las Minas",
    "execute as @e[type=minecraft:marker,tag=topos_trampa] at @s run fill ~-3 ~-1 ~-3 ~3 ~5 ~3 minecraft:air replace minecraft:gravel",
    EN_CAJA + f"run kill @e[type=minecraft:falling_block,{CAJA_SEL}]",
    EN_CAJA + f"run kill @e[type=minecraft:item,{CAJA_SEL}]",
    "execute as @e[type=minecraft:marker,tag=topos_trampa] run scoreboard players set @s topos_t 0",
    "tag @e[type=minecraft:marker,tag=topos_trampa] remove topos_disparada",
])
fn(S, "minas/construir/fin", [
    "function topos:minas/limpiar",
    "schedule function topos:minas/limpiar 60t replace",
    EN_CAJA + f"run kill @e[type=minecraft:item,{CAJA_SEL}]",
    EN_ORIGEN + "forceload remove ~-82 ~-80 ~82 ~76",
    "scoreboard players set #minas_obra topos 0",
    "scoreboard players set #minas_construida topos 1",
    f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Las Minas Olvidadas están listas. Todas las puertas quedaron cerradas.",color:"green"}}]',
    "execute as @a[gamemode=creative] at @s run playsound minecraft:block.anvil.use master @s ~ ~ ~ 1 0.8",
])
fn(S, "admin/construir/cancelar", [
    "schedule clear topos:minas/construir/fin",
    "schedule clear topos:minas/construir/medir",
] + [f"schedule clear topos:minas/costura/c{i:03d}" for i in range(_N_MIN_COST)] + [
] + [f"schedule clear topos:minas/construir/r{i:03d}" for i in range(len(_rpasos))] + [f"schedule clear topos:minas/construir/p{i:03d}" for i in range(N)] + [
    EN_ORIGEN + "forceload remove ~-82 ~-80 ~82 ~76",
    "scoreboard players set #minas_obra topos 0",
    msg("@s", "Construcción cancelada (lo ya puesto se queda).", "red"),
])
fn(S, "admin/construir/ir", [
    "# Te lleva al origen de la obra",
    f"tp @s {ORIGEN}",
])

# --- Puertas -------------------------------------------------------------------------
CENTRO_PUERTA = {}
for nombre, (x1, y1, z1, x2, y2, z2, _v, _e) in M.PUERTAS.items():
    cx, cy, cz = (x1 + x2) / 2 + 0.5, y1 + 1, (z1 + z2) / 2 + 0.5
    CENTRO_PUERTA[nombre] = (cx, cy, cz)
    fn(S, f"minas/puerta/{nombre}/abrir", [EN_ORIGEN + c for c in M._puerta_cmds(nombre, False)] + [
        f"execute at {ORIGEN} positioned ~{cx} ~{cy} ~{cz} run particle minecraft:cloud ~ ~ ~ 1 1 1 0.02 40",
        f"execute at {ORIGEN} positioned ~{cx} ~{cy} ~{cz} run playsound minecraft:block.iron_door.open master @a ~ ~ ~ 2 0.6",
        f"execute at {ORIGEN} positioned ~{cx} ~{cy} ~{cz} run playsound minecraft:block.piston.contract master @a ~ ~ ~ 2 0.5",
    ])
    fn(S, f"minas/puerta/{nombre}/cerrar", [EN_ORIGEN + c for c in M._puerta_cmds(nombre, True)])
    fn(S, f"admin/minas/abrir_{nombre}", [f"function topos:minas/puerta/{nombre}/abrir", msg("@s", f"Puerta '{nombre}' abierta.", "green")])
    fn(S, f"admin/minas/cerrar_{nombre}", [f"function topos:minas/puerta/{nombre}/cerrar", msg("@s", f"Puerta '{nombre}' cerrada.", "green")])

# --- Zona protegida ---------------------------------------------------------------------
js(S, "data/topos/tags/entity_type/explosivos.json", {"values": [
    "minecraft:creeper", "minecraft:enderman", "minecraft:tnt", "minecraft:tnt_minecart", "minecraft:end_crystal"]})
_EX1, _EY1, _EZ1, _EX2, _EY2, _EZ2 = M.ESTATUA_CAJA
EN_ESTATUA = f"execute at {ORIGEN} positioned ~{_EX1} ~{_EY1} ~{_EZ1} "
ESTATUA_SEL = f"dx={_EX2 - _EX1},dy={_EY2 - _EY1},dz={_EZ2 - _EZ1}"
_ZONAS_SIN_PICAR = [M.ESTATUA_CAJA] + [
    (x1 - 5, y1 - 5, z1 - 5, x2 + 5, y2 + 5, z2 + 5) for (x1, y1, z1, x2, y2, z2) in M.ZONA_PUERTA.values()]
fn(S, "minas/proteger", [
    "# Todo se puede romper salvo la capa exterior de barreras.",
    "# Excepciones (velocidad de picado x0): la estatua del Capataz y el marco de cada puerta.",
    "tag @a remove topos_en_zona",
    *[f"execute at {ORIGEN} positioned ~{x1} ~{y1} ~{z1} run tag @a[dx={x2 - x1},dy={y2 - y1},dz={z2 - z1},gamemode=!creative,gamemode=!spectator] add topos_en_zona"
      for (x1, y1, z1, x2, y2, z2) in _ZONAS_SIN_PICAR],
    "execute as @a[tag=topos_en_zona,tag=!topos_protegido] run function topos:minas/proteger_on",
    "execute as @a[tag=topos_en_zona] run attribute @s minecraft:block_break_speed modifier add topos:zona_protegida -1 add_multiplied_total",
    "execute as @a[tag=!topos_en_zona,tag=topos_protegido] run function topos:minas/proteger_off",
    "# Sin explosiones dentro de las Minas",
    EN_CAJA + f"run kill @e[type=#topos:explosivos,{CAJA_SEL}]",
])
fn(S, "minas/proteger_on", [
    "tag @s add topos_protegido",
    "attribute @s minecraft:block_break_speed modifier add topos:zona_protegida -1 add_multiplied_total",
    'title @s actionbar {text:"Aquí no se puede picar",color:"gray"}',
])
fn(S, "minas/proteger_off", [
    "tag @s remove topos_protegido",
    "attribute @s minecraft:block_break_speed modifier remove topos:zona_protegida",
])

# --- Emboscadas ---------------------------------------------------------------------------
EMB = {
    "t1": [("minero", 2)],
    "t2": [("minero", 2), ("centinela", 1)],
    "t3": [("minero", 2), ("veterano", 1), ("centinela", 1), ("arana", 1)],
    "t4": [("veterano", 2), ("centinela", 2), ("ceniciento", 1)],
}
SPAWN = {
    "minero": "function topos:semana1/minero/nuevo",
    "veterano": "function topos:semana1/minero/veterano",
    "centinela": "function topos:semana1/centinela",
    "arana": 'summon minecraft:cave_spider ~ ~ ~ {Tags:["topos_visto","topos_nuevo"],PersistenceRequired:1b}',
    "ceniciento": 'summon minecraft:wither_skeleton ~ ~ ~ {Tags:["topos_visto","topos_nuevo"],PersistenceRequired:1b,CustomName:'
                  + txt("Ceniciento de la Fundición", "dark_red") + ',equipment:{mainhand:{id:"minecraft:stone_axe",count:1}},drop_chances:{mainhand:0.0f}}',
}
fn(S, "minas/emboscada/revisar", [
    "execute if entity @s[tag=topos_usada] run return run function topos:minas/emboscada/recargar",
    "execute if entity @a[distance=..6,gamemode=!spectator,gamemode=!creative] run function topos:minas/emboscada/disparar",
])
fn(S, "minas/emboscada/recargar", [
    "scoreboard players remove @s topos_t 1",
    "execute if score @s topos_t matches ..0 unless entity @a[distance=..20] run tag @s remove topos_usada",
])
disp = ["tag @s add topos_usada", "scoreboard players set @s topos_t 300",
        "playsound minecraft:entity.zombie.ambient hostile @a ~ ~ ~ 1.5 0.6",
        "particle minecraft:large_smoke ~ ~1 ~ 0.6 0.6 0.6 0.02 30",
        'title @a[distance=..10] actionbar {text:"¡Emboscada!",color:"red"}']
for t, grupo in EMB.items():
    lines = []
    RETAG = ["tag @e[tag=topos_nuevo,distance=..3] add topos_emb_mob", "tag @e[tag=topos_nuevo,distance=..3] remove topos_nuevo"]
    for tipo, n in grupo:
        for _ in range(n):
            lines += [SPAWN[tipo]] + RETAG  # re-etiquetar uno a uno: minero/nuevo toca a todo topos_nuevo cercano
    lines.append("execute store result score #n topos if entity @a[distance=..20,gamemode=!spectator,gamemode=!creative]")
    lines.append("execute if score #n topos matches 5.. run " + SPAWN["minero"])
    lines += ["tag @e[tag=topos_nuevo,distance=..3] add topos_emb_mob", "tag @e[tag=topos_nuevo,distance=..3] remove topos_nuevo"]
    fn(S, f"minas/emboscada/{t}", lines)
    disp.append(f"execute if entity @s[tag=topos_{t}] run function topos:minas/emboscada/{t}")
fn(S, "minas/emboscada/disparar", disp)

# --- Palancas de la capilla -------------------------------------------------------------
G = M.G
_pal = []
for k, (_px, _py, _pz, _f) in enumerate(M.PALANCAS, 1):
    _pal.append(f"execute at {ORIGEN} positioned ~{_px} ~{_py} ~{_pz} if block ~ ~ ~ minecraft:lever[powered=true] unless score #pal{k} topos matches 1 run function topos:minas/capilla/palanca{k}_on")
    _pal.append(f"execute at {ORIGEN} positioned ~{_px} ~{_py} ~{_pz} if block ~ ~ ~ minecraft:lever[powered=false] if score #pal{k} topos matches 1 run function topos:minas/capilla/palanca{k}_off")
    fn(S, f"minas/capilla/palanca{k}_on", [
        f"scoreboard players set #pal{k} topos 1",
        "function topos:minas/capilla/contar",
        f'tellraw @a [{PREFIX},{{selector:"@p[distance=..8,gamemode=!spectator]",color:"aqua"}},{{text:" encontró y activó una palanca escondida (",color:"yellow"}},'
        f'{{score:{{name:"#npal",objective:"topos"}},color:"yellow"}},{{text:"/{len(M.PALANCAS)}).",color:"yellow"}}]',
        "playsound minecraft:block.lever.click master @a ~ ~ ~ 1 0.6",
    ])
    fn(S, f"minas/capilla/palanca{k}_off", [
        f"scoreboard players set #pal{k} topos 0",
        "function topos:minas/capilla/contar",
        f'tellraw @a [{PREFIX},{{selector:"@p[distance=..8,gamemode=!spectator]",color:"aqua"}},{{text:" bajó una palanca escondida. Hay que dejar las {len(M.PALANCAS)} arriba.",color:"gray"}}]',
    ])
fn(S, "minas/capilla/contar", ["scoreboard players set #npal topos 0"] + [
    f"execute if score #pal{j} topos matches 1 run scoreboard players add #npal topos 1" for j in range(1, len(M.PALANCAS) + 1)])
fn(S, "minas/capilla/palancas", _pal + ["function topos:minas/capilla/revisar"])

# --- Placas: al recogerlas se abre la siguiente zona ------------------------------------
PLACA_PUERTA = {1: ("galerias", "Placa del Norte", "Se abrió la bajada al Depósito."),
                2: ("deposito", "Placa del Río", "Se abrió el paso a las Vías y la Fosa."),
                3: ("fosa", "Placa de la Raíz", "Se abrió el paso a las Vetas de sculk.")}
_rec = []
for i, (pta, nom, txt_abre) in PLACA_PUERTA.items():
    _rec.append(f"execute unless score #obt{i} topos matches 1 as @a[gamemode=!spectator] if {has_item(f'placa_{i}')} run function topos:minas/placa/obtener{i}")
    fn(S, f"minas/placa/obtener{i}", [
        f"execute if score #obt{i} topos matches 1 run return 0",
        f"scoreboard players set #obt{i} topos 1",
        f'tellraw @a [{PREFIX},{{selector:"@s",color:"aqua"}},{{text:" obtuvo la {nom} ({i}/3).",color:"gold"}}]',
        "execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.6 1.2",
        f"execute if entity {ORIGEN} run function topos:minas/puerta/{pta}/abrir",
    ] + ([f"execute unless entity {ORIGEN} at @e[type=minecraft:marker,tag=topos_a_deposito,limit=1] run function topos:abrir"] if i == 2 else []) + [
        msg("@a", txt_abre, "gold"),
    ])
fn(S, "minas/placa/revisar", _rec)
fn(S, "minas/capilla/revisar", [
    f"execute at {ORIGEN} " + " ".join(f"if block ~{x} ~{y} ~{z} minecraft:lever[powered=true]" for (x, y, z, _f) in M.PALANCAS)
    + " run function topos:minas/capilla/abrir",
])
fn(S, "minas/capilla/abrir", [
    "scoreboard players set #capilla topos 1",
    msg("@a", f"Las {len(M.PALANCAS)} palancas están arriba: ¡se abrió la capilla escondida de las galerías!", "gold"),
    "function topos:minas/puerta/capilla/abrir",
    f"execute at {ORIGEN} positioned ~{CENTRO_PUERTA['capilla'][0]} ~{G + 1} ~{CENTRO_PUERTA['capilla'][2]} run playsound minecraft:block.vault.open_shutter master @a[distance=..40] ~ ~ ~ 2 0.7",
    f"execute at {ORIGEN} positioned ~{CENTRO_PUERTA['capilla'][0]} ~{G + 1} ~{CENTRO_PUERTA['capilla'][2]} run title @a[distance=..60] actionbar {{text:\"Algo de piedra se movió en las galerías...\",color:\"gold\"}}",
])

# --- El Fundidor (minijefe de la Fosa, suelta la Placa de la Raíz) ---------------------
FUND = "@e[tag=topos_fundidor,limit=1]"
AF = "@e[type=minecraft:marker,tag=topos_a_fundidor,limit=1]"
fn(S, "minas/fundidor/revisar", [
    f"execute if score #fundidor topos matches 1 at {AF} unless entity @a[distance=..40,gamemode=!spectator,gamemode=!creative] run return run function topos:minas/fundidor/reiniciar",
    f"execute if score #fundidor topos matches 1 unless entity {FUND} run return run function topos:minas/fundidor/vencido",
    f"execute if score #fundidor topos matches 0 at {AF} if entity @a[distance=..10,gamemode=!spectator,gamemode=!creative] run function topos:minas/fundidor/aparecer",
    f"execute if score #fundidor topos matches 1 as {FUND} at @s unless entity {AF.replace('limit=1', 'distance=..20,limit=1')} run tp @s {AF}",
    f"execute if score #fundidor topos matches 1 store result bossbar topos:fundidor value run data get entity {FUND} Health",
    f"execute if score #fundidor topos matches 1 at {AF} run bossbar set topos:fundidor players @a[distance=..40]",
])
fn(S, "minas/fundidor/aparecer", [
    "scoreboard players set #fundidor topos 1",
    'summon minecraft:skeleton ~ ~ ~ {Tags:["topos_visto","topos_fundidor","topos_emb_mob"],PersistenceRequired:1b,'
    f'CustomName:{txt("El Fundidor", "gold", bold=True)},CustomNameVisible:1b,DeathLootTable:"minecraft:empty",'
    'equipment:{mainhand:{id:"minecraft:golden_axe",count:1,components:{"minecraft:enchantments":{"minecraft:fire_aspect":2,"minecraft:sharpness":3}}},'
    'head:{id:"minecraft:netherite_helmet",count:1},chest:{id:"minecraft:chainmail_chestplate",count:1}},'
    "drop_chances:{mainhand:0.0f,head:0.0f,chest:0.0f},"
    'active_effects:[{id:"minecraft:fire_resistance",duration:-1,amplifier:0b,show_particles:0b}],'
    'attributes:[{id:"minecraft:max_health",base:400},{id:"minecraft:scale",base:1.6},{id:"minecraft:attack_damage",base:9},'
    '{id:"minecraft:armor",base:14},{id:"minecraft:armor_toughness",base:4},{id:"minecraft:knockback_resistance",base:0.8},'
    '{id:"minecraft:movement_speed",base:0.3},{id:"minecraft:step_height",base:1.5}],Health:400f}',
    "bossbar set topos:fundidor visible true",
    "bossbar set topos:fundidor value 400",
    "playsound minecraft:entity.blaze.ambient hostile @a[distance=..40] ~ ~ ~ 2 0.5",
    'title @a[distance=..30] title {text:"El Fundidor",color:"gold"}',
    'title @a[distance=..30] subtitle {text:"Guardián de la Placa de la Raíz",color:"gray"}',
    "function topos:semana1/centinela",
    "function topos:semana1/centinela",
    "tag @e[tag=topos_nuevo,distance=..3] add topos_emb_mob",
    "tag @e[tag=topos_nuevo,distance=..3] remove topos_nuevo",
])
fn(S, "minas/fundidor/reiniciar", [
    "scoreboard players set #fundidor topos 0",
    "kill @e[tag=topos_fundidor]",
    "bossbar set topos:fundidor visible false",
])
fn(S, "minas/fundidor/vencido", [
    "scoreboard players set #fundidor topos 2",
    "bossbar set topos:fundidor visible false",
    f"execute at {AF} run " + summon_item("placa_3", 1, "~ ~1 ~", "Invulnerable:1b"),
    f"execute at {AF} run " + summon_item("engranaje", 2, "~ ~1 ~", "Invulnerable:1b"),
    f"execute at {AF} run summon minecraft:experience_orb ~ ~1 ~ {{Value:200}}",
    f"execute at {AF} run playsound minecraft:ui.toast.challenge_complete master @a[distance=..40] ~ ~ ~ 1 1",
    f'execute at {AF} run tellraw @a [{PREFIX},{{selector:"@p[distance=..40,gamemode=!spectator]",color:"aqua"}},{{text:" y su grupo derrotaron al Fundidor. La Placa de la Raíz quedó en la fundición.",color:"gold"}}]',

])

# --- Punto de reaparición ante la Puerta Sellada ------------------------------------------
fn(S, "minas/punto", [
    "execute as @e[type=minecraft:marker,tag=topos_punto] at @s as @a[distance=..4,tag=!topos_punto_minas,gamemode=!spectator] run function topos:minas/punto_fijar",
])
fn(S, "minas/punto_fijar", [
    "tag @s add topos_punto_minas",
    "spawnpoint @s ~ ~ ~",
    'title @s actionbar {text:"Si caes, apareces aquí, frente a la Puerta Sellada",color:"aqua"}',
])

# --- Bucle de las Minas (cada segundo) ---------------------------------------------------
fn(S, "minas/segundo", [
    f"execute unless entity {ORIGEN} run return 0",
    "execute if score #minas_obra topos matches 1 run return 0",
    "function topos:minas/proteger",
    "execute as @e[type=minecraft:marker,tag=topos_emboscada] at @s run function topos:minas/emboscada/revisar",
    "execute unless score #capilla topos matches 1 run function topos:minas/capilla/palancas",
    "function topos:minas/placa/revisar",
    "function topos:minas/fundidor/revisar",
    "function topos:minas/punto",
])

fn(S, "admin/minas/reiniciar", [
    "# Deja la mina como recién construida (sin reconstruir bloques ni botín)",
    *[f"function topos:minas/puerta/{n}/cerrar" for n in M.PUERTAS],
    *[EN_ORIGEN + f"setblock ~{x} ~{y} ~{z} minecraft:lever[{f},powered=false]" for (x, y, z, f) in M.PALANCAS],
    "scoreboard players set #capilla topos 0",
    "scoreboard players set #obt1 topos 0",
    "scoreboard players set #obt2 topos 0",
    "scoreboard players set #obt3 topos 0",
    *[f"scoreboard players set #pal{_k} topos 0" for _k in range(1, len(M.PALANCAS) + 1)],
    "# progreso de la semana 1: hierro, oleadas y placas vuelven a cero",
    "scoreboard players set #hierro topos 0",
    "kill @e[tag=topos_oleada_mob]",
    "scoreboard players set #oleada topos 0",
    "scoreboard players set #placas topos 0",
    "scoreboard players set #placa1 topos 0",
    "scoreboard players set #placa2 topos 0",
    "scoreboard players set #placa3 topos 0",
    "scoreboard players set #minas topos 0",
    "execute if score #capataz topos matches 1 run function topos:semana1/capataz/reiniciar",
    "scoreboard players set #capataz_vencido topos 0",
    "scoreboard players set #capataz topos 0",
    "bossbar set topos:capataz visible false",
    "# las placas que alguien tenga guardadas se retiran (si no, abrirían puertas al instante)",
    *[f'clear @a *[minecraft:custom_data~{{topos:"placa_{i}"}}]' for i in (1, 2, 3)],
    *[f'kill @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:custom_data":{{topos:"placa_{i}"}}}}}}}}]' for i in (1, 2, 3)],
    "function topos:minas/fundidor/reiniciar",
    "kill @e[tag=topos_emb_mob]",
    "tag @e[type=minecraft:marker,tag=topos_emboscada] remove topos_usada",
    "tag @a remove topos_punto_minas",
    "function topos:minas/limpiar",
    msg("@s", "Minas reiniciadas: puertas cerradas; hierro, oleadas, placas, palancas, Fundidor y emboscadas en cero.", "green"),
])
fn(S, "admin/minas/reiniciar_todo", [
    "# Deja la dungeon como nueva: reconstruye todo (paredes, cofres, vagonetas, palancas, puertas)",
    "# y pone en cero el progreso de la semana 1. No toca el Campamento ni la semana/acto de la campaña.",
    f"execute unless entity {ORIGEN} run return run " + msg("@s", "No hay mina construida. Usa primero /function topos:admin/construir/minas.", "red"),
    "execute if score #minas_obra topos matches 1 run return run " + msg("@s", "Ya hay una construcción en curso. Espera a que termine.", "red"),
    "function topos:admin/minas/reiniciar",
    *[f"advancement revoke @a only topos:diario/{a}" for a in ("s1_hierro", "s1_deposito", "s1_placas", "s1_minas", "s1_capataz")],
    f"tp @s {ORIGEN}",
    "execute at @s run function topos:admin/construir/minas",
    "scoreboard players set #minas_medir topos 0",
    msg("@a", "Estamos arreglando las Minas Olvidadas. Denle unos segunditos.", "gold"),
])
fn(S, "admin/minas/ver_palancas", [
    "# Marca con partículas las palancas escondidas (solo las ve quien corre el comando)",
    *[f"execute at {ORIGEN} positioned ~{x + 0.5} ~{y + 0.5} ~{z + 0.5} run particle minecraft:end_rod ~ ~ ~ 0.1 3 0.1 0 60 force @s" for (x, y, z, _f) in M.PALANCAS],
    *[f"execute at {ORIGEN} positioned ~{x + 0.5} ~{y + 0.5} ~{z + 0.5} run particle minecraft:glow ~ ~ ~ 0.3 0.3 0.3 0 20 force @s" for (x, y, z, _f) in M.PALANCAS],
    f'tellraw @s [{PREFIX},{{text:"Palancas: ",color:"yellow"}},{{score:{{name:"#npal",objective:"topos"}},color:"aqua"}},{{text:"/{len(M.PALANCAS)} arriba (marcadas con partículas).",color:"yellow"}}]',
])
# --- Lectura de la estatua: anota en el chat (y en el log) cada bloque distinto al generado ---
_CAND = ["air", "light", "cave_air", "bone_block", "black_concrete", "magma_block", "sea_lantern", "glowstone", "shroomlight",
         "pearlescent_froglight", "ochre_froglight", "verdant_froglight", "white_concrete", "light_gray_concrete",
         "gray_concrete", "quartz_block", "smooth_quartz", "quartz_bricks", "calcite", "diorite", "polished_diorite",
         "snow_block", "white_wool", "light_gray_wool", "gray_wool", "black_wool", "coal_block", "end_rod",
         "redstone_lamp", "lantern", "soul_lantern", "candle", "torch", "wall_torch", "soul_torch", "soul_wall_torch",
         "iron_block", "gold_block", "raw_gold_block", "raw_iron_block", "deepslate", "cobbled_deepslate",
         "polished_blackstone", "blackstone", "tuff", "sandstone", "smooth_sandstone", "birch_planks", "glass",
         "tinted_glass", "white_stained_glass", "light_gray_stained_glass", "black_stained_glass", "beacon",
         "sea_pickle", "crying_obsidian", "obsidian", "iron_chain", "dark_oak_log", "dark_oak_planks",
         "polished_andesite", "andesite", "stone", "bone_block", "skeleton_skull", "wither_skeleton_skull",
         "glow_lichen", "amethyst_block", "jack_o_lantern", "campfire", "soul_campfire", "deepslate_bricks"]
fn(S, "admin/minas/leer_celda", [
    *[f'$execute if block ~ ~ ~ minecraft:{c} run return run tellraw @s {{text:"DIF $(x) $(y) $(z) {c}"}}' for c in dict.fromkeys(_CAND)],
    '$tellraw @s {text:"DIF $(x) $(y) $(z) otro"}',
])
_leer = []
_ex1, _ey1, _ez1, _ex2, _ey2, _ez2 = 9, M.A - 1, -21, 31, M.A + 39, 21
for _x in range(_ex1, _ex2 + 1):
    for _y in range(_ey1, _ey2 + 1):
        for _z in range(_ez1, _ez2 + 1):
            _n = M.get(_x, _y, _z)
            if _n in ("<sin tocar>", "<fuera>"):
                continue
            _b = _n.split("[")[0].split("{")[0]
            _leer.append(f"execute at {ORIGEN} positioned ~{_x} ~{_y} ~{_z} unless block ~ ~ ~ {_b} run function topos:admin/minas/leer_celda {{x:{_x},y:{_y},z:{_z}}}")
fn(S, "admin/minas/leer_estatua", [
    msg("@s", "Leyendo la estatua del Capataz...", "gray"),
    *_leer,
    msg("@s", "Lectura terminada.", "gray"),
])
fn(S, "admin/minas/ayuda", [
    f'tellraw @s [{PREFIX},{{text:"Las Minas Olvidadas",color:"gold"}}]',
    'tellraw @s {text:"  /function topos:admin/construir/minas  (construye en tus pies)",color:"gray"}',
    'tellraw @s {text:"  /function topos:admin/construir/ir  ·  /function topos:admin/construir/cancelar",color:"gray"}',
    'tellraw @s {text:"  /function topos:admin/minas/reiniciar_todo  (deja la dungeon como nueva)",color:"gray"}',
    'tellraw @s {text:"  /function topos:admin/minas/ver_palancas",color:"gray"}',
    'tellraw @s {text:"  /function topos:admin/minas/reiniciar",color:"gray"}',
    'tellraw @s {text:"  /function topos:admin/minas/abrir_<pozo|capilla|galerias|deposito|fosa|sellada> (y cerrar_...)",color:"gray"}',
])


# ===========================================================================
# SEMANA 2 · La corrupción se extiende (días 8 a 14)
# Diseño: docs/superpowers/specs/2026-12-08-semana2-design.md
# ===========================================================================
S2 = "topos_semana2"
js(S2, "pack.mcmeta", {"pack": {
    "description": [{"text": "TOPOS semana 2", "color": "dark_aqua"},
                    {"text": f" v{VERSION}\nEl Templo Ahogado", "color": "gray"}],
    "min_format": FORMATO, "max_format": FORMATO}})
tag_fn(S2, "minecraft", "load", ["topos:semana2/load"])
tag_fn(S2, "topos", "segundo", ["topos:semana2/segundo"])
tag_fn(S2, "topos", "diagnostico", ["topos:semana2/diagnostico"])
tag_fn(S2, "topos", "dia", ["topos:semana2/al_cambiar_dia"])
S2_LOAD = ["scoreboard objectives add topos dummy"]
S2_SEGUNDO = []
S2_DIA = ["# Reacciona a admin/dia/N (acumulativo): deja el mundo como corresponde a #dia"]
fn(S2, "semana2/diagnostico", [f'tellraw @s {{text:"  topos_semana2 v{VERSION}",color:"dark_aqua"}}'])

# --- Modificadores de la semana 2 (v0.10.2): +25 % vida y +15 % daño a los monstruos nuevos ---
js(S2, "data/topos/tags/entity_type/hostiles_s2.json", {"values": [f"minecraft:{m}" for m in (
    "zombie", "husk", "drowned", "zombie_villager", "skeleton", "stray", "bogged", "spider", "cave_spider",
    "creeper", "witch", "slime", "silverfish", "phantom", "pillager", "vindicator", "evoker", "ravager")]})
S2_SEGUNDO += [
    "# Monstruos nuevos cerca de algún jugador (los jefes de TOPOS no se tocan)",
    "execute as @a at @s as @e[type=#topos:hostiles_s2,tag=!topos_s2,tag=!topos_jefe,distance=..48] run function topos:semana2/modificar",
]
fn(S2, "semana2/modificar", [
    "tag @s add topos_s2",
    "attribute @s minecraft:max_health modifier add topos:s2_vida 0.25 add_multiplied_base",
    "attribute @s minecraft:attack_damage modifier add topos:s2_dano 0.15 add_multiplied_base",
    "execute store result entity @s Health float 1 run attribute @s minecraft:max_health get",
])
# --- Señales de la semana 2 (v0.10.4): se suman a las de la semana 1, que siguen activas ---
# 8 agua podrida · 9 niebla del pantano y brujas de a dos · 11 creepers cargados · 12 el pantano jala ·
# 13 charcos con burbujas bajo tierra. (La 10, Noche de Marea, tiene su propia sección.)
_OBRAS_FUERA = ["execute if entity @e[type=minecraft:marker,tag=topos_camp_origen,distance=..70] run return 0",
                "execute if entity @e[type=minecraft:marker,tag=topos_minas_origen,distance=..120] run return 0"]
_PANTANO = ["minecraft:swamp", "minecraft:mangrove_swamp"]
js(S2, "data/topos/predicate/s2/pantano.json", {"type": "minecraft:location_check",
                                                "predicate": {"biomes": _PANTANO}})
js(S2, "data/topos/predicate/s2/agua_podrida.json", {"type": "minecraft:location_check", "predicate": {
    "biomes": _PANTANO + ["minecraft:river", "minecraft:frozen_river"]}})
js(S2, "data/topos/predicate/s2/bajo_tierra.json", {"type": "minecraft:location_check", "predicate": {
    "position": {"y": {"max": 50}}, "can_see_sky": False}})
for _p in (10, 25):
    js(S2, f"data/topos/predicate/s2/azar{_p}.json", {"type": "minecraft:random_chance", "chance": _p / 100})
S2_LOAD += ["scoreboard players set #s2_agua_t topos 0", "scoreboard players set #s2_niebla_t topos 0"]
S2_SEGUNDO += ["function topos:senales2/segundo"]
fn(S2, "senales2/segundo", [
    "execute unless score #dia topos matches 8.. run return 0",
    "scoreboard players add #s2_agua_t topos 1",
    "execute if score #s2_agua_t topos matches 20.. run function topos:senales2/agua_podrida",
    "execute unless score #dia topos matches 9.. run return 0",
    "scoreboard players add #s2_niebla_t topos 1",
    "execute if score #s2_niebla_t topos matches 30.. if score #hora ls matches 13000..23000 run function topos:senales2/niebla",
    "execute if score #s2_niebla_t topos matches 30.. run scoreboard players set #s2_niebla_t topos 0",
    "execute as @a at @s as @e[type=minecraft:witch,tag=!topos_s2w,distance=..48] at @s if predicate topos:s2/pantano run function topos:senales2/bruja_pareja",
    "execute unless score #dia topos matches 11.. run return 0",
    "execute as @a at @s as @e[type=minecraft:creeper,tag=!topos_s2c,distance=..48] run function topos:senales2/creeper",
    "execute unless score #dia topos matches 12.. run return 0",
    "execute as @a[gamemode=survival] at @s if block ~ ~ ~ minecraft:water if predicate topos:s2/pantano if entity @e[type=minecraft:drowned,distance=..4] run function topos:senales2/jala",
    "execute unless score #dia topos matches 13.. run return 0",
    "function topos:senales2/charcos_reloj",
    "execute as @e[type=minecraft:marker,tag=topos_charco] at @s run function topos:senales2/charco_tick",
])
# 8 · El agua está podrida
fn(S2, "senales2/agua_podrida", [
    "scoreboard players set #s2_agua_t topos 0",
    "execute as @a[gamemode=survival] at @s if block ~ ~ ~ minecraft:water if predicate topos:s2/agua_podrida run function topos:senales2/agua_podrida_jugador",
])
fn(S2, "senales2/agua_podrida_jugador", _OBRAS_FUERA + [
    "execute store result score #n topos if entity @e[type=minecraft:drowned,distance=..16]",
    "execute if score #n topos matches 2.. run return 0",
    "execute store result score #r topos run random value 1..4",
    "execute if score #r topos matches 1 positioned ~10 ~-1 ~ if block ~ ~ ~ minecraft:water run return run function topos:senales2/ahogado_nuevo",
    "execute if score #r topos matches 2 positioned ~-10 ~-1 ~ if block ~ ~ ~ minecraft:water run return run function topos:senales2/ahogado_nuevo",
    "execute if score #r topos matches 3 positioned ~ ~-1 ~10 if block ~ ~ ~ minecraft:water run return run function topos:senales2/ahogado_nuevo",
    "execute if score #r topos matches 4 positioned ~ ~-1 ~-10 if block ~ ~ ~ minecraft:water run return run function topos:senales2/ahogado_nuevo",
])
fn(S2, "senales2/ahogado_nuevo", [
    'summon minecraft:drowned ~ ~ ~ {Tags:["topos_visto","topos_s2_nuevo"]}',
    "execute as @e[type=minecraft:drowned,tag=topos_s2_nuevo,distance=..1] if predicate topos:s2/azar25 run item replace entity @s weapon.mainhand with minecraft:trident",
    "tag @e[type=minecraft:drowned,tag=topos_s2_nuevo,distance=..1] remove topos_s2_nuevo",
    "particle minecraft:bubble_column_up ~ ~1 ~ 0.4 0.6 0.4 0.05 30",
])
# 9 · Niebla del pantano y brujas de a dos
fn(S2, "senales2/niebla", [
    "execute as @a[gamemode=survival] at @s if predicate topos:s2/pantano run function topos:senales2/niebla_jugador",
])
fn(S2, "senales2/niebla_jugador", _OBRAS_FUERA + [
    "effect give @s minecraft:blindness 2 0 true",
    "particle minecraft:cloud ~ ~1 ~ 4 0.6 4 0.01 120",
    'title @s actionbar {text:"La niebla del pantano te envuelve...",color:"dark_green"}',
])
fn(S2, "senales2/bruja_pareja", [
    "tag @s add topos_s2w",
    "execute if entity @e[type=minecraft:marker,tag=topos_camp_origen,distance=..70] run return 0",
    "execute if entity @e[type=minecraft:witch,distance=0.1..8] run return 0",
    'summon minecraft:witch ~1 ~ ~1 {Tags:["topos_visto","topos_s2w"]}',
])
# 11 · Creepers cargados
fn(S2, "senales2/creeper", [
    "tag @s add topos_s2c",
    "execute if predicate topos:s2/azar10 run data merge entity @s {powered:1b}",
])
# 12 · El pantano jala
fn(S2, "senales2/jala", _OBRAS_FUERA + [
    "tp @s ~ ~-0.4 ~",
    'title @s actionbar {text:"¡Algo te jala hacia el fondo!",color:"dark_aqua"}',
    "particle minecraft:bubble ~ ~0.5 ~ 0.4 0.4 0.4 0.05 20",
])
# 13 · Temblores de agua: charcos con columna de burbujas que jala (60 s)
fn(S2, "senales2/charcos_reloj", [
    "execute unless score #charco_max topos matches 1.. store result score #charco_max topos run random value 480..720",
    "scoreboard players add #charco_t topos 1",
    "execute if score #charco_t topos < #charco_max topos run return 0",
    "scoreboard players set #charco_t topos 0",
    "execute store result score #charco_max topos run random value 480..720",
    "execute as @a[gamemode=survival] at @s if predicate topos:s2/bajo_tierra run function topos:senales2/charco_jugador",
])
fn(S2, "senales2/charco_jugador", _OBRAS_FUERA + [
    "execute positioned ~3 ~-1 ~2 if block ~ ~ ~ #minecraft:base_stone_overworld if block ~ ~1 ~ #minecraft:air run return run function topos:senales2/charco",
    "execute positioned ~-2 ~-1 ~3 if block ~ ~ ~ #minecraft:base_stone_overworld if block ~ ~1 ~ #minecraft:air run return run function topos:senales2/charco",
    "execute positioned ~2 ~-1 ~-3 if block ~ ~ ~ #minecraft:base_stone_overworld if block ~ ~1 ~ #minecraft:air run return run function topos:senales2/charco",
])
fn(S2, "senales2/charco", [
    "# Agua sobre magma: la columna de burbujas jala hacia abajo. Se deshace sola a los 60 s (vuelve a piedra).",
    "setblock ~ ~-1 ~ minecraft:magma_block",
    "setblock ~ ~ ~ minecraft:water",
    'summon minecraft:marker ~ ~ ~ {Tags:["topos_charco"]}',
    "scoreboard players set @e[type=minecraft:marker,tag=topos_charco,distance=..0.5] topos_t 60",
    "playsound minecraft:block.bubble_column.whirlpool_ambient hostile @a[distance=..16] ~ ~ ~ 1 0.8",
    'tellraw @a[distance=..16] {text:"El suelo se moja... ¡un charco jala hacia abajo!",color:"dark_aqua",italic:true}',
])
fn(S2, "senales2/charco_tick", [
    "scoreboard players remove @s topos_t 1",
    "execute if score @s topos_t matches 1.. run return 0",
    "execute if block ~ ~ ~ minecraft:water run setblock ~ ~ ~ minecraft:stone",
    "execute if block ~ ~-1 ~ minecraft:magma_block run setblock ~ ~-1 ~ minecraft:stone",
    "kill @s",
])
S2_LOAD += ["scoreboard objectives add topos_t dummy"]

# --- Noche de Marea (v0.10.5): días 10 y 12. No es la Luna: niebla, ahogados de cualquier agua, brujas de lejos ---
S2_SEGUNDO += ["function topos:marea_noche/revisar"]
S2_DIA += ["# Noche de Marea: cada día 10 o 12 vuelve a tener su noche",
           "execute if score #dia topos matches 10 run scoreboard players set #mn_hecha topos 0",
           "execute if score #dia topos matches 12 run scoreboard players set #mn_hecha topos 0",
           "execute unless score #dia topos matches 10 unless score #dia topos matches 12 if score #mn_activa topos matches 1 run function topos:marea_noche/terminar"]
fn(S2, "marea_noche/revisar", [
    "execute if score #mn_activa topos matches 1 run return run function topos:marea_noche/durante",
    "execute unless score #dia topos matches 10 unless score #dia topos matches 12 run return 0",
    "execute if score #mn_hecha topos matches 1 run return 0",
    "# Empieza al caer la tarde (la hora la lleva el pack LunaDeSangre en #hora ls)",
    "execute if score #hora ls matches 12200..12900 run function topos:marea_noche/empezar",
])
fn(S2, "marea_noche/empezar", [
    "scoreboard players set #mn_activa topos 1",
    "scoreboard players set #mn_hecha topos 1",
    "scoreboard players set #mn_total topos 0",
    "scoreboard players set #mn_t topos 0",
    "gamerule minecraft:players_sleeping_percentage 101",
    'tellraw @a {text:"🌊 La marea sube... esta noche el agua no es segura. Nadie duerme.",color:"dark_aqua",italic:true}',
    "execute as @a at @s run playsound minecraft:ambient.underwater.enter master @s ~ ~ ~ 1 0.6",
])
fn(S2, "marea_noche/durante", [
    "execute if score #hora ls matches 23000.. run return run function topos:marea_noche/terminar",
    "execute if score #hora ls matches ..12000 run return run function topos:marea_noche/terminar",
    "scoreboard players add #mn_t topos 1",
    "execute if score #mn_t topos matches ..4 run return 0",
    "scoreboard players set #mn_t topos 0",
    "execute as @a[gamemode=survival] at @s run function topos:marea_noche/tick_jugador",
])
fn(S2, "marea_noche/tick_jugador", [
    "execute if entity @e[type=minecraft:marker,tag=topos_camp_origen,distance=..70] run return 0",
    "execute if entity @e[type=minecraft:marker,tag=topos_minas_origen,distance=..120] run return 0",
    "particle minecraft:cloud ~ ~0.3 ~ 6 0.2 6 0.005 80",
    "# Tope total de la noche: 30 monstruos de la marea",
    "execute if score #mn_total topos matches 30.. run return 0",
    "execute store result score #r topos run random value 1..4",
    "execute if score #r topos matches 1 run function topos:marea_noche/bruja",
    "execute positioned ~8 ~-1 ~ if block ~ ~ ~ minecraft:water run return run function topos:marea_noche/ahogado",
    "execute positioned ~-8 ~-1 ~ if block ~ ~ ~ minecraft:water run return run function topos:marea_noche/ahogado",
    "execute positioned ~ ~-1 ~8 if block ~ ~ ~ minecraft:water run return run function topos:marea_noche/ahogado",
    "execute positioned ~ ~-1 ~-8 if block ~ ~ ~ minecraft:water run return run function topos:marea_noche/ahogado",
    "execute positioned ~12 ~-1 ~5 if block ~ ~ ~ minecraft:water run return run function topos:marea_noche/ahogado",
    "execute positioned ~-12 ~-1 ~-5 if block ~ ~ ~ minecraft:water run return run function topos:marea_noche/ahogado",
])
fn(S2, "marea_noche/ahogado", [
    'summon minecraft:drowned ~ ~ ~ {Tags:["topos_visto","topos_mn_mob"]}',
    "scoreboard players add #mn_total topos 1",
    "particle minecraft:bubble_column_up ~ ~1 ~ 0.4 0.8 0.4 0.05 40",
    "playsound minecraft:entity.drowned.ambient_water hostile @a[distance=..20] ~ ~ ~ 1 0.8",
])
fn(S2, "marea_noche/bruja", [
    "execute positioned ~12 ~ ~ if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run return run function topos:marea_noche/bruja_aqui",
    "execute positioned ~-12 ~ ~ if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run return run function topos:marea_noche/bruja_aqui",
    "execute positioned ~ ~ ~12 if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run return run function topos:marea_noche/bruja_aqui",
])
fn(S2, "marea_noche/bruja_aqui", [
    'summon minecraft:witch ~ ~ ~ {Tags:["topos_visto","topos_mn_mob","topos_s2w"]}',
    "scoreboard players add #mn_total topos 1",
    "particle minecraft:witch ~ ~1 ~ 0.4 0.8 0.4 0 20",
])
fn(S2, "marea_noche/terminar", [
    "scoreboard players set #mn_activa topos 0",
    "gamerule minecraft:players_sleeping_percentage 30",
    "# Los de la marea que quedaron lejos de todos se los lleva el agua",
    "execute as @e[tag=topos_mn_mob] at @s unless entity @a[distance=..24] run function topos:marea_noche/llevar",
    'tellraw @a {text:"La marea baja. Ya pueden dormir.",color:"dark_aqua",italic:true}',
])
fn(S2, "marea_noche/llevar", [
    'data merge entity @s {DeathLootTable:"minecraft:empty"}',
    "particle minecraft:splash ~ ~1 ~ 0.3 0.6 0.3 0 20",
    "kill @s",
])

# --- Marea viva (v0.10.6; v0.10.11 sin anclas, como pide el spec): el farmeo de Perlas. Cada noche desde el
# día 9 se abre un remolino en agua honda a 24-64 bloques de un jugador al azar; en el fondo hay 6 almejas
# (2 Perlas, cuatro clics bajo el agua) y 2 gigantes (4 Perlas, dos jugadores a la vez). Doble en la Noche
# de Marea. Espejo del grupo: cada Perla que se abre le llega a cada jugador (también a los desconectados al volver).
tag_fn(S2, "minecraft", "tick", ["topos:marea_viva/tick"])
js(S2, "data/topos/tags/block/mv_pasable.json", {"values": [f"minecraft:{b}" for b in (
    "water", "air", "seagrass", "tall_seagrass", "kelp", "kelp_plant", "bubble_column", "lily_pad")]})
S2_LOAD += [
    "scoreboard objectives add topos_perlas dummy",
    "execute unless score #mv_buscar topos matches 0.. run scoreboard players set #mv_buscar topos 0",
    "scoreboard objectives add topos_mv_id dummy",
    "scoreboard objectives add topos_mv_clic dummy",
    "scoreboard objectives add topos_mv_sola dummy",
    "execute unless score #mv_id topos matches 0.. run scoreboard players set #mv_id topos 0",
    "execute unless score #perlas_total topos matches 0.. run scoreboard players set #perlas_total topos 0",
    'bossbar add topos:mareaviva {text:"Marea viva"}',
    "bossbar set topos:mareaviva color blue",
]
S2_SEGUNDO += ["function topos:marea_viva/revisar", "function topos:marea_viva/espejo"]
S2_DIA += ["execute unless score #dia topos matches 9.. if score #mv_activa topos matches 1 run function topos:marea_viva/cerrar",
           "execute unless score #dia topos matches 9.. run scoreboard players set #mv_buscar topos 0"]
_MV = "@e[type=minecraft:marker,tag=topos_mv_elegido,limit=1]"
fn(S2, "marea_viva/revisar", [
    "execute unless score #dia topos matches 9.. run return 0",
    "execute if score #mv_activa topos matches 1 run return run function topos:marea_viva/durante",
    "# De día se rearma para la noche siguiente",
    "execute if score #hora ls matches ..12000 run scoreboard players set #mv_noche topos 0",
    "execute if score #mv_buscar topos matches 1 run return run function topos:marea_viva/buscar/paso",
    "execute if score #mv_noche topos matches 1 run return 0",
    "execute if score #hora ls matches 13000..22999 run function topos:marea_viva/abrir",
])
fn(S2, "marea_viva/abrir", [
    "# Una vez por noche: busca agua honda cerca de un jugador al azar (3 intentos por segundo, 12 por jugador,",
    "# hasta 3 jugadores). Si no hay, esa noche el mar está quieto.",
    "scoreboard players set #mv_noche topos 1",
    "tag @a remove topos_mv_buscado",
    "scoreboard players set #mv_jug topos 0",
    "scoreboard players set #mv_buscar topos 1",
    "function topos:marea_viva/buscar/jugador",
])
fn(S2, "marea_viva/buscar/jugador", [
    "tag @a remove topos_mv_foco",
    "scoreboard players set #mv_int topos 0",
    "scoreboard players add #mv_jug topos 1",
    "execute if score #mv_jug topos matches ..3 in minecraft:overworld as @a[distance=0..,gamemode=!spectator,tag=!topos_mv_buscado,sort=random,limit=1] run tag @s add topos_mv_foco",
    "tag @a[tag=topos_mv_foco] add topos_mv_buscado",
    "execute unless entity @a[tag=topos_mv_foco] run scoreboard players set #mv_buscar topos 0",
    'execute if score #mv_buscar topos matches 0 run tellraw @a {text:"El mar está quieto esta noche.",color:"dark_aqua",italic:true}',
])
fn(S2, "marea_viva/buscar/paso", [
    "execute unless entity @a[tag=topos_mv_foco] run return run function topos:marea_viva/buscar/jugador",
    "execute if score #mv_buscar topos matches 1 run function topos:marea_viva/buscar/intento",
    "execute if score #mv_buscar topos matches 1 run function topos:marea_viva/buscar/intento",
    "execute if score #mv_buscar topos matches 1 run function topos:marea_viva/buscar/intento",
    "execute if score #mv_buscar topos matches 1 if score #mv_int topos matches 12.. run function topos:marea_viva/buscar/jugador",
])
fn(S2, "marea_viva/buscar/intento", [
    "scoreboard players add #mv_int topos 1",
    "execute store result storage topos:mv x int 1 run random value -64..64",
    "execute store result storage topos:mv z int 1 run random value -64..64",
    "execute store result score #ax topos run data get storage topos:mv x",
    "execute store result score #az topos run data get storage topos:mv z",
    "# A 24..64 bloques del jugador (anillo cuadrado)",
    "execute if score #ax topos matches -23..23 if score #az topos matches -23..23 run return 0",
    "function topos:marea_viva/buscar/probar with storage topos:mv",
])
fn(S2, "marea_viva/buscar/probar", [
    "$execute at @a[tag=topos_mv_foco,limit=1] positioned ~$(x) ~ ~$(z) run function topos:marea_viva/buscar/en"])
fn(S2, "marea_viva/buscar/en", [
    "execute unless loaded ~ ~ ~ run return 0",
    "execute if entity @e[type=minecraft:marker,tag=topos_camp_origen,distance=..70] run return 0",
    "execute if entity @e[type=minecraft:marker,tag=topos_minas_origen,distance=..120] run return 0",
    "# Agua de al menos 7 de hondo: desde el fondo, agua en el primer bloque y 6 más arriba",
    "execute positioned over ocean_floor if block ~ ~ ~ minecraft:water if block ~ ~6 ~ minecraft:water "
    "positioned over world_surface run function topos:marea_viva/buscar/hallado",
])
fn(S2, "marea_viva/buscar/hallado", [
    "scoreboard players set #mv_buscar topos 0",
    "tag @a remove topos_mv_foco",
    "kill @e[type=minecraft:marker,tag=topos_mv_elegido]",
    'summon minecraft:marker ~ ~ ~ {Tags:["topos_mv_elegido"]}',
    f"execute at {_MV} run function topos:marea_viva/abrir_aqui",
])
fn(S2, "marea_viva/abrir_aqui", [
    "# Cada marea tiene su número: las almejas de mareas viejas (en chunks que no se cargaron al cerrar) no pagan",
    "kill @e[tag=topos_mv_almeja]",
    "scoreboard players add #mv_id topos 1",
    f"execute store result score #mv_x topos run data get entity {_MV} Pos[0]",
    f"execute store result score #mv_z topos run data get entity {_MV} Pos[2]",
    "scoreboard players set #mv_activa topos 1",
    "scoreboard players set #mv_marea topos 0",
    "scoreboard players set #mv_puestas topos 0",
    "scoreboard players set #mv_abiertas topos 0",
    "function topos:marea_viva/poner_todo",
    'tellraw @a [{text:"🌊 ¡Marea viva! ",color:"dark_aqua",bold:true},{text:"Se abrió un remolino en X ",color:"aqua"},'
    '{score:{name:"#mv_x",objective:"topos"},color:"gold"},{text:"  Z ",color:"aqua"},{score:{name:"#mv_z",objective:"topos"},color:"gold"},'
    '{text:". En el fondo hay almejas con Perlas.",color:"aqua"}]',
    "execute as @a at @s run playsound minecraft:block.bubble_column.whirlpool_inside master @s ~ ~ ~ 1 0.7",
    "bossbar set topos:mareaviva players @a",
    "bossbar set topos:mareaviva visible true",
    "function topos:marea_viva/barra",
])
fn(S2, "marea_viva/poner_todo", [
    "# 6 almejas y 2 gigantes alrededor del remolino, con puntos alternativos si el fondo falla",
    "execute positioned ~4 ~ ~1 run function topos:marea_viva/almeja/probar",
    "execute positioned ~-3 ~ ~4 run function topos:marea_viva/almeja/probar",
    "execute positioned ~-2 ~ ~-5 run function topos:marea_viva/almeja/probar",
    "execute positioned ~6 ~ ~-3 run function topos:marea_viva/almeja/probar",
    "execute positioned ~-6 ~ ~ run function topos:marea_viva/almeja/probar",
    "execute positioned ~1 ~ ~7 run function topos:marea_viva/almeja/probar",
    "execute if score #mv_puestas topos matches ..5 positioned ~-7 ~ ~-4 run function topos:marea_viva/almeja/probar",
    "execute if score #mv_puestas topos matches ..5 positioned ~7 ~ ~4 run function topos:marea_viva/almeja/probar",
    "scoreboard players set #mv_gigante topos 1",
    "scoreboard players set #mv_prof topos 0",
    "execute positioned ~9 ~ ~-1 run function topos:marea_viva/fondo",
    "execute positioned ~-9 ~ ~2 run function topos:marea_viva/almeja/probar_gigante",
    "execute if score #mv_puestas topos matches ..7 positioned ~2 ~ ~-9 run function topos:marea_viva/almeja/probar_gigante",
    "execute if score #mv_puestas topos matches ..7 positioned ~-2 ~ ~9 run function topos:marea_viva/almeja/probar_gigante",
    "scoreboard players set #mv_gigante topos 0",
    "# Peligro: ahogados rondando el remolino (más en la Noche de Marea)",
    "execute store result score #n topos if entity @e[type=minecraft:drowned,tag=topos_mv_mob]",
    "execute if score #n topos matches ..3 run function topos:marea_viva/ahogados",
    "execute if score #mn_activa topos matches 1 if score #n topos matches ..7 run function topos:marea_viva/ahogados",
])
fn(S2, "marea_viva/almeja/probar", [
    "scoreboard players set #mv_prof topos 0",
    "function topos:marea_viva/fondo",
])
fn(S2, "marea_viva/almeja/probar_gigante", [
    "scoreboard players set #mv_gigante topos 1",
    "scoreboard players set #mv_prof topos 0",
    "function topos:marea_viva/fondo",
])
fn(S2, "marea_viva/fondo", [
    "# Baja desde la superficie hasta el primer bloque sólido (tope de 24); si no lo encuentra, no pone nada",
    "scoreboard players add #mv_prof topos 1",
    "execute if score #mv_prof topos matches 25.. run return 0",
    "execute if block ~ ~-1 ~ #topos:mv_pasable positioned ~ ~-1 ~ run return run function topos:marea_viva/fondo",
    "execute unless block ~ ~ ~ minecraft:water run return 0",
    "execute if score #mv_gigante topos matches 1 run return run function topos:marea_viva/gigante/poner",
    "function topos:marea_viva/almeja/poner",
])
_DISPLAY = ('summon minecraft:item_display ~ ~0.4 ~ {{item:{{id:"minecraft:nautilus_shell",count:1}},Glowing:1b,'
            'glow_color_override:{color},brightness:{{sky:15,block:15}},'
            'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[{s}f,{s}f,{s}f]}},'
            'Tags:["topos_mv_almeja","topos_mv_display"]}}')
fn(S2, "marea_viva/almeja/poner", [
    "execute align xz positioned ~0.5 ~ ~0.5 run " + _DISPLAY.format(color=4176815, s=1.4),
    'execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:interaction ~ ~ ~ {width:1.2f,height:1.2f,response:1b,Tags:["topos_mv_almeja","topos_mv_chica"]}',
    "scoreboard players operation @e[tag=topos_mv_almeja,distance=..1.5] topos_mv_id = #mv_id topos",
    "scoreboard players set @e[type=minecraft:interaction,tag=topos_mv_chica,distance=..1.5] topos_mv_clic 0",
    "scoreboard players set @e[type=minecraft:interaction,tag=topos_mv_chica,distance=..1.5] topos_mv_sola 0",
    "scoreboard players add #mv_puestas topos 1",
    "particle minecraft:bubble_column_up ~ ~ ~ 0.3 0.6 0.3 0.05 20",
])
fn(S2, "marea_viva/gigante/poner", [
    "scoreboard players set #mv_gigante topos 2",
    "execute align xz positioned ~0.5 ~ ~0.5 run " + _DISPLAY.format(color=16766720, s=2.6),
    'execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:interaction ~ ~ ~ {width:2f,height:1.8f,response:1b,Tags:["topos_mv_almeja","topos_mv_gigante"]}',
    "scoreboard players operation @e[tag=topos_mv_almeja,distance=..1.5] topos_mv_id = #mv_id topos",
    "scoreboard players add #mv_puestas topos 1",
])
fn(S2, "marea_viva/ahogados", [
    'summon minecraft:drowned ~3 ~-2 ~3 {Tags:["topos_visto","topos_mv_mob"]}',
    'summon minecraft:drowned ~-3 ~-2 ~-3 {Tags:["topos_visto","topos_mv_mob"]}',
    'summon minecraft:drowned ~4 ~-2 ~-4 {Tags:["topos_visto","topos_mv_mob"]}',
    'summon minecraft:drowned ~-4 ~-2 ~4 {Tags:["topos_visto","topos_mv_mob"]}',
])
fn(S2, "marea_viva/durante", [
    "execute if score #hora ls matches 23000.. run return run function topos:marea_viva/cerrar",
    "execute if score #hora ls matches ..12000 run return run function topos:marea_viva/cerrar",
    f"execute at {_MV} run particle minecraft:splash ~ ~0.2 ~ 2.5 0.1 2.5 0.2 80",
    f"execute at {_MV} run particle minecraft:bubble_pop ~ ~0.2 ~ 2 0.1 2 0.05 40",
    "execute at @e[type=minecraft:item_display,tag=topos_mv_display] run particle minecraft:bubble_column_up ~ ~ ~ 0.2 0.4 0.2 0.05 6",
])
fn(S2, "marea_viva/tick", [
    "execute unless score #mv_activa topos matches 1 run return 0",
    "execute as @e[tag=topos_mv_almeja] unless score @s topos_mv_id = #mv_id topos run kill @s",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_chica] if data entity @s interaction run function topos:marea_viva/almeja/clic",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_gigante] if data entity @s interaction run function topos:marea_viva/gigante/clic",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_chica] at @s run tag @s add topos_mv_sola",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_chica] at @s if entity @a[distance=..6] run tag @s remove topos_mv_sola",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_chica,tag=topos_mv_sola] run scoreboard players add @s topos_mv_sola 1",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_chica,tag=!topos_mv_sola] run scoreboard players set @s topos_mv_sola 0",
    "execute as @e[type=minecraft:interaction,tag=topos_mv_chica,scores={topos_mv_sola=100..}] run function topos:marea_viva/almeja/cerrar_sola",
])
_SUMAR = ["scoreboard players add #perlas_total topos {n}",
          "scoreboard players add #mv_marea topos {n}",
          "execute if score #mn_activa topos matches 1 run scoreboard players add #perlas_total topos {n}",
          "execute if score #mn_activa topos matches 1 run scoreboard players add #mv_marea topos {n}",
          "scoreboard players set #mv_gana topos {n}",
          "execute if score #mn_activa topos matches 1 run scoreboard players set #mv_gana topos {n2}"]
fn(S2, "marea_viva/almeja/clic", [
    "tag @a remove topos_mv_quien",
    "execute on target run tag @s add topos_mv_quien",
    "data remove entity @s interaction",
    'execute as @a[tag=topos_mv_quien,limit=1] at @s unless block ~ ~1.6 ~ minecraft:water run title @s actionbar {text:"Tienes que sumergirte para abrir la almeja.",color:"aqua"}',
    "execute as @a[tag=topos_mv_quien,limit=1] at @s unless block ~ ~1.6 ~ minecraft:water run return 0",
    "scoreboard players add @s topos_mv_clic 1",
    "execute store result score #r topos run random value 1..100",
    "execute if score #r topos matches ..35 at @s run summon minecraft:drowned ~2 ~ ~ {Tags:[\"topos_visto\",\"topos_mv_mob\"]}",
    "execute if score @s topos_mv_clic matches ..3 run return run function topos:marea_viva/almeja/progreso",
    "function topos:marea_viva/almeja/abrir",
])
fn(S2, "marea_viva/almeja/progreso", [
    'execute as @a[tag=topos_mv_quien,limit=1] at @s run title @s actionbar [{text:"Almeja: ",color:"dark_aqua"},{score:{name:"@e[type=minecraft:interaction,tag=topos_mv_chica,sort=nearest,limit=1]",objective:"topos_mv_clic"},color:"gold"},{text:"/4",color:"aqua"}]',
    "execute at @s run playsound minecraft:block.wood.hit master @a[distance=..12] ~ ~ ~ 0.5 0.8",
    "execute at @s run particle minecraft:bubble_pop ~ ~0.5 ~ 0.25 0.25 0.25 0.02 12",
])
fn(S2, "marea_viva/almeja/cerrar_sola", [
    "scoreboard players set @s topos_mv_clic 0",
    "scoreboard players set @s topos_mv_sola 0",
    "tag @s remove topos_mv_sola",
    "execute at @s run particle minecraft:bubble_pop ~ ~0.5 ~ 0.3 0.2 0.3 0.02 16",
])
fn(S2, "marea_viva/almeja/abrir", [
    *[l.format(n=2, n2=4) for l in _SUMAR],
    'tellraw @a [{selector:"@a[tag=topos_mv_quien,limit=1]",color:"aqua"},{text:" abrió una almeja: +",color:"dark_aqua"},'
    '{score:{name:"#mv_gana",objective:"topos"},color:"gold"},{text:" Perla para todos",color:"dark_aqua"}]',
    "execute at @s run playsound minecraft:entity.player.levelup master @a[distance=..24] ~ ~ ~ 0.6 1.6",
    "execute at @s run particle minecraft:glow ~ ~0.6 ~ 0.4 0.4 0.4 0 30",
    "execute at @s run kill @e[type=minecraft:item_display,tag=topos_mv_display,distance=..0.8]",
    "scoreboard players add #mv_abiertas topos 1",
    "function topos:marea_viva/barra",
    "function topos:marea_viva/comprobar_fin",
    "kill @s",
])
fn(S2, "marea_viva/gigante/clic", [
    "# Se abre solo si dos jugadores distintos le dan clic con menos de 1 s (20 ticks) de diferencia",
    "tag @a remove topos_mv_quien",
    "execute on target run tag @s add topos_mv_quien",
    "data remove entity @s interaction",
    "execute store result score #ahora topos run time query gametime",
    "scoreboard players operation #dif topos = #ahora topos",
    "scoreboard players operation #dif topos -= #mv_g_t topos",
    "execute if entity @a[tag=topos_mv_quien,tag=topos_mv_g1] run return run scoreboard players operation #mv_g_t topos = #ahora topos",
    "execute if entity @a[tag=topos_mv_g1] if score #dif topos matches ..20 run tag @a[tag=topos_mv_quien] add topos_mv_g2",
    "execute if entity @a[tag=topos_mv_g2] run return run function topos:marea_viva/gigante/abrir",
    "tag @a remove topos_mv_g1",
    "tag @a[tag=topos_mv_quien] add topos_mv_g1",
    "scoreboard players operation #mv_g_t topos = #ahora topos",
    'title @a[tag=topos_mv_quien] actionbar {text:"Es muy pesada: ¡que otro le dé clic al mismo tiempo!",color:"gold"}',
])
fn(S2, "marea_viva/gigante/abrir", [
    *[l.format(n=4, n2=8) for l in _SUMAR],
    'tellraw @a [{selector:"@a[tag=topos_mv_g1,limit=1]",color:"aqua"},{text:" y ",color:"dark_aqua"},{selector:"@a[tag=topos_mv_g2,limit=1]",color:"aqua"},'
    '{text:" abrieron la almeja gigante: +",color:"dark_aqua"},{score:{name:"#mv_gana",objective:"topos"},color:"gold"},{text:" Perlas para todos",color:"dark_aqua"}]',
    "execute at @s run playsound minecraft:ui.toast.challenge_complete master @a[distance=..24] ~ ~ ~ 0.8 1.2",
    "execute at @s run particle minecraft:glow ~ ~1 ~ 0.8 0.8 0.8 0 60",
    "execute at @s run kill @e[type=minecraft:item_display,tag=topos_mv_display,distance=..0.8]",
    "tag @a remove topos_mv_g1",
    "tag @a remove topos_mv_g2",
    "scoreboard players add #mv_abiertas topos 1",
    "function topos:marea_viva/barra",
    "function topos:marea_viva/comprobar_fin",
    "kill @s",
])
fn(S2, "marea_viva/comprobar_fin", [
    "execute unless score #mv_abiertas topos = #mv_puestas topos run return 0",
    "scoreboard players set #mv_activa topos 0",
    "bossbar set topos:mareaviva visible false",
    "kill @e[type=minecraft:marker,tag=topos_mv_elegido]",
    'tellraw @a {text:"La Marea viva se calmó: abrieron todas las almejas.",color:"dark_aqua",italic:true}',
])
fn(S2, "marea_viva/barra", [
    'bossbar set topos:mareaviva name [{text:"Marea viva: ",color:"dark_aqua"},{score:{name:"#mv_marea",objective:"topos"},color:"gold"},{text:" Perlas",color:"dark_aqua"}]',
])
fn(S2, "marea_viva/espejo", [
    "# Cada Perla abierta le llega a cada jugador: a quien tenga menos se le da la diferencia",
    "execute as @a unless score @s topos_perlas matches 0.. run scoreboard players set @s topos_perlas 0",
    "execute as @a unless score @s topos_perlas >= #perlas_total topos run function topos:marea_viva/dar",
])
fn(S2, "marea_viva/dar", [
    "scoreboard players operation #n topos = #perlas_total topos",
    "scoreboard players operation #n topos -= @s topos_perlas",
    "execute store result storage topos:tmp n int 1 run scoreboard players get #n topos",
    "function topos:marea_viva/dar_n with storage topos:tmp",
    "scoreboard players operation @s topos_perlas = #perlas_total topos",
    'tellraw @s [{text:"+",color:"dark_aqua"},{score:{name:"#n",objective:"topos"},color:"gold"},{text:" Perla Abisal (Marea viva del grupo)",color:"dark_aqua"}]',
])
fn(S2, "marea_viva/dar_n", ["$" + give("perla_abisal", "$(n)")])
fn(S2, "marea_viva/cerrar", [
    "scoreboard players set #mv_activa topos 0",
    "kill @e[tag=topos_mv_almeja]",
    "execute as @e[tag=topos_mv_mob] at @s unless entity @a[distance=..24] run function topos:marea_noche/llevar",
    "kill @e[type=minecraft:marker,tag=topos_mv_elegido]",
    "scoreboard players set #mv_buscar topos 0",
    "tag @a remove topos_mv_g1",
    "bossbar set topos:mareaviva visible false",
    'tellraw @a {text:"La Marea viva baja. Las almejas que quedaban se fueron con el agua.",color:"dark_aqua",italic:true}',
])
fn(S2, "admin/marea_viva/abrir", [
    "# Para probar: busca agua honda a 24-64 bloques de ti (12 intentos ya); si no hay, sigue con otro jugador",
    "execute if score #mv_activa topos matches 1 run function topos:marea_viva/cerrar",
    "scoreboard players set #mv_noche topos 1",
    "tag @a remove topos_mv_buscado",
    "tag @a remove topos_mv_foco",
    "tag @s add topos_mv_foco",
    "tag @s add topos_mv_buscado",
    "scoreboard players set #mv_jug topos 1",
    "scoreboard players set #mv_int topos 0",
    "scoreboard players set #mv_buscar topos 1",
    *["execute if score #mv_buscar topos matches 1 run function topos:marea_viva/buscar/paso"] * 4,
])
fn(S2, "admin/marea_viva/cerrar", ["function topos:marea_viva/cerrar"])

# --- Obras genéricas (v0.10.7): misma cadena que las Minas, parametrizada ---------------------------------
import escultor as E  # noqa: E402

S2_LOAD += ["scoreboard players set #obra topos 0"]
OBRAS = []   # nombres, para admin/construir/cancelar_obras


def _costura_eliptica(caja, margen=10):
    """Columnas (x, z, he, w, c): dentro de la elipse inscrita en la caja se aplana a 0; en el anillo de `margen`
    bloques se funde con el terreno real (w sube de 0 a 1000). Así la obra no queda en una caja cuadrada."""
    x1, _, z1, x2, _, z2 = caja
    cx, cz = (x1 + x2) / 2, (z1 + z2) / 2
    ax, az = max((x2 - x1) / 2, 1), max((z2 - z1) / 2, 1)
    out = []
    for x in range(int(x1 - margen), int(x2 + margen) + 1):
        for z in range(int(z1 - margen), int(z2 + margen) + 1):
            rm = math.hypot((x - cx) / ax, (z - cz) / az)
            d = (rm - 1) * min(ax, az)          # bloques fuera de la elipse (aprox.)
            if d >= margen:
                continue
            t = max(0.0, d / margen)
            w = int(round(t * t * (3 - 2 * t) * 1000))
            out.append((x, z, 0, min(w, 999), 0))
    return out


def obra(nombre, pasos, caja, ancla_tag, pack, al_terminar, costura=None, arbol="minecraft:oak", titulo=None):
    """Genera admin/construir/<nombre> y la cadena <nombre>/construir/*: medir suelo → relleno → costura → pNNN → fin.
    Construye en el ancla `ancla_tag` si existe; si no, la crea en los pies del admin. `caja` = (x1, y1, z1, x2, y2, z2)
    relativa al ancla. `costura`: columnas (x, z, he, w, c) o None para la elipse por defecto; False = sin costura."""
    titulo = titulo or nombre
    OBRAS.append(nombre)
    org = f"@e[type=minecraft:marker,tag={ancla_tag},limit=1]"
    en = f"execute at {org} run "
    x1, y1, z1, x2, y2, z2 = caja
    ymin, ymax = -64 - y1, 319 - y2
    m = 12                                   # margen del anillo de medición y la costura
    fx1, fz1, fx2, fz2 = x1 - m - 2, z1 - m - 2, x2 + m + 2, z2 + m + 2
    fl = f"~{fx1} ~{fz1} ~{fx2} ~{fz2}"
    base = f"{nombre}/construir"
    # Muestras de suelo en un anillo alrededor de la caja (fuera de la obra: al reconstruir no se mide a sí misma)
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    r_in = max(x2 - x1, z2 - z1) // 2 + 2
    muestras = [(cx + x, cz + z) for (x, z) in terreno_muestras(r_in, r_in + m - 2, 5)]
    fn(pack, f"admin/construir/{nombre}", [
        f"# Construye {titulo} en su ancla ({ancla_tag}); si no hay, en tus pies.",
        "execute if score #obra topos matches 1 run return run " + msg("@s", "Ya hay una obra en curso. Espera a que termine.", "red"),
        f"execute if score #{nombre}_lista topos matches 1 unless entity {org} run return run "
        + msg("@s", f"{titulo} ya está construida pero su ancla no está cargada. Acércate, o usa el comando para moverla a tus pies.", "red"),
        f"execute unless entity {org} align xyz run summon minecraft:marker ~0.5 ~ ~0.5 {{Tags:[\"topos_ancla_s2\",\"{ancla_tag}\"]}}",
        f"execute store result score #y topos run data get entity {org} Pos[1]",
        f"execute unless score #y topos matches {ymin}..{ymax} run return run "
        f'tellraw @s [{PREFIX},{{text:"{titulo}: el ancla debe estar entre Y={ymin} e Y={ymax}.",color:"red"}}]',
        f"kill @e[type=minecraft:marker,tag=topos_obra_{nombre}]",
        en + f"forceload add {fl}",
        "scoreboard players set #obra topos 1",
        f"scoreboard players set #{nombre}_lista topos 0",
        f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Construyendo {titulo} ({len(pasos)} pasos). No te muevas lejos.",color:"gold"}}]',
        f"schedule function topos:{base}/medir 40t replace",
    ])
    # Relleno: aire, agua y lava bajo tierra de la caja vuelven a ser roca (no quedan cuevas que se filtren)
    rell = []
    for y in range(y1, min(y2, -4) + 1, 32):
        for x in range(x1, x2 + 1, 32):
            for z in range(z1, z2 + 1, 32):
                ya, xa, za = min(y + 31, -4), min(x + 31, x2), min(z + 31, z2)
                for q in ("#minecraft:air", "minecraft:water", "minecraft:lava"):
                    rell.append(f"fill ~{x} ~{y} ~{z} ~{xa} ~{ya} ~{za} minecraft:stone replace {q}")
    rpasos = [rell[i:i + 8] for i in range(0, len(rell), 8)]
    cols = _costura_eliptica(caja) if costura is None else (costura or [])
    p0 = f"topos:{base}/p000" if pasos else f"topos:{base}/fin"
    tras_relleno = f"topos:{nombre}/costura/c000" if cols else p0
    n_cost = terreno_costura(nombre, org, cols, arbol, p0, pack=pack) if cols else 0
    primero = f"topos:{base}/r000" if rpasos else tras_relleno
    fn(pack, f"{base}/medir", [
        f"execute unless entity {org} run return run scoreboard players set #obra topos 0",
    ] + terreno_medir_cmds(org, muestras) + [
        f"execute unless score #oy topos matches {ymin}..{ymax} run "
        f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"{titulo}: el suelo aquí está fuera de Y={ymin}..{ymax}. Obra cancelada.",color:"red"}}]',
        f"execute unless score #oy topos matches {ymin}..{ymax} run " + en + f"forceload remove {fl}",
        f"execute unless score #oy topos matches {ymin}..{ymax} run return run scoreboard players set #obra topos 0",
        f"execute as {org} store result entity @s Pos[1] double 1 run scoreboard players get #oy topos",
        f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Suelo de {titulo}: Y=",color:"gold"}},{{score:{{name:"#oy",objective:"topos"}},color:"aqua"}}]',
        "# Quien esté bajo tierra en la obra sube al ancla (el relleno lo enterraría)",
        f"execute at {org} positioned ~{x1} ~{y1} ~{z1} run tp @a[dx={x2 - x1},dy={-1 - y1},dz={z2 - z1}] {org}",
        f"schedule function {primero} 5t replace",
    ])
    for i, cmds in enumerate(rpasos):
        sig = f"topos:{base}/r{i + 1:03d}" if i + 1 < len(rpasos) else tras_relleno
        fn(pack, f"{base}/r{i:03d}", ["execute unless score #obra topos matches 1 run return 0"]
           + [en + c for c in cmds] + [f"schedule function {sig} 3t replace"])
    esquinas = [(x1, z1), (x2, z2), (x1, z2), (x2, z1)]
    for i, paso in enumerate(pasos):
        sig = f"topos:{base}/p{i + 1:03d}" if i + 1 < len(pasos) else f"topos:{base}/fin"
        fn(pack, f"{base}/p{i:03d}", [
            f"execute unless entity {org} run return run scoreboard players set #obra topos 0",
            "execute unless score #obra topos matches 1 run return 0",
        ] + [f"execute at {org} unless loaded ~{x} ~ ~{z} run return run schedule function topos:{base}/p{i:03d} 10t replace"
             for (x, z) in esquinas] + [
            en + f"function topos:{base}/c{i:03d}",
            f'title @a[gamemode=creative] actionbar {{text:"Construyendo {titulo}: paso {i + 1}/{len(pasos)}",color:"gold"}}',
            f"schedule function {sig} 3t replace",
        ])
        fn(pack, f"{base}/c{i:03d}", paso)
    fn(pack, f"{base}/fin", [
        f"execute at {org} positioned ~{x1} ~{y1} ~{z1} run kill @e[type=minecraft:item,dx={x2 - x1},dy={y2 - y1},dz={z2 - z1}]",
        f"execute at {org} positioned ~{x1} ~{y1} ~{z1} run kill @e[type=minecraft:falling_block,dx={x2 - x1},dy={y2 - y1},dz={z2 - z1}]",
        en + f"forceload remove {fl}",
        "scoreboard players set #obra topos 0",
        f"scoreboard players set #{nombre}_lista topos 1",
    ] + list(al_terminar) + [
        f'tellraw @a[gamemode=creative] [{PREFIX},{{text:"Obra lista: {titulo}.",color:"green"}}]',
        "execute as @a[gamemode=creative] at @s run playsound minecraft:block.anvil.use master @s ~ ~ ~ 1 0.8",
    ])
    fn(pack, f"admin/construir/cancelar_{nombre}", [
        f"schedule clear topos:{base}/medir",
        f"schedule clear topos:{base}/fin",
    ] + [f"schedule clear topos:{base}/r{i:03d}" for i in range(len(rpasos))]
      + [f"schedule clear topos:{nombre}/costura/c{i:03d}" for i in range(n_cost)]
      + [f"schedule clear topos:{base}/p{i:03d}" for i in range(len(pasos))] + [
        en + f"forceload remove {fl}",
        "scoreboard players set #obra topos 0",
        msg("@s", f"Obra de {titulo} cancelada (lo ya puesto se queda).", "red"),
    ])
    fn(pack, f"admin/construir/ir_{nombre}", [f"tp @s {org}"])


# --- El Pescador Hueco (minijefe del nivel de Huesos del Templo) ---------------------------------------------
# Los focos de superficie y la marea que bajaba por tercios se quitaron (spec de la dungeon, 8 dic).
TEMPLO_ANC = "@e[type=minecraft:marker,tag=topos_a_templo,limit=1]"
S2_LOAD += [
    "team add topos_foco",
    "team modify topos_foco friendlyFire false",
    'bossbar add topos:pescador {text:"El Pescador Hueco",color:"dark_aqua"}',
    "bossbar set topos:pescador color green",
    "bossbar set topos:pescador max 120",
    "bossbar set topos:pescador visible false",
]
fn(S2, "templo/huesos/pescador", [
    'summon minecraft:bogged ~ ~ ~ {CustomName:' + txt("El Pescador Hueco", "dark_aqua", bold=True)
    + ',CustomNameVisible:1b,PersistenceRequired:1b,CanPickUpLoot:0b,'
    'Tags:["topos_visto","topos_nuevo","topos_jefe","topos_s2_jefe","topos_pescador","topos_templo_mob"],'
    'equipment:{mainhand:{id:"minecraft:trident",count:1},head:{id:"minecraft:chainmail_helmet",count:1}},'
    "drop_chances:{mainhand:0.0f,head:0.0f},"
    'attributes:[{id:"minecraft:max_health",base:120},{id:"minecraft:scale",base:1.4},'
    '{id:"minecraft:attack_damage",base:9},{id:"minecraft:armor",base:8},{id:"minecraft:knockback_resistance",base:0.6},'
    '{id:"minecraft:follow_range",base:40},{id:"minecraft:movement_speed",base:0.27}],Health:120f}',
    "bossbar set topos:pescador players @a[distance=..48]",
    "bossbar set topos:pescador value 120",
    "bossbar set topos:pescador visible true",
    "playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..48] ~ ~ ~ 1 0.7",
])
fn(S2, "templo/huesos/barra", [
    "execute unless entity @e[tag=topos_pescador] run return run bossbar set topos:pescador visible false",
    "execute store result bossbar topos:pescador value run data get entity @e[tag=topos_pescador,limit=1] Health",
    "execute at @e[tag=topos_pescador,limit=1] run bossbar set topos:pescador players @a[distance=..48]",
])
S2_SEGUNDO += ["function topos:templo/huesos/barra"]


# --- El Templo Ahogado, Subida 1 (v0.10.8): hondonada con la marea, frontón, bajada y Atrio inundado ------------
# Origen = topos_templo_origen (en el pantano). Al terminar, el mismo marcador lleva topos_a_templo y su chunk
# queda con forceload para que la entrada y la reja se abran aunque nadie esté cerca.
import templo as TP  # noqa: E402

TEMPLO_ORIG = "@e[type=minecraft:marker,tag=topos_templo_origen,limit=1]"
_EN_T = f"execute at {TEMPLO_ORIG} run "
obra("templo", TP.pasos(), TP.CAJA, "topos_templo_origen", S2, al_terminar=[
    f"tag {TEMPLO_ORIG} add topos_a_templo",
    f"execute store result score #templo_x topos run data get entity {TEMPLO_ORIG} Pos[0]",
    f"execute store result score #templo_z topos run data get entity {TEMPLO_ORIG} Pos[2]",
    _EN_T + "forceload add ~ ~",
    "scoreboard players set #reja_ap topos -1",
    "function topos:templo/reiniciar",
], costura=_costura_eliptica((-24, 0, -24, 24, 0, 22), margen=8), arbol="minecraft:mangrove", titulo="El Templo Ahogado")
_cab = [f"execute unless entity {TEMPLO_ORIG} run return 0"]
_RX1, _RY1, _RZ1, _RX2, _RY2, _RZ2 = TP.REJA
_REJA = f"~{_RX1} ~{_RY1} ~{_RZ1} ~{_RX2} ~{_RY2} ~{_RZ2}"
_ENTRADA = "~{} ~{} ~{} ~{} ~{} ~{}".format(*TP.ENTRADA)
_reja_cargada = [f"execute at {TEMPLO_ORIG} unless loaded ~{x} ~ ~{z} run return 0"
                 for x, z in ((_RX1, _RZ1), (_RX2, _RZ1), (TP.ENTRADA[0], TP.ENTRADA[2]), (TP.ENTRADA[3], TP.ENTRADA[5]))]
fn(S2, "templo/reja/abrir", _cab + _reja_cargada + [
    _EN_T + f"fill {_REJA} minecraft:water replace minecraft:iron_bars",
    "# La entrada del frontón: barreras hasta el día 14",
    _EN_T + f"fill {_ENTRADA} minecraft:air replace minecraft:barrier",
    "execute if score #reja_ap topos matches 0 run " + msg("@a", "Se oye un golpe de metal bajo el pantano: la reja del Atrio del Templo se abrió.", "dark_aqua"),
    "scoreboard players set #reja_ap topos 1",
])
fn(S2, "templo/reja/cerrar", _cab + _reja_cargada + [
    _EN_T + f"fill {_REJA} minecraft:iron_bars[waterlogged=true] replace minecraft:water",
    _EN_T + f"fill {_REJA} minecraft:iron_bars replace minecraft:air",
    _EN_T + f"fill {_ENTRADA} minecraft:barrier replace minecraft:air",
    "scoreboard players set #reja_ap topos 0",
])
fn(S2, "admin/templo/abrir_reja", ["function topos:templo/reja/abrir",
                                   msg("@s", "Reja del Atrio abierta (si el Templo está cargado). admin/dia/13 o menos la vuelve a cerrar.", "green")])
fn(S2, "admin/templo/cerrar_reja", ["function topos:templo/reja/cerrar",
                                    msg("@s", "Reja del Atrio cerrada (si el Templo está cargado).", "green")])
S2_DIA += [
    "execute if score #dia topos matches 14.. run function topos:templo/reja/abrir",
    "execute unless score #dia topos matches 14.. run function topos:templo/reja/cerrar",
]
S2_SEGUNDO += [
    "# Entrada y reja: si el Templo no estaba cargado cuando cambiaron, se aplican apenas se cargue",
    "execute if score #dia topos matches 14.. unless score #reja_ap topos matches 1 run function topos:templo/reja/abrir",
    "execute unless score #dia topos matches 14.. unless score #reja_ap topos matches 0 run function topos:templo/reja/cerrar",
]
S2_LOAD += ["execute unless score #reja_ap topos matches -1.. run scoreboard players set #reja_ap topos -1",
            "execute unless score #llave_hundida topos matches 0.. run scoreboard players set #llave_hundida topos 0",
            "execute unless score #llave_seca topos matches 0.. run scoreboard players set #llave_seca topos 0",
            "execute unless score #guardian_mohoso topos matches 0.. run scoreboard players set #guardian_mohoso topos 0",
            'bossbar add topos:guardian_mohoso {text:"El Guardián Mohoso",color:"dark_green"}',
            "bossbar set topos:guardian_mohoso color green",
            "bossbar set topos:guardian_mohoso max 240",
            "bossbar set topos:guardian_mohoso visible false"]

# --- Alas obligatorias y Guardián Mohoso ---------------------------------------------------------------
_ANC_LLAVE_H = "@e[type=minecraft:marker,tag=topos_a_llave_hundida,limit=1]"
_ANC_LLAVE_S = "@e[type=minecraft:marker,tag=topos_a_llave_seca,limit=1]"
_ANC_GUARDIAN = "@e[type=minecraft:marker,tag=topos_a_guardian_mohoso,limit=1]"


def _fill_rel(caja, bloque, reemplazo=None):
    x1, y1, z1, x2, y2, z2 = caja
    s = f"fill ~{x1} ~{y1} ~{z1} ~{x2} ~{y2} ~{z2} {bloque}"
    return s + (f" replace {reemplazo}" if reemplazo else "")


fn(S2, "templo/llaves/rearmar", [
    "kill @e[tag=topos_llave_templo]",
    f'execute at {_ANC_LLAVE_H} run summon minecraft:item_display ~ ~ ~ {{item:{{id:"minecraft:oxidized_copper",count:1}},Glowing:1b,glow_color_override:3178250,transformation:{{scale:[0.45f,0.9f,0.2f]}},Tags:["topos_llave_templo","topos_llave_h_display"]}}',
    f'execute at {_ANC_LLAVE_H} run summon minecraft:interaction ~ ~ ~ {{width:1.2f,height:1.6f,response:1b,Tags:["topos_llave_templo","topos_llave_h"]}}',
    f'execute at {_ANC_LLAVE_S} run summon minecraft:item_display ~ ~ ~ {{item:{{id:"minecraft:oxidized_copper",count:1}},Glowing:1b,glow_color_override:3178250,transformation:{{scale:[0.45f,0.9f,0.2f]}},Tags:["topos_llave_templo","topos_llave_s_display"]}}',
    f'execute at {_ANC_LLAVE_S} run summon minecraft:interaction ~ ~ ~ {{width:1.2f,height:1.6f,response:1b,Tags:["topos_llave_templo","topos_llave_s"]}}',
])
fn(S2, "templo/llaves/tick", [
    "execute as @e[type=minecraft:interaction,tag=topos_llave_h] if data entity @s interaction run function topos:templo/llaves/recoger_hundida",
    "execute as @e[type=minecraft:interaction,tag=topos_llave_s] if data entity @s interaction run function topos:templo/llaves/recoger_seca",
])
for _lado, _score, _tag, _nombre in (
        ("hundida", "#llave_hundida", "h", "Ala Hundida"),
        ("seca", "#llave_seca", "s", "Ala Seca")):
    fn(S2, f"templo/llaves/recoger_{_lado}", [
        "tag @a remove topos_llave_quien",
        "execute on target run tag @s add topos_llave_quien",
        "data remove entity @s interaction",
        f"scoreboard players set {_score} topos 1",
        f"execute at @s run kill @e[tag=topos_llave_{_tag}_display,distance=..2]",
        'title @a[tag=topos_llave_quien] title {text:"Mitad de la llave",color:"dark_aqua"}',
        f'title @a[tag=topos_llave_quien] subtitle {{text:"Recuperada en el {_nombre}",color:"green"}}',
        "playsound minecraft:block.vault.open_shutter master @a[tag=topos_llave_quien] ~ ~ ~ 1 0.8",
        "function topos:templo/cripta/abrir",
        "kill @s",
    ])
fn(S2, "templo/cripta/abrir", [
    "execute unless score #llave_hundida topos matches 1 run return 0",
    "execute unless score #llave_seca topos matches 1 run return 0",
] + [_EN_T + _fill_rel(c, "minecraft:air", "minecraft:barrier") for c in TP.SELLOS_CRIPTA] + [
    'title @a title {text:"La llave está completa",color:"dark_aqua"}',
    'title @a subtitle {text:"La Cripta del Guardián se abrió",color:"green"}',
    _EN_T + "playsound minecraft:block.vault.open_shutter master @a[distance=..160] ~ ~ ~ 2 0.6",
])
fn(S2, "templo/guardian/revisar", [
    "execute unless score #llave_hundida topos matches 1 run return 0",
    "execute unless score #llave_seca topos matches 1 run return 0",
    "execute if score #guardian_mohoso topos matches 0 at " + _ANC_GUARDIAN + " if entity @a[distance=..12,gamemode=!spectator] run function topos:templo/guardian/invocar",
    "execute if score #guardian_mohoso topos matches 1 unless entity @e[tag=topos_guardian_mohoso] run function topos:templo/guardian/completar",
    "execute if entity @e[tag=topos_guardian_mohoso] run function topos:templo/guardian/barra",
])
fn(S2, "templo/guardian/invocar", [
    "scoreboard players set #guardian_mohoso topos 1",
    f'execute at {_ANC_GUARDIAN} run summon minecraft:zombie ~ ~ ~ {{CustomName:' + txt("El Guardián Mohoso", "dark_green", bold=True)
    + ',CustomNameVisible:1b,PersistenceRequired:1b,CanPickUpLoot:0b,Tags:["topos_visto","topos_jefe","topos_s2_jefe","topos_guardian_mohoso"],'
    'equipment:{mainhand:{id:"minecraft:chain",count:1},head:{id:"minecraft:moss_block",count:1},chest:{id:"minecraft:chainmail_chestplate",count:1}},'
    'drop_chances:{mainhand:0.0f,head:0.0f,chest:0.0f},attributes:[{id:"minecraft:max_health",base:240},{id:"minecraft:scale",base:1.8},'
    '{id:"minecraft:attack_damage",base:13},{id:"minecraft:armor",base:14},{id:"minecraft:knockback_resistance",base:0.85},'
    '{id:"minecraft:follow_range",base:48},{id:"minecraft:movement_speed",base:0.24}],Health:240f}',
    "team join topos_foco @e[tag=topos_guardian_mohoso]",
    "bossbar set topos:guardian_mohoso visible true",
    'title @a[distance=..48] title {text:"El Guardián Mohoso",color:"dark_green",bold:true}',
    "playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..64] ~ ~ ~ 1.5 0.6",
])
fn(S2, "templo/guardian/barra", [
    "execute store result bossbar topos:guardian_mohoso value run data get entity @e[tag=topos_guardian_mohoso,limit=1] Health",
    "execute at @e[tag=topos_guardian_mohoso,limit=1] run bossbar set topos:guardian_mohoso players @a[distance=..56]",
])
fn(S2, "templo/guardian/completar", [
    "execute if score #guardian_mohoso topos matches 2 run return 0",
    "scoreboard players set #guardian_mohoso topos 2",
    "bossbar set topos:guardian_mohoso visible false",
    _EN_T + _fill_rel(TP.SELLO_GUARDIAN, "minecraft:air", "minecraft:barrier"),
    f"execute at {_ANC_GUARDIAN} run summon minecraft:experience_orb ~ ~1 ~ {{Value:100}}",
    'title @a title {text:"Guardián derrotado",color:"green"}',
    'title @a subtitle {text:"El camino hacia las profundidades está abierto",color:"dark_aqua"}',
    "# Desde aquí, quien muera reaparece en la Cripta, al pie de la bajada a Raíces",
    _EN_T + "positioned ~{} ~{} ~{} run spawnpoint @a[distance=..200] ~ ~ ~".format(*TP.REAPARICION["guardian"]),
])
fn(S2, "templo/reiniciar", [
    "kill @e[tag=topos_guardian_mohoso]",
    "bossbar set topos:guardian_mohoso visible false",
    "scoreboard players set #llave_hundida topos 0",
    "scoreboard players set #llave_seca topos 0",
    "scoreboard players set #guardian_mohoso topos 0",
] + [_EN_T + _fill_rel(c, "minecraft:barrier") for c in TP.SELLOS_CRIPTA] + [
    _EN_T + _fill_rel(TP.SELLO_GUARDIAN, "minecraft:barrier"),
    "function topos:templo/llaves/rearmar",
    "function topos:templo/nivel/raices/rearmar",
    "function topos:templo/nivel/lodo/rearmar",
    "function topos:templo/nivel/huesos/rearmar",
    "execute if score #madre topos matches 1 run function topos:templo/madre/reiniciar",
    "scoreboard players set #madre_vencida topos 0",
])
fn(S2, "admin/templo/reiniciar", ["function topos:templo/reiniciar", msg("@s", "Templo rearmado: llaves, Cripta, Guardián y los núcleos de los niveles.", "green")])
fn(S2, "admin/templo/guardian", ["function topos:templo/guardian/invocar"])
fn(S2, "admin/templo/guardian_limpiar", ["kill @e[tag=topos_guardian_mohoso]", "function topos:templo/guardian/completar"])
S2_SEGUNDO += ["function topos:templo/llaves/tick", "function topos:templo/guardian/revisar"]

# --- Niveles profundos: núcleo, oleadas, sello de bajada y reaparición ------------------------------------
# Cada nivel (Raíces, Lodo, Huesos) despierta cuando alguien llega a ≤12 de su núcleo: tres oleadas (en Huesos la
# última trae al Pescador Hueco). Si se van todos (≥40) se reinician. Al limpiarlo: se rompe el núcleo, se abre el
# sello de barreras del túnel al nivel siguiente y la reaparición del grupo baja a la entrada de ese nivel.
# #nv_<id> = 1 si está limpio; templo/nivel/<id>/aplicar pone núcleo y sello según #nv_<id> (con reintento si la
# zona no está cargada, comparando #nv_<id>_ap). Antes del día 14 todo queda rearmado.
_NOMBRE_NIVEL = {"raices": "Nivel de Raíces", "lodo": "Nivel de Lodo", "huesos": "Nivel de Huesos"}
_CABEZA_NIVEL = {"raices": "minecraft:mangrove_roots", "lodo": "minecraft:mud", "huesos": "minecraft:bone_block"}
_OLAS_NIVEL = {"raices": ["zzzdw", "zzzddw", "zzzzddww"], "lodo": ["sssdd", "sssddd", "ssssdddw"],
               "huesos": ["kkkkb", "kkkbbb", "kkb"]}
_SIG_NIVEL = {"raices": "el Nivel de Lodo", "lodo": "el Nivel de Huesos", "huesos": "la Cámara de la Madre"}


def _mob_nivel(nid, tipo):
    tags = f'Tags:["topos_visto","topos_nuevo","topos_templo_mob","topos_nm_{nid}"],PersistenceRequired:1b'
    casco = f',equipment:{{head:{{id:"{_CABEZA_NIVEL[nid]}",count:1}}}},drop_chances:{{head:0.0f}}'
    return {
        "z": f"summon minecraft:zombie ~ ~ ~ {{{tags}{casco}}}",
        "w": f"summon minecraft:witch ~ ~ ~ {{{tags}}}",
        "s": f"summon minecraft:slime ~ ~ ~ {{{tags},Size:2}}",
        "d": f"summon minecraft:drowned ~ ~ ~ {{{tags}{casco}}}",
        "k": f"summon minecraft:skeleton ~ ~ ~ {{{tags}{casco}}}",
        "b": f"summon minecraft:bogged ~ ~ ~ {{{tags}{casco}}}",
    }[tipo]


for _nid in ("raices", "lodo", "huesos"):
    _f = f"templo/nivel/{_nid}"
    _nom = _NOMBRE_NIVEL[_nid]
    (_nx, _ny, _nz), _nbloque = TP.NUCLEOS[_nid]
    _EN_N = f"execute at {TEMPLO_ORIG} positioned ~{_nx} ~{_ny} ~{_nz} "
    _sx1, _sy1, _sz1, _sx2, _sy2, _sz2 = TP.SELLOS_NIVEL[_nid]
    _SELLO_N = f"~{_sx1} ~{_sy1} ~{_sz1} ~{_sx2} ~{_sy2} ~{_sz2}"
    _pts = TP.puntos_olas(_nid)
    S2_LOAD += [f"execute unless score #nv_{_nid} topos matches 0.. run scoreboard players set #nv_{_nid} topos 0",
                f"execute unless score #nvo_{_nid} topos matches 0.. run scoreboard players set #nvo_{_nid} topos 0",
                f"execute unless score #nv_{_nid}_ap topos matches -1.. run scoreboard players set #nv_{_nid}_ap topos -1"]
    for _n, _ola in enumerate(_OLAS_NIVEL[_nid], 1):
        _lineas = [f"execute positioned ~{_pts[i % len(_pts)][0]} ~{_pts[i % len(_pts)][1]} ~{_pts[i % len(_pts)][2]} "
                   f"run {_mob_nivel(_nid, t)}" for i, t in enumerate(_ola)]
        if _nid == "huesos" and _n == 3:
            _lineas.append("execute positioned ~ ~-1 ~13 run function topos:templo/huesos/pescador")
            _lineas.append("tag @e[tag=topos_pescador,tag=topos_nuevo] add topos_nm_huesos")
        fn(S2, f"{_f}/ola{_n}", ["# Corre en el núcleo del nivel"] + _lineas + [
            "team join topos_foco @e[tag=topos_nuevo,distance=..40]",
            "tag @e[tag=topos_nuevo,distance=..40] remove topos_nuevo"])
    fn(S2, f"{_f}/revisar", [
        "execute unless score #dia topos matches 14.. run return 0",
        f"execute if score #nv_{_nid} topos matches 1 run return 0",
        f"execute at {TEMPLO_ORIG} positioned ~{_nx} ~{_ny} ~{_nz} unless loaded ~ ~ ~ run return 0",
        f"execute if score #nvo_{_nid} topos matches 0 {_EN_N[8:]}if entity @a[distance=..12,gamemode=!spectator,gamemode=!creative] "
        f"run return run function topos:{_f}/iniciar",
        f"execute if score #nvo_{_nid} topos matches 1.. {_EN_N[8:]}run function topos:{_f}/avanzar",
    ])
    fn(S2, f"{_f}/iniciar", [
        "# Corre en el núcleo del nivel",
        f"scoreboard players set #nvo_{_nid} topos 1",
        f'title @a[distance=..40] subtitle {{text:"{_nom}",color:"dark_green"}}',
        'title @a[distance=..40] title {text:"Oleada 1",color:"red"}',
        "playsound minecraft:event.raid.horn hostile @a[distance=..60] ~ ~ ~ 1 0.9",
        f"function topos:{_f}/ola1",
    ])
    _final = "El Pescador Hueco" if _nid == "huesos" else "Oleada final"
    fn(S2, f"{_f}/avanzar", [
        "# Corre en el núcleo del nivel",
        f"execute unless entity @a[distance=..40,gamemode=!spectator] run return run function topos:{_f}/reiniciar",
        f"execute if entity @e[tag=topos_nm_{_nid}] run return 0",
        f"scoreboard players add #nvo_{_nid} topos 1",
        f"execute if score #nvo_{_nid} topos matches 4.. run return run function topos:{_f}/completar",
        f'execute if score #nvo_{_nid} topos matches 2 run title @a[distance=..40] title {{text:"Oleada 2",color:"red"}}',
        f'execute if score #nvo_{_nid} topos matches 3 run title @a[distance=..40] title {{text:"{_final}",color:"dark_red"}}',
        "playsound minecraft:event.raid.horn hostile @a[distance=..60] ~ ~ ~ 1 0.9",
        f"execute if score #nvo_{_nid} topos matches 2 run function topos:{_f}/ola2",
        f"execute if score #nvo_{_nid} topos matches 3 run function topos:{_f}/ola3",
    ])
    fn(S2, f"{_f}/reiniciar", [
        f"kill @e[tag=topos_nm_{_nid}]",
        f"scoreboard players set #nvo_{_nid} topos 0",
        "bossbar set topos:pescador visible false" if _nid == "huesos" else "# -",
        msg("@a", f"Se fueron todos del {_nom}: las oleadas empiezan de nuevo.", "red"),
    ])
    fn(S2, f"{_f}/completar", [
        f"execute if score #nv_{_nid} topos matches 1 run return 0",
        f"scoreboard players set #nv_{_nid} topos 1",
        f"scoreboard players set #nvo_{_nid} topos 0",
        f"kill @e[tag=topos_nm_{_nid}]",
        "bossbar set topos:pescador visible false" if _nid == "huesos" else "# -",
        f"function topos:{_f}/aplicar",
        _EN_N + "run particle minecraft:totem_of_undying ~ ~0.5 ~ 0.6 0.6 0.6 0.3 80",
        _EN_N + "run playsound minecraft:block.beacon.deactivate master @a[distance=..60] ~ ~ ~ 2 0.7",
        _EN_N + "run summon minecraft:experience_orb ~ ~1 ~ {Value:80}",
        f'title @a[distance=..200] title {{text:"{_nom} limpio",color:"green"}}',
        f'title @a[distance=..200] subtitle {{text:"Se abrió la bajada a {_SIG_NIVEL[_nid]}",color:"dark_aqua"}}',
        f'tellraw @a [{PREFIX},{{selector:"@p[gamemode=!spectator]",color:"aqua"}},'
        f'{{text:" rompió el núcleo del {_nom}. Bajen a {_SIG_NIVEL[_nid]}.",color:"green"}}]',
        "# La reaparición del grupo baja a la entrada del nivel siguiente",
        _EN_T + "positioned ~{} ~{} ~{} run spawnpoint @a[distance=..200] ~ ~ ~".format(*TP.REAPARICION[_nid]),
    ])
    fn(S2, f"{_f}/rearmar", [
        f"kill @e[tag=topos_nm_{_nid}]",
        f"scoreboard players set #nv_{_nid} topos 0",
        f"scoreboard players set #nvo_{_nid} topos 0",
        f"function topos:{_f}/aplicar",
    ])
    fn(S2, f"{_f}/aplicar", _cab + [
        f"# Núcleo y sello según #nv_{_nid}; si la zona no está cargada no hace nada y semana2/segundo reintenta",
        f"execute at {TEMPLO_ORIG} unless loaded ~{_nx} ~ ~{_nz} run return 0",
        f"execute at {TEMPLO_ORIG} unless loaded ~{_sx1} ~ ~{_sz1} run return 0",
        f"execute at {TEMPLO_ORIG} unless loaded ~{_sx2} ~ ~{_sz2} run return 0",
        f"execute if score #nv_{_nid} topos matches 1 at {TEMPLO_ORIG} run fill {_SELLO_N} minecraft:air replace minecraft:barrier",
        f"execute if score #nv_{_nid} topos matches 1 at {TEMPLO_ORIG} run setblock ~{_nx} ~{_ny} ~{_nz} minecraft:air",
        f"execute unless score #nv_{_nid} topos matches 1 at {TEMPLO_ORIG} run fill {_SELLO_N} minecraft:barrier replace minecraft:air",
        f"execute unless score #nv_{_nid} topos matches 1 at {TEMPLO_ORIG} run setblock ~{_nx} ~{_ny} ~{_nz} {_nbloque}",
        f"scoreboard players operation #nv_{_nid}_ap topos = #nv_{_nid} topos",
    ])
    fn(S2, f"admin/templo/nivel/{_nid}/limpiar", [
        f"execute at {TEMPLO_ORIG} positioned ~{_nx} ~{_ny} ~{_nz} run function topos:{_f}/completar",
        msg("@s", f"{_nom} limpio: núcleo roto y bajada abierta (si la zona no está cargada, se abre al cargarse).", "green"),
    ])
    fn(S2, f"admin/templo/nivel/{_nid}/rearmar", [
        f"function topos:{_f}/rearmar",
        msg("@s", f"{_nom} rearmado: núcleo puesto y bajada cerrada.", "green"),
    ])
    S2_DIA += [f"execute unless score #dia topos matches 14.. run function topos:{_f}/rearmar"]
    S2_SEGUNDO += [f"function topos:{_f}/revisar",
                   f"execute unless score #nv_{_nid}_ap topos = #nv_{_nid} topos run function topos:{_f}/aplicar"]
# Botín T1 del Atrio (cofres entre raíces, bajo el agua)
js(S2, f"data/topos/loot_table/templo/t1.json", {"type": "minecraft:chest", "pools": [
    {"rolls": {"type": "minecraft:uniform", "min": 4, "max": 6}, "entries": [
        it("minecraft:prismarine_shard", 20, 3, 8), it("minecraft:prismarine_crystals", 15, 2, 6),
        it("minecraft:iron_ingot", 15, 2, 6), it("minecraft:gold_ingot", 10, 1, 4), it("minecraft:cooked_salmon", 15, 2, 5),
        it("minecraft:experience_bottle", 10, 1, 4), it("minecraft:arrow", 10, 6, 16)]},
    {"rolls": 1, "entries": [VACIO(60), it("minecraft:nautilus_shell", 20),
                             {"type": "minecraft:item", "name": "minecraft:potion", "weight": 20,
                              "modifier": {"type": "minecraft:set_potion", "id": "minecraft:water_breathing"}}]},
]})
js(S2, "data/topos/loot_table/templo/t2.json", {"type": "minecraft:chest", "pools": [
    {"rolls": {"type": "minecraft:uniform", "min": 4, "max": 6}, "entries": [
        it("minecraft:iron_ingot", 18, 3, 8), it("minecraft:gold_ingot", 15, 2, 6),
        it("minecraft:experience_bottle", 14, 3, 8), it("minecraft:diamond", 5, 1, 2),
        it("minecraft:golden_carrot", 12, 3, 7), custom("perla_abisal", 10, "#3FB8AF", "Perla Abisal")]},
    {"rolls": 1, "entries": [VACIO(55), {"type": "minecraft:item", "name": "minecraft:potion", "weight": 45,
                                          "modifier": {"type": "minecraft:set_potion", "id": "minecraft:water_breathing"}}]},
]})
js(S2, "data/topos/loot_table/templo/t3.json", {"type": "minecraft:chest", "pools": [
    {"rolls": {"type": "minecraft:uniform", "min": 5, "max": 7}, "entries": [
        it("minecraft:gold_ingot", 15, 3, 8), it("minecraft:diamond", 10, 1, 3),
        it("minecraft:experience_bottle", 15, 5, 12), it("minecraft:golden_apple", 7, 1, 2),
        it("minecraft:ender_pearl", 8, 2, 5), custom("perla_abisal", 18, "#3FB8AF", "Perla Abisal")]},
    {"rolls": 1, "entries": [VACIO(45), {"type": "minecraft:item", "name": "minecraft:potion", "weight": 55,
                                          "modifier": {"type": "minecraft:set_potion", "id": "minecraft:strong_healing"}}]},
]})
js(S2, "data/topos/loot_table/templo/t4.json", {"type": "minecraft:chest", "pools": [
    {"rolls": {"type": "minecraft:uniform", "min": 5, "max": 8}, "entries": [
        it("minecraft:diamond", 13, 1, 4), it("minecraft:netherite_scrap", 4, 1, 1),
        it("minecraft:experience_bottle", 15, 8, 18), it("minecraft:enchanted_golden_apple", 2, 1, 1),
        it("minecraft:golden_apple", 8, 1, 3), custom("perla_abisal", 25, "#3FB8AF", "Perla Abisal")]},
    {"rolls": 1, "entries": [VACIO(35), {"type": "minecraft:item", "name": "minecraft:potion", "weight": 65,
                                          "modifier": {"type": "minecraft:set_potion", "id": "minecraft:long_strength"}}]},
]})


# Casino: rótulo "Marea" sobre la tragamonedas 1 desde el día 9 (el premio de Perlas vive en el core)
S2_DIA += ["kill @e[tag=topos_rotulo_marea]",
           "execute if score #dia topos matches 9.. run function topos:casino/rotulo_marea"]


# (aquí van las secciones de la semana 2; al final, _cerrar_semana2() escribe load/segundo/al_cambiar_dia)


# --- La Madre del Pantano (jefe del Templo, en la Cámara) --------------------------------------------------
# Bruja gigante (escala 3) con vestido de raíces y hojas (block displays que van montados en ella). Su vida es una
# reserva en scoreboard (144 por jugador en la Cámara, 1.440 para 10), como el Capataz: el cuerpo se cura a tope
# cada tick y la diferencia se resta de la reserva. Fase I (100-66 %): invoca brujas. Fase II (66-33 %): el
# estanque sube en zonas marcadas bajo los jugadores (agua que se pone y se quita). Fase III (<33 %): dos copias
# falsas, las tres brillan y cada 15 s la verdadera cambia de lugar con una copia.
ARENA_M = "@e[type=minecraft:marker,tag=topos_a_nivel_camara,limit=1]"
MADRE = "@e[type=minecraft:witch,tag=topos_madre,limit=1]"
_MCX, _MCY, _MCZ = TP.NIVELES_PROFUNDOS["camara"][:3]
tag_fn(S2, "minecraft", "tick", ["topos:semana2/tick"])
fn(S2, "semana2/tick", ["execute if score #madre topos matches 1 run function topos:templo/madre/tick"])
S2_LOAD += [
    "scoreboard players set #4 topos 4",
    "scoreboard players set #100 topos 100",
    "execute unless score #madre topos matches 0.. run scoreboard players set #madre topos 0",
    "execute unless score #madre_vencida topos matches 0.. run scoreboard players set #madre_vencida topos 0",
    "team add topos_madre",
    "team modify topos_madre friendlyFire false",
    'bossbar add topos:madre {text:"La Madre del Pantano",color:"dark_green"}',
    "bossbar set topos:madre style notched_10",
    "bossbar set topos:madre visible false",
]
_VESTIDO = (
    'Passengers:[{id:"minecraft:block_display",block_state:{Name:"minecraft:mangrove_roots"},Tags:["topos_madre_vestido"],'
    "transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-1.2f,-5.6f,-1.2f],scale:[2.4f,4.2f,2.4f]}},"
    '{id:"minecraft:block_display",block_state:{Name:"minecraft:mangrove_leaves"},Tags:["topos_madre_vestido"],'
    "transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-1.6f,-1.6f,-1.6f],scale:[3.2f,1.3f,3.2f]}},"
    '{id:"minecraft:block_display",block_state:{Name:"minecraft:vine"},Tags:["topos_madre_vestido"],'
    "transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-1.3f,-4.5f,-1.3f],scale:[2.6f,3f,2.6f]}}]"
)


def _bruja_madre(tags, vida, extra=""):
    return ('summon minecraft:witch ~ ~ ~ {CustomName:' + txt("La Madre del Pantano", "dark_green", bold=True)
            + ',CustomNameVisible:1b,PersistenceRequired:1b,CanPickUpLoot:0b,DeathLootTable:"minecraft:empty",'
            f"Tags:{tags},{extra}"
            f'attributes:[{{id:"minecraft:max_health",base:{vida}}},{{id:"minecraft:scale",base:3}},'
            '{id:"minecraft:knockback_resistance",base:1.0},{id:"minecraft:armor",base:12},'
            '{id:"minecraft:movement_speed",base:0.3},{id:"minecraft:follow_range",base:48},'
            f'{{id:"minecraft:step_height",base:1.5}}],Health:{vida}f,{_VESTIDO}}}')


fn(S2, "admin/jefe/madre", [
    "execute if score #madre topos matches 1 run return run " + msg("@s", "La Madre ya está en combate.", "red"),
    f"execute unless entity {ARENA_M} run return run " + msg("@s", "No encuentro la Cámara de la Madre (construye el Templo o acércate).", "red"),
    f"execute at {ARENA_M} run function topos:templo/madre/iniciar",
])
fn(S2, "admin/jefe/madre_cancelar", ["function topos:templo/madre/reiniciar", msg("@s", "Combate de la Madre cancelado.", "green")])
fn(S2, "templo/madre/revisar", [
    "execute unless score #dia topos matches 14.. run return 0",
    "execute if score #madre topos matches 1 run return 0",
    "execute if score #madre_vencida topos matches 1 run return 0",
    "execute unless score #nv_huesos topos matches 1 run return 0",
    f"execute at {ARENA_M} if entity @a[distance=..14,gamemode=!spectator,gamemode=!creative] run function topos:templo/madre/despertar",
])
fn(S2, "templo/madre/despertar", [
    f'tellraw @a [{PREFIX},{{selector:"@p[distance=..14,gamemode=!spectator,gamemode=!creative]",color:"aqua"}},'
    '{text:" se acercó al estanque y despertó a la Madre del Pantano.",color:"dark_green"}]',
    "function topos:templo/madre/iniciar",
])
fn(S2, "templo/madre/iniciar", [
    "# Corre en el ancla de la Cámara",
    "function topos:templo/madre/limpiar",
    "execute store result score #jug topos if entity @a[distance=..45,gamemode=!spectator]",
    "scoreboard players operation #madre_vida topos = #jug topos",
    "scoreboard players set #k topos 144",
    "scoreboard players operation #madre_vida topos *= #k topos",
    "execute if score #madre_vida topos matches ..431 run scoreboard players set #madre_vida topos 432",
    "scoreboard players operation #madre_vmax topos = #madre_vida topos",
    "function topos:templo/madre/invocar",
    "scoreboard players set #madre topos 1",
    "scoreboard players set #madre_fase topos 1",
    "scoreboard players set #madre_vacio topos 0",
    "scoreboard players set #madre_t topos 0",
    "scoreboard players set #cd_brujas topos 100",
    "scoreboard players set #cd_zona topos 40",
    "scoreboard players set #cd_cambio topos 300",
    "execute store result bossbar topos:madre max run scoreboard players get #madre_vmax topos",
    "execute store result bossbar topos:madre value run scoreboard players get #madre_vida topos",
    'bossbar set topos:madre name {text:"La Madre del Pantano · Fase I",color:"dark_green",bold:true}',
    "bossbar set topos:madre color green",
    "bossbar set topos:madre players @a[distance=..50]",
    "bossbar set topos:madre visible true",
    "title @a[distance=..50] times 10 70 20",
    'title @a[distance=..50] title {text:"La Madre del Pantano",color:"dark_green",bold:true}',
    'title @a[distance=..50] subtitle {text:"Nadie sale de mi agua",color:"gray",italic:true}',
    "playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..50] ~ ~ ~ 1 0.6",
    "playsound minecraft:entity.witch.celebrate hostile @a[distance=..50] ~ ~ ~ 1 0.5",
    "particle minecraft:sculk_soul ~ ~2 ~ 2 2 2 0.05 120 force",
])
fn(S2, "templo/madre/invocar", [
    _bruja_madre('["topos_jefe","topos_s2_jefe","topos_madre"]', 1024),
    "team join topos_madre @e[tag=topos_madre,team=!topos_madre]",
])
fn(S2, "templo/madre/copia", [
    "# Corre donde está la Madre: una copia brillante con poca vida (no resta de la reserva)",
    _bruja_madre('["topos_madre_copia","topos_madre_esbirro"]', 60, "Glowing:1b,"),
    "team join topos_madre @e[tag=topos_madre_copia,team=!topos_madre]",
    "particle minecraft:large_smoke ~ ~2 ~ 1 2 1 0.05 60 force",
])
fn(S2, "templo/madre/tick", [
    "scoreboard players set #cerca topos 0",
    f"execute at {ARENA_M} if entity @a[distance=..45,gamemode=!spectator] run scoreboard players set #cerca topos 1",
    "execute if score #cerca topos matches 0 run return run function topos:templo/madre/sin_jugadores",
    "scoreboard players set #madre_vacio topos 0",
    "# Si desapareció sin morir, vuelve al centro con la vida que tenía",
    f"execute unless entity {MADRE} at {ARENA_M} run function topos:templo/madre/invocar",
    f"execute as {MADRE} run function topos:templo/madre/vida",
    "execute if score #madre_vida topos matches ..0 run return run function topos:templo/madre/victoria",
    "scoreboard players add #madre_t topos 1",
    "scoreboard players operation #m topos = #madre_t topos",
    "scoreboard players operation #m topos %= #4 topos",
    "execute if score #m topos matches 0 run function topos:templo/madre/cada4",
    "execute as @e[type=minecraft:marker,tag=topos_madre_zona] at @s run function topos:templo/madre/zona_tick",
    "scoreboard players remove #cd_brujas topos 1",
    "scoreboard players remove #cd_zona topos 1",
    "scoreboard players remove #cd_cambio topos 1",
    f"execute if score #cd_brujas topos matches ..0 at {ARENA_M} run function topos:templo/madre/brujas",
    "execute if score #madre_fase topos matches 2.. if score #cd_zona topos matches ..0 run function topos:templo/madre/zonas",
    "execute if score #madre_fase topos matches 3 if score #cd_cambio topos matches ..0 run function topos:templo/madre/cambio",
])
fn(S2, "templo/madre/vida", [
    "execute store result score #hp topos run data get entity @s Health",
    "scoreboard players set #d topos 1024",
    "scoreboard players operation #d topos -= #hp topos",
    "scoreboard players operation #madre_vida topos -= #d topos",
    "execute if score #d topos matches 1.. run data modify entity @s Health set value 1024f",
])
fn(S2, "templo/madre/cada4", [
    "team join topos_madre @e[tag=topos_madre,team=!topos_madre]",
    "team join topos_madre @e[tag=topos_madre_esbirro,team=!topos_madre]",
    "# Vestidos que se quedaron sin bruja (una copia murió) desaparecen",
    "execute as @e[type=minecraft:block_display,tag=topos_madre_vestido] unless function topos:templo/madre/montado run kill @s",
    "execute store result bossbar topos:madre value run scoreboard players get #madre_vida topos",
    f"execute at {ARENA_M} run bossbar set topos:madre players @a[distance=..50]",
    f"execute as {MADRE} at @s unless entity @e[type=minecraft:marker,tag=topos_a_nivel_camara,distance=..34] run tp @s {ARENA_M}",
    "scoreboard players operation #pct topos = #madre_vida topos",
    "scoreboard players operation #pct topos *= #100 topos",
    "scoreboard players operation #pct topos /= #madre_vmax topos",
    "execute if score #madre_fase topos matches 1 if score #pct topos matches ..66 run return run function topos:templo/madre/fase2",
    "execute if score #madre_fase topos matches 2 if score #pct topos matches ..33 run return run function topos:templo/madre/fase3",
])
fn(S2, "templo/madre/montado", ["execute on vehicle run return 1", "return fail"])
fn(S2, "templo/madre/fase2", [
    "scoreboard players set #madre_fase topos 2",
    "scoreboard players set #cd_zona topos 20",
    'bossbar set topos:madre name {text:"La Madre del Pantano · Fase II",color:"dark_aqua",bold:true}',
    "bossbar set topos:madre color blue",
    f"execute at {ARENA_M} run title @a[distance=..50] title {{text:\"¡El estanque sube!\",color:\"dark_aqua\"}}",
    f"execute at {ARENA_M} run title @a[distance=..50] subtitle {{text:\"Salgan de las zonas que gotean\",color:\"gray\"}}",
    f"execute at {ARENA_M} run playsound minecraft:ambient.underwater.enter hostile @a[distance=..50] ~ ~ ~ 2 0.6",
])
fn(S2, "templo/madre/fase3", [
    "scoreboard players set #madre_fase topos 3",
    "scoreboard players set #cd_cambio topos 300",
    'bossbar set topos:madre name {text:"La Madre del Pantano · Fase III",color:"dark_purple",bold:true}',
    "bossbar set topos:madre color purple",
    f"data merge entity {MADRE} {{Glowing:1b}}",
    f"execute at {MADRE} run function topos:templo/madre/copia",
    f"execute at {MADRE} run function topos:templo/madre/copia",
    f"execute at {ARENA_M} run title @a[distance=..50] title {{text:\"¿Cuál es la verdadera?\",color:\"dark_purple\"}}",
    f"execute at {ARENA_M} run playsound minecraft:entity.illusioner.mirror_move hostile @a[distance=..50] ~ ~ ~ 2 0.7",
])
fn(S2, "templo/madre/brujas", [
    "# Corre en el ancla de la Cámara. Tope: 6 brujas a la vez",
    "execute if score #madre_fase topos matches 1 run scoreboard players set #cd_brujas topos 400",
    "execute if score #madre_fase topos matches 2 run scoreboard players set #cd_brujas topos 360",
    "execute if score #madre_fase topos matches 3 run scoreboard players set #cd_brujas topos 320",
    "execute store result score #n topos if entity @e[type=minecraft:witch,tag=topos_madre_esbirro,tag=!topos_madre_copia]",
    "execute if score #n topos matches 6.. run return 0",
    'execute positioned ~10 ~ ~-6 run summon minecraft:witch ~ ~ ~ {PersistenceRequired:1b,Tags:["topos_madre_esbirro","topos_visto"]}',
    'execute positioned ~-10 ~ ~-6 run summon minecraft:witch ~ ~ ~ {PersistenceRequired:1b,Tags:["topos_madre_esbirro","topos_visto"]}',
    'execute if score #jug topos matches 5.. positioned ~ ~ ~8 run summon minecraft:witch ~ ~ ~ {PersistenceRequired:1b,Tags:["topos_madre_esbirro","topos_visto"]}',
    "team join topos_madre @e[tag=topos_madre_esbirro,team=!topos_madre]",
    "particle minecraft:witch ~ ~1 ~ 8 1 8 0 80 force",
    "playsound minecraft:entity.witch.celebrate hostile @a[distance=..50] ~ ~ ~ 1 0.8",
])
fn(S2, "templo/madre/zonas", [
    "# Marca hasta 2 zonas bajo jugadores fuera del estanque central (a 13 o más de su centro)",
    "execute if score #madre_fase topos matches 2 run scoreboard players set #cd_zona topos 140",
    "execute if score #madre_fase topos matches 3 run scoreboard players set #cd_zona topos 100",
    f"execute at {TEMPLO_ORIG} positioned ~{_MCX} ~{_MCY} ~{_MCZ} as @a[distance=13..40,gamemode=!spectator,gamemode=!creative,sort=random,limit=2] "
    "at @s align xyz positioned ~0.5 ~ ~0.5 unless entity @e[type=minecraft:marker,tag=topos_madre_zona,distance=..5] "
    "unless block ~ ~-1 ~ minecraft:water "
    'run summon minecraft:marker ~ ~ ~ {Tags:["topos_madre_zona"]}',
])
fn(S2, "templo/madre/zona_tick", [
    "# Como el marcador de la zona: 3 s de aviso, después agua 7 s, y se vacía",
    "scoreboard players add @s topos 1",
    "execute if score @s topos matches ..59 run particle minecraft:falling_water ~ ~3 ~ 1.6 0.3 1.6 0 12",
    "execute if score @s topos matches ..59 run particle minecraft:splash ~ ~0.2 ~ 1.8 0 1.8 0 10",
    "execute if score @s topos matches 60 run function topos:templo/madre/zona_inundar",
    "execute if score @s topos matches 200.. run function topos:templo/madre/zona_vaciar",
])
fn(S2, "templo/madre/zona_inundar", [
    "fill ~-2 ~ ~-2 ~2 ~ ~2 minecraft:water replace minecraft:air",
    "playsound minecraft:entity.generic.splash hostile @a[distance=..20] ~ ~ ~ 2 0.6",
    "particle minecraft:bubble_column_up ~ ~0.5 ~ 2 0.5 2 0.1 80 force",
    "execute as @a[distance=..3,gamemode=!spectator,gamemode=!creative] run damage @s 8 minecraft:drown",
    "effect give @a[distance=..3,gamemode=!spectator,gamemode=!creative] minecraft:slowness 4 2",
])
fn(S2, "templo/madre/zona_vaciar", [
    "# Como el marcador de la zona",
    "fill ~-3 ~ ~-3 ~3 ~ ~3 minecraft:air replace minecraft:water",
    "kill @s",
])
fn(S2, "templo/madre/cambio", [
    "# La verdadera cambia de lugar con una copia; si faltan copias, aparecen de nuevo",
    "scoreboard players set #cd_cambio topos 300",
    "execute store result score #nc topos if entity @e[type=minecraft:witch,tag=topos_madre_copia]",
    f"execute if score #nc topos matches ..1 at {MADRE} run function topos:templo/madre/copia",
    f"execute if score #nc topos matches ..0 at {MADRE} run function topos:templo/madre/copia",
    "tag @e[type=minecraft:witch,tag=topos_madre_copia,sort=random,limit=1] add topos_mc_sel",
    f'execute at {MADRE} run summon minecraft:marker ~ ~ ~ {{Tags:["topos_mc_tmp"]}}',
    f"execute as {MADRE} at @e[type=minecraft:witch,tag=topos_mc_sel,limit=1] run tp @s ~ ~ ~",
    "execute as @e[type=minecraft:witch,tag=topos_mc_sel] at @e[type=minecraft:marker,tag=topos_mc_tmp,limit=1] run tp @s ~ ~ ~",
    "execute as @e[type=minecraft:witch,tag=topos_madre_copia] at @s run particle minecraft:large_smoke ~ ~2 ~ 1 2 1 0.05 40 force",
    f"execute at {MADRE} run particle minecraft:large_smoke ~ ~2 ~ 1 2 1 0.05 40 force",
    "tag @e[tag=topos_mc_sel] remove topos_mc_sel",
    "kill @e[type=minecraft:marker,tag=topos_mc_tmp]",
    f"execute at {ARENA_M} run playsound minecraft:entity.illusioner.mirror_move hostile @a[distance=..50] ~ ~ ~ 2 0.9",
])
fn(S2, "templo/madre/limpiar", [
    "execute as @e[type=minecraft:marker,tag=topos_madre_zona] at @s run function topos:templo/madre/zona_vaciar",
    "kill @e[tag=topos_madre]",
    "kill @e[tag=topos_madre_esbirro]",
    "kill @e[type=minecraft:block_display,tag=topos_madre_vestido]",
    "kill @e[type=minecraft:marker,tag=topos_mc_tmp]",
])
fn(S2, "templo/madre/sin_jugadores", [
    "scoreboard players add #madre_vacio topos 1",
    "execute if score #madre_vacio topos matches 600.. run function topos:templo/madre/reiniciar",
])
fn(S2, "templo/madre/reiniciar", [
    "scoreboard players set #madre topos 0",
    "bossbar set topos:madre visible false",
    "function topos:templo/madre/zona_vaciar_todas",
    "kill @e[tag=topos_madre]",
    "kill @e[tag=topos_madre_esbirro]",
    "kill @e[type=minecraft:block_display,tag=topos_madre_vestido]",
    msg("@a", "La Madre del Pantano se hundió en su estanque. Respiren, curen y vuelvan cuando estén listos.", "red"),
])
fn(S2, "templo/madre/zona_vaciar_todas", [
    "execute as @e[type=minecraft:marker,tag=topos_madre_zona] at @s run function topos:templo/madre/zona_vaciar",
])
fn(S2, "templo/madre/victoria", [
    "scoreboard players set #madre topos 0",
    "scoreboard players set #madre_vencida topos 1",
    "bossbar set topos:madre visible false",
    f"execute at {MADRE} run particle minecraft:explosion_emitter ~ ~2 ~ 1 1 1 0 3 force",
    "function topos:templo/madre/limpiar",
    "title @a times 10 100 30",
    'title @a title {text:"¡La Madre del Pantano cayó!",color:"dark_aqua",bold:true}',
    'title @a subtitle {text:"Segundo fragmento de la Llave de Topos",color:"gray"}',
    "execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
    f"execute at {ARENA_M} as @a[distance=..50,gamemode=!spectator] run function topos:templo/madre/recompensa",
    f"execute at {ARENA_M} run " + summon_item("fragmento_marea", 1, "~ ~1 ~", "Invulnerable:1b,Glowing:1b,PickupDelay:40"),
    f"execute at {ARENA_M} run particle minecraft:totem_of_undying ~ ~1 ~ 1 1 1 0.5 200 force",
    msg("@a", "Del fondo del Templo sube calor. Alguien está forjando en la Grieta... El Forjador de Ceniza ya viene.", "gold"),
])
fn(S2, "templo/madre/recompensa", [
    give("nucleo_mar", 3),
    give("perla_abisal", 10),
    "xp add @s 20 levels",
    msg("@s", "Recibiste 3 Núcleos de Mar, 10 Perlas Abisales y 20 niveles.", "green"),
])
S2_SEGUNDO += ["function topos:templo/madre/revisar"]
S2_DIA += [
    "execute unless score #dia topos matches 14.. if score #madre topos matches 1 run function topos:templo/madre/reiniciar",
    "execute unless score #dia topos matches 14.. run scoreboard players set #madre_vencida topos 0",
]


def _cerrar_semana2():
    fn(S2, "semana2/load", S2_LOAD)
    fn(S2, "semana2/segundo", S2_SEGUNDO or ["# (vacío)"])
    fn(S2, "semana2/al_cambiar_dia", S2_DIA)


_cerrar_semana2()


# ---------------------------------------------------------------------------
def build(out):
    os.makedirs(out, exist_ok=True)
    for pack, files in PACKS.items():
        root = os.path.join(out, pack)
        if os.path.exists(root):
            shutil.rmtree(root)
        zpath = os.path.join(out, pack + ".zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for path, content in sorted(files.items()):
                full = os.path.join(root, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content)
                z.writestr(path, content)
        print(f"{pack}: {len(files)} archivos -> {zpath}")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "salida")
