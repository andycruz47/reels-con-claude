---
name: reel-desde-audio
description: Convierte un audio del usuario (su voz contando algo, sin cámara) en un reel vertical animado con un estilo que ya se sacó con sacar-estilo. Transcribe, corta silencios y tomas repetidas, divide la historia en escenas, hace las imágenes con el mismo personaje en todas, las anima con HyperFrames, pone subtítulos y música, y revisa el video terminado antes de entregarlo. Úsala cuando el usuario diga "haz un reel con este audio", "convierte este audio en un reel", "haz un reel con el estilo X", o pase un audio y nombre un estilo.
---

# Un reel a partir de un audio

El usuario graba su voz contando una historia. Tú haces el reel entero con el estilo que te diga, en seis pasos, y
solo le pides su visto bueno en tres momentos· el plan de escenas, la hoja del personaje y el reel terminado.

**Antes de empezar, lee entera la skill del estilo** (`.claude/skills/estilo-<nombre>/SKILL.md`) y abre sus fotogramas
de `ejemplos/`. Si no hay ninguna skill de estilo, dile que primero use `sacar-estilo` con unos reels que le gusten.
Si hay varias y no dijo cuál, pregúntale.

## Reglas mientras lo haces

- **El estilo manda.** Cada decisión (cuánto dura una escena, dónde va el subtítulo, cómo se mueve la cámara) sale de la
  skill del estilo. Si la skill no dice algo, eliges lo más parecido a los ejemplos y lo apuntas para contárselo.
- **Lo que dice el audio es la historia.** No añades datos, frases ni escenas que el audio no cuenta.
- **Cuando algo no sale igual, lo corriges en la skill del estilo**, no solo en este reel. Así el siguiente sale bien.
- Habla en el idioma del usuario.

## Paso 0 · Lo que necesitas en la computadora

FFmpeg, yt-dlp, Python con faster-whisper y HyperFrames. **Si falta alguno, sigue la guía `INSTALAR.md` del
repositorio de estas skills**, que dice cómo comprobarlos, instalarlos y probarlos. Los scripts `transcribir.py` y
`limpiar.py` están junto a esta skill.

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
pregúntale antes de seguir. **Esas correcciones no tocan el audio**· apúntalas (por ejemplo *"el piso eslava"* →
*"el piso es lava"*) y se aplican en los subtítulos del paso 5.

Luego revísalo·

```bash
python <carpeta de esta skill>/limpiar.py audio/original.json audio/original.wav --revisar
```

Lista las frases numeradas y marca con ⚠ las sospechosas· las que **caen en un silencio** (el transcriptor a veces
inventa una frase donde no hay voz), las que tienen **palabras de duración 0** (le robaron los tiempos a otra) y las que
**empiezan igual que la anterior** (posible toma repetida). Una frase inventada suele dejar sin tiempos a la frase real
que viene detrás· si la quitas, esa también se pierde. Para no perderla, conserva su tramo por el audio con `--extra`
(del final del silencio al inicio de la palabra siguiente).

