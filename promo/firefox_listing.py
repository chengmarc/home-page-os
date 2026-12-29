"""Fill in the Firefox listing, in every language: name, summary, description, screenshot captions.

    python3 promo/firefox_listing.py          show what would change; sends nothing
    python3 promo/firefox_listing.py --send   send it; asks for the API key and secret

Firefox reads a package's languages only when the add-on is first created, so a new version changes none of this.
The words come from packaging/_locales/, promo/listing/description.md and promo/listing/firefox.md.
Key and secret: https://addons.mozilla.org/developers/addon/api/key/ (typed in each time, never saved).
"""
import base64, getpass, hashlib, hmac, json, os, re, ssl, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = 'https://addons.mozilla.org/api/v5/addons/addon/homepage-os/'
# The heading in promo/listing/, the folder in packaging/_locales/, Firefox's own code.
LANGUAGES = [
    ('English', 'en', 'en-US'), ('Español', 'es', 'es-ES'), ('Français', 'fr', 'fr'), ('Português', 'pt_BR', 'pt-BR'),
    ('Deutsch', 'de', 'de'), ('Русский', 'ru', 'ru'), ('简体中文', 'zh_CN', 'zh-CN'), ('日本語', 'ja', 'ja'),
]
LIMITS = {'name': 50, 'summary': 250, 'description': 15000}
CERTIFICATES = '/etc/ssl/cert.pem'  # python.org's Python on a Mac comes without any
TLS = ssl.create_default_context(cafile=CERTIFICATES if os.path.exists(CERTIFICATES) else None)


def block(file, heading):
    """The text block under a heading of a file in promo/listing/."""
    text = (ROOT / 'promo/listing' / file).read_text(encoding='utf-8')
    return re.search(rf'^{re.escape(heading)}\n\n```text\n(.*?)\n```', text, re.M | re.S)[1]


def words():
    fields, captions = {'name': {}, 'summary': {}, 'description': {}}, {}
    names = dict(line.split(' = ', 1) for line in block('firefox.md', '#### Shorter names').splitlines())
    for heading, folder, code in LANGUAGES:
        messages = json.loads((ROOT / f'packaging/_locales/{folder}/messages.json').read_text(encoding='utf-8'))
        fields['name'][code] = names.get(code, messages['appName']['message'])
        fields['summary'][code] = messages['appDescription']['message']
        fields['description'][code] = block('description.md', f'## {heading}')
        captions[code] = block('firefox.md', f'#### {heading}').splitlines()
        assert len(captions[code]) == 3, f'{code}: {len(captions[code])} captions, not 3'
        for field, limit in LIMITS.items():
            assert len(fields[field][code]) <= limit, f'{code}: {field} is over {limit} characters'
    return fields, captions


def token(key, secret):
    encode = lambda data: base64.urlsafe_b64encode(data).rstrip(b'=')
    now = int(time.time())
    claims = {'iss': key, 'jti': str(uuid.uuid4()), 'iat': now, 'exp': now + 60}
    signed = b'.'.join(encode(json.dumps(part).encode()) for part in ({'alg': 'HS256', 'typ': 'JWT'}, claims))
    return (signed + b'.' + encode(hmac.new(secret.encode(), signed, hashlib.sha256).digest())).decode()


def call(url, body=None, login=None):
    headers = {'User-Agent': 'firefox-listing-script', 'Content-Type': 'application/json'}
    if login:
        headers['Authorization'] = 'JWT ' + token(*login)
    request = urllib.request.Request(url, json.dumps(body).encode() if body else None, headers, method='PATCH' if body else 'GET')
    try:
        with urllib.request.urlopen(request, context=TLS, timeout=60) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        sys.exit(f'Firefox said no ({error.code}): {error.read().decode()[:2000]}')


def main():
    fields, captions = words()
    live = call(f'{API}?fresh={uuid.uuid4()}')  # the plain address can be a copy some minutes old
    previews = sorted(live['previews'], key=lambda preview: preview['position'])
    assert len(previews) == 3, f'the listing has {len(previews)} screenshots, not 3'
    for _, _, code in LANGUAGES:
        print(f'\n{code}')
        for field in fields:
            new, old = fields[field][code], (live[field] or {}).get(code)
            state = 'same   ' if new == old else 'changes' if old else 'new    '
            print(f'  {state} {field}: {new.splitlines()[0]}')
        for number, (preview, caption) in enumerate(zip(previews, captions[code]), 1):
            state = 'same   ' if caption == (preview['caption'] or {}).get(code) else 'new    '
            print(f'  {state} caption {number}: {caption}')
    if '--send' not in sys.argv:
        return print('\nNothing sent. To send it: python3 promo/firefox_listing.py --send')
    login = getpass.getpass('\nAPI key (JWT issuer), hidden: ').strip(), getpass.getpass('API secret, hidden: ').strip()
    call(API, fields, login)
    print('Names, summaries and descriptions sent.')
    for index, preview in enumerate(previews):
        call(f'{API}previews/{preview["id"]}/', {'caption': {code: captions[code][index] for code in captions}}, login)
        print(f'Captions of screenshot {index + 1} sent.')


main()
