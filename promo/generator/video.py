"""Record the page in use as a video, scripted frame by frame.

    pip install playwright imageio-ffmpeg && playwright install chromium
    python promo/generator/video.py

Writes promo/out/video/ (not in git):
    home-page-os.mp4  1920x1080, 60 fps, H.264, no sound: the first run, synced
                      with a browser's bookmarks, and a cursor using the desktop
    poster.png        one frame of it, for where a still is shown first

The page is src/ itself, served on this machine and acting as the extension: its
APIs are stubbed, with BOOKMARKS as the browser's bookmarks. Time moves only when
this script says, one sixtieth of a second a frame: the page's timers and
animation frames, and its CSS transitions and animations (drive() below). The
cursor is drawn over the page; the clicks, drags and typing under it are real.

Site icons come from the network, as for a visitor, and are fetched before the
recording starts (warm() below), so none pops in late.

The scenes are SCRIPT, in order. --check renders every tenth frame twice,
side by side, and compares them. --stills writes one frame per second to
promo/out/video/stills/ instead of the video, to look a new SCRIPT over.

Run from anywhere. Set CHROMIUM_PATH to use a Chromium other than Playwright's.
"""
import base64
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

from render import FAKE_PLACE, SETTINGS_KEY, STATE_KEY

GENERATOR = Path(__file__).resolve().parent
ROOT = GENERATOR.parents[1]
OUT = ROOT / 'promo' / 'out' / 'video'

VIEW = (1536, 864)   # the page's size; at SCALE, the video's 1920x1080
SCALE = 1.25
FPS = 60
WALLPAPER = 'high-sierra'   # an id from settings.js
POSTER = 8.0         # seconds in: the synced desktop
PARTS = 4            # rendered side by side, each in its own browser
TOLERANCE = 10, 200  # --check: a pixel differs from 10 of 255 up, a frame from 200 such pixels (of two million)
AHEAD = 0.3          # seconds the page runs before the first frame: into the boot splash

# The browser's bookmarks: loose links on the Bookmarks bar, then its folders.
LOOSE = [   # none of them on the sample desktop, where they'd keep its scattered cells
    ('Outlook', 'https://outlook.live.com/'), ('Calendar', 'https://calendar.google.com/'),
    ('GitHub', 'https://github.com/'), ('Notion', 'https://www.notion.so/'),
    ('Spotify', 'https://open.spotify.com/'), ('Figma', 'https://www.figma.com/'),
    ('Wikipedia', 'https://www.wikipedia.org/'), ('Duolingo', 'https://www.duolingo.com/'),
    ('Airbnb', 'https://www.airbnb.com/'), ('Pinterest', 'https://www.pinterest.com/'),
]
FOLDERS = {
    'Work': [('Slack', 'https://slack.com/'), ('Trello', 'https://trello.com/'), ('Zoom', 'https://zoom.us/'),
             ('Dropbox', 'https://www.dropbox.com/'), ('Linear', 'https://linear.app/'), ('Miro', 'https://miro.com/')],
    'Design': [('Dribbble', 'https://dribbble.com/'), ('Behance', 'https://www.behance.net/'), ('Canva', 'https://www.canva.com/'),
               ('Unsplash', 'https://unsplash.com/'), ('Framer', 'https://www.framer.com/')],
    'Dev': [('Stack Overflow', 'https://stackoverflow.com/'), ('MDN', 'https://developer.mozilla.org/'),
            ('CodePen', 'https://codepen.io/'), ('Vercel', 'https://vercel.com/'), ('npm', 'https://www.npmjs.com/'),
            ('Hacker News', 'https://news.ycombinator.com/')],
    'Reading': [('Medium', 'https://medium.com/'), ('Goodreads', 'https://www.goodreads.com/'), ('BBC', 'https://www.bbc.com/'),
                ('The Verge', 'https://www.theverge.com/'), ('Substack', 'https://substack.com/')],
    'Travel': [('Booking', 'https://www.booking.com/'), ('Tripadvisor', 'https://www.tripadvisor.com/'),
               ('Expedia', 'https://www.expedia.com/'), ('Uber', 'https://www.uber.com/'), ('Skyscanner', 'https://www.skyscanner.com/')],
    'Music & Video': [('YouTube', 'https://www.youtube.com/'), ('Twitch', 'https://www.twitch.tv/'),
                      ('SoundCloud', 'https://soundcloud.com/'), ('Vimeo', 'https://vimeo.com/'), ('Bandcamp', 'https://bandcamp.com/')],
    'Shopping': [('Amazon', 'https://www.amazon.com/'), ('Etsy', 'https://www.etsy.com/'), ('eBay', 'https://www.ebay.com/'),
                 ('IKEA', 'https://www.ikea.com/')],
}


