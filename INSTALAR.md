# Guía de instalación

**Esta guía es para Claude Code**, no para que la siga una persona. El usuario solo te dice *"lee INSTALAR.md y
prepárame el equipo"* y tú haces el resto.

Las skills `sacar-estilo` y `reel-desde-audio` necesitan unos programas gratis que casi nadie tiene instalados. Tú
los compruebas, instalas los que falten y pruebas que funcionan. **El usuario no tiene que saber qué es cada uno**· tú se lo explicas en una frase
cuando haga falta.

Si las skills todavía no están en su carpeta, cópialas primero· las dos carpetas de `skills/` de este repositorio van a
`.claude/skills/`.

## Reglas mientras lo haces

- **Primero comprueba, luego instala.** Nunca reinstales algo que ya funciona.
- **Antes de instalar, dile qué vas a instalar y para qué, en una lista corta, y espera su sí.** Una sola vez para todo
  lo que falte, no programa por programa.
- **Solo desde las fuentes oficiales** (winget en Windows, Homebrew en Mac, pip y npm). Nunca un instalador bajado de
  una web cualquiera.
- Si algo pide la contraseña del equipo o una ventana de permisos de administrador, **avísale de que le va a salir y que
  la acepte él**. Tú no escribes contraseñas.
- Habla en el idioma del usuario y sin jerga· *"el programa que descarga los reels"*, no *"el binario de yt-dlp"*.

## Paso 1 · Ver qué sistema es y qué ya está

Mira si es Windows o Mac. Luego comprueba cada programa

| Programa | Para qué, dicho en llano | Comprobar |
|---|---|---|
| Node.js | Hace funcionar HyperFrames | `node --version` (18 o más) |
| Python | Hace funcionar el transcriptor | `python --version` o `python3 --version` (3.9 o más) |
| FFmpeg | Corta, une y mide el video y el audio | `ffmpeg -version` |
| yt-dlp | Descarga los reels de Instagram y YouTube | `yt-dlp --version` |
| faster-whisper | Pasa el audio a texto con el segundo de cada palabra | `python -c "import faster_whisper"` |
| demucs | Separa la voz de la música y los efectos, para medir el sonido de los reels | `python -c "import demucs"` |
| HyperFrames | Anima y renderiza el reel | `npx -y hyperframes --version` |

Dile al usuario qué tiene y qué falta, en una lista.

## Paso 2 · Instalar lo que falte

**En Windows**, con winget, que ya viene en Windows 10 y 11

```bash
winget install --id OpenJS.NodeJS.LTS --exact --accept-source-agreements --accept-package-agreements
winget install --id Python.Python.3.12 --exact --accept-source-agreements --accept-package-agreements
winget install --id Gyan.FFmpeg --exact --accept-source-agreements --accept-package-agreements
winget install --id yt-dlp.yt-dlp --exact --accept-source-agreements --accept-package-agreements
```

Pon solo las líneas de lo que falte. Si `winget` no existe, pídele que instale *App Installer* desde la Microsoft Store.

**En Mac**, con Homebrew. Si no está (`brew --version`), se instala con la línea de `brew.sh`, y le pedirá la contraseña
del equipo a él.

```bash
brew install node python ffmpeg yt-dlp
```

⚠️ **Después de instalar, la terminal no ve los programas nuevos** hasta que se abre otra. Prueba con una terminal
nueva; si sigue sin verlos, sigue igual con lo de abajo y deja el reinicio para el final.

**Luego el transcriptor y HyperFrames**

```bash
python -m pip install --upgrade faster-whisper yt-dlp
python -m pip install demucs
npx -y hyperframes browser ensure
npx -y hyperframes skills
```

(En Mac, `python3` en vez de `python`.) El segundo instala el separador de voz. El tercero descarga el navegador con el que HyperFrames renderiza. El cuarto
instala las skills de HyperFrames, que `reel-desde-audio` lee antes de animar.

**Ahora, una sola vez, pídele al usuario que cierre Claude Code y lo vuelva a abrir en la misma carpeta** y que te diga
*"sigue con INSTALAR.md"*. Así carga las skills de HyperFrames y la terminal ve los programas nuevos, y no hay que
reiniciar a mitad del primer reel.

## Paso 3 · Probar que funciona

Haz una prueba corta de punta a punta, en una carpeta temporal

1. **Un audio de prueba** de 3 segundos· `ffmpeg -f lavfi -i "sine=frequency=440:duration=3" prueba.wav`
2. **El transcriptor**· `python .claude/skills/sacar-estilo/transcribir.py prueba.wav --modelo tiny` (o en
   `~/.claude/skills/` si se instalaron para todas las carpetas). Tiene que devolver
   un JSON (vacío de palabras, porque es un pitido). La primera vez descarga el modelo, así que tarda un poco más.
3. **HyperFrames**· `npx -y hyperframes doctor`. Tienen que salir bien FFmpeg y Chrome. Lo que diga *optional* no hace
   falta, y por eso es normal que termine con *"Some checks failed"*· si los que fallan son solo opcionales (voz local,
   música local, whisper.cpp), está listo.

Si algo falla, lee el error, arréglalo y vuelve a probar. No le digas que está listo hasta que las tres pasen.

## Paso 4 · Contárselo

Dile en una línea que el equipo está listo, y lo siguiente· *"pásame los links de 2 o 3 reels que te gusten y dime saca
el estilo de estos reels"*. Borra la carpeta temporal de la prueba.

## Lo que ocupa

Unos 3 GB en total (el navegador de HyperFrames, el modelo del transcriptor y el separador de voz, que trae PyTorch,
son lo más pesado). Si el usuario tiene
poco espacio, díselo antes de instalar.
