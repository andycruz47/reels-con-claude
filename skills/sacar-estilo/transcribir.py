"""Transcribe un audio o video con el segundo de cada palabra.

    python transcribir.py <archivo> [--idioma es] [--modelo small] > salida.json

Necesita `pip install faster-whisper`. Usa la tarjeta grafica si hay una (CUDA) y si no, el procesador.
La salida es JSON· {"texto": ..., "palabras": [{"palabra", "inicio", "fin"}], "frases": [{"texto", "inicio", "fin"}]}.
"""
import argparse
import json
import sys


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("archivo")
    p.add_argument("--idioma", default=None, help="es, en... Sin esto lo adivina")
    p.add_argument("--modelo", default="small", help="tiny, base, small, medium, large-v3")
    a = p.parse_args()

    from faster_whisper import WhisperModel
    try:
        m = WhisperModel(a.modelo, device="cuda", compute_type="float16")
        segs, info = m.transcribe(a.archivo, language=a.idioma, word_timestamps=True)
        segs = list(segs)
    except Exception:
        m = WhisperModel(a.modelo, device="cpu", compute_type="int8")
        segs, info = m.transcribe(a.archivo, language=a.idioma, word_timestamps=True)
        segs = list(segs)

    palabras, frases = [], []
    for s in segs:
        frases.append({"texto": s.text.strip(), "inicio": round(s.start, 2), "fin": round(s.end, 2)})
        for w in s.words or []:
            palabras.append({"palabra": w.word.strip(), "inicio": round(w.start, 2), "fin": round(w.end, 2)})
    sys.stdout.reconfigure(encoding="utf-8")
    json.dump({"idioma": info.language, "texto": " ".join(f["texto"] for f in frases),
               "palabras": palabras, "frases": frases}, sys.stdout, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
