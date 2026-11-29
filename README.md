# Plantilla: videos editados por Claude

Le das a Claude tu voz (o un guion) y tus grabaciones. Claude escribe un `plan.json` y este motor dibuja el video cuadro por cuadro: ventanas flotantes, zooms, títulos que entran palabra por palabra, píldoras ✓/✕, números que suben, barras, chats que se escriben solos, código, sello GRATIS y botones de like, con los efectos de sonido puestos solos.

Sin abrir un editor de video. Todo sale de un archivo de texto.

**Mira el resultado:** [`ejemplo/plan.mp4`](ejemplo/plan.mp4) (28 s, hecho con [`ejemplo/plan.json`](ejemplo/plan.json)).

---

## Lo que necesitas

- **Python 3.10 o más nuevo**
- **ffmpeg** en el PATH ([descarga](https://ffmpeg.org/download.html); en Windows: `winget install Gyan.FFmpeg`)
- **Claude Code** (o cualquier chat de Claude) para escribir el plan

Instala lo demás una vez:

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## Prueba en 1 minuto

```bash
python motor/editar.py ejemplo/plan.json
```

Deja `ejemplo/plan.mp4`. Para ver solo unas capturas (tarda segundos):

```bash
python motor/editar.py ejemplo/plan.json --fotos 3,9.5,15.5
```

---

## Cómo hacer tu video con Claude

1. **Haz una carpeta** para tu video, por ejemplo `videos/mi-tema/`, y pon ahí:
   - tu voz (`voz.wav` o `.mp3`): grábala tú o genérala con una voz de IA;
   - tus grabaciones de pantalla, capturas o clips (1920x1080 si son de pantalla).
   - **Revisa que no se vea tu correo ni datos privados** en las grabaciones.
2. **Transcribe la voz** para tener el tiempo exacto de cada palabra:
   ```bash
   python motor/transcribir.py videos/mi-tema/voz.wav
   ```
   Deja `voz_palabras.json` y `voz_frases.txt`.
3. **Pídele a Claude el plan.** Abre Claude Code en esta carpeta (lee `CLAUDE.md` solo) y escríbele algo así:
   > Lee `videos/mi-tema/voz_frases.txt` y `voz_palabras.json`. Escribe `videos/mi-tema/plan.json` con el motor de esta carpeta. Que algo cambie cada 1 o 2 segundos, que cada idea tenga su píldora en la palabra exacta y usa mis grabaciones: `pantalla.mp4` y `captura.png`.
4. **Revisa capturas** antes de dibujar todo:
   ```bash
   python motor/editar.py videos/mi-tema/plan.json --fotos 2,15,40,90
   ```
   Si algo no te gusta, díselo a Claude con palabras ("la píldora tapa mi cara", "ese título sale cortado") y vuelve a sacar capturas.
5. **Dibuja el video completo:**
   ```bash
   python motor/editar.py videos/mi-tema/plan.json
   ```
   Deja `plan.mp4` junto al plan, con el volumen a -14 LUFS, como pide YouTube.

**Tiempos de referencia:** un video de 8 minutos se dibujó en 15 a 20 minutos en una PC con tarjeta RTX 3060. En una laptop sin tarjeta de video tarda varias veces más; usa `--desde 0 --hasta 30` para revisar tramos cortos.

---

## La receta del estilo

- **Algo cambia cada 1 a 2 segundos:** una píldora, un zoom, una ventana o un número. En los primeros 30 segundos, cada segundo.
- **Tres tipos de escena que se turnan:**
  - `escritorio`: muestra una grabación en una ventana flotante, con zooms y subrayados;
  - `pizarra`: explica una idea con títulos, datos, chats o código;
  - `camara`: tú hablando a cámara, normalmente al final.
- **Cada escena dura de 5 a 20 segundos.** Entre escenas hay un barrido automático.
- **Las píldoras aparecen en la palabra exacta** en que la dices (el tiempo sale de `_palabras.json`): ✓ (`ok`) para lo bueno, ✕ (`no`) para lo malo, `dato` para cifras. Máximo 4 por escena, de 2 a 6 palabras.

---

## Referencia del plan.json

Todos los tiempos son **segundos del video final** (los mismos de `_palabras.json`). Las rutas son relativas a la carpeta del plan.

```jsonc
{
  "fps": 30,
  "acento": "#2E5BFF",              // tu color principal
  "fondo_pizarra": "azul",          // o quítalo para fondo gris oscuro
  "voz": "voz.wav",                 // opcional; también sirve un .mp4. "voz_desde": segundo donde empieza
  "musica": "cama.mp3", "musica_vol": 0.06,   // opcional
  "sfx_vol": 1.0,                   // volumen de todos los efectos
  "medios": { "pantalla": "grab.mp4", "cara": "camara.mp4", "logo": "logo.png" },
  "escenas": [ ... ],
  "sellos": [ {"t": 28, "dur": 2, "texto": "GRATIS", "sub": "Enlace en la descripción", "x": 1300, "y": 760} ],
  "pips":   [ {"medio": "pantalla", "inicio": 10, "fin": 30, "desde": 0, "x": 1470, "y": 790, "ancho": 410, "etiqueta": "El video original"} ],
  "sfx":    [ {"t": 12.3, "archivo": "riser.wav", "vol": 0.4} ],
  "cambiar_sfx": {"pop.wav": {"rotar": ["pop.wav", "click_b.wav", "tick.wav", "whoosh_a.wav"]}},
  "css": ".pildora{font-size:40px}"  // ajustes finos de diseño
}
```

Un medio se usa como `"pantalla"` o como `{"medio": "pantalla", "desde": 42.5}`. `desde` es el segundo de la grabación que se ve cuando entra; desde ahí corre al mismo ritmo. Las imágenes (png o jpg) quedan fijas.

- **`pips`**: una ventanita de video que flota encima de todas las escenas y sigue corriendo aunque cambie la escena. Sirve para mostrar el video del que estás hablando.
- **`cambiar_sfx`**: cambia un sonido automático por otro (`"archivo"`), alterna varios en orden (`"rotar"`) o lo quita (`"archivo": null`).

### Escena `escritorio` (grabación en ventana flotante)

```jsonc
{"tipo": "escritorio", "inicio": 0, "fin": 8,
 "ventanas": [
   {"medio": {"medio": "pantalla", "desde": 6}, "x": 960, "y": 540, "ancho": 1500,
    "entra": 0.2, "sale": 7.5, "titulo": "claude.ai",
    "subrayados": [{"t": 3.6, "x": 0.07, "y": 0.15, "w": 0.2, "h": 0.04, "hasta": 6}],
    "marcos":     [{"t": 4.0, "x": 0.6, "y": 0.1, "w": 0.3, "h": 0.2, "hasta": 6}]},
   {"medio": "reel", "vertical": true, "x": 1530, "y": 540, "ancho": 430, "entra": 1}
 ],
 "etiquetas": [{"t": 1.6, "texto": "Mi canal", "sub": "12K vistas", "icono": "M", "x": 1330, "y": 90}],
 "zooms": [{"t": 3, "x": 0.27, "y": 0.27, "escala": 1.9, "dur": 0.9},
           {"t": 5.6, "x": 0.5, "y": 0.5, "escala": 1, "dur": 0.8}],
 "deriva": 0.035}
```

- `x` y `y` de una ventana son su centro, en píxeles de 1920x1080.
- En subrayados y marcos, `x`, `y`, `w` y `h` son fracciones de la ventana (0 a 1).
- En los zooms, `x` y `y` son el punto al que se acerca (fracciones de la pantalla). Para soltar el zoom, agrega otro con `escala` 1. Opcionales: `"giro"` (grados) y `"sonido": false` (zoom sin whoosh).
- `deriva` es el acercamiento lento que hace que la cámara nunca esté quieta (3.5 % por escena).

### Escena `pizarra` (fondo con título y datos)

```jsonc
{"tipo": "pizarra", "inicio": 8, "fin": 20,
 "kicker": "Me pasó a mí", "titulo": "No le creas a la primera",
 "lateral": {"medio": {"medio": "reel", "desde": 10}, "entra": 8.3},
 "pildoras": [{"t": 10.4, "texto": "«Se ve feo»", "sub": "una opinión adivina", "tipo": "no"}],
 "versus": {"t": 9, "a": {"valor": 75, "sufijo": "%", "etiqueta": "primera prueba"},
                    "b": {"valor": 93, "sufijo": "%", "etiqueta": "el original"}},
 "barras": [{"t": 14.6, "texto": "Primera prueba", "valor": 75, "gris": true}],
 "diagrama": {"t": 12, "cada": 0.8, "pasos": [{"icono": "🤖", "titulo": "Claude", "sub": "escribe el código"}]},
 "texto_grande": {"t": 11, "texto": "100,000", "tam": 120},
 "fichas": [{"t": 15, "valor": "47,000", "sub": "cuadros medidos"}]}
```

Usa un bloque grande por escena (`versus`, `barras` o `diagrama`) más píldoras. Si hay `lateral`, todo se acomoda a la izquierda.

Bloques para videos sin grabar pantalla (se pueden combinar dos: un título más un bloque):

```jsonc
"titulo_centro": {"t": 0.2, "texto": "Este *video* tiene…", "sub": "opcional", "y": 70, "tam": 76, "cada": 0.09},  // *palabra* = amarilla
"tarjetas": [{"t": 1.0, "icono": "🎬", "titulo": "224 animaciones", "sub": "", "numero": 1,
              "imagen": "x.jpg", "tipo": "ok|no", "brilla": 3.0, "ancho": 390}],  "tarjetas_y": 360,
"mosaico":  {"t": 17, "imagenes": ["a.jpg", "b.jpg"], "columnas": 4, "ancho": 1300, "y": 200, "cada": 0.07},
"contador": {"t": 15, "valor": 3.6, "decimales": 1, "sufijo": "x", "etiqueta": "palabras por segundo", "y": 300},
"curva":    {"t": 80, "cada": 0.6, "puntos": [{"texto": "Lo intenté"}, {"texto": "Falló", "tipo": "no"}, {"texto": "Lo arreglé", "tipo": "ok"}]},
"codigo":   {"t": 110, "titulo": "plan.json", "lineas": ["<span class='k'>\"t\"</span>: <span class='n'>10.4</span>"],
             "resaltar": [{"t": 112, "linea": 0}], "ancho": 1100, "y": 220},   // clases: k s n e (error, rojo) ok (verde)
"chat":     {"t": 6, "prompt": "Lo que le escribes a Claude", "vel": 30, "y": 230,
             "adjunto": {"medio": "clip", "etiqueta": "mi_video.mp4", "ancho": 420},
             "respuestas": [{"t": 8.6, "texto": "Lo que contesta", "tipo": "ok|no|dato", "carga": 0.6}]},
"columnas": {"t": 30, "items": [{"valor": 6500, "etiqueta": "video A"}, {"valor": 156000, "etiqueta": "video B", "destacado": true}]},
"centro":   {"medio": "clip", "entra": 5, "ancho": 1100},   // clip o imagen al centro
"fondo":    {"medio": "clip", "opacidad": 0.3, "blur": 14}, // clip borroso de fondo
"onda":     {"t": 92, "y": 470},                            // onda de audio animada
"pildoras_y": 380, "pildoras_x": 960                        // dónde salen las píldoras
```

### Escena `camara` (tú a cámara)

```jsonc
{"tipo": "camara", "inicio": 420, "fin": 450, "medio": {"medio": "cara", "desde": 15},
 "pildoras": [{"t": 421, "texto": "Esto sí lo grabé yo", "tipo": "ok"}], "pildoras_x": 110, "pildoras_y": 230,
 "zooms": [{"t": 422, "dur": 0.01, "escala": 1.3, "giro": 1.2, "x": 0.5, "y": 0.55, "sonido": false}],
 "deriva": 0,
 "botones": {"t": 445}}
```

- Las píldoras salen a la derecha; con `pildoras_x` las mueves al lado donde no está tu cara.
- Los botones animan un cursor que da clic en "Me gusta" y "Suscribirme".
- **`"corte_seco": true`** en una escena hace que entre sin barrido (útil para partir una misma toma a cámara en varias escenas).
- **Para que tus cortes no se noten:** corta tu toma justo donde termina tu voz, y en cada corte cambia el zoom (abierto ↔ cerca, con un giro leve).

---

## Efectos de sonido

Vienen en `sonidos/` y se generaron con ffmpeg ([`motor/generar_sonidos.py`](motor/generar_sonidos.py)): no son samples de nadie, así que no tienen derechos de autor ni Content ID. Se ponen solos:

| Momento | Efecto |
|---|---|
| Cambio de escena | whoosh (4 variantes) |
| Píldora, etiqueta, tarjeta | pop |
| Zoom | whoosh suave |
| Subrayado | clic |
| Números | tic + impacto |
| Barras | swell |
| Chat que se escribe | teclado |
| Sello | impacto + ding |
| Botones | clics |

## Archivos

- `motor/plantilla.html`: el diseño (colores, tamaños, animaciones). Dibuja cada cuadro solo a partir del tiempo.
- `motor/editar.py`: prepara las grabaciones, dibuja con varios navegadores a la vez y mezcla el audio.
- `motor/render_rapido.py`: reparte los cuadros entre navegadores. Si tu PC va lenta, baja el número: `RENDER_HILOS=2`.
- `motor/transcribir.py`: tiempos por palabra (faster-whisper, en el procesador).
- `motor/generar_sonidos.py`: vuelve a crear los efectos de sonido.
- Cada plan deja una carpeta `_trabajo/` con los cuadros de tus grabaciones. Bórrala cuando el video esté listo.

## Licencia

MIT: úsala, cámbiala y haz tus videos con ella, también para trabajos pagados. Ver [LICENSE](LICENSE).
