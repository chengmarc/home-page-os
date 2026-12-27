"""Build the website into dist/site/, which home.chengmarc.com serves (wrangler.jsonc).

src/ stays the one source: this writes a page per language, so each of the
languages in src/scripts/i18n.js has its own address that search engines can
index, with its words already in the HTML. Everything else src/ holds goes
under assets/:

    dist/site/
        index.html          /: English, and the page for every other language (x-default)
        en/index.html       /en/: English again; its canonical is /
        zh-CN/  es/  ja/  de/  fr/  pt-BR/  ru/
        robots.txt          crawlers look for it at the root only
        sitemap.xml         every page with its alternates
        assets/             styles/, scripts/, wallpapers/, site/… as in src/

Each page is src/index.html with every data-i18n text and data-i18n-*
attribute filled in from i18n.js, as i18n.js itself does in the browser, and
a head of its own: <title> and description from meta.title and
meta.description, canonical, hreflang links to every language, og:locale;
and the phone page's links to every language.
<html data-page-lang> makes the page open in its language (browserLanguage in
i18n.js) unless the visitor picked another in Settings. Every page finds its
files through <base href="assets/"> (in a language's folder, "../assets/"),
so they work opened from disk as well, and the head's absolute links to files
(og:image, the structured data's images) get /assets/ too.

dist/ is not kept in git, and none of this goes into the extension (build.py).

Workers Builds runs this before each deploy (build command
`python3 packaging/build_site.py`). Run from anywhere:  python packaging/build_site.py
"""
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
SITE = ROOT / 'dist' / 'site'
ASSETS = SITE / 'assets'
# What goes elsewhere than under assets/: the page, written per language, and robots.txt, at the root.
ROBOTS = SRC / 'site' / 'robots.txt'
ELSEWHERE = {SRC / 'index.html', ROBOTS}
ORIGIN = 'https://home.chengmarc.com'

# Open Graph wants a territory with each language.
OG_LOCALE = {'en': 'en_US', 'zh-CN': 'zh_CN', 'es': 'es_ES', 'ja': 'ja_JP', 'de': 'de_DE',
             'fr': 'fr_FR', 'pt-BR': 'pt_BR', 'ru': 'ru_RU'}


def read_strings() -> dict:
    """STRINGS from i18n.js: {language: {key: text}}. Each entry is one line,
    "key": "text", in JSON's own syntax."""
    js = (SRC / 'scripts' / 'i18n.js').read_text(encoding='utf-8')
    strings, lang = {}, None
    for line in js.splitlines():
        if m := re.match(r"^\t'([\w-]+)': \{$", line):
            lang = strings.setdefault(m.group(1), {})
        elif line.startswith('\t}'):
            lang = None
        elif lang is not None and line.startswith('\t\t"'):
            lang.update(json.loads('{' + line.strip().rstrip(',') + '}'))
    if not strings.get('en'):
        raise SystemExit('build_site.py: found no strings in src/scripts/i18n.js')
    return strings


def read_names() -> dict:
    """LANGUAGES from i18n.js: each language in its own name."""
    js = (SRC / 'scripts' / 'i18n.js').read_text(encoding='utf-8')
    line = re.search(r'^const LANGUAGES = \{(.*)\};$', js, re.M)
    if not line:
        raise SystemExit('build_site.py: found no LANGUAGES in src/scripts/i18n.js')
    return dict(re.findall(r"'([\w-]+)': '([^']+)'", line.group(1)))


def language_links(strings: dict, lang: str) -> str:
    """The phone page's links to every language's page. English is /en/, not /: / opens in the browser's language.
    Relative to assets/, where every page's links start (<base>)."""
    names = read_names()
    return ''.join(f'<a href="../{code}/" hreflang="{code}" lang="{code}"'
                   + (' aria-current="page"' if code == lang else '') + f'>{names[code]}</a>' for code in strings)


def url(lang: str) -> str:
    """A language's canonical address: English is the root."""
    return ORIGIN + '/' if lang == 'en' else f'{ORIGIN}/{lang}/'


def translate(html: str, table: dict, en: dict) -> str:
    """Fill every data-i18n text and data-i18n-* attribute, as translatePage() does."""
    word = lambda key: table.get(key, en.get(key, key))

    def text(m):
        return m.group(1) + escape(word(m.group(3)), quote=False) + m.group(4)
    html = re.sub(r'(<(\w+)\b[^>]*?\sdata-i18n="([^"]+)"[^>]*>)[^<]*(</\2>)', text, html)

    def attrs(m):
        tag = m.group(0)
        for data, attr in (('title', 'title'), ('placeholder', 'placeholder'), ('aria', 'aria-label'), ('alt', 'alt')):
            k = re.search(rf'\sdata-i18n-{data}="([^"]+)"', tag)
            if not k:
                continue
            value = escape(word(k.group(1)), quote=True)
            if re.search(rf'\s{attr}="', tag):
                tag = re.sub(rf'(\s{attr}=")[^"]*(")', lambda a: a.group(1) + value + a.group(2), tag, count=1)
            else:
                tag = tag[:-1] + f' {attr}="{value}">'
        return tag
    return re.sub(r'<[^>]*\sdata-i18n-(?:title|placeholder|aria|alt)="[^"]*"[^>]*>', attrs, html)


