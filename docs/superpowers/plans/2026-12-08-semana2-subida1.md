# Semana 2 · Subida 1 (días 8 a 13) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dejar listo para el lunes 21 de diciembre todo lo de los días 8 a 13: calendario y Diarios, Hard con modificadores, Perlas Abisales, la Pescadora y la armadura de Marea, las Señales de la semana 2, la Noche de Marea, los tres focos y el exterior del Templo con su marea y su reja.

**Architecture:** Todo se sigue generando desde `generar_datapacks.py`. Calendario, Diarios, Pescadora y armadura viven en `topos_core` (igual que el Calderero y el Cobre). Las mecánicas de monstruos, las Señales, la Noche de Marea y los focos viven en un pack nuevo, `topos_semana2`, enganchado por los tags `#topos:segundo` y `#topos:diagnostico`. Las obras (focos y exterior del Templo) se esculpen en vóxeles como las Minas, con un motor común nuevo (`escultor.py`) y una cadena de construcción genérica. `minas.py` no se toca.

**Tech Stack:** Python 3 + numpy (generador), Minecraft Java 26.3, datapack formato 121.

**Spec:** `docs/superpowers/specs/2026-12-08-semana2-design.md`

**Fuera de este plan (plan 2, subida del 27):** interior del Templo (Nave, alas, Espiral, Cripta, Antecámara, Cámara), Guardián Mohoso, Madre del Pantano, Fragmento de Marea y atajos.

## Global Constraints

- Minecraft Java 26.3, vanilla, solo datapacks; formato `FORMATO = 121`; namespace `topos`.
- Nada se edita a mano: todo sale de `generar_datapacks.py` (+ escultores). Al terminar: `python generar_datapacks.py salida`, copiar `salida/topos_core.zip`, `salida/topos_semana1.zip` y `salida/topos_semana2.zip` a `dist/`.
- `VERSION = "0.10.0"` al empezar este plan; sube el último dígito en cada commit que cambie zips.
- Días 8 a 14 = lunes 21 a domingo 27 de diciembre.
- `admin/dia/N` es acumulativo para 0..14: cada día deja el mundo como si se hubieran jugado los anteriores, y volver atrás quita lo posterior.
- Semana 2: dificultad Hard, monstruos nuevos +25 % de vida y +15 % de daño, `keep_inventory` apagado.
- Las Señales de la semana 1 siguen activas en la semana 2.
- El Campamento sigue a salvo: nada de la semana 2 aparece a ≤70 bloques del marcador `topos_camp_origen` ni a ≤120 del `topos_minas_origen` (reusar `_NO_OBRAS`).
- Aternos: nada de `@e` sin filtro de tipo/tag por tick; apariciones con tope.
- Obras orgánicas (memoria de Carlo): cavernas y túneles esculpidos con ruido, pasillos de mínimo 7 × 7, naves de 11 a 15, nada de cuartos rectangulares.
- El chat solo avisa "Diario nuevo" al cambiar de día; lo demás va en el Diario.
- Tono de los textos: el del Cartógrafo (voseo/"monkeys", amistoso, corto).

## Review Focus

1. Volver de `admin/dia/8..13` a `admin/dia/7`: tiene que quedar Normal, `keep_inventory` activado, `topos_semana2` desactivado, sin Pescadora, y el Cobre igual que antes. Test en Task 2.
2. Correr `admin/dia/10` (o cualquier día) sin haber puesto anclas de focos/Templo: nada falla en silencio; el admin recibe un aviso en rojo. Test en Tasks 8 y 9.
3. Un foco limpiado dos veces, o reiniciado, no baja la marea dos veces: `#marea` se calcula como la suma de los tres focos limpiados, nunca se incrementa. Test en Task 8.
4. Armadura mezclada (piezas de Cobre y de Marea): cualquier pieza de cualquiera de los dos sets protege del rayo. Test en Task 4.
5. Noche de Marea con 10 jugadores en el agua: el total de ahogados de la noche nunca pasa de 30 y no aparece ninguno en el Campamento ni en las Minas. Test en Task 6.

---

### Task 1: Pack `topos_semana2` y pruebas

**Files:**
- Modify: `generar_datapacks.py` (nueva sección `# === SEMANA 2 ===` antes de `def build`; `VERSION`)
- Create: `herramientas/test_semana2.py`

