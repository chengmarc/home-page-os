// ─────────────────────────────────────────────────────────────────────
// State
// ─────────────────────────────────────────────────────────────────────
// config.js holds the default content only: desktop icons, dock links and
// categories. What the OS itself fixes is set in code: the built-in dock
// apps here, the grid in grid.js.
const CFG   = window.WEBOS_CONFIG;
const STORE = 'webos_v1';

let S = {};

// An icon is known by its URL, so the desktop has each URL once: an imported
// config may repeat one, and the first is kept. The `key` that older saves
// and configs carry is no longer read. Every icon gets a cell (grid.js): one
// saved from the left edge (`col`, as older saves and configs do) is read as
// from the centre on this screen, and one with none takes the first free cell.
function ensureIconPositions() {
	const seen = new Set();
	S.desktopIcons = S.desktopIcons.filter(i => !seen.has(i.url) && seen.add(i.url));
	const { half } = gridSize();
	S.desktopIcons.forEach(i => {
		delete i.key;
		if (i.x == null && i.col != null) i.x = i.col - half;   // from the left edge, read on this screen
		delete i.col;
	});
	S.desktopIcons.forEach(i => {
		if (i.x == null || i.row == null) Object.assign(i, nextFreeCell(S.desktopIcons));
	});
}

// ─────────────────────────────────────────────────────────────────────
// Persistence
// ─────────────────────────────────────────────────────────────────────

// Collapse to one section of categories, each with a flat link list.
// Handles both the original nested shape (rows + moreLinks) and the
// already-normalized shape, so it's safe to run on any saved state.
function normalizeBookmarks() {
	const blocks = [];
	(S.bookmarkSections || []).forEach(sec => (sec.blocks || []).forEach(b => {
		const flat = [];
		(b.links || []).concat(b.moreLinks || []).forEach(row => {
			if (Array.isArray(row)) row.forEach(l => l && flat.push(l));
			else if (row) flat.push(row);
		});
		const sample = sampleOf(b, flat);
		blocks.push({ title: b.title, ...(sample !== undefined && { sample }), links: flat });
	}));
	S.bookmarkSections = [{ blocks }];
}

// The sample categories (config.js) carry `sample`, a name i18n.js translates,
// so they read in whatever language the page is in. Renaming one empties it,
// and its title is then the user's own; categories made or synced never have
// it. Desktops saved before 2.1.0 don't say, so there a category still just as
// it came is recognized by its title and links.
function sampleOf(block, links) {
	if (block.sample !== undefined) return 'sample.' + block.sample in STRINGS.en ? block.sample : '';
	const urls = ls => ls.map(l => l.url).join('\n');
	const same = CFG.bookmarkSections[0].blocks.find(b => b.title === block.title && urls(b.links) === urls(links));
	return same && same.sample;
}
const categoryTitle = c => c.sample ? t('sample.' + c.sample) : c.title;

// All Apps and Settings are dock items like any other ({ app: id }), so they
// can be moved, but never deleted. A dock saved or imported without them gets
// them back where the default dock has them: All Apps first, set off by a
// separator, and Settings last.
function ensureDockApps() {
	const has = app => S.dock.some(i => i && i.app === app);
	if (!has('allApps')) S.dock.unshift({ app: 'allApps' }, ...(S.dock[0] === 'separator' ? [] : ['separator']));
	if (!has('settings')) S.dock.push({ app: 'settings' });
}

function replaceState(cfg) {
	S = clone({ desktopIcons: cfg.desktopIcons, dock: cfg.dock, bookmarkSections: cfg.bookmarkSections });
	ensureDockApps();
	ensureIconPositions();
	normalizeBookmarks();
	saveState();
}

// True on a first run: nothing was saved, so the defaults are loaded.
function loadState() {
	let raw = null;
	try {
		raw = localStorage.getItem(STORE);
		if (raw) { S = JSON.parse(raw); ensureDockApps(); ensureIconPositions(); normalizeBookmarks(); saveState(); return false; }
	} catch (_) {}
	replaceState(CFG);
	return !raw;
}

function saveState() { localStorage.setItem(STORE, JSON.stringify(S)); }

// ─────────────────────────────────────────────────────────────────────
// Config import / export
// ─────────────────────────────────────────────────────────────────────
function importConfig(onConfig) {
	const input = document.createElement('input');
	input.type = 'file';
	input.accept = '.js';
	input.addEventListener('change', function () {
		const file = this.files[0];
		if (!file) return;
		const reader = new FileReader();
		reader.onload = function (e) {
			try {
				// Parse as data, never execute: strip the `window.WEBOS_CONFIG = … ;`
				// wrapper that exportConfig writes and read the rest as JSON.
				const json = e.target.result.trim()
					.replace(/^window\.WEBOS_CONFIG\s*=\s*/, '')
					.replace(/;\s*$/, '');
				const cfg = JSON.parse(json);
				if (!cfg || !cfg.desktopIcons || !cfg.dock || !cfg.bookmarkSections) {
					alert(t('error.invalidConfig'));
					return;
				}
				onConfig(cfg);
			} catch (err) {
				alert(t('error.importFailed', { msg: err.message }));
			}
		};
		reader.readAsText(file);
	});
	input.click();
}

function exportConfig() {
	const config = {
		desktopIcons: S.desktopIcons,
		dock: S.dock,
		bookmarkSections: S.bookmarkSections,
	};
	const content = 'window.WEBOS_CONFIG = ' + JSON.stringify(config, null, 2) + ';\n';
	const blob = new Blob([content], { type: 'text/javascript' });
	const url = URL.createObjectURL(blob);
	const a = document.createElement('a');
	a.href = url; a.download = 'config.js'; a.click();
	URL.revokeObjectURL(url);
}
