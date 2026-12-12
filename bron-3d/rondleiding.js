// Total Beauty – live 3D-rondleiding door de salon (Three.js + GSAP ScrollTrigger).
// Het licht is vooraf in Blender (Cycles) gebakken in een lightmap; de telefoon rekent alleen het beeld uit.
import {
  WebGLRenderer, Scene, PerspectiveCamera, PMREMGenerator, ACESFilmicToneMapping, PCFSoftShadowMap,
  SRGBColorSpace, NoColorSpace, MeshStandardMaterial, MeshBasicMaterial, Color, Vector3, TextureLoader,
  RepeatWrapping, CatmullRomCurve3, HemisphereLight, MathUtils, DoubleSide, LinearMipmapLinearFilter
} from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { BufferGeometry, Float32BufferAttribute, BufferAttribute, Mesh, Group } from "three";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const V = "6";
const BASE = "3d/";
const LM_SCALE = 4;            // zie lm2img.py: lightmap = (licht / 4) ^ (1/2.2)
// grote matte vlakken: goedkoopste shader (licht zit al in de lightmap). Donker leer, metaal en hout houden hun glans.
const MATTE = new Set(["Muur", "Plafond", "Plafondrooster", "Vloer", "Plantenwand", "Poster1", "Poster2", "Poster3", "Deur", "Handdoek", "Pot", "Tijdschrift"]);
const BASIC_AMB = 0.22;        // MeshBasic mist het beetje omgevingslicht van MeshStandard

// Blender (x rechts, y naar achter, z omhoog) -> three (x, z, -y)
const b = (x, y, z) => new Vector3(x, z, -y);

// camerapad: [voortgang, positie, kijkpunt] (in Blender-coördinaten, meters)
// stops: 1 ingang/zithoek, 2 de 4 kappersplekken, 3 wasruimte, 4 kassa
export const STOPS = [0.18, 0.44, 0.7, 0.96];
const KEYS = [
  [0.00, [9.15, 2.25, 1.62], [6.6, 2.2, 1.5], [[9.15, 2.25, 1.55], [6.6, 2.0, 1.2]]],
  [0.10, [7.55, 2.35, 1.62], [3.6, 1.4, 1.2], [[7.7, 2.9, 1.55], [3.8, 1.6, 1.15]]],
  [0.15, [5.75, 3.05, 1.64], [2.0, 0.8, 1.15], [[7.35, 4.55, 1.5], [3.15, 1.95, 1.0]]],
  [0.21, [5.75, 3.05, 1.64], [2.0, 0.8, 1.15], [[7.35, 4.55, 1.5], [3.15, 1.95, 1.0]]],
  [0.33, [4.6, 2.6, 1.65], [1.0, 3.8, 1.2], [[5.9, 2.9, 1.55], [2.5, 3.0, 1.15]]],
  [0.42, [3.85, 2.35, 1.65], [0.5, 5.4, 1.15], [[5.0, 1.6, 1.55], [1.69, 3.85, 1.1]]],
  [0.48, [3.85, 2.35, 1.65], [0.5, 5.4, 1.15], [[5.0, 1.6, 1.55], [1.69, 3.85, 1.1]]],
  [0.58, [4.0, 4.6, 1.65], [4.9, 8.4, 1.3], [[5.4, 3.6, 1.55], [5.8, 8.0, 1.15]]],
  [0.67, [5.25, 5.1, 1.68], [6.5, 9.0, 1.15], [[6.3, 4.4, 1.55], [6.3, 9.0, 1.1]]],
  [0.73, [5.25, 5.1, 1.68], [6.5, 9.0, 1.15], [[6.3, 4.4, 1.55], [6.3, 9.0, 1.1]]],
  [0.83, [5.6, 5.2, 1.62], [7.5, 5.6, 1.1], [[5.6, 4.6, 1.55], [7.5, 5.6, 1.05]]],
  [0.92, [4.95, 4.45, 1.6], [7.4, 5.25, 1.0], [[4.4, 4.6, 1.55], [7.4, 5.35, 1.0]]],
  [1.00, [4.95, 4.45, 1.6], [7.4, 5.25, 1.0], [[4.4, 4.6, 1.55], [7.4, 5.35, 1.0]]],
];