**Interfaces:**
- Produces: constante `S2 = "topos_semana2"`; funciones `topos:semana2/load`, `topos:semana2/segundo`, `topos:semana2/diagnostico`, `topos:semana2/al_cambiar_dia` (vacía por ahora; las Tasks 6, 8 y 9 le agregan líneas); tag nuevo `#topos:dia` en core (vacío) que `admin/dia/N` llama al final y que `topos_semana2` amplía con `topos:semana2/al_cambiar_dia` (el core nunca llama funciones de una semana directo); en las pruebas, `fun(pack: str, nombre: str) -> str` (texto de la función o `AssertionError` si no existe) y `archivo(pack: str, ruta: str) -> str`.

- [ ] **Step 1: Escribir `herramientas/test_semana2.py`** con un mini-runner (no hay pytest): importa `generar_datapacks` como módulo (`sys.path` a la raíz), define `fun`/`archivo` sobre `G.PACKS`, corre cada `def test_*` del módulo y termina con `sys.exit(1)` si alguno falla. Primer test:

```python
def test_pack_semana2_existe():
    assert '"min_format": 121' in archivo("topos_semana2", "pack.mcmeta")
    assert "topos:semana2/segundo" in archivo("topos_semana2", "data/topos/tags/function/segundo.json")
    assert "topos:semana2/load" in archivo("topos_semana2", "data/minecraft/tags/function/load.json")
    assert "topos:semana2/diagnostico" in archivo("topos_semana2", "data/topos/tags/function/diagnostico.json")
    assert "topos:semana2/al_cambiar_dia" in archivo("topos_semana2", "data/topos/tags/function/dia.json")
    assert "function #topos:dia" in fun("topos_core", "admin/dia/3")
```

- [ ] **Step 2:** `python herramientas/test_semana2.py` → FAIL (`KeyError: 'topos_semana2'`).
- [ ] **Step 3:** Crear el pack igual que `topos_semana1` (líneas ~1498-1506): `pack.mcmeta` con descripción "TOPOS semana 2 · El Templo Ahogado", tags `load`, `segundo`, `diagnostico`. `semana2/diagnostico` dice `topos_semana2 v{VERSION}`. `VERSION = "0.10.0"`. Actualizar el docstring de cabecera y `README.md` (tabla de packs y versión).
- [ ] **Step 4:** `python herramientas/test_semana2.py` → PASS; `python generar_datapacks.py salida` crea `salida/topos_semana2.zip`.
- [ ] **Step 5: Commit** `v0.10.0: pack topos_semana2 vacío y pruebas de la semana 2`.

### Task 2: Calendario de los días 8 a 14

**Files:**
- Modify: `generar_datapacks.py` — `DIAS` (~1163), `SENALES`/`SENALES_CORTAS` (~1202), bucle de `admin/dia/N` (~1216-1263), `LIBROS` (~1295), páginas de Señales (~1331), `LORE` (~1343), `npc/cartografo/dar_libro` (~1366), `admin/semana1`/`admin/semana2` (~383-397)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `S2`.
- Produces: `admin/dia/0..14`; `#dia topos` llega a 14; funciones `topos:admin/semana/aplicar1` y `topos:admin/semana/aplicar2` (las que hoy son `admin/semana1`/`admin/semana2`; esos nombres quedan como alias). Diarios `npc/cartografo/libro/8..14`; el libro de "Acto I completado" pasa a ser la primera página del libro 8.

- [ ] **Step 1: Tests**

```python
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
    assert "capataz_vencido" not in t  # el día manda: el libro 8 ya trae el "Acto I completado"
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Agregar a `DIAS` las entradas 8..14 con fecha ("Lunes 21" … "Domingo 27"), el tema de la tabla del spec y 2 a 4 párrafos del Cartógrafo cada una. Agregar `LIBROS` 8..14 (en el estilo de 1..7: título, una página de novedades; día 8 abre con "¡LO LOGRARON!" del Acto I; días 8, 9 y 12 muestran coordenadas leyendo `#templo_x/#templo_z`, `#monumento_x/#monumento_z` (Task 3) y `#templo_x/#templo_z` como hace el día 6 con `#minas_x`). Agregar `LORE` 8..13. Extender `SENALES`/`SENALES_CORTAS` con 8, 9, 11, 12, 13 (textos del spec) y el bucle de páginas a `range(2, 15)`, con "Siguen activas" incluyendo las de la semana 1. En el bucle de `admin/dia/N`: `_d >= 8` → `function topos:admin/semana/aplicar2` al final; `_d <= 7` → `function topos:admin/semana/aplicar1`. Títulos de libro `Diario · Día N` para 1..14. `dar_libro` despacha por `#dia` de 14 a 1.
- [ ] **Step 4:** Correr → PASS; regenerar.
- [ ] **Step 5: Commit** `v0.10.1: días 8 a 14 en el calendario y el Diario`.

