# Semana 2 · La corrupción se extiende (días 8 a 14)

Diseño para aprobar antes de programar · 8 de diciembre de 2026 · Carlo

## Intención

La semana 2 sigue el documento de la campaña (`docs/TOPOS-diseno-campana.docx`): Acto II, el Templo
Ahogado, la Madre del Pantano, la Pescadora y la armadura de Marea, dificultad Hard con modificadores.
Se arma con el **mismo ritmo de la semana 1**: un Diario por día en el cofre de la Torre del Cartógrafo,
una Señal nueva por día que se suma a las anteriores, novedades en el Campamento y un "chisme", todo
manejado por `#dia` con `admin/dia/N` acumulativo. Termina el domingo 14 con el Templo y la Madre en
una sola sesión, como las Minas y el Capataz.

## Metas

- Que cada día del 8 al 14 tenga algo nuevo que hacer en grupo (granja, foco, armadura, dungeon).
- Que la semana se sienta distinta de la 1: agua, pantano, brujas; una noche peligrosa propia.
- Un Templo grande y vistoso (1,5 a 2 h con la Madre) que enseñe a partir el grupo en dos, como preparación para las
  alas de la Fortaleza de la semana 3.
- Dejar el gancho del Forjador y la semana 3 al vencer a la Madre.

## No metas

- No se repite la búsqueda de palancas de las Minas.
- No hay resource pack: todo con bloques y entidades vanilla de 26.3.
- La semana 3 no entra aquí; se diseña después.

## Anti-metas (sería un fracaso aunque funcione)

- Que la Noche de Marea se sienta como "la Luna de Sangre otra vez".
- Que el Templo no esté listo para el domingo 27 o que se construya a medias en Aternos.
- Lag en Aternos: funciones sin filtro o apariciones sin tope.

## Restricciones

- Minecraft Java 26.3, vanilla, datapacks; servidor Aternos (~10 jugadores, poca RAM).
- Todo se genera desde `generar_datapacks.py` (y un escultor `templo.py`, como `minas.py`); nada a mano.
- Fechas: los días 8 a 14 son del **lunes 21 al domingo 27 de diciembre**.
  - **Subida 1, antes del lunes 21:** todo lo de los días 8 a 13 (Pescadora, Perlas, Marea, Señales,
    Noche de Marea, focos, Diarios).
  - **Subida 2, antes del domingo 27:** el Templo, el Guardián Mohoso y la Madre del Pantano.
- `admin/dia/N` debe seguir siendo acumulativo para 8..14 (y volver atrás debe quitar lo posterior).
- Los modificadores de la semana 2 aplican solo a monstruos nuevos marcados (igual que la semana 1).

## Enfoques considerados

**Tamaño del Templo** (decidido: **mediano** en estructura; el 8 dic Carlo pidió hacerlo mucho más grande y vistoso, con el mismo recorrido de dos alas)

| Opción | Duración | Qué tiene | Por qué no / por qué sí |
|---|---|---|---|
| Corto | ~45 min | 4 zonas en línea | Cabe de sobra, pero se siente poco después de las Minas |
| **Mediano** | 1 a 1,5 h | Atrio, Galería, dos alas paralelas que sueltan media llave cada una, Cripta, Cámara | Se siente dungeon de verdad, no repite palancas, enseña a dividir el grupo |
| Como las Minas | 2 h+ | Palancas, oleadas, minijefe, placas | Muy arriesgado en una semana |

**Noche peligrosa** (decidido: **Noche de Marea**)

| Opción | Por qué no / por qué sí |
|---|---|
| Noche Roja del documento (doble de apariciones) | Es casi la Luna de Sangre del día 5 con otro nombre |
| Reusar la Luna de Sangre | Cero trabajo, nada nuevo |
| **Noche de Marea** | Propia de la semana: niebla, ahogados que salen de cualquier agua, brujas a distancia; anticipa el Templo |

**Templo y jefe** (decidido: misma sesión el día 14, como las Minas).

## Calendario

Cada día trae su Diario (libro) y su diálogo del Cartógrafo; el chat solo avisa "hay un Diario nuevo".

