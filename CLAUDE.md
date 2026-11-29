# Instrucciones para Claude: plantilla de videos

Esta carpeta es un motor que convierte un `plan.json` en un video 16:9. Cuando el usuario te pida un video:

1. Lee `README.md` completo: tiene la referencia de todas las escenas y bloques.
2. Si hay voz, usa los tiempos de `<voz>_palabras.json` (sale de `python motor/transcribir.py voz.wav`). Cada píldora, título y número entra en la palabra exacta en que se dice.
3. Escribe el `plan.json` en la carpeta del video del usuario, no dentro de `motor/`.
4. Ritmo: algo nuevo en pantalla cada 1 a 2 segundos (cada segundo en los primeros 30 s). Escenas de 5 a 20 s. Nunca una pantalla vacía o quieta mientras se habla.
5. Antes del video completo, saca capturas con `python motor/editar.py <plan> --fotos t1,t2,...` y míralas: que nada tape una cara, que ningún texto salga cortado y que no se vea un correo ni datos privados.
6. No inventes cifras en pantalla: cada número que muestres debe salir de los datos del usuario.
7. Dibuja el video con `python motor/editar.py <plan>`. Si la PC va lenta, usa `--desde/--hasta` para revisar tramos o `RENDER_HILOS=2`.
