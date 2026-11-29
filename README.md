# Total Beauty Enschede – website

Statische website (HTML/CSS/JS), 100% gratis te hosten via GitHub Pages.

## Gratis live zetten via GitHub Pages
1. Maak een gratis account op https://github.com
2. Klik rechtsboven op **+ → New repository**, naam bijv. `totalbeauty`, zet op **Public**, klik **Create repository**.
3. Klik **uploading an existing file** en sleep `index.html`, `style.css`, `script.js`, `README.md` én de map `images/` erin → **Commit changes**.
4. Ga naar **Settings → Pages** → bij *Source* kies **Deploy from a branch**, branch **main**, map **/(root)** → **Save**.
5. Na ±1 minuut staat de site live op `https://<jouw-gebruikersnaam>.github.io/totalbeauty/`

(Alternatief: koppel de repo aan Vercel of Netlify en klik **Deploy** – ook gratis.)

## Eigen foto's plaatsen
Download foto's van @gul.totalbeauty en vervang de bestanden in `images/` met **exact dezelfde naam**:

| Bestand | Waar op de site |
|---|---|
| hero.jpg | Grote foto bovenaan (liggend, min. 1600px breed) |
| salon.jpg | Over ons (staand) |
| kleuren.jpg, knippen.jpg, bruid.jpg, nagels.jpg | Behandelingen-tabs |
| voor.jpg, na.jpg | Voor & Na-schuifbalk (zelfde uitsnede!) |
| galerij-1.jpg t/m galerij-8.jpg | Fotogalerij |

In GitHub: open de map `images` → **Add file → Upload files** → sleep de nieuwe foto's erin → **Commit**. Tip: verklein foto's eerst (bijv. via squoosh.app) zodat de site snel blijft.

## Prijzen aanpassen
Zoek in `index.html` naar `Prijs op aanvraag` en vervang door bijv. `€ 45`.
