---
name: reel-desde-audio
description: Convierte un audio del usuario (su voz contando algo, sin cámara) en un reel vertical animado con un estilo que ya se sacó con sacar-estilo. Transcribe, corta silencios y tomas repetidas, divide la historia en escenas, hace las imágenes con el mismo personaje en todas, las anima con HyperFrames, pone subtítulos y música, y revisa el video terminado antes de entregarlo. Úsala cuando el usuario diga "haz un reel con este audio", "convierte este audio en un reel", "haz un reel con el estilo X", o pase un audio y nombre un estilo.
---

# Un reel a partir de un audio

El usuario graba su voz contando una historia. Tú haces el reel entero con el estilo que te diga, en seis pasos, y
solo le pides su visto bueno en dos momentos· el plan de escenas y el reel terminado.

**Antes de empezar, lee entera la skill del estilo** (`.claude/skills/estilo-<nombre>/SKILL.md`) y abre sus fotogramas
de `ejemplos/`. Si no hay ninguna skill de estilo, dile que primero use `sacar-estilo` con unos reels que le gusten.
Si hay varias y no dijo cuál, pregúntale.

## Reglas mientras lo haces

- **El estilo manda.** Cada decisión (cuánto dura una escena, dónde va el subtítulo, cómo se mueve la cámara) sale de la
  skill del estilo. Si la skill no dice algo, eliges lo más parecido a los ejemplos y lo apuntas para contárselo.
- **Lo que dice el audio es la historia.** No añades datos, frases ni escenas que el audio no cuenta.
- **Revisas el video terminado, no el plan.** Que el código no dé errores no quiere decir que el video se vea bien.
- **Cuando algo no sale igual, lo corriges en la skill del estilo**, no solo en este reel. Así el siguiente sale bien.
- Habla en el idioma del usuario.

## Paso 0 · Lo que necesitas en la computadora

FFmpeg, yt-dlp, Python con faster-whisper y HyperFrames. **Si falta alguno, sigue la guía `INSTALAR.md` del repositorio de estas skills**, que dice cómo comprobarlos,
instalarlos y probarlos. El script
`transcribir.py` está junto a esta skill.

Para las imágenes, un generador de imágenes· si tienes el navegador conectado (Claude in Chrome) y el usuario tiene
ChatGPT abierto, las pides tú ahí; si no, le das a él los textos para pedirlas y esperas a que las guarde.

Crea la carpeta del reel

```
reels/<AAAA-MM-DD>-<nombre-corto>/
├── audio/        el original y el limpio
├── imagenes/     las del generador
├── plan.md       las escenas
└── reel/         el proyecto de HyperFrames
```

## Paso 1 · Transcribir

```bash
python <carpeta de esta skill>/transcribir.py audio/original.wav --idioma <idioma> --modelo large-v3 > audio/original.json
```

Léelo entero y compáralo con lo que el usuario quería decir. Si hay palabras que se oyen mal o datos que suenan raros,
pregúntale antes de seguir.

## Paso 2 · Cortar silencios y tomas repetidas

- **Tomas repetidas**· si una frase se dijo dos o tres veces seguidas (o empezó y se cortó), **se queda la última**
  completa. Se reconocen comparando las frases seguidas de la transcripción.
- **Silencios**· los que pasan de 0,17 s se recortan dejando 0,10 s, para que no suene a robot. **El final del audio es
  donde más se aprieta**, porque es donde más se nota un silencio.
- Nunca se corta dentro de una palabra· cada corte cae en un tramo sin voz (por debajo de −35 dB) y deja un margen de
  unos 0,1 s.

Arma `audio/limpio.wav` con ffmpeg (`atrim` y `concat`, con fundidos de 20 ms en cada corte para que no haga clic).
**Vuelve a transcribir el limpio** (`audio/limpio.json`) y compruébalo· tiene que decir lo mismo que el original sin repetir nada, y no puede
faltar ninguna frase.