def bookmarks():
    links = lambda pairs: [{'id': url, 'title': title, 'url': url} for title, url in pairs]
    folders = [{'id': 'f-' + name, 'title': name, 'children': links(pairs)} for name, pairs in FOLDERS.items()]
    return [{'id': '0', 'title': '', 'children': [
        {'id': '1', 'title': 'Bookmarks bar', 'children': links(LOOSE) + folders},
        {'id': '2', 'title': 'Other bookmarks', 'children': []}]}]


# Before the page's scripts: the extension's APIs as far as the page needs them,
# a battery that isn't this computer's, and the settings.
EXTENSION = """(seed => {
    const event = () => ({ addListener() {}, removeListener() {} });
    window.chrome = {
        permissions: { request: () => Promise.resolve(true), contains: () => Promise.resolve(true) },
        bookmarks: { getTree: () => Promise.resolve(structuredClone(seed.tree)), onCreated: event(), onRemoved: event(),
                     onChanged: event(), onMoved: event(), onChildrenReordered: event(), onImportEnded: event() },
    };
    navigator.getBattery = () => Promise.resolve({ level: 0.86, charging: false, addEventListener() {} });
    localStorage.setItem(seed.settingsKey, JSON.stringify(seed.settings));
})(%s);"""

# Only for the recording: the clock. step() moves it one frame on; drive() puts
# the page's CSS transitions and animations on it; settle() waits, in real time,
# for the images on the page.
CLOCK = """{
    const RealDate = Date, realTimeout = window.setTimeout.bind(window);
    const START = new RealDate(2027, 0, 4, 9, 41).getTime();
    let now = 0, ids = 0, frames = new Map(), timers = new Map();
    performance.now = () => now;
    window.Date = class extends RealDate {
        constructor(...a) { super(...(a.length ? a : [START + now])); }
        static now() { return START + now; }
    };
    window.requestAnimationFrame = f => { frames.set(++ids, f); return ids; };
    window.cancelAnimationFrame = id => { frames.delete(id); };
    window.setTimeout = (f, ms = 0, ...a) => { timers.set(++ids, { at: now + (+ms || 0), f, a }); return ids; };
    window.setInterval = (f, ms = 0, ...a) => { timers.set(++ids, { at: now + Math.max(1, ms), every: Math.max(1, ms), f, a }); return ids; };
    window.clearTimeout = window.clearInterval = id => { timers.delete(id); };

    const begun = new WeakMap();
    const drive = () => {
        for (const a of document.getAnimations()) {
            if (!begun.has(a)) { begun.set(a, now); a.pause(); }
            const t = now - begun.get(a), end = a.effect.getComputedTiming().endTime;
            if (t >= end) a.finish(); else a.currentTime = t;
        }
    };
    window.step = () => {
        drive();   // what the cursor just set off starts now, whether or not the browser has drawn since
        now += 1000 / 60;
        drive();   // on before the page's own code, or one restarted every frame (the dock's) would never get anywhere
        for (const [id, t] of [...timers].sort((a, b) => a[1].at - b[1].at)) {
            if (t.at > now || !timers.has(id)) continue;
            if (t.every) t.at += t.every; else timers.delete(id);
            t.f(...t.a);
        }
        const due = frames; frames = new Map();
        due.forEach(f => f(now));
        drive();
    };
    window.settle = async (ms = 0) => {
        if (ms) await new Promise(r => realTimeout(r, ms));
        const late = [...document.images].filter(i => !i.complete && !i.closest('#landing'));
        await Promise.race([Promise.all(late.map(i => i.decode().catch(() => {}))), new Promise(r => realTimeout(r, 3000))]);
    };
}"""

