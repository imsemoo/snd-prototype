// Search: a disclosure under the masthead; Escape closes it and returns focus to its button.
const searchButton = document.querySelector('.masthead__search');
const searchForm = document.getElementById('site-search');
if (searchButton && searchForm) {
  const setOpen = (open) => {
    searchForm.hidden = !open;
    searchButton.setAttribute('aria-expanded', String(open));
    if (open) searchForm.querySelector('input').focus();
  };
  searchButton.addEventListener('click', () => setOpen(searchForm.hidden));
  searchForm.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') { setOpen(false); searchButton.focus(); }
  });
}

// Watch reel: the frame under the pointer or the keyboard opens; the last one opened stays open.
const reel = document.querySelector('.watch__reel');
if (reel) {
  const clips = [...reel.querySelectorAll('.clip')];
  const open = (clip) => clips.forEach((item) => item.classList.toggle('is-open', item === clip));
  clips.forEach((clip) => {
    clip.addEventListener('pointerenter', () => open(clip));
    clip.addEventListener('focus', () => open(clip));
  });
}

// Cover: four covers of the day. The picture changes bar by bar, the sun's ring counts down to the next one.
const cover = document.querySelector('[data-cover]');
if (cover) {
  const art = cover.querySelector('[data-art]');
  const texts = [...cover.querySelectorAll('.cover__slide')];
  const buttons = [...cover.querySelectorAll('[data-go]')];
  const sunTime = cover.querySelector('[data-sun-time]');
  const sunCount = cover.querySelector('[data-sun-count]');
  // ?still holds the first cover, for screenshots and reviews.
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches || new URLSearchParams(location.search).has('still');
  const pace = 7000;
  let current = 0;
  let timer = 0;
  cover.style.setProperty('--cover-time', `${pace}ms`);

  const pad = (n) => String(n).padStart(2, '0');

  function show(next) {
    if (next === current) return;
    art.querySelectorAll('img').forEach((img) => {
      const slide = Number(img.dataset.slide);
      if (slide === next) {
        img.classList.remove('is-leaving', 'is-parked');
        img.classList.add('is-shown');
      } else if (slide === current) {
        img.classList.replace('is-shown', 'is-leaving');
        // Once it has left, park it below again without animating, ready for its next turn.
        setTimeout(() => {
          if (img.classList.contains('is-shown')) return;
          img.classList.add('is-parked');
          img.classList.remove('is-leaving');
          requestAnimationFrame(() => requestAnimationFrame(() => img.classList.remove('is-parked')));
        }, 1500);
      }
    });
    texts.forEach((text, i) => {
      text.classList.toggle('is-shown', i === next);
      text.inert = i !== next;
    });
    buttons.forEach((button, i) => {
      if (i === next) button.setAttribute('aria-current', 'true');
      else button.removeAttribute('aria-current');
    });
    sunTime.textContent = texts[next].querySelector('time').textContent;
    sunCount.textContent = `${pad(next + 1)} / ${pad(texts.length)}`;
    current = next;
  }

  function play() {
    if (still) return;
    stop();
    // Restart the ring from empty.
    cover.classList.remove('is-playing');
    void cover.offsetWidth;
    cover.classList.add('is-playing');
    timer = setTimeout(() => { show((current + 1) % texts.length); play(); }, pace);
  }

  function stop() {
    clearTimeout(timer);
    cover.classList.remove('is-playing');
  }

  buttons.forEach((button, i) => button.addEventListener('click', () => { show(i); play(); }));
  cover.addEventListener('pointerenter', stop);
  cover.addEventListener('pointerleave', play);
  cover.addEventListener('focusin', stop);
  cover.addEventListener('focusout', play);
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : play()));

  // Depth: the bars open and close a few pixels as the pointer crosses the picture.
  if (!still && matchMedia('(hover: hover)').matches) {
    art.addEventListener('pointermove', (event) => {
      const box = art.getBoundingClientRect();
      art.style.setProperty('--mx', ((event.clientX - box.left) / box.width - .5).toFixed(3));
      art.style.setProperty('--my', ((event.clientY - box.top) / box.height - .5).toFixed(3));
    });
    art.addEventListener('pointerleave', () => { art.style.setProperty('--mx', 0); art.style.setProperty('--my', 0); });
  }

  play();
}
