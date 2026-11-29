# -*- coding: utf-8 -*-
"""Transcribe la voz con el tiempo de cada palabra, para escribir el plan.json.

    python transcribir.py ruta/voz.wav            (sirve también un .mp4 o .mkv)

Deja junto al audio:
  <nombre>_palabras.json   [[inicio, fin, "palabra"], ...]
  <nombre>_frases.txt      [  12.3-  15.8] frase …   (para leerla rápido)
Corre en el procesador (funciona en cualquier PC). Unos 2 a 3 minutos por cada 8 de audio.
"""
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

PISTA = "Claude, Claude Code, Cowork, ChatGPT, Gemini, GitHub, skill, prompt, Remotion, Three.js, HeyGen, ElevenLabs"


def main():
    origen = Path(sys.argv[1]).resolve()
    import numpy as np
    from faster_whisper import WhisperModel
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(origen), "-vn", "-ac", "1", "-ar", "16000", str(wav)],
                       check=True)
        w = wave.open(str(wav))
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        w.close()
    modelo = WhisperModel(sys.argv[2] if len(sys.argv) > 2 else "small", device="cpu", compute_type="int8")
    segs, _ = modelo.transcribe(audio, language="es", word_timestamps=True, initial_prompt=PISTA)
    palabras, frases = [], []
    for s in segs:
        frases.append(f"[{s.start:6.1f}-{s.end:6.1f}] {s.text.strip()}")
        palabras += [[round(x.start, 2), round(x.end, 2), x.word.strip()] for x in s.words]
    base = origen.with_suffix("")
    Path(f"{base}_palabras.json").write_text(json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
    Path(f"{base}_frases.txt").write_text("\n".join(frases), encoding="utf-8")
    print(f"{len(palabras)} palabras -> {base}_palabras.json y {base}_frases.txt")


if __name__ == "__main__":
    main()
