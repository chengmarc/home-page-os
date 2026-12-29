# Agent notes

## Release status

A version moves from left to right. Checked on 2026-12-29; update the table at every step.

| Store | 📁 In this folder | 📤 Submitted | 🌍 Public |
|---|---|---|---|
| Chrome Web Store | 2.1.1, unreleased | 2.1.0 | 2.1.0 |
| Edge Add-ons | 2.1.1, unreleased | 2.1.0 | 2.0.1 |
| Firefox Add-ons | 2.1.1, unreleased | 2.1.0 | 2.1.0 |

- 2.1.1 holds, since 2.1.0: the Apache 2.0 license (was CC0), the website as the extension's home page
  (`homepage_url`), the author's name always underlined in the About window, and the code and styling behind the phone
  page's language links, which only the website shows. Also the light on the glass's rim, which now falls from the top
  left (`--glass-rim` in `styles/base.css`), and a dock with less blur, so the wallpaper's texture shows through.
  The store badges are `badges/chrome.svg` and so on, were `badges/badge-chrome.svg`.
  The website opens with the About window on every load; the extension doesn't.
  Windows look thinner: a fainter rim (`--glass-rim-window`) and a softer shadow without the tight one at the edge.
  The words in every language but English, and the store summaries, rewritten to read as native, not as translated
  English; the languages in the user's order, in Settings too. The store name says what it is, in each language
  (`appName`; no "macOS" in it, Apple's trademark); `short_name` stays Home Page OS.

## To release

1. Set the version in `packaging/manifest.json` and in `#aboutVersion` in `src/index.html`, then run
   `python packaging/build.py`.
2. Try `build/chrome/` (Load unpacked) and the Firefox zip (`about:debugging`, Load Temporary Add-on) in a new tab.
3. If the look changed, run `python promo/generator/render.py`, and commit what it changes in `src/site/`.
4. Upload the zips in `dist/`: the Chrome one to Chrome and Edge, the Firefox one to Firefox. Each store's fields are in
   `promo/listing/`, the images in `promo/out/store/`. Chrome and Edge take screenshots per language
   (`promo/out/store/<language>/`); Firefox takes one set, with captions per language. Before uploading, check that
   every language's screenshot 3 has the same site icons: they come from the network, and a slow one is swapped for another.
5. Update the table above.

A push to main publishes the website. Everything in `src/site/` is then at `https://home.chengmarc.com/assets/site/`, for
posts elsewhere.

## When the release package changes

If a change alters what ships in `dist/` (the extension zips) and the current version has already been
released or submitted to a store:

1. Bump the version, in `packaging/manifest.json` and `#aboutVersion` in `src/index.html`.
2. Mark the new version as unreleased, in the table above.

If the current version is already marked unreleased, don't bump again; add the change to its notes. `dist/site/` is the
website, not a release: a change only there needs no bump. Never rebuild a released version's package from changed code
under the same number.

## Order of languages

Wherever they are listed: English, Spanish, French, Portuguese, German, Russian, Chinese, Japanese (the user's order, as
in Koi Pond). Settings, the website's links and the sitemap follow `src/scripts/i18n.js`.

## To do

- **SEO.** Aim for organic discovery without outreach. Direction agreed with the user on 2026-12-21: see "SEO direction"
  below, with what's done and what's open.
- **Outreach.** Find YouTubers and other content creators who might cover Home Page OS, and draft a message to each.
  The agent drafts the contact list and the messages; the user reviews and sends them. Nothing goes out without the
  user's approval.

## PRs

To awesome lists. Checked on 2026-12-29; update the table when one changes. Nothing is submitted without the user's
approval, and commits, PRs and issues there carry no Claude attribution, by the user's decision.

| List                                | PR         | Status                                                 |
| ----------------------------------- | ---------- | ------------------------------------------------------ |
| xyNNN/awesome-chrome (Productivity) | #227, #346 | ✅ Merged                                               |
| syxanash/awesome-web-desktops       | issue #135 | ✅ Listed, under the new name                           |
| jnmcfly/awesome-startpage (Static)  | #59        | ⏳ Open since 2026-09-23; slow, last merge 2026-10-19   |
| crx8-com/awesome-firefox-extensions | none       | 🤔 Maybe: new, no stars, run by an extension directory |

- Skipped: gendotnew/firefox-extensions and awesome-soft/awesome-firefox-extensions (untouched since 2022 and 2019).
  See Koi Pond's `AGENTS.md` for the Chrome lists skipped.

## SEO direction

Agreed with the user on 2026-12-21 after research into Google's 2025–2026 guidance and what similar projects do. Read
this before any SEO work, so the next session does not redo the research. The user prefers discussing direction over a
fixed checklist of steps.

### Positioning

In order of priority:

1. **The macOS look.** Lead with it. Generic "replace the new tab page" is crowded (Bonjourr, Momentum, Tabliss and
   hundreds of others), so do not compete there head-on.
2. **A whole OS in one HTML page.** The secondary angle. It speaks to developers and tinkerers, who share and link
   on their own, which is how discovery without outreach happens.
3. **Privacy: no account, everything saved in the browser.** Never "nothing leaves the browser": links' addresses go to
   icon services (`promo/listing/PRIVACY.md`). Third. Many small no-account new tab extensions already say
   this, so it supports the other two rather than standing alone.

### Competitors (as of 2026-12)

- **macOS-style new tab:** Mac New Tab by Amith-B (about 10K Chrome users, 4.9 stars, dock and a Launchpad-like
  bookmark view; the closest rival), Sequoia Tab, xtab, ArchiTab, Favorites Start Page ("Big Sur inspired"). Small
  players, so the niche is winnable.
- **macOS in the browser:** many GitHub demos (StarKnightt/macos-web is even "a macOS desktop in a single HTML file").
  Most are toys with fake apps. The difference to stress: Home Page OS is the macOS desktop you use every day, built
  from your real bookmarks.
- **Privacy / no account:** Openmarks, mtab, PureStart, Zero Startpage and others. Crowded.

### Principles

- **Stand out by what others using AI can't copy**, not by volume: the product itself (it is a working desktop the
  moment the page loads), the user's own story and opinions, and original data from real tests (for example measured
  load time and memory of popular new tab pages, with the method published).