### Task 3: Modificadores de la semana 2 y Perlas Abisales

**Files:**
- Modify: `generar_datapacks.py` (sección semana 2; `item(...)` para `perla_abisal` junto a los demás objetos)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Produces: objeto `perla_abisal` (`custom_data {topos:"perla_abisal"}`, base `minecraft:prismarine_crystals`, `item_model` `minecraft:heart_of_the_sea`, rareza rare); `topos:semana2/modificar` (marca `topos_s2`); loot tables `minecraft:entities/guardian` (sobrescrita en `topos_semana2`) y `topos:entidades/ahogado_elite`; tag de entidad `topos:hostiles_s2`; comando `topos:admin/monumento/aqui` (en core) que guarda `#monumento_x/#monumento_z`.

- [ ] **Step 1: Tests**

```python
def test_modificadores_s2():
    t = fun("topos_semana2", "semana2/modificar")
    assert 'max_health modifier add topos:s2_vida 0.25 add_multiplied_base' in t
    assert 'attack_damage modifier add topos:s2_dano 0.15 add_multiplied_base' in t
    assert "tag @s add topos_s2" in t
    seg = fun("topos_semana2", "semana2/segundo")
    assert "@e[type=#topos:hostiles_s2,tag=!topos_s2" in seg

def test_perlas():
    g = archivo("topos_semana2", "data/minecraft/loot_table/entities/guardian.json")
    assert "perla_abisal" in g and "0.05" in g and "killed_by_player" in g
    e = archivo("topos_semana2", "data/topos/loot_table/entidades/ahogado_elite.json")
    assert "perla_abisal" in e
    assert "#monumento_x" in fun("topos_core", "admin/monumento/aqui")
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** `semana2/modificar` (como `@s`): sube la vida a la nueva máxima después del modificador (`data modify entity @s Health set from ...` vía `attribute ... get`), y para ahogados: 10 % se vuelven **ahogado élite** (nombre "Ahogado de la Marea", `DeathLootTable:"topos:entidades/ahogado_elite"`, brillo de prismarina con `Glowing:0b`, tridente). El override de `guardian.json` conserva el botín vanilla (copiar la tabla vanilla 26.3) y agrega un pool de Perla al 5 % con `killed_by_player`. `semana2/segundo` aplica `modificar` solo a hostiles a ≤48 bloques de algún jugador. `admin/monumento/aqui` guarda la X/Z del admin y lo confirma en el chat.
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `v0.10.2: Hard +25 % vida +15 % daño y Perlas Abisales`.

### Task 4: La Pescadora y la armadura de Marea

**Files:**
- Modify: `generar_datapacks.py` — `SETS` (~128), `armaduras/bonus` (~302), `ANCLAS` (~318), Calderero como modelo (~560-592), `semana1/rayo` (~1575), bucle de `admin/dia/N`
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `perla_abisal` (Task 3).
- Produces: `SETS["marea"]`; objetos `marea_casco|peto|grebas|botas`; ancla `topos_a_pescadora` (`admin/ancla/pescadora`); funciones `npc/pescadora/aparecer`, `npc/pescadora/aparecer_basico`, `npc/pescadora/aparecer_completo`, `admin/habilitar_marea`, `admin/deshabilitar_marea`; score `#marea_ok`; tag `topos_set_marea`.

- [ ] **Step 1: Tests**

