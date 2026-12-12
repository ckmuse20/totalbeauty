/* Total Beauty – 3D-rondleiding door de salon (Three.js + GSAP ScrollTrigger).
   Dit kleine script regelt de kaartjes en de knoppen "Vorige/Volgende stop".
   De 3D-motor (drie-motor.js) wordt pas geladen als iemand gaat scrollen, zodat de pagina snel blijft. */
(() => {
  const sec = document.getElementById("rondleiding");
  if (!sec) return;
  const STOPS = [0.18, 0.44, 0.7, 0.96];         // zelfde als in de motor
  // vaste, niet-overlappende intervallen per kaartje
  const RANGES = [[0, 0.24], [0.26, 0.49], [0.51, 0.74], [0.76, 1.01]];
  const cards = [...sec.querySelectorAll(".salon3d__card")];
  const bar = sec.querySelector(".salon3d__bar i");
  const count = sec.querySelector(".salon3d__count b");
  const prev = sec.querySelector('[data-stop="prev"]');
  const next = sec.querySelector('[data-stop="next"]');

  const range = () => {
    const top = sec.getBoundingClientRect().top + scrollY;
    return [top, top + sec.offsetHeight - innerHeight];
  };
  const progress = () => {
    const [a, b] = range();
    return b > a ? Math.min(1, Math.max(0, (scrollY - a) / (b - a))) : 0;
  };

  // kaartje alleen rond een stop; daartussen is de salon helemaal vrij in beeld
  let active = -2, near = 0;
  sec._tour = p => {
    let i = -1;
    RANGES.forEach(([a, b], k) => { if (p >= a && p < b) i = k; });
    // teller volgt altijd het kaartje dat in beeld is; tussen twee kaartjes de dichtstbijzijnde stop
    near = i >= 0 ? i : STOPS.reduce((best, s, k) => (Math.abs(p - s) < Math.abs(p - STOPS[best]) ? k : best), 0);
    if (bar) bar.style.transform = "scaleX(" + p.toFixed(4) + ")";
    if (count) count.textContent = near + 1;
    if (prev) prev.disabled = p <= STOPS[0] + 0.01;
    if (next) next.disabled = p >= STOPS[3] - 0.01;
    if (i === active) return;
    active = i;
    cards.forEach((c, k) => c.classList.toggle("is-active", k === i));
  };

  const go = dir => {
    const p = progress();
    let k;
    if (dir > 0) { k = STOPS.findIndex(s => s > p + 0.02); if (k < 0) k = STOPS.length - 1; }
    else { k = -1; STOPS.forEach((s, j) => { if (s < p - 0.02) k = j; }); if (k < 0) k = 0; }
    const [a, b] = range();
    scrollTo({ top: Math.round(a + (b - a) * STOPS[k]), behavior: "smooth" });
  };
  if (prev) prev.addEventListener("click", () => go(-1));
  if (next) next.addEventListener("click", () => go(1));

  // zolang de motor nog niet draait: kaartjes volgen gewoon de scroll
  addEventListener("scroll", () => { if (!sec.classList.contains("is-live")) sec._tour(progress()); }, { passive: true });
  sec._tour(progress());

  // onderbalk (telefoon) wegschuiven zolang je in de rondleiding bent
  new IntersectionObserver(es => document.body.classList.toggle("in-tour", es[0].isIntersecting), { threshold: 0.02 }).observe(sec);

  // ---- 3D-motor laden
  const c = navigator.connection;
  if (c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || ""))) return;   // databesparing: foto blijft staan
  let soft = false;
  try {
    const t = document.createElement("canvas");
    const gl = t.getContext("webgl2") || t.getContext("webgl");
    if (!gl) return;                                                         // geen WebGL: foto blijft staan
    // tekent de browser zonder videokaart (software)? Dan lichter tekenen; de motor test zelf of het vlot genoeg gaat
    const dbg = gl.getExtension("WEBGL_debug_renderer_info");
    const name = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : "";
    soft = /swiftshader|basic render|llvmpipe|softpipe|software|warp/i.test(name);
    const lose = gl.getExtension("WEBGL_lose_context"); if (lose) lose.loseContext();
  } catch (e) { return; }
  const force = /[?&]3d=forceer/.test(location.search);

  let near3d = false, interacted = false, started = false;
  const go3d = () => {
    if (started || !near3d || !interacted) return;
    started = true;
    import("./drie-motor.js?v=6").then(m => m.mountTour(sec, { soft, force })).catch(() => {});
  };
  new IntersectionObserver(es => { near3d = es[0].isIntersecting; go3d(); }, { rootMargin: "150% 0px" }).observe(sec);
  const first = () => {
    interacted = true; go3d();
    ["scroll", "touchstart", "wheel", "keydown"].forEach(e => removeEventListener(e, first));
  };
  const arm = () => ["scroll", "touchstart", "wheel", "keydown"].forEach(e => addEventListener(e, first, { passive: true }));
  if (document.readyState === "complete") arm(); else addEventListener("load", arm);
})();
