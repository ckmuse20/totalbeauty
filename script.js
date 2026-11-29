/* ===== Total Beauty Enschede – script.js ===== */
document.addEventListener("DOMContentLoaded", () => {

  /* Jaar in footer */
  document.getElementById("year").textContent = new Date().getFullYear();

  /* Header bij scrollen */
  const header = document.querySelector(".header");
  const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 40);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* Mobiel menu */
  const burger = document.getElementById("burger");
  burger.addEventListener("click", () => {
    const open = document.body.classList.toggle("nav-open");
    burger.setAttribute("aria-expanded", open);
  });
  document.querySelectorAll(".nav a").forEach(a =>
    a.addEventListener("click", () => {
      document.body.classList.remove("nav-open");
      burger.setAttribute("aria-expanded", "false");
    })
  );

  /* Reveal on scroll */
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("is-visible"); io.unobserve(e.target); }
    });
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach((el, i) => {
    el.style.transitionDelay = `${(i % 4) * 80}ms`;
    io.observe(el);
  });

  /* Behandelingen-tabs */
  const tabs = document.querySelectorAll(".tab");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach(t => { t.classList.remove("is-active"); t.setAttribute("aria-selected", "false"); });
      tab.classList.add("is-active");
      tab.setAttribute("aria-selected", "true");
      document.querySelectorAll(".panel").forEach(p => { p.hidden = true; p.classList.remove("is-active"); });
      const panel = document.getElementById("panel-" + tab.dataset.tab);
      panel.hidden = false;
      panel.classList.add("is-active");
    });
  });

  /* Voor & Na slider */
  const ba = document.getElementById("ba");
  const range = document.getElementById("baRange");
  const setPos = (v) => ba.style.setProperty("--pos", v + "%");
  range.addEventListener("input", (e) => setPos(e.target.value));
  setPos(range.value);

  /* Lightbox galerij */
  const items = [...document.querySelectorAll(".g-item")];
  const lb = document.getElementById("lightbox");
  const lbImg = document.getElementById("lbImg");
  const lbCap = document.getElementById("lbCap");
  let current = 0;
  const show = (i) => {
    current = (i + items.length) % items.length;
    const img = items[current].querySelector("img");
    lbImg.src = img.src;
    lbImg.alt = img.alt;
    lbCap.textContent = items[current].querySelector("figcaption").textContent;
  };
  const openLb = (i) => { show(i); lb.classList.add("is-open"); lb.setAttribute("aria-hidden", "false"); document.body.style.overflow = "hidden"; };
  const closeLb = () => { lb.classList.remove("is-open"); lb.setAttribute("aria-hidden", "true"); document.body.style.overflow = ""; };
  items.forEach((item, i) => item.addEventListener("click", () => openLb(i)));
  document.getElementById("lbClose").addEventListener("click", closeLb);
  document.getElementById("lbPrev").addEventListener("click", (e) => { e.stopPropagation(); show(current - 1); });
  document.getElementById("lbNext").addEventListener("click", (e) => { e.stopPropagation(); show(current + 1); });
  lb.addEventListener("click", (e) => { if (e.target === lb) closeLb(); });
  document.addEventListener("keydown", (e) => {
    if (!lb.classList.contains("is-open")) return;
    if (e.key === "Escape") closeLb();
    if (e.key === "ArrowLeft") show(current - 1);
    if (e.key === "ArrowRight") show(current + 1);
  });
  let touchX = null;
  lb.addEventListener("touchstart", (e) => { touchX = e.touches[0].clientX; }, { passive: true });
  lb.addEventListener("touchend", (e) => {
    if (touchX === null) return;
    const dx = e.changedTouches[0].clientX - touchX;
    if (Math.abs(dx) > 50) show(current + (dx < 0 ? 1 : -1));
    touchX = null;
  });

  /* FAQ accordion */
  document.querySelectorAll(".acc").forEach((acc) => {
    const btn = acc.querySelector(".acc__q");
    btn.addEventListener("click", () => {
      const open = acc.classList.contains("is-open");
      document.querySelectorAll(".acc").forEach(a => { a.classList.remove("is-open"); a.querySelector(".acc__q").setAttribute("aria-expanded", "false"); });
      if (!open) { acc.classList.add("is-open"); btn.setAttribute("aria-expanded", "true"); }
    });
  });

  /* Live open/gesloten status (Nederlandse tijd) */
  const schedule = {
    0: null,              // zondag
    1: null,              // maandag
    2: ["09:00", "17:00"],
    3: ["09:00", "13:00"],
    4: ["09:00", "17:30"],
    5: ["09:00", "17:30"],
    6: ["09:00", "13:00"]
  };
  const dayNames = ["zondag", "maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag"];
  const toMin = (t) => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };

  const updateStatus = () => {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Amsterdam", weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false
    }).formatToParts(new Date());
    const wd = parts.find(p => p.type === "weekday").value;
    const day = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(wd);
    const now = Number(parts.find(p => p.type === "hour").value) % 24 * 60 + Number(parts.find(p => p.type === "minute").value);

    document.querySelectorAll("#hours tr").forEach(tr => tr.classList.toggle("is-today", Number(tr.dataset.day) === day));

    const status = document.getElementById("status");
    const text = document.getElementById("statusText");
    const today = schedule[day];
    status.classList.remove("is-open", "is-closed");

    if (today && now >= toMin(today[0]) && now < toMin(today[1])) {
      status.classList.add("is-open");
      text.textContent = `Nu geopend · tot ${today[1]}`;
      return;
    }
    status.classList.add("is-closed");
    if (today && now < toMin(today[0])) {
      text.textContent = `Nu gesloten · vandaag open om ${today[0]}`;
      return;
    }
    for (let i = 1; i <= 7; i++) {
      const d = (day + i) % 7;
      if (schedule[d]) {
        text.textContent = `Nu gesloten · weer open ${i === 1 ? "morgen" : dayNames[d]} om ${schedule[d][0]}`;
        return;
      }
    }
  };
  updateStatus();
  setInterval(updateStatus, 60000);
});
