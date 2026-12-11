/* Total Beauty – 3D-rondleiding door de salon (scroll-animatie).
   De beelden zijn vooraf fotorealistisch gerenderd in Blender (Cycles). Tijdens het scrollen
   tonen we steeds het juiste beeld op een canvas.
   Zo ziet het er "echt" uit en hoeft de telefoon niets in 3D te rekenen. */
(() => {
  const sec = document.getElementById("rondleiding");
  if (!sec) return;
  const stage = sec.querySelector(".salon3d__stage");
  const poster = sec.querySelector(".salon3d__poster");
  const cards = [...sec.querySelectorAll(".salon3d__card")];
  const bar = sec.querySelector(".salon3d__bar i");
  const N = 143;                      // aantal beelden per reeks
  const STOPS = [0, 46, 94, 142];     // beelden waar de kaartjes horen
  const V = "3";

  const progress = () => {
    const r = sec.getBoundingClientRect();
    const run = r.height - innerHeight;
    return run > 0 ? Math.min(1, Math.max(0, -r.top / run)) : 0;
  };

  // ---- kaartjes + voortgangsbalk
  let active = -1;
  function cardsUpdate(p) {
    // kaartje alleen rond een stop tonen, daartussen is de hele salon in beeld
    const f = p * (N - 1);
    let i = -1;
    STOPS.forEach((s, k) => { if (Math.abs(f - s) < (k === 0 || k === STOPS.length - 1 ? 16 : 10)) i = k; });
    if (bar) bar.style.transform = "scaleX(" + p.toFixed(4) + ")";
    if (i === active) return;
    active = i;
    cards.forEach((c, k) => c.classList.toggle("is-active", k === i));
  }

  // ---- beeldreeks
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const c = navigator.connection;
  // "minder beweging" (bijv. Windows: animatie-effecten uit) laat de rondleiding gewoon werken:
  // het beeld beweegt alleen als je zelf scrolt. Alleen bij databesparing laden we 4 beelden.
  const light = !!(c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || "")));
  const set = () => (innerWidth / innerHeight < 0.85 ? "staand" : "breed");
  let kind = set();
  const canvas = document.createElement("canvas");
  canvas.className = "salon3d__canvas";
  canvas.setAttribute("aria-hidden", "true");
  const ctx = canvas.getContext("2d", { alpha: false });
  let imgs = [], started = false, gen = 0;

  const src = (k, i) => "3d/" + k + "/" + String(i + 1).padStart(3, "0") + ".webp?v=" + V;

  function load(order) {
    const g = gen;
    let n = 0;
    const next = () => {
      if (g !== gen) return;
      if (n >= order.length) return;
      const i = order[n++];
      const im = new Image();
      im.decoding = "async";
      im.onload = () => {
        if (g !== gen) return;
        imgs[i] = im;
        if (Math.abs(i - cur * (N - 1)) < 4 || shown === -1) draw(true);
        next();
      };
      im.onerror = next;
      im.src = src(kind, i);
    };
    for (let k = 0; k < 6; k++) next(); // 6 tegelijk
  }

  function start() {
    if (started) return;
    started = true;
    gen++;
    imgs = new Array(N);
    shown = -1;
    if (!canvas.isConnected) stage.appendChild(canvas);
    resize();
    // eerst de stops, dan grof naar fijn: zo is er snel iets te zien en wordt het steeds vloeiender
    const order = [...STOPS];
    if (!light) for (const step of [16, 8, 4, 2, 1]) for (let i = 0; i < N; i += step) if (!order.includes(i)) order.push(i);
    load(order);
  }

  function resize() {
    const r = stage.getBoundingClientRect();
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(r.width * dpr);
    canvas.height = Math.round(r.height * dpr);
    draw(true);
  }

  function nearest(i) {
    for (let d = 0; d < N; d++) {
      if (i - d >= 0 && imgs[i - d]) return i - d;
      if (i + d < N && imgs[i + d]) return i + d;
    }
    return -1;
  }

  function cover(im, alpha) {
    const cw = canvas.width, ch = canvas.height;
    const s = Math.max(cw / im.naturalWidth, ch / im.naturalHeight);
    const w = im.naturalWidth * s, h = im.naturalHeight * s;
    ctx.globalAlpha = alpha;
    ctx.drawImage(im, (cw - w) / 2, (ch - h) / 2, w, h);
  }

  let cur = 0, shown = -1;
  function draw(force) {
    if (!started) return;
    let f = cur * (N - 1);
    if (light) f = STOPS.reduce((a, s) => (Math.abs(s - f) < Math.abs(a - f) ? s : a), 0);
    // vloeiend: tussen twee opeenvolgende beelden zacht overvloeien
    const i0 = Math.floor(f), t = f - i0;
    const a = nearest(i0);
    if (a < 0) return;
    const b = a === i0 && i0 + 1 < N && imgs[i0 + 1] ? i0 + 1 : -1;
    const key = b > 0 ? a + t.toFixed(2) : String(a);
    if (!force && key === shown) return;
    shown = key;
    cover(imgs[a], 1);
    if (b > 0 && t > 0.02) cover(imgs[b], t);
    ctx.globalAlpha = 1;
    if (!canvas.classList.contains("is-ready")) {
      canvas.classList.add("is-ready");
      if (poster) setTimeout(() => { poster.style.visibility = "hidden"; }, 600);
    }
  }

  // zacht meebewegen met de scroll
  let target = 0, raf = 0;
  function tick() {
    raf = 0;
    const d = target - cur;
    cur = Math.abs(d) < 0.0002 ? target : cur + d * (reduce ? 1 : 0.3);
    draw(false);
    if (cur !== target) raf = requestAnimationFrame(tick);
  }
  function onScroll() {
    const p = progress();
    cardsUpdate(p);
    target = p;
    if (!raf) raf = requestAnimationFrame(tick);
  }
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", () => {
    if (!started) return;
    const k = set();
    if (k !== kind) { kind = k; started = false; start(); } else resize();
  }, { passive: true });
  cardsUpdate(progress());

  // pas na het laden én de eerste scroll/aanraking beginnen, als de sectie in de buurt komt
  if (!("IntersectionObserver" in window)) return;
  const io = new IntersectionObserver(es => {
    if (es.some(e => e.isIntersecting)) { io.disconnect(); start(); onScroll(); }
  }, { rootMargin: "120% 0px" });
  const EV = ["scroll", "touchstart", "wheel", "keydown"];
  const arm = () => { EV.forEach(e => removeEventListener(e, arm)); io.observe(sec); };
  const wait = () => EV.forEach(e => addEventListener(e, arm, { passive: true }));
  if (document.readyState === "complete") wait(); else addEventListener("load", wait, { once: true });
})();
