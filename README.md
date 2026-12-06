# TOPOS · Datapacks de Topolandia

Campaña cooperativa de 3 semanas para **Minecraft Java 26.3** (formato de datapack 121), vanilla y solo con datapacks. El servidor corre en Aternos y la campaña arranca el **lunes 14 de diciembre de 2026**.

| Pack | Qué trae | Cuándo se activa |
|---|---|---|
| `topos_core` | Cartógrafo, diario de misión, Calderero, armadura de Cobre Cargado, anclas y funciones de admin | Siempre |
| `topos_semana1` | Esquirlas de Rayo, mineros corruptos, trampas, placas, hierro, oleadas y el Capataz Hueco | Días 1 a 7 |
| `topos_semana2` | Templo Ahogado, Madre del Pantano, Pescadora y armadura de Marea | Día 8 (en desarrollo) |
| `topos_semana3` | Fortaleza de Ceniza, Señor de la Grieta, Forjador y armadura de Ceniza | Día 15 (en desarrollo) |

Versión actual: **0.1.0**, todavía sin probar en el juego.

## Estructura del repositorio

```
generar_datapacks.py   # fuente única: genera todos los packs
dist/                  # zips listos para subir (topos_core.zip, topos_semana1.zip)
docs/                  # diseño de la campaña
```

Los packs **no se editan a mano**: se cambia `generar_datapacks.py` y se regeneran con

```
python3 generar_datapacks.py build
```

Eso crea `build/topos_core.zip` y `build/topos_semana1.zip`. Después se copian a `dist/` y se hace commit.

Todo usa el namespace `topos`. El core nunca llama directo a una semana: usa los tags `#topos:segundo` y `#topos:diagnostico`, así que desactivar una semana no rompe nada.

## Datapacks del servidor (traducidos al español, 26.3)

La carpeta `servidor/` tiene los 16 packs que se suben al servidor junto con los de TOPOS: Terralith, Dungeons and Taverns (más DnT Ancient City Overhaul), Incendium, Nullscape, Geophilic, Towers and Towns, End City Better End, dynamiclights y TaTes Inventory Enhancements, además de los packs propios Carreras, MasMobs, Cacería, LunaDeSangre, ExtrasServer y TOPOLANDIA Comandos en Español. Todos están portados a 26.3 (formato 121).

Los packs de terceros tienen sus propias licencias: si el repositorio es público, revisa que permitan redistribuirlos.

## 1. Instalar en un mundo de prueba

1. Crea un mundo de un jugador en 26.3, en creativo y con trucos activados.
2. Copia `dist/topos_core.zip` y `dist/topos_semana1.zip` a la carpeta `datapacks` del mundo, sin descomprimirlos.
3. En el juego escribe `/reload` y después `/datapack list`. Deben aparecer `file/topos_core.zip` y `file/topos_semana1.zip`.
4. Ejecuta `/function topos:admin/diagnostico`. Deben salir "topos_core responde" y "topos_semana1 responde".
5. Si `/function` no autocompleta alguna función, esa función tiene un error. Abre `.minecraft/logs/latest.log`, busca `topos` y reporta esas líneas.

En Aternos los zips se suben a `world/datapacks` con el gestor de archivos. Haz una copia de seguridad antes de subir un pack nuevo.

## 2. Anclas: conectar las construcciones

No hay coordenadas fijas. Párate en el punto exacto y ejecuta la función del ancla. Con `/function topos:admin/ancla/mostrar` ves partículas en cada ancla.

