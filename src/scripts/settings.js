// ─────────────────────────────────────────────────────────────────────
// Settings — wallpaper, language, start view, the country switch, and backup:
// Import, Export and Restore Defaults. Settings are saved apart from the
// desktop state, so Import and Restore Defaults leave them alone.
// ─────────────────────────────────────────────────────────────────────
const SETTINGS_STORE = 'webos_settings';

// Built-in wallpapers, in src/wallpapers/, with a 320x180 thumbnail of each
// under the same name in src/thumbs/ for the Settings swatches, and a blurred
// copy in src/blurred/ for All Apps. Names are
// places, so they stay untranslated. High Sierra is the default, set in
// styles/base.css itself; an unknown saved id (such as an older preset)
// falls back to it.
const WALLPAPER_DIR = 'wallpapers/';
const THUMB_DIR     = 'thumbs/';
const BLURRED_DIR   = 'blurred/';
const WALLPAPERS = [
	{ id: 'el-capitan',  name: 'El Capitan',  file: '10.11_el_capitan.jpg' },
	{ id: 'high-sierra', name: 'High Sierra', file: '10.13_high_sierra.jpg' },
	{ id: 'mojave',      name: 'Mojave',      file: '10.14_mojave.jpg' },
	{ id: 'catalina',    name: 'Catalina',    file: '10.15_catalina.jpg' },
	{ id: 'big-sur',     name: 'Big Sur',     file: '11_big_sur.jpg' },
	{ id: 'tahoe',       name: 'Tahoe',       file: '26_tahoe.jpg' },
];
const DEFAULT_WALLPAPER = WALLPAPERS.find(w => w.id === 'high-sierra');

// startView: what the page opens on, 'desktop' or 'allApps'.
// syncFolder: the bookmarks folder to sync, { id, title }, or null for the
// Bookmarks bar (sync.js). The title is only for saying which one is gone.
let settings = { wallpaper: DEFAULT_WALLPAPER.id, autoSync: false, syncFolder: null, startView: 'desktop', showLocation: true, language: 'auto' };

function loadSettings() {
	try { Object.assign(settings, JSON.parse(localStorage.getItem(SETTINGS_STORE)) || {}); } catch (_) {}
	// Saved before the IP chip went, as showIP: the same switch, kept as it was.
	if ('showIP' in settings) { settings.showLocation = settings.showIP; delete settings.showIP; }
}
function saveSettings() {
	try { localStorage.setItem(SETTINGS_STORE, JSON.stringify(settings)); } catch (_) {}
}

// ── Wallpaper ─────────────────────────────────────────────────────────
// Images are resolved against the page, not the stylesheet, so one path
// works on the site and in the extension.
function wallpaperUrl(path) {
	return 'url("' + new URL(path, document.baseURI).href + '")';
}

function currentWallpaper() {
	return WALLPAPERS.find(w => w.id === settings.wallpaper) || DEFAULT_WALLPAPER;
}

function applyWallpaper() {
	const w = currentWallpaper();
	const root = document.documentElement;
	root.classList.toggle('custom-wallpaper', w !== DEFAULT_WALLPAPER);
	if (w === DEFAULT_WALLPAPER) {
		root.style.removeProperty('--wallpaper');
		root.style.removeProperty('--wallpaper-blurred');
	} else {
		root.style.setProperty('--wallpaper', wallpaperUrl(WALLPAPER_DIR + w.file) + ' top center / cover');
		root.style.setProperty('--wallpaper-blurred', wallpaperUrl(BLURRED_DIR + w.file) + ' top center / cover');
	}
}

function renderWallpapers() {
	const grid = $('wallpaperGrid');
	grid.innerHTML = '';
	WALLPAPERS.forEach(w => {
		const preview = el('span', { class: 'wallpaper-preview' });
		preview.style.background = wallpaperUrl(THUMB_DIR + w.file) + ' center / cover';
		const btn = el('button', { class: 'wallpaper-swatch', title: w.name, data: { id: w.id } },
			preview, el('span', { class: 'wallpaper-name', text: w.name }));
		const sel = w === currentWallpaper();
		btn.classList.toggle('sel', sel);
		btn.setAttribute('aria-pressed', String(sel));
		grid.appendChild(btn);
	});
}

// ── Language ──────────────────────────────────────────────────────────
// Automatic first, named with the language it resolves to; then each
// language in its own name, so anyone can find theirs.
function renderLanguageSelect() {
	const select = $('languageSelect');
	select.innerHTML = '';
	select.appendChild(el('option', { value: 'auto', text: t('settings.auto', { name: LANGUAGES[browserLanguage()] }) }));
	for (const [code, name] of Object.entries(LANGUAGES)) select.appendChild(el('option', { value: code, text: name }));
	select.value = LANGUAGES[settings.language] ? settings.language : 'auto';
}

// The phone page's links to each language's page (the website only: build_site.py).
// A saved language wins over the page's own, so following a link saves its language.
function setupLanguageLinks() {
	document.querySelectorAll('.landing-langs a').forEach(a => {
		if (a.lang === LANG) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
		a.addEventListener('click', () => { settings.language = a.lang; saveSettings(); });
	});
}

// ── Settings window ───────────────────────────────────────────────────
function showSettings() {
	renderWallpapers();
	$('showLocationToggle').checked = settings.showLocation;
	$('startViewSelect').value = settings.startView;
	renderSyncFolders();
}

// `onConfig` puts a whole new config on the desktop (app.js's applyConfig):
// Import and Restore Defaults end there. The Browser Sync section is wired
// by sync.js.
function setupSettings(onConfig) {
	applyWallpaper();
	// Changed in another tab: take it in, or this one would go on syncing the
	// old folder, and write its old settings back on the next change here.
	window.addEventListener('storage', e => { if (e.key === SETTINGS_STORE) loadSettings(); });

	const panel = $('settingsPanel');
	$('mbSettings').addEventListener('click', e => { e.stopPropagation(); toggleWindow('settings'); });

	$('wallpaperGrid').addEventListener('click', e => {
		const btn = e.target.closest('.wallpaper-swatch');
		if (!btn) return;
		settings.wallpaper = btn.dataset.id;
		saveSettings(); applyWallpaper(); renderWallpapers();
	});

	renderLanguageSelect();
	$('languageSelect').addEventListener('change', e => {
		settings.language = e.target.value;
		saveSettings(); applyLanguage(settings.language);
	});
	setupLanguageLinks();
	onLanguageChange(() => { renderLanguageSelect(); renderWallpapers(); });

	$('startViewSelect').addEventListener('change', e => {
		settings.startView = e.target.value;
		saveSettings();
	});

	$('showLocationToggle').addEventListener('change', e => {
		settings.showLocation = e.target.checked;
		saveSettings(); showLocation(settings.showLocation);
	});

	$('exportBtn').addEventListener('click', exportConfig);
	$('importBtn').addEventListener('click', () => importConfig(onConfig));
	$('restoreBtn').addEventListener('click', () => {
		if (!confirm(t('confirm.restore'))) return;
		clearFaviconCache();
		onConfig(CFG);
	});

	registerWindow('settings', {
		el: panel, bar: $('settingsBar'), menuItem: $('mbSettings'),
		onOpen: showSettings,
	});
}
