// ─────────────────────────────────────────────────────────────────────
// Browser bookmark sync (extension only) — reading a bookmarks folder (the
// Bookmarks bar, or another picked in Settings) as a config, syncing it once
// (Sync Now) or always (the Settings toggle), and the welcome window that
// offers the latter on a first run.
// ─────────────────────────────────────────────────────────────────────
// The extension API object, or null on the website. `chrome` exists on any
// Chrome page, so check for `permissions`, which only extension pages get.
const EXT_API = (globalThis.browser && globalThis.browser.permissions) ? globalThis.browser
	: (globalThis.chrome && globalThis.chrome.permissions) ? globalThis.chrome : null;
const WELCOME = 'webos_welcome';

const findBookmarksBar = tree => tree[0].children.find(n => n.folderType === 'bookmarks-bar' || n.id === 'toolbar_____' || n.id === '1');
const isFolder = n => !n.url && !!n.children;   // Firefox's separators have neither

// Every folder in the browser, in its own order: [{ node, depth }].
function bookmarkFolders(nodes, depth = 0) {
	return nodes.filter(isFolder).flatMap(node => [{ node, depth }, ...bookmarkFolders(node.children, depth + 1)]);
}

// The folder to sync: the one picked in Settings, else the Bookmarks bar. A
// picked folder that has since been deleted is an error, marked folderMissing,
// and never the bar instead: that would put on the desktop the very bookmarks
// the user chose to leave out.
function findSyncFolder(tree) {
	const picked = settings.syncFolder;
	if (!picked) {
		const bar = findBookmarksBar(tree);
		if (!bar) throw new Error(t('error.noBookmarksBar'));
		return bar;
	}
	const found = bookmarkFolders(tree[0].children).find(f => f.node.id === picked.id);
	if (!found) throw Object.assign(new Error(t('error.syncFolderMissing', { folder: picked.title })), { folderMissing: true });
	return found.node;
}

// Ask before a sync replaces what's here, naming the folder it reads.
function confirmSync(key) {
	return EXT_API.bookmarks.getTree().then(tree => confirm(t(key, { folder: findSyncFolder(tree).title })));
}

// Read the folder to sync as a config. Each folder in it becomes a category
// holding every link beneath it, however deep; loose links in it become
// desktop icons and also fill an "Uncategorized" category. The dock is kept
// as is. Needs the `bookmarks` permission already granted.
function readBrowserBookmarks() {
	return EXT_API.bookmarks.getTree().then(tree => {
		const folder = findSyncFolder(tree);

		// Only links the page can open; skips Firefox `place:` queries, bookmarklets, etc.
		const isLink = n => n.url && /^https?:/i.test(n.url);
		const toLink = n => ({ label: n.title || domainFrom(n.url), url: n.url });
		const linksUnder = n => isLink(n) ? [toLink(n)] : (n.children || []).flatMap(linksUnder);

		const desktopIcons = [], blocks = [], loose = [], seen = new Set();
		(folder.children || []).forEach(n => {
			if (isLink(n)) {
				if (seen.has(n.url)) return;
				seen.add(n.url);
				const { label, url } = toLink(n);
				loose.push({ label, url });
				desktopIcons.push({ label, url });
			} else if (n.children) {
				blocks.push({ title: n.title, links: linksUnder(n) });
			}
		});
		// A folder with no links at all would wipe the desktop and every category,
		// silently and on every new tab under Always sync: refuse instead.
		if (!loose.length && !blocks.some(b => b.links.length)) throw new Error(t('error.emptySyncFolder', { folder: folder.title }));
		// Loose links also get a category, so All Apps lists and searches them.
		if (loose.length) blocks.push({ title: t('apps.uncategorized'), links: loose });
		return keepIconPositions({ desktopIcons, dock: S.dock, bookmarkSections: [{ blocks }] });
	});
}

// A synced icon whose URL is already on the desktop keeps that icon's grid
// cell; the rest are left unplaced, for replaceState to put in free cells.
function keepIconPositions(cfg) {
	const current = new Map(S.desktopIcons.map(i => [i.url, i]));
	cfg.desktopIcons.forEach(icon => {
		const old = current.get(icon.url);
		if (old) { icon.x = old.x; icon.row = old.row; }
	});
	return cfg;
}

