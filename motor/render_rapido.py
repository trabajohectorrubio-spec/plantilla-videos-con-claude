# -*- coding: utf-8 -*-
"""Dibuja los cuadros de una escena hecha con código usando la tarjeta de video
y varios navegadores a la vez.

    from render_rapido import cuadros_a_video
    mudo = cuadros_a_video(pag.url, 0, total, FPS, AQUI / "_video_mudo.mp4", crf=18, calidad=95)

Reparte los cuadros [c0, c1) en tramos, abre un navegador por tramo, cada uno
escribe su pedazo de video (sin audio) y al final se pegan sin recodificar.
La página debe tener window.listo y renderAt(t), y dibujar solo a partir del
tiempo (sin depender del cuadro anterior).

    RENDER_HILOS=1   variable de entorno para volver a un solo navegador
"""
import json
import os
import subprocess
import sys
from pathlib import Path

# Pide la tarjeta de video. En Windows usa Direct3D; en Mac y Linux deja que Chrome elija.
if sys.platform == "win32":
    ARGS_TARJETA = ["--use-angle=d3d11", "--use-gl=angle", "--enable-gpu", "--ignore-gpu-blocklist",
                    "--allow-file-access-from-files"]
else:
    ARGS_TARJETA = ["--enable-gpu", "--ignore-gpu-blocklist", "--allow-file-access-from-files"]
# Navegadores en paralelo: 6 fue lo más rápido en una PC con RTX 3060. En una laptop prueba con 2 a 4:
#   RENDER_HILOS=3 python motor/editar.py ...
HILOS = min(6, max(1, (os.cpu_count() or 4) // 2))
MIN_POR_TRAMO = 45  # cuadros; con menos no vale la pena abrir otro navegador


def _tramo(uri, c0, c1, fps, destino, crf, calidad, extra, ancho, alto):
    """Proceso hijo: un navegador dibuja los cuadros [c0, c1) y los manda a ffmpeg."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch(args=ARGS_TARJETA)
        pag = nav.new_page(viewport={"width": ancho, "height": alto})
        pag.on("pageerror", lambda e: print("ERROR EN LA PÁGINA:", e, flush=True))
        pag.goto(uri)
        pag.wait_for_function("window.listo === true", timeout=60000)
        quien = pag.evaluate("""() => { const c = document.createElement('canvas');
            const g = c.getContext('webgl2') || c.getContext('webgl'); if (!g) return '';
            const e = g.getExtension('WEBGL_debug_renderer_info');
            return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : ''; }""")
        if "swiftshader" in quien.lower():
            print("AVISO: está dibujando SIN la tarjeta de video (SwiftShader); va a tardar más.", flush=True)
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps), "-i", "-",
             "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(fps), *extra,
             str(destino)], stdin=subprocess.PIPE)
        for i in range(c0, c1):
            pag.evaluate(f"renderAt({i / fps})")
            ff.stdin.write(pag.screenshot(type="jpeg", quality=calidad))
        ff.stdin.close()
        rc = ff.wait()
        nav.close()
    if rc != 0:
        sys.exit(f"ffmpeg falló en el tramo {c0}-{c1}")


def cuadros_a_video(uri, c0, c1, fps, destino, crf=18, calidad=95, extra=(), hilos=None, ancho=1080, alto=1920,
                    nombre="video"):
    """Renderiza los cuadros [c0, c1) de la página `uri` a `destino` (mp4 sin audio). Devuelve `destino`."""
    destino = Path(destino)
    total = c1 - c0
    if total <= 0:
        raise ValueError("no hay cuadros que dibujar")
    n = hilos or int(os.environ.get("RENDER_HILOS", HILOS))
    n = max(1, min(n, total // MIN_POR_TRAMO or 1))
    cortes = [c0 + round(total * k / n) for k in range(n + 1)]
    segs = [destino.with_name(f"{destino.stem}_tramo{k}.mp4") for k in range(n)]
    print(f"{nombre}: {total} cuadros en {n} navegador(es) con la tarjeta de video", flush=True)
    hijos = [subprocess.Popen([sys.executable, str(Path(__file__).resolve()), json.dumps(
        {"uri": uri, "c0": cortes[k], "c1": cortes[k + 1], "fps": fps, "destino": str(segs[k]), "crf": crf,
         "calidad": calidad, "extra": list(extra), "ancho": ancho, "alto": alto})]) for k in range(n)]
    malos = [k for k, h in enumerate(hijos) if h.wait() != 0]
    if malos:
        for s in segs:
            s.unlink(missing_ok=True)
        raise RuntimeError(f"{nombre}: fallaron los tramos {malos}")
    if n == 1:
        segs[0].replace(destino)
    else:
        lista = destino.with_name(f"{destino.stem}_lista.txt")
        lista.write_text("".join(f"file '{s.name}'\n" for s in segs), encoding="utf-8")
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista.name,
                            "-c", "copy", destino.name], check=True, cwd=str(destino.parent))
        finally:
            lista.unlink(missing_ok=True)
            for s in segs:
                s.unlink(missing_ok=True)
    print(f"{nombre}: cuadros listos", flush=True)
    return destino


if __name__ == "__main__":
    p = json.loads(sys.argv[1])
    _tramo(p["uri"], p["c0"], p["c1"], p["fps"], p["destino"], p["crf"], p["calidad"], p["extra"], p["ancho"], p["alto"])