| Función | Dónde ponerla |
|---|---|
| `topos:admin/ancla/puerta_minas` | Frente a la entrada sellada de las Minas. Ahí se entregan las placas (a 4 bloques). |
| `topos:admin/ancla/ascensor` | Sobre una placa de presión junto al ascensor. Ahí se entrega el hierro (a 1,5 bloques). |
| `topos:admin/ancla/oleada` | Centro de la sala del depósito, con 3 bloques libres alrededor. Las oleadas empiezan cuando alguien se acerca a 8 bloques. |
| `topos:admin/ancla/deposito` | Junto a la puerta que se abre al terminar las oleadas. |
| `topos:admin/ancla/arena_capataz` | Centro de la arena del jefe (radio de 25 bloques). |
| `topos:admin/ancla/calderero` | Dónde aparece el Calderero cuando el Campamento esté listo. |
| `topos:admin/ancla/trampa` | Trampa de grava. Puedes poner varias. Necesita 4 bloques de aire encima y se rearma en 2 minutos. |

**Puertas:** tapia las entradas con **barreras**, o con **deepslate reforzado** delante de las barreras para que se vea una pared. Al abrirse, se quitan esos dos bloques a 6 bloques del ancla y no se toca nada más.

## 3. Pruebas

- **Cartógrafo:** `/function topos:admin/npc/cartografo` y clic derecho sobre él. Antes de `/function topos:admin/iniciar_campana` dice "Todavía no es tiempo".
- **Diario:** tecla L, pestaña "La Llave de Topos".
- **Calderero:** `/function topos:admin/npc/calderero` y `/function topos:admin/dar/kit_prueba`. En survival, 4 bloques de cobre oxidado + 1 Esquirla dan 1 Núcleo, y Núcleos + una pieza de netherita dan la pieza de Cobre Cargado.
- **Set de Cobre Cargado:** con las 4 piezas tienes Prisa I y +2 corazones.
- **Rayos:** pon un pararrayos y usa `/function topos:admin/tormenta` (o `/summon lightning_bolt` encima del pararrayos). Deben caer 2 o 3 Esquirlas.
- **Mineros corruptos:** debajo de Y=40, más o menos 1 de cada 3 zombis aparece con pico y casco verde.
- **Placas:** `/function topos:admin/dar/placas`, cambia a survival y entrégalas en la puerta.
- **Hierro:** párate en el ancla del ascensor con lingotes de hierro.
- **Oleadas:** con las Minas abiertas y en survival, entra a la sala.
- **Capataz Hueco:** `/function topos:admin/jefe/capataz`. Tiene 64 de vida por jugador (mínimo 256). Cada 8 s se detiene y golpea en área, cada 20 s invoca mineros, y bajo el 50 % de vida pasa a la fase 2 con derrumbes. Se cancela con `/function topos:admin/jefe/capataz_cancelar`.
- **Estado:** `/function topos:admin/estado`. Para borrar el progreso en el mundo de pruebas: `/function topos:admin/reiniciar_todo`.

## 4. Admin durante la campaña

| Comando | Para qué |
|---|---|
| `/function topos:admin/ayuda` | Lista de funciones en la que puedes hacer clic |
| `/function topos:admin/iniciar_campana` | Día 1: dificultad Normal, keep_inventory activado, título del Acto I |
| `/function topos:admin/objetivo/campamento` | Campamento listo: aparece el Calderero |
| `/function topos:admin/tormenta` | Tormenta de 10 minutos (dos por semana) |
| `/function topos:admin/jefe/capataz` | Inicia el combate del jefe |
| `/function topos:admin/abrir/<puerta>` | Abre una puerta a mano |
| `/function topos:admin/semana2` | Día 8: Hard, sin keep_inventory y activa `topos_semana2` |

## 5. A calibrar

- Cada set cuesta 17 Núcleos, o sea 17 Esquirlas y 68 bloques de cobre oxidado. Un rayo en un pararrayos da 2 o 3 Esquirlas; un tridente con Canalización lanzado al pararrayos en tormenta también cuenta.
- El intercambio de armadura consume la pieza de netherita junto con sus encantamientos.
- MasMobs y LunaDeSangre (packs que ya están en el servidor) suben la dificultad por su cuenta. Se recomienda desactivarlos en la semana 1.
