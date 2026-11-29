# Que Claude edite tus reels con tu estilo

Estas son las skills del video **Cómo hacer reels animados con Claude, de verdad**. Con ellas eliges unos reels que te gustan,
Claude saca su estilo y lo deja escrito, y después convierte tu audio en un reel con ese estilo. Sin cara y sin cámara.

La idea de fondo es una sola. **El estilo lo eliges tú, Claude solo lo mide y lo deja escrito.** Y cada vez que algo
no sale igual, se corrige en la skill, así el siguiente reel sale mejor.

## Qué trae

| Skill | Qué hace |
|---|---|
| `sacar-estilo` | Le pasas los links de 2 o 3 reels de Instagram o Shorts de YouTube que te gustan. Los descarga, los mira fotograma por fotograma, los transcribe y escribe una skill nueva con ese estilo |
| `reel-desde-audio` | Le pasas un audio tuyo contando algo. Lo transcribe, corta los silencios y las frases repetidas, divide la historia en escenas, hace las imágenes, las anima, pone subtítulos y música, y revisa el video antes de dártelo |

## Lo que necesitas

- **Claude Code**, con el plan Pro como mínimo.
- **ChatGPT**, con la versión gratis basta, para las imágenes.
- Unos 3 GB libres en tu computadora, con Windows o Mac.

Lo demás (HyperFrames para animar, FFmpeg, yt-dlp para descargar, el transcriptor y el separador de voz) es gratis y no tienes que
instalarlo tú. Claude lee `INSTALAR.md`, revisa qué te falta y lo instala, pidiéndote permiso antes.

## Cómo se instala

La forma fácil es pedírselo a Claude Code. Ábrelo en una carpeta para tus reels y dile

```
Instala las skills de este repositorio y prepárame el equipo siguiendo su INSTALAR.md.
https://github.com/andycruz47/reels-con-claude
```

Si prefieres hacerlo a mano, copia las dos carpetas de `skills/` en `.claude/skills/` dentro de tu carpeta (o en
`~/.claude/skills/` para tenerlas en todas), y luego dile *"lee INSTALAR.md y prepárame el equipo"*.

## Cómo se usa

1. Busca 2 o 3 reels **del mismo estilo** que te gusten y dile *"saca el estilo de estos reels"* con sus links.
2. Revisa la skill que escribe. Lo que no te convenza lo cambias ahí.
3. Graba un audio contando algo y dile *"haz un reel con este audio y el estilo X"*.
4. Aprueba el plan de escenas y la hoja del personaje, y al final mira el reel al lado de la referencia.
5. Si algo no cuadra, díselo. Lo corrige en la skill del estilo y el siguiente ya sale mejor.

El estilo es lo que copias, no el contenido. Los personajes, la marca y la música de otro creador no se copian.

## Licencia

MIT. Úsalas, cámbialas y compártelas como quieras.
