#!/usr/bin/env python3
"""Genera los datapacks de TOPOS (Topolandia) para Minecraft Java 26.3 (formato 121).

Uso: python3 generar_datapacks.py <carpeta_salida>
Crea <salida>/topos_core.zip y <salida>/topos_semana1.zip (y las carpetas sin comprimir).

Todo el contenido vive en el namespace `topos`. El core nunca llama directamente a
funciones de las semanas: usa los tags #topos:segundo y #topos:diagnostico, que cada
pack semanal amplía. Así, desactivar una semana no rompe el core.
"""
import json
import os
import shutil
import sys
import zipfile

FORMATO = 121
VERSION = "0.1.0"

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


item("esquirla", "minecraft:prismarine_crystals", {
    "minecraft:item_name": txt("Esquirla de Rayo", "aqua"),
    "minecraft:lore": lore(("Cae cuando un rayo golpea un pararrayos.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"esquirla"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"uncommon"',
})
item("nucleo", "minecraft:echo_shard", {
    "minecraft:item_name": txt("Núcleo de Cobre Cargado", "gold"),
    "minecraft:lore": lore(("Cobre oxidado y un rayo atrapado.", "gray"),
                           ("El Calderero lo cambia por armadura.", "gray"),
                           ("Material de TOPOS", "dark_aqua")),
    "minecraft:custom_data": '{topos:"nucleo"}',
    "minecraft:enchantment_glint_override": "true",
    "minecraft:rarity": '"rare"',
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
        "bonus": "Set completo: Prisa I y +2 corazones",
        "extra": "Cada pieza: inmune a los rayos",
        "encant": '{"topos:pararrayos":1}',
        "precio": [3, 6, 5, 3],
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
        "minecraft:lore": lore((s["bonus"], "gray"), (s["extra"], "gray"), ("Armadura de TOPOS", "dark_aqua")),
        "minecraft:custom_data": f'{{topos_set:"{set_id}",topos_pieza:"{pieza}"}}',
        "minecraft:attribute_modifiers": "[" + ",".join(mods) + "]",
        "minecraft:max_damage": str(s["durabilidad"][idx]),
        "minecraft:trim": s["trim"],
        "minecraft:repairable": f'{{items:"{s["repara"]}"}}',
        "minecraft:enchantments": s["encant"],
        "minecraft:rarity": '"epic"',
    }
    return f"minecraft:netherite_{base}", comps


for set_id in SETS:
    for i, p in enumerate(PIEZAS):
        item(f"{set_id}_{p[0]}", *armor_item(set_id, i))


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
    """Precio de aldeano que exige el custom_data exacto."""
    base, comps = ITEMS[key]
    return f'{{id:"{base}",count:{n},components:{{"minecraft:custom_data":{comps["minecraft:custom_data"]}}}}}'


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
tag_fn(C, "minecraft", "load", ["topos:load"])
tag_fn(C, "topos", "segundo", [])
tag_fn(C, "topos", "diagnostico", [])

fn(C, "load", [
    "scoreboard objectives add topos dummy",
    "scoreboard objectives add topos_t dummy",
    "scoreboard players set #2 topos 2",
    "scoreboard players set #4 topos 4",
    "scoreboard players set #64 topos 64",
    "scoreboard players set #160 topos 160",
    "scoreboard players set #240 topos 240",
    "scoreboard players set #400 topos 400",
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
])

js(C, "data/topos/enchantment/pararrayos.json", {
    "description": {"text": "Pararrayos"},
    "supported_items": "#minecraft:enchantable/armor",
    "weight": 1, "max_level": 1,
    "min_cost": {"base": 100, "per_level_above_first": 0},
    "max_cost": {"base": 100, "per_level_above_first": 0},
    "anvil_cost": 8,
    "slots": ["armor"],
    "effects": {"minecraft:damage_immunity": [{
        "effect": {},
        "requirements": {"type": "minecraft:damage_source_properties",
                         "predicate": {"tags": [{"id": "minecraft:is_lightning", "expected": True}]}}}]},
})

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
    msg("@a", "Busquen al Cartógrafo en el spawn. Clic derecho para hablar."),
])
fn(C, "admin/semana1", [
    "scoreboard players set #semana topos 1",
    "difficulty normal",
    "gamerule minecraft:keep_inventory true",
    msg("@s", "Semana 1 aplicada: Normal y keep_inventory activado.", "green"),
])
fn(C, "admin/semana2", [
    "# Requiere subir topos_semana2.zip antes.",
    "scoreboard players set #semana topos 2",
    "scoreboard players set #acto topos 2",
    "difficulty hard",
    "gamerule minecraft:keep_inventory false",
    'datapack enable "file/topos_semana2.zip"',
    msg("@s", "Semana 2 aplicada: Hard y sin keep_inventory.", "green"),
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
    'title @a actionbar {text:"⚡ Se acerca una tormenta... ¡a los pararrayos! ⚡",color:"aqua"}',
    "execute as @a at @s run playsound minecraft:entity.lightning_bolt.thunder weather @s ~ ~ ~ 0.6 1",
    msg("@s", "Tormenta de 10 minutos iniciada.", "green"),
])
fn(C, "admin/objetivo/campamento", [
    "scoreboard players set #campamento topos 1",
    msg("@a", "¡El Campamento está listo! El Calderero llegó al valle.", "gold"),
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
fn(C, "admin/dar/set_cobre", [give(f"cobre_{p[0]}") for p in PIEZAS])
fn(C, "admin/dar/kit_prueba", [give("esquirla", 8), give("nucleo", 17), "give @s minecraft:oxidized_copper 32",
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
    ("Iniciar campaña (día 1)", "topos:admin/iniciar_campana"),
    ("Poner ancla", "topos:admin/ancla/"), ("Mostrar anclas", "topos:admin/ancla/mostrar"),
    ("Abrir puerta", "topos:admin/abrir/"), ("Poner NPC", "topos:admin/npc/"),
    ("Campamento listo", "topos:admin/objetivo/campamento"), ("Tormenta", "topos:admin/tormenta"),
    ("Iniciar jefe", "topos:admin/jefe/"), ("Dar objetos", "topos:admin/dar/"),
    ("Cambiar semana", "topos:admin/semana"),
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
    'summon minecraft:interaction ~ ~ ~ {width:1.0f,height:2.2f,response:1b,Tags:["topos_npc","topos_cartografo"]}',
    "team join topos_npc @e[tag=topos_cartografo,distance=..1]",
])
js(C, "data/topos/advancement/npc/cartografo.json", {
    "criteria": {"hablar": {"trigger": "minecraft:player_interacted_with_entity",
                            "conditions": {"entity": {"nbt": "{Tags:[\"topos_cartografo\"]}"}}}},
    "rewards": {"function": "topos:npc/cartografo/hablar"},
})
fn(C, "npc/cartografo/hablar", [
    "advancement revoke @s only topos:npc/cartografo",
    "execute if score #capataz_vencido topos matches 1 run return run dialog show @s topos:cartografo/acto1_fin",
    "execute if score #minas topos matches 1 run return run dialog show @s topos:cartografo/acto1_minas",
    "execute if score #acto topos matches 1.. run function topos:npc/cartografo/progreso",
    "execute if score #acto topos matches 1.. run return run dialog show @s topos:cartografo/acto1",
    "dialog show @s topos:cartografo/antes",
])
fn(C, "npc/cartografo/progreso", [
    f'tellraw @s [{{text:"El Cartógrafo: ",color:"gold"}},{{text:"Campamento ",color:"gray"}},'
    f'{{score:{{name:"#campamento",objective:"topos"}}}},{{text:"/1 · Hierro ",color:"gray"}},'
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
    "Todavía no es tiempo, viajero.",
    "El valle despierta el lunes 14 de diciembre. Prepárate.",
])
dialog("acto1", "El Cartógrafo · Acto I", [
    "Bienvenidos a Topolandia. Bajo este valle hay una red de túneles antiguos, y en lo más hondo se abrió la Grieta.",
    "Cada noche la corrupción sube un poco más. Solo la Llave de Topos puede sellarla, y está rota en tres fragmentos.",
    "El primero lo guarda el Capataz Hueco, en el fondo de las Minas Olvidadas.",
    "Antes de bajar necesitan tres cosas: levantar el Campamento, juntar 64 lingotes de hierro para reparar el ascensor de la mina y encontrar las tres placas que abren la entrada sellada.",
])
dialog("acto1_minas", "El Cartógrafo · Las Minas", [
    "La entrada está abierta. Bajen juntos.",
    "En la sala del depósito los mineros corruptos atacan en oleadas. Más abajo espera el Capataz Hueco.",
    "Cuidado con el techo: las vigas están podridas y la grava cae sin aviso.",
])
dialog("acto1_fin", "El Cartógrafo · Fragmento de Piedra", [
    "Lo lograron. El Fragmento de Piedra es nuestro.",
    "Pero la corrupción ya llegó al pantano. Pronto vendrá alguien del sur que conoce el camino al Templo Ahogado.",
], "Hasta pronto")

fn(C, "npc/calderero/aparecer", [
    "kill @e[tag=topos_calderero,distance=..3]",
    f'summon minecraft:villager ~ ~ ~ {{{NPC_BASE},CustomName:{txt("El Calderero", "#E0884A", bold=True)},'
    'Tags:["topos_npc","topos_calderero"],'
    'VillagerData:{type:"minecraft:plains",profession:"minecraft:armorer",level:5},'
    "Offers:{Recipes:[" + ",".join([
        trade('{id:"minecraft:oxidized_copper",count:4}', stack_snbt("nucleo"), cost("esquirla", 1)),
        trade('{id:"minecraft:waxed_oxidized_copper",count:4}', stack_snbt("nucleo"), cost("esquirla", 1)),
    ] + [
        trade(cost("nucleo", SETS["cobre"]["precio"][i]), stack_snbt(f"cobre_{p[0]}"),
              f'{{id:"minecraft:netherite_{p[1]}",count:1}}')
        for i, p in enumerate(PIEZAS)
    ]) + "]}}",
    "team join topos_npc @e[tag=topos_calderero,distance=..1]",
    "particle minecraft:wax_off ~ ~1 ~ 0.5 1 0.5 0 30",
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
    ("s1_campamento", "raiz", "minecraft:campfire", "El Campamento", "Levanten la base común del grupo.", "#campamento topos matches 1", "task"),
    ("s1_hierro", "s1_campamento", "minecraft:iron_ingot", "Ascensor reparado", "Entreguen 64 lingotes de hierro en el ascensor de la mina.", "#hierro topos matches 64..", "task"),
    ("s1_placas", "s1_campamento", "minecraft:heavy_weighted_pressure_plate", "Las tres placas", "Encuentren las tres placas y llévenlas a la entrada sellada.", "#placas topos matches 3..", "task"),
    ("s1_minas", "s1_placas", "minecraft:iron_pickaxe", "Las Minas Olvidadas", "Abran la entrada de las Minas.", "#minas topos matches 1", "goal"),
    ("s1_deposito", "s1_minas", "minecraft:chest", "La sala del depósito", "Sobrevivan a las tres oleadas de mineros corruptos.", "#oleada topos matches 4", "task"),
    ("s1_capataz", "s1_deposito", "minecraft:netherite_pickaxe", "El Capataz Hueco", "Derroten al Capataz y recuperen el Fragmento de Piedra.", "#capataz_vencido topos matches 1", "challenge"),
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
tag_fn(S, "minecraft", "load", ["topos:semana1/load"])
tag_fn(S, "minecraft", "tick", ["topos:semana1/tick"])
tag_fn(S, "topos", "segundo", ["topos:semana1/segundo"])
tag_fn(S, "topos", "diagnostico", ["topos:semana1/diagnostico"])
js(S, "data/topos/tags/block/pararrayos.json", {"values": [
    {"id": f"minecraft:{p}lightning_rod", "required": False} for p in (
        "", "exposed_", "weathered_", "oxidized_", "waxed_", "waxed_exposed_", "waxed_weathered_", "waxed_oxidized_")]})

fn(S, "semana1/load", [
    "scoreboard objectives add topos dummy",
    "scoreboard objectives add topos_t dummy",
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
    "execute as @e[type=minecraft:zombie,tag=!topos_visto] at @s run function topos:semana1/minero/revisar",
    "execute as @e[type=minecraft:marker,tag=topos_trampa] at @s run function topos:semana1/trampa/revisar",
    "execute if score #placas topos matches ..2 at @e[type=minecraft:marker,tag=topos_a_puerta_minas,limit=1] "
    "as @a[distance=..4,gamemode=!spectator] run function topos:semana1/placas/entregar",
    "execute if score #hierro topos matches ..63 at @e[type=minecraft:marker,tag=topos_a_ascensor,limit=1] "
    "as @a[distance=..1.5,gamemode=!spectator] run function topos:semana1/hierro/depositar",
    "execute if score #oleada topos matches 0 if score #minas topos matches 1 at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] "
    "if entity @a[distance=..8,gamemode=!spectator,gamemode=!creative] run function topos:semana1/oleada/iniciar",
    "execute if score #oleada topos matches 1..3 run function topos:semana1/oleada/revisar",
    "# Limpieza: un Capataz o sus esbirros fuera de combate (p. ej. tras reiniciar) desaparecen",
    "execute if score #capataz topos matches 0 run kill @e[tag=topos_capataz]",
    "execute if score #capataz topos matches 0 run kill @e[tag=topos_cap_esbirro]",
])

# --- Esquirlas de Rayo ---------------------------------------------------------
ITEM_SEGURO = "Invulnerable:1b,PickupDelay:10"
fn(S, "semana1/rayo", [
    "tag @s add topos_rayo",
    "execute unless block ~ ~-1 ~ #topos:pararrayos unless block ~ ~ ~ #topos:pararrayos run return 0",
    "execute store result score #r topos run random value 2..3",
    summon_item("esquirla", 1, "~ ~0.5 ~", ITEM_SEGURO),
    summon_item("esquirla", 1, "~ ~0.5 ~", ITEM_SEGURO),
    "execute if score #r topos matches 3 run " + summon_item("esquirla", 1, "~ ~0.5 ~", ITEM_SEGURO),
    "particle minecraft:electric_spark ~ ~0.5 ~ 0.3 0.3 0.3 0.3 40 force",
])

# --- Mineros corruptos ----------------------------------------------------------
fn(S, "semana1/minero/revisar", [
    "tag @s add topos_visto",
    "execute if data entity @s CustomName run return 0",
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
grava = 'summon minecraft:falling_block {pos} {{BlockState:{{Name:"minecraft:gravel"}},Time:1,DropItem:1b,HurtEntities:1b,FallHurtAmount:2.0f,FallHurtMax:8}}'
fn(S, "semana1/trampa/disparar", [
    "tag @s add topos_disparada",
    "scoreboard players set @s topos_t 120",
    "playsound minecraft:block.gravel.break hostile @a ~ ~ ~ 2 0.5",
    "playsound minecraft:entity.zombie.break_wooden_door hostile @a ~ ~ ~ 1 0.6",
    "particle minecraft:falling_dust{block_state:{Name:\"minecraft:gravel\"}} ~ ~4 ~ 1 0.2 1 0 40",
    'title @a[distance=..6] actionbar {text:"¡El techo se derrumba!",color:"red"}',
] + [grava.format(pos=f"~{dx} ~4 ~{dz}") for dx in (-1, "", 1) for dz in (-1, "", 1)])
fn(S, "semana1/trampa/recargar", [
    "scoreboard players remove @s topos_t 1",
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
        f'tellraw @a [{PREFIX},{{selector:"@s",color:"aqua"}},{{text:" colocó una placa en la entrada sellada (",color:"yellow"}},'
        f'{{score:{{name:"#placas",objective:"topos"}},color:"yellow"}},{{text:"/3).",color:"yellow"}}]',
        "playsound minecraft:block.end_portal_frame.fill master @a ~ ~ ~ 1 0.8",
        "execute if score #placas topos matches 3.. run function topos:semana1/placas/abrir_minas",
    ])
fn(S, "semana1/placas/entregar", pl)
fn(S, "semana1/placas/abrir_minas", [
    "scoreboard players set #minas topos 1",
    "execute at @e[type=minecraft:marker,tag=topos_a_puerta_minas,limit=1] run function topos:abrir",
    'title @a title {text:"Las Minas Olvidadas",color:"gold"}',
    'title @a subtitle {text:"La entrada sellada se abrió",color:"gray"}',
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
    "execute at @e[type=minecraft:marker,tag=topos_a_ascensor,limit=1] run function topos:abrir",
    msg("@a", "¡El ascensor de la mina está reparado!", "gold"),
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
    msg("@a", "Nadie quedó en la sala del depósito. Las oleadas se reiniciaron.", "red"),
])
fn(S, "semana1/oleada/completar", [
    "execute at @e[type=minecraft:marker,tag=topos_a_deposito,limit=1] run function topos:abrir",
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] run " + summon_item("esquirla", 3, "~ ~1 ~", "Invulnerable:1b"),
    "execute at @e[type=minecraft:marker,tag=topos_a_oleada,limit=1] run summon minecraft:item ~ ~1 ~ {Item:{id:\"minecraft:iron_block\",count:4},Invulnerable:1b}",
    'title @a[distance=..60] title {text:"Depósito despejado",color:"gold"}',
    msg("@a", "La sala del depósito está despejada. El camino al Capataz quedó abierto.", "gold"),
])
fn(S, "admin/oleadas_reiniciar", [
    "kill @e[tag=topos_oleada_mob]",
    "scoreboard players set #oleada topos 0",
    msg("@s", "Oleadas reiniciadas.", "green"),
])

# --- El Capataz Hueco ----------------------------------------------------------------
ARENA = "@e[type=minecraft:marker,tag=topos_a_arena_capataz,limit=1]"
JEFE = "@e[type=minecraft:zombie,tag=topos_capataz,limit=1]"
fn(S, "admin/jefe/capataz", [
    "execute if score #capataz topos matches 1 run return run " + msg("@s", "El Capataz ya está en combate.", "red"),
    f"execute unless entity {ARENA} run return run " + msg("@s", "Falta el ancla arena_capataz (o está lejos).", "red"),
    f"execute at {ARENA} run function topos:semana1/capataz/iniciar",
])
fn(S, "admin/jefe/capataz_cancelar", [
    "function topos:semana1/capataz/reiniciar",
    msg("@s", "Combate del Capataz cancelado.", "green"),
])
fn(S, "semana1/capataz/iniciar", [
    "kill @e[tag=topos_capataz]",
    "execute store result score #jug topos if entity @a[distance=..25,gamemode=!spectator]",
    "scoreboard players operation #vida topos = #jug topos",
    "scoreboard players operation #vida topos *= #64 topos",
    "execute if score #vida topos matches ..255 run scoreboard players set #vida topos 256",
    "execute if score #vida topos matches 1025.. run scoreboard players set #vida topos 1024",
    "execute store result storage topos:tmp vida int 1 run scoreboard players get #vida topos",
    "function topos:semana1/capataz/invocar with storage topos:tmp",
    "scoreboard players set #capataz topos 1",
    "scoreboard players set #cap_t topos 0",
    "scoreboard players set #cap_fase topos 1",
    "scoreboard players set #cap_vacio topos 0",
    "bossbar set topos:capataz value 1024",
    "bossbar set topos:capataz players @a[distance=..40]",
    "bossbar set topos:capataz visible true",
    'title @a[distance=..40] times 10 60 20',
    'title @a[distance=..40] title {text:"El Capataz Hueco",color:"gold",bold:true}',
    'title @a[distance=..40] subtitle {text:"Nadie sale de mi mina",color:"gray",italic:true}',
    "playsound minecraft:entity.wither.spawn hostile @a[distance=..40] ~ ~ ~ 0.7 0.7",
    "particle minecraft:large_smoke ~ ~1 ~ 1 2 1 0.05 150 force",
])
fn(S, "semana1/capataz/invocar", [
    '$summon minecraft:zombie ~ ~ ~ {CustomName:' + txt("El Capataz Hueco", "gold", bold=True)
    + ',CustomNameVisible:1b,PersistenceRequired:1b,CanPickUpLoot:0b,IsBaby:0b,'
    'Tags:["topos_visto","topos_jefe","topos_capataz"],'
    'equipment:{mainhand:{id:"minecraft:netherite_pickaxe",count:1},'
    'head:{id:"minecraft:golden_helmet",count:1,components:{"minecraft:unbreakable":{}}}},'
    "drop_chances:{mainhand:0.0f,head:0.0f},"
    "attributes:[{id:\"minecraft:max_health\",base:$(vida)},{id:\"minecraft:scale\",base:1.8},"
    "{id:\"minecraft:knockback_resistance\",base:1.0},{id:\"minecraft:attack_damage\",base:10},"
    "{id:\"minecraft:armor\",base:8},{id:\"minecraft:movement_speed\",base:0.25},"
    "{id:\"minecraft:follow_range\",base:48},{id:\"minecraft:spawn_reinforcements\",base:0}],"
    "Health:$(vida)f}",
    "$bossbar set topos:capataz max $(vida)",
])
fn(S, "semana1/capataz/tick", [
    "scoreboard players add #cap_t topos 1",
    "scoreboard players set #cerca topos 0",
    f"execute at {ARENA} if entity @a[distance=..30,gamemode=!spectator] run scoreboard players set #cerca topos 1",
    "execute if score #cerca topos matches 0 run return run function topos:semana1/capataz/sin_jugadores",
    "scoreboard players set #cap_vacio topos 0",
    f"execute unless entity {JEFE} run return run function topos:semana1/capataz/victoria",
    "scoreboard players operation #m topos = #cap_t topos",
    "scoreboard players operation #m topos %= #4 topos",
    "execute if score #m topos matches 0 run function topos:semana1/capataz/cada4",
    f"execute as {JEFE} at @s run function topos:semana1/capataz/habilidades",
    "execute as @e[type=minecraft:marker,tag=topos_derrumbe] at @s run function topos:semana1/capataz/derrumbe_tick",
])
fn(S, "semana1/capataz/cada4", [
    f"execute store result bossbar topos:capataz value run data get entity {JEFE} Health",
    f"execute at {ARENA} run bossbar set topos:capataz players @a[distance=..40]",
    f"execute as {JEFE} at @s unless entity @e[type=minecraft:marker,tag=topos_a_arena_capataz,distance=..22] run tp @s {ARENA}",
    "execute unless score #cap_fase topos matches 1 run return 0",
    f"execute store result score #hp topos run data get entity {JEFE} Health",
    "scoreboard players operation #hp topos *= #2 topos",
    "execute if score #hp topos <= #vida topos run function topos:semana1/capataz/fase2",
])
fn(S, "semana1/capataz/fase2", [
    "scoreboard players set #cap_fase topos 2",
    f"attribute {JEFE} minecraft:movement_speed base set 0.3",
    f"attribute {JEFE} minecraft:attack_damage base set 13",
    f"attribute {JEFE} minecraft:scale base set 2.1",
    "bossbar set topos:capataz color red",
    f'execute at {ARENA} run title @a[distance=..40] title {{text:"",color:"red"}}',
    f'execute at {ARENA} run title @a[distance=..40] subtitle {{text:"¡El techo de la mina cede!",color:"red"}}',
    f"execute at {JEFE} run particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1 force",
    f"execute at {JEFE} run playsound minecraft:entity.ravager.roar hostile @a[distance=..40] ~ ~ ~ 1 0.6",
])
fn(S, "semana1/capataz/habilidades", [
    "# Golpe de pico en área: se queda quieto 1,5 s (aviso) y golpea a 5 bloques. Cada 8 s.",
    "scoreboard players operation #m topos = #cap_t topos",
    "scoreboard players operation #m topos %= #160 topos",
    "execute if score #m topos matches 100 run function topos:semana1/capataz/aviso_golpe",
    "execute if score #m topos matches 100..129 run particle minecraft:dust{color:[1.0,0.45,0.0],scale:1.5} ~ ~0.2 ~ 2.5 0 2.5 0 14 force",
    "execute if score #m topos matches 130 run function topos:semana1/capataz/golpe",
    "# Invoca mineros cada 20 s",
    "scoreboard players operation #m topos = #cap_t topos",
    "scoreboard players operation #m topos %= #400 topos",
    "execute if score #m topos matches 200 run function topos:semana1/capataz/invocar_mineros",
    "# Fase 2: derrumbes sobre jugadores cada 12 s",
    "execute unless score #cap_fase topos matches 2 run return 0",
    "scoreboard players operation #m topos = #cap_t topos",
    "scoreboard players operation #m topos %= #240 topos",
    "execute if score #m topos matches 60 run function topos:semana1/capataz/derrumbe",
])
fn(S, "semana1/capataz/aviso_golpe", [
    "effect give @s minecraft:slowness 2 9 true",
    "playsound minecraft:block.anvil.place hostile @a[distance=..30] ~ ~ ~ 1 0.5",
    'title @a[distance=..8] actionbar {text:"¡El Capataz levanta el pico! Aléjate",color:"gold"}',
])
fn(S, "semana1/capataz/golpe", [
    "scoreboard players set #dmg topos 10",
    "execute if score #cap_fase topos matches 2 run scoreboard players set #dmg topos 14",
    "execute store result storage topos:tmp dmg int 1 run scoreboard players get #dmg topos",
    "execute as @a[distance=..5,gamemode=!spectator,gamemode=!creative] run function topos:semana1/capataz/danar with storage topos:tmp",
    "particle minecraft:explosion ~ ~0.5 ~ 2 0.2 2 0 12 force",
    "particle minecraft:block{block_state:{Name:\"minecraft:stone\"}} ~ ~0.2 ~ 2.5 0.1 2.5 0 120 force",
    "playsound minecraft:entity.generic.explode hostile @a[distance=..30] ~ ~ ~ 1 0.7",
])
fn(S, "semana1/capataz/danar", [
    f"$damage @s $(dmg) minecraft:mob_attack by {JEFE}",
    "effect give @s minecraft:slowness 2 1",
])
fn(S, "semana1/capataz/invocar_mineros", [
    "execute store result score #n topos if entity @e[tag=topos_cap_esbirro]",
    "execute if score #n topos matches 6.. run return 0",
    "execute positioned ~2 ~ ~ run function topos:semana1/minero/nuevo",
    "execute positioned ~-2 ~ ~ run function topos:semana1/minero/nuevo",
    "execute if score #cap_fase topos matches 2 positioned ~ ~ ~2 run function topos:semana1/minero/nuevo",
    "tag @e[tag=topos_nuevo] add topos_cap_esbirro",
    "tag @e[tag=topos_nuevo] remove topos_nuevo",
    "playsound minecraft:entity.zombie.ambient hostile @a[distance=..30] ~ ~ ~ 1 0.5",
    'title @a[distance=..30] actionbar {text:"¡A trabajar, mineros!",color:"dark_green"}',
])
fn(S, "semana1/capataz/derrumbe", [
    'execute as @a[distance=..25,gamemode=!spectator,gamemode=!creative,sort=random,limit=3] at @s run summon minecraft:marker ~ ~ ~ {Tags:["topos_derrumbe"]}',
    "playsound minecraft:block.gravel.break hostile @a[distance=..30] ~ ~ ~ 1.5 0.5",
])
fn(S, "semana1/capataz/derrumbe_tick", [
    "scoreboard players add @s topos_t 1",
    "execute if score @s topos_t matches ..39 run particle minecraft:falling_dust{block_state:{Name:\"minecraft:gravel\"}} ~ ~4 ~ 1 0.2 1 0 3 force",
    "execute if score @s topos_t matches ..39 run particle minecraft:dust{color:[1.0,0.1,0.0],scale:1.0} ~ ~0.1 ~ 1 0 1 0 4 force",
    "execute if score @s topos_t matches 40.. run function topos:semana1/capataz/derrumbe_cae",
])
fn(S, "semana1/capataz/derrumbe_cae", [
    "particle minecraft:block{block_state:{Name:\"minecraft:gravel\"}} ~ ~1 ~ 1 1 1 0 80 force",
    "playsound minecraft:block.gravel.fall hostile @a[distance=..20] ~ ~ ~ 2 0.5",
    "playsound minecraft:entity.generic.explode hostile @a[distance=..20] ~ ~ ~ 0.6 1.4",
    "execute as @a[distance=..2,gamemode=!spectator,gamemode=!creative] run damage @s 8 minecraft:falling_block",
    "kill @s",
])
fn(S, "semana1/capataz/sin_jugadores", [
    "scoreboard players add #cap_vacio topos 1",
    "execute if score #cap_vacio topos matches 600.. run function topos:semana1/capataz/reiniciar",
])
fn(S, "semana1/capataz/reiniciar", [
    "scoreboard players set #capataz topos 0",
    "bossbar set topos:capataz visible false",
    "bossbar set topos:capataz color yellow",
    "kill @e[tag=topos_capataz]",
    "kill @e[tag=topos_cap_esbirro]",
    "kill @e[type=minecraft:marker,tag=topos_derrumbe]",
    msg("@a", "El Capataz Hueco volvió a las sombras. Inténtenlo de nuevo cuando estén listos.", "red"),
])
fn(S, "semana1/capataz/victoria", [
    "scoreboard players set #capataz topos 0",
    "scoreboard players set #capataz_vencido topos 1",
    "bossbar set topos:capataz visible false",
    "kill @e[tag=topos_cap_esbirro]",
    "kill @e[type=minecraft:marker,tag=topos_derrumbe]",
    "title @a times 10 100 30",
    'title @a title {text:"¡El Capataz Hueco cayó!",color:"gold",bold:true}',
    'title @a subtitle {text:"Primer fragmento de la Llave de Topos",color:"gray"}',
    "execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
    f"execute at {ARENA} as @a[distance=..30,gamemode=!spectator] run function topos:semana1/capataz/recompensa",
    f"execute at {ARENA} run " + summon_item("fragmento_piedra", 1, "~ ~1 ~", "Invulnerable:1b,Glowing:1b,PickupDelay:40"),
    f"execute at {ARENA} run particle minecraft:totem_of_undying ~ ~1 ~ 1 1 1 0.5 200 force",
])
fn(S, "semana1/capataz/recompensa", [
    give("esquirla", 4),
    give("nucleo", 1),
    "xp add @s 10 levels",
    msg("@s", "Recibiste 4 Esquirlas de Rayo, 1 Núcleo y 10 niveles.", "green"),
])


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