# The cursor: an arrow over everything, which takes no clicks. A text caret
# would blink on the browser's own clock, so there is none.
CURSOR = """() => {
    const c = document.createElement('div');
    c.style.cssText = 'position:fixed;left:0;top:0;width:24px;height:34px;z-index:2147483647;pointer-events:none;' +
        'transform-origin:2px 2px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.4))';
    c.innerHTML = '<svg viewBox="0 0 24 34" width="24" height="34"><path d="M1.5 1.5v25l6-5.6 4 9.6 4.6-2-4-9.3h8.4z" ' +
        'fill="#111" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>';
    const style = document.createElement('style');
    style.textContent = '* { caret-color: transparent !important; }';
    document.documentElement.append(style, c);
    window.cursorAt = (x, y, pressed) => { c.style.transform = `translate(${x}px, ${y}px) scale(${pressed ? 0.86 : 1})`; };
}"""

# The middle of an element, in the page's pixels.
WHERE = """selector => { const b = document.querySelector(selector).getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }"""
# The middle of a desktop grid cell, as grid.js counts them: x from the middle of the screen, row from the top.
CELL = """([x, row]) => { const g = document.getElementById('desktopGrid').getBoundingClientRect(), i = document.querySelector('.desktop-icon');
    return [g.x + cellLeft(x) + i.offsetWidth / 2, g.y + cellTop(row) + i.offsetHeight / 2]; }"""


def icon(url):
    return f'.desktop-icon[data-url="{url}"] .icon-art'


AWAY = (1130, 560)       # open wallpaper, where the cursor starts and ends

# The video, scene by scene: (seconds, what happens). glide: the cursor to a
# point, an element, or a ('cell', x, row); click: where the cursor is;
# drag: press, glide, let go; scroll: All Apps, to a position; type: into
# what's focused; key: one key; wait: nothing.
SCRIPT = [
    (2.4, ('wait',)),                           # the boot splash, then the welcome window
    (1.1, ('glide', '#welcomeSync')),
    (0.25, ('click',)),
    (1.5, ('wait',)),                           # the bookmarks are the desktop
    (1.1, ('glide', '#dock .dock-icon:last-child')),
    (1.7, ('glide', '#dock .dock-icon:first-child')),
    (0.3, ('click',)),
    (1.3, ('wait',)),                           # All Apps: a category per folder
    (0.7, ('glide', (1130, 470))),
    (1.6, ('scroll', 420)),
    (0.6, ('wait',)),
    (1.1, ('scroll', 0)),
    (0.3, ('wait',)),
    (0.7, ('type', 'dri')),
    (1.2, ('wait',)),
    (0.3, ('key', 'Escape')),
    (0.3, ('wait',)),
    (0.6, ('key', 'Escape')),
    (0.9, ('glide', '#mbEdit')),
    (0.25, ('click',)),
    (0.8, ('glide', icon('https://open.spotify.com/'))),
    (1.3, ('drag', ('cell', -4, 2))),
    (0.7, ('glide', icon('https://github.com/'))),
    (1.1, ('drag', icon('https://calendar.google.com/'))),   # onto another: they swap
    (0.9, ('glide', '#mbEdit')),
    (0.25, ('click',)),
    (1.1, ('glide', AWAY)),
    (1.6, ('wait',)),
]


def ease(t):
    return t * t * (3 - 2 * t)


