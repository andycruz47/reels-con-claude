---
name: sacar-estilo
description: Saca el estilo de unos reels o Shorts que le gustan al usuario y lo deja escrito como una skill nueva, para que Claude pueda hacer reels iguales. El usuario solo pega los links (Instagram Reels o YouTube Shorts); Claude los descarga, los parte en fotogramas, los transcribe, mide todo (escenas, personajes, escenarios, colores, cámara, subtítulos, ritmo, música) y escribe la skill del estilo. Úsala cuando el usuario diga "saca el estilo de estos reels", "quiero reels como estos", "copia este estilo", o pegue links de reels o Shorts pidiendo algo parecido.
---

# Sacar el estilo de unos reels

El usuario te pasa los links de 2 o 3 reels que le gustan. Tú los descargas, los miras **de verdad** (fotograma por
fotograma, no por el título) y escribes una skill nueva que describe ese estilo con números. Esa skill es la que luego
usa `reel-desde-audio` para hacer sus reels.

**Lo que se saca es el estilo, no el contenido.** Cómo se ve, cómo se mueve y cómo se cuenta. Nunca se copian los
personajes, el logo, la marca, la música ni los textos del creador. Si el usuario pide copiar un personaje concreto, se
le dice que se puede hacer uno propio con el mismo estilo de dibujo.

## Reglas mientras lo haces

- **Todo lo que escribas en la skill tiene que salir de algo que mediste o viste.** Si no se puede medir, se escribe
  *"no se pudo medir"* y se dice qué hacer, nunca se inventa.
- **Mira las hojas de fotogramas antes de describir nada.** Abrir las imágenes es obligatorio.
- **Una pregunta a la vez**, y solo si de verdad hace falta.
- Habla en el idioma del usuario.

## Paso 0 · Lo que necesitas en la computadora

FFmpeg, yt-dlp, Python con faster-whisper y demucs (el que separa la voz de la música). **Si falta alguno, sigue la guía `INSTALAR.md` del repositorio de estas
skills**, que dice cómo comprobarlos, instalarlos y probarlos. El script `transcribir.py` está junto a esta skill.

## Paso 1 · Comprobar que son del mismo estilo

Pide un nombre corto para el estilo (por ejemplo `cuentos-3d`). Crea

```
estilos/<nombre>/
├── referencias/     los videos descargados
└── medidas/         fotogramas, hojas y transcripciones
```

Si el usuario pasó un solo link, dile que con dos o tres del mismo creador y del mismo tipo sale un patrón mucho más
claro. Si los links son de creadores o estilos muy distintos, avísalo antes de seguir, porque la skill saldría con una
mezcla.

## Paso 2 · Descargar

```bash
yt-dlp -f "bv*[height<=1920]+ba/b" --merge-output-format mp4 \
  -o "estilos/<nombre>/referencias/%(id)s.%(ext)s" --write-info-json "<link>"
```

- **YouTube Shorts** bajan siempre.
- **Instagram** baja sin sesión casi siempre si la cuenta es pública. Si falla con un error de login, **pregúntale al
  usuario** si quiere que uses la sesión de su navegador (`--cookies-from-browser chrome`, o el que use). Si dice que
  no, pídele que descargue el reel él y lo deje en `referencias/`.
- **Tiene que ser el link de cada reel** (`instagram.com/reel/...`), no el del perfil. Con el link del perfil, yt-dlp no
  saca la lista de reels y falla con *Unable to extract data*. Si te pasa un perfil, pídele los links de 2 o 3 reels.
- Antes de seguir, compara las duraciones y las primeras imágenes· **a veces el mismo video está subido a YouTube y a
  Instagram** y parece que son dos referencias cuando es una.

Del `.info.json` apunta el creador, el título, la duración y las vistas.

## Paso 3 · Medir cada referencia

Para cada video (`R` = la ruta del video, `M` = su carpeta en `medidas/`).