| Día | Fecha | Tema | Novedad | Señal nueva |
|---|---|---|---|---|
| 8 | Lun 21 | La Pescadora | Llega la Pescadora al muelle del pantano; al inicio solo cambia Perlas por Núcleos. Hard, monstruos +25 % vida y +15 % daño, `keep_inventory` apagado (`admin/semana2`). Diario con coordenadas del pantano. | *El agua está podrida*: ahogados también en ríos y pantanos, algunos con tridente |
| 9 | Mar 22 | Perlas Abisales | Empieza la **Marea viva**: cada noche se abre un remolino con almejas de Perlas, y cada Perla que alguien saca le llega a todo el grupo. El Diario explica cómo funciona. Tragamonedas "Marea" en el casino (premio chico de Perlas). | *Niebla del pantano*: de noche, en el pantano, Ceguera breve; las brujas tiran Lentitud |
| 10 | Mié 23 | Primer foco | **Foco de Raíces**: miniarena, 3 oleadas de zombis y brujas. Al limpiarlo, la marea del Templo baja un tercio. La Pescadora empieza a hablar de "la Madre". | **Noche de Marea** (primera; la Marea viva da el doble) |
| 11 | Jue 24 | Marea | La Pescadora forja la armadura de **Marea** (Perlas + pieza de Cobre Cargado). **Foco de Lodo**: limos y ahogados, piso de lodo que frena. | *Creepers cargados* de vez en cuando |
| 12 | Vie 25 | Noche de Marea | **Foco de Huesos**: esqueletos y el minijefe chico **Pescador Hueco**. Al limpiarlo la marea baja del todo y el Templo queda a la vista. Diario con coordenadas del Templo. | **Noche de Marea** (segunda; la Marea viva da el doble) + *el pantano jala*: dentro del agua del pantano los ahogados arrastran hacia abajo |
| 13 | Sáb 26 | Preparación | Diario con lista de cosas (pociones de respiración, etc.), como el día 6. | *Temblores de agua*: charcos y columnas de burbujas que jalan en cuevas |
| 14 | Dom 27 | El Templo Ahogado | Templo + Guardián Mohoso + Madre del Pantano en una sesión. Recompensa: Fragmento de Marea, cofre por jugador, llega el Forjador (gancho a la semana 3). | — |

Las Señales siguen el formato de la semana 1: `SENALES` / `SENALES_CORTAS`, página "Señal nueva" y
"Siguen activas" en el Diario, y el comando de admin que lista las activas.

### Noche de Marea (días 10 y 12)

- Se activa al caer la tarde de esos días (como `dia/luna` con la hora de `#hora ls`), una vez por día.
- Aviso en el chat al empezar, estilo Luna: "La marea sube…".
- Durante la noche: niebla (partículas y Ceguera corta) cerca del agua; ahogados que aparecen en cualquier
  agua cerca de los jugadores, incluida la del Campamento; brujas que atacan desde lejos. Con tope por
  jugador y por zona.
- Nadie duerme esa noche (como la Luna).

### Los tres focos de corrupción

Miniarenas construidas por código, una por foco, ubicadas cerca del pantano. En la imagen de entrada
aparecen así: un árbol de raíces, una pirámide de lodo y un esqueleto gigante, unidos al Templo por un
rastro de partículas verdes.

| Foco | Día | Aspecto | Enemigos | Mecánica |
|---|---|---|---|---|
| Raíces | 10 | Raíces de mangle enormes con un núcleo verde | 3 oleadas de zombis y brujas | Al terminar las oleadas se rompe el núcleo |
| Lodo | 11 | Pirámide de lodo y ladrillo de barro | Limos y ahogados | Piso de lodo que frena |
| Huesos | 12 | Costillas y cráneo gigantes de bloque de hueso | Esqueletos + Pescador Hueco | El minijefe suelta el último sello |

Cada foco limpiado: baja el agua que tapa el Atrio un tercio (con `/fill`), el chat avisa quién lo cerró,
y el rastro de partículas de ese foco se apaga. El foco aparece desde su día (no antes).

### La Pescadora y la armadura de Marea

- Aparece el día 8 en un muelle junto al pantano (ancla en el mundo, como el Calderero).
- Días 8 a 10: intercambio de farmeo (Perlas → Núcleos). Ya no cambia pescado por Perlas.
- Día 11 en adelante: armadura de Marea. Cada pieza pide Perlas Abisales + la pieza de Cobre Cargado.
  Set: armadura 24 / dureza 18; bonus de set completo: Respiración acuática, Gracia del delfín, +4 corazones.
