"""Render every designed image of the extension from the live page, into
promo/out/, by where each goes.

    pip install playwright pillow && playwright install chromium
    python promo/generator/render.py [--no-store]

Writes, from src/index.html, the images for the three stores (none kept in git). The screenshots, in each language
of src/scripts/i18n.js, with the page in that language (<language> is en, es, fr…):
    promo/out/store/<language>/screenshot-1-<language>.png    1280x800, High Sierra, the desktop
    promo/out/store/<language>/screenshot-2-<language>.png    1280x800, El Capitan, the welcome window: keep in sync?
    promo/out/store/<language>/screenshot-3-<language>.png    1280x800, Tahoe, All Apps open
and the promo tiles, in English, laid out by promo.html around a desktop captured here:
    promo/out/store/promo-440x280.png    the store's search tile: the whole desktop, on
                                         High Sierra, with the "Synced" window
    promo/out/store/promo-1400x560.png   the marquee: the pitch, beside screenshot 1 with the same window
    promo/out/social-preview.png         GitHub's preview of the repository, uploaded in its
                                         Settings: the marquee's layout at 1280x640
and portfolio.html's square tile for a job profile's portfolio:
    promo/out/portfolio.png              1080x1080, screenshot 1 with the same window
and, into src/site/, which git keeps, what the README, the website and posts elsewhere show:
    social-preview.jpg                   the social preview, as the site's link preview (og:image)
    screenshots/1-desktop.jpg…           the English screenshots; the first is also on the site's phone page

With --no-store, everything but the screenshots and the stores' tiles, in a few
seconds, from the screenshot 1 already in promo/out/store/en/.

Every capture starts from a fresh profile, with the clock stopped
at 09:41. The country chip shows, as it does by default, but with a made-up
answer (LANGUAGES; the United States in English), so your own country never ends up in a store
image. The page acts as the extension (its APIs stubbed), so Settings shows Browser Sync
and the welcome window can appear. Site icons come from the network, as for a
visitor; offline, the gray placeholder shows.

Run from anywhere. Set CHROMIUM_PATH to use a Chromium other than Playwright's.
"""
import base64
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

GENERATOR = Path(__file__).resolve().parent
ROOT = GENERATOR.parents[1]
STORE = ROOT / 'promo' / 'out' / 'store'
SITE = ROOT / 'src' / 'site'

SCREENSHOT = (1280, 800)
# In the stores' order: (the name in src/site/screenshots/, wallpaper id from settings.js, what's open)
SHOTS = [
    ('1-desktop', 'high-sierra', None),
    ('2-welcome', 'el-capitan',  'welcome'),
    ('3-apps',    'tahoe',       'apps'),
]

# The search tile's desktop: the sample desktop on High Sierra, captured at the
# tile's own shape (440x280, scaled 2.6x), tall enough for the grid's five
# rows above the dock (grid.js), so its icons sit as they do in screenshot 1.
# The country chip is off here, since at this scale it would only clutter
# the menu bar.
TILE_DESKTOP = (1144, 728)

# Each language of the page: the browser's locale, the country the location service answers with in the captures,
# instead of the truth, and what the browser calls its two bookmarks folders, in Settings.
LANGUAGES = {
    'en':    ('en-US', 'US', 'Bookmarks bar', 'Other bookmarks'),
    'es':    ('es-ES', 'ES', 'Barra de marcadores', 'Otros marcadores'),
    'fr':    ('fr-FR', 'FR', 'Barre de favoris', 'Autres favoris'),
    'pt-BR': ('pt-BR', 'BR', 'Barra de favoritos', 'Outros favoritos'),
    'de':    ('de-DE', 'DE', 'Lesezeichenleiste', 'Weitere Lesezeichen'),
    'ru':    ('ru-RU', 'RU', 'Панель закладок', 'Другие закладки'),
    'zh-CN': ('zh-CN', 'CN', '书签栏', '其他书签'),
    'ja':    ('ja-JP', 'JP', 'ブックマーク バー', 'その他のブックマーク'),
}
WORKERS = 4        # languages captured at a time, each in a browser of its own

