# TOPOLANDIA · Semana 2 · Traspaso (8 dic 2026)

Documento para quien siga el trabajo sin la conversación con Claude (por ejemplo, GPT). Dice qué está
hecho, cómo se trabaja en este repo, qué falta y qué decisiones ya tomó Carlo. Leer junto con:

- `docs/superpowers/specs/2026-12-08-semana2-design.md`: el spec original de la semana 2 (calendario,
  Pescadora, Noche de Marea, Marea viva, Madre del Pantano).
- `docs/superpowers/specs/2026-12-08-semana2-dungeon-design.md`: **el cambio aprobado**. El Templo
  pasa a ser una sola dungeon que se juega el día 14. Este documento **manda** sobre el spec original
  donde se contradicen.
- Imágenes de estilo en `docs/templo/*.webp`. Carlo quiere que la entrada y el Atrio se parezcan a
  `1-entrada` y `3-atrio_inundado`.

---

## 1. Estado actual

- Rama `semana2-subida1` (subida a GitHub; aún no hay PR fusionado a `main`). Versión **0.10.15**.
- Tests: `python herramientas/test_semana2.py`, **40/40** en verde.
- Ya funciona:
  - días 8 a 14;
  - la Pescadora en el muelle del estanque del Campamento, que da Núcleos de Mar (5 Perlas = 1) y
    forja la armadura, la espada y el pico de Marea;
  - Noche de Marea, Marea viva, señales, casino con Perlas;
  - la obra genérica `obra()`;
  - el motor `escultor.py`;
  - el Templo "Subida 1" (`templo.py`: hondonada, frontón chico, Atrio) y los 3 focos de superficie
    (`focos.py`).
- Las dos últimas cosas **se van a reemplazar** (ver §3).

### Avance posterior (8 dic, tarde · v0.10.17 a 0.10.21)

- Hecho: §3.1 (Marea viva más difícil), §3.2 (fuera focos y marea por tercios; Pescador en `templo/huesos/*`),
  §3.3 completo (pantano ampliado, calzada, frontón en gradas y torres en `templo_exterior.py`; alas, Cripta y
  Guardián; Raíces, Lodo y Huesos con núcleo, oleadas, sello de bajada y reaparición) y §3.3 Madre del Pantano
  (`templo/madre/*`, Fragmento de Marea).
- Falta: probar todo en el mundo y los pendientes menores de §3.4.

## 2. Cómo se trabaja aquí (no romper esto)

- **Minecraft Java 26.3**, datapacks vanilla, `pack_format` 121, namespace `topos`, servidor en Aternos.
- **Packs:**
  - `topos_core` (variable `C` en el generador);
  - `topos_semana1` (`S`);
  - `topos_semana2` (`S2`).
- **Todo se genera** con `generar_datapacks.py`; no se editan los .mcfunction a mano.
  - Generar desde la **raíz** del repo (no desde dentro de `salida/`): `python generar_datapacks.py salida`.
  - Luego copiar `salida/topos_*.zip` a:
    - `dist/`;
    - `%APPDATA%/.minecraft/saves/Mundo nuevo (2)/datapacks/`;
    - `DATAPACKS_SERVIDOR/` (está en .gitignore).
- **Helpers del generador:** `fn(pack, ruta, lineas)`, `js(pack, ruta, dict)`, `item(clave, base, comps)`,
  `give`, `stack_snbt`, `cost`, `trade`, `msg`, `txt`, `lore`, `it`, `VACIO`, `obra(...)`.
  - La semana 2 acumula líneas en `S2_LOAD`, `S2_SEGUNDO` (cada segundo) y `S2_DIA` (al cambiar de día).
- **Formatos de 26.3** (ya rompieron el mundo una vez):
  - los predicados usan `"type"`, no `"condition"`;
  - las funciones de loot usan `"modifier": {"type": ...}`.