- Unas **100 Perlas por set** (20 / 35 / 27 / 18 por casco, peto, grebas, botas), porque cada Perla que
  encuentra el grupo le llega a todos (ver Marea viva). Punto de partida; se calibra en pruebas.

### Marea viva (el farmeo de Perlas Abisales)

Cambio del 8 dic (Carlo): las Perlas ya no salen de guardianes, monumentos ni ahogados élite. Salen de
un evento de cada noche en el agua, y lo que encuentra uno lo reciben todos.

**Enfoques considerados para el farmeo**

| Opción | Por qué no / por qué sí |
|---|---|
| Granja de guardianes en un monumento (documento original) | Encontrar y vaciar un monumento puede tomar días; no tiene que ver con el pantano |
| Pesca en el pantano, focos repetibles, ahogados élite, mezcla tipo Calderero | Buenas, pero sin evento propio; los ahogados se farmean con granja |
| Naufragios, arqueología, tortugas, conchas de nautilo | Se agotan, son lentas o se farmean fácil |
| **Marea viva** | Una cita de todas las noches en el agua, cooperativa y propia de la semana |

**Cómo construirlo** (decidido: remolino al azar cerca de los jugadores, sin anclas)

| Opción | Por qué no / por qué sí |
|---|---|
| Anclas de remolino + almejas al azar alrededor | Poco que preparar y cada marea distinta, pero siempre en los mismos 4 a 6 lugares |
| Cada almeja con su ancla | Control total pero 20 a 30 anclas y mareas repetidas |
| **Remolino al azar cerca de los jugadores** | Nada que preparar y sorprende cada noche; riesgo: puede caer lejos de medio grupo, se cuida buscando solo en zonas ya cargadas y con pocos intentos |

**Cómo funciona**

- **Desde el día 9**, en **cada noche del juego** (unas 5 por sesión de 2 h). `admin/dia/N` con N ≤ 8
  la apaga.
- **Sin anclas.** Al caer la noche se elige un jugador conectado al azar (en el Overworld, no en
  espectador) y se busca agua de al menos ~6 bloques de profundidad a entre 24 y 64 bloques de él, solo
  en chunks ya cargados (`if loaded`) y con un tope de unos 12 intentos repartidos en varios ticks
  (Aternos). El centro del remolino queda como marker. Si no encuentra agua honda, se prueba con otro
  jugador; si tampoco, esa noche no hay marea y el chat lo dice ("El mar está quieto esta noche").
- Aviso en el chat al abrirse: "¡Marea viva! Se abrió un remolino en X, Z". Partículas de remolino en
  la superficie y burbujas en el fondo.
- En el fondo, alrededor del remolino, aparecen **3 almejas** y **1 almeja gigante**. Cada almeja es un
  modelo (display) con una entidad de interacción; se busca el fondo bajando desde la superficie hasta
  el primer bloque sólido, con tope de profundidad y reintento si cae en un hueco.
  - **Almeja:** clic derecho y se abre: 1 Perla para el grupo.
  - **Almeja gigante:** solo se abre si **dos jugadores** le hacen clic con menos de 1 s de diferencia
    (como las palancas dobles); 2 Perlas para el grupo.
  - En la **Noche de Marea** (días 10 y 12) todo da el doble.
- Peligro: algunos ahogados (con tope) rondan el remolino; en la Noche de Marea, más.
- **Espejo del grupo:** cada Perla que se abre le llega **a cada jugador**, incluidos los que no estén
  conectados (la reciben al entrar). Se lleva con un marcador global de Perlas encontradas y uno por
  jugador de Perlas recibidas; cada segundo, a quien tenga menos se le da la diferencia.
- Chat al abrir: "Ana abrió una almeja: +1 Perla para todos".
- Durante la marea una barra muestra solo la marea actual ("Marea viva: 3 Perlas"). **No hay contador
  de la semana**, porque no todos están siempre.
- Al amanecer la marea baja: las almejas que quedan se borran, sin botín.
- Cuentas: unas 4 a 5 Perlas por marea × ~25 mareas del día 9 al 13 ≈ 100, el set completo antes del
  Templo.

## El Templo Ahogado

