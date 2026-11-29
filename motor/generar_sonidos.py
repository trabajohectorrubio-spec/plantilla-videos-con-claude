# -*- coding: utf-8 -*-
"""Genera todos los efectos de sonido del motor con ffmpeg (sin samples de nadie: cero derechos, cero Content ID).

    python motor/generar_sonidos.py

Los deja en ../sonidos/. Ya vienen generados en el repositorio; córrelo solo si quieres cambiarlos.
"""
import subprocess
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "sonidos"
SR = 44100
N = "(random(0)*2-1)"   # ruido blanco

# nombre: (fuente aevalsrc, filtro)
S = {
    # whooshes: ruido con envolvente de campana y un filtro distinto en cada uno
    "whoosh":   (f"{N}*exp(-pow((t-0.18)/0.08,2)):d=0.4", "bandpass=f=1800:w=2600"),
    "whoosh_a": (f"{N}*exp(-pow((t-0.15)/0.06,2)):d=0.32", "highpass=f=900,lowpass=f=8000"),
    "whoosh_b": (f"{N}*exp(-pow((t-0.12)/0.05,2)):d=0.28", "highpass=f=2500,lowpass=f=11000"),
    "whoosh_c": (f"{N}*exp(-pow((t-0.3)/0.13,2)):d=0.6", "lowpass=f=2200,highpass=f=150"),
    "whoosh_d": (f"{N}*(exp(-pow((t-0.1)/0.04,2))+0.8*exp(-pow((t-0.27)/0.05,2))):d=0.4", "bandpass=f=3500:w=4000"),
    # pop: tono que baja rápido, como una burbuja
    "pop":      ("sin(2*PI*(900*t-5200*t*t))*exp(-t*45):d=0.09", "highpass=f=200"),
    # tic: tono agudo cortito
    "tick":     ("sin(2*PI*2400*t)*exp(-t*160)+0.3*sin(2*PI*4800*t)*exp(-t*220):d=0.05", "highpass=f=800"),
    # clics
    "click":    (f"{N}*exp(-t*120):d=0.04", "highpass=f=1200"),
    "click_a":  (f"{N}*exp(-t*150):d=0.04", "highpass=f=1600,lowpass=f=9000"),
    "click_b":  (f"{N}*exp(-t*200):d=0.03", "highpass=f=3000"),
    "click_c":  ("sin(2*PI*900*t)*exp(-t*90)+0.4*sin(2*PI*1800*t)*exp(-t*140):d=0.07", "lowpass=f=5000"),
    # golpe grave para la cifra que choca
    "impacto":  (f"0.9*sin(2*PI*(60*t-28*t*t))*exp(-t*7)+0.25*{N}*exp(-t*60):d=0.45", "lowpass=f=900"),
    # campanita para un dato clave o un ✓
    "ding":     ("0.5*sin(2*PI*1760*t)*exp(-t*6)+0.2*sin(2*PI*3520*t)*exp(-t*9):d=0.6", "anull"),
    # sube antes de un giro
    "riser":    (f"{N}*pow(t/1.0,2.2)*0.8:d=1.0", "highpass=f=700,lowpass=f=9000"),
    # sube suave (barras que crecen)
    "swell":    (f"{N}*pow(t/0.9,3)*0.7+0.3*sin(2*PI*220*t)*pow(t/0.9,2):d=0.9", "lowpass=f=4000,afade=t=out:st=0.8:d=0.1"),
    # dos tonos genéricos de notificación (no los de ninguna marca)
    "notif":    ("0.6*sin(2*PI*880*t)*exp(-t*18)*lt(t,0.12)+0.6*sin(2*PI*1320*(t-0.12))*exp(-(t-0.12)*14)*gte(t,0.12):d=0.45",
                 "anull"),
}
# teclado: 7 clics cortos a intervalos irregulares
_golpes = [0.0, 0.09, 0.21, 0.28, 0.41, 0.52, 0.61]
S["teclado"] = ("+".join(f"{N}*exp(-(t-{g})*260)*gte(t,{g})" for g in _golpes) + ":d=0.7",
                "highpass=f=1800,lowpass=f=7000")


def normalizar(f, pico=-4.0):
    """Deja el pico de todos a -4 dBFS, para que los volúmenes del motor signifiquen lo mismo en todos."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    mx = float(r.split("max_volume:")[1].split("dB")[0])
    tmp = f.with_suffix(".tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", f"volume={pico - mx}dB", str(tmp)], check=True)
    tmp.replace(f)


if __name__ == "__main__":
    D.mkdir(exist_ok=True)
    for nombre, (fuente, filtro) in S.items():
        out = D / f"{nombre}.wav"
        expr, dur = fuente.rsplit(":d=", 1)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc='{expr}':d={dur}:s={SR}",
                        "-af", filtro, "-ac", "2", str(out)], check=True)
        normalizar(out)
    print(f"{len(S)} sonidos en {D}")
