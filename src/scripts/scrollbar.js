// ─────────────────────────────────────────────────────────────────────
// Scroll bar — our own, for All Apps and the windows, so it looks the same
// in every browser and on every system
// ─────────────────────────────────────────────────────────────────────
// Only the bar is ours: the browser still does the scrolling (wheel,
// trackpad, touch, keys), and the bar follows. It takes no room, as on macOS:
// it shows while the box scrolls or the pointer moves over it, then fades.
// Drag the thumb, or press anywhere on the track to bring the thumb there.
//
// The bar sits beside the box, in the box's parent, so redrawing what's in
// the box leaves it alone. Looks: scrollbar.css.
const SCROLLBAR_LINGER    = 1100;   // ms it stays once nothing moves
const SCROLLBAR_MIN_THUMB = 36;     // px

function attachScrollbar(box) {
	const thumb = el('div', { class: 'scrollbar-thumb' });
	const bar   = el('div', { class: 'scrollbar' }, thumb);
	bar.setAttribute('aria-hidden', 'true');   // the box itself is what scrolls
	box.classList.add('has-scrollbar');
	box.parentElement.classList.add('scrollbar-host');
	box.after(bar);

	let grab = null;    // while dragging: where on the thumb it's held, px from its top
	let hideTimer = 0;
	let track = 0, size = 0, range = 0;   // px: the track, the thumb, how far the box scrolls

	function show() {
		if (!range) return;
		bar.classList.add('show');
		clearTimeout(hideTimer);
		hideTimer = setTimeout(() => {
			if (grab === null && !bar.matches(':hover')) bar.classList.remove('show');
		}, SCROLLBAR_LINGER);
	}
	function follow() {
		// Clamped: Safari scrolls past the ends as it bounces.
		const at = range ? Math.min(1, Math.max(0, box.scrollTop / range)) : 0;
		thumb.style.transform = `translateY(${at * (track - size)}px)`;
	}
	function measure() {
		range = Math.max(0, box.scrollHeight - box.clientHeight);
		if (range < 2) range = 0;   // a rounding leftover isn't worth a bar
		bar.hidden = !range;
		if (!range) return;
		bar.style.top    = box.offsetTop + 'px';
		bar.style.height = box.offsetHeight + 'px';
		const pad = getComputedStyle(bar);
		track = bar.clientHeight - parseFloat(pad.paddingTop) - parseFloat(pad.paddingBottom);
		size  = Math.min(track, Math.max(SCROLLBAR_MIN_THUMB, track * box.clientHeight / box.scrollHeight));
		thumb.style.height = size + 'px';
		follow();
	}

	box.addEventListener('scroll', () => { follow(); show(); }, { passive: true });
	box.addEventListener('pointermove', show, { passive: true });
	bar.addEventListener('pointermove', show, { passive: true });
	bar.addEventListener('pointerleave', show);
	// The bar lies over the box's edge, not in it: pass the wheel on.
	bar.addEventListener('wheel', e => {
		if (e.ctrlKey) return;   // zooming
		e.preventDefault();
		const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? box.clientHeight : 1;
		box.scrollTop += e.deltaY * unit;
	}, { passive: false });

	const dragTo = e => {
		const top = bar.getBoundingClientRect().top + parseFloat(getComputedStyle(bar).paddingTop);
		if (track > size) box.scrollTop = (e.clientY - top - grab) / (track - size) * range;
		follow();   // now: Safari sends the scroll event a frame or two late
	};
	bar.addEventListener('pointerdown', e => {
		if (e.button !== 0) return;
		e.preventDefault();   // no text selection, and the search keeps its focus
		const r = thumb.getBoundingClientRect();
		const onThumb = e.clientY >= r.top && e.clientY <= r.bottom;
		grab = onThumb ? e.clientY - r.top : size / 2;
		bar.setPointerCapture(e.pointerId);
		bar.classList.add('dragging');
		if (!onThumb) dragTo(e);
		show();
	});
	bar.addEventListener('pointermove', e => { if (grab !== null) dragTo(e); });
	const release = () => { grab = null; bar.classList.remove('dragging'); show(); };
	bar.addEventListener('pointerup', release);
	bar.addEventListener('lostpointercapture', release);

	// The box resized, or what's in it did or was replaced (a search, another
	// language, an app installed).
	const sizes = new ResizeObserver(measure);
	const watch = () => { sizes.disconnect(); sizes.observe(box); for (const kid of box.children) sizes.observe(kid); };
	new MutationObserver(watch).observe(box, { childList: true });
	watch();
}