def page(src_html: str, strings: dict, lang: str, at: str) -> str:
    """The page for `lang`, served at `at` ('' for the root, else its folder)."""
    table, en = strings[lang], strings['en']
    html = translate(src_html, table, en)

    def sub(pattern, repl):
        nonlocal html
        html, n = re.subn(pattern, lambda m: repl, html, count=1)
        if n != 1:
            raise SystemExit(f'build_site.py: src/index.html has no {pattern!r}')

    title = escape(table['meta.title'], quote=True)
    description = escape(table['meta.description'], quote=True)
    canonical = url(lang)
    sub(r'<html lang="[^"]*">', f'<html lang="{lang}"' + (f' data-page-lang="{lang}"' if at else '') + '>')
    # Relative, so the built pages also work opened from disk (file://).
    sub(r'<meta charset="UTF-8">', '<meta charset="UTF-8">\n\t<base href="' + ('../' if at else '') + 'assets/">')
    # Absolute links to a file of src/ (og:image, the structured data's
    # images): the file now lives under /assets/.
    def to_assets(m):
        return ORIGIN + '/assets/' + m.group(1) if (SRC / m.group(1)).is_file() else m.group(0)
    html = re.sub(re.escape(ORIGIN) + r'/([\w./-]+\.\w+)', to_assets, html)
    sub(r'<title>.*?</title>', f'<title>{title}</title>')
    sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{description}">')
    sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{title}">')
    sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{description}">')
    sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{canonical}">')
    alternates = ''.join(f'\n\t<link rel="alternate" hreflang="{code}" href="{url(code)}">' for code in strings)
    alternates += f'\n\t<link rel="alternate" hreflang="x-default" href="{url("en")}">'
    locales = f'\n\t<meta property="og:locale" content="{OG_LOCALE[lang]}">' + ''.join(
        f'\n\t<meta property="og:locale:alternate" content="{OG_LOCALE[code]}">' for code in strings if code != lang)
    sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{canonical}">' + alternates)
    sub(r'<meta property="og:type" content="website">', '<meta property="og:type" content="website">' + locales)
    sub(r'"inLanguage": "[^"]*"', f'"inLanguage": "{lang}"')
    sub(r'(?<=data-i18n-aria="settings.languageTitle">)(?=</nav>)', language_links(strings, lang))
    return html


def sitemap(strings: dict) -> str:
    today = date.today().isoformat()
    links = ''.join(f'\n\t\t<xhtml:link rel="alternate" hreflang="{code}" href="{url(code)}"/>' for code in strings)
    links += f'\n\t\t<xhtml:link rel="alternate" hreflang="x-default" href="{url("en")}"/>'
    urls = ''.join(f'\n\t<url>\n\t\t<loc>{url(code)}</loc>\n\t\t<lastmod>{today}</lastmod>{links}\n\t</url>'
                   for code in strings)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
            f'{urls}\n</urlset>\n')


def main() -> None:
    strings = read_strings()
    missing = [(code, key) for code, table in strings.items() for key in ('meta.title', 'meta.description') if key not in table]
    if missing:
        raise SystemExit(f'build_site.py: i18n.js is missing {missing}')
    src_html = (SRC / 'index.html').read_text(encoding='utf-8')

    shutil.rmtree(SITE, ignore_errors=True)
    shutil.copytree(SRC, ASSETS, ignore=lambda folder, names: {n for n in names if Path(folder, n) in ELSEWHERE})
    shutil.copy2(ROBOTS, SITE)
    pages = [('en', '')] + [(code, code) for code in strings]   # English twice: / and /en/
    for lang, at in pages:
        out = SITE / at / 'index.html'
        out.parent.mkdir(exist_ok=True)
        html = page(src_html, strings, lang, at)   # /en/'s canonical is url('en'): the root
        out.write_text(html, encoding='utf-8')
        print(f'dist/site/{at + "/" if at else ""}index.html  {lang}')
    (SITE / 'sitemap.xml').write_text(sitemap(strings), encoding='utf-8')
    print(f'dist/site/sitemap.xml  {len(strings)} addresses')


if __name__ == '__main__':
    main()
