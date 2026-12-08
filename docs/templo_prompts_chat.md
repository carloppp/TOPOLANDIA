# El Templo Ahogado · prompts para diseñar con ChatGPT

Pegar primero el **contexto** y después cada prompt por separado, uno por imagen.
Al final, pedirle a ChatGPT la **lista de bloques** de cada imagen para pasársela a Claude.

---

## 0. Contexto (pegar una sola vez al inicio)

```
Voy a diseñar una dungeon para Minecraft Java Edition (vanilla, sin mods ni texturas nuevas).
Todas las imágenes deben verse como capturas reales de Minecraft: bloques cúbicos de 1x1,
texturas vanilla, iluminación del juego, sin elementos que no existan en Minecraft.

La dungeon se llama "El Templo Ahogado". Es un templo antiguo hundido en un pantano,
tomado por la corrupción. Paleta de bloques: ladrillos de barro, ladrillos de piedra musgosos,
prismarina oscura, raíces y madera de mangle, lodo, linternas de mar, faroles de alma,
cadenas, enredaderas, hojas de mangle, agua turbia y algo de sculk en lo más profundo.
Ambiente: oscuro, húmedo, verde azulado, con niebla. Debe sentirse más peligroso que una
mina pero sin ser del Nether.

Recorrido (de la entrada al fondo):
1. Atrio inundado (se entra nadando)
2. Galería de antorchas (puertas de "agua negra" que se abren al prender braseros)
3. Dos alas paralelas: el Ala Hundida (bajo el agua) y el Ala Seca (telarañas, balcones con brujas)
4. Cripta del Guardián Mohoso (minijefe; la puerta se abre con dos mitades de una llave)
5. Cámara de la Madre del Pantano (arena del jefe final de la semana)

No me des todavía las imágenes; confirma que entendiste y espera mis prompts.
```

---

## 1. Vista general (corte lateral)

```
Imagen 1: corte lateral del Templo Ahogado completo, como una maqueta cortada a la mitad.
Arriba el pantano con árboles de mangle y el agua; debajo, el templo bajando en niveles:
el Atrio inundado justo bajo la superficie, la Galería de antorchas, las dos alas a los lados
(la izquierda llena de agua, la derecha seca), la Cripta al centro y la Cámara de la Madre
abajo del todo. Rotula cada zona con su nombre. Formato horizontal 16:9.
```

## 2. Entrada y marea

```
Imagen 2: la entrada del Templo vista desde el pantano, de día nublado. Un frontón de
ladrillos de barro y prismarina oscura medio hundido; el agua tapa la puerta. A los lados,
tres "focos de corrupción" lejanos (uno con raíces, uno con lodo, uno con huesos) unidos al
templo por líneas de partículas verdes. Muestra con una marca en la piedra los tres niveles
a los que baja la marea.
```

## 3. Atrio inundado

```
Imagen 3: el Atrio inundado visto desde dentro, nadando. Columnas de ladrillo musgoso,
linternas de mar en el piso, algas, cofres hundidos entre raíces de mangle y ahogados
acechando. Una salida hacia arriba con burbujas que lleva a la Galería.
```

## 4. Galería de antorchas

```
Imagen 4: un pasillo largo y seco de ladrillo de piedra musgoso con braseros (fogatas de
alma apagadas) a los lados de cada puerta. Las puertas son cortinas de "agua negra":
bloques oscuros que se ven como una cascada sucia. Un jugador prende un brasero y la
puerta de al lado se abre. Faroles de alma colgando con cadenas.
```

## 5. Ala Hundida

```
Imagen 5: el Ala Hundida, totalmente bajo el agua. Corrientes marcadas con burbujas
que empujan, un pasillo de columnas de burbujas que jala hacia abajo, prismarina oscura,
cofres entre las raíces y al fondo un pedestal con la mitad izquierda de una llave
de cobre oxidado.
```

## 6. Ala Seca

```
Imagen 6: el Ala Seca. Pasillos de ladrillo de barro con telarañas, balcones de madera de
mangle donde hay brujas, partes del piso de lodo que se hunden. Al fondo un pedestal con
la mitad derecha de la llave. Luz de velas y faroles.
```

## 7. Cripta del Guardián Mohoso

```
Imagen 7: la Cripta. Sala circular con sarcófagos de piedra musgosa y musgo en todo el
piso. En el centro, una puerta con dos ranuras donde encajan las dos mitades de la llave.
Despierta el Guardián Mohoso: un zombi grande cubierto de musgo y enredaderas, con
armadura de cobre oxidado y una cadena.
```

## 8. Cámara de la Madre del Pantano

```
Imagen 8: la arena del jefe, unos 41x41 bloques. Piso de lodo y ladrillos de barro,
un estanque central con raíces de mangle, cuatro calderos burbujeantes en las esquinas,
balcones de mangle alrededor y el techo cubierto de hojas y enredaderas. En el centro,
la Madre del Pantano: una bruja enorme con un vestido de hojas y raíces, y tres
copias translúcidas de ella detrás (su tercera fase).
```

---

## 9. Para pasárselo a Claude (al final)

```
Por cada imagen, dame en una tabla:
- medidas aproximadas en bloques (ancho x largo x alto)
- lista de bloques de Minecraft Java con su id (minecraft:...) y para qué se usan
- dónde van cofres, braseros, pedestales, puertas y por dónde entran los enemigos
Sin texto extra, solo las tablas.
```