// 4e element: andere positie/kijkpunt voor telefoons (smal beeld), zodat logo en zithoek er helemaal op staan
function makePath(mobile) {
  const pos = new CatmullRomCurve3(KEYS.map(k => b(...(mobile && k[3] ? k[3][0] : k[1]))), false, "centripetal");
  const look = new CatmullRomCurve3(KEYS.map(k => b(...(mobile && k[3] ? k[3][1] : k[2]))), false, "centripetal");
  const n = KEYS.length - 1;
  // voortgang -> curve-parameter (per stuk gelijkmatig, met zachte overgang)
  return (p, outPos, outLook) => {
    let i = 0;
    while (i < n - 1 && p > KEYS[i + 1][0]) i++;
    const a = KEYS[i][0], c = KEYS[i + 1][0];
    let f = MathUtils.clamp((p - a) / (c - a), 0, 1);
    f = f * f * (3 - 2 * f);
    const u = (i + f) / n;
    pos.getPoint(u, outPos);
    look.getPoint(u, outLook);
  };
}

export function createSalon(canvas, opts = {}) {
  const renderer = new WebGLRenderer({ canvas, antialias: !opts.soft, powerPreference: "high-performance", preserveDrawingBuffer: !!opts.still });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = false;           // schaduwen zitten al in de gebakken lightmap
  renderer.shadowMap.type = PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;        // niets beweegt: nooit schaduwen herberekenen

  const scene = new Scene();
  scene.background = new Color(0xeae7e2);
  const camera = new PerspectiveCamera(45, 1, 0.2, 40);
  const paths = [makePath(false), makePath(true)];
  const P = new Vector3(), L = new Vector3();
  let mobile = false, ready = false, progress = 0;

  const tl = new TextureLoader();
  const tex = (name, srgb = true, rep = 1) => {
    const t = tl.load(BASE + name + "?v=" + V);
    t.colorSpace = srgb ? SRGBColorSpace : NoColorSpace;
    t.wrapS = t.wrapT = RepeatWrapping;
    t.repeat.set(rep, rep);
    t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    return t;
  };

  const lightMap = tl.load(BASE + "licht.webp?v=" + V);
  lightMap.colorSpace = SRGBColorSpace;
  lightMap.flipY = false;
  lightMap.channel = 1;
  const LMI = Math.PI * LM_SCALE * (opts.lmBoost || 1);

  const T = {
    Vloer: tex("vloer.jpg", true, 0.5),
    Hout: tex("hout.jpg", true, 1),
    Leer: tex("leer.jpg", true, 2),
    Plantenwand: tex("plantenwand.jpg", true, 1),
    Poster1: tex("poster1.jpg"), Poster2: tex("poster2.jpg"),
    Blad: tex("blad.png"),
  };
  for (const k of ["Plantenwand", "Poster1", "Poster2"]) { T[k].wrapS = T[k].wrapT = 1001; T[k].flipY = false; }
  T.Blad.flipY = false;

  const mirrors = [];
  let refl = null, mirrorMat = null;
  const cache = new Map();
  function material(m, baked) {
    const key = (m.name || "") + (baked ? "|b" : "");
    if (!cache.has(key)) cache.set(key, makeMaterial(m, baked));
    return cache.get(key);
  }
  function makeMaterial(m, baked) {
    const n = (m.name || "").replace(/\.\d+$/, "");
    if (n === "Raamlicht") { const t = tex("buiten.jpg"); t.wrapS = t.wrapT = 1001; t.flipY = false; return new MeshBasicMaterial({ map: t, color: new Color(0xffffff).multiplyScalar(1.15), name: n }); }
    const glow = { Ledpaneel: 0xfff6ea, Daglicht: 0xfff8f0, Logolicht: 0xffd9a8 }[n];
    if (glow) return new MeshBasicMaterial({ color: new Color(glow).multiplyScalar(n === "Logolicht" ? 1.6 : 1.25), name: n, toneMapped: true });
    // gebakken, mat materiaal: het licht zit al in de lightmap, dus de goedkoopste shader (geen PBR per pixel)
    if (baked && !opts.noBasic && MATTE.has(n)) {
      const bm = new MeshBasicMaterial({ name: n, color: m.color, lightMap, lightMapIntensity: LMI });
      // + een vast beetje omgevingslicht (wat MeshStandard uit de omgeving haalt), zonder de dure PBR-shader
      const amb = (opts.basicBoost || BASIC_AMB).toFixed(3);
      bm.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace("reflectedLight.indirectDiffuse *= diffuseColor.rgb;", "reflectedLight.indirectDiffuse += vec3(1.0, 0.965, 0.91) * " + amb + ";\n\treflectedLight.indirectDiffuse *= diffuseColor.rgb;"); };
      bm.customProgramCacheKey = () => "amb" + amb;
      if (T[n]) { bm.map = T[n]; bm.color.set(0xffffff); }
      if (n === "Leer") bm.color.set(0xffffff);
      if (n === "Blad") { bm.alphaTest = 0.5; bm.side = DoubleSide; }
      if (n === "Plafond" || n === "Plafondrooster") bm.color.set(0xe9eef6);
      return bm;
    }
    const s = new MeshStandardMaterial({ name: n, color: m.color, roughness: m.roughness, metalness: m.metalness });
    if (T[n]) { s.map = T[n]; s.color.set(0xffffff); }
    if (n === "Leer") s.color.set(0xffffff);
    if (n === "Blad") { s.alphaTest = 0.5; s.side = DoubleSide; }
    if (baked && n !== "Spiegel") { s.lightMap = lightMap; s.lightMapIntensity = LMI; s.envMapIntensity = 0.35; }
    else s.envMapIntensity = 1.0;
    if (n === "Plafond" || n === "Plafondrooster") s.color.set(0xe9eef6);
    if (n === "Spiegel") { s.color.set(0xe8ecef); s.roughness = 0.02; s.metalness = 1; s.envMapIntensity = 1.0; }
    if (n === "Zwartmetaal" || n === "ZwartLeer" || n === "ZwartKeramiek") s.envMapIntensity = baked ? 0.6 : 0.8;
    return s;
  }

  const loaded = new GLTFLoader().loadAsync(BASE + "salon.glb?v=" + V).then(gltf => {
    gltf.scene.traverse(o => {
      if (!o.isMesh) return;
      const baked = o.name === "Salon" || (o.parent && o.parent.name === "Salon");
      const old = o.material;
      if (Array.isArray(old)) o.material = old.map(m => material(m, baked));
      else o.material = material(old, baked);
      (Array.isArray(old) ? old : [old]).forEach(m => m.dispose());
      o.castShadow = o.receiveShadow = false;   // schaduwen zitten al in de gebakken lightmap
      const ms = Array.isArray(o.material) ? o.material : [o.material];
      if (ms.some(m => m.name === "Spiegel")) mirrors.push(o);
      o.matrixAutoUpdate = false; o.updateMatrix();
    });
    scene.add(gltf.scene);
    // spiegels: vlak ruim vóór de lijst (lijst-voorkant x = 0.052), glanzend materiaal met een
    // omgevingsbeeld dat één keer bij het laden wordt gemaakt (geen extra render per frame, nooit zwart)
    mirrors.forEach(o => { if (!Array.isArray(o.material)) o.visible = false; });
    const pos = [], idx = [], nrm = [];
    for (const y of [3.2, 4.5, 5.8, 7.1]) {
      const k = pos.length / 3, y0 = y - 0.39, y1 = y + 0.39, z0 = 0.86, z1 = 2.44;
      for (const [yy, zz] of [[y0, z0], [y1, z0], [y1, z1], [y0, z1]]) { pos.push(0.078, zz, -yy); nrm.push(1, 0, 0); }
      idx.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    const g = new BufferGeometry(); g.setAttribute("position", new Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new Float32BufferAttribute(nrm, 3)); g.setIndex(idx);
    mirrorMat = new MeshStandardMaterial({ color: 0xebe6de, metalness: 1, roughness: 0.04, name: "Spiegelglas" });
    refl = new Mesh(g, mirrorMat);
    scene.add(refl);
    mergeStatic(gltf.scene);
    scene.updateMatrixWorld(true);
    return new Promise(res => {
      // wachten tot lightmap en texturen binnen zijn, dan één keer de omgeving vastleggen (voor spiegels en metaal)
      const wait = () => (lightMap.image && T.Vloer.image ? res() : setTimeout(wait, 30));
      wait();
    });
  }).then(() => {
    const pmrem = new PMREMGenerator(renderer);
    if (refl) refl.visible = false;
    const env = pmrem.fromScene(scene, 0, 0.05, 30, { position: b(3.6, 4.5, 1.55), size: 256 });
    // apart, scherper omgevingsbeeld voor de spiegels, vastgelegd vóór de kappersplekken
    const mirrorEnv = pmrem.fromScene(scene, 0, 0.05, 30, { position: b(1.4, 5.15, 1.6), size: 512 });
    if (refl) refl.visible = true;
    pmrem.dispose();
    if (mirrorMat) { mirrorMat.envMap = mirrorEnv.texture; mirrorMat.needsUpdate = true; }
    scene.environment = env.texture;
    ready = true;
    resize();
    // alle shaders en texturen nu al naar de videokaart: geen hapering als er later iets nieuws in beeld komt
    renderer.compile(scene, camera);
    scene.traverse(o => { if (o.isMesh) (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => { for (const k of ["map", "lightMap", "envMap"]) if (m[k]) renderer.initTexture(m[k]); }); });
    // vangnet: sommige telefoons maken van de omgevingsbelichting een zwart beeld.
    // Is het beeld te donker? Dan zonder die belichting; nog steeds donker? Dan blijft de foto staan.
    let lum = brightness();
    if (lum < 18) {
      scene.environment = null; env.dispose();
      scene.add(new HemisphereLight(0xfff8f0, 0x9a8670, 1.6));
      lum = brightness();
    }
    if (lum < 18) throw new Error("rondleiding te donker (" + lum.toFixed(1) + ")");
    return api;
  });

  function brightness() {
    render(true);
    const gl = renderer.getContext();
    const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, S = 24;
    const buf = new Uint8Array(S * S * 4);
    let sum = 0, n = 0;
    for (const [fx, fy] of [[0.3, 0.5], [0.5, 0.65], [0.7, 0.5], [0.5, 0.35], [0.5, 0.5]]) {
      gl.readPixels(Math.max(0, Math.floor(W * fx - S / 2)), Math.max(0, Math.floor(H * fy - S / 2)), S, S, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      for (let i = 0; i < buf.length; i += 4) { sum += buf[i] + buf[i + 1] + buf[i + 2]; n += 3; }
    }
    return sum / n;
  }

  // alle vaste objecten per materiaal samenvoegen: van ~300 naar ~40 draw-calls
  function toFloat(attr) {
    if (attr.array instanceof Float32Array && !attr.isInterleavedBufferAttribute) return attr;
    const n = attr.count, sz = attr.itemSize, out = new Float32Array(n * sz);
    for (let i = 0; i < n; i++) for (let c = 0; c < sz; c++) out[i * sz + c] = attr.getComponent ? attr.getComponent(i, c) : [attr.getX(i), attr.getY(i), attr.getZ(i), attr.getW(i)][c];
    return new BufferAttribute(out, sz);
  }
  function mergeStatic(root) {
    root.updateMatrixWorld(true);
    const groups = new Map(), drop = [];
    root.traverse(o => {
      if (!o.isMesh || !o.visible || Array.isArray(o.material)) return;
      const names = Object.keys(o.geometry.attributes).sort().join(",");
      const key = o.material.uuid + "|" + names;
      if (!groups.has(key)) groups.set(key, { mat: o.material, list: [] });
      groups.get(key).list.push(o);
    });
    const out = new Group(); out.name = "samengevoegd";
    for (const { mat, list } of groups.values()) {
      if (list.length < 2) continue;
      const geoms = list.map(o => {
        let g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone();
        for (const n of Object.keys(g.attributes)) g.setAttribute(n, toFloat(g.attributes[n]));
        g.applyMatrix4(o.matrixWorld);
        return g;
      });
      const merged = mergeGeometries(geoms, false);
      geoms.forEach(g => g.dispose());
      if (!merged) continue;
      const m = new Mesh(merged, mat); m.matrixAutoUpdate = false; out.add(m);
      list.forEach(o => drop.push(o));
    }
    drop.forEach(o => { o.parent.remove(o); o.geometry.dispose(); });
    scene.add(out);
  }

  function updateResponsiveCamera() {
    const w = canvas.clientWidth || canvas.parentElement.clientWidth, h = canvas.clientHeight || canvas.parentElement.clientHeight;
    mobile = innerWidth < 768;
    camera.aspect = w / Math.max(1, h);
    camera.fov = mobile ? 60 : 45;
    camera.updateProjectionMatrix();
  }

  function resize() {
    const w = canvas.parentElement.clientWidth, h = canvas.parentElement.clientHeight;
    // max 1.5x en hooguit ~2.3 miljoen pixels (grote laptopschermen)
    let dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    if (w * h * dpr * dpr > 2.3e6) dpr = Math.max(1, Math.sqrt(2.3e6 / (w * h)));
    dpr *= quality;                                  // < 1 op trage computers (zie speedTest)
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);
    updateResponsiveCamera();
    render();
  }

  let quality = 1;
  // hoe lang duurt één beeld echt? (readPixels wacht tot de videokaart klaar is)
  function frameMs(n = 4) {
    const gl = renderer.getContext(), px = new Uint8Array(4), ts = [];
    for (let i = 0; i < n; i++) {
      const t = performance.now();
      paths[mobile ? 1 : 0](0.1 + i * 0.22, P, L); camera.position.copy(P); camera.lookAt(L);
      renderer.render(scene, camera); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      ts.push(performance.now() - t);
    }
    ts.sort((a, b) => a - b);
    return ts[Math.floor(n / 2)];
  }
  // kwaliteit aanpassen tot één beeld binnen ~22 ms past; lukt dat zelfs op lage resolutie niet: false
  function speedTest() {
    frameMs(1);                                      // opwarmen
    let ms = frameMs();
    for (let k = 0; k < 4 && ms > 22 && quality > 0.5; k++) {
      quality = Math.max(0.5, quality * Math.min(0.85, Math.sqrt(22 / ms)));
      resize(); ms = frameMs();
    }
    api.ms = ms; api.quality = quality;
    render();
    return ms < 45;
  }

  let target = 0, raf = 0, last = 0;
  function tick(now) {
    raf = 0;
    const k = Math.min(1, ((now - last) / 1000) * 10); last = now;   // frame-onafhankelijke demping
    progress += (target - progress) * k;
    if (Math.abs(target - progress) < 0.0002) progress = target;
    render();
    if (progress !== target && visible) raf = requestAnimationFrame(tick);
    else if (!visible) progress = target;
  }
  let visible = true;
  if ("IntersectionObserver" in window) new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) render(); }).observe(canvas);
  function render(force) {
    if (!ready || (!visible && !force)) return;
    paths[mobile ? 1 : 0](progress, P, L);
    camera.position.copy(P);
    camera.lookAt(L);
    renderer.render(scene, camera);
  }

  const api = {
    renderer, camera, scene, loaded, resize, render, updateResponsiveCamera, speedTest, frameMs,
    // zachte demping (lerp 0.08 per frame bij 60 fps) richting de scrollpositie
    set(p) { target = MathUtils.clamp(p, 0, 1); if (!raf) { last = performance.now(); raf = requestAnimationFrame(tick); } },
    jump(p) { target = progress = MathUtils.clamp(p, 0, 1); render(); },
    get progress() { return progress; },
    still(p) { api.jump(p); return canvas.toDataURL("image/jpeg", 0.9); },
  };
  return api;
}

