# Releasing the browser extension

> **Status:** `2.1.1` is unreleased. `2.1.0` was submitted to all three stores on 2026-12-25 and is live on Firefox. Update this line when Chrome and Edge have it too.

Packages the website as a **New Tab** extension for Chrome, Edge and Firefox. The extension ships the same `src/` (including `index.html`) as the site; these folders add the manifest, icons and store material.

```
packaging/
  manifest.json     MV3 manifest (Chrome/Edge); build.py adds Firefox's gecko settings
  _locales/         the name and description in each language i18n.js speaks; the stores list languages from it
  build.py          stages the packages in build/ and zips them into dist/
  render_icons.py   renders icons/ and Edge's store logo from src/app-icon.svg
  icons/            16/32/48/128 px
promo/
  generator/        render.py renders every image below from the live page;
                    promo.html and portfolio.html lay out the designed ones;
                    video.py records the page in use, into promo/out/video/
                    (not the video on YouTube, which is an earlier one)
  listing/
    chrome.md, edge.md, firefox.md
                    every field of that store, by its dashboard's own pages
    description.md  the description in each language, the same in all three
    PRIVACY.md      privacy policy (linked from the store listings)
  out/              the images uploaded by hand, by where each goes; not in git
    store/          what the three stores share: the screenshots at 1280x800,
                    the promo tiles and Edge's logo-300x300.png
    social-preview.png  uploaded in the repo's Settings
    portfolio.png   a square tile for a job profile's portfolio
src/badges/         store badges, in the README and the About window
docs/screenshots/   the screenshots again, for the README and the site's og:image
```

## Build

The icons are committed, not built, so first check they still match their source. The generator reproduces the committed files byte for byte, so `git status` should show no change to them:

```
pip install playwright && playwright install chromium
python packaging/render_icons.py
git status packaging/icons
python packaging/build.py
```

A change there means the icon was edited without rerunning its generator. Commit the new images.

Produces `dist/home-page-os-chrome-<version>.zip` (Chrome Web Store and Edge Add-ons) and `dist/home-page-os-firefox-<version>.zip` (Firefox Add-ons). Bump `version` in `packaging/manifest.json` before each store upload, and the same number in `#aboutVersion` in `src/index.html` (the About window shows it; the build stops if they differ).

In the packaged copy, the page title is set to "New Tab" (the page then puts it in its own language, `meta.newTab` in `i18n.js`). The Firefox build also sets the homepage to the same page, because Firefox opens new windows on the homepage rather than the new tab page.

## Test locally

- **Chrome / Edge:** open `chrome://extensions` (or `edge://extensions`), turn on Developer mode, click **Load unpacked**, pick `build/chrome/`, then open a new tab.
- **Firefox:** open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, pick `dist/home-page-os-firefox-*.zip`, then open a new tab.

## Publish

| Store | Upload | Dashboard |
|---|---|---|
| Chrome Web Store | `home-page-os-chrome-*.zip` | https://chrome.google.com/webstore/devconsole (one-time $5 registration) |
| Edge Add-ons | `home-page-os-chrome-*.zip` | https://partner.microsoft.com/dashboard/microsoftedge |
| Firefox Add-ons | `home-page-os-firefox-*.zip` | https://addons.mozilla.org/developers/ |

Refresh the images after a UI change, then check them before uploading:

```
pip install playwright && playwright install chromium
python promo/generator/render.py              # --no-store: only the social preview and portfolio tile
```

Listing text and privacy answers are in [`promo/listing/`](../promo/listing/), a file per store; the images, screenshots included, are in `promo/out/store/`.
