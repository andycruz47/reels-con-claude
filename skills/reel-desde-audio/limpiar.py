"""Quita tomas repetidas y aprieta silencios de un audio, a partir de su transcripción.

Primero se revisa (lista las frases numeradas y avisa de las sospechosas):

    python limpiar.py audio/original.json audio/original.wav --revisar

Luego se corta, diciendo qué frases se quitan (sus números) y, si hace falta, tramos que se conservan por el audio:

    python limpiar.py audio/original.json audio/original.wav --quitar 3,10,13 --extra 87.0-87.6 --salida audio/limpio.wav

Cada palabra que se queda se toma con 0,04 s antes y 0,08 s después; dos palabras con menos de 0,10 s de hueco entre
sus márgenes van juntas, así un silencio largo queda en unos 0,12 s. Cada tramo lleva fundidos de 20 ms para que no
haga clic. Necesita ffmpeg.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def silencios(wav, d=0.4, n=-35):
    """Tramos por debajo de n dB de más de d segundos, según ffmpeg."""
    r = subprocess.run(["ffmpeg", "-i", str(wav), "-af", f"silencedetect=n={n}dB:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    ini = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r.stderr)]
    fin = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r.stderr)]
    return list(zip(ini, fin))


def trozos(wav):
    """Parte el audio en cada pausa y transcribe cada trozo solo. Transcrito entero, el modelo junta dos tomas seguidas
    en una (*"Dejaron a Claude… Dejaron a Claude solo"* sale una vez, con una palabra que dura 1,9 s); por trozos no."""
    from faster_whisper import WhisperModel
    from faster_whisper.audio import decode_audio
    r = subprocess.run(["ffmpeg", "-i", str(wav), "-af", "silencedetect=n=-35dB:d=0.07", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    ini = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r.stderr)]
    fin = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r.stderr)]
    audio = decode_audio(str(wav), sampling_rate=16000)
    dur = len(audio) / 16000
    habla, t = [], 0.0
    for s0, s1 in zip(ini, fin):
        if s0 - t > 0.15:
            habla.append((t, s0))
        t = s1
    if dur - t > 0.15:
        habla.append((t, dur))
    try:
        m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    except Exception:
        m = WhisperModel("large-v3", device="cpu", compute_type="int8")
    for s0, s1 in habla:
        seg = audio[int(max(0, s0 - 0.05) * 16000):int((s1 + 0.05) * 16000)]
        s, _ = m.transcribe(seg, language="es", condition_on_previous_text=False)
        print(f"{s0:7.2f}-{s1:7.2f}  " + " ".join(x.text.strip() for x in s))
    print("Busca un trozo que empiece igual que el siguiente (*Invent… / Inventó el piso*). Un trozo de menos de 0,3 s "
          "que sale como palabra suelta (*¿ves?*, *¿qué es?*, *¡Gracias!*) puede ser una respiración o **la cola de una "
          "toma descartada** (*-ques* de *bloques*)· mira su volumen (por encima de -30 dB es voz) y, si es voz, córtalo.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("json")
    p.add_argument("wav")
    p.add_argument("--revisar", action="store_true")
    p.add_argument("--trozos", action="store_true",
                   help="transcribe cada trozo entre pausas por separado (sobre el audio limpio) para ver tomas escondidas")
    p.add_argument("--quitar", default="", help="números de frase a quitar, separados por comas")
    p.add_argument("--extra", default="", help="tramos a conservar por el audio, 'ini-fin,ini-fin' en segundos")
    p.add_argument("--cortar", default="", help="tramos a quitar aunque estén dentro de una frase, 'ini-fin,ini-fin'")
    p.add_argument("--respiro", type=float, default=0.12,
                   help="silencio extra al final de cada frase (tras . ? !), en segundos. 0 para quitarlo")
    p.add_argument("--pausa", default="",
                   help="pausas más largas en puntos concretos del original, 'segundo=duración,…' (la del tramo que acaba ahí)")
    p.add_argument("--salida", default="audio/limpio.wav")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.trozos:
        trozos(a.wav)
        return
    d = json.load(open(a.json, encoding="utf-8"))
    frases, pal = d["frases"], d["palabras"]

    if a.revisar:
        sil = silencios(a.wav)
        for i, f in enumerate(frases):
            avisos = []
            dentro = [w for w in pal if f["inicio"] - 0.05 <= w["inicio"] < f["fin"] + 0.05]
            if sum(1 for w in dentro if w["fin"] - w["inicio"] < 0.02) >= 3:
                avisos.append("varias palabras de duración 0, tiempos aplastados")
            for s0, s1 in sil:
                if s0 <= f["inicio"] and f["fin"] <= s1 + 0.3:
                    avisos.append("cae en un silencio, probablemente inventada")
            if i and frases[i - 1]["texto"].split()[:2] == f["texto"].split()[:2]:
                avisos.append("empieza igual que la anterior, posible toma repetida")
            for w in dentro:
                if w["fin"] - w["inicio"] > 0.9:
                    avisos.append(f"'{w['palabra']}' dura {w['fin'] - w['inicio']:.1f} s, puede esconder una toma repetida; "
                                  f"transcribe ese trozo suelto")
            print(f"{i:3d}  {f['inicio']:7.2f}-{f['fin']:7.2f}  {f['texto']}" + ("   ⚠ " + "; ".join(avisos) if avisos else ""))
        return

    quitar = {int(x) for x in a.quitar.split(",") if x.strip()}
    keep = [f for i, f in enumerate(frases) if i not in quitar]
    # cada palabra es de UNA frase, la última que empieza antes que ella (si no, la primera palabra de una toma que se
    # quita cuenta también como final de la anterior y se cuela)
    def frase_de(w):
        cand = [i for i, f in enumerate(frases) if f["inicio"] - 0.05 <= w["inicio"]]
        return cand[-1] if cand else 0
    palabras = [w for w in pal if frase_de(w) not in quitar]
    segs = [[w["inicio"] - 0.04, w["fin"] + 0.08] for w in palabras]
    for t in a.extra.split(","):
        if t.strip():
            x, y = t.split("-")
            segs.append([float(x), float(y)])
    for t in a.cortar.split(","):
        if t.strip():
            x, y = map(float, t.split("-"))
            nuevos = []
            for s0, s1 in segs:
                if s1 <= x or s0 >= y:
                    nuevos.append([s0, s1])
                else:
                    if s0 < x:
                        nuevos.append([s0, x])
                    if s1 > y:
                        nuevos.append([y, s1])
            segs = nuevos
    # cada borde se lleva al silencio real· el transcriptor da finales de palabra hasta 0,3 s antes de tiempo y el corte
    # se comería la cola (*"de bloque en bloq-"*). El final va hasta donde empieza el silencio siguiente, el inicio
    # hasta donde acaba el anterior, con 0,03 s de margen dentro del silencio.
    # Tope· nunca más allá de donde empieza la palabra siguiente (o acaba la anterior), aunque sea de una toma que se
    # quita; si no, el corte arrastra el arranque de la toma descartada (*"Se puso a jugar. Inventó el…"*).
    # solo silencios de 0,15 s o más· los más cortos son el cierre de una consonante dentro de la palabra (la *d* de
    # *rápido*, la *q* de *bloque*), y cortar ahí se come el final (*"muy rápi-"*)
    sil = silencios(a.wav, d=0.15, n=-45)  # a -45 dB, para no dejar fuera el final suave de una palabra
    inicios = sorted(w["inicio"] for w in pal)
    finales_pal = sorted(w["fin"] for w in pal)
    def al_silencio(s0, s1):
        tope_fin = min([t for t in inicios if t > s1 - 0.08 + 0.01] + [s1 + 0.35]) + 0.05
        tope_ini = max([t for t in finales_pal if t < s0 + 0.04 - 0.01] + [s0 - 0.3]) - 0.05
        fin = [x0 for x0, _ in sil if s1 - 0.1 <= x0 <= min(s1 + 0.35, tope_fin)]
        ini = [x1 for _, x1 in sil if max(s0 - 0.3, tope_ini) <= x1 <= s0 + 0.1]
        return [max(ini) - 0.03 if ini else s0, min(fin) + 0.05 if fin else s1]
    segs = [al_silencio(s0, s1) for s0, s1 in segs]
    segs.sort()
    fus = []
    for s0, s1 in segs:
        if fus and s0 - fus[-1][1] < 0.10:
            fus[-1][1] = max(fus[-1][1], s1)
        else:
            fus.append([max(0.0, s0), s1])
    # respiro· donde un tramo termina en final de frase, se le añade silencio detrás
    # (el final de frase es el final de cada frase del transcriptor, que no siempre trae su punto; salvo si acaba en coma)
    finales = []
    for i, f in enumerate(frases):
        dentro = [w for w in palabras if frase_de(w) == i]
        if dentro and not f["texto"].strip().endswith(","):
            finales.append(dentro[-1]["fin"] + 0.08)
    fc, etiquetas = "", []
    for i, (s0, s1) in enumerate(fus):
        fc += (f"[0:a]atrim={s0:.3f}:{s1:.3f},asetpts=PTS-STARTPTS,aformat=channel_layouts=mono,afade=t=in:d=0.02,"
               f"afade=t=out:st={s1 - s0 - 0.02:.3f}:d=0.02[s{i}];")
        etiquetas.append(f"[s{i}]")
        extra = a.respiro if any(f - 0.12 <= s1 <= f + 0.45 for f in finales) else 0
        for t in a.pausa.split(","):
            if t.strip():
                x, y = t.split("=")
                if abs(s1 - float(x)) < 0.5:
                    extra = float(y)
        if extra > 0 and i + 1 < len(fus):
            fc += f"aevalsrc=0:d={extra}:s=48000,aformat=channel_layouts=mono[r{i}];"
            etiquetas.append(f"[r{i}]")
    fc += "".join(etiquetas) + f"concat=n={len(etiquetas)}:v=0:a=1[out]"
    guion = Path(a.salida).with_suffix(".cortes.txt")
    guion.write_text(fc, encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.wav, "-filter_complex_script", str(guion),
                    "-map", "[out]", "-ar", "48000", a.salida], check=True)
    guion.unlink()
    print(f"{len(fus)} tramos, {sum(s1 - s0 for s0, s1 in fus):.1f} s -> {a.salida}")


if __name__ == "__main__":
    main()
