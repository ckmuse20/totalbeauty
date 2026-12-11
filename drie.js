/* 3D-modellen bij de behandelingen. Laadt de 3D-motor pas als de sectie bijna in beeld is,
   en alleen op toestellen die het aankunnen. Anders blijft de foto van het model staan. */
(() => {
  const slots = [...document.querySelectorAll(".panel__3d")];
  if (!slots.length || !("IntersectionObserver" in window)) return;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const c = navigator.connection;
  if (c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || ""))) return;
  if ((navigator.deviceMemory && navigator.deviceMemory < 3) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4)) return;
  const section = document.getElementById("behandelingen");
  if (!section) return;
  const io = new IntersectionObserver(es => {
    if (!es.some(e => e.isIntersecting)) return;
    io.disconnect();
    const t = document.createElement("canvas");
    const gl = t.getContext("webgl2");
    if (!gl) return;
    const lose = gl.getExtension("WEBGL_lose_context"); if (lose) lose.loseContext();
    import("./drie-motor.js?v=1").then(m => m.start(slots)).catch(() => {});
  }, { rootMargin: "400px 0px" });
  io.observe(section);
})();
