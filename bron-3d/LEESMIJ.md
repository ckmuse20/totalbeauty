# 3D-modellen (bron)

Niet nodig voor de site zelf; alleen om de modellen later aan te passen.

- `blender-modellen.py` – maakt schaar, verfkom, serum en tiara (gratis, Blender headless):
  `pip install bpy` en dan `python blender-modellen.py uitmap/`
- `comprimeer.mjs` – maakt de .glb klein (gltf-transform: weld + quantize, geen decoder nodig)
- `drie-motor.src.js` – bron van `drie-motor.js`; bundelen met
  `esbuild drie-motor.src.js --bundle --format=esm --minify --outfile=../drie-motor.js` (three.js npm)
- Na een wijziging: `?v=` ophogen in `drie.js` (motor) en `V` in de motor (modellen), en `drie.js?v=` in index.html.

Hoe het snel blijft: `drie.js` (1 KB) laadt de motor pas als de behandelingen bijna in beeld zijn,
en alleen als het toestel genoeg geheugen/kernen heeft, geen databesparing aan staat en
"minder beweging" uit staat. Anders blijft de foto (`3d/*.webp`) staan. De motor rendert alleen
als het model in beeld is en schakelt zichzelf terug of uit als het toestel het niet trekt.