Imágenes de estilo en `docs/templo/`: `0-corte` (corte lateral, la referencia de cómo se apilan las
zonas), `1-entrada`, `2-galeria_antorchas`, `3-atrio_inundado`, `4-ala_hundida`, `5-ala_seca`,
`6-camara_madre`, `7-cripta_guardian`.

### Escala y forma (pedido de Carlo, 8 dic)

Más grande y vistoso que el corte, con el mismo orden de zonas, y con las reglas de siempre:

- **Nada de cajas.** Todo espacio interior se esculpe como en `minas.py`: cavernas
  (superelipsoides con ruido), túneles curvos (`tubo`) y paredes con dos capas de textura por manchas.
  La arquitectura (pilares, arcos, frontones, balcones) va *dentro* de esas cavernas, como ruina
  metida en la roca, no como cuartos rectangulares.
- **Pasillos anchos.** Mínimo 7 de ancho y 7 de alto para caminar en grupo y pelear; las naves
  principales de 11 a 15 de ancho. Nada de pasillos de 3×3.
- **Alturas distintas en cada sala:** techos de 12 a 30 bloques, balcones y desniveles, para que
  no se vea plano.
- **Tamaño de referencia:** planta de unos **190 × 170** bloques y unos **75 de profundidad** desde
  el pantano (las Minas: ~140 × 140 y 100 de profundo). Duración: 1,5 a 2 h con la Madre.

### Corte (de arriba abajo, como `0-corte`)

```
  pantano ~~~~~~~~~~~~~~~~~~[ FRONTÓN ]~~~~~~~~~~~~~~~~~~~~~~~~~~
                       ┌────────────────────┐
                       │  1 ATRIO INUNDADO  │  cisterna 45×45, techo 22
                       └─────────┬──────────┘
       ┌─────────────────────────┴─────────────────────────┐
       │        2 NAVE DE LAS FOGATAS (curva, 13 ancho)     │
       └──────┬───────────────────────────────────┬────────┘
  ┌───────────┴────────────┐           ┌──────────┴───────────────┐
  │ 3 ALA HUNDIDA          │           │ 4 ALA SECA               │
  │ 3a Cisterna de Raíces  │           │ 4a Claustro de Brujas    │
  │ 3b Foso de Burbujas    │           │ 4b Biblioteca Podrida    │
  │ 3c Santuario Hundido ⚿ │           │ 4c Altar de Velas ⚿      │
  └───────────┬────────────┘           └──────────┬───────────────┘
              └──────────┐   ┌────────────────────┘
                  5 ESPIRAL DE LA RAÍZ (bajada alrededor de una raíz gigante)
                         │
                  6 CRIPTA DEL GUARDIÁN (domo 35 diámetro)
                         │
                  7 ANTECÁMARA (reaparición)
                         │
         ┌───────────────┴────────────────┐
         │ 8 CÁMARA DE LA MADRE            │  óvalo 65×55, techo 30,
         │   árbol de mangle gigante       │  balcones en anillo
         └─────────────────────────────────┘
```

### Las zonas