// Sync once, from a click: hand the folder's config to onConfig.
// `bookmarks` is an optional permission, requested here — first thing, since
// Firefox only allows it straight off a click.
function syncFromBrowser(onConfig) {
	EXT_API.permissions.request({ permissions: ['bookmarks'] }).then(granted => {
		if (!granted) return;
		renderSyncFolders();
		return confirmSync('confirm.sync').then(ok => ok && readBrowserBookmarks().then(onConfig));
	}).catch(err => alert(t('error.syncFailed', { msg: err.message })));
}

// ── Always-on browser sync ────────────────────────────────────────────
// While on, the desktop and app categories follow the synced folder: synced
// on every page load and again whenever a bookmark changes. Icons already on
// the desktop keep their cell (keepIconPositions); edits made here are
// replaced on the next sync.
// onChildrenReordered and onImportEnded are Chrome-only; Firefox skips them.
const BOOKMARK_EVENTS = ['onCreated', 'onRemoved', 'onChanged', 'onMoved', 'onChildrenReordered', 'onImportEnded'];
let autoSyncTimer = null;

// An import or a folder delete fires one event per bookmark: sync once after.
function scheduleAutoSync() {
	clearTimeout(autoSyncTimer);
	autoSyncTimer = setTimeout(runAutoSync, 300);
}

// Sync without asking, and redraw only if something changed: every new tab
// runs this, and most find the folder as they left it. Unlike a
// replace (applyConfig), it happens unasked, so it leaves the user where they
// were: the selected category, and edit mode if they're in it.
function runAutoSync() {
	if (!settings.autoSync) return Promise.resolve();   // since turned off in another tab
	return readBrowserBookmarks().then(cfg => {
		const before = JSON.stringify(S);
		replaceState(cfg);
		if (JSON.stringify(S) === before) return;
		renderDesktopIcons(); renderDock();
		if ($('allApps').classList.contains('open')) renderAllApps();
	}).catch(err => {
		console.warn('Bookmark sync failed:', err);
		if (!err.folderMissing) return;
		// Nothing left to follow: turn off, and say so once, not in every open tab.
		setAutoSync(false);
		renderSyncFolders();
		if (document.visibilityState === 'visible') alert(err.message);
	});
}

function watchBookmarks(on) {
	BOOKMARK_EVENTS.forEach(name => {
		const ev = EXT_API.bookmarks && EXT_API.bookmarks[name];
		if (!ev) return;
		if (on) ev.addListener(scheduleAutoSync); else ev.removeListener(scheduleAutoSync);
	});
}

function setAutoSync(on) {
	settings.autoSync = on;
	saveSettings();
	$('autoSyncToggle').checked = on;
	watchBookmarks(on);
	if (on) runAutoSync(); else clearTimeout(autoSyncTimer);
}

// From the toggle's click, or the welcome window's (ask = false: the window
// already asked). The permission request comes first, since Firefox only
// grants permissions straight off a user gesture.
function toggleAutoSync(on, ask = true) {
	if (!on) { setAutoSync(false); return; }
	EXT_API.permissions.request({ permissions: ['bookmarks'] }).then(granted => {
		if (granted) renderSyncFolders();
		return granted && (!ask || confirmSync('confirm.autoSync'));
	}).then(ok => setAutoSync(!!ok)).catch(err => { setAutoSync(false); alert(t('error.syncFailed', { msg: err.message })); });
}

// On load: pick up where the last tab left off, unless the permission has
// since been revoked, which turns the setting off.
function startAutoSync() {
	if (!settings.autoSync) return;
	EXT_API.permissions.contains({ permissions: ['bookmarks'] })
		.then(granted => setAutoSync(granted))
		.catch(() => setAutoSync(false));
}