- **Objetos propios:** la base es un bloque de game master, para que no se fabriquen ni se coloquen:
  - `jigsaw`: engranaje, ficha;
  - `structure_block`: núcleo de cobre;
  - `command_block`: perla;
  - `chain_command_block`: núcleo de mar.
- **Con cada cambio que toque los zips:**
  - subir `VERSION` en el generador;
  - poner la misma versión en "Versión actual" del README;
  - regenerar y copiar a los 3 lugares.
- No tocar ni subir los cambios locales en `servidor/` ni en `tmp/`.
- **TDD:** primero el test en `herramientas/test_semana2.py` (runner propio: `python herramientas/test_semana2.py [filtro]`),
  verlo fallar, y después el código.
- **Estilo de dungeons (Carlo):**
  - orgánico, nada de cajas cuadradas;
  - pasillos de 7 o más; naves de 13 a 17;
  - techos variados.
- **Barreras:** toda dungeon va sellada con barreras. La entrada hasta su día, y cada bajada hasta
  cumplir el objetivo del nivel.
- **Mundo con chunks sin cargar:** todo lo que toque bloques lejos debe revisar `execute ... if loaded`.
  Si no está cargado, se reintenta desde `S2_SEGUNDO` guardando un score `#..._ap` (ver
  `templo/reja/abrir` como modelo).

## 3. Lo que falta (en orden recomendado)

### 3.1 Perlas más difíciles (Marea viva). Archivo: `generar_datapacks.py`, sección `marea_viva/*` (~línea 3427)

Cómo es hoy:
- cada noche, desde el día 9, se ponen 3 almejas chicas (1 Perla) y 1 gigante (2 Perlas, pide 2 jugadores);
- en la Noche de Marea (días 10 y 12) dan el doble;
- cada Perla le llega a todos (`marea_viva/espejo`).

Qué hay que hacer:
- **El doble de almejas** en `marea_viva/poner_todo`: 6 chicas y 2 gigantes, con más puntos de prueba
  alrededor del remolino.
- **4 clics bajo el agua** para abrir una almeja chica:
  - guardar los clics en un score de la entidad `interaction`;
  - solo cuenta si quien da el clic está bajo el agua (`execute on target if block ~ ~1.6 ~ minecraft:water`);
  - si no, avisar en la actionbar;
  - en cada clic, 35 % de probabilidad de invocar un ahogado (`random value 1..100`).
- **La almeja se cierra** (los clics vuelven a 0) si nadie está a 6 bloques o menos durante 5 s.
- **El aviso se quita solo:** `#mv_puestas` cuenta las almejas puestas; hay que agregar `#mv_abiertas`.
  Cuando son iguales, se oculta la bossbar `topos:mareaviva` y se avisa en el chat "La Marea viva se
  calmó: abrieron todas las almejas".
- **Tests nuevos:** clics hasta 4, condición de agua, cierre, bossbar.
- ⚠️ **Economía de Perlas, sin decidir. Hay que preguntarle a Carlo:**
  - Hoy entran unas 35 Perlas por semana: 5 por noche normal y 10 en las Noches de Marea, de los días
    9 a 13.
  - Con el doble de almejas serían unas 70.
  - El set de Marea cuesta 100 y las herramientas 55 más.
  - El diseño también decía "menos Perlas por almeja", pero la chica ya da 1, que es el mínimo.
  - Opciones: bajar los precios, dejar que el set completo no se alcance en la semana, o sumar Perlas
    en los cofres de la dungeon.

### 3.2 Quitar lo que sale

- **Focos de la superficie.** Hay que quitar:
  - `focos.py`;
  - la sección "Los tres focos de corrupción" del generador (~líneas 3808-4004): `focos/*`,
    `admin/foco/*`, `admin/construir/foco_*`, `admin/construir/focos`, el rastro y la recalculación de marea;
  - las entradas de `AYUDA` que los mencionan;
  - los tests `test_focos_*` y `test_revision_ancla_de_foco_cargada`.
