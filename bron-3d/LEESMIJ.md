# 3D-rondleiding (bron)

Niet nodig voor de site zelf; alleen om de salon later aan te passen.

De rondleiding is live 3D (Three.js + GSAP ScrollTrigger). Het licht is vooraf in Blender (Cycles)
gebakken in een lightmap, zodat het er realistisch uitziet en ook op een telefoon soepel loopt.

1. `python texturen.py` – maakt vloer, leer, hout, plantenwand en de zwart-wit posters (map `tex/`).
2. `python salon.py uitmap 2048 192` – bouwt de salon volgens de plattegrond (ingang rechtsonder, kapstok,
   zithoek, 4 kappersplekken links, wasruimte rechtsboven, kassa, voorraaddeur), bakt het licht en
   schrijft `salon.glb` + `lightmap.npy`. Gratis: `pip install bpy` (Python 3.13).
3. `python ontruis.py uitmap/lightmap.npy uitmap/lm_dn.npy` – ontruist de lightmap (OIDN, via bpy).
4. `python lightmap-naar-webp.py uitmap/lm_dn.npy ../3d/licht.webp 4`
5. `node comprimeer.mjs uitmap/salon.glb ../3d/salon.glb` (gltf-transform)
6. `rondleiding.js` bundelen met three + gsap: `esbuild rondleiding.js --bundle --format=esm --minify --outfile=../drie-motor.js`
7. `?v=` ophogen (V in rondleiding.js, `drie-motor.js?v=` in drie.js, `drie.js?v=` in index.html).

Camerapad en stops staan bovenin `rondleiding.js` (KEYS/STOPS, Blender-coördinaten in meters).
