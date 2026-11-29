# -*- coding: utf-8 -*-
"""Motor de edición "estilo tutorial": convierte un plan.json (escenas, grabaciones, voz)
en un video 16:9 con ventanas flotantes, pizarra oscura con píldoras, cámara, zooms,
barridos y efectos de sonido puestos solos.

    python editar.py ruta/plan.json                 # video completo
    python editar.py ruta/plan.json --desde 0 --hasta 12      # solo un tramo (vista previa)
    python editar.py ruta/plan.json --fotos 1,4.5,9           # capturas sueltas para revisar

Formato del plan: ver ../COMO_USAR.md y ../ejemplo/plan.json.
Dibuja con varios navegadores a la vez (render_rapido.py, en esta misma carpeta).
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
SFX_DIR = Path(__file__).resolve().parent.parent / "sonidos"
TRANS = 0.4
EXT_IMG = {".png", ".jpg", ".jpeg", ".webp"}


def sondear(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(ruta)],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    s = d["streams"][0]
    return s["width"], s["height"], float(d.get("format", {}).get("duration") or 0)


class Preparador:
    def __init__(self, plan, base, trabajo):
        self.plan, self.base, self.trabajo = plan, base, trabajo
        self.fps = plan.get("fps", 30)
        self.cuadros = trabajo / "cuadros"
        self.cuadros.mkdir(parents=True, exist_ok=True)
        self.usados = set()

    def ruta_medio(self, nombre):
        m = self.plan["medios"][nombre]
        archivo = m["archivo"] if isinstance(m, dict) else m
        p = Path(archivo)
        return p if p.is_absolute() else (self.base / p)

    def clip(self, ref, t_ref, t_fin, ancho_max):
        """ref = {"medio": nombre, "desde": seg} o el nombre suelto. Devuelve el objeto clip para la página."""
        if isinstance(ref, str):
            ref = {"medio": ref}
        ruta = self.ruta_medio(ref["medio"])
        if not ruta.exists():
            sys.exit(f"No encuentro el medio '{ref['medio']}': {ruta}")
        if ruta.suffix.lower() in EXT_IMG:
            from PIL import Image
            w, h = Image.open(ruta).size
            dst = self.trabajo / "imagenes" / ruta.name
            dst.parent.mkdir(exist_ok=True)
            if not dst.exists():
                shutil.copy2(ruta, dst)
            return {"estatica": True, "src": f"imagenes/{ruta.name}", "ancho": w, "alto": h}
        w, h, dur = sondear(ruta)
        desde = float(ref.get("desde", 0))
        lead = TRANS / 2 + 0.1
        ini = max(0.0, desde - lead)
        t0 = t_ref - (desde - ini)
        span = (t_fin + TRANS / 2 + 0.2) - t0
        if dur:
            span = min(span, dur - ini)
        esc = min(1.0, ancho_max / w)
        ow, oh = int(w * esc) // 2 * 2, int(h * esc) // 2 * 2
        clave = hashlib.md5(f"{ruta}|{ruta.stat().st_mtime}|{ini:.3f}|{span:.3f}|{ow}|{self.fps}".encode()).hexdigest()[:10]
        carpeta = self.cuadros / f"{ruta.stem[:20]}_{clave}"
        self.usados.add(carpeta.name)
        listo = carpeta / "_listo"
        if not listo.exists():
            carpeta.mkdir(exist_ok=True)
            print(f"  cuadros de {ruta.name} desde {ini:.1f}s ({span:.1f}s) a {ow}x{oh}", flush=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ini:.3f}", "-t", f"{span:.3f}", "-i", str(ruta),
                            "-vf", f"fps={self.fps},scale={ow}:{oh}:flags=lanczos", "-q:v", "3",
                            str(carpeta / "%05d.jpg")], check=True)
            listo.write_text("ok")
        n = len(list(carpeta.glob("*.jpg")))
        return {"dir": f"cuadros/{carpeta.name}", "n": n, "ancho": ow, "alto": oh, "t0": t0}

    def preparar(self):
        """Resuelve los medios de cada escena y devuelve el plan listo para la página."""
        P = json.loads(json.dumps(self.plan))
        for s in P["escenas"]:
            if s["tipo"] == "escritorio":
                for v in s.get("ventanas", []):
                    v.setdefault("entra", s["inicio"])
                    v["clip"] = self.clip(v["medio"], v["entra"], s["fin"], 1920 if not v.get("vertical") else 900)
            elif s["tipo"] == "pizarra" and s.get("lateral"):
                L = s["lateral"]
                L.setdefault("entra", s["inicio"] + 0.2)
                L["clip"] = self.clip(L["medio"], L["entra"], s["fin"], 1000)
            elif s["tipo"] == "camara":
                s["clip"] = self.clip(s["medio"], s["inicio"], s["fin"], 1920)
            if s.get("chat") and s["chat"].get("adjunto"):
                A = s["chat"]["adjunto"]
                A["clip"] = self.clip(A["medio"], A.get("t", s["chat"]["t"] + 0.1), s["fin"], 900)
            if s.get("fondo"):
                F = s["fondo"]
                F["clip"] = self.clip(F["medio"], s["inicio"], s["fin"], 1920)
            if s.get("centro"):
                C = s["centro"]
                C.setdefault("entra", s["inicio"] + 0.2)
                C["clip"] = self.clip(C["medio"], C["entra"], s["fin"], 1400)
            for c in s.get("tarjetas", []):
                if c.get("imagen"):
                    c["imagen"] = self.imagen(c["imagen"])
            if s.get("mosaico"):
                s["mosaico"]["imagenes"] = [self.imagen(x) for x in s["mosaico"]["imagenes"]]
            if s.get("diagrama"):
                for p in s["diagrama"]["pasos"]:
                    if p.get("imagen"):
                        p["imagen"] = self.imagen(p["imagen"])
        for Q in P.get("pips", []):
            Q["clip"] = self.clip({"medio": Q["medio"], "desde": Q.get("desde", 0)}, Q["inicio"], Q["fin"], 960)
        return P

    def imagen(self, ruta):
        """Copia una imagen fija junto a la página y devuelve su ruta relativa."""
        p = Path(ruta)
        p = p if p.is_absolute() else self.base / p
        if not p.exists():
            sys.exit(f"No encuentro la imagen: {p}")
        nombre = hashlib.md5(str(p).encode()).hexdigest()[:8] + "_" + p.name
        dst = self.trabajo / "imagenes" / nombre
        dst.parent.mkdir(exist_ok=True)
        if not dst.exists():
            shutil.copy2(p, dst)
        return f"imagenes/{nombre}"


def efectos_auto(P):
    """Lista de (tiempo, archivo, volumen) según los elementos del plan."""
    ev = []
    w = ["whoosh_a.wav", "whoosh_b.wav", "whoosh_c.wav", "whoosh_d.wav"]
    for k, s in enumerate(P["escenas"]):
        if k > 0 and not s.get("corte_seco"):   # en un cambio seco no hay barrido ni whoosh
            ev.append((s["inicio"] - TRANS / 2, w[k % 4], 0.45))
        for v in s.get("ventanas", []):
            if v.get("entra", s["inicio"]) > s["inicio"] + 0.05:
                ev.append((v["entra"], "whoosh.wav", 0.3))
            for u in v.get("subrayados", []):
                ev.append((u["t"], "click_a.wav", 0.35))
            for u in v.get("marcos", []):
                ev.append((u["t"], "pop.wav", 0.4))
        for z in s.get("zooms", []):
            if z.get("sonido", True):   # "sonido": false = zoom mudo (p. ej. acercamientos en la toma a cámara)
                ev.append((z["t"], "whoosh_c.wav", 0.22))
        for e in s.get("etiquetas", []):
            ev.append((e["t"], "pop.wav", 0.45))
        for p in s.get("pildoras", []):
            ev.append((p["t"], "pop.wav", 0.5))
        if s.get("lateral") and s["lateral"].get("entra", s["inicio"] + 0.2) > s["inicio"] + 0.3:
            ev.append((s["lateral"]["entra"], "whoosh_d.wav", 0.3))
        if s.get("versus"):
            V = s["versus"]
            ev.append((V["t"], "tick.wav", 0.5))
            ev.append((V.get("t_b", V["t"] + 0.7), "impacto.wav", 0.45))
        for b in s.get("barras", []):
            ev.append((b["t"], "swell.wav", 0.3))
        if s.get("diagrama"):
            D = s["diagrama"]
            for i, p in enumerate(D["pasos"]):
                ev.append((p.get("t", D["t"] + i * D.get("cada", 0.8)), "pop.wav", 0.45))
        for f in s.get("fichas", []):
            ev.append((f["t"], "click_b.wav", 0.45))
        if s.get("texto_grande"):
            ev.append((s["texto_grande"]["t"], "impacto.wav", 0.55))
        if s.get("titulo_centro"):
            ev.append((s["titulo_centro"]["t"], "whoosh_b.wav", 0.3))
        for c in s.get("tarjetas", []):
            ev.append((c["t"], "pop.wav", 0.5))
        if s.get("mosaico"):
            ev.append((s["mosaico"]["t"], "whoosh_d.wav", 0.35))
        if s.get("contador"):
            ev.append((s["contador"]["t"], "contador_retro.mp3", 0.3))
        if s.get("curva"):
            C = s["curva"]
            for i, _ in enumerate(C["puntos"]):
                ev.append((C["t"] + i * C.get("cada", 0.9), "pop.wav", 0.45))
        if s.get("codigo"):
            ev.append((s["codigo"]["t"], "teclado.wav", 0.25))
            for r in s["codigo"].get("resaltar", []):
                ev.append((r["t"], "click_a.wav", 0.35))
            for i, ti in enumerate(s["codigo"].get("tiempos", [])):
                linea = s["codigo"]["lineas"][i]
                ev.append((ti, "impacto.wav" if 'class="e"' in linea else ("ding.wav" if 'class="ok"' in linea else "click_b.wav"),
                           0.35 if 'class="e"' in linea else 0.3))
        if s.get("chat"):
            C = s["chat"]
            tp = C.get("t_prompt", C["t"] + 0.3)
            fin = tp + len(C["prompt"]) / C.get("vel", 32)
            x = tp
            while x < fin:
                ev.append((x, "teclado.wav", 0.28))
                x += 0.65
            for r in C.get("respuestas", []):
                ev.append((r["t"] + r.get("carga", 0.5), "pop.wav", 0.4))
        if s.get("columnas"):
            Co = s["columnas"]
            for i, it in enumerate(Co["items"]):
                t_i = it.get("t", Co["t"] + i * Co.get("cada", 0.12))
                ev.append((t_i, "impacto.wav" if it.get("destacado") else "tick.wav", 0.5 if it.get("destacado") else 0.22))
        if s.get("centro") and s["centro"].get("entra", s["inicio"] + 0.2) > s["inicio"] + 0.3:
            ev.append((s["centro"]["entra"], "whoosh_d.wav", 0.3))
        if s.get("botones"):
            B = s["botones"]["t"]
            ev += [(B, "pop.wav", 0.4), (B + 0.7, "click.wav", 0.6), (B + 1.6, "click.wav", 0.6)]
    for S in P.get("sellos", []):
        ev += [(S["t"], "impacto.wav", 0.6), (S["t"] + 0.08, "ding.wav", 0.4)]
    # "cambiar_sfx": {"pop.wav": {"archivo": "whoosh_c.wav", "vol": 0.5}} cambia un sonido automático por otro
    # (vol multiplica el volumen original; archivo null lo quita)
    cambio = P.get("cambiar_sfx", {})
    if cambio:
        nuevo, vuelta = [], {}
        for t, a, v in sorted(ev):
            c = cambio.get(a)
            if c is None:
                nuevo.append((t, a, v))
            elif c.get("rotar"):   # alterna entre varios sonidos, en orden
                k = vuelta.get(a, 0); vuelta[a] = k + 1
                nuevo.append((t, c["rotar"][k % len(c["rotar"])], v * c.get("vol", 1.0)))
            elif c.get("archivo"):
                nuevo.append((t, c["archivo"], v * c.get("vol", 1.0)))
        ev = nuevo
    for x in P.get("sfx", []):  # efectos manuales del plan
        ev.append((x["t"], x["archivo"], x.get("vol", 0.5)))
    return sorted((max(0.0, t), a, v) for t, a, v in ev)


def mezclar_audio(P, base, trabajo, desde, hasta, destino):
    dur = hasta - desde
    entradas, filtros, etiquetas = [], [], []
    k = 0
    if P.get("voz"):
        voz = Path(P["voz"]) if Path(P["voz"]).is_absolute() else base / P["voz"]
        vd = float(P.get("voz_desde", 0)) + desde
        entradas += ["-ss", f"{vd:.3f}", "-t", f"{dur:.3f}", "-i", str(voz)]
        filtros.append(f"[{k}:a]aresample=48000,volume={P.get('voz_vol', 1.0)}[a{k}]")
        etiquetas.append(f"[a{k}]")
        k += 1
    if P.get("musica"):
        mu = Path(P["musica"]) if Path(P["musica"]).is_absolute() else base / P["musica"]
        entradas += ["-stream_loop", "-1", "-i", str(mu)]
        filtros.append(f"[{k}:a]aresample=48000,atrim=0:{dur:.3f},volume={P.get('musica_vol', 0.06)}[a{k}]")
        etiquetas.append(f"[a{k}]")
        k += 1
    for t, archivo, vol in efectos_auto(P):
        if not (desde - 0.5 <= t < hasta):
            continue
        ruta = Path(archivo) if Path(archivo).is_absolute() else SFX_DIR / archivo
        if not ruta.exists():
            continue
        retraso = max(0, int((t - desde) * 1000))
        entradas += ["-i", str(ruta)]
        filtros.append(f"[{k}:a]aresample=48000,atrim=0:1.5,afade=t=out:st=1.2:d=0.3,"
                       f"volume={vol * P.get('sfx_vol', 1.0):.3f},adelay={retraso}|{retraso}[a{k}]")
        etiquetas.append(f"[a{k}]")
        k += 1
    if not etiquetas:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t",
                        f"{dur:.3f}", str(destino)], check=True)
        return destino
    filtro = ";".join(filtros) + ";" + "".join(etiquetas) + \
        f"amix=inputs={len(etiquetas)}:normalize=0:duration=longest,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[sal]"
    guion = trabajo / "_filtro_audio.txt"
    guion.write_text(filtro, encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas, "-/filter_complex", str(guion), "-map", "[sal]",
                    "-ac", "2", "-c:a", "pcm_s16le", str(destino)], check=True)
    return destino


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--desde", type=float, default=None)
    ap.add_argument("--hasta", type=float, default=None)
    ap.add_argument("--fotos", default=None, help="tiempos separados por coma; saca PNG y no hace video")
    ap.add_argument("--salida", default=None)
    a = ap.parse_args()

    ruta_plan = Path(a.plan).resolve()
    base = ruta_plan.parent
    plan = json.loads(ruta_plan.read_text(encoding="utf-8"))
    fps = plan.get("fps", 30)
    duracion = plan.get("duracion") or max(s["fin"] for s in plan["escenas"])
    trabajo = base / "_trabajo"
    trabajo.mkdir(exist_ok=True)

    print("Preparando grabaciones…", flush=True)
    P = Preparador(plan, base, trabajo).preparar()
    plantilla = (AQUI / "plantilla.html").read_text(encoding="utf-8")
    pagina = trabajo / "pagina.html"
    pagina.write_text(plantilla.replace("<div id=\"raiz\"></div>",
                      "<div id=\"raiz\"></div>\n<script>window.PLAN=" + json.dumps(P, ensure_ascii=False) + ";</script>"),
                      encoding="utf-8")
    uri = pagina.as_uri()

    if a.fotos:
        from playwright.sync_api import sync_playwright
        from render_rapido import ARGS_TARJETA
        dfotos = base / "fotos"
        dfotos.mkdir(exist_ok=True)
        with sync_playwright() as pw:
            nav = pw.chromium.launch(args=ARGS_TARJETA)
            pag = nav.new_page(viewport={"width": 1920, "height": 1080})
            pag.on("pageerror", lambda e: print("ERROR EN LA PÁGINA:", e))
            pag.goto(uri)
            pag.wait_for_function("window.listo === true")
            for t in [float(x) for x in a.fotos.split(",")]:
                pag.evaluate(f"renderAt({t})")
                f = dfotos / f"foto_{t:07.2f}.jpg"
                pag.screenshot(path=str(f), type="jpeg", quality=88)
                print(f)
            nav.close()
        return

    from render_rapido import cuadros_a_video
    desde = a.desde or 0.0
    hasta = min(a.hasta or duracion, duracion)
    c0, c1 = round(desde * fps), round(hasta * fps)
    nombre = a.salida or (ruta_plan.stem + ("" if a.desde is None and a.hasta is None else f"_{desde:g}-{hasta:g}") + ".mp4")
    destino = base / nombre
    mudo = cuadros_a_video(uri, c0, c1, fps, trabajo / "_mudo.mp4", crf=18, calidad=92, ancho=1920, alto=1080,
                           nombre="video")
    print("Mezclando voz y efectos…", flush=True)
    audio = mezclar_audio(P, base, trabajo, c0 / fps, c1 / fps, trabajo / "_audio.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mudo), "-i", str(audio), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    str(destino)], check=True)
    print(f"LISTO: {destino}")


if __name__ == "__main__":
    main()