```python
def test_set_marea():
    s = G.SETS["marea"]
    assert sum(s["armadura"]) == 24 and sum(s["dureza"]) == 18
    assert s["precio"] == [20, 35, 27, 18]  # 100 Perlas por set (spec: Marea viva)
    b = fun("topos_core", "armaduras/bonus")
    for e in ("water_breathing", "dolphins_grace"):
        assert f"effect give @a[tag=topos_set_marea] minecraft:{e}" in b
    assert "modifier add topos:set_marea 8 add_value" in b

def test_rayo_cualquier_set():
    t = fun("topos_semana1", "semana1/rayo")
    assert 'topos_set:"cobre"' in t and 'topos_set:"marea"' in t

def test_pescadora_por_dia():
    assert "npc/pescadora/aparecer" in fun("topos_core", "admin/dia/8")
    assert "kill @e[tag=topos_pescadora]" in fun("topos_core", "admin/dia/7")
    assert "function topos:admin/habilitar_marea" in fun("topos_core", "admin/dia/11")
    assert "deshabilitar_marea" in fun("topos_core", "admin/dia/10")
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** `SETS["marea"]`: nombre "de Marea", color `#3FB8AF`, armadura `[4, 10, 7, 3]`, dureza `[4.5, 4.5, 4.5, 4.5]`, durabilidad `[520, 760, 710, 615]`, trim `{material:"minecraft:diamond",pattern:"minecraft:tide"}`, repara `minecraft:prismarine_crystals`, bonus "Set completo: Respiración, Gracia del delfín y +4 corazones", extra "Cada pieza: inmune a los rayos", precio `[20, 35, 27, 18]`. Cada intercambio pide `cost("perla_abisal", precio)` + la pieza de Cobre Cargado y da la pieza de Marea. Pescadora = aldeana `fisherman` nivel 5, nombre "La Pescadora" color `#3FB8AF`, `team join topos_npc`, misma plantilla `NPC_BASE`. Intercambio básico (días 8 a 10): 3 Perlas → 1 Núcleo (sin pescado: rompería el espejo del grupo). `admin/dia/N`: ≥8 aparece; ≤7 se mata; =11 `habilitar_marea`; >11 la habilita si falta; <11 la deshabilita si estaba. `semana1/rayo` protege si hay cualquier pieza con `topos_set:"cobre"` **o** `topos_set:"marea"` (dos líneas). Ancla `pescadora` en `ANCLAS`; si no existe, `admin/dia/8` avisa en rojo al admin.
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `v0.10.3: la Pescadora y la armadura de Marea`.

### Task 5: Señales de la semana 2

**Files:**
- Modify: `generar_datapacks.py` (sección semana 2: `senales2/*`; `admin/senales/ver`)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `_NO_OBRAS`, `#dia`.
- Produces: `topos:senales2/segundo` (en el tag `#topos:segundo` de `topos_semana2`), una función por Señal: `senales2/agua_podrida` (8), `senales2/niebla` (9), `senales2/creeper` (11), `senales2/jala` (12), `senales2/charcos_reloj` + `senales2/charco` (13).

- [ ] **Step 1: Tests**

```python
def test_senales2_por_dia():
    t = fun("topos_semana2", "senales2/segundo")
    orden = ["matches 8..", "agua_podrida", "matches 9..", "niebla", "matches 11..", "creeper",
             "matches 12..", "jala", "matches 13..", "charcos_reloj"]
    pos = [t.index(x) for x in orden]
    assert pos == sorted(pos)
    for nombre in ("agua_podrida", "niebla", "jala", "charco"):
        assert "topos_camp_origen" in fun("topos_semana2", f"senales2/{nombre}") or \
               "topos_camp_origen" in t  # todas filtradas por _NO_OBRAS
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Comportamiento (todo con `_NO_OBRAS` y tope):
  - **8 · Agua podrida:** cada 20 s, por jugador en agua de bioma río/pantano/manglar sin ≥2 ahogados a 16 bloques, aparece 1 ahogado a 8-12 bloques; 25 % de los ahogados nuevos llevan tridente.
  - **9 · Niebla del pantano:** de noche (`#hora ls` 13000..23000), en pantano o manglar, Ceguera 2 s cada ~30 s y partículas de niebla; las brujas del pantano aparecen de a dos (si una bruja nueva no tiene compañera a 8 bloques, aparece otra).
  - **11 · Creepers cargados:** 10 % de los creepers nuevos con `powered:1b`.
  - **12 · El pantano jala:** jugador en agua de pantano/manglar con un ahogado a ≤4 bloques baja 0,4 por segundo (`tp @s ~ ~-0.4 ~`) y recibe aviso en la barra de acción.
  - **13 · Temblores de agua:** cada 8 a 12 min (como `senales/temblor_reloj`), a cada jugador bajo tierra (Y < 50 y sin cielo) se le abre cerca un charco con columna de burbujas que jala (agua sobre magma) por 60 s; se marca con un marcador y se deshace solo.
  - `admin/senales/ver` lista también las de la semana 2.
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `v0.10.4: Señales de la semana 2`.

### Task 6: Noche de Marea (días 10 y 12)

**Files:**
- Modify: `generar_datapacks.py` (sección semana 2: `marea_noche/*`; bucle de `admin/dia/N` para reiniciar el aviso)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Produces: `topos:marea_noche/revisar` (cada segundo), `marea_noche/empezar`, `marea_noche/tick_jugador`, `marea_noche/terminar`; scores `#mn_activa`, `#mn_hecha`, `#mn_total`; tag de mob `topos_mn_mob`.

- [ ] **Step 1: Tests**