**3a · La hoja de fotogramas**, un fotograma por segundo en una cuadrícula, y ábrela

```bash
ffmpeg -i R -vf "fps=1,scale=270:-1,tile=6x<filas>" -frames:v 1 M/hoja.jpg
```

`<filas>` son los segundos del video divididos entre 6, redondeando hacia arriba (39 s → `6x7`; 65 s → `6x11`).

**3b · Los cortes**, para saber cuánto dura cada escena

```bash
ffmpeg -i R -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 | grep pts_time
```

De ahí sacas los segundos de cada corte. Calcula la duración de cada escena, la mediana, la más corta y la más larga.
⚠️ **Si salen menos de tres cortes en un video de más de 20 s, no te lo creas.** Muchos estilos cambian de escena con
un fundido o un movimiento de cámara, y este filtro solo ve los cortes secos. Haz una hoja a 2 fotogramas por segundo
(`fps=2`, con 10 columnas y tantas filas como segundos × 2 ÷ 10, hacia arriba, y `scale=150:-1` para que no pese) y
marca a ojo dónde cambia el escenario o el plano.
Guarda un fotograma de cada escena (`ffmpeg -ss <t> -i R -frames:v 1 M/escena-NN.jpg`) y ábrelos.

**3c · La transcripción**, con el segundo de cada palabra

```bash
python <carpeta de esta skill>/transcribir.py R --idioma <en, es...> > M/transcripcion.json
```

(Con `--modelo large-v3` sale mejor pero tarda más sin tarjeta gráfica.) De ahí sacas cuántas palabras por segundo
habla la voz, cómo empieza (los primeros 3 segundos), dónde está el giro y cómo termina.

**3d · Los colores**

```bash
ffmpeg -i R -vf "fps=1,scale=160:-1,palettegen=max_colors=8" -frames:v 1 M/paleta.png
```

Ábrela y apunta los colores en hexadecimal (fondo, personaje, acentos). **Ignora el `#00FF00`**· lo mete ffmpeg como
color de transparencia, no está en el video. Los colores del personaje se miden mejor con el cuentagotas sobre un
fotograma (el color de un píxel de su ropa, su cara, su pelo).

**3e · El sonido· música y efectos**, que es la mitad del estilo aunque no se vea

```bash
python <carpeta de esta skill>/sonido.py R M/transcripcion.json --salida M/sonido
```

Separa la voz de lo demás y mide·

- **A cuántos dB va la música por debajo de la voz.** ⚠️ No lo midas en los huecos entre palabras ni en la cola· en un
  reel que casi no deja huecos sale mal (salió 7 a 10 dB donde eran 19 a 24). Con la voz separada sale bien.
- **Cada efecto**, con su segundo, lo que dura, la banda y **la palabra que se dice cuando suena**. Abre `espectro.png`·
  notas cortas en horizontal son la melodía, rayas verticales son golpes, bloques anchos arriba son ruidos largos
  (una alarma, un chisporroteo).

Con eso, apunta en la skill·

1. **La música**· qué instrumentos (mira el espectro y escucha la cola), el tempo y si suena seguida o se corta en algún
   momento.
2. **Cada cuánto hay un efecto** y **de qué tipo son**· si suena **lo que dice la historia** (una alarma cuando dice
   *alarma*, un golpe cuando *patea la puerta*, risas cuando *se ríen*) o son **adornos genéricos** (un barrido en cada
   corte, un pop en cada texto). Haz la lista de los literales con su palabra, que es lo que se copia.
3. **Cuándo entran**· mide el desfase entre el efecto y su palabra. Los golpes suelen caer sobre la palabra y los
   sonidos largos empezar medio segundo antes.
4. **Si arranca y termina con un golpe** (lo dice al final del informe).

Si demucs no está instalado y no se puede instalar, mide en los huecos como antes y escribe en *Lo que no se pudo medir*
que el volumen de la música es aproximado.

