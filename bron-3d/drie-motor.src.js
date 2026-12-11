// Total Beauty – 3D-modellen bij de behandelingen (alleen geladen op sterke toestellen).
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, DirectionalLight, HemisphereLight,
  PMREMGenerator, ACESFilmicToneMapping, SRGBColorSpace, Mesh, PlaneGeometry,
  MeshBasicMaterial, CanvasTexture, Box3, Vector3, MathUtils
} from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const BASE = "3d/";
const V = "1";
// houding per model (graden): x-kantel, z-kantel, schaal
const POSE = {
  schaar: { x: -70, z: 0, s: 1.15, y: 0.02 },
  verfkom: { x: 14, z: 0, s: 0.95, y: -0.03 },
  serum: { x: 6, z: -10, s: 0.98, y: 0 },
  tiara: { x: 16, z: 0, s: 1.0, y: -0.02 },
};

export function start(slots, opts = {}) {
  const still = !!opts.still; // voor het maken van de fallback-afbeeldingen
  const canvas = document.createElement("canvas");
  canvas.className = "panel__3d-canvas";
  canvas.setAttribute("aria-hidden", "true");
  let renderer;
  try {
    renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "low-power", preserveDrawingBuffer: still });
  } catch (e) { return; }
  const maxDpr = still ? 2 : Math.min(window.devicePixelRatio || 1, matchMedia("(pointer: coarse)").matches ? 1.5 : 2);
  let dpr = maxDpr;
  renderer.setPixelRatio(dpr);
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new Scene();
  const pmrem = new PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  scene.environmentIntensity = 0.9;
  scene.add(new HemisphereLight(0xfff4e6, 0xc9a46c, 0.6));
  const key = new DirectionalLight(0xfff1dc, 1.6); key.position.set(2, 3, 2.5); scene.add(key);
  const rim = new DirectionalLight(0xffd9c4, 1.0); rim.position.set(-2.5, 1.5, -2); scene.add(rim);

  const camera = new PerspectiveCamera(30, 1, 0.1, 20);
  camera.position.set(0, 0.2, 2.15);
  camera.lookAt(0, 0, 0);

  // zachte schaduw eronder (goedkoop: één plaatje)
  const sc = document.createElement("canvas"); sc.width = sc.height = 64;
  const g = sc.getContext("2d"); const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, "rgba(90,60,35,.38)"); grd.addColorStop(1, "rgba(90,60,35,0)");
  g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
  const shadow = new Mesh(new PlaneGeometry(1.2, 1.2), new MeshBasicMaterial({ map: new CanvasTexture(sc), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = -0.52; scene.add(shadow);

  const holder = new Group(); scene.add(holder);
  const loader = new GLTFLoader();
  const cache = {};
  let current = null, currentName = null, appear = 1;

  function tune(root) {
    root.traverse(o => {
      if (!o.isMesh) return;
      const m = o.material; const n = (m.name || "").toLowerCase();
      if (n.startsWith("glas")) { m.transparent = true; m.opacity = 0.32; m.roughness = 0.04; m.metalness = 0; m.depthWrite = false; m.envMapIntensity = 1.6; o.renderOrder = 2; }
      if (n.startsWith("serum")) { m.transparent = true; m.opacity = 0.88; m.roughness = 0.1; o.renderOrder = 1; }
      if (n.startsWith("goud") || n.startsWith("staal") || n.startsWith("rose")) m.envMapIntensity = 1.25;
      if (n.startsWith("parel") || n.startsWith("steen")) m.envMapIntensity = 1.4;
    });
  }

  function load(name) {
    if (!cache[name]) cache[name] = loader.loadAsync(BASE + name + ".glb?v=" + V).then(gltf => {
      const root = gltf.scene; tune(root);
      const box = new Box3().setFromObject(root); const c = box.getCenter(new Vector3());
      root.position.sub(c);
      const p = POSE[name] || { x: 0, z: 0, s: 1, y: 0 };
      const inner = new Group(); inner.add(root);
      inner.rotation.set(MathUtils.degToRad(p.x), 0, MathUtils.degToRad(p.z));
      inner.scale.setScalar(p.s); inner.position.y = p.y;
      const outer = new Group(); outer.add(inner); return outer;
    });
    return cache[name];
  }

  function show(name) {
    currentName = name;
    return load(name).then(obj => {
      if (currentName !== name) return;
      if (current) holder.remove(current);
      current = obj; holder.add(obj); appear = 0; kick();
      canvas.classList.add("is-ready");
    }).catch(() => {});
  }

  function mount(slot) {
    if (!slot) return;
    slot.appendChild(canvas);
    resize();
    show(slot.dataset.model);
  }

  function resize() {
    const r = canvas.parentElement ? canvas.parentElement.getBoundingClientRect() : { width: 200 };
    const s = Math.max(64, Math.round(r.width));
    renderer.setSize(s, s, false);
    camera.aspect = 1; camera.updateProjectionMatrix();
  }

  // interactie: horizontaal slepen draait, verticaal scrollen blijft werken
  let spin = 0, vel = 0, dragging = false, lastX = 0, scrollTilt = 0;
  canvas.addEventListener("pointerdown", e => { dragging = true; lastX = e.clientX; vel = 0; canvas.setPointerCapture(e.pointerId); kick(); });
  canvas.addEventListener("pointermove", e => { if (!dragging) return; const d = (e.clientX - lastX) * 0.012; spin += d; vel = d; lastX = e.clientX; kick(); });
  const up = () => { dragging = false; };
  canvas.addEventListener("pointerup", up); canvas.addEventListener("pointercancel", up);
  addEventListener("scroll", () => {
    const r = canvas.getBoundingClientRect();
    scrollTilt = MathUtils.clamp((r.top + r.height / 2) / innerHeight - 0.5, -0.6, 0.6);
    kick();
  }, { passive: true });
  addEventListener("resize", () => { if (canvas.isConnected) { resize(); kick(); } }, { passive: true });

  // alleen renderen als het zichtbaar is
  let visible = true, raf = 0, last = 0, slowFrames = 0, frames = 0;
  const io = new IntersectionObserver(es => { visible = es[0].isIntersecting; kick(); });
  io.observe(canvas);
  document.addEventListener("visibilitychange", kick);

  function kick() { if (!raf && visible && !document.hidden && !still) { last = performance.now(); raf = requestAnimationFrame(loop); } }

  function frame(t, dt) {
    if (!dragging) { vel *= 0.94; spin += vel + dt * 0.35; }
    appear = Math.min(1, appear + dt * 2.2);
    const e = 1 - Math.pow(1 - appear, 3);
    holder.rotation.y = spin;
    holder.rotation.x = scrollTilt * 0.12;
    holder.position.y = Math.sin(t * 1.4) * 0.025;
    holder.scale.setScalar(0.85 + 0.15 * e);
    shadow.material.opacity = 0.6 + Math.cos(t * 1.4) * 0.15;
    renderer.render(scene, camera);
  }

  function loop(now) {
    raf = 0;
    if (!visible || document.hidden) return;
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    frame(now / 1000, dt);
    // zelfbewaking: te traag? eerst resolutie omlaag, daarna stoppen (foto blijft staan)
    frames++;
    if (frames > 20) {
      slowFrames = dt > 0.034 ? slowFrames + 1 : Math.max(0, slowFrames - 1);
      if (slowFrames > 45) {
        if (dpr > 1) { dpr = 1; renderer.setPixelRatio(1); resize(); slowFrames = 0; }
        else { canvas.classList.remove("is-ready"); io.disconnect(); return; }
      }
    }
    raf = requestAnimationFrame(loop);
  }

  // tabs volgen
  document.querySelectorAll(".tab").forEach(tab => tab.addEventListener("click", () => {
    const slot = document.querySelector("#panel-" + tab.dataset.tab + " .panel__3d");
    if (slot && slot !== canvas.parentElement) { canvas.classList.remove("is-ready"); mount(slot); }
  }));

  const active = document.querySelector(".panel.is-active .panel__3d") || slots[0];
  mount(active);
  // de rest alvast op de achtergrond ophalen als de browser niets te doen heeft
  const idle = window.requestIdleCallback || (f => setTimeout(f, 1500));
  if (!still) idle(() => slots.forEach(s => load(s.dataset.model)));

  // hulpje voor het maken van stilstaande fallback-afbeeldingen
  return {
    async still(name, angle) {
      await show(name); appear = 1; spin = angle; vel = 0; scrollTilt = 0;
      holder.rotation.set(0, angle, 0); holder.position.y = 0; holder.scale.setScalar(1);
      renderer.render(scene, camera);
      return canvas.toDataURL("image/png");
    }
  };
}