```python
def test_noche_de_marea():
    r = fun("topos_semana2", "marea_noche/revisar")
    assert "#dia topos matches 10" in r and "#dia topos matches 12" in r
    assert "#hora ls matches 12200..12900" in r
    e = fun("topos_semana2", "marea_noche/empezar")
    assert "gamerule minecraft:players_sleeping_percentage 101" in e
    j = fun("topos_semana2", "marea_noche/tick_jugador")
    assert "#mn_total topos matches 30.." in j  # tope total
    assert "topos_camp_origen" in j and "topos_minas_origen" in j
    assert "players_sleeping_percentage 100" in fun("topos_semana2", "marea_noche/terminar")
    assert "#mn_hecha topos 0" in fun("topos_semana2", "semana2/al_cambiar_dia")
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Empieza al caer la tarde (como `dia/luna`), una vez por día (`#mn_hecha`, que `semana2/al_cambiar_dia` pone en 0 cuando `#dia` es 10 o 12). Aviso en cursiva: "La marea sube… esta noche el agua no es segura." Nadie duerme. Durante la noche, cada 5 s por jugador fuera de las obras: niebla (partículas `minecraft:cloud` bajas) cerca del agua; si hay agua a ≤12 bloques y `#mn_total` < 30, aparece un ahogado desde el agua (`topos_mn_mob`, `#mn_total` +1); 1 de cada 4 veces una bruja a 10-14 bloques. Termina al amanecer (`#hora ls` ≥ 23000): restaura el sueño, quita `topos_mn_mob` que quede lejos de jugadores y avisa "La marea baja".
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `v0.10.5: Noche de Marea`.

### Task 6b: Marea viva (agregada: cambio del spec del 8 dic)

**Files:**
- Modify: `generar_datapacks.py` (core: `admin/ancla/remolino`; semana 2: `marea_viva/*`)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `perla_abisal`, `#hora ls`, `marea_noche` (doble en la Noche de Marea).
- Produces: anclas `topos_a_remolino` (varias); funciones `marea_viva/revisar`, `marea_viva/abrir`, `marea_viva/cerrar`, `marea_viva/almeja/poner`, `marea_viva/almeja/clic`, `marea_viva/gigante/clic`, `marea_viva/espejo`; `admin/marea_viva/abrir|cerrar`; scores `#perlas_total` (global), `topos_perlas` (por jugador, recibidas), `#mv_activa`, `#mv_marea` (Perlas de esta marea), `#mv_ultima`.

- [ ] **Step 1: Tests**

```python
def test_marea_viva():
    r = fun("topos_semana2", "marea_viva/revisar")
    assert "unless score #dia topos matches 9.." in r.splitlines()[0]
    a = fun("topos_semana2", "marea_viva/abrir")
    assert "topos_a_remolino" in a and "#mv_ultima" in a
    assert 'tellraw @a' in a and "Marea viva" in a
    c = fun("topos_semana2", "marea_viva/almeja/clic")
    assert "scoreboard players add #perlas_total topos" in c
    g = fun("topos_semana2", "marea_viva/gigante/clic")
    assert "topos_mv_g1" in g and "topos_mv_g2" in g  # dos jugadores en menos de 1 s
    e = fun("topos_semana2", "marea_viva/espejo")
    assert "topos_perlas" in e and "#perlas_total" in e
    assert "kill @e[tag=topos_mv_almeja]" in fun("topos_semana2", "marea_viva/cerrar")
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Como dice el spec: desde el día 9, cada noche (`#hora ls` 12200..12900, una vez por noche) se elige un ancla de remolino al azar distinta de la anterior (`#mv_ultima`); aviso con X y Z; partículas de remolino; en el fondo (bajando desde la superficie hasta el primer sólido, tope 24) 3 almejas (`item_display` + `interaction`, 1 Perla) y 1 gigante (2 Perlas, dos clics de jugadores distintos con <1 s de diferencia); doble en la Noche de Marea; hasta 4 ahogados rondando (8 en la Noche de Marea); barra de jefe "Marea viva: N Perlas"; al amanecer se borra todo. Espejo: cada segundo, a cada jugador conectado con `topos_perlas` < `#perlas_total` se le da la diferencia y se iguala. Sin ancla de remolino: aviso rojo al admin una vez por noche.
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `Marea viva`.

### Task 7: Motor de escultura común y cadena de obra genérica

