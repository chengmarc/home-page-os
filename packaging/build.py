"""Package the site as a New Tab browser extension.

The extension ships the exact same src/ (index.html included) as the website —
this script only adds a manifest, its translations (_locales/) and icons, then
zips one package per store:

    dist/home-page-os-chrome-<ver>.zip      Chrome Web Store + Edge Add-ons
    dist/home-page-os-firefox-<ver>.zip     Firefox Add-ons (AMO)

Each package is staged unpacked in build/<target>/ and kept there for
"Load unpacked" / about:debugging testing.

Run from anywhere:  python packaging/build.py
"""
import json
import re
import shutil
import zipfile
from pathlib import Path

PACKAGING = Path(__file__).resolve().parent
ROOT = PACKAGING.parent
DIST = ROOT / 'dist'
BUILD = ROOT / 'build'
SRC = ROOT / 'src'
# The name and description in each language the page speaks. The stores list
# a package's languages from this folder, not from the page's own i18n.js.
LOCALES = PACKAGING / '_locales'
DESCRIPTION_MAX = 132   # Chrome's limit, which the stores enforce

# Firefox needs a stable add-on ID and, for new AMO listings, a declaration of
# what data leaves the browser. Icons are looked up by sending each bookmark's
# URL to Google's favicon service (gstatic), so bookmark URLs are declared.
# The ID keeps the pre-2.0 name on purpose: changing it would make AMO treat
# the build as a different add-on, cutting existing users off from updates.
GECKO = {
    'id': 'bookmark-os@chengmarc.com',
    'strict_min_version': '140.0',
    'data_collection_permissions': {'required': ['bookmarksInfo']},
}

# Files in src/ that only the website needs (build_site.py): search engines
# and link previews read them from home.chengmarc.com, the phone landing page
# shows screenshot.jpg, and a new tab page has no use for them.
WEB_ONLY = {'robots.txt', 'og-image.jpg', 'screenshot.jpg'}

# Firefox opens new windows on the homepage, not the new tab page, so
# chrome_url_overrides alone only covers new tabs. Pointing the homepage at the
# same page makes new windows (and the Home button) open Home Page OS too.
# Chrome already uses the new tab page for new windows and doesn't need this.
FIREFOX_HOMEPAGE = {'homepage': 'src/index.html'}


def check_locales() -> None:
    """Every language in src/scripts/i18n.js has its _locales/ entry, and each description fits."""
    page = re.findall(r"^\t'([\w-]+)': \{", (SRC / 'scripts' / 'i18n.js').read_text(encoding='utf-8'), re.M)
    have = {d.name for d in LOCALES.iterdir() if d.is_dir()}
    missing = [code for code in page if code.replace('-', '_') not in have]
    if missing:
        raise SystemExit(f'i18n.js speaks {missing} but packaging/_locales/ has no folder for them')
    for folder in sorted(LOCALES.iterdir()):
        text = json.loads((folder / 'messages.json').read_text(encoding='utf-8'))['appDescription']['message']
        if len(text) > DESCRIPTION_MAX:
            raise SystemExit(f'_locales/{folder.name}: the description is {len(text)} characters, over {DESCRIPTION_MAX}')


def stage(target: str, manifest: dict) -> Path:
    out = BUILD / target
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)

    # A new tab page should read "New Tab" in the tab strip, not the
    # website's SEO title.
    html = (SRC / 'index.html').read_text(encoding='utf-8')
    html = re.sub(r'<title>.*?</title>', '<title>New Tab</title>', html, count=1)
    shutil.copytree(SRC, out / 'src', ignore=lambda folder, names: WEB_ONLY & set(names) if Path(folder) == SRC else set())
    (out / 'src' / 'index.html').write_text(html, encoding='utf-8')

    shutil.copytree(PACKAGING / 'icons', out / 'icons')
    shutil.copytree(LOCALES, out / '_locales')
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return out


def pack(folder: Path, zip_path: Path) -> None:
    zip_path.unlink(missing_ok=True)
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob('*')):
            if f.is_file():
                z.write(f, f.relative_to(folder).as_posix())


def main() -> None:
    # Only this script's own packages: dist/site/ is the website (build_site.py).
    DIST.mkdir(exist_ok=True)
    for old in DIST.glob('home-page-os-*.zip'):
        old.unlink()
    base = json.loads((PACKAGING / 'manifest.json').read_text(encoding='utf-8'))
    version = base['version']
    # The About window shows the version as static text, so the site has it
    # without the manifest: refuse to build when the two disagree.
    html = (SRC / 'index.html').read_text(encoding='utf-8')
    shown = re.search(r'id="aboutVersion">([^<]*)<', html)
    if not shown or shown.group(1) != version:
        raise SystemExit(f'src/index.html shows version {shown and shown.group(1)!r}, manifest.json has {version!r}: update #aboutVersion')
    check_locales()
    targets = {
        'chrome':  base,
        'firefox': {
            **base,
            'chrome_settings_overrides': FIREFOX_HOMEPAGE,
            'browser_specific_settings': {'gecko': GECKO},
        },
    }
    for target, manifest in targets.items():
        folder = stage(target, manifest)
        zip_path = DIST / f'home-page-os-{target}-{version}.zip'
        pack(folder, zip_path)
        files = sum(1 for f in folder.rglob('*') if f.is_file())
        print(f'{zip_path.relative_to(ROOT)}  {files} files, {zip_path.stat().st_size / 1024:.0f} KB')


if __name__ == '__main__':
    main()
