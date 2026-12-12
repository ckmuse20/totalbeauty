// Cloudflare Pages Function: /api/reviews
// Haalt Google-score en reviews op met een GEHEIME sleutel (Cloudflare-variabele PLACES_KEY).
// De sleutel staat dus niet meer in de openbare code op GitHub.
const PLACE_ID = "ChIJi-TsCA4UuEcRW3teJM3fios";

export async function onRequestGet(context) {
  const { env, request, waitUntil } = context;
  if (!env.PLACES_KEY) return json({ error: "not_configured" }, 503);

  // 24 uur bewaren bij Cloudflare (per datacenter): zo blijft het aantal Google-aanvragen ruim onder de gratis 1.000 per maand
  const cache = caches.default;
  const cacheKey = new Request(new URL("/api/reviews?v=1", request.url).toString());
  const hit = await cache.match(cacheKey);
  if (hit) return hit;

  const res = await fetch(`https://places.googleapis.com/v1/places/${PLACE_ID}?languageCode=nl`, {
    headers: { "X-Goog-Api-Key": env.PLACES_KEY, "X-Goog-FieldMask": "rating,userRatingCount,reviews,googleMapsUri" }
  });
  if (!res.ok) return json({ error: "google_" + res.status }, 502);

  const out = new Response(await res.text(), {
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=86400" }
  });
  waitUntil(cache.put(cacheKey, out.clone()));
  return out;
}

function json(obj, status) {
  return new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}
