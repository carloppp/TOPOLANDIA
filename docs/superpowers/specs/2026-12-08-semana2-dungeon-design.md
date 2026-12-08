# Semana 2 · El Templo Ahogado como una sola dungeon (cambio de diseño, 8 dic)

Reemplaza, del spec `2026-12-08-semana2-design.md`, las secciones **Los tres focos de corrupción**,
**El Templo Ahogado** (zonas, corte, Guardián Mohoso) y la **marea que baja por tercios**. Lo demás
del spec (calendario, Noche de Marea, Pescadora, señales) sigue igual salvo lo que se dice abajo.

## Intención (palabras de Carlo)

"Todo lo vamos a plantear como una dungeon subterránea que va a bajar como lo teníamos previsto,
con estructuras grandes e imponentes y dificultades al avanzar para poder llegar al final con el boss."
Se construye toda junta, "no foco a foco, así como las Minas, todo de una". La entrada y la parte
inundada tienen que verse como la guía (`docs/templo/1-entrada`, `3-atrio_inundado`). Más cofres y
mejor botín.

## Metas

- Una sola dungeon que baja por niveles y se juega entera el **día 14**, cerrando con la Madre del Pantano.
- Se construye con **un comando** (`admin/construir/templo`), por pasos, como las Minas.
- Cada nivel más difícil que el anterior; el botín mejora al bajar.
- Entrada y Atrio fieles a las imágenes de la guía.
- **Más grande en todo** (pedido de Carlo): el pantano alrededor se amplía, la dungeon crece y la
  entrada es lo más imponente de la campaña (ver *Escala* abajo).
- **Barreras**: nadie entra antes de tiempo. La entrada queda sellada hasta `admin/dia/14`; cada
  bajada entre niveles, hasta romper el núcleo del nivel.

## Cambio aprobado posterior: alas y Guardián Mohoso

Carlo decidió conservar el planteamiento visual inicial de las dos alas y reincorporar al Guardián Mohoso:

- Después del Atrio, la ruta se divide en el **Ala Hundida** y el **Ala Seca**.
- Las dos alas son obligatorias. Cada una entrega una mitad de una llave de cobre oxidado.
- Ambas rutas se reúnen ante la **Cripta del Guardián Mohoso**; la puerta solo abre con las dos mitades.
- El Guardián es un minijefe cubierto de musgo y enredaderas, con armadura de cobre oxidado y una cadena.
- Derrotarlo abre el sello hacia los niveles profundos: Raíces, Lodo, Huesos y la Cámara de la Madre.
- Las alas y la Cripta se agregan al recorrido; no sustituyen ninguno de esos niveles profundos.

Este cambio manda sobre las menciones posteriores que eliminan al Guardián.

## No metas

- Focos en la superficie (se quitan: días 10 a 12 ya no tienen foco).
- Marea del Templo que baja por tercios (se quita).

## Anti-metas

- Cajas cuadradas o pasillos angostos (ver memoria: estilo orgánico, pasillos ≥ 7, naves 11 a 15).
- Que se pueda entrar o bajar sin haber hecho lo anterior.
- Que se vea como un cuarto genérico en vez de la guía.

## Enfoques

| Opción | Por qué no / por qué sí |
|---|---|
| Archivos de estructura (.nbt) construidos a mano | No se regenera ni se prueba por código; hay que construirla en el juego |
| Comandos escritos a mano | Imposible a esta escala |
| **Esculpir con `escultor.Rejilla` y construir por pasos con `obra()`** (elegido) | Ya existe, ya probado con el Templo exterior; validadores de fugas y alcance |

## La dungeon (de arriba abajo, como `0-corte`)

| # | Nivel | Cómo se ve | Enemigos | Para pasar |
|---|---|---|---|---|
| 1 | **Entrada** | Frontón monumental escalonado de ladrillo de barro, piedra musgosa y prismarina oscura, medio hundido en el pantano; pilares, cornisas, faroles de alma en cadenas, enredaderas (como `1-entrada`) | — | Barreras hasta el día 14 |
| 2 | **Atrio inundado** | Nave bajo el agua: columnas de piedra musgosa con franja de barro, piso de piedra con linternas de mar en cuadrícula, algas, raíces de mangle, cofres hundidos, columna de burbujas que sube a la salida (como `3-atrio_inundado`) | Ahogados | Nadar hasta la salida |
| 3 | **Nivel de Raíces** | Caverna grande con raíces de mangle gigantes que bajan del techo y núcleo verde | Zombis, ahogados, brujas | Romper el núcleo (oleadas) |
| 4 | **Nivel de Lodo** | Pirámide de lodo y ladrillo de barro, piso de lodo que frena, charcos hondos | Limos, ahogados | Romper el núcleo (oleadas) |
| 5 | **Nivel de Huesos** | Costillas y cráneo gigantes de bloque de hueso | Esqueletos + **Pescador Hueco** | Vencer al Pescador Hueco, que rompe el último núcleo |
| 6 | **Cámara de la Madre** | Óvalo ~65×55, techo 30, árbol de mangle gigante sobre un estanque (como `6-camara_madre`) | Madre del Pantano | Jefe final |

- Cada nivel tiene un **punto de reaparición** del grupo (como la Antecámara de las Minas).
- **Cofres**: varios por nivel (más que hoy), con tablas de botín por nivel `templo/t1..t4` que mejoran al bajar.

## Escala

- **Pantano ampliado**: la obra esculpe su propio pantano alrededor de la entrada, de ~120 bloques de
  diámetro: agua baja y turbia, islas de lodo, mangles grandes con raíces, nenúfares, niebla. Se une
  con el terreno real con la costura de siempre.
- **Entrada imponente**: frontón de ~45 de ancho y ~35 de alto sobre el agua, en gradas, con una
  calzada de pilares hundidos que llega hasta él, dos torres laterales y la puerta de ~9×11 con los
  faroles en cadenas. Se ve de lejos, sobre los mangles.
- **Dungeon más grande**: planta de unos **240 × 220** bloques y unos **90 de profundidad** desde el
  pantano (antes ~190 × 170 y 75). Naves de 13 a 17 de ancho, salas con techos de 15 a 35.
- Duración: 2 a 2,5 h con la Madre.

## Perlas Abisales (Marea viva)

- Cada Marea viva pone **el doble de almejas**.
- Cada almeja pide **4 clics bajo el agua**; cada clic puede soltar un ahogado.
- Cada almeja da **menos Perlas** que hoy: en total se junta menos por noche, el set de Marea (100 Perlas) cuesta la semana.
- El **aviso de la Marea viva** (bossbar) **se quita solo** cuando se abren todas las almejas de esa noche.

## Lo que queda a quien construye

- Medidas exactas de cada nivel, dentro de la regla de estilo y de la *Escala* de arriba.
- Cuántos cofres por nivel y su contenido exacto, siempre mejorando al bajar.
- Cuántas Perlas por almeja y cuántas almejas exactas, cumpliendo "menos por noche que hoy".
