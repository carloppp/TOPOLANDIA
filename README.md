# TOPOS · Datapacks de Topolandia

Campaña cooperativa de 3 semanas para **Minecraft Java 26.3** (formato de datapack 121), vanilla y solo con datapacks. El servidor corre en Aternos y la campaña arranca el **lunes 14 de diciembre de 2026**.

| Pack | Qué trae | Cuándo se activa |
|---|---|---|
| `topos_core` | Cartógrafo, diario de misión, Calderero, armadura de Cobre Cargado, anclas y funciones de admin | Siempre |
| `topos_semana1` | Las Minas Olvidadas (construidas por código), Esquirlas de Rayo, mineros corruptos, trampas, palancas, placas, oleadas, El Fundidor y el Capataz Hueco | Días 1 a 7 |
| `topos_semana2` | Pescadora, armadura de Marea, Perlas Abisales, Señales de la semana 2, Noche de Marea, Marea viva y el Templo Ahogado (alas, Guardián Mohoso, niveles profundos) | Días 8 a 14 (`admin/dia/8` lo activa) |
| `topos_semana3` | Fortaleza de Ceniza, Señor de la Grieta, Forjador y armadura de Ceniza | Día 15 (en desarrollo) |

Versión actual: **0.10.21**.

## Estructura del repositorio

```
generar_datapacks.py   # fuente única: genera todos los packs
minas.py               # escultor de Las Minas Olvidadas (montaña, dungeon, puertas, estatua)
escultor.py            # motor de escultura común de la semana 2 (cavernas, túneles, cáscara, comandos)
templo.py              # El Templo Ahogado: forma de toda la dungeon (bajada, Atrio, alas, Cripta, niveles, Cámara)
templo_exterior.py     # pantano ampliado, calzada, frontón en gradas y torres
herramientas/          # simulador para revisar la mina (vistas, recorrido, fugas, picado entre zonas)
dist/                  # zips listos para subir (topos_core.zip, topos_semana1.zip, topos_semana2.zip)
herramientas/test_semana2.py  # pruebas del generador: python herramientas/test_semana2.py
herramientas/validar_templo.py # fugas y recorrido del Templo
docs/                  # diseño de la campaña y de la mina
servidor/              # datapacks de terceros y propios traducidos al español (26.3)
```

Los packs **no se editan a mano**. Se cambia el generador y se regeneran:

```
pip install numpy pillow
python3 generar_datapacks.py
```

Eso crea `salida/topos_core.zip`, `salida/topos_semana1.zip` y `salida/topos_semana2.zip`. Después se copian a `dist/` y se hace commit.

## Semana 2: preparación del admin (subida del lunes 21)

1. Subir los tres zips de `dist/` y hacer `/reload`. `admin/diagnostico` debe mostrar core, semana1 y semana2 en la misma versión.
2. `admin/dia/8` activa la semana 2 (Hard, sin keep_inventory, `topos_semana2` habilitado).
3. La Pescadora se pone sola en el muelle del estanque del Campamento (`npc/pescadora/al_muelle` la recoloca). La Marea viva no lleva anclas: cada noche busca sola agua honda cerca de un jugador.
4. Pararse en el pantano (donde irá la fachada; la calzada y el pantano quedan al norte) y correr `admin/construir/templo` (mide el suelo solo; tarda un par de minutos). Al terminar, el Diario ya tiene las coordenadas.
5. La entrada del frontón (barreras) y la reja del Atrio quedan cerradas hasta `admin/dia/14`, que las abre.
6. Adentro, el día 14: Atrio → dos alas (media llave cada una) → Cripta del Guardián Mohoso → Raíces → Lodo → Huesos (Pescador Hueco) → Cámara de la Madre. Cada nivel despierta cuando alguien llega a su núcleo: tres oleadas, y al limpiarlo se abre la bajada al siguiente y la reaparición del grupo baja con ellos. En la Cámara, la Madre del Pantano despierta cuando alguien llega al estanque (con Huesos limpio); al caer suelta el Fragmento de Marea.
7. Atajos: `admin/templo/abrir_reja` y `cerrar_reja` (entrada y reja juntas), `admin/templo/reiniciar` (rearma todo), `admin/templo/guardian`, `admin/templo/nivel/<raices|lodo|huesos>/limpiar` y `rearmar`, `admin/jefe/madre` y `madre_cancelar`, `admin/construir/cancelar_<obra>`.

## Las Minas Olvidadas

La mina completa (montaña de la Bocamina, Pozo, Galerías, Capilla, Depósito, Vías, Fosa, Vetas, Puerta Sellada y Arena del Capataz) se construye con comandos alrededor de quien ejecuta:

| Comando | Para qué |
|---|---|
| `/function topos:admin/construir/minas` | Construye la mina con origen en tus pies (unos 40 s) |
| `/function topos:admin/construir/ir` | Te lleva al origen de la mina |
| `/function topos:admin/minas/reiniciar_todo` | Deja la dungeon como nueva: progreso en cero y reconstrucción completa |
| `/function topos:admin/minas/reiniciar` | Solo progreso en cero (puertas, palancas, placas, jefes), sin reconstruir |
| `/function topos:admin/minas/ver_palancas` | Marca las 16 palancas escondidas |
| `/function topos:admin/minas/abrir_<pozo\|capilla\|galerias\|deposito\|fosa\|sellada>` | Abre una puerta (y `cerrar_...`) |
| `/function topos:admin/jefe/capataz` | Despierta al Capataz (se activa solo al entrar al centro de la arena) |

Recorrido: 64 de hierro abren el Pozo; 16 palancas en las Galerías abren la Capilla y su Placa del Norte abre la bajada al Depósito; las oleadas sueltan la Placa del Río, que abre las Vías y la Fosa; El Fundidor suelta la Placa de la Raíz, que abre las Vetas; las 3 placas en los pedestales abren la Arena. El chat avisa quién activa cada palanca y quién obtiene cada placa.

Todo se puede picar salvo la capa exterior de barreras, el marco de cada puerta y la estatua del Capataz.

## Armadura de Cobre Cargado

Los primeros días el Calderero solo cambia cobre oxidado y Esquirlas por Núcleos (farmeo). El **día 3** el admin habilita la armadura:

```
/function topos:admin/habilitar_cobre
```

## Instalar en un mundo de prueba

1. Mundo de un jugador en 26.3 con trucos.
2. Copia `dist/topos_core.zip` y `dist/topos_semana1.zip` a la carpeta `datapacks` del mundo, sin descomprimir, borrando las versiones anteriores.
3. `/reload` y `/function topos:admin/diagnostico`: debe decir la versión actual.
4. Si una función no autocompleta, revisa `.minecraft/logs/latest.log` y busca `topos`.

En Aternos los zips se suben a `world/datapacks`. Haz una copia de seguridad antes de subir un pack nuevo. La ayuda de admin completa está en `/function topos:admin/ayuda`.

## Datapacks del servidor

La carpeta `servidor/` tiene los packs que se suben al servidor junto con los de TOPOS (Terralith, Dungeons and Taverns, Incendium, Nullscape, Geophilic, Towers and Towns, etc.), portados a 26.3. Los packs de terceros tienen sus propias licencias: si el repositorio es público, revisa que permitan redistribuirlos.