**Antes de decidir qué se quita, pasa también el original por trozos** (`limpiar.py - audio/original.wav --trozos`).
La transcripción entera junta dos tomas en una sola frase (*"Uno de ellos perdió el anillo en el… / Y uno de ellos
perdió su anillo en el mar"* salía como una), y así no se ve que la primera quedó a medias. Por trozos se ve cada toma,
y se elige la última completa; si cae dentro de otra frase, se quita esa frase y se conserva la toma con `--extra`.

## Paso 2 · Cortar silencios y tomas repetidas

- **Tomas repetidas**· si una frase se dijo dos o tres veces (o empezó y se cortó), **se queda la última** completa.
  No siempre van seguidas ni son idénticas· *"Cada una en una isla"* puede ser el arranque fallido de *"Dejaron cada
  una en una isla de un videojuego"* que viene 4 s después, y un bloque de tres frases puede repetirse entero.
- **Silencios**· dentro de una frase se aprietan a unos 0,12 s, y **al final de cada frase queda un respiro corto**, 0,12 s
  más (`--respiro`; 0 lo quita). Sin respiro suena atropellado; con 0,3 s, lento. Ahí caen los cambios de escena.
  Si el usuario quiere más aire en un punto concreto, `--pausa <segundo del original>=<duración>`.
- **Cada corte acaba donde la voz se apaga de verdad**· el script lleva los bordes a silencios de al menos 0,15 s a
  −45 dB. Los huecos más cortos son el cierre de una consonante dentro de la palabra, y cortar ahí se come el final
  (*"muy rápi-"*, *"de bloque en bloq-"*).
- Nunca se corta dentro de una palabra.

El script hace el corte, con fundidos de 20 ms en cada tramo para que no haga clic·

```bash
python <carpeta de esta skill>/limpiar.py audio/original.json audio/original.wav --quitar 3,10,13 --extra 87.0-87.6 --salida audio/limpio.wav
```

`--quitar` son los números de frase que salen (los de `--revisar`) y `--cortar` quita un tramo suelto dentro de una
frase (un arranque fallido). **Vuelve a transcribir el limpio** (`audio/limpio.json`) y compruébalo· tiene que decir
lo mismo que el original, y no puede faltar ninguna frase. **Y luego pásalo por trozos**·

```bash
python <carpeta de esta skill>/limpiar.py - audio/limpio.wav --trozos
```

Transcrito entero, el modelo **esconde las tomas repetidas** (*"Dejaron a Claude… Dejaron a Claude solo"* sale una
sola vez); por trozos aparecen. Si un trozo repite el arranque del siguiente, córtalo con `--cortar` y repite.

## Paso 3 · Dividir la historia en escenas

Con la transcripción del limpio, parte la historia en escenas del largo que dice el estilo (su *Ritmo*). Una escena
cambia cuando cambia la idea, no a mitad de una frase. Escribe `plan.md`

| # | Desde · hasta | Lo que dice | Lo que se ve | Cámara | Qué entra y cuándo | Qué suena |
|---|---|---|---|---|---|---|

- *Lo que se ve*· el personaje, el escenario y la acción, con el estilo de la skill.
- *Qué entra y cuándo*· los objetos o textos que aparecen en el segundo exacto en que se nombran.
- *Qué suena*· **el sonido de lo que cuenta la historia** en esa escena, con la palabra donde cae (*"el mar" → olas*,
  *"se cae el anillo" → tintineo de metal y chapoteo*, *"se rieron" → risas*). Si la skill del estilo dice que sus
  efectos son literales, cada acción o cosa que se nombra y se puede oír lleva el suyo, al ritmo que diga la skill (uno
  cada 1 o 2 segundos, por ejemplo). Los adornos genéricos (barridos, pops) van aparte y no cuentan.
- Reutiliza escenarios. Menos escenarios distintos es más fácil de mantener igual y se parece más a la referencia.

🛑 **Enséñale el plan al usuario y espera su visto bueno.** Es el momento barato de cambiar algo. Dile también cuánto
va a tardar· las imágenes son lo lento, **algo más de un minuto por escena** (un reel de un minuto con 18 escenas son
unos 25 minutos solo en imágenes).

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

Esto crea el proyecto y copia el audio, pero **no lo pone en la composición**· el `<audio>` de la voz lo añades tú en
`index.html`. Si al terminar dice *"Restart your AI agent"*, no hace falta· las skills de HyperFrames ya se instalaron
con el `INSTALAR.md`. **Léelas antes de escribir la composición** (la skill `hyperframes`).
Los tiempos de cada palabra salen de `audio/limpio.json`, la transcripción del paso 2. Luego, en `reel/`

- Cada escena es su imagen ocupando la pantalla, con el movimiento de cámara del estilo (acercamiento lento, paneo,
  giro), de su segundo de inicio a su segundo de fin según el plan. **El cambio de escena cae en un silencio real**
  (medido con `silencedetect` sobre el audio limpio, no con los tiempos de la transcripción, que se desfasan), y si
  lleva fundido, el fundido entero (unos 0,18 s) cabe en ese silencio· si empieza mientras aún se habla, la escena
  siguiente aparece sobre la frase anterior. Donde no cabe, corte seco. El subtítulo se va cuando empieza el fundido.
- Los objetos, los textos y los efectos que entran **se anclan al inicio real de su palabra en `audio/limpio.json`**,
  buscándola por su texto. Nunca a un segundo del plan pasado de un audio a otro por regla de tres· si el audio se
  volvió a cortar después del plan, esa cuenta se desfasa hasta medio segundo dentro de una frase, y se nota (el
  usuario lo oye como *"no está sincronizado con lo que digo"*).
- Las transiciones son las del estilo.
- **Subtítulos** sincronizados palabra por palabra, con el tamaño, la altura, las palabras a la vez, el color y la letra
  de la skill, y con las correcciones del paso 1. Para agruparlos, en este orden·
  1. **Pega cada palabra corta a la que viene detrás** (*y, que, en, la, de, a, el, un, una, con, se, su, lo…*), así
     ninguna queda sola ni al final de un grupo.
  2. **Junta dos de esas unidades** si suman 3 palabras o menos, no hay coma ni punto entre ellas y ninguna palabra es
     larga (más de 8 letras); las largas van solas.
  3. **Nunca juntes palabras de dos frases o de dos escenas**.
  4. **Lee los grupos seguidos en voz alta** antes de renderizar· si uno parte una expresión (*"el piso | es lava"*),
     muévelo a mano.
- Lo que entra encima de la escena (un número, un texto) **no tapa la cara del personaje**· su altura se decide
  **escena por escena** mirando la imagen, no una altura fija para todo el reel. Y lo mismo el subtítulo· en la escena
  donde la cara cae a la altura del subtítulo (un personaje tumbado, un primer plano bajo), súbelo por encima de ella.
  Un número que entra con una escena se quita antes de que empiece la siguiente.
- **Efectos de sonido, en dos capas**, como diga la sección *Sonido* de la skill del estilo·
  1. **Los de la historia**, los de la columna *Qué suena* del plan. Son los que hacen que se parezca· un reel con solo
     barridos y pops suena a plantilla aunque tenga los mismos efectos por segundo que la referencia. Cuándo entran·
     **un golpe cae sobre su palabra** (±0,2 s) y **un sonido largo** (una alarma, olas, un chisporroteo) **empieza
     medio segundo antes** y dura lo que la acción. Si la skill lo dice, **un golpe en el primer fotograma y otro en la
     última frase**. De dónde salen· de la misma biblioteca que la música (si es Epidemic Sound con su conector, se
     buscan por nombre, *"waves"*, *"coin drop"*, *"crowd laugh"*, y se bajan); si no hay, de los efectos de sonido
     gratis de Pixabay, que el usuario baja con la lista de nombres que le das y deja en `reel/assets/`.
  2. **Los adornos**, un *whoosh* en el cambio de escena (que arranque 0,1 s antes del corte), un *pop* cuando entra un
     objeto o un número, *tics* si un número sube. Salen gratis de la biblioteca que trae HyperFrames (21 efectos de
     Pixabay, uso comercial libre)·
     `npx hyperframes media-use resolve --type sfx --intent whoosh-short --local-only -p reel` (también `pop`,
     `key-press`, `click`, `chime`, `sparkle`, `ping`, `impact-bass-1`, `riser`). ⚠️ Sin `--local-only`, si el
     equipo tiene sesión de HeyGen, los saca de HeyGen y el que no la tiene no podrá repetirlo.

  Cada efecto es un `<audio>` con su `data-start` y su `data-volume`. **Un efecto no puede tapar una palabra**· los que
  caen mientras se habla van por debajo de la voz (0,3 a 0,5), y los fuertes, en un hueco o en el remate. Corta los
  largos con `data-duration` para que no se coman la escena siguiente.
- **Música**· **pregúntale al usuario de dónde la saca**, una sola vez, y apunta su respuesta en la skill del estilo para
  no volver a preguntar. Cada uno tiene la suya· una biblioteca de pago con la que ya trabaja (Epidemic Sound, Artlist;
  si tienes su conector, la buscas y la bajas tú), una pista que ya tiene en la computadora, o una gratis de la
  Biblioteca de audio de YouTube o de la música de Pixabay que él baja y deja en la carpeta del reel (bajarla sola desde
  la terminal no funciona· Freesound y Openverse la bloquean). **Nunca la de las referencias.** Pídela con el carácter
  que dice la skill del estilo (tipo, instrumentos, tempo). Va por debajo de la voz a los dB que diga la skill· mídelo
  en el render con `python <sacar-estilo>/sonido.py reel/final.mp4 audio/limpio.json --salida reel/sonido`, que da la
  misma medida que se sacó de las referencias, y ajusta el volumen si no cuadra. Sin música, el reel se entrega igual y se le dice.

```bash
npx hyperframes check
npx hyperframes render -o reel/render.mp4 --workers 2
```

`--workers 2` es para equipos de 16 GB o menos· sin él abre muchos navegadores a la vez y el render se puede caer por
falta de memoria. Antes de renderizar, cierra lo pesado (Docker, editores de video, muchas pestañas). Un reel de un
minuto tarda unos 2 minutos.

## Paso 6 · Revisar el video terminado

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
- **Abre la hoja y mírala aunque lo de arriba salga limpio**· es lo único que ve un texto encima de una cara, un
  tachado desplazado o un personaje que cambió. Compárala con los ejemplos del estilo.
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
