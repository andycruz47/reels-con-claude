"""Mide el diseño sonoro de un reel· separa la voz de lo demás (música y efectos), mide a cuántos dB va la música por
debajo de la voz y lista cada efecto con la palabra que se está diciendo cuando suena.

    python sonido.py R.mp4 M/transcripcion.json --salida M/sonido

Necesita ffmpeg y demucs (python -m pip install demucs). La primera vez demucs baja su modelo (unos 80 MB).

Lo que imprime es para leerlo, no para copiarlo· qué sonido es cada efecto lo dices tú mirando la palabra y la banda
(grave = golpe, caída, puerta; agudo = chispa, alarma, barrido, cristal; medio = voces, metal, risas), y abriendo el
espectro (`espectro.png`) que deja en la carpeta.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np


def leer(wav, sr=22050):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def lufs(wav):
    r = subprocess.run(["ffmpeg", "-i", str(wav), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    return float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)[-1])


def bandas(y, sr=22050, hop=2205, n=2048):
    """Energía en dB cada 0,1 s en grave (<150 Hz), medio (150-3000) y agudo (>4000)."""
    k = max(0, (len(y) - n) // hop)
    X = np.abs(np.fft.rfft(np.stack([y[i * hop:i * hop + n] * np.hanning(n) for i in range(k)]), axis=1)).T
    f = np.fft.rfftfreq(n, 1 / sr)
    b = lambda a, z: 20 * np.log10(X[(f >= a) & (f < z)].mean(0) + 1e-9)
    return b(20, 150), b(150, 3000), b(4000, 11000)


def tramos(x, umbral):
    """Tramos donde la banda sube más de `umbral` dB sobre su mediana, con su inicio, fin y cuánto sube."""
    m, out, i = np.median(x), [], 0
    while i < len(x):
        if x[i] - m > umbral:
            j = i
            while j < len(x) and x[j] - m > umbral - 4:
                j += 1
            out.append((i / 10, j / 10, float(x[i:j].max() - m)))
            i = j
        else:
            i += 1
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("transcripcion")
    p.add_argument("--salida", default="sonido")
    p.add_argument("--umbral", type=float, default=14, help="dB sobre la mediana para contar un efecto")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(a.salida)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "mezcla.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "2", "-ar", "44100", str(wav)], check=True)
    subprocess.run([sys.executable, "-m", "demucs.separate", "-n", "htdemucs", "--two-stems=vocals", "-o", str(out),
                    str(wav)], check=True, capture_output=True)
    sep = out / "htdemucs" / "mezcla"
    voz, resto = sep / "vocals.wav", sep / "no_vocals.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(resto), "-lavfi",
                    "showspectrumpic=s=1600x500:legend=1:scale=log:fscale=log:stop=16000", str(out / "espectro.png")])

    v, r = leer(voz), leer(resto)
    hop = 2205
    db = lambda x: 20 * np.log10(np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(1)) + 1e-9)
    dv, dr = db(v), db(r)
    habla = dv > dv.max() - 30
    print(f"Volumen· mezcla {lufs(wav):.1f} LUFS · voz {lufs(voz):.1f} · música y efectos {lufs(resto):.1f}")
    print(f"Mientras habla, la música va {np.median(dv[habla] - dr[habla]):.0f} dB por debajo de la voz")

    pal = json.load(open(a.transcripcion, encoding="utf-8")).get("palabras", [])
    g, m, ag = bandas(r)
    ev = [(t0, t1, s, "grave") for t0, t1, s in tramos(g, a.umbral)]
    ev += [(t0, t1, s, "medio") for t0, t1, s in tramos(m, a.umbral - 2)]
    ev += [(t0, t1, s, "agudo") for t0, t1, s in tramos(ag, a.umbral)]
    ev.sort()
    # juntar lo que se pisa (un golpe suele sonar en dos bandas a la vez)
    fus = []
    for t0, t1, s, b in ev:
        if fus and t0 <= fus[-1][1] + 0.1:
            f = fus[-1]
            fus[-1] = (f[0], max(f[1], t1), max(f[2], s), f[3] if b in f[3] else f[3] + "+" + b)
        else:
            fus.append((t0, t1, s, b))
    dur = len(r) / 22050
    print(f"\n{len(fus)} efectos en {dur:.0f} s (uno cada {dur / max(1, len(fus)):.1f} s)\n")
    print("  seg   dura  sube  banda          lo que dice")
    for t0, t1, s, b in fus:
        w = " ".join(x["palabra"].strip() for x in pal if t0 - 0.6 <= x["inicio"] <= t0 + 0.5)
        print(f"{t0:6.1f} {t1 - t0:5.1f} {s:5.0f}  {b:13s}  {w}")
    print(f"\nPrimer segundo· {'golpe' if fus and fus[0][0] < 0.6 else 'sin golpe'}. "
          f"Último segundo· {'golpe' if fus and fus[-1][0] > dur - 1.5 else 'sin golpe'}.")
    print(f"Espectro de la música y los efectos· {out / 'espectro.png'} (ábrelo· notas cortas horizontales = melodía; "
          "rayas verticales = golpes; bloques anchos arriba = ruidos largos como una alarma o un chisporroteo)")


if __name__ == "__main__":
    main()
