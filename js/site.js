// وكالة سند — page behaviour. Every piece checks for its element first, so one
// file serves every page.
(() => {
  // Menu panel: a native <dialog>, so Esc, the backdrop and focus return come free.
  const menu = document.querySelector('[data-menu]');
  if (menu) {
    document.querySelectorAll('[data-menu-open]').forEach((button) => button.addEventListener('click', () => menu.showModal()));
    menu.querySelector('[data-menu-close]')?.addEventListener('click', () => menu.close());
    menu.addEventListener('click', (event) => { if (event.target === menu) menu.close(); });
  }

  // Reading bar: how far through the text the reader is.
  const bar = document.querySelector('[data-progress]');
  const prose = document.querySelector('[data-prose]');
  if (bar && prose) {
    let pending = false;
    const update = () => {
      pending = false;
      const box = prose.getBoundingClientRect();
      const read = Math.min(1, Math.max(0, (innerHeight - box.top) / (box.height + innerHeight * 0.4)));
      bar.style.setProperty('--read', read.toFixed(3));
    };
    addEventListener('scroll', () => { if (!pending) { pending = true; requestAnimationFrame(update); } }, { passive: true });
    update();
  }

  // Text size: three steps, remembered.
  const sizeButton = document.querySelector('[data-text-size]');
  if (sizeButton && prose) {
    const steps = ['', '1.3rem', '1.45rem'];
    let step = Number(localStorage.getItem('snd-text') || 0) % steps.length;
    const apply = () => { prose.style.fontSize = steps[step]; };
    apply();
    sizeButton.addEventListener('click', () => { step = (step + 1) % steps.length; localStorage.setItem('snd-text', step); apply(); });
  }

  // Copy link, with the label confirming for two seconds.
  document.querySelectorAll('[data-copy-url]').forEach((button) => {
    button.addEventListener('click', async () => {
      const label = button.querySelector('[data-label]');
      try {
        await navigator.clipboard.writeText(location.href);
        const before = label.textContent;
        label.textContent = 'تم النسخ';
        setTimeout(() => { label.textContent = before; }, 2000);
      } catch { /* clipboard refused: the address bar still has the link */ }
    });
  });

  // Native share where the device has it; otherwise the button is hidden.
  document.querySelectorAll('[data-share]').forEach((button) => {
    if (!navigator.share) { button.hidden = true; return; }
    button.addEventListener('click', () => navigator.share({ title: document.title, url: location.href }).catch(() => {}));
  });
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  // Masthead: tightens once the reader leaves the top of the page.
  const masthead = document.querySelector('[data-masthead]');
  if (masthead) {
    let ticking = false;
    const fold = () => { ticking = false; masthead.classList.toggle('is-compact', scrollY > 80); };
    addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(fold); } }, { passive: true });
    fold();
  }

  // Desks: one sun bar sits under the current desk and glides to the one pointed at.
  const track = document.querySelector('[data-desks]');
  const marker = track?.querySelector('[data-desk-marker]');
  if (track && marker) {
    const links = [...track.querySelectorAll('a')];
    const current = links.find((link) => link.hasAttribute('aria-current'));
    const markLink = (link) => {
      links.forEach((other) => other.toggleAttribute('data-marked', other === link));
      if (!link) { marker.style.setProperty('--w', '0px'); return; }
      const box = link.getBoundingClientRect();
      const origin = track.getBoundingClientRect();
      marker.style.setProperty('--x', `${box.left - origin.left + track.scrollLeft}px`);
      marker.style.setProperty('--w', `${box.width}px`);
    };
    links.forEach((link) => {
      link.addEventListener('pointerenter', () => markLink(link));
      link.addEventListener('focus', () => markLink(link));
    });
    track.addEventListener('pointerleave', () => markLink(current));
    track.addEventListener('focusout', (event) => { if (!track.contains(event.relatedTarget)) markLink(current); });
    // Place it without a slide on first paint, then let it move.
    marker.style.transition = 'none';
    markLink(current);
    requestAnimationFrame(() => { marker.style.transition = ''; });
    // The track widens when the masthead folds or the window resizes, and in RTL
    // that moves every link away from its left edge, so measure again.
    const remark = () => markLink(links.find((link) => link.hasAttribute('data-marked')) || current);
    if ('ResizeObserver' in window) new ResizeObserver(remark).observe(track);
    else addEventListener('resize', remark);
    // Folding the masthead slides the links without resizing the track.
    track.closest('[data-masthead]')?.addEventListener('transitionend', remark);
    document.fonts?.ready.then(() => markLink(current));
    if (current && track.scrollWidth > track.clientWidth) {
      track.scrollLeft = current.offsetLeft - track.clientWidth + current.offsetWidth + 16;
    }
  }

  // Search: drawn over the mast; Esc or the close button puts the mast back.
  const search = document.querySelector('[data-search]');
  const searchOpen = document.querySelector('[data-search-open]');
  if (search && searchOpen) {
    const setOpen = (open) => {
      search.hidden = !open;
      searchOpen.setAttribute('aria-expanded', String(open));
      if (open) search.querySelector('input').focus(); else searchOpen.focus();
    };
    searchOpen.addEventListener('click', (event) => { event.preventDefault(); setOpen(true); });
    search.querySelector('[data-search-close]').addEventListener('click', () => setOpen(false));
    search.addEventListener('keydown', (event) => { if (event.key === 'Escape') setOpen(false); });
  }

  // The slip: one item at a time; it turns by itself only while nobody is
  // reading it and the reader has not asked for less motion.
  const slip = document.querySelector('[data-slip]');
  if (slip) {
    const items = [...slip.querySelectorAll('.slip__items > li')];
    const index = slip.querySelector('[data-slip-index]');
    let shown = 0;
    let paused = false;
    const show = (next) => {
      shown = (next + items.length) % items.length;
      items.forEach((item, i) => {
        item.classList.toggle('is-shown', i === shown);
        item.inert = i !== shown;
      });
      index.textContent = shown + 1;
    };
    show(0);
    slip.querySelector('[data-slip-prev]').addEventListener('click', () => show(shown - 1));
    slip.querySelector('[data-slip-next]').addEventListener('click', () => show(shown + 1));
    if (items.length < 2) slip.querySelector('.slip__nav').hidden = true;
    ['pointerenter', 'focusin'].forEach((type) => slip.addEventListener(type, () => { paused = true; }));
    ['pointerleave', 'focusout'].forEach((type) => slip.addEventListener(type, () => { paused = false; }));
    setInterval(() => { if (!paused && !calm.matches && !document.hidden && items.length > 1) show(shown + 1); }, 7000);
  }

  // Columns that must end where their neighbour ends. The list is as tall as
  // its grid row (CSS gives it no height of its own), so drop the items that
  // run past its bottom instead of letting it push the row down.
  const fitted = [...document.querySelectorAll('[data-fit]')];
  const fitColumns = () => fitted.forEach((list) => {
    const items = [...list.children];
    items.forEach((item) => { item.hidden = false; });
    if (getComputedStyle(list).overflowY !== 'hidden') return;
    const floor = list.clientHeight - parseFloat(getComputedStyle(list).paddingBottom);
    const first = items.findIndex((item, i) => i > 0 && item.offsetTop + item.offsetHeight > floor);
    if (first > 0) items.slice(first).forEach((item) => { item.hidden = true; });
  });
  if (fitted.length) {
    fitColumns();
    addEventListener('resize', fitColumns);
    document.fonts?.ready.then(fitColumns);
  }

  // The screen: pointing at a clip in the reel puts it on the big screen.
  const screen = document.querySelector('[data-screen]');
  if (screen) {
    const stage = screen.querySelector('[data-stage]');
    const image = stage.querySelector('[data-stage-img]');
    const clips = [...screen.querySelectorAll('[data-clip]')];
    const fields = { title: stage.querySelector('[data-stage-title]'), dek: stage.querySelector('[data-stage-dek]'), time: stage.querySelector('[data-stage-time]'), desk: stage.querySelector('[data-stage-desk]') };
    const poster = stage.querySelector('[data-stage-link]');
    const index = stage.querySelector('[data-stage-index]');
    const sun = stage.querySelector('[data-stage-sun]');
    const wide = matchMedia('(min-width: 1101px)');
    // The sun sits over the top edge of the bar on screen, as it sits over the
    // bars in the mark. Below 1101px the reel scrolls, so it stays put.
    const placeSun = () => {
      if (!sun) return;
      const bar = clips.find((clip) => clip.hasAttribute('aria-current'))?.querySelector('[data-bar]');
      // Its centre sits on the picture's lower edge at every width.
      const edge = poster.getBoundingClientRect().bottom - stage.getBoundingClientRect().top;
      sun.style.setProperty('--sun-y', `${edge - sun.offsetHeight / 2}px`);
      if (!wide.matches || !bar) { sun.style.removeProperty('--sun-x'); return; }
      const box = bar.getBoundingClientRect();
      const lean = box.height * 0.966; // tan 44deg: the bar leans like the logo
      // The bars rise into place when the room first shows: measure where they land.
      const rising = new DOMMatrixReadOnly(getComputedStyle(bar.closest('li')).transform).e;
      const topCentre = (box.left + box.right) / 2 + lean / 2 - rising;
      sun.style.setProperty('--sun-x', `${topCentre - sun.offsetParent.getBoundingClientRect().left - sun.offsetWidth / 2}px`);
    };
    const putOnScreen = (clip) => {
      if (clip.hasAttribute('aria-current')) return;
      clips.forEach((other) => (other === clip ? other.setAttribute('aria-current', 'true') : other.removeAttribute('aria-current')));
      image.src = clip.dataset.img;
      Object.entries(fields).forEach(([key, node]) => { node.textContent = clip.dataset[key]; });
      if (index) index.textContent = String(clips.indexOf(clip) + 1).padStart(2, '0');
      poster.setAttribute('aria-label', `شغل الفيديو ${clip.dataset.title}`);
      if (sun) sun.href = clip.href;
      placeSun();
      stage.classList.remove('is-swapping');
      void stage.offsetWidth; // restart the wipe
      stage.classList.add('is-swapping');
    };
    clips.forEach((clip) => {
      const preload = () => { new Image().src = clip.dataset.img; };
      clip.addEventListener('pointerenter', () => { preload(); if (matchMedia('(hover: hover)').matches) putOnScreen(clip); });
      clip.addEventListener('focus', () => putOnScreen(clip));
    });
    if (sun) {
      sun.style.transition = 'none';
      placeSun();
      requestAnimationFrame(() => { sun.style.transition = ''; });
      addEventListener('resize', placeSun);
      document.fonts?.ready.then(placeSun);
    }
    // The room lights up once, when it comes into view.
    if ('IntersectionObserver' in window) {
      const seen = new IntersectionObserver((entries) => {
        if (entries.some((entry) => entry.isIntersecting)) { screen.classList.add('is-in'); seen.disconnect(); }
      }, { threshold: 0.25 });
      seen.observe(screen);
    } else {
      screen.classList.add('is-in');
    }
  }

  // The way back up: the sun appears once the reader is a screen and a half down.
  const toTop = document.querySelector('[data-to-top]');
  if (toTop) {
    let waiting = false;
    const place = () => { waiting = false; toTop.classList.toggle('is-shown', scrollY > innerHeight * 1.5); };
    addEventListener('scroll', () => { if (!waiting) { waiting = true; requestAnimationFrame(place); } }, { passive: true });
    toTop.addEventListener('click', (event) => {
      event.preventDefault();
      const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
      scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' });
      document.getElementById('main')?.focus({ preventScroll: true });
    });
  }

  // Moving between pages: the identity's loader, the five bars rising in turn
  // and then the sun. Tied to the real move, not a timer: leaving, it shows
  // only once the next page takes longer than 300ms; arriving, the new page
  // opens under the finished mark and lets it go as soon as it is ready.
  // Listens on window in the bubble phase, so the player, the photo viewer and
  // the menu, which keep their clicks, have already said so (defaultPrevented).
  const root = document.documentElement;
  const calmMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let leftAt = 0;
  let leaveTimer;
  const stopLeaving = () => { clearTimeout(leaveTimer); leftAt = 0; root.classList.remove('is-leaving'); };
  const leave = () => {
    if (calmMotion.matches) return;
    root.classList.add('is-leaving');
    leftAt = performance.now();
    clearTimeout(leaveTimer);
    // A move the reader stopped (Esc, the stop button) fires nothing; let go.
    leaveTimer = setTimeout(stopLeaving, 12000);
  };
  const leavesPage = (link) => {
    if (link.target && link.target !== '_self') return false;
    if (link.hasAttribute('download')) return false;
    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin || !/^https?:$/.test(url.protocol)) return false;
    if (url.pathname === location.pathname && url.search === location.search) return false;
    return !/^\/(storage|media|share)\//.test(url.pathname) && !/\.(jpe?g|png|webp|gif|svg|mp4|mp3|pdf|zip|xml)$/i.test(url.pathname);
  };
  addEventListener('click', (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest?.('a[href]');
    if (link && leavesPage(link)) leave();
  });
  addEventListener('submit', (event) => {
    const form = event.target;
    if (!event.defaultPrevented && (form.getAttribute('method') || 'get').toLowerCase() === 'get' && !form.target) leave();
  });
  // The next page opens under the finished mark only if this one showed it.
  addEventListener('pagehide', () => {
    if (leftAt && performance.now() - leftAt >= 300) {
      try { sessionStorage.setItem('snd:nav', '1'); } catch { /* storage off */ }
    }
  });
  // A page restored from the back/forward cache comes back mid-move.
  addEventListener('pageshow', (event) => {
    if (event.persisted) { stopLeaving(); root.classList.remove('is-arriving', 'is-arrived'); }
  });
  if (root.classList.contains('is-arriving')) {
    const fontsReady = document.fonts ? Promise.race([document.fonts.ready, new Promise((done) => setTimeout(done, 600))]) : Promise.resolve();
    fontsReady.then(() => requestAnimationFrame(() => {
      root.classList.replace('is-arriving', 'is-arrived');
      setTimeout(() => root.classList.remove('is-arrived'), 400);
    }));
  }
})();