## Paso 4 · Lo que solo se ve mirando

Con las hojas y los fotogramas de escena abiertos, describe en concreto

- **Personajes**· cuántos, cómo son (proporciones, cabeza, ojos, ropa), en 3D, 2D, dibujo o foto, y si son siempre los
  mismos.
- **Escenarios**· cuántos distintos por video, interiores o exteriores, qué tan detallados.
- **Cámara**· plano fijo, acercamientos lentos, giros, paneos, cortes secos. Cada cuánto se mueve.
- **Transiciones**· corte seco, fundido, barrido, zoom.
- **Subtítulos**· si hay; tamaño (qué parte del ancho ocupa), a qué altura (porcentaje desde arriba), cuántas palabras a
  la vez, mayúsculas o minúsculas, color, borde o sombra, si una palabra se resalta, y la letra más parecida que
  reconozcas.
- **Textos en pantalla** aparte de los subtítulos (títulos, cifras, flechas).
- **Cómo se cuenta**· el gancho, el ritmo de la historia, el cierre.
- **Sonido**· música (tipo y tempo), efectos de sonido y cuándo entran.

## Paso 5 · Escribir la skill del estilo

Crea `.claude/skills/estilo-<nombre>/SKILL.md` en la carpeta del usuario con esta forma

```markdown
---
name: estilo-<nombre>
description: Estilo visual "<nombre>" sacado de <creador> (<links>). La usa reel-desde-audio para hacer reels con este
  estilo. Úsala cuando el usuario pida un reel "con el estilo <nombre>".
---

# Estilo <nombre>

De dónde sale· <links, creador, fecha>. Medido sobre <N> videos.

## En una frase
<cómo es, para alguien que no lo ha visto>

## Formato
Vertical 1080×1920, <fps>. Duración típica <x a y s>.

## Ritmo
Una escena cada <mediana> s (de <min> a <max>). La voz habla a <n> palabras por segundo.

## Personajes
...
## Escenarios
...
## Colores
<hex> fondo · <hex> personaje · <hex> acento ...
## Cámara y transiciones
...
## Subtítulos
Tamaño, altura, palabras a la vez, mayúsculas, color, borde, letra más parecida.
## Cómo se cuenta
Gancho, giro, cierre.
## Sonido
Música <tipo, instrumentos, tempo>, <x> dB por debajo de la voz, seguida o con cortes. Volumen final <LUFS>.
Efectos· uno cada <x> s. Literales de la historia o adornos. Cuándo entran respecto a su palabra. Golpe al empezar y al
terminar, sí o no.
| Lo que dice | Lo que suena | Cuánto dura |
|---|---|---|
| (los efectos literales que mediste, con su palabra) | | |

## Cómo se hacen las imágenes
El texto que se le pide a un generador de imágenes para que salga este estilo, y una hoja de personaje de ejemplo.

## Lo que no se pudo medir
...
(Si las referencias son animación 3D de verdad, apunta aquí que con imágenes fijas se consigue el escenario, la cámara
y lo que entra, pero no los gestos del personaje; se compensa con dos o tres poses por escena.)

## Correcciones
(vacío. Cada vez que un reel no salga igual, se apunta aquí qué se cambió y por qué)
```

Guarda junto a la skill 3 o 4 fotogramas de referencia (`ejemplos/`) para mirarlos cuando haya dudas.

## Paso 6 · Enseñárselo al usuario

Dile en pocas líneas lo que mediste (ritmo, colores, subtítulos, cámara, música) y ábrele el archivo de la skill. **Lo
que no le convenza lo cambia ahí, antes de hacer ningún reel.** Si le preocupa algo que no pudiste medir (la letra
exacta, por ejemplo), dile qué pusiste en su lugar.

Termina diciéndole que ya puede grabar un audio y pedirte *"haz un reel con el estilo <nombre>"*.