**Files:**
- Create: `escultor.py`
- Modify: `generar_datapacks.py` (función `obra(...)` nueva; la de las Minas no se toca)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Produces:
  - `escultor.Rejilla(x0, x1, y0, y1, z0, z1, semilla: int)` con métodos `put(x, y, z, bloque: str)`, `caja(x1, y1, z1, x2, y2, z2, bloque: str)`, `caverna(cx, yf, cz, rx, rz, alto, estilo: str, amp=0.16)`, `tubo(camino: list[tuple[int,int,int]], ancho: float, alto: float, estilo: str, amp=0.2)`, `cascara()`, `comandos() -> list[list[tuple[int, str]]]`, `pasos(max_bloques=120000, max_cmds=600) -> list[list[str]]`, y `estilos: dict[str, list[tuple[str, float]]]` (manchas de textura por estilo). Copiados de `minas.py` (mismas firmas y comportamiento), pero con la rejilla como estado de instancia.
  - En el generador: `obra(nombre: str, pasos: list[list[str]], caja: tuple[int,int,int,int,int,int], ancla_tag: str, pack: str, al_terminar: list[str]) -> None`, que genera `admin/construir/<nombre>` (construye en el ancla `ancla_tag`, o en los pies del admin si no hay ancla y la crea), `<nombre>/construir/rNNN` encadenadas con `schedule`, forceload de la caja, medición del suelo (`terreno_medir_cmds`) y costura (`terreno_costura`), igual que `admin/construir/minas`.

- [ ] **Step 1: Tests**