// ══ Feature round 1: night, alerts, the floating slip, listen, the live chain ══
(() => {
  const root = document.documentElement;

  // Night: the choice is the reader's and outlives the visit; the head script
  // applies it before the first paint.
  document.querySelectorAll('[data-night]').forEach((button) => {
    const sync = () => button.setAttribute('aria-pressed', String(root.dataset.theme === 'night'));
    sync();
    button.addEventListener('click', () => {
      root.classList.add('is-switching');
      if (root.dataset.theme === 'night') delete root.dataset.theme; else root.dataset.theme = 'night';
      setTimeout(() => root.classList.remove('is-switching'), 500);
      try { localStorage.setItem('snd:theme', root.dataset.theme || 'day'); } catch { /* storage off */ }
      sync();
    });
  });

  // Alerts: one dialog, opened from the bell, a live page or a file.
  const alerts = document.querySelector('[data-alerts]');
  document.querySelectorAll('[data-alerts-open]').forEach((button) => button.addEventListener('click', () => alerts?.showModal()));
  alerts?.addEventListener('click', (event) => { if (event.target === alerts) alerts.close(); });

  // The floating slip: breaking news follows a reader who has scrolled past
  // the slip (or past a screen, on pages without one), until they dismiss it.
  const float = document.querySelector('[data-float-slip]');
  if (float) {
    const key = `snd:float:${float.dataset.floatId}`;
    let dismissed = false;
    try { dismissed = sessionStorage.getItem(key) === '1'; } catch { /* storage off */ }
    const slip = document.querySelector('[data-slip]');
    const toggle = (show) => {
      if (dismissed) return;
      if (show) { float.hidden = false; requestAnimationFrame(() => float.classList.remove('is-away')); }
      else { float.classList.add('is-away'); }
    };
    float.classList.add('is-away');
    if (!dismissed) {
      if (slip && 'IntersectionObserver' in window) {
        new IntersectionObserver(([entry]) => toggle(!entry.isIntersecting && entry.boundingClientRect.top < 0)).observe(slip);
      } else {
        let waiting = false;
        addEventListener('scroll', () => {
          if (waiting) return;
          waiting = true;
          requestAnimationFrame(() => { waiting = false; toggle(scrollY > innerHeight); });
        }, { passive: true });
      }
    }
    float.querySelector('[data-float-close]').addEventListener('click', () => {
      dismissed = true;
      float.hidden = true;
      try { sessionStorage.setItem(key, '1'); } catch { /* storage off */ }
    });
  }

  // Listen: the sun plays, the five bars fill in turn. The prototype runs a
  // clock; the site drives the same bar from the engine's audio element.
  const listen = document.querySelector('[data-listen]');
  if (listen) {
    const play = listen.querySelector('[data-listen-play]');
    const speedButton = listen.querySelector('[data-listen-speed]');
    const bars = [...listen.querySelectorAll('.listen__bars i')];
    const timeLabel = listen.querySelector('[data-listen-time]');
    const total = Number(listen.dataset.seconds) || 120;
    const speeds = [1, 1.25, 1.5, 0.75];
    let speed = 0, done = 0, timer = null, last = 0;
    const paint = () => {
      const share = done / total;
      bars.forEach((bar, i) => bar.style.setProperty('--fill', Math.min(1, Math.max(0, share * 5 - i)).toFixed(3)));
      const left = Math.max(0, Math.round(total - done));
      timeLabel.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`;
    };
    const tick = (now) => {
      done = Math.min(total, done + ((now - last) / 1000) * speeds[speed]);
      last = now;
      paint();
      if (done >= total) { stop(); done = 0; return; }
      timer = requestAnimationFrame(tick);
    };
    const stop = () => { cancelAnimationFrame(timer); timer = null; listen.classList.remove('is-playing'); play.setAttribute('aria-pressed', 'false'); play.setAttribute('aria-label', 'استمع للخبر'); };
    play.addEventListener('click', () => {
      if (timer) { stop(); return; }
      listen.classList.add('is-playing');
      play.setAttribute('aria-pressed', 'true');
      play.setAttribute('aria-label', 'إيقاف الاستماع');
      last = performance.now();
      timer = requestAnimationFrame(tick);
    });
    speedButton.addEventListener('click', () => { speed = (speed + 1) % speeds.length; speedButton.textContent = `${speeds[speed]}x`; });
    // Playing and scrolled past its place: dock it at the foot of the screen.
    const anchor = document.createElement('div');
    listen.before(anchor);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([entry]) => {
        const away = !entry.isIntersecting && entry.boundingClientRect.top < 0;
        listen.classList.toggle('is-docked', away && listen.classList.contains('is-playing'));
        anchor.style.height = listen.classList.contains('is-docked') ? `${listen.offsetHeight}px` : '';
      }).observe(anchor);
    }
  }

  // The live chain: filters by kind, and new updates wait behind a button so
  // the text never jumps under the reader's eyes.
  const chain = document.querySelector('[data-live-chain]');
  if (chain) {
    const filters = document.querySelectorAll('[data-live-filter]');
    filters.forEach((button) => button.addEventListener('click', () => {
      filters.forEach((other) => other.setAttribute('aria-pressed', String(other === button)));
      const kind = button.dataset.liveFilter;
      chain.querySelectorAll('.chain__item').forEach((item) => { item.hidden = kind !== 'all' && item.dataset.kind !== kind; });
    }));
    const fresh = document.querySelector('[data-live-new]');
    const label = document.querySelector('[data-live-new-label]');
    let waiting = 0;
    // The prototype pretends the desk publishes every 40 seconds.
    setInterval(() => {
      waiting += 1;
      label.textContent = waiting === 1 ? 'تحديث جديد' : (waiting === 2 ? 'تحديثان جديدان' : `${waiting} تحديثات جديدة`);
      fresh.hidden = false;
    }, 40000);
    fresh.addEventListener('click', () => {
      waiting = 0;
      fresh.hidden = true;
      chain.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
    });
  }
})();
