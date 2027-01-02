# Agent notes

## Release status

A version moves from left to right. Checked on 2026-12-31; update the table at every step.

| Store            | 📁 In this folder | 📤 Submitted | 🌍 Public |
| ---------------- | ----------------- | ------------ | --------- |
| Chrome Web Store | 2.1.1             | 2.1.1        | 2.1.1     |
| Edge Add-ons     | 2.1.1             | 2.1.1        | 2.0.1     |
| Firefox Add-ons  | 2.1.1             | 2.1.1        | 2.1.1     |

**Before changing what ships in `dist/`** (the extension zips), look at the version in this folder:

- **Released or submitted anywhere:** bump it in `packaging/manifest.json` and in `#aboutVersion` in `src/index.html`, and
  mark the new one as unreleased in the table.
- **Marked unreleased:** don't bump again; add the change to its notes.

Never rebuild a released version's package from changed code under the same number.

The website (home.chengmarc.com) isn't part of a release: every push to main publishes it. But it shares
`src/` with the extension, so a change there counts as one to what ships, unless it's in `src/site/`.

## To do

- **SEO.** Ask the user whether Search Console is set up for `home.chengmarc.com`. And `WebApplication` in the page's
  JSON-LD has no `aggregateRating` or `review`, which Google requires for a software rich result.
- **Outreach.** Find YouTubers and other content creators who might cover Home Page OS, and draft a message to each.
  The agent drafts the contact list and the messages; the user reviews and sends them. Nothing goes out without the
  user's approval.
- **Awesome lists.** [awesome-lists.md](promo/awesome-lists.md) has our PRs and what each is waiting for. Nothing is submitted
  without the user's approval, and nothing there carries Claude attribution, by the user's decision.

## To release

1. Set the version in `packaging/manifest.json` and in `#aboutVersion` in `src/index.html`, then run
   `python packaging/build.py`.
2. Try `build/chrome/` (Load unpacked) and the Firefox zip (`about:debugging`, Load Temporary Add-on) in a new tab.
3. If the look changed, run `python promo/generator/render.py`, and commit what it changes in `src/site/`.
4. Upload the zips in `dist/`: the Chrome one to Chrome and Edge, the Firefox one to Firefox. Each store's fields are in
   `promo/listing/`, the images in `promo/out/store/`. Chrome and Edge take screenshots per language
   (`promo/out/store/<language>/`); Firefox takes one set, with captions per language. Before uploading, check that
   every language's screenshot 3 has the same site icons: they come from the network, and a slow one is swapped for another.
5. Update the table at the top.

## Where things are

| Folder                                  | What's in it                                                                            | Careful                                                                                                                   |
| --------------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `src/`                                  | The page, which is both the extension and the website                                   | Flat on purpose: the user declined splitting it into `extension/`, `shared/` and `site/`, as both use the same page        |
| `src/index.html`, `src/scripts/i18n.js` | The page, and every word on it in each language                                         | The only source, by the user's decision: never commit a generated page                                                    |
| `src/site/`                             | What only the website, the README and posts elsewhere need                              | Left out of the extension. Posts can show its files, at `https://home.chengmarc.com/assets/site/`: moving one breaks them |
| `packaging/`                            | The manifest, the builds, and the store name and summary in each language (`_locales/`) |                                                                                                                           |
| `promo/listing/`                        | Each store's fields and texts                                                           | `PRIVACY.md` can't move: the listings link to it                                                                          |
| `promo/generator/`                      | What draws the images and the video                                                     |                                                                                                                           |
| `promo/out/`                            | What's uploaded by hand                                                                 | Not in git: `render.py` makes the images again                                                                            |

Files made by a script, and by which one, are listed in `.gitattributes`: never edit those by hand.

## How the website works

`packaging/build_site.py` builds `dist/site/`, a page for each language; the top of the script says how. Decided:

- **On a phone it's a marketing page, not the app, by the user's decision (2026-12-21):** `styles/landing.css`, the
  `<main class="landing">` block in `index.html`, and the `landing.*` words in `i18n.js`.
  "Home Page OS" there is the page's only `<h1>`, and Google indexes the phone view.
- **The extension never shows that page:** a narrow window keeps the icon grid (`html.is-ext`, set in `util.js`).
- **The website opens with the About window on every load;** the extension doesn't.
- **`/en/` exists by the user's choice;** its canonical is `/`.

## Names and words

- Say "macOS-style" or "inspired by macOS", never anything implying Apple made or endorses it ("macOS" is Apple's
  trademark; stores check this).
- **The store name** says what it is, in each language (`appName` in `packaging/_locales/`), with no "macOS" in it.
  `short_name` stays Home Page OS.
- **Languages** are always listed in the user's order: English, Spanish, French, Portuguese, German,
  Russian, Chinese, Japanese. Settings, the website's links and the sitemap follow `src/scripts/i18n.js`.

## SEO direction

Aim for organic discovery without outreach, as agreed with the user after research into Google's guidance and similar
projects. Read this before any SEO work. The user prefers discussing direction over a fixed checklist.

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