```python
def test_escultor_tubo_ancho():
    import escultor as E
    r = E.Rejilla(-20, 20, -10, 10, -20, 20, semilla=1)
    r.tubo([(-15, 0, 0), (15, 0, 0)], ancho=7, alto=7, estilo="templo")
    aire = r.W[r.OX, r.OY + 1, :] == r.AIRE   # corte transversal a la mitad del túnel
    assert aire.sum() >= 7                      # 7 de ancho mínimo

def test_obra_generica():
    t = fun("topos_semana2", "admin/construir/foco_raices")
    assert "forceload add" in t and "schedule function topos:foco_raices/construir/" in fun(
        "topos_semana2", "foco_raices/construir/medir")
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Copiar el motor de `minas.py` (rejilla, `_c`, `ruido`, `caverna`, `tubo`, `_excavar`, `cascara`, `_fragil`, `comandos`, `pasos`) a la clase `Rejilla`; agregar estilos `templo` (ladrillo de piedra musgoso, cincelado, agrietado), `barro` (ladrillo de barro, lodo empacado), `prismarina` (prismarina oscura, ladrillo de prismarina) y `hueso` (bloque de hueso, toba). Escribir `obra(...)` tomando como modelo `admin/construir/minas` y `minas/construir/*` (~2481-2600) pero parametrizado por nombre; mismo aviso de altura válida y misma protección de "ya hay una obra en curso" con un score `#obra` compartido.
- [ ] **Step 4:** Correr → PASS (el test de `foco_raices` pasa cuando exista la Task 8; hasta entonces correr solo el del escultor).
- [ ] **Step 5: Commit** `v0.10.6: escultor común y cadena de obra genérica`.

### Task 8: Los tres focos de corrupción

**Files:**
- Create: `focos.py`
- Modify: `generar_datapacks.py` (sección semana 2: `focos/*`, anclas, bucle de `admin/dia/N`)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `escultor.Rejilla`, `obra(...)`, ancla del Templo `topos_a_templo` (Task 9).
- Produces: `focos.FOCOS = {"raices": ..., "lodo": ..., "huesos": ...}` con `pasos()`, `CAJA` y `CENTRO` por foco; anclas `topos_a_foco_<id>`; funciones `focos/<id>/revisar`, `focos/<id>/ola{1,2,3}`, `focos/<id>/completar`, `focos/rastro`, `focos/recalcular_marea`, `admin/foco/<id>/limpiar`, `admin/foco/<id>/reiniciar`; scores `#foco_<id>` (0/1), `#marea` (0..3).

- [ ] **Step 1: Tests**

```python
def test_focos_por_dia():
    for fid, dia in (("raices", 10), ("lodo", 11), ("huesos", 12)):
        r = fun("topos_semana2", f"focos/{fid}/revisar")
        assert f"unless score #dia topos matches {dia}.." in r.splitlines()[0]

def test_marea_no_se_duplica():
    t = fun("topos_semana2", "focos/recalcular_marea")
    assert "scoreboard players set #marea topos 0" in t
    for fid in ("raices", "lodo", "huesos"):
        assert f"if score #foco_{fid} topos matches 1 run scoreboard players add #marea topos 1" in t
    c = fun("topos_semana2", "focos/raices/completar")
    assert "#foco_raices topos matches 1 run return 0" in c.splitlines()[0]

def test_foco_sin_ancla_avisa():
    t = fun("topos_semana2", "focos/rastro")
    assert "unless entity @e[type=minecraft:marker,tag=topos_a_templo" in t

def test_focos_organicos():
    import focos as F
    for fid, foco in F.FOCOS.items():
        x1, y1, z1, x2, y2, z2 = foco.CAJA
        assert x2 - x1 >= 30 and z2 - z1 >= 30, fid  # miniarenas amplias
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Esculpir con `Rejilla` tres miniarenas abiertas (claros de ~35 × 35 hundidos con bordes irregulares, no cajas): **Raíces** (raíces de mangle enormes en arco sobre un núcleo de bloque de musgo y luz verde), **Lodo** (pirámide escalonada de lodo empacado y ladrillo de barro, piso de lodo), **Huesos** (costillas y cráneo de bloque de hueso). Cada una con su ancla central. Oleadas: Raíces 3 olas de zombis y brujas (4/5/6 mobs); Lodo 3 olas de limos y ahogados (4/5/6), el piso de lodo da Lentitud I; Huesos 2 olas de esqueletos (5/6) y el minijefe **Pescador Hueco** (esqueleto ahogado/bogged escala 1,4, 120 de vida, tridente, tag `topos_s2_jefe`). Empieza con un jugador a ≤8 del centro; se reinicia si no queda nadie a ≤30 (como `semana1/oleada`). `completar`: pone `#foco_<id>` en 1, avisa quién lo cerró (jugador más cercano), apaga el rastro de ese foco, llama a `focos/recalcular_marea` y a `templo/marea/aplicar` (Task 9). `focos/rastro` (cada 2 s): partículas verdes del foco al ancla del Templo para los focos no limpiados de días ya alcanzados. En `semana2/al_cambiar_dia`: si `#dia` < día del foco, pone `#foco_<id>` en 0 y recalcula la marea. Si falta un ancla al llegar su día: aviso en rojo al admin.
- [ ] **Step 4:** Correr → PASS; `python herramientas/vista.py`-style no requerido, pero revisar con el validador de fugas (Task 9 Step 1 lo agrega) que ningún foco deja aire tocando terreno bajo tierra.
- [ ] **Step 5: Commit** `v0.10.7: los tres focos de corrupción`.

### Task 9: Exterior del Templo, la marea y la reja

**Files:**
- Create: `templo.py`
- Create: `herramientas/validar_templo.py`
- Modify: `generar_datapacks.py` (sección semana 2: `templo/*`, `admin/construir/templo`, `admin/templo/*`, bucle de `admin/dia/N`)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `escultor.Rejilla`, `obra(...)`.
- Produces: `templo.construir()`, `templo.pasos()`, `templo.CAJA`, `templo.MAREA: list[tuple[int,int,int,int,int,int]]` (3 cajas de agua, de arriba abajo), `templo.REJA: tuple[...]`; marcador `topos_templo_origen`, ancla `topos_a_templo`, scores `#templo_x/#templo_z`; funciones `templo/marea/aplicar` (pone el agua según `#marea`), `templo/reja/abrir`, `templo/reja/cerrar`, `admin/templo/abrir_reja`, `admin/templo/cerrar_reja`, `admin/construir/ir_templo`. El plan 2 amplía `templo.py` con el interior sobre el mismo origen.

- [ ] **Step 1: Tests**

```python
def test_templo_exterior():
    import templo as T
    T.construir()
    assert len(T.MAREA) == 3
    x1, y1, z1, x2, y2, z2 = T.ATRIO
    assert x2 - x1 >= 40 and z2 - z1 >= 40 and y2 - y1 >= 20     # cisterna ~45×45, techo 22
    m = fun("topos_semana2", "templo/marea/aplicar")
    for k in range(3):
        assert f"#marea topos matches {k + 1}.." in m
    d = fun("topos_semana2", "semana2/al_cambiar_dia")
    assert "if score #dia topos matches 14.. run function topos:templo/reja/abrir" in d
    assert "unless score #dia topos matches 14.. run function topos:templo/reja/cerrar" in d

def test_templo_sin_fugas():
    import subprocess, sys
    r = subprocess.run([sys.executable, "herramientas/validar_templo.py"], capture_output=True, text=True)
    assert "fugas bajo tierra: 0" in r.stdout
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** `templo.py` (con `Rejilla`, semilla fija, origen en los pies del admin parado en el pantano): **frontón** de ladrillo de barro y prismarina oscura medio hundido (imagen `1-entrada`), con escalones de piedra musgosa hacia el agua; **Atrio**: cisterna ovalada esculpida de ~45 × 45 y techo ~22, inundada, con pilares de piedra musgosa, ídolo al centro, linternas de mar en el piso, raíces colgando y dos columnas de burbujas (imagen `3-atrio_inundado`); **reja** de barras de hierro en el fondo del Atrio donde después empieza la Nave (cerrada; detrás roca por ahora); **marea**: tres capas de agua de 3 bloques sobre el frontón, que tapan la entrada; `MAREA[0]` es la de arriba. `templo/marea/aplicar`: llena las 3 capas y vacía una por cada punto de `#marea` (con `fill ... air replace minecraft:water`), con sonido de agua bajando. `semana2/al_cambiar_dia` abre la reja con `#dia` ≥ 14 y la cierra con `#dia` ≤ 13, y vuelve a aplicar la marea. `admin/construir/templo` usa `obra("templo", ...)` y al terminar pone el ancla `topos_a_templo` en el centro del Atrio y guarda `#templo_x/#templo_z` para el Diario. `herramientas/validar_templo.py`: copia la parte 1 (fugas) de `herramientas/validar.py` usando `templo`.
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `v0.10.8: exterior del Templo Ahogado, marea y reja`.

### Task 10: Perlas en el Casino

**Files:**
- Modify: `generar_datapacks.py` (premios del casino ~961-1030)
- Test: `herramientas/test_semana2.py`

**Interfaces:**
- Consumes: `perla_abisal`.
- Produces: `casino/premio/perlas` y su entrada en el sorteo de premios, activa solo con `#dia` ≥ 9.

- [ ] **Step 1: Test**

```python
def test_casino_perlas():
    assert "perla_abisal" in fun("topos_core", "casino/premio/perlas")
    assert any("#dia topos matches 9.." in l and "casino/premio/perlas" in l
               for p, t in G.PACKS["topos_core"].items() if "casino" in p for l in t.splitlines())
```

- [ ] **Step 2:** Correr → FAIL.
- [ ] **Step 3:** Premio 2/3 "Marea": 3 Perlas Abisales; 3/3: 8 Perlas. Se suma al sorteo desde el día 9 sin cambiar las probabilidades de los premios existentes (reemplaza una parte de la probabilidad de "carbón" mientras `#dia` ≥ 9). La tragamonedas 1 muestra un rótulo "Marea" (text_display) desde el día 9. *Nota de alcance: el spec pide "tragamonedas Marea"; se hace como premio y rótulo sobre una máquina existente, sin construir una nueva.*
- [ ] **Step 4:** Correr → PASS.
- [ ] **Step 5: Commit** `v0.10.9: Perlas en el Casino desde el día 9`.

### Task 11: Integración y prueba en el mundo

**Files:**
- Modify: `README.md`, `dist/*.zip`, `generar_datapacks.py` (`admin/ayuda`, `admin/diagnostico`)

- [ ] **Step 1:** `python herramientas/test_semana2.py` → todo PASS. `python generar_datapacks.py salida` y copiar los tres zips a `dist/`.
- [ ] **Step 2:** `admin/ayuda` lista los comandos nuevos (`dia/8..14`, `ancla/pescadora`, `ancla/foco_*`, `construir/templo`, `construir/foco_*`, `templo/*`, `foco/*`, `monumento/aqui`, `habilitar_marea`). README: tabla de packs (semana 2 "Días 8 a 14"), versión, sección corta "Semana 2" con el orden de preparación del admin.
- [ ] **Step 3: Prueba en el mundo local (26.3, trucos)**, anotando cada resultado:
  1. `/reload` y `admin/diagnostico` → muestra core, semana1 y semana2 en la versión actual.
  2. `admin/dia/8` → Hard, sin keep_inventory, Pescadora en su ancla, Diario 8 con coordenadas.
  3. `admin/dia/7` → Normal, keep_inventory, sin Pescadora, semana2 desactivado (Review Focus 1).
  4. `admin/dia/10` sin anclas de focos → aviso rojo, nada roto (Review Focus 2).
  5. Construir Templo y los 3 focos en el pantano; limpiar Raíces dos veces con `admin/foco/raices/limpiar` → la marea baja un solo tercio (Review Focus 3).
  6. Ponerse casco de Marea + peto de Cobre en tormenta con la Señal del día 3 → no lo mata el rayo (Review Focus 4).
  7. `admin/dia/10`, `/time set 12300` con 2 jugadores en el agua → aparecen ahogados, ninguno en el Campamento; contar con `/execute if entity @e[tag=topos_mn_mob]` que no pasa de 30 (Review Focus 5).
  8. `admin/dia/14` → la reja del Atrio se abre; `admin/dia/13` → se cierra.
- [ ] **Step 4: Commit** `v0.10.10: semana 2 lista para la subida del 21`.
