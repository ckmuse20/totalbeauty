// Total Beauty – 3D-rondleiding: de camera uit Blender volgt de scroll.
// Licht is in Blender ingebakken (vertex-kleuren), dus de telefoon hoeft bijna niets te rekenen.
import {
  WebGLRenderer, Scene, AnimationMixer, LoopOnce, PMREMGenerator, ACESFilmicToneMapping,
  SRGBColorSpace, MeshBasicMaterial, Color, MathUtils
} from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const URL_GLB = "3d/salon.glb?v=1";

export function start(stage, getProgress, opts = {}) {
  const still = !!opts.still;
  const canvas = document.createElement("canvas");
  canvas.className = "salon3d__canvas";
  canvas.setAttribute("aria-hidden", "true");
  let renderer;
  try {
    renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "low-power", preserveDrawingBuffer: still });
  } catch (e) { return Promise.reject(e); }
  const coarse = matchMedia("(pointer: coarse)").matches;
  const maxDpr = still ? 1 : Math.min(window.devicePixelRatio || 1, coarse ? 1.5 : 1.75);
  let dpr = maxDpr;
  renderer.setPixelRatio(dpr);
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0xf6efe6, 1);

  const scene = new Scene();
  scene.background = new Color(0xf6efe6);
  const pmrem = new PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();

  let camera, mixer, duration = 1, baseFov = 50, ready = false;

  function resize() {
    const r = stage.getBoundingClientRect();
    const w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    renderer.setSize(w, h, false);
    if (camera) {
      camera.aspect = w / h;
      // staand scherm: verticale kijkhoek vergroten zodat er links/rechts genoeg salon te zien blijft
      const hf = 2 * Math.atan(Math.tan(MathUtils.degToRad(baseFov) / 2) * (16 / 9));
      const want = Math.min(hf, MathUtils.degToRad(78));
      const vfov = 2 * Math.atan(Math.tan(want / 2) / camera.aspect);
      camera.fov = MathUtils.clamp(MathUtils.radToDeg(vfov), baseFov, 82);
      camera.updateProjectionMatrix();
    }
    need = true;
  }

  const loaded = new GLTFLoader().loadAsync(URL_GLB).then(gltf => {
    gltf.scene.traverse(o => {
      if (!o.isMesh) return;
      const m = o.material, n = (m.name || "");
      if (o.geometry.attributes.color) {
        // ingebakken licht: geen lichtberekening nodig
        o.material = new MeshBasicMaterial({ vertexColors: true, name: n });
      } else if (n === "Licht" || n === "Lucht") {
        o.material = new MeshBasicMaterial({ color: n === "Licht" ? 0xfff4e0 : 0xffecd6, name: n });
      } else {
        m.envMapIntensity = n === "Spiegel" ? 1.4 : 1.15;
      }
      o.matrixAutoUpdate = false; o.updateMatrix();
    });
    scene.add(gltf.scene);
    gltf.scene.updateMatrixWorld(true);
    camera = gltf.cameras[0];
    baseFov = camera.fov;
    mixer = new AnimationMixer(gltf.scene);
    const clip = gltf.animations[0];
    duration = clip.duration;
    const act = mixer.clipAction(clip); act.setLoop(LoopOnce); act.clampWhenFinished = true; act.play();
    stage.appendChild(canvas);
    resize();
    ready = true;
    return api;
  });

  // alleen tekenen als de scroll veranderd is en de sectie in beeld is
  let cur = -1, need = true, visible = true, raf = 0, slow = 0, frames = 0, last = 0;
  const io = new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) kick(); }, { rootMargin: "100px 0px" });
  io.observe(stage);
  addEventListener("scroll", kick, { passive: true });
  addEventListener("resize", () => { resize(); kick(); }, { passive: true });

  function kick() { if (!raf && visible && ready && !still) { last = performance.now(); raf = requestAnimationFrame(loop); } }

  function draw(p) {
    mixer.setTime(Math.min(duration - 1e-4, Math.max(0, p) * duration));
    camera.updateMatrixWorld(true);
    renderer.render(scene, camera);
  }

  function loop(now) {
    raf = 0;
    if (!visible) return;
    const dt = now - last; last = now;
    const target = getProgress();
    // zacht naar de scrollpositie toe bewegen (voelt vloeiender dan 1-op-1)
    const next = cur < 0 ? target : cur + (target - cur) * Math.min(1, dt / 90);
    const moving = Math.abs(target - next) > 0.0004;
    if (Math.abs(next - cur) > 0.00005 || need) {
      cur = moving ? next : target; need = false;
      draw(cur);
      // zelfbewaking: haperen? resolutie omlaag
      if (++frames > 10 && dt > 40) { if (++slow > 25 && dpr > 1) { dpr = 1; renderer.setPixelRatio(1); resize(); slow = 0; } }
    }
    if (moving) raf = requestAnimationFrame(loop);
  }

  const api = {
    canvas,
    show() { canvas.classList.add("is-ready"); kick(); },
    still(p) { draw(p); return canvas.toDataURL("image/jpeg", 0.9); },
    resize,
  };
  return loaded.then(a => { kick(); return a; });
}