// koppeling met de pagina: GSAP ScrollTrigger (scrub 1.2). Kaartjes en knoppen regelt drie.js (sec._tour).
export function mountTour(sec, opts = {}) {
  const stage = sec.querySelector(".salon3d__stage");
  const canvas = document.createElement("canvas");
  canvas.className = "salon3d__canvas";
  canvas.setAttribute("aria-hidden", "true");
  stage.appendChild(canvas);
  let salon;
  try { salon = createSalon(canvas, opts); } catch (e) { canvas.remove(); return Promise.reject(e); }
  salon.loaded.catch(() => canvas.remove());
  const ui = p => sec._tour && sec._tour(p);

  return salon.loaded.then(() => {
    // te traag (bv. computer zonder videokaart-versnelling)? Dan blijft de foto met de kaartjes staan.
    if (!salon.speedTest() && !opts.force) { canvas.remove(); salon.renderer.dispose(); throw new Error("rondleiding te traag (" + salon.ms.toFixed(0) + " ms)"); }
    const state = { p: 0 };
    const st = ScrollTrigger.create({
      trigger: sec, start: "top top", end: "bottom bottom", scrub: 0.6,
      animation: gsap.to(state, { p: 1, ease: "none", onUpdate: () => { salon.set(state.p); ui(state.p); } }),
    });
    state.p = st.progress; salon.jump(st.progress); ui(st.progress);
    requestAnimationFrame(() => canvas.classList.add("is-ready"));
    sec.classList.add("is-live");
    let rt = 0;
    addEventListener("resize", () => { cancelAnimationFrame(rt); rt = requestAnimationFrame(() => { salon.resize(); ScrollTrigger.refresh(); }); }, { passive: true });
    return salon;
  });
}