## Paso 3 · Dividir la historia en escenas

Con la transcripción del limpio, parte la historia en escenas del largo que dice el estilo (su *Ritmo*). Una escena
cambia cuando cambia la idea, no a mitad de una frase. Escribe `plan.md`

| # | Desde · hasta | Lo que dice | Lo que se ve | Cámara | Qué entra y cuándo |
|---|---|---|---|---|---|

- *Lo que se ve*· el personaje, el escenario y la acción, con el estilo de la skill.
- *Qué entra y cuándo*· los objetos o textos que aparecen en el segundo exacto en que se nombran.
- Reutiliza escenarios. Menos escenarios distintos es más fácil de mantener igual y se parece más a la referencia.

🛑 **Enséñale el plan al usuario y espera su visto bueno.** Es el momento barato de cambiar algo.

## Paso 4 · Hacer las imágenes

1. **Primero la hoja del personaje**· el personaje de frente, de perfil y de espaldas, en el estilo de la skill, sobre
   fondo liso. Esa imagen es la referencia de todas las demás.
   ⚠️ **Adjunta 2 o 3 fotogramas de las referencias** (los de `ejemplos/` del estilo) **como guía de dibujo**, diciendo
   que es solo para el estilo y que el personaje es otro. Con solo el texto, el generador dibuja un muñeco genérico que
   no se parece. Para que el personaje sea del usuario y no un calco, cámbiale algo que se vea (el color del cuerpo, un
   logo en el pecho). Enséñale la hoja al usuario antes de pasar a las escenas.
2. **Luego cada escena**, en vertical 9:16, **adjuntando siempre la hoja del personaje** y pidiendo que sea el mismo.
   Usa el texto de *Cómo se hacen las imágenes* de la skill del estilo.
3. Guarda cada una como `imagenes/escena-NN.png`.
4. **Ábrelas todas juntas y compáralas.** Si el personaje cambió de cara, de ropa o de colores, esa se pide otra vez.
   Si un objeto que tiene que entrar animado ya está pintado en la escena, pide la escena sin él y el objeto aparte.
5. **Para cambiar algo en una imagen ya hecha** (un logo, un color), pídelo como edición en el mismo chat, adjuntando la
   imagen y diciendo *"mantén todo exactamente igual, solo cambia X"*. Rehacerla desde cero cambia todo lo demás.

## Paso 5 · Animar

```bash
npx hyperframes init reel --audio audio/limpio.wav --resolution portrait --skip-transcribe --non-interactive
```

Esto crea el proyecto con el audio e instala las skills de HyperFrames. **Léelas antes de escribir la composición.**
Los tiempos de cada palabra salen de `audio/limpio.json`, la transcripción del paso 2. Luego, en `reel/`

- Cada escena es su imagen ocupando la pantalla, con el movimiento de cámara del estilo (acercamiento lento, paneo,
  giro), de su segundo de inicio a su segundo de fin según el plan.
- Los objetos y textos que entran lo hacen **en el segundo en que se nombran**, sacado de la transcripción.
- Las transiciones son las del estilo.
- **Subtítulos** sincronizados palabra por palabra, con el tamaño, la altura, las palabras a la vez, el color y la letra
  de la skill. Al agrupar de a dos palabras· **nunca juntes palabras de dos frases o de dos escenas** (corta en cada
  coma, punto o cambio de escena), **nunca termines un grupo en una palabra corta** (*y, que, en, la, de, a…*), que pasa
  al grupo siguiente, y deja solas las palabras largas.