# Where the page keeps its settings and desktop (SETTINGS_STORE in settings.js,
# STORE in state.js); the captures seed both before the page loads.
SETTINGS_KEY = 'webos_settings'
STATE_KEY = 'webos_v1'

BOOT = 1300        # ms: the boot splash lifts at 1s
ICONS = 15000      # ms: the longest wait for site icons (each probe gives up at 5s)
LOOKUP = 8000      # ms: the longest wait for icons first shown in an opened window
SETTLE = 700       # ms: a window's spring-in animation, with room to spare

# Runs before the page's own scripts, in its own scope: the page declares
# globals like `settings` itself.
SETUP = """(() => {
    // The extension's APIs, as far as the page needs them for these captures.
    // The bookmarks permission is granted, so Settings lists the folders to sync.
    const seed = %s;
    const folder = (id, title) => ({ id, title, children: [] });
    window.chrome = {
        permissions: { request: () => Promise.resolve(true), contains: () => Promise.resolve(true) },
        bookmarks: { getTree: () => Promise.resolve([{ id: '0', title: '', children: [folder('1', seed.folders[0]), folder('2', seed.folders[1])] }]) },
    };
    // Stop the clock at 09:41 today.
    const RealDate = Date, FIXED = new RealDate().setHours(9, 41, 0, 0);
    window.Date = class extends RealDate {
        constructor(...a) { super(...(a.length ? a : [FIXED])); }
        static now() { return FIXED; }
    };
    localStorage.setItem(seed.settingsKey, JSON.stringify(seed.settings));
    if (seed.state) localStorage.setItem(seed.stateKey, JSON.stringify(seed.state));
})();"""

# What this script takes for granted about the page. Each check returns true,
# or what has changed; a capture stops on the first page that fails one, so
# a renamed key or id can't quietly produce images of the wrong thing.
CHECKS = """([settingsKey, stateKey, wallpaper, languages]) => [
    SETTINGS_STORE === settingsKey || `settings.js stores settings under ${SETTINGS_STORE}, not ${settingsKey}`,
    STORE === stateKey || `state.js stores the desktop under ${STORE}, not ${stateKey}`,
    WALLPAPERS.some(w => w.id === wallpaper) || `settings.js has no wallpaper "${wallpaper}"`,
    Object.keys(LANGUAGES).join() === languages.join() || `i18n.js speaks ${Object.keys(LANGUAGES)}, not ${languages}`,
    !!document.getElementById('welcome') || 'src/index.html has no #welcome window',
    typeof openWindow === 'function' || 'windows.js has no openWindow()',
    typeof openAllApps === 'function' || 'apps.js has no openAllApps()',
].filter(r => r !== true)"""