- **Few, genuinely useful pages.** Google's scaled content abuse policy (enforced hard in the 2026 core updates) hits
  mass-made "X vs Y" and "alternatives" pages. Its May 2026 guide on optimizing for AI features says it is "still SEO"
  and that making many pages for query variants is a violation.
- **Skip:** `llms.txt` (Google ignores it; large studies found no effect on AI citations), FAQ markup (FAQ rich
  results ended May 2026), the keywords meta tag, made-up or self-serving ratings.
- **Measure, then change.** Once Search Console is set up, decide from its query data rather than guessing.
- **The user's story is theirs to write.** The agent may shape and polish it but must not invent it. Uses: a short
  "why I built this" on the page, and a build write-up on making an OS in one HTML file.

### Found in the audit (2026-12-21)

Fixed on 2026-12-21: the broken `og:image` and JSON-LD images (now `src/site/social-preview.jpg`, written by
`promo/generator/render.py`), `robots.txt` with a `Sitemap:` line, `sitemap.xml`, a descriptive `<title>` and
description led by the macOS look, `og:site_name`, `alternateName`, the keywords tag removed. What only the website, the
README and posts elsewhere need is in `src/site/`, which `packaging/build.py` leaves out of the extension.

Also on 2026-12-21, by the user's decision: **on a phone, the website is a marketing page, not the app**
(`styles/landing.css`, the `<main class="landing">` block in `index.html`, `landing.*` strings in `i18n.js`). Google
indexes the phone view, which until then showed only the sample bookmarks' names. The extension never shows it: a
narrow extension window keeps the icon grid (`html.is-ext`, set in `util.js`). "Home Page OS" in the landing page is
the page's only `<h1>`.

Language pages (2026-12-21): the website is built, not served from `src/` directly. `packaging/build_site.py`
builds `dist/site/` (not in git): a page per language (`/`, `/en/`, `/es/`, `/fr/`…) with its words, `<title>`,
description, canonical and `hreflang` already in the HTML, `robots.txt` and `sitemap.xml` at the root, and every
other file of `src/` under `assets/` (the pages use a relative `<base href>`, so `dist/site/` also opens from disk). Apart from `src/site/`, the website's
own pictures and `robots.txt`, `src/` stays flat, shared by the extension and the site; the user considered and declined Koi Pond's `extension/` `shared/` `site/` split, since
here both use the same page. `src/index.html` and `i18n.js` stay the single source (the user insisted on this);
never commit generated pages. Page titles and descriptions are the `meta.title` and `meta.description` strings in
`i18n.js`. `/en/` exists by the user's choice; its canonical is `/`. Workers Builds runs the script before deploying
(build command `python3 packaging/build_site.py`).

Still open:

- `WebApplication` JSON-LD has no `aggregateRating` or `review`, which Google requires for a software rich result.
- Search Console is not known to be set up for `home.chengmarc.com`; ask the user.

### Risks to settle before pushing the macOS angle

- Say "macOS-style" or "inspired by macOS", never anything implying Apple made or endorses it ("macOS" is Apple's
  trademark; stores check this).
