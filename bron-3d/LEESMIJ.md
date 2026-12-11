# 3D-rondleiding (bron)

Niet nodig voor de site zelf; alleen om de scène later aan te passen.

- `blender-salon.py` – bouwt de salon (4 stops, marmer, velours, goud, glas, verlichting), een camerarit
  van 240 frames (Track To op een Empty, daarna gebakken naar gewone keyframes) en rendert met Cycles.
  Gratis: `pip install bpy`, dan
  `python blender-salon.py uitmap breed 24 143` (pc, 1280×720) en `python blender-salon.py uitmap staand 24 143` (telefoon, 720×1280).
- Daarna de jpg's omzetten naar webp in `3d/breed/001.webp` … `072.webp` en `3d/staand/…`.
- `?v=` ophogen in `drie.js` (V) en `drie.js?v=` in index.html.

Op de site (`drie.js`): de beelden worden pas geladen na de eerste scroll als de sectie dichtbij is,
eerst de 4 stops en dan steeds fijner. Tijdens scrollen vloeit het canvas zacht van beeld naar beeld.
Bij databesparing of "minder beweging" worden alleen de 4 stops geladen.