- Lo que entra encima de la escena (un número, un texto) **no tapa la cara del personaje**· ponlo arriba de su cabeza.
- **Efectos de sonido, pegados a lo que pasa en pantalla**, nunca todos al final· un *whoosh* en cada cambio de escena
  (que arranque 0,1 s antes del corte), un *pop* cuando entra un objeto o un número, *tics* si un número sube, y un
  brillo o un golpe en el remate. Salen gratis y sin cuenta de la biblioteca que trae HyperFrames (21 efectos de
  Pixabay, uso comercial libre)·
  `npx hyperframes media-use resolve --type sfx --intent whoosh-short --local-only -p reel` (también `pop`,
  `key-press`, `click`, `chime`, `sparkle`, `ping`, `impact-bass-1`, `riser`). Cada uno es un `<audio>` con su
  `data-start` y un `data-volume` de 0,35 a 0,6, por debajo de la voz. ⚠️ Sin `--local-only`, si el equipo tiene sesión
  de HeyGen, los saca de HeyGen y el que no la tiene no podrá repetirlo.
- **Música**· **pregúntale al usuario de dónde la saca**, una sola vez, y apunta su respuesta en la skill del estilo para
  no volver a preguntar. Cada uno tiene la suya· una biblioteca de pago con la que ya trabaja (Epidemic Sound, Artlist;
  si tienes su conector, la buscas y la bajas tú), una pista que ya tiene en la computadora, o una gratis de la
  Biblioteca de audio de YouTube o de la música de Pixabay que él baja y deja en la carpeta del reel (bajarla sola desde
  la terminal no funciona· Freesound y Openverse la bloquean). **Nunca la de las referencias.** Pídela con el carácter
  que dice la skill del estilo (tipo, instrumentos, tempo). Va por debajo de la voz a lo que diga la skill, y baja cuando
  habla. Sin música, el reel se entrega igual y se le dice.

```bash
npx hyperframes check
npx hyperframes render -o reel/render.mp4
```

## Paso 6 · Revisar el video terminado

Sobre `reel/render.mp4`, no sobre el plan.

```bash
ffmpeg -i reel/render.mp4 -vf "blackdetect=d=0.1:pix_th=0.05" -an -f null - 2>&1 | grep black_start
ffmpeg -i reel/render.mp4 -vf "freezedetect=n=0.003:d=2" -an -f null - 2>&1 | grep freeze_start
ffmpeg -i reel/render.mp4 -af silencedetect=n=-40dB:d=0.6 -vn -f null - 2>&1 | grep silence_start
ffmpeg -i reel/render.mp4 -af ebur128 -f null - 2>&1 | grep -A1 "Integrated"
ffmpeg -i reel/render.mp4 -vf "fps=1,scale=270:-1,tile=6x6" -frames:v 1 reel/hoja.jpg
```

- **Ningún fotograma en negro** ni imagen congelada que no esté en el plan.
- **Ningún silencio** de más de medio segundo.
- **El volumen final** cerca de −14 LUFS (el que usan Instagram y YouTube). El render de HyperFrames sale más bajo (unos
  −20); se sube con `ffmpeg -i reel/render.mp4 -af loudnorm=I=-14:TP=-1:LRA=11 -c:v copy -c:a aac -b:a 192k reel/final.mp4`
  y lo que se entrega es `final.mp4`.
- **Abre la hoja** y compárala con los ejemplos del estilo. Mira que los subtítulos no tapen la cara del personaje y que
  el personaje sea el mismo en todas las escenas.
- **Ponlo al lado de una referencia**, en una sola imagen o video, para que el usuario lo compare

```bash
ffmpeg -i reel/render.mp4 -i <referencia> -filter_complex "[0:v]scale=540:960[a];[1:v]scale=540:960[b];[a][b]hstack" \
  -t 15 -an reel/lado-a-lado.mp4
```

Si algo falla, lo arreglas y vuelves a renderizar antes de enseñárselo.

## Entregar y corregir

Dale el reel, el lado a lado y lo que no salió como en la referencia (dilo tú antes de que lo encuentre él).

Si te dice que algo no cuadra· **arréglalo en la skill del estilo**, apúntalo en su sección *Correcciones* con la fecha
y el porqué, y luego rehaz el reel con la skill ya corregida.
