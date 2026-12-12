// Total Beauty – live 3D-rondleiding door de salon (Three.js + GSAP ScrollTrigger).
// Het licht is vooraf in Blender (Cycles) gebakken in een lightmap; de telefoon rekent alleen het beeld uit.
import {
  WebGLRenderer, Scene, PerspectiveCamera, PMREMGenerator, ACESFilmicToneMapping, PCFSoftShadowMap,
  SRGBColorSpace, NoColorSpace, MeshStandardMaterial, MeshBasicMaterial, Color, Vector3, TextureLoader,
  RepeatWrapping, CatmullRomCurve3, HemisphereLight, MathUtils, DoubleSide, LinearMipmapLinearFilter
} from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Reflector } from "three/examples/jsm/objects/Reflector.js";
import { BufferGeometry, Float32BufferAttribute } from "three";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const V = "4";
const BASE = "3d/";
const LM_SCALE = 4;            // zie lm2img.py: lightmap = (licht / 4) ^ (1/2.2)

// Blender (x rechts, y naar achter, z omhoog) -> three (x, z, -y)
const b = (x, y, z) => new Vector3(x, z, -y);

// camerapad: [voortgang, positie, kijkpunt] (in Blender-coördinaten, meters)
// stops: 1 ingang/zithoek, 2 de 4 kappersplekken, 3 wasruimte, 4 kassa
export const STOPS = [0.18, 0.44, 0.7, 0.96];
const KEYS = [
  [0.00, [9.15, 2.25, 1.62], [6.6, 2.2, 1.5], [[9.15, 2.25, 1.55], [6.6, 2.0, 1.2]]],
  [0.10, [7.55, 2.35, 1.62], [3.6, 1.4, 1.2], [[7.7, 2.9, 1.55], [3.8, 1.6, 1.15]]],
  [0.15, [5.75, 3.05, 1.64], [2.0, 0.8, 1.15], [[7.0, 4.2, 1.55], [3.59, 2.11, 1.15]]],
  [0.21, [5.75, 3.05, 1.64], [2.0, 0.8, 1.15], [[7.0, 4.2, 1.55], [3.59, 2.11, 1.15]]],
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
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance", preserveDrawingBuffer: !!opts.still });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = false;           // schaduwen zitten al in de gebakken lightmap
  renderer.shadowMap.type = PCFSoftShadowMap;

  const scene = new Scene();
  scene.background = new Color(0xeae7e2);
  const camera = new PerspectiveCamera(45, 1, 0.1, 40);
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
  let refl = null;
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
    // echte spiegels: één reflectie voor alle 4 (ze hangen in hetzelfde vlak), alleen als ze in beeld zijn
    mirrors.forEach(o => { if (!Array.isArray(o.material)) o.visible = false; });
    const pos = [], idx = [];
    for (const y of [3.2, 4.5, 5.8, 7.1]) {
      const k = pos.length / 3, u0 = y - 0.39, u1 = y + 0.39, v0 = 0.86, v1 = 2.44;
      pos.push(u0, v0, 0, u1, v0, 0, u1, v1, 0, u0, v1, 0);
      idx.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    const g = new BufferGeometry(); g.setAttribute("position", new Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    const w = Math.round(innerWidth * Math.min(devicePixelRatio || 1, 1.5) * 0.6), h = Math.round(innerHeight * Math.min(devicePixelRatio || 1, 1.5) * 0.6);
    refl = new Reflector(g, { textureWidth: w, textureHeight: h, color: 0x8c8884, clipBias: 0.003 });
    refl.material.polygonOffset = true; refl.material.polygonOffsetFactor = -1; refl.material.polygonOffsetUnits = -1;
    // ruim vóór de lijst (lijst-voorkant op x = 0.052), geen z-fighting
    refl.position.set(0.078, 0, 0); refl.rotation.y = Math.PI / 2;
    scene.add(refl);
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
    if (refl) refl.visible = true;
    pmrem.dispose();
    scene.environment = env.texture;
    ready = true;
    resize();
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

  function updateResponsiveCamera() {
    const w = canvas.clientWidth || canvas.parentElement.clientWidth, h = canvas.clientHeight || canvas.parentElement.clientHeight;
    mobile = innerWidth < 768;
    camera.aspect = w / Math.max(1, h);
    camera.fov = mobile ? 60 : 45;
    camera.updateProjectionMatrix();
  }

  function resize() {
    const w = canvas.parentElement.clientWidth, h = canvas.parentElement.clientHeight;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(w, h, false);
    if (refl) refl.getRenderTarget().setSize(Math.round(w * renderer.getPixelRatio() * 0.6), Math.round(h * renderer.getPixelRatio() * 0.6));
    updateResponsiveCamera();
    render();
  }

  let target = 0, raf = 0, last = 0;
  function tick(now) {
    raf = 0;
    const k = 1 - Math.pow(1 - 0.08, Math.min(4, (now - last) / 16.67)); last = now;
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
    renderer, camera, scene, loaded, resize, render, updateResponsiveCamera,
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
    const state = { p: 0 };
    const st = ScrollTrigger.create({
      trigger: sec, start: "top top", end: "bottom bottom", scrub: 1,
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
