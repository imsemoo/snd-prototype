/* سند — media: the video player and the photo viewer.
   ---------------------------------------------------------------------
   Video: any [data-play] (a clip in the reel) or [data-play-current] (the
   screen's poster, title and sun, which play whatever clip is on screen)
   opens the page's <dialog data-player> and plays there in Vidstack 1.15.6
   (Default Layout, Arabic words from the dialog). The library loads on the
   first press only; a middle or modified click keeps the link (YouTube).

   Photos: a press on a photo in [data-gallery] (and the story's lead
   photo) opens PhotoSwipe 5.4.4 on it, with the set's other photos beside
   it. The page reads right to left, so the set is handed over reversed and
   the arrows swap names: the next photo is to the left. Both libraries are
   vendored (vendor/), never loaded from a CDN. */
import PhotoSwipeLightbox from '../vendor/photoswipe-5.4.4/photoswipe-lightbox.esm.min.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ───────── Video ───────── */
const dialog = document.querySelector('[data-player]');
if (dialog) {
  const stage = dialog.querySelector('[data-player-stage]');
  const titleEl = dialog.querySelector('[data-player-title]');
  const tagEl = dialog.querySelector('[data-player-tag]');
  const linkEl = dialog.querySelector('[data-player-link]');
  let words = {};
  try { words = JSON.parse(dialog.dataset.words || '{}'); } catch { words = {}; }
  let library = null;
  let opener = null;

  const load = () => {
    if (library) return library;
    (dialog.dataset.css || '').split(',').filter(Boolean).forEach((href) => {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = href;
      document.head.appendChild(link);
    });
    library = import(new URL(dialog.dataset.vidstack, document.baseURI).href)
      .then(() => Promise.all([customElements.whenDefined('media-player'), customElements.whenDefined('media-video-layout')]));
    return library;
  };

  // Without Vidstack: YouTube's own frame, privacy-enhanced.
  const plain = (src, title) => {
    const id = /^youtube\/([\w-]{11})$/.exec(src)?.[1];
    if (!id) return;
    const frame = document.createElement('iframe');
    frame.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&playsinline=1&rel=0`;
    frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    frame.allowFullscreen = true;
    frame.title = title;
    frame.className = 'player__plain';
    stage.replaceChildren(frame);
  };

  const open = (clip, trigger) => {
    const d = clip.dataset;
    opener = trigger;
    titleEl.textContent = d.title || '';
    tagEl.textContent = d.desk || '';
    tagEl.hidden = !d.desk;
    linkEl.href = clip.href;

    const player = document.createElement('media-player');
    player.setAttribute('src', d.play);
    player.setAttribute('title', d.title || '');
    player.setAttribute('playsinline', '');
    player.setAttribute('autoplay', '');
    player.setAttribute('view-type', 'video');
    player.setAttribute('dir', 'ltr'); // the layout has no right-to-left geometry
    if (d.poster) player.setAttribute('poster', d.poster);
    player.addEventListener('error', () => {
      if (stage.querySelector('.player__error')) return;
      const note = document.createElement('p');
      note.className = 'player__error';
      note.setAttribute('role', 'alert');
      note.textContent = dialog.dataset.error || '';
      stage.appendChild(note);
    });
    const layout = document.createElement('media-video-layout');
    player.append(document.createElement('media-provider'), layout);
    stage.replaceChildren(player);
    dialog.showModal();

    if (!window.customElements) { plain(d.play, d.title || ''); return; }
    load().then(() => {
      layout.translations = words;
      layout.colorScheme = 'dark';
    }).catch(() => plain(d.play, d.title || ''));
  };

  // Closing stops the clip and gives focus back to what opened it.
  dialog.addEventListener('close', () => {
    const player = stage.querySelector('media-player');
    try { player?.pause(); } catch { /* not ready yet */ }
    stage.replaceChildren();
    opener?.focus({ preventScroll: true });
  });
  // Taken down, Vidstack's YouTube provider rejects the commands it still had
  // queued with «provider destroyed». Expected on every close, so not an error.
  addEventListener('unhandledrejection', (event) => {
    const reason = event.reason?.message ?? event.reason;
    if (reason === 'provider destroyed') event.preventDefault();
  });
  // A press on the backdrop closes, as the menu panel does.
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });

  document.addEventListener('click', (event) => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const direct = event.target.closest('[data-play]');
    const current = event.target.closest('[data-play-current]');
    if (!direct && !current) return;
    const clip = direct || current.closest('[data-screen]')?.querySelector('[data-clip][aria-current]');
    if (!clip) return;
    event.preventDefault();
    open(clip, direct || current);
  });
}

/* ───────── Photos ───────── */
const RTL = document.documentElement.dir === 'rtl';
const sets = [
  ...[...document.querySelectorAll('[data-gallery]')].map((root) => [...root.querySelectorAll('[data-photo]')]),
  ...[...document.querySelectorAll('[data-lead-photo]')].map((link) => [link]),
].filter((set) => set.length);

if (sets.length) {
  const lightbox = new PhotoSwipeLightbox({
    dataSource: [],
    pswpModule: () => import('../vendor/photoswipe-5.4.4/photoswipe.esm.min.js'),
    bgOpacity: 0.95,
    showHideAnimationType: calm ? 'none' : 'zoom',
    padding: { top: 64, bottom: 120, left: 16, right: 16 },
    loop: false,
    closeTitle: 'إغلاق',
    zoomTitle: 'تكبير',
    arrowPrevTitle: RTL ? 'الصورة التالية' : 'الصورة السابقة',
    arrowNextTitle: RTL ? 'الصورة السابقة' : 'الصورة التالية',
    errorMsg: 'تعذر تحميل الصورة',
  });

  // The caption under each photo: its desk, its headline, and the way to the story.
  lightbox.on('uiRegister', () => {
    lightbox.pswp.ui.registerElement({
      name: 'snd-caption',
      order: 9,
      isButton: false,
      appendTo: 'root',
      onInit: (el, pswp) => {
        el.className = 'pswp__snd-caption';
        el.dir = 'rtl';
        const fill = () => {
          const s = pswp.currSlide?.data || {};
          el.replaceChildren();
          if (s.desk) { const tag = document.createElement('span'); tag.className = 'tag'; tag.textContent = s.desk; el.appendChild(tag); }
          if (s.title) { const h = document.createElement('p'); h.textContent = s.title; el.appendChild(h); }
          if (s.href) { const a = document.createElement('a'); a.href = s.href; a.textContent = 'اقرأ الخبر'; el.appendChild(a); }
        };
        pswp.on('change', fill);
        fill();
      },
    });
  });
  lightbox.init();

  sets.forEach((set) => {
    set.forEach((link, k) => {
      link.addEventListener('click', (event) => {
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const slides = set.map((item) => {
          const img = item.querySelector('img');
          return {
            src: item.dataset.photo || img.currentSrc || img.src,
            width: +img.getAttribute('width') || img.naturalWidth || 1200,
            height: +img.getAttribute('height') || img.naturalHeight || 675,
            alt: img.alt || '',
            msrc: img.currentSrc || img.src,
            element: img,
            desk: item.dataset.photoDesk || '',
            title: item.dataset.photoTitle || '',
            href: item.dataset.photoTitle ? item.href : '',
          };
        });
        lightbox.options.dataSource = RTL ? slides.reverse() : slides;
        lightbox.loadAndOpen(RTL ? set.length - 1 - k : k);
      });
    });
  });
}
