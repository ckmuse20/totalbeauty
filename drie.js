/* Total Beauty – 3D-rondleiding door de salon (scroll-animatie).
   Dit bestandje is klein: het regelt de tekstkaartjes en de foto's per stop.
   De 3D-motor (drie-motor.js) wordt pas geladen als de sectie bijna in beeld is,
   en alleen op toestellen die het aankunnen. Anders blijven de foto's staan. */
(() => {
  const sec = document.getElementById("rondleiding");
  if (!sec) return;
  const stage = sec.querySelector(".salon3d__stage");
  const cards = [...sec.querySelectorAll(".salon3d__card")];
  const stills = [...sec.querySelectorAll(".salon3d__still")];
  const bar = sec.querySelector(".salon3d__bar i");
  const N = cards.length;

  const progress = () => {
    const r = sec.getBoundingClientRect();
    const run = r.height - innerHeight;
    return run > 0 ? Math.min(1, Math.max(0, -r.top / run)) : 0;
  };

  let active = -1;
  function update() {
    const p = progress();
    const i = Math.min(N - 1, Math.round(p * (N - 1)));
    if (bar) bar.style.transform = "scaleX(" + p.toFixed(4) + ")";
    if (i === active) return;
    active = i;
    cards.forEach((c, k) => c.classList.toggle("is-active", k === i));
    stills.forEach((s, k) => {
      s.classList.toggle("is-active", k === i);
      if (Math.abs(k - i) <= 1 && s.dataset.src) { s.src = s.dataset.src; s.removeAttribute("data-src"); }
    });
  }
  let ticking = false;
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; update(); }); } }, { passive: true });
  update();

  // ---- 3D alleen op toestellen die het aankunnen
  if (!("IntersectionObserver" in window)) return;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const c = navigator.connection;
  if (c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || ""))) return;
  if ((navigator.deviceMemory && navigator.deviceMemory < 3) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4)) return;

  const io = new IntersectionObserver(es => {
    if (!es.some(e => e.isIntersecting)) return;
    io.disconnect();
    const t = document.createElement("canvas");
    const gl = t.getContext("webgl2");
    if (!gl) return;
    const lose = gl.getExtension("WEBGL_lose_context"); if (lose) lose.loseContext();
    import("./drie-motor.js?v=2")
      .then(m => m.start(stage, progress))
      .then(api => { sec.classList.add("is-3d"); api.show(); })
      .catch(() => {});
  }, { rootMargin: "600px 0px" });
  // pas na het laden én de eerste echte scroll/aanraking: de eerste weergave blijft zo snel
  const arm = () => {
    removeEventListener("scroll", arm); removeEventListener("touchstart", arm); removeEventListener("wheel", arm);
    io.observe(sec);
  };
  const wait = () => { addEventListener("scroll", arm, { passive: true, once: true }); addEventListener("touchstart", arm, { passive: true, once: true }); addEventListener("wheel", arm, { passive: true, once: true }); };
  if (document.readyState === "complete") wait(); else addEventListener("load", wait, { once: true });
})();
