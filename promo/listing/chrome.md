# Chrome Web Store

The name and summary aren't fields here: the store takes them, in each language, from `packaging/_locales/` (`appName` and `appDescription`).

## Store listing

### Description

[description.md](description.md), each language into its own listing.

### Category

Functionality & UI

### Language

English (the listing's default; the package's other languages come from `packaging/_locales/`)

### Store icon (128x128)

```text
packaging/icons/icon-128.png
```

### Screenshots (1280x800)

```text
promo/out/store/<language>/screenshot-1-<language>.png
promo/out/store/<language>/screenshot-2-<language>.png
promo/out/store/<language>/screenshot-3-<language>.png
```

Each language into its own listing: `en`, `es`, `fr`, `pt-BR`, `de`, `ru`, `zh-CN`, `ja`. The English ones also go in as the global
screenshots, for every other language. The promo tiles can't be localized.

### Small promo tile (440x280)

```text
promo/out/store/promo-440x280.png
```

### Marquee promo tile (1400x560)

```text
promo/out/store/promo-1400x560.png
```

### Global promo video

https://www.youtube.com/watch?v=Iywpic9ch38

### Official URL

home.chengmarc.com

### Home Page URL

https://home.chengmarc.com/

### Support URL

https://home.chengmarc.com/

## Privacy

### Single purpose description

```text
Replaces the new tab page with a desktop built from, and kept in sync with, the user's browser bookmarks.
```

### Permission justification

```text
`bookmarks` — optional, requested at runtime. Read when the user clicks Settings → Browser Sync → Sync Now, or, if they turn on Settings → Browser Sync → Always sync with browser, each time the new tab page opens and whenever a bookmark changes, to rebuild the new tab desktop and folders from their Bookmarks bar, or from another bookmarks folder they choose in Settings. Also read to list their folders in that setting. Bookmarks are read only, never changed, and saved only in the browser; to show each link's icon, its address is sent to icon services (Google's favicon service, icon.horse), as the privacy policy says.
```

### Privacy policy URL

https://github.com/chengmarc/home-page-os/blob/main/promo/listing/PRIVACY.md

## Distribution

### Price

Free