- **Marea del Templo por tercios.** Hay que quitar:
  - `templo/marea/*`, `#marea`, `#marea_ap`;
  - `SELLO`, `MAREA` y `marea_cajas` de `templo.py`;
  - el test `test_revision_marea_solo_en_la_hondonada`.
- **Textos de los días 10 a 12** (`DIAS`, libros del Cartógrafo, Diario): ya no hay focos ni "la marea
  baja". Esos días quedan con la Noche de Marea, la Marea viva, la forja de Marea (día 11) y las señales.
  El día 12 puede adelantar que el Templo abre el 14.
- **El Pescador Hueco** (`focos/huesos/pescador`, `barra`) no se borra: se **mueve** a la dungeon (nivel de Huesos).

### 3.3 La dungeon (lo grande). Reemplaza `templo.py`

**Archivos sugeridos:**
- `templo.py`: constantes de la tabla de abajo, `construir()`, `pasos()`, `rejilla()`.
- `templo_exterior.py`: pantano y entrada monumental.
- `templo_niveles.py`: Atrio, Raíces, Lodo, Huesos.
- `templo_camara.py`: la Cámara de la Madre.

Todo se construye con `escultor.Rejilla` (`caverna`, `tubo`, `curva`, `cascara`, `ancla`, `ent`,
`pasos`) y se arma con **una** llamada a
`obra("templo", TP.pasos(), TP.CAJA, "topos_templo_origen", S2, al_terminar=[...], costura=..., arbol="minecraft:mangrove")`.
Reusar la cadena que ya existe al final del generador ("El Templo Ahogado, Subida 1").

**Disposición propuesta por Claude.** Coordenadas relativas al ancla, que es el admin parado en el
pantano. y=0 es el primer aire sobre el agua; x = este, z = sur. Se puede ajustar, pero hay que mantener
las conexiones:

| Parte | Centro (x, z) | Piso y | Tamaño | Notas |
|---|---|---|---|---|
| CAJA total | — | -95 a +45 | x -120..120, z -70..150 | rejilla de ~241×141×221 (pesa unos 200 MB de numpy; el build tarda) |
| Pantano | (0, 0) | agua y -4..-1 | elipse 120 × 110 | islas de lodo, mangles grandes, nenúfares; costura `_costura_eliptica(..., margen=12)` |
| Calzada | x -4..4, z -40..30 | 0 | 9 de ancho | pilares hundidos cada 8, faroles de alma en cadenas |
| Frontón | (0, 39) | 0 | 45 ancho × 35 alto, z 30..48 | gradas de barro, piedra musgosa y prismarina oscura; 2 torres en x ±28 de ~40 de alto; puerta de 9×11 en z=30 |
| Sello de la entrada | x -4..4, y 0..10, z 31 | — | plano de barreras | se abre con `admin/dia/14` |
| Bajada a nado | z 31→60 | 0 → -20 | 9 de ancho | rampa que entra al agua del Atrio |
| Atrio inundado | (0, 80) | -40 | óvalo 50×45, techo 24 | como `3-atrio_inundado`: columnas musgosas con franja de barro, linternas de mar en cuadrícula, raíces, cofres hundidos; al sur una columna de burbujas (arena de almas) sube a una galería seca |
| Nivel de Raíces | (-60, 110) | -50 | 60×50, techo 30 | raíces de mangle gigantes, núcleo verde al centro |
| Nivel de Lodo | (60, 110) | -65 | 60×50, techo 28 | pirámide de lodo, piso de lodo que frena (lentitud), charcos hondos |
| Nivel de Huesos | (60, 20) | -78 | 55×45, techo 25 | costillas y cráneo de bloque de hueso, Pescador Hueco |
| Cámara de la Madre | (-40, 20) | -90 | óvalo 65×55, techo 30 | árbol de mangle gigante sobre un estanque (como `6-camara_madre`) |

**Túneles** (con `tubo`, de 9 a 13 de ancho, bajando en curva, con enemigos en el camino):
- de la galería del Atrio a Raíces;
- de Raíces a Lodo, pasando por debajo del Atrio con roca de por medio;
- de Lodo a Huesos;
- de Huesos a la Cámara.