| # | Zona | Forma y tamaño | Cómo se ve | Enemigos | Mecánica | Sale |
|---|---|---|---|---|---|---|
| 1 | Frontón y Atrio inundado | Frontón sobre el pantano; debajo una cisterna ovalada ~45×45, techo 22, inundada | Frontón de barro y prismarina medio hundido; adentro pilares de piedra musgosa, ídolo al centro, linternas de mar en el piso, raíces colgando, columnas de burbujas que suben | Ahogados | La marea (tapón) tapa el frontón hasta que caen los 3 focos; una reja sellada hasta el día 14 al fondo; se baja nadando, se sube a la Nave por una columna de burbujas | Cofres T1 entre raíces |
| 2 | Nave de las Fogatas | Túnel curvo en herradura de ~90 de largo, 13 de ancho, techo abovedado de 10 a 14; de él salen las dos alas | Piso con el patrón de cuadros cincelados, faroles de alma colgando de cadenas, nichos con fogatas de alma | Pocos; arañas en los nichos | Cuatro puertas de agua negra (vidrio tintado + goteo) que se abren al prender su fogata con mechero; dos llevan a las alas, dos a nichos de botín | Acceso a las alas, cofres T2 |
| 3a | Cisterna de Raíces | Caverna inundada ~40×30, techo 18 | Raíces de mangle gigantes que bajan del techo, algas, prismarina oscura | Ahogados, guardianes chicos | Corrientes que empujan (columnas de burbujas horizontales simuladas con efecto) | Cofres T2 |
| 3b | Foso de Burbujas | Grieta larga ~50×12, 25 de profundo, bajo el agua | Piedras de prismarina para saltar sobre bloques de magma; faroles de mar en cadenas | Ahogados con tridente en los costados | Caer al foso te jala al fondo; hay que salir nadando por un lado | — |
| 3c | Santuario Hundido | Sala redonda ~25 de diámetro, techo en arco | Altar con la mitad izquierda de la llave bajo un arco de prismarina | Oleada corta de ahogados al tomar la llave | Mitad izquierda de la llave | ⚿ izq., cofre T3 |
| 4a | Claustro de Brujas | Caverna de dos pisos ~45×30, techo 20, con balcones de mangle en las paredes | Ladrillo de barro, telarañas, enredaderas, faroles normales | Brujas en los balcones, arañas | Hay que subir a los balcones para callar a las brujas | Cofres T2 |
| 4b | Biblioteca Podrida | Galería larga y curva ~40×10, estantes en las paredes (como en el corte) | Libreros, cofres, velas, piso de lodo | Brujas, zombis | Piso de lodo con tablas que se hunden si te quedas parado | Libros encantados, cofres T3 |
| 4c | Altar de Velas | Sala con escalinata ~25×25, techo 16 | Altar de piedra cincelada con velas por todos lados | Oleada corta de brujas al tomar la llave | Mitad derecha de la llave | ⚿ der., cofre T3 |
| 5 | Espiral de la Raíz | Pozo redondo de ~20 de diámetro y ~25 de bajada, con una raíz de mangle gigante en el centro y una rampa en espiral de 7 de ancho | Raíces, enredaderas, faroles de alma; las dos alas desembocan arriba | Ahogados que caen del techo | Une las dos alas; se baja juntos | — |
| 6 | Cripta del Guardián | Domo de ~35 de diámetro, techo 18 | Sarcófagos musgosos en anillo, fogatas de alma, cascadas de agua en los muros, puerta con dos cerraduras al fondo | **Guardián Mohoso** | Las dos mitades de la llave en las cerraduras despiertan al Guardián | Llave de la Cámara |
| 7 | Antecámara | Sala chica ~15×15 al pie de la puerta | Columnas, agua quieta, faroles de alma | Ninguno | Punto de reaparición del grupo | — |
| 8 | Cámara de la Madre | Óvalo ~65×55, techo 30 | Árbol de mangle gigante en el centro sobre un estanque, raíces que se abren por todo el piso, 4 calderos en las esquinas, balcones en anillo, techo de hojas y enredaderas | **Madre del Pantano** | Pelea del jefe | Fragmento de Marea, cofre por jugador |

- **Atajos:** al vencer al Guardián se abre una salida de la Cripta a la Nave (para no repetir las
  alas), y al vencer a la Madre una columna de burbujas que sube al Atrio.
- El chat avisa quién trae cada mitad de la llave.
- Unos 50 contenedores con botín por nivel (T1 a T4), como las Minas, con tablas propias del Templo.
- Las alas dividen al grupo; las dos llaves se pueden tomar en cualquier orden.

### Guardián Mohoso (minijefe)

Zombi grande (escala ~1,6) con armadura de cobre oxidado, musgo y una cadena en la mano. Tamaño de
pelea parecido al Fundidor. Suelta la llave de la Cámara.

### La Madre del Pantano (jefe)

- Base: bruja con escala ~3, vestido de raíces y hojas hecho con *block displays* que la siguen.
- Vida ~1.440 para 10 jugadores (dos entidades de 720 según el documento; escalada por jugadores en la
  arena como el Capataz).
- **Fase 1:** invoca brujas.
- **Fase 2:** inunda la arena (sube el agua del estanque en zonas marcadas).
- **Fase 3:** se divide en tres copias brillantes y medio transparentes; solo una es real.
- Ella y todo lo que invoca van en un mismo equipo para que no se peleen entre ellos (lección del
  Capataz, v0.9.14).
- Bossbar, títulos y sonidos como el Capataz.

## Comandos de admin (mismo estilo que las Minas)

