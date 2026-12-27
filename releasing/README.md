# Releasing

One extension for three stores. It ships `src/` as the website does, without `src/site/`, which is the website's own. The
website isn't part of a release: a push to main publishes it. What's submitted and public is in [AGENTS.md](../AGENTS.md).

## Cut a release

1. Set the version in `packaging/manifest.json`, and in `#aboutVersion` in `src/index.html`.
2. Build:

   ```bash
   python packaging/build.py
   ```

3. Try both packages in a new tab:
   - **Chrome, Edge:** `chrome://extensions`, Developer mode, **Load unpacked**, `build/chrome/`.
   - **Firefox:** `about:debugging#/runtime/this-firefox`, **Load Temporary Add-on**, `dist/home-page-os-firefox-*.zip`.
4. If the page's look changed, make the images again (below).
5. Upload, and fill in the listing from that store's page:

   | Store | Upload | Listing |
   |---|---|---|
   | [Chrome Web Store](https://chrome.google.com/webstore/devconsole) | `home-page-os-chrome-*.zip` | [chrome.md](../promo/listing/chrome.md) |
   | [Edge Add-ons](https://partner.microsoft.com/dashboard/microsoftedge) | `home-page-os-chrome-*.zip` | [edge.md](../promo/listing/edge.md) |
   | [Firefox Add-ons](https://addons.mozilla.org/developers/) | `home-page-os-firefox-*.zip` | [firefox.md](../promo/listing/firefox.md) |

6. Update the table in [AGENTS.md](../AGENTS.md).

## Update the images

```bash
pip install playwright pillow && playwright install chromium   # once
python promo/generator/render.py              # everything
python promo/generator/render.py --no-store   # all but the screenshots and the stores' tiles
python packaging/render_icons.py              # after a change to src/app-icon.svg
```

They go to `promo/out/`, which git doesn't keep, and are uploaded by hand: `store/` to the stores, `social-preview.png` in
the GitHub repo's settings. What the README and the website show goes to `src/site/`; commit that.

`promo/generator/video.py` records the page in use, into `promo/out/video/`. The video on YouTube is an earlier one.

## Update the website

[home.chengmarc.com](https://home.chengmarc.com/) is `src/`. To see it before pushing:

```bash
python packaging/build_site.py
python -m http.server -d dist/site
```

The words in every language are in `src/scripts/i18n.js`.

Everything in `src/site/` is at `https://home.chengmarc.com/assets/site/`, for posts elsewhere: `app-icon.png`,
`badges/chrome.png`, `screenshots/1-desktop.jpg`, `social-preview.jpg`.