**Mecánica por nivel** (copiar la de los focos, que hoy está en `focos/<id>/revisar|iniciar|avanzar|completar|reiniciar`):
- **Ancla** del nivel con `r.ancla(x, y, z, "topos_a_nivel_<id>")`, en el centro, junto al núcleo.
- **Oleadas:** empiezan cuando un jugador está a 12 bloques o menos. Hay 3 y se reinician si se van
  todos (a 34 o más). Olas de hoy: raíces `zzzw/zzzww/zzzzww`, lodo `sssd/sssdd/ssssdd`,
  huesos `kkkkk/kkkbbb/kk` + el Pescador. En la dungeon conviene más fuerza (más mobs y armadura) que en la superficie.
- **Al completar:**
  - se rompe el núcleo;
  - se abre el **sello de la bajada** del nivel (barreras → aire) con `if loaded` y el reintento `#sello_<id>_ap`;
  - se fija el punto de reaparición del grupo en el nivel siguiente (`spawnpoint @a[distance=..80]` en un ancla `topos_a_rep_<id>`);
  - título y mensaje.
- **Sellos:** antes del día 14 todos cerrados (entrada y las 3 bajadas). `admin/dia/14` abre solo la
  entrada. `admin/dia/N` con N < 14 cierra todo y rearma los núcleos.
- **Cofres:**
  - 8 a 12 por nivel, con las tablas `data/topos/loot_table/templo/t1..t4.json`;
  - t1 en Entrada y Atrio, t2 en Raíces, t3 en Lodo, t4 en Huesos y Cámara;
  - mejoran al bajar: hierro y oro → diamante → algo de netherita, pociones de respiración, botellas de XP;
  - opcional: Perlas Abisales, según lo que decida Carlo en §3.1.
  - Hoy existe solo `templo/t1`.
- **Ruta comprobada:** extender `herramientas/validar_templo.py`. Debe dar 0 fugas bajo tierra y llegar
  desde la puerta hasta cada nivel y la Cámara, tratando las barreras como abiertas.

**La Madre del Pantano** (jefe, en la Cámara). Ver el spec original, sección "La Madre del Pantano":
- bruja con escala ~3 y vestido de *block displays*;
- vida ~1.440 para 10 jugadores, en una reserva de scoreboard, como el Capataz de la semana 1
  (`semana1/capataz/*`, ~línea 2096);
- **Fase 1:** invoca brujas.
- **Fase 2:** sube el agua del estanque en zonas marcadas.
- **Fase 3:** tres copias, solo una real.
- Todos en un equipo, para que no se peleen entre ellos.
- Bossbar, títulos y sonidos.
- **Recompensa:** Fragmento de Marea (`custom_data` `topos:"fragmento_marea"`) y un cofre por jugador.
- Comandos de admin: `admin/jefe/madre`, `admin/jefe/madre_cancelar`.

**Comandos de admin:**
- `admin/construir/templo`;
- `admin/construir/ir_templo`;
- `admin/templo/abrir_<parte>` / `cerrar_<parte>`;
- `admin/templo/nivel/<id>/limpiar` (para saltar un nivel);
- `admin/templo/reiniciar` (rearma núcleos y sellos y rellena cofres).

**Día 14 en `DIAS` y el Diario:** texto de la sesión, coordenadas (`#templo_x`, `#templo_z`) y la
lista de preparación.

### 3.4 Pendientes menores que ya se conocían

- La bossbar del Pescador puede quedarse pegada.
- `admin/templo/abrir_reja` se deshace con el siguiente `segundo` si el día no es 14 (es lo esperado, pero confunde).
- Un `/reload` en medio de una obra suelta el candado `#obra`.
- Matar mobs solo alcanza a entidades cargadas.

## 4. Preguntas abiertas para Carlo

1. Economía de las Perlas (ver §3.1).
2. Si se quiere de todos modos al Guardián Mohoso; el diseño nuevo lo saca.
