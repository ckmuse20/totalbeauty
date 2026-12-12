/* ===== Total Beauty Enschede – script.js ===== */
/* Bij verversen altijd bovenaan (voorpagina) beginnen, niet bij #over of de oude scrollpositie */
if ("scrollRestoration" in history) history.scrollRestoration = "manual";
if (location.hash) history.replaceState(null, "", location.pathname + location.search);
window.scrollTo(0, 0);
addEventListener("load", () => window.scrollTo(0, 0));
document.addEventListener("DOMContentLoaded", () => {
  const reduce = false; // effecten altijd aan, ook bij Windows-instelling "animatie-effecten uit"
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];

  $("#year").textContent = new Date().getFullYear();

  /* Google Maps pas laden na klik (AVG) */
  const mapBox = $("#mapConsent"), mapBtn = $("#mapLoad");
  if (mapBox && mapBtn) mapBtn.addEventListener("click", () => {
    const f = document.createElement("iframe");
    f.title = "Kaart Total Beauty Enschede"; f.src = mapBox.dataset.src;
    f.referrerPolicy = "no-referrer-when-downgrade"; f.allowFullscreen = true;
    mapBox.replaceWith(f);
  });

  /* Header, scroll-progress & mobiele actiebalk */
  const header = $(".header"), progress = $("#progress"), mbar = $(".mbar");
  const onScroll = () => {
    const y = window.scrollY, max = document.documentElement.scrollHeight - innerHeight;
    header.classList.toggle("is-scrolled", y > 40);
    progress.style.transform = `scaleX(${max > 0 ? y / max : 0})`;
    if (mbar) mbar.classList.toggle("is-visible", y > innerHeight * 0.6);
  };
  onScroll();
  addEventListener("scroll", onScroll, { passive: true });

  /* Geen zoom op telefoon (ook niet op iPhone met knijpen/dubbeltikken) */
  ["gesturestart", "gesturechange"].forEach(ev => document.addEventListener(ev, e => e.preventDefault(), { passive: false }));

  /* Mobiel menu */
  const burger = $("#burger");
  const setMenu = (open) => {
    document.body.classList.toggle("nav-open", open);
    burger.setAttribute("aria-expanded", open);
    const T = window.TB_I18N ? window.TB_I18N.t : (nl) => nl;
    burger.setAttribute("aria-label", open ? T("Menu sluiten", "Close menu") : T("Menu openen", "Open menu"));
  };
  burger.addEventListener("click", () => setMenu(!document.body.classList.contains("nav-open")));
  $$(".nav a, .logo").forEach(a => a.addEventListener("click", () => setMenu(false)));
  addEventListener("keydown", e => { if (e.key === "Escape") setMenu(false); });
  // menu open + telefoon draaien / venster groter maken: pagina mag nooit vast blijven zitten
  matchMedia("(min-width: 960px)").addEventListener("change", e => { if (e.matches) setMenu(false); });

  /* Hero-slideshow */
  const slides = $$(".hero__slides img"), dots = $$(".hero__dots button");
  let cur = 0, timer;
  const go = (i) => {
    slides[cur].classList.remove("is-active"); dots[cur].classList.remove("is-active");
    cur = (i + slides.length) % slides.length;
    if (slides[cur].dataset.src && !slides[cur].getAttribute("src")) slides[cur].src = slides[cur].dataset.src;
    slides[cur].classList.add("is-active"); dots[cur].classList.add("is-active");
  };
  const auto = () => { clearInterval(timer); if (!reduce) timer = setInterval(() => go(cur + 1), 5500); };
  dots.forEach((d, i) => d.addEventListener("click", () => { go(i); auto(); }));
  // andere hero-foto's pas laden als de pagina klaar is, zodat de eerste foto zo snel mogelijk verschijnt
  const loadSlides = () => slides.forEach(img => { if (img.dataset.src && !img.getAttribute("src")) img.src = img.dataset.src; });
  if (document.readyState === "complete") setTimeout(loadSlides, 1200); else addEventListener("load", () => setTimeout(loadSlides, 1200));
  auto();

  /* Wisselende woorden */
  const words = $$("#rotator span"); let w = 0;
  words[0].classList.add("is-in");
  if (!reduce) setInterval(() => {
    const prev = words[w]; prev.classList.remove("is-in"); prev.classList.add("is-out");
    setTimeout(() => prev.classList.remove("is-out"), 700);
    w = (w + 1) % words.length; words[w].classList.add("is-in");
  }, 2200);

  /* Gouden glinsters in de hero (één keer een gloei-sprite tekenen, daarna alleen kopiëren = veel lichter) */
  const cv = $("#sparkles");
  if (cv && !reduce) {
    const startSparkles = () => {
      const ctx = cv.getContext("2d"); let parts = [], W, H;
      const dpr = Math.min(devicePixelRatio || 1, 1.5);
      const size = () => { W = cv.offsetWidth; H = cv.offsetHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); };
      size(); addEventListener("resize", size);
      const S = 32, spr = document.createElement("canvas"); spr.width = spr.height = S;
      const sc = spr.getContext("2d"), gr = sc.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
      gr.addColorStop(0, "rgba(255,240,210,1)"); gr.addColorStop(.18, "rgba(236,211,166,.95)"); gr.addColorStop(.45, "rgba(236,211,166,.25)"); gr.addColorStop(1, "rgba(236,211,166,0)");
      sc.fillStyle = gr; sc.fillRect(0, 0, S, S);
      const n = innerWidth < 700 ? 28 : 55;
      for (let i = 0; i < n; i++) parts.push({ x: Math.random() * W, y: Math.random() * H, r: Math.random() * 1.8 + .4, s: Math.random() * .35 + .1, p: Math.random() * Math.PI * 2 });
      let visible = true;
      new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(cv);
      const tick = () => {
        if (visible && !document.hidden) {
          ctx.clearRect(0, 0, W, H);
          for (const q of parts) {
            q.y -= q.s; q.p += .03; if (q.y < -5) { q.y = H + 5; q.x = Math.random() * W; }
            ctx.globalAlpha = (Math.sin(q.p) + 1) / 2 * .8 + .1;
            const d = q.r * 7; ctx.drawImage(spr, q.x - d / 2, q.y - d / 2, d, d);
          }
        }
        requestAnimationFrame(tick);
      };
      tick();
    };
    // pas starten als de pagina klaar is, zodat de eerste weergave niet wordt vertraagd
    const later = () => (window.requestIdleCallback ? requestIdleCallback(startSparkles, { timeout: 2500 }) : setTimeout(startSparkles, 1200));
    if (document.readyState === "complete") later(); else addEventListener("load", later);
  }

  /* Reveal on scroll */
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add("is-visible"); io.unobserve(e.target); } });
  }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
  $$(".reveal").forEach((el, i) => { el.style.transitionDelay = `${(i % 4) * 90}ms`; io.observe(el); });

  /* Tellers */
  const cio = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (!e.isIntersecting) return; cio.unobserve(e.target);
      // de echte waarde staat al in de HTML; alleen optellen als animaties mogen
      if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const el = e.target, end = parseFloat(el.dataset.count), dec = +(el.dataset.decimals || 0), t0 = performance.now(), dur = 1800;
      const fmt = v => dec ? v.toFixed(dec).replace(".", ",") : Math.round(v).toLocaleString("nl-NL") + "+";
      const step = (t) => { const k = Math.min(1, (t - t0) / dur), ease = 1 - Math.pow(1 - k, 3); el.textContent = fmt(k >= 1 ? end : end * ease); if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    });
  }, { threshold: .5 });
  $$("[data-count]").forEach(el => cio.observe(el));

  /* Scroll-parallax op foto's (telefoon én laptop) */
  if (!reduce) {
    const px = $$(".g-item img, .panel__media img, .collage__sub--b").map(el => ({ el, k: el.classList.contains("collage__sub--b") ? -.12 : .08 }));
    let pxTick = false;
    const pxRun = () => {
      pxTick = false; const vh = innerHeight;
      px.forEach(({ el, k }) => {
        const r = (el.parentElement || el).getBoundingClientRect();
        if (r.bottom < -100 || r.top > vh + 100) return;
        let y = (r.top + r.height / 2 - vh / 2) * k;
        if (el.tagName === "IMG" && !el.classList.contains("collage__sub")) { const lim = r.height * .055; y = Math.max(-lim, Math.min(lim, y)); }
        el.style.setProperty("--py", y.toFixed(1) + "px");
      });
    };
    addEventListener("scroll", () => { if (!pxTick) { pxTick = true; requestAnimationFrame(pxRun); } }, { passive: true });
    requestAnimationFrame(pxRun);
  }

  /* Magnetische knoppen & parallax (alleen met muis) */
  if (matchMedia("(hover: hover) and (pointer: fine)").matches && !reduce) {
    $$(".magnetic").forEach(b => {
      b.addEventListener("mousemove", e => { const r = b.getBoundingClientRect(); b.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * .25}px, ${(e.clientY - r.top - r.height / 2) * .35}px)`; });
      b.addEventListener("mouseleave", () => { b.style.transform = ""; });
    });
    const glow = document.createElement("div"); glow.className = "cursor-glow"; document.body.appendChild(glow);
    addEventListener("mousemove", e => { glow.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`; glow.classList.add("is-on"); }, { passive: true });
    document.addEventListener("mouseleave", () => glow.classList.remove("is-on"));
    const vis = $(".hero__visual");
    $(".hero").addEventListener("mousemove", e => {
      const x = e.clientX / innerWidth - .5, y = e.clientY / innerHeight - .5;
      vis.style.translate = `${x * -18}px ${y * -14}px`;
    });
    $$(".review, .stat").forEach(c => {
      c.addEventListener("mousemove", e => { const r = c.getBoundingClientRect(); const x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; c.style.transform = `perspective(700px) rotateX(${y * -8}deg) rotateY(${x * 8}deg) translateY(-6px)`; });
      c.addEventListener("mouseleave", () => { c.style.transform = ""; });
    });
  }

  /* Behandelingen-tabs */
  const tabs = $$(".tab");
  tabs.forEach(tab => tab.addEventListener("click", () => {
    tabs.forEach(t => { t.classList.remove("is-active"); t.setAttribute("aria-selected", "false"); });
    tab.classList.add("is-active"); tab.setAttribute("aria-selected", "true");
    tab.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
    $$(".panel").forEach(p => { p.hidden = true; p.classList.remove("is-active"); });
    const panel = $("#panel-" + tab.dataset.tab); panel.hidden = false; panel.classList.add("is-active");
    panel.querySelectorAll(".reveal--img").forEach(m => m.classList.add("is-visible"));
  }));
  $$(".panel__media").forEach(m => io.observe(m));

  /* Voor & Na */
  const ba = $("#ba"), range = $("#baRange"), hint = $("#baHint");
  const setPos = v => ba.style.setProperty("--pos", v + "%");
  range.addEventListener("input", e => { setPos(e.target.value); hint && hint.classList.add("is-hidden"); });
  setPos(range.value);
  // kleine demo-animatie zodra hij in beeld komt
  new IntersectionObserver(([e], o) => {
    if (!e.isIntersecting || reduce) return; o.disconnect();
    const t0 = performance.now();
    const anim = t => { const k = Math.min(1, (t - t0) / 1800); const v = 50 + Math.sin(k * Math.PI * 2) * 22; setPos(v); range.value = v; if (k < 1) requestAnimationFrame(anim); else { setPos(50); range.value = 50; } };
    requestAnimationFrame(anim);
  }, { threshold: .6 }).observe(ba);

  /* Reviews-carousel: 1 review tegelijk, schuift automatisch door, zelf swipen kan ook.
     Lange reviews krijgen "Lees meer". Opnieuw op te bouwen als er live reviews binnenkomen. */
  const track = $("#reviewsTrack");
  const tr = (nl, en) => (window.TB_I18N ? window.TB_I18N.t(nl, en) : nl);
  const AUTO_MS = 5500, IDLE_MS = 9000;
  let rcNear = false, rcCards = [], rcDots = [], rcIdx = 0, rcTimer = null, rcIdle = null, rcInView = false, rcHover = false, rcPaused = false, rcScrollT = null;

  const rcSetupMore = () => {
    rcCards.forEach(card => {
      const p = $("p", card); if (!p) return;
      let btn = $(".review__more", card);
      if (!btn) {
        btn = document.createElement("button"); btn.type = "button"; btn.className = "review__more"; btn.setAttribute("data-no-i18n", "");
        btn.addEventListener("click", () => {
          const open = p.classList.toggle("is-clamped") === false;
          btn.textContent = open ? tr("Lees minder", "Read less") : tr("Lees meer", "Read more");
          btn.setAttribute("aria-expanded", String(open));
          rcPaused = open; // open review: niet wegschuiven tijdens het lezen
          if (!open) rcPauseFor();
        });
        p.after(btn);
      }
      p.classList.add("is-clamped");
      const long = p.scrollHeight > p.clientHeight + 2;
      if (!long) p.classList.remove("is-clamped");
      btn.hidden = !long;
      btn.textContent = tr("Lees meer", "Read more"); btn.setAttribute("aria-expanded", "false");
    });
    rcPaused = false;
  };

  const rcGo = (i, smooth = true) => {
    if (!rcCards.length) return;
    rcIdx = (i + rcCards.length) % rcCards.length;
    const c = rcCards[rcIdx];
    track.scrollTo({ left: c.offsetLeft - (track.clientWidth - c.offsetWidth) / 2, behavior: smooth && !reduce ? "smooth" : "auto" });
  };
  const rcTick = () => {
    clearTimeout(rcTimer);
    rcTimer = setTimeout(() => {
      if (rcInView && !rcHover && !rcPaused && !document.hidden) rcGo(rcIdx + 1);
      rcTick();
    }, AUTO_MS);
  };
  // na zelf swipen/klikken even wachten en dan weer automatisch verder
  const rcPauseFor = () => { clearTimeout(rcIdle); rcHover = true; rcIdle = setTimeout(() => { rcHover = false; rcTick(); }, IDLE_MS); };

  const rcSync = () => {
    const mid = track.scrollLeft + track.clientWidth / 2; let best = 0, bd = Infinity;
    rcCards.forEach((card, i) => { const d = Math.abs(card.offsetLeft + card.offsetWidth / 2 - mid); if (d < bd) { bd = d; best = i; } });
    rcIdx = best; rcDots.forEach((d, i) => d.classList.toggle("is-active", i === best));
  };

  window.TB_initReviewDots = () => {
    if (!track) return;
    const old = track.closest(".reviews__carousel").parentElement.querySelector(".reviews__dots"); if (old) old.remove();
    rcCards = $$(".review", track).filter(c => !c.hidden);
    const dotsWrap = document.createElement("div"); dotsWrap.className = "reviews__dots";
    rcCards.forEach((_, i) => { const d = document.createElement("span"); d.addEventListener("click", () => { rcGo(i); rcPauseFor(); }); dotsWrap.appendChild(d); });
    track.closest(".reviews__carousel").after(dotsWrap);
    rcDots = $$("span", dotsWrap);
    rcIdx = 0; track.scrollLeft = 0; rcTick();
    if (rcInView || rcNear) { rcSetupMore(); rcSync(); }
  };

  if (track) {
    track.addEventListener("scroll", () => { clearTimeout(rcScrollT); rcScrollT = setTimeout(rcSync, 80); }, { passive: true });
    ["pointerdown", "touchstart", "wheel", "keydown"].forEach(ev => track.addEventListener(ev, rcPauseFor, { passive: true }));
    track.addEventListener("keydown", e => { if (e.key === "ArrowRight") rcGo(rcIdx + 1); if (e.key === "ArrowLeft") rcGo(rcIdx - 1); });
    const car = track.closest(".reviews__carousel");
    if (car) {
      car.addEventListener("mouseenter", e => { if (window.matchMedia("(hover: hover)").matches) rcHover = true; });
      car.addEventListener("mouseleave", () => { if (window.matchMedia("(hover: hover)").matches) { clearTimeout(rcIdle); rcHover = false; } });
      const prev = $(".reviews__nav--prev", car), next = $(".reviews__nav--next", car);
      if (prev) prev.addEventListener("click", () => rcGo(rcIdx - 1));
      if (next) next.addEventListener("click", () => rcGo(rcIdx + 1));
    }
    new IntersectionObserver(([e]) => { rcInView = e.isIntersecting; }, { threshold: .35 }).observe(track);
    // "Lees meer" pas uitmeten als de reviews in de buurt komen (scheelt rekenwerk bij het laden)
    new IntersectionObserver(([e], o) => { if (e.isIntersecting) { rcNear = true; rcSetupMore(); rcSync(); o.disconnect(); } }, { rootMargin: "600px 0px" }).observe(track);
    let rcW = innerWidth;
    addEventListener("resize", () => { if (innerWidth === rcW) return; rcW = innerWidth; rcSetupMore(); rcGo(rcIdx, false); });
    document.addEventListener("langchange", () => rcSetupMore());
  }
  window.TB_initReviewDots();

  /* Video's: alleen afspelen als ze in beeld zijn */
  const vio = new IntersectionObserver(entries => {
    entries.forEach(e => { const v = e.target; if (e.isIntersecting) { v.preload = "auto"; v.play().catch(() => {}); } else v.pause(); });
  }, { threshold: .45 });
  $$(".reel video").forEach(v => vio.observe(v));
  /* Video-afbeeldingen pas laden als je in de buurt bent (snellere eerste weergave) */
  const pio = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { const v = e.target; if (v.dataset.poster) v.poster = v.dataset.poster; pio.unobserve(v); } }), { rootMargin: "800px 0px" });
  $$(".reel video").forEach(v => pio.observe(v));

  /* Lightbox */
  const items = $$(".g-item"), lb = $("#lightbox"), lbImg = $("#lbImg"), lbCap = $("#lbCap");
  let li = 0;
  const show = i => { li = (i + items.length) % items.length; const img = $("img", items[li]); lbImg.src = img.src; lbImg.alt = img.alt; lbCap.textContent = $("figcaption", items[li]).textContent; };
  const openLb = i => { show(i); lb.classList.add("is-open"); lb.inert = false; document.body.style.overflow = "hidden"; };
  const closeLb = () => { lb.classList.remove("is-open"); lb.inert = true; document.body.style.overflow = ""; };
  items.forEach((it, i) => it.addEventListener("click", () => openLb(i)));
  $("#lbClose").addEventListener("click", closeLb);
  $("#lbPrev").addEventListener("click", e => { e.stopPropagation(); show(li - 1); });
  $("#lbNext").addEventListener("click", e => { e.stopPropagation(); show(li + 1); });
  lb.addEventListener("click", e => { if (e.target === lb) closeLb(); });
  addEventListener("keydown", e => { if (!lb.classList.contains("is-open")) return; if (e.key === "Escape") closeLb(); if (e.key === "ArrowLeft") show(li - 1); if (e.key === "ArrowRight") show(li + 1); });
  let tx = null;
  lb.addEventListener("touchstart", e => { tx = e.touches[0].clientX; }, { passive: true });
  lb.addEventListener("touchend", e => { if (tx === null) return; const dx = e.changedTouches[0].clientX - tx; if (Math.abs(dx) > 50) show(li + (dx < 0 ? 1 : -1)); tx = null; });

  /* FAQ */
  $$(".acc").forEach(acc => {
    const btn = $(".acc__q", acc);
    btn.addEventListener("click", () => {
      const open = acc.classList.contains("is-open");
      $$(".acc").forEach(a => { a.classList.remove("is-open"); $(".acc__q", a).setAttribute("aria-expanded", "false"); });
      if (!open) { acc.classList.add("is-open"); btn.setAttribute("aria-expanded", "true"); }
    });
  });

  /* Live open/gesloten (Nederlandse tijd) */
  const schedule = { 0: null, 1: null, 2: ["09:00", "17:00"], 3: ["09:00", "13:00"], 4: ["09:00", "17:30"], 5: ["09:00", "17:30"], 6: ["09:00", "13:00"] };
  const dayNames = { nl: ["zondag", "maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag"], en: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"] };
  const toMin = t => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };
  const updateStatus = () => {
    const T = window.TB_I18N ? window.TB_I18N.t : (nl) => nl;
    const L = window.TB_I18N && window.TB_I18N.lang === "en" ? "en" : "nl";
    const parts = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Amsterdam", weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(new Date());
    const day = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(parts.find(p => p.type === "weekday").value);
    const now = Number(parts.find(p => p.type === "hour").value) % 24 * 60 + Number(parts.find(p => p.type === "minute").value);
    $$("#hours tr").forEach(tr => tr.classList.toggle("is-today", Number(tr.dataset.day) === day));
    const status = $("#status"), text = $("#statusText"), today = schedule[day];
    status.classList.remove("is-open", "is-closed");
    if (today && now >= toMin(today[0]) && now < toMin(today[1])) { status.classList.add("is-open"); text.textContent = T(`Nu geopend · tot ${today[1]}`, `Open now · until ${today[1]}`); return; }
    status.classList.add("is-closed");
    if (today && now < toMin(today[0])) { text.textContent = T(`Nu gesloten · vandaag open om ${today[0]}`, `Closed now · opens today at ${today[0]}`); return; }
    for (let i = 1; i <= 7; i++) { const d = (day + i) % 7; if (schedule[d]) { text.textContent = T(`Nu gesloten · weer open ${i === 1 ? "morgen" : dayNames.nl[d]} om ${schedule[d][0]}`, `Closed now · opens ${i === 1 ? "tomorrow" : dayNames.en[d]} at ${schedule[d][0]}`); return; } }
  };
  document.addEventListener("langchange", () => { updateStatus(); setMenu(document.body.classList.contains("nav-open")); });
  updateStatus(); setInterval(updateStatus, 60000);
});