- `admin/dia/8` … `admin/dia/14` (acumulativos)
- `admin/construir/templo`, `admin/construir/focos`, `admin/construir/ir_templo`
- `admin/templo/reiniciar`, `admin/templo/reiniciar_todo`, `admin/templo/abrir_<zona>` / `cerrar_<zona>`
- `admin/foco/<raices|lodo|huesos>/limpiar` (para saltar un foco si hace falta)
- `admin/jefe/madre`, `admin/jefe/madre_cancelar`, `admin/jefe/guardian`
- `admin/habilitar_marea` (lo hace el día 11, como `habilitar_cobre`)
- `admin/marea_viva/abrir` (abre una cerca del admin, para probar), `admin/marea_viva/cerrar` (la baja sin botín)

## Detalles resueltos en la revisión (mis decisiones)

- **La marea va en la Subida 1.** El 21 se construyen el exterior del Templo, el Atrio y el tapón de
  agua, para que los focos puedan bajarlo los días 10 a 12. El interior (Galería, alas, Cripta, Cámara)
  llega en la Subida 2.
- **El Templo se habilita el domingo 27 (día 14) y ese mismo día el grupo baja a vencerlo** (Carlo, 8 dic).
- **El Templo está sellado hasta el día 14.** Aunque la marea baje el 12, una reja en el fondo del
  Atrio no se abre hasta `admin/dia/14`. Así nadie entra antes de la sesión del grupo ni encuentra
  el interior a medio construir.
- **Coordenadas con anclas, como en las Minas.** El admin se para en el pantano y corre
  `admin/construir/templo` y `admin/construir/focos`. El Diario lee las posiciones de las anclas.
- **`admin/dia/8` aplica la semana 2 adentro.** Pone Hard, apaga `keep_inventory`, habilita
  `topos_semana2` y aplica los modificadores. `admin/dia/7` o menos lo revierte (Normal y
  `keep_inventory` activado). Sigue siendo acumulativo.
- **La vida de la Madre es un solo número**, igual que la del Capataz: una reserva en scoreboard,
  el cuerpo se cura a tope y las fases cambian por porcentaje. Las copias de la fase 3 son
  entidades aparte con un tag que marca cuál es la real. La cifra "2 × 720" del documento queda
  como total (1.440 para 10 jugadores).
- **El Fragmento de Marea es un objeto real** con `custom_data` fijo (`topos:"fragmento_marea"`),
  porque la semana 3 lo va a pedir. El Forjador el día 14 es solo texto y gancho; el NPC llega con
  la semana 3.
- **El Campamento sigue seguro en la Noche de Marea.** Los ahogados salen de cualquier agua fuera
  del radio del Campamento, para no romper lo que prometen los Diarios de la semana 1.

## Decisiones mías (revisar)

- Marea viva: 3 almejas + 1 gigante por marea, doble en la Noche de Marea, ahogados rondando, arranque
  el día 9, precio de 100 Perlas por set, aviso con coordenadas en el chat.
- El Casino sigue dando unas pocas Perlas personales, aparte del espejo del grupo.
- Sale el intercambio de pescado por Perlas de la Pescadora (rompía el espejo del grupo).
- Las Señales de la semana 1 **siguen activas** en la semana 2 (el mundo se endurece, como pide el documento).
- La armadura de Marea **también es inmune a rayos** (para que cambiar de Cobre a Marea nunca castigue).
- Los nombres de las subzonas nuevas del Templo (Cisterna de Raíces, Foso de Burbujas, Santuario Hundido,
  Claustro de Brujas, Biblioteca Podrida, Altar de Velas, Espiral de la Raíz, Antecámara).

- Los nombres y temas de los 3 focos, el Pescador Hueco, las Señales de la semana 2.
- Noche de Marea los días 10 y 12 (el documento decía "cada dos noches").
- La Pescadora primero solo intercambia y desde el día 11 forja (como el Calderero).
- Tragamonedas "Marea" en el casino.
- Agua negra = vidrio tintado + partículas; la Madre con escala y *block displays*.

## Lo que queda para quien construye

Medidas exactas de cada zona, posiciones de anclas y contenedores, tablas de botín del Templo, cifras de
oleadas y vida de minijefes, y cómo se ajusta el Templo al terreno real del pantano.
