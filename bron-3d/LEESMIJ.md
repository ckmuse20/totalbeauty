# 3D-rondleiding (bron)

Niet nodig voor de site zelf; alleen om de scène later aan te passen.

- `blender-salon.py` – bouwt de salon (4 stops), camerarit van 240 frames (Track To op een Empty,
  daarna gebakken naar gewone keyframes), bakt het licht in vertex-kleuren (Cycles) en exporteert .glb
  met camera + animatie. Gratis: `pip install bpy` en `python blender-salon.py uitmap 256`.
- `comprimeer.mjs` – maakt de .glb kleiner (gltf-transform: weld + quantize, normals weg waar het licht
  ingebakken is). Geen Draco: dat vraagt een extra decoder en een soepelere CSP; dit is bijna net zo klein.
- `drie-motor.src.js` – bron van `drie-motor.js` (three.js); bundelen met esbuild.
- Na een wijziging: `?v=` ophogen (salon.glb in de motor, drie-motor.js in drie.js, drie.js in index.html).

Snel houden: `drie.js` regelt de tekstkaartjes en foto's (`3d/stop-*.webp`). De 3D-motor laadt pas na
de eerste scroll als de sectie dichtbij is, en alleen op toestellen die het aankunnen (geen databesparing,
geen "minder beweging", genoeg geheugen/kernen, WebGL2). Hij tekent alleen als je scrollt.