// ── Folder to sync ────────────────────────────────────────────────────
// The picker in Settings. Listing the folders needs the permission, so until
// it's granted a Choose… button stands in for the list and asks for it.
// Drawn on opening Settings, so it has the folders as they are then.
function renderSyncFolders() {
	if (!EXT_API) return Promise.resolve();
	return EXT_API.permissions.contains({ permissions: ['bookmarks'] }).then(granted => {
		$('syncFolderBtn').hidden = granted;
		$('syncFolderSelect').hidden = !granted;
		return granted && EXT_API.bookmarks.getTree().then(fillSyncFolders);
	}).catch(err => console.warn('Listing bookmark folders failed:', err));
}

// The Bookmarks bar's value is '', the default; any other folder's is its id.
function fillSyncFolders(tree) {
	const select = $('syncFolderSelect');
	const bar    = findBookmarksBar(tree);
	const picked = settings.syncFolder;
	select.replaceChildren(...bookmarkFolders(tree[0].children).map(({ node, depth }) => {
		const option = el('option', { value: node === bar ? '' : node.id, text: '\u2003'.repeat(depth) + node.title });
		option.dataset.title = node.title;
		return option;
	}));
	select.value = picked ? picked.id : '';
	// Deleted since: still shown as the choice, until another is made.
	if (picked && select.value !== picked.id) {
		select.prepend(el('option', { value: picked.id, text: '⚠ ' + picked.title, disabled: true, selected: true }));
	}
}

// A new choice counts from the next sync. Under Always sync that is now, and
// it replaces what's here, so ask first, and go back to the old one on a no.
function pickSyncFolder() {
	const select = $('syncFolderSelect');
	const before = settings.syncFolder;
	settings.syncFolder = select.value ? { id: select.value, title: select.selectedOptions[0].dataset.title } : null;
	const ask = settings.autoSync ? confirmSync('confirm.autoSync') : Promise.resolve(true);
	return ask.then(ok => {
		if (!ok) settings.syncFolder = before;
		saveSettings();
		renderSyncFolders();
		if (ok && settings.autoSync) runAutoSync();
	}).catch(err => {
		settings.syncFolder = before;
		renderSyncFolders();
		alert(t('error.syncFailed', { msg: err.message }));
	});
}

// ── Welcome window ────────────────────────────────────────────────────
// First run in the extension: asks whether to keep the desktop in sync with
// the browser, before anything is synced. Called once the boot splash lifts.
function showWelcome() {
	let pending = false;
	try { pending = localStorage.getItem(WELCOME) === '1'; } catch (_) {}
	if (!EXT_API || !pending) return;

	const win  = $('welcome');
	const done = () => {
		try { localStorage.removeItem(WELCOME); } catch (_) {}
		win.classList.remove('open');
	};
	$('welcomeExplore').addEventListener('click', done);
	// Straight from the click: Firefox only grants permissions on a user gesture.
	// The window was the question, so the toggle doesn't ask again.
	$('welcomeSync').addEventListener('click', () => { done(); toggleAutoSync(true, false); });
	win.classList.add('open');
}

// ── Setup ─────────────────────────────────────────────────────────────
// `onConfig` puts a synced config on the desktop (app.js's applyConfig).
// `firstRun` (nothing saved yet) flags the welcome window, which then shows
// until the user picks an option, even if this tab is closed first. The
// website can't read bookmarks: it has neither the welcome window nor the
// Settings sync section.
function setupSync(onConfig, firstRun) {
	if (!EXT_API) { $('settingsSync').remove(); return; }
	if (firstRun) try { localStorage.setItem(WELCOME, '1'); } catch (_) {}
	$('autoSyncToggle').checked = settings.autoSync;
	$('syncNowBtn').addEventListener('click', () => syncFromBrowser(onConfig));
	$('autoSyncToggle').addEventListener('change', e => toggleAutoSync(e.target.checked));
	$('syncFolderSelect').addEventListener('change', pickSyncFolder);
	// Straight from the click: Firefox only grants permissions on a user gesture.
	$('syncFolderBtn').addEventListener('click', () => {
		EXT_API.permissions.request({ permissions: ['bookmarks'] })
			.then(granted => granted && renderSyncFolders().then(() => $('syncFolderSelect').focus()))
			.catch(err => alert(t('error.syncFailed', { msg: err.message })));
	});
	startAutoSync();
}
