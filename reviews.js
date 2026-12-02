/* ===== Total Beauty Enschede – reviews.js =====
   Haalt automatisch de echte Google-score en de nieuwste 4- en 5-sterren-reviews op
   via de Google Places API (New). Zonder sleutel of bij een fout blijven de vaste reviews staan. */
(() => {
  const CFG = window.TB_CONFIG || {};
  const CACHE_KEY = "tb-reviews-v1";
  const CACHE_MS = 60 * 60 * 1000; // 1 uur; Cloudflare bewaart Google-antwoord ook 1 uur, dus geen extra kosten
  const NEW_DAYS = 45;                   // reviews jonger dan dit krijgen het label "Nieuw"
  const T = (nl, en) => (window.TB_I18N && window.TB_I18N.lang === "en" ? en : nl);

  const esc = s => String(s || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n, d = 1) => Number(n).toFixed(d).replace(".", T(",", "."));

  const readCache = () => {
    try { const c = JSON.parse(localStorage.getItem(CACHE_KEY)); if (c && Date.now() - c.ts < CACHE_MS) return c.data; } catch (e) {}
    return null;
  };
  const writeCache = data => { try { localStorage.setItem(CACHE_KEY, JSON.stringify({ ts: Date.now(), data })); } catch (e) {} };

  const fetchPlace = async () => {
    // via onze eigen Cloudflare-functie: de Google-sleutel blijft geheim
    const res = await fetch("/api/reviews", { headers: { "Accept": "application/json" } });
    if (!res.ok) throw new Error("reviews " + res.status);
    return res.json();
  };

  /* Teller die soepel naar de nieuwe waarde loopt */
  const countTo = (el, to, dec, suffix = "") => {
    if (!el) return;
    const from = parseFloat(String(el.textContent).replace(",", ".")) || 0, t0 = performance.now(), dur = 1400;
    const step = t => { const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3); el.textContent = fmt(from + (to - from) * e, dec) + suffix; if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };

  let lastData = null;

  const render = data => {
    lastData = data;
    // 1. Echte Google-score + aantal (gaat mee omhoog én omlaag, zoals op Google)
    if (typeof data.rating === "number") {
      countTo(document.getElementById("googleRating"), data.rating, 1);
      ["heroGoogleRating", "chipGoogle"].forEach(id => { const el = document.getElementById(id); if (el) el.textContent = fmt(data.rating) + "★"; });
      const st = document.getElementById("statGoogle");
      if (st) { st.dataset.count = String(data.rating); if (st.textContent.trim() !== "0") countTo(st, data.rating, 1); }
      const box = document.getElementById("scoreGoogle"); if (box) { box.classList.remove("is-updated"); void box.offsetWidth; box.classList.add("is-updated"); }
    }
    const cnt = document.getElementById("googleCount");
    if (cnt && data.userRatingCount) cnt.textContent = `${data.userRatingCount} ${T("reviews", "reviews")}`;

    // 2. Alleen 4- en 5-sterren-reviews met tekst, nieuwste eerst
    const good = (data.reviews || [])
      .filter(r => r.rating >= 4 && ((r.text && r.text.text) || (r.originalText && r.originalText.text)))
      .sort((a, b) => new Date(b.publishTime) - new Date(a.publishTime));
    const track = document.getElementById("reviewsTrack");
    if (!track || !good.length) return;

    track.querySelectorAll(".review--live").forEach(n => n.remove());
    const names = new Set(good.map(r => (r.authorAttribution && r.authorAttribution.displayName || "").trim().toLowerCase()));
    // vaste reviews van dezelfde persoon verbergen, zodat niemand dubbel staat
    track.querySelectorAll(".review:not(.review--live)").forEach(card => {
      const n = (card.querySelector("cite") || {}).textContent || "";
      card.hidden = names.has(n.trim().toLowerCase());
    });

    const frag = document.createDocumentFragment();
    good.forEach((r, i) => {
      const a = r.authorAttribution || {};
      const text = (r.text && r.text.text) || r.originalText.text;
      const isNew = r.publishTime && (Date.now() - new Date(r.publishTime)) / 864e5 <= NEW_DAYS;
      const card = document.createElement("article");
      card.className = "review review--live" + (isNew ? " review--new" : "");
      card.style.animationDelay = `${i * 120}ms`;
      card.innerHTML =
        `${isNew ? `<span class="review__new">${T("Nieuw", "New")}</span>` : ""}` +
        `<div class="stars" aria-label="${r.rating} ${T("sterren", "stars")}">${"★".repeat(Math.round(r.rating))}${"☆".repeat(5 - Math.round(r.rating))}</div>` +
        `<p>“${esc(text.trim())}”</p>` +
        `<cite>${a.uri ? `<a href="${esc(a.uri)}" target="_blank" rel="noopener nofollow">${esc(a.displayName)}</a>` : esc(a.displayName)}</cite>` +
        `<span class="review__meta">${esc(r.relativePublishTimeDescription || "")} · Google</span>`;
      card.setAttribute("data-no-i18n", "");
      frag.appendChild(card);
    });
    track.prepend(frag);
    track.scrollLeft = 0;
    if (window.TB_initReviewDots) window.TB_initReviewDots();
  };

  const run = async () => {
    if (CFG.liveReviews === false) return; // uitgezet → vaste reviews blijven staan
    const cached = readCache();
    if (cached) { render(cached); return; }
    try { const f = +localStorage.getItem(CACHE_KEY + "-fail"); if (f && Date.now() - f < 60 * 60 * 1000) return; } catch (x) {} // na een fout 1 uur wachten
    try {
      const data = await fetchPlace();
      writeCache(data);
      render(data);
    } catch (e) {
      try { localStorage.setItem(CACHE_KEY + "-fail", String(Date.now())); } catch (x) {}
      console.warn("Live reviews niet geladen, vaste reviews blijven staan.", e.message);
    }
  };

  document.addEventListener("langchange", () => { if (lastData) render(lastData); });

  // direct ophalen: de Google-score staat ook in de hero en bij de cijfers.
  // Cloudflare bewaart het antwoord 1 uur, dus dit kost bijna geen Google-aanvragen.
  const later = () => (window.requestIdleCallback ? requestIdleCallback(run, { timeout: 3000 }) : setTimeout(run, 1500));
  if (document.readyState === "complete") later(); else addEventListener("load", later);
})();