def capture(browser, size, wallpaper, open_=None, state=None, show_country=True, lang='en'):
    """The page at `size`, in `lang`, as PNG bytes. `state` replaces the sample desktop."""
    width, height = size
    locale, country, *folders = LANGUAGES[lang]
    page = browser.new_page(viewport={'width': width, 'height': height}, locale=locale)
    page.add_init_script(SETUP % json.dumps({
        'settings': {'wallpaper': wallpaper, 'language': lang, 'showLocation': show_country, 'autoSync': False},
        'state': state, 'settingsKey': SETTINGS_KEY, 'stateKey': STATE_KEY, 'folders': folders,
    }))
    page.route('https://ipwho.is/**', lambda r: r.fulfill(json={'success': True, 'country_code': country}))
    page.goto((ROOT / 'src' / 'index.html').as_uri())
    changed = page.evaluate(CHECKS, [SETTINGS_KEY, STATE_KEY, wallpaper, list(LANGUAGES)])
    if changed:
        raise SystemExit('render.py no longer matches the page:\n  ' + '\n  '.join(changed))
    page.wait_for_timeout(BOOT)
    try:
        page.wait_for_load_state('networkidle', timeout=ICONS)
    except Exception:  # an icon host that never answers: capture with what's there
        pass
    if open_ != 'welcome':
        # A fresh profile is a first run, so the welcome window opens: put it away.
        page.evaluate("document.getElementById('welcome').classList.remove('open')")
    if open_ == 'settings':
        page.evaluate("openWindow('settings')")
    if open_ == 'apps':
        page.evaluate("openAllApps()")
    if open_ in ('settings', 'apps'):
        # Tiles that weren't on the desktop start their icon lookup only now.
        # Wait until none shows the gray placeholder; a site with no icon
        # keeps it, hence the cap.
        try:
            page.wait_for_function(
                "![...document.querySelectorAll('.icon-sharp')].some(i => i.src.endsWith('placeholder-glyph.svg'))",
                timeout=LOOKUP)
        except Exception:
            pass
    page.mouse.move(width - 1, height // 2)   # away from icons and the dock
    page.wait_for_timeout(SETTLE)
    png = page.screenshot()
    page.close()
    return png


def promo(browser, out, layout, size, desktop_png, jpeg=None):
    """promo.html at `size`, with `desktop_png` as the desktop it shows,
    saved at `out` (a path relative to the repository), and also as a JPEG
    at `jpeg` when given."""
    width, height = size
    page = browser.new_page(viewport={'width': width, 'height': height})
    page.goto((GENERATOR / 'promo.html').as_uri() + '?' + layout)
    page.evaluate("""src => new Promise(done => {
        const img = document.getElementById('desktop');
        img.onload = done; img.src = src;
    })""", 'data:image/png;base64,' + base64.b64encode(desktop_png).decode())
    page.evaluate('document.fonts.ready')
    page.screenshot(path=str(ROOT / out))
    if jpeg:
        page.screenshot(path=str(ROOT / jpeg), type='jpeg', quality=82)
        print('wrote ' + jpeg)
    page.close()
    print('wrote ' + out)


def site_screenshot(name, png):
    """A screenshot as a JPEG in src/site/screenshots/, such as 1-desktop.jpg."""
    out = SITE / 'screenshots' / f'{name}.jpg'
    Image.open(BytesIO(png)).convert('RGB').save(out, quality=82, optimize=True, progressive=True)
    print('wrote ' + out.relative_to(ROOT).as_posix())


def page_shot(browser, out, page_name, size):
    """A page beside this script at `size`, saved at `out` (relative to the repository)."""
    width, height = size
    page = browser.new_page(viewport={'width': width, 'height': height})
    page.goto((GENERATOR / page_name).as_uri())
    page.wait_for_load_state('networkidle')
    page.evaluate('document.fonts.ready')
    (ROOT / out).parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(ROOT / out))
    page.close()
    print('wrote ' + out)


def launch(p):
    return p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)


def store_file(n, lang):
    """Where a screenshot goes: its name says its language, so no two are alike once out of their folders."""
    return STORE / lang / f'screenshot-{n}-{lang}.png'


def screenshots(lang):
    """The store screenshots in `lang`, in a browser of its own; the English ones also go to src/site/."""
    (STORE / lang).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = launch(p)
        for n, (name, wallpaper, open_) in enumerate(SHOTS, 1):
            png = capture(browser, SCREENSHOT, wallpaper, open_, lang=lang)
            out = store_file(n, lang)
            out.write_bytes(png)
            print('wrote ' + out.relative_to(ROOT).as_posix(), flush=True)
            if lang == 'en':
                site_screenshot(name, png)
        browser.close()


def main():
    no_store = '--no-store' in sys.argv[1:]
    first = store_file(1, 'en')
    if not no_store:
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(screenshots, LANGUAGES))
    with sync_playwright() as p:
        browser = launch(p)
        if no_store:
            if not first.is_file():
                raise SystemExit(f'No {first.relative_to(ROOT).as_posix()} yet: run render.py without --no-store once.')
        else:
            tile_desktop = capture(browser, TILE_DESKTOP, 'high-sierra', show_country=False)
            promo(browser, 'promo/out/store/promo-440x280.png', 'small', (440, 280), tile_desktop)
            promo(browser, 'promo/out/store/promo-1400x560.png', 'marquee', (1400, 560), first.read_bytes())
        promo(browser, 'promo/out/social-preview.png', 'social', (1280, 640), first.read_bytes(),
              jpeg='src/site/social-preview.jpg')
        page_shot(browser, 'promo/out/portfolio.png', 'portfolio.html', (1080, 1080))
        browser.close()


if __name__ == '__main__':
    main()