def serve():
    handler = functools.partial(type('Quiet', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}),
                                directory=ROOT / 'src')
    # Room for several browsers opening at once: at the usual 5 waiting connections, some of the page's files are refused.
    server = type('Server', (http.server.ThreadingHTTPServer,), {'request_queue_size': 256})(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{server.server_port}/index.html'


def open_page(context, url, clock):
    page = context.new_page()
    page.route('https://ipwho.is/**', lambda r: r.fulfill(json=FAKE_PLACE))
    page.add_init_script(EXTENSION % json.dumps({
        'tree': bookmarks(), 'settingsKey': SETTINGS_KEY,
        'settings': {'wallpaper': WALLPAPER, 'language': 'en', 'showLocation': True, 'autoSync': False}}))
    if clock:
        page.add_init_script(CLOCK)
    failed = []
    page.on('requestfailed', lambda r: failed.append(r.url) if r.url.startswith(url.rsplit('/', 1)[0]) else None)
    page.on('pageerror', lambda e: failed.append(str(e)))
    page.goto(url)
    if failed:
        raise SystemExit('the page did not load whole:\n  ' + '\n  '.join(failed))
    return page


def warm(browser, url):
    """Look up every icon the video shows, in real time. Returns what the page
    saved about them, without the desktop, so the recording is a first run; and
    the files, so it needs no network and every part of it has the same icons."""
    context = browser.new_context(viewport={'width': VIEW[0], 'height': VIEW[1]}, device_scale_factor=SCALE, locale='en-US')
    responses = []
    context.on('response', lambda r: responses.append(r))
    page = open_page(context, url, clock=False)
    page.wait_for_selector('#welcome.open')
    page.wait_for_load_state('networkidle')
    page.click('#welcomeSync')
    page.wait_for_timeout(500)
    page.evaluate('openAllApps()')
    lacking = "[...new Set([...document.querySelectorAll('.icon-sharp')].filter(i => i.src.endsWith('placeholder-glyph.svg')).map(i => i.closest('a')?.href))]"
    try:
        page.wait_for_function(lacking + '.length === 0', timeout=20000)
    except Exception:
        print('no icon for: ' + ', '.join(map(str, page.evaluate(lacking))))
    page.evaluate("key => { localStorage.removeItem(key); localStorage.removeItem(WELCOME); }", STATE_KEY)
    files = {}
    for r in responses:
        if r.url.startswith(url.rsplit('/', 1)[0]) or not r.ok:
            continue
        try:
            body = r.body()
        except Exception:   # gone from the browser, or never finished
            continue
        first = r.request
        while first.redirected_from:
            first = first.redirected_from
        files[first.url] = {'status': 200, 'body': body, 'content_type': r.headers.get('content-type', 'image/png'),
                            'headers': {'access-control-allow-origin': '*'}}
    saved = context.storage_state()
    context.close()
    return saved, files


def frames(browser, url, icons, first=0, last=None, every=1):
    """(number, PNG bytes) of each `every`th frame from `first` up to `last`. The ones before it are played, not captured."""
    saved, files = icons
    context = browser.new_context(viewport={'width': VIEW[0], 'height': VIEW[1]}, device_scale_factor=SCALE,
                                  locale='en-US', reduced_motion='no-preference', storage_state=saved)
    offline = lambda r: r.fulfill(**files[r.request.url]) if r.request.url in files else r.abort()
    context.route(lambda u: not u.startswith(url.rsplit('/', 1)[0]) and u.startswith('http'), offline)
    page = open_page(context, url, clock=True)
    cdp = context.new_cdp_session(page)
    # Lossless but quickly compressed: several times faster than page.screenshot().
    shoot = lambda: base64.b64decode(cdp.send('Page.captureScreenshot', {'format': 'png', 'optimizeForSpeed': True})['data'])
    page.evaluate('document.fonts.ready.then(() => settle(1000))')
    page.evaluate(CURSOR)
    page.evaluate('n => { for (let k = 0; k < n; k++) step(); }', round(AHEAD * FPS))

    def place(to):
        if isinstance(to, str):
            return page.evaluate(WHERE, to)
        return page.evaluate(CELL, to[1:]) if to[0] == 'cell' else to

    cursor, scroll, n, last = list(AWAY), 0, 0, last or total()
    for length, (kind, *args) in SCRIPT:
        count = round(length * FPS)
        start, start_scroll = list(cursor), scroll
        if kind in ('glide', 'drag'):
            to = place(args[0])
        for k in range(count):
            if n >= last:
                context.close()
                return
            t = ease((k + 1) / count)
            pressed = kind == 'drag' or (kind == 'click' and k < count / 2)
            acted = False   # something that can redraw the page: give its images a moment
            if kind in ('glide', 'drag'):
                cursor = [start[0] + (to[0] - start[0]) * t, start[1] + (to[1] - start[1]) * t]
            if pressed and k == 0:
                page.mouse.down()
            page.mouse.move(*cursor)
            if kind == 'click' and k == -(-count // 2) or kind == 'drag' and k == count - 1:
                page.mouse.up()
                acted = True
            if kind == 'scroll':
                scroll = start_scroll + (args[0] - start_scroll) * t
                page.evaluate('y => { document.getElementById("allAppsScroll").scrollTop = y; }', scroll)
            if kind == 'type':
                text = args[0]
                for i in range(len(text) * k // count, len(text) * (k + 1) // count):
                    page.keyboard.type(text[i])
                    acted = True
            if kind == 'key' and k == 0:
                page.keyboard.press(args[0])
                acted = True
            page.evaluate('async ([x, y, p, ms]) => { if (ms) await settle(ms); cursorAt(x, y, p); step(); await settle(); }',
                          [*cursor, pressed, 250 if acted else 0])
            if n >= first and (n - first) % every == 0:
                yield n, shoot()
            n += 1
    context.close()


def launch(p):
    # The scale is set here as well as on the page. Only emulated, a capture comes back at the viewport's size; and with that
    # put right through Emulation.setDeviceMetricsOverride, each capture also moves the mouse, for a moment, to its place
    # divided by SCALE, and the dock drops its magnification.
    return p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,
                             args=[f'--force-device-scale-factor={SCALE}'])


def total():
    return sum(round(length * FPS) for length, _ in SCRIPT)


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return 'ffmpeg'


def side_by_side(job, args):
    """job(browser, *a) for each a in args, each in a browser and thread of its own."""
    def run(a):
        with sync_playwright() as p:
            browser = launch(p)
            try:
                return job(browser, *a)
            finally:
                browser.close()
    with ThreadPoolExecutor(len(args)) as pool:
        return list(pool.map(run, args))


def record(url, icons):
    """The video in PARTS, each played from the start but captured only from its own first frame, then joined."""
    OUT.mkdir(parents=True, exist_ok=True)
    video, began = OUT / 'home-page-os.mp4', time.time()

    def part(browser, k):
        out = OUT / f'part-{k}.mkv'   # lossless: encoded for real once joined, so the joins don't show
        encoder = subprocess.Popen(
            [ffmpeg(), '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-', '-c:v', 'libx264rgb',
             '-preset', 'ultrafast', '-qp', '0', str(out)], stdin=subprocess.PIPE)
        for n, png in frames(browser, url, icons, total() * k // PARTS, total() * (k + 1) // PARTS):
            encoder.stdin.write(png)
            if n == round(POSTER * FPS):
                (OUT / 'poster.png').write_bytes(png)
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit('ffmpeg failed')
        print(f'part {k + 1} of {PARTS}', flush=True)
        return out

    parts = side_by_side(part, [(k,) for k in range(PARTS)])
    listing = OUT / 'parts.txt'
    listing.write_text(''.join(f"file '{p.name}'\n" for p in parts), encoding='utf-8')
    subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-f', 'concat', '-i', str(listing), '-c:v', 'libx264',
                    '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(video)], check=True)
    for p in [*parts, listing]:
        p.unlink()
    print(f'wrote {video.relative_to(ROOT).as_posix()}  {total()} frames, {total() / FPS:.1f} s, '
          f'{video.stat().st_size / 1e6:.1f} MB, in {time.time() - began:.0f} s')


def stills(url, icons):
    folder = OUT / 'stills'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    def shots(browser):
        for n, png in frames(browser, url, icons, every=FPS):
            (folder / f'{n // FPS:02d}.png').write_bytes(png)
    side_by_side(shots, [()])
    print(f'wrote {folder.relative_to(ROOT).as_posix()}/')


def check(url, icons):
    """Every tenth frame of the whole video, rendered twice side by side: they should look the same. Not to the bit:
    Chromium draws the icons in All Apps a shade differently now and then, and an edge or two while they scroll."""
    from PIL import Image, ImageChops
    with tempfile.TemporaryDirectory() as tmp:
        def save(browser, run):
            for n, png in frames(browser, url, icons, every=10):
                Path(tmp, f'{n:05d}-{run}.png').write_bytes(png)
        side_by_side(save, [(0,), (1,)])

        def difference(a):   # how many pixels differ
            with Image.open(a) as x, Image.open(a.with_name(a.name.replace('-0', '-1'))) as y:
                red, green, blue = ImageChops.difference(x.convert('RGB'), y.convert('RGB')).split()
                most = ImageChops.lighter(ImageChops.lighter(red, green), blue)
                return int(a.name[:5]), sum(most.histogram()[TOLERANCE[0]:])
        with ThreadPoolExecutor(8) as pool:
            found = dict(pool.map(difference, sorted(Path(tmp).glob('*-0.png'))))
    differ = [n for n, most in found.items() if most >= TOLERANCE[1]]
    print(f'{len(found)} frames, at most {max(found.values())} pixels differ in one, {len(differ)} frames over the limit'
          + (f': {differ}' if differ else ''))
    if differ:
        raise SystemExit(1)


if __name__ == '__main__':
    address = serve()
    found = side_by_side(warm, [(address,)])[0]
    (check if '--check' in sys.argv else stills if '--stills' in sys.argv else record)(address, found)
