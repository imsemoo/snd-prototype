"""Builds the static SND theme pages from snd.ps's own stories (stories.json,
article.json). Run: py -3 build.py — writes index.html, article.html,
category.html, search.html, about.html next to this file."""
import json, html, re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
S = json.loads((ROOT / 'stories.json').read_text(encoding='utf8'))
ART = json.loads((ROOT / 'article.json').read_text(encoding='utf8'))

# House rule: Arabic on the page carries no tashkeel and no punctuation, the
# agency's own headlines included. Digits keep their decimal point and %.
TASHKEEL = re.compile('[ً-ْٰ]')
PUNCT = re.compile(r'[.](?!\d)|[،؛؟?!:;,"«»“”‘’\'()\[\]…–—·•]|\s-\s|^-\s')


def plain(text):
    text = PUNCT.sub(' ', TASHKEEL.sub('', html.unescape(text)))  # the feed carries &quot; as text
    text = re.sub(r'\s{2,}', ' ', text).strip()
    # keep a number on the same line as the short prefix in front of it
    return re.sub(r'(\u0644\u0640) (?=\d)', '\\1\u00a0', text)


for item in S:
    item['title'], item['dek'] = plain(item['title']), plain(item['dek'])
ART['paras'] = [plain(p) for p in ART['paras']]
ART['place'] = plain(ART['place'])
# The agency's own clips, from its YouTube channel's feed (youtube.com/@snadps).
# Hashtags and the anti-filter spelling «الاحـ تلال» are the channel's, not the page's.
from datetime import timedelta, timezone
VIDEOS = json.loads((ROOT / 'videos.json').read_text(encoding='utf8'))
for v in VIDEOS:
    t = re.sub(r'#\S+', ' ', v['title']).replace('الاحـ تلال', 'الاحتلال')
    v['title'] = plain(re.sub(r'\|.*$', '', t))
    v['at'] = datetime.fromisoformat(v['at']).astimezone(timezone(timedelta(hours=2))).isoformat(timespec='minutes')
    v['place'] = next((w for w in ('غزة', 'الضفة', 'القدس', 'سلفيت') if w in v['title']), 'فلسطين')
GLYPHS = json.loads((ROOT / 'glyphs.json').read_text(encoding='utf8'))
VER = '27'

MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
DESKS = [('الرئيسية', 'index.html'), ('فلسطيني', 'category.html'), ('إسرائيلي', 'category.html'), ('تقارير خاصة', 'category.html'),
         ('عالمي', 'category.html'), ('اقتصاد', 'category.html'), ('رياضة', 'category.html'), ('منوعات', 'category.html')]
SOCIAL = [('تيليجرام', 'https://t.me/sndnewsa', 'telegram'), ('واتساب', 'https://chat.whatsapp.com/H2BHpismyHD0HsbTCf0JDI', 'whatsapp'),
          ('فيسبوك', 'https://www.facebook.com/profile.php?id=61558526198818', 'facebook'), ('إكس', 'https://x.com/Snd_pal', 'x-twitter'),
          ('إنستغرام', 'https://instagram.com/sndnewsa', 'instagram'), ('يوتيوب', 'https://www.youtube.com/@snadps', 'youtube')]
e = html.escape


def when(s):
    d = datetime.fromisoformat(s['at'])
    return d.strftime('%H:%M') if d.day == 9 else f"{d.day} {MONTHS[d.month - 1]}"


def iso(s):
    return s['at']
NOW = datetime.fromisoformat('2026-12-09T14:50:00+02:00')


def ago(s):
    """«منذ ساعتين» for today, the date for older: what a reader asks of a story first."""
    d = datetime.fromisoformat(s['at'])
    mins = int((NOW - d).total_seconds() // 60)
    if d.date() != NOW.date() or mins < 0:
        return f"{d.day} {MONTHS[d.month - 1]}"
    if mins < 60:
        return 'منذ دقيقة' if mins <= 1 else ('منذ دقيقتين' if mins == 2 else f'منذ {mins} دقائق' if mins <= 10 else f'منذ {mins} دقيقة')
    h = mins // 60
    return 'منذ ساعة' if h == 1 else ('منذ ساعتين' if h == 2 else f'منذ {h} ساعات' if h <= 10 else f'منذ {h} ساعة')


def full_date(s):
    d = datetime.fromisoformat(s['at'])
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def ico(name, cls='ico'):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


def meta(s, mode='time'):
    """The line under a story. byline: the agency, by the sun. time: when, relative today."""
    t = f'<time datetime="{iso(s)}">{ico("clock", "ico ico--meta")}{ago(s)}</time>'
    if mode == 'byline':
        return f'<p class="meta"><span class="byline">وكالة سند</span>{t}</p>'
    return f'<p class="meta">{t}</p>'


used = set()


def take(n, desk=None, photo=True, skip_used=True):
    out = []
    for s in S:
        if skip_used and s['id'] in used:
            continue
        if desk and s['desk'] != desk:
            continue
        if photo and not s.get('photo'):
            continue
        out.append(s)
        used.add(s['id'])
        if len(out) == n:
            break
    return out


def glyph(name, size=15):
    w, d = GLYPHS[name]
    return f'<svg viewBox="0 0 {w} 512" width="{size}" height="{size}" aria-hidden="true"><path d="{d}"/></svg>'


def pic(s, size='800', cls='', eager=False, play=False, label=''):
    if not s.get('photo'):
        return ''
    src = f"img/news/{s['photo']}-{size}.jpg"
    srcset = f"img/news/{s['photo']}-400.jpg 400w, img/news/{s['photo']}-800.jpg 800w"
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    lab = f'<span class="label">{e(label)}</span>' if label else ''
    pl = f'<span class="play{" play--s" if size == "400" else ""}" aria-hidden="true"><svg viewBox="0 0 12 14"><path d="M0 0l12 7-12 7z"/></svg></span>' if play else ''
    return (f'<a class="picture {cls}" href="article.html" tabindex="-1" aria-hidden="true">'
            f'<img src="{src}" srcset="{srcset}" sizes="(max-width: 720px) 100vw, 50vw" alt="" width="800" height="450" {load}>{lab}{pl}</a>')


def story(s, weight, h='h3', size='800', dek=False, eager=False, kicker=True, play=False, cls=''):
    parts = [pic(s, size, 'picture--cut' if weight == 'lead' and not play else '', eager, play)] if weight not in ('text',) else []
    if kicker:
        parts.append(f'<a class="kicker" href="category.html">{e(s["desk"])}</a>')
    parts.append(f'<{h} class="story__title"><a href="article.html">{e(s["title"])}</a></{h}>')
    if dek and s['dek']:
        parts.append(f'<p class="story__dek">{e(s["dek"])}</p>')
    parts.append(meta(s, 'byline' if weight in ('lead', 'big') else 'time'))
    return f'<article class="story story--{weight} {cls}">{"".join(parts)}</article>'


TICKS = '<svg viewBox="0 0 26 14" aria-hidden="true"><path d="M2 14 L8 0 H12 L6 14Z M9 14 L15 0 H19 L13 14Z M16 14 L22 0 H26 L20 14Z" fill="currentColor"/></svg>'


def head(title, more='', h='h2', id_=''):
    m = f'<a class="section-head__more" href="category.html">{e(more)}</a>' if more else ''
    i = f' id="{id_}"' if id_ else ''
    return f'<header class="section-head">{TICKS}<{h}{i}>{e(title)}</{h}>{m}</header>'


SPRITE = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></symbol>
<symbol id="i-menu" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h10"/></symbol>
<symbol id="i-close" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></symbol>
<symbol id="i-link" viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></symbol>
<symbol id="i-share" viewBox="0 0 24 24"><path d="M12 15V3M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></symbol>
<symbol id="i-text" viewBox="0 0 24 24"><path d="M4 18 9 6l5 12M5.5 14h7M15 18l3-7 3 7M16 16h4"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></symbol>
<symbol id="i-calendar" viewBox="0 0 24 24"><rect x="4" y="5.5" width="16" height="14.5" rx="1.5"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/></symbol>
<symbol id="i-camera" viewBox="0 0 24 24"><path d="M4 8.5h3.2L9 6h6l1.8 2.5H20V19H4Z"/><circle cx="12" cy="13.2" r="3.3"/></symbol>
<symbol id="i-trend" viewBox="0 0 24 24"><path d="M3.5 17 9.5 11l4 4 7-7.5"/><path d="M15 7.5h5.5V13"/></symbol>
<symbol id="i-bell" viewBox="0 0 24 24"><path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5Z"/><path d="M10 20.5h4"/></symbol>
<symbol id="i-arrow" viewBox="0 0 24 24"><path d="M19 12H5M11 6l-6 6 6 6"/></symbol>
<symbol id="i-hash" viewBox="0 0 24 24"><path d="M10 4 7 20M17 4l-3 16M4.5 9h15M3.5 15h15"/></symbol>
</svg>'''


def frame(title, body, current='', page_class=''):
    PLAYER = PLAYER_DIALOG if 'data-play' in body else ''
    VIEWER = '<link rel="stylesheet" href="vendor/photoswipe-5.4.4/photoswipe.css">' if ('data-gallery' in body or 'data-lead-photo' in body) else ''
    nav = ''.join(f'<li><a href="{u}"{" aria-current=\"page\"" if n == current else ""}>{e(n)}</a></li>' for n, u in DESKS)
    social = ''.join(f'<li><a href="{u}" target="_blank" rel="noopener" aria-label="{e(n)}">{glyph(g)}</a></li>' for n, u, g in SOCIAL)
    panel_nav = '''<li><a href="index.html">الرئيسية</a></li>
<li><a href="category.html">فلسطيني</a><ul><li><a href="category.html">محلي</a></li></ul></li>
<li><a href="category.html">إسرائيلي</a></li><li><a href="category.html">تقارير خاصة</a></li>
<li><a href="category.html">عالمي</a><ul><li><a href="category.html">عربي</a></li><li><a href="category.html">دولي</a></li></ul></li>
<li><a href="category.html">اقتصاد</a></li>
<li><a href="category.html">رياضة</a><ul><li><a href="category.html">رياضة محلي</a></li><li><a href="category.html">رياضة عربي</a></li><li><a href="category.html">رياضة دولي</a></li></ul></li>
<li><a href="category.html">منوعات</a></li>'''
    return f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="theme-color" content="#0C1330">
<link rel="icon" href="img/snd-favicon.svg" type="image/svg+xml">
<link rel="preload" href="fonts/NotoKufiArabic-arabic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/site.css?v={VER}">
<link rel="stylesheet" href="css/signature.css?v={VER}">
{VIEWER}
<script>document.documentElement.classList.add('js')</script>
</head>
<body class="{page_class}">
<a class="skip-link" href="#main">انتقل إلى المحتوى</a>
{SPRITE}
<header class="masthead" data-masthead>
  <div class="container masthead__bar">
    <a class="masthead__brand" href="index.html"><img src="img/snd-mark-on-dark.svg" alt="وكالة سند للأنباء" width="142" height="38"></a>
    <nav class="desks" aria-label="الأقسام"><div class="desks__track" data-desks><ul>{nav}</ul><i class="desks__marker" aria-hidden="true" data-desk-marker></i></div></nav>
    <div class="masthead__tools">
      <time class="masthead__date" datetime="2026-12-09"><b>الأربعاء</b> 9 ديسمبر 2026</time>
      <a class="icon-button" href="search.html" aria-label="البحث" aria-controls="site-search" aria-expanded="false" data-search-open><svg class="ico" aria-hidden="true"><use href="#i-search"/></svg></a>
      <button class="icon-button" type="button" aria-label="القائمة" aria-haspopup="dialog" data-menu-open><svg class="ico" aria-hidden="true"><use href="#i-menu"/></svg></button>
    </div>
    <form class="masthead__search" id="site-search" action="search.html" role="search" hidden data-search>
      <label for="site-q">ابحث في سند</label>
      <input id="site-q" type="search" name="q" placeholder="كلمة أو اسم أو مكان" autocomplete="off">
      <button type="submit">بحث</button>
      <button class="icon-button" type="button" aria-label="إغلاق البحث" data-search-close><svg class="ico" aria-hidden="true"><use href="#i-close"/></svg></button>
    </form>
  </div>
</header>
<dialog class="menu-panel" aria-label="القائمة" data-menu>
  <div class="menu-panel__head">
    <img src="img/snd-mark-on-dark.svg" alt="" width="150" height="34">
    <button class="icon-button" type="button" aria-label="إغلاق" data-menu-close><svg class="ico" aria-hidden="true"><use href="#i-close"/></svg></button>
  </div>
  <form class="search-form" action="search.html" role="search"><label class="visually-hidden" for="menu-q">ابحث في أخبار سند</label><input id="menu-q" type="search" name="q" placeholder="ابحث في الأخبار"><button type="submit" aria-label="البحث"><svg class="ico" aria-hidden="true"><use href="#i-search"/></svg></button></form>
  <nav aria-label="الأقسام"><ul>{panel_nav}</ul></nav>
  <ul class="social-links menu-panel__social">{social}</ul>
</dialog>
<main id="main" tabindex="-1">
{body}
</main>
{PLAYER}
<a class="to-top" href="#main" aria-label="العودة إلى الأعلى" data-to-top><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 14l6-6 6 6"/></svg></a>
<footer class="site-footer">
  <div class="container">
    <div class="site-footer__top">
      <div class="site-footer__brand">
        <img src="img/snd-mark-on-dark.svg" alt="وكالة سند للأنباء" width="200" height="44">
        <p>وكالة سند للأنباء مؤسسة إعلامية فلسطينية تغطي غزة والضفة والقدس والداخل والشتات</p>
        <ul class="social-links">{''.join(f'<li><a href="{u}" target="_blank" rel="noopener" aria-label="{e(n)}">{glyph(g, 17)}</a></li>' for n, u, g in SOCIAL)}</ul>
      </div>
      <nav aria-labelledby="f-desks"><h2 id="f-desks">الأقسام</h2><ul>{''.join(f'<li><a href="category.html">{n}</a></li>' for n in ['فلسطيني', 'إسرائيلي', 'تقارير خاصة', 'عالمي', 'اقتصاد'])}</ul></nav>
      <nav aria-labelledby="f-more"><h2 id="f-more">المزيد</h2><ul>{''.join(f'<li><a href="category.html">{n}</a></li>' for n in ['رياضة', 'منوعات', 'محلي', 'عربي', 'دولي'])}</ul></nav>
      <nav aria-labelledby="f-agency"><h2 id="f-agency">وكالة سند</h2><ul><li><a href="category.html">آخر الأخبار</a></li><li><a href="about.html">من نحن</a></li><li><a href="about.html">اتصل بنا</a></li><li><a href="search.html">البحث</a></li></ul></nav>
    </div>
    <div class="site-footer__bottom"><span>جميع الحقوق محفوظة © 2026 وكالة سند للأنباء</span><span>المقر الرئيسي المملكة المتحدة لندن</span></div>
  </div>
</footer>
<script src="js/site.js?v={VER}" defer></script>
<script type="module" src="js/media.js?v={VER}"></script>
</body>
</html>
'''


# The video player: one dialog for the whole page, filled with Vidstack on the
# first press (js/media.js). Its words are Vidstack's, in Arabic.
PLAYER_WORDS = {'Play': 'تشغيل', 'Pause': 'إيقاف مؤقت', 'Mute': 'كتم الصوت', 'Unmute': 'إلغاء كتم الصوت', 'Volume': 'مستوى الصوت',
                'Enter Fullscreen': 'ملء الشاشة', 'Exit Fullscreen': 'الخروج من ملء الشاشة', 'Fullscreen': 'ملء الشاشة',
                'Enter PiP': 'صورة داخل صورة', 'Exit PiP': 'إغلاق صورة داخل صورة', 'Settings': 'الإعدادات', 'Speed': 'السرعة',
                'Quality': 'الجودة', 'Auto': 'تلقائي', 'Normal': 'عادي', 'Captions': 'الترجمة', 'Off': 'إيقاف', 'Seek Forward': 'تقديم',
                'Seek Backward': 'ترجيع', 'Playback': 'التشغيل', 'Audio': 'الصوت', 'Loop': 'تكرار', 'LIVE': 'مباشر', 'Default': 'افتراضي'}
PLAYER_DIALOG = f'''<dialog class="player" aria-labelledby="player-title" data-player data-vidstack="vendor/vidstack-1.15.6/vidstack.js" data-css="vendor/vidstack-1.15.6/styles/default/theme.css,vendor/vidstack-1.15.6/styles/default/layouts/video.css" data-error="تعذر تشغيل الفيديو" data-words="{e(json.dumps(PLAYER_WORDS, ensure_ascii=False))}">
  <div class="player__head">
    <span class="tag" data-player-tag></span>
    <h2 id="player-title" data-player-title></h2>
    <form method="dialog"><button class="icon-button player__close" type="submit" aria-label="إغلاق"><svg class="ico" aria-hidden="true"><use href="#i-close"/></svg></button></form>
  </div>
  <div class="player__stage" data-player-stage></div>
  <p class="player__foot"><a href="#" target="_blank" rel="noopener" data-player-link>{glyph('youtube', 16)}شاهد على قناة سند</a></p>
</dialog>'''

CHEVRON = {'prev': '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 3l5 5-5 5"/></svg>', 'next': '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 5 8l5 5"/></svg>'}


def slip(items):
    """The breaking slip: each item is (kind, story); kind is عاجل or تحديث."""
    lis = ''.join(
        f'<li{" class=\"is-shown\"" if i == 0 else ""}><span class="tag tag--{"breaking" if k == "عاجل" else "update"}">{k}</span>'
        f'<a href="article.html">{e(s["title"])}</a><time datetime="{iso(s)}">{"<i class=\"sun\" aria-hidden=\"true\"></i>" if k == "عاجل" else ""}{when(s)}</time></li>'
        for i, (k, s) in enumerate(items))
    return f'''<section class="slip" aria-label="عاجل وتحديثات" data-slip>
  <div class="container slip__row">
    <ol class="slip__items" aria-live="polite">{lis}</ol>
    <div class="slip__nav"><button type="button" aria-label="السابق" data-slip-prev>{CHEVRON['prev']}</button><span class="slip__count"><b data-slip-index>1</b> / {len(items)}</span><button type="button" aria-label="التالي" data-slip-next>{CHEVRON['next']}</button></div>
  </div>
</section>'''


def stories_word(n):
    """Arabic number agreement for «خبر»."""
    if n == 1: return 'خبر واحد'
    if n == 2: return 'خبران'
    return f'{n} أخبار' if n <= 10 else f'{n} خبرا'


# «قضايا الساعة»: the topics the desk keeps writing about, each with how many
# stories carry it. Counted from the stories themselves, never typed in.
TOPICS = [('غزة', ['غزة']), ('الضفة', ['الضفة']), ('القدس', ['القدس', 'الأقصى']), ('المنخفض الجوي', ['المنخفض']),
          ('الاستيطان', ['الاستيطان', 'المستوطن']), ('الكنيست', ['الكنيست']), ('الخليل', ['الخليل']), ('الأسرى', ['الأسرى'])]


def topics():
    items = ''.join(
        f'<li><a href="category.html"><span class="topics__name">{e(name)}</span><span class="topics__count">{stories_word(sum(1 for s in S if any(w in s["title"] + " " + s["dek"] for w in words)))}</span></a></li>'
        for name, words in TOPICS)
    return (f'<nav class="container topics" aria-labelledby="topics-title"><h2 class="topics__label" id="topics-title">{ico("trend")}قضايا الساعة</h2>'
            f'<ul class="topics__list">{items}</ul></nav>')


# ── Home ──
def home():
    used.clear()
    lead = take(1)[0]
    around = take(2, 'إسرائيلي', photo=False)
    thread = [x for x in S if x['id'] not in used][:7]
    used.update(x['id'] for x in thread)
    picks = take(4)
    watch = take(5)
    pal = take(5, 'فلسطيني')
    reports = take(4, 'تقارير خاصة')
    isr = take(1, 'إسرائيلي') + take(3, 'إسرائيلي', photo=False)
    eco_pool = take(1, 'اقتصاد') + take(3, None, photo=False)
    arab = take(1, 'عربي') + take(2, 'عربي', photo=False)
    intl = take(1, 'دولي') + take(2, 'دولي', photo=False)
    local = take(1, 'محلي') + take(2, 'محلي', photo=False)
    ranks = take(5)
    lens = take(5)

    def column(title, items, h='h2'):
        first, rest = items[0], items[1:]
        return (f'<section aria-label="{e(title)}">{head(title, "المزيد", h)}{story(first, "mid", "h3", kicker=False)}<div class="stack">'
                + ''.join(story(s, 'text', 'h3', kicker=False) for s in rest) + '</div></section>')

    def half(title, items):
        first, rest = items[0], items[1:]
        row = (f'<article class="story story--row story--row-l">{pic(first)}<div class="story">'
               f'<h3 class="story__title"><a href="article.html">{e(first["title"])}</a></h3>'
               f'<p class="story__dek">{e(first["dek"])}</p>{meta(first, "byline")}</div></article>')
        return (f'<section aria-label="{e(title)}">{head(title, "المزيد")}{row}<div class="stack">'
                + ''.join(story(s, 'text', 'h3', kicker=False) for s in rest) + '</div></section>')

    def fig(match, num, unit, label):
        s = next(x for x in S if match in x['title'] + x['dek'])
        return (f'<li><a href="article.html"><b class="figures__num">{num}</b><span class="figures__unit">{unit}</span>'
                f'<span class="figures__label">{e(label)}</span><time datetime="{iso(s)}">{when(s)}</time></a></li>')
    figures = ''.join([
        fig('424 على', '424', 'يوما', 'من خرق الاحتلال وقف إطلاق النار في غزة'),
        fig('950 ألف', '950', 'ألف', 'فلسطيني في غزة يعيشون في مناطق مهددة بالسيول'),
        fig('103 آلاف', '103', 'آلاف', 'خيمة غرقت أو تلفت بفعل المنخفض الجوي'),
        fig('404 مستوطنين', '404', 'مستوطنين', 'اقتحموا باحات المسجد الأقصى'),
    ])
    body = f'''{slip([('عاجل', S[0]), ('تحديث', S[3]), ('تحديث', S[5])])}
<div class="home">
  <h1 class="visually-hidden">وكالة سند للأنباء</h1>
  <section class="container stage" aria-labelledby="lead-title">
    <a class="stage__photo" href="article.html" tabindex="-1" aria-hidden="true"><img src="img/news/{lead['photo']}-800.jpg" srcset="img/news/{lead['photo']}-400.jpg 400w, img/news/{lead['photo']}-800.jpg 800w" sizes="(max-width: 1100px) 100vw, 75vw" alt="" width="800" height="450" fetchpriority="high"></a>
    <div class="stage__slab">
      <div class="stage__words">
        <a class="tag" href="category.html">{e(lead['desk'])}</a>
        <h2 class="stage__title" id="lead-title"><a href="article.html">{e(lead['title'])}</a></h2>
        <p class="stage__dek">{e(lead['dek'])}</p>
        <p class="stage__meta"><span class="byline">وكالة سند</span><time datetime="{iso(lead)}">{ico('calendar', 'ico ico--meta')}{full_date(lead)}</time><time datetime="{iso(lead)}">{ico('clock', 'ico ico--meta')}{ago(lead)}</time></p>
      </div>
      <aside class="stage__around" aria-labelledby="around-title">
        <h3 id="around-title">حول الخبر</h3>
        <ul>{''.join(f'<li><a href="article.html">{e(x["title"])}</a></li>' for x in around)}</ul>
      </aside>
    </div>
    <aside class="thread" aria-labelledby="thread-title">
      <header class="thread__head"><i class="sun" aria-hidden="true"></i><h2 id="thread-title">الآن</h2><span>آخر التحديثات</span></header>
      <ol class="thread__list" data-fit>{''.join(f'<li><time datetime="{iso(x)}">{when(x)}</time><a href="article.html">{e(x["title"])}</a></li>' for x in thread)}</ol>
      <a class="thread__all" href="category.html">كل الأخبار</a>
    </aside>
  </section>

  {topics()}

  <section class="container" aria-label="مختارات">
    <div class="picks">{''.join(story(x, 'mid', 'h2', size='400', kicker=True) for x in picks)}</div>
  </section>

  <section class="container figures" aria-labelledby="b-fig">
    {head('أرقام من التغطية', '', 'h2', 'b-fig')}
    <ol class="figures__list">{figures}</ol>
  </section>

  <section class="container band ranks" aria-labelledby="b-rank">
    {head('الأكثر قراءة', '', 'h2', 'b-rank')}
    <ol class="ranks__list">{''.join(f'<li><a class="ranks__pic" href="article.html" tabindex="-1" aria-hidden="true"><img src="img/news/{x['photo']}-400.jpg" alt="" width="400" height="225" loading="lazy"></a><span class="ranks__num" aria-hidden="true">{i + 1:02d}</span><a class="kicker" href="category.html">{e(x['desk'])}</a><h3 class="story__title"><a href="article.html">{e(x['title'])}</a></h3>{meta(x)}</li>' for i, x in enumerate(ranks))}</ol>
  </section>

  <section class="container band" aria-labelledby="b-pal">
    {head('فلسطيني', 'المزيد من فلسطيني', 'h2', 'b-pal')}
    <div class="desk">
      <div class="desk__lead">{story(pal[0], 'big', 'h3', dek=True, kicker=False)}</div>
      <div class="desk__grid">{''.join(story(s, 'small', 'h3', size='400', kicker=False) for s in pal[1:5])}</div>
    </div>
  </section>

  <section class="band band--reports" aria-labelledby="b-rep">
    <div class="container">
      {head('تقارير خاصة', 'كل التقارير', 'h2', 'b-rep')}
      <div class="reports">{''.join(story(s, 'mid', 'h3', size='400', dek=True, kicker=False) for s in reports)}</div>
    </div>
  </section>

  <div class="container band pair">
    {half('إسرائيلي', isr)}
    {half('اقتصاد', eco_pool)}
  </div>

  <section class="screen" aria-labelledby="b-watch" data-screen>
    <div class="container">
      {head('فيديو', 'قناة سند على يوتيوب', 'h2', 'b-watch').replace('href="category.html"', 'href="https://www.youtube.com/@snadps" target="_blank" rel="noopener"')}
      <div class="screen__stage" data-stage>
        <div class="screen__view">
          <a class="screen__poster" href="https://www.youtube.com/watch?v={VIDEOS[0]['id']}" aria-label="شغل الفيديو {e(VIDEOS[0]['title'])}" data-stage-link data-play-current><img src="img/video/{VIDEOS[0]['id']}-800.jpg" alt="" width="800" height="450" loading="lazy" data-stage-img></a>
          <div class="screen__caption">
            <span class="tag" data-stage-desk>{e(VIDEOS[0]['place'])}</span>
            <h3><a href="https://www.youtube.com/watch?v={VIDEOS[0]['id']}" data-stage-title data-play-current>{e(VIDEOS[0]['title'])}</a></h3>
            <p data-stage-dek hidden></p>
            <p class="screen__meta"><time data-stage-time>{ago(VIDEOS[0])}</time><span><b data-stage-index>01</b> من {len(VIDEOS):02d}</span></p>
          </div>
        </div>
        <a class="screen__sun" href="https://www.youtube.com/watch?v={VIDEOS[0]['id']}" tabindex="-1" aria-hidden="true" data-stage-sun data-play-current><svg viewBox="0 0 12 14"><path d="M0 0l12 7-12 7z"/></svg></a>
      </div>
      <ol class="screen__reel" aria-label="قائمة الفيديو">
{''.join(f'''        <li><a href="https://www.youtube.com/watch?v={x['id']}"{' aria-current="true"' if i == 0 else ''} data-clip data-play="youtube/{x['id']}" data-poster="img/video/{x['id']}-800.jpg" data-img="img/video/{x['id']}-800.jpg" data-desk="{e(x['place'])}" data-title="{e(x['title'])}" data-dek="" data-time="{ago(x)}"><span class="screen__bar" data-bar><img src="img/video/{x['id']}-400.jpg" alt="" width="400" height="225" loading="lazy"></span><i class="screen__tick" aria-hidden="true"></i><span class="screen__clip"><b>{i + 1:02d}</b>{e(x['title'])}</span></a></li>
''' for i, x in enumerate(VIDEOS))}      </ol>
    </div>
  </section>

  <section class="container band lens" aria-labelledby="b-lens">
    <header class="section-head">{TICKS}<h2 id="b-lens">عدسة سند</h2>{ico('camera', 'ico section-head__ico')}<a class="section-head__more" href="category.html">كل الصور</a></header>
    <ul class="lens__grid" data-gallery>{''.join(f'<li><a href="article.html" data-photo="img/news/{x['photo']}-800.jpg" data-photo-desk="{e(x['desk'])}" data-photo-title="{e(x['title'])}"><img src="img/news/{x['photo']}-800.jpg" srcset="img/news/{x['photo']}-400.jpg 400w, img/news/{x['photo']}-800.jpg 800w" sizes="(max-width: 720px) 100vw, {'50vw' if i == 0 else '25vw'}" alt="" width="800" height="450" loading="lazy"><span class="lens__caption"><span class="lens__desk">{e(x['desk'])}</span><span class="lens__title">{e(x['title'])}</span></span></a></li>' for i, x in enumerate(lens))}</ul>
  </section>

  <div class="container band trio">
    {column('عربي', arab)}
    {column('دولي', intl)}
    {column('محلي', local)}
  </div>

  <section class="follow" aria-labelledby="b-follow">
    <div class="container follow__inner">
      <div class="follow__words">
        <p class="follow__kicker">{ico('bell')}عاجل الأخبار أولا بأول</p>
        <h2 id="b-follow">تابع سند على قنواتها</h2>
        <p>الخبر لحظة وقوعه على تيليجرام وواتساب ومنصات سند</p>
      </div>
      <ul class="follow__list">{''.join(f'<li><a href="{u}" target="_blank" rel="noopener">{glyph(g, 22)}<span>{e(n)}</span>{ico("arrow", "ico follow__go")}</a></li>' for n, u, g in SOCIAL)}</ul>
    </div>
  </section>
</div>'''
    return frame('وكالة سند للأنباء | أخبار فلسطين', body, 'الرئيسية', 'is-home')


# ── Article ──
def article():
    s = next(x for x in S if x['id'] == ART['id'])
    others = [x for x in S if x['id'] != s['id'] and x.get('photo')]
    paras = ART['paras']
    body_html = f'<p><span class="dateline">{e(ART["place"])} وكالة سند للأنباء</span> {e(paras[0])}</p>'
    for i, p in enumerate(paras[1:], 1):
        body_html += f'<p>{e(p)}</p>'
        if i == 2:
            body_html += '<aside class="read-also"><span class="read-also__label">اقرأ أيضا</span><a href="article.html">نقيب المقاولين نتوقع أن نشهد عطاءات أولية لإعمار غزة خلال 4 لـ6 شهور</a></aside>'
        if i == 5:  # the quote sits after the paragraph it is taken from
            q = re.search(r'أن (قرابة.*?البحر)', paras[5])
            if q:
                body_html += f'<blockquote class="pull-quote"><p>{e(plain(q.group(1)))}</p><cite>أحمد الدريملي مدير العلاقات العامة والإعلام في بلدية غزة</cite></blockquote>'
    rank = [x for x in S[:40] if x['id'] != s['id']][:5]
    body = f'''<i class="reading-bar" data-progress aria-hidden="true"></i>
<div class="container article">
  <div class="with-aside">
    <article>
      <header class="article__head">
        <ol class="crumbs"><li><a href="index.html">الرئيسية</a></li><li><a href="category.html">{e(s["desk"])}</a></li></ol>
        <h1>{e(s["title"])}</h1>
        <p class="article__dek">{e(s["dek"])}</p>
        <dl class="sanad">
          <div><dt>المكان</dt><dd>{e(ART["place"])}</dd></div>
          <div><dt>الجهة</dt><dd>وكالة سند للأنباء</dd></div>
          <div><dt>تحدث إلى سند</dt><dd>4 مصادر</dd></div>
          <div><dt>نشر</dt><dd class="num"><time datetime="{iso(s)}">9 ديسمبر 2026 الساعة {when(s)}</time></dd></div>
        </dl>
        <div class="tools" aria-label="أدوات الخبر">
          <button class="tool" type="button" data-text-size><svg class="ico" aria-hidden="true"><use href="#i-text"/></svg>حجم الخط</button>
          <button class="tool" type="button" data-copy-url><svg class="ico" aria-hidden="true"><use href="#i-link"/></svg><span data-label>رابط مختصر</span></button>
          <a class="tool" href="#">{glyph('whatsapp', 15)}واتساب</a>
          <a class="tool" href="#">{glyph('telegram', 15)}تيليجرام</a>
          <button class="tool" type="button" data-share><svg class="ico" aria-hidden="true"><use href="#i-share"/></svg>مشاركة</button>
        </div>
      </header>
      <figure class="article__figure"><a class="picture picture--zoom" href="img/news/{s["photo"]}-800.jpg" data-lead-photo data-photo="img/news/{s["photo"]}-800.jpg" aria-label="تكبير الصورة"><img src="img/news/{s["photo"]}-800.jpg" alt="" width="800" height="450" fetchpriority="high"></a><figcaption>وصف الصورة ومصدرها يكتبه المحرر</figcaption></figure>
      <div class="prose" data-prose>{body_html}</div>
      <nav class="tags" aria-label="الوسوم"><a href="category.html">غزة</a><a href="category.html">البنية التحتية</a><a href="category.html">الصرف الصحي</a><a href="category.html">إعمار غزة</a></nav>
    </article>
    <aside class="aside">
      <section class="aside-block" aria-labelledby="a-rank">{head('الأكثر قراءة', '', 'h2', 'a-rank')}<ol class="ranked">{''.join(f'<li><a href="article.html">{e(x["title"])}</a></li>' for x in rank)}</ol></section>
      <section class="aside-block" aria-labelledby="a-desk">{head('من تقارير خاصة', '', 'h2', 'a-desk')}<div class="stack stack--tight">{''.join(story(x, 'row', 'h3', size='400', kicker=False) for x in [o for o in others if o['desk'] == 'تقارير خاصة'][:3])}</div></section>
    </aside>
  </div>
</div>
<section class="related" aria-labelledby="rel">
  <div class="container">{head('المزيد من تقارير خاصة', 'المزيد', 'h2', 'rel')}<div class="related__grid">{''.join(story(x, 'mid', 'h3', size='400', kicker=False) for x in [o for o in others if o['desk'] == 'تقارير خاصة'][3:7])}</div></div>
</section>'''
    return frame(f'{s["title"]} | وكالة سند للأنباء', body, s['desk'], 'is-article')


# ── Category ──
def category():
    items = [s for s in S if s['desk'] == 'فلسطيني']
    ph = [s for s in items if s.get('photo')]
    lead, side = ph[0], ph[1:3]
    rest = [s for s in items if s not in [lead] + side][:12]
    wire = S[:8]
    feed = ''.join(
        (f'<article class="story story--row">{pic(s, "400")}<h2 class="story__title"><a href="article.html">{e(s["title"])}</a></h2>'
         f'<p class="story__dek">{e(s["dek"])}</p>{meta(s)}</article>')
        if s.get('photo') else story(s, 'text', 'h2', dek=True, kicker=False)
        for s in rest)
    body = f'''<div class="container page">
  <header class="page-head">
    <ol class="crumbs"><li><a href="index.html">الرئيسية</a></li></ol>
    <h1>فلسطيني</h1>
    <p>أخبار الضفة والقدس وغزة والداخل والشتات من مراسلي سند ومصادرها</p>
    <p class="page-head__count"><b>81</b> خبرا</p>
  </header>
  <div class="with-aside">
    <div>
      <div class="list-top">
        {story(lead, 'lead', 'h2', dek=True, eager=True, kicker=False)}
        <div class="list-top__side stack">{''.join(story(s, 'mid', 'h2', size='400', kicker=False) for s in side)}</div>
      </div>
      <div class="feed">{feed}</div>
      <nav class="pagination" aria-label="الصفحات"><ul><li><span class="is-off">الأحدث</span></li><li><span aria-current="page">1</span></li><li><a href="#">2</a></li><li><a href="#">3</a></li><li><span class="is-off" aria-hidden="true">…</span></li><li><a href="#">7</a></li><li><a href="#" rel="next">الأقدم</a></li></ul></nav>
    </div>
    <aside class="aside">
      <form class="search-form" action="search.html" role="search"><label class="visually-hidden" for="aside-q">ابحث في أخبار سند</label><input id="aside-q" type="search" name="q" placeholder="ابحث في الأخبار"><button type="submit" aria-label="البحث"><svg class="ico" aria-hidden="true"><use href="#i-search"/></svg></button></form>
      <section class="wire" aria-labelledby="w2"><div class="wire__head"><span class="dot" aria-hidden="true"></span><h2 id="w2">الشريط</h2></div>
        <ol>{''.join(f'<li><time datetime="{iso(s)}">{when(s)}</time><a href="article.html">{e(s["title"])}</a></li>' for s in wire)}</ol></section>
    </aside>
  </div>
</div>'''
    return frame('فلسطيني | وكالة سند للأنباء', body, 'فلسطيني')


# ── Search ──
def search():
    q = 'غزة'
    hits = [s for s in S if q in s['title'] or q in s['dek']]
    def mark(t):
        return e(t).replace(q, f'<mark>{q}</mark>')
    rows = ''.join(
        f'<article class="story story--row">{pic(s, "400")}<a class="kicker" href="category.html">{e(s["desk"])}</a>'
        f'<h2 class="story__title"><a href="article.html">{mark(s["title"])}</a></h2><p class="story__dek">{mark(s["dek"])}</p>'
        f'{meta(s)}</article>' for s in hits[:10] if s.get('photo'))
    body = f'''<div class="container page">
  <header class="page-head">
    <h1>البحث</h1>
    <form class="search-form search-form--big" action="search.html" role="search"><label class="visually-hidden" for="q">ابحث في أخبار سند</label><input id="q" type="search" name="q" value="{q}"><button type="submit" aria-label="البحث"><svg class="ico" aria-hidden="true"><use href="#i-search"/></svg></button></form>
    <p class="result-count" role="status">{len(hits)} نتيجة عن {q}</p>
  </header>
  <div class="with-aside"><div class="feed">{rows}</div><aside class="aside"><section class="aside-block" aria-labelledby="sr">{head('الأكثر قراءة', '', 'h2', 'sr')}<ol class="ranked">{''.join(f'<li><a href="article.html">{e(x["title"])}</a></li>' for x in S[10:15])}</ol></section></aside></div>
</div>'''
    return frame(f'نتائج البحث عن {q} | وكالة سند للأنباء', body)


# ── About ──
def about():
    body = '''<div class="container page">
  <header class="page-head"><ol class="crumbs"><li><a href="index.html">الرئيسية</a></li></ol><h1>من نحن</h1></header>
  <div class="text-page">
    <div class="prose">
      <p>وكالة سند للأنباء مؤسسة إعلامية فلسطينية تقدم الأخبار والمحتوى المهني عن القضية الفلسطينية من غزة والضفة والقدس والداخل والشتات</p>
      <p class="pc-note" style="color:var(--muted)">نص من نحن الكامل يلصقه فريق سند من صفحته الحالية في محتوى الصفحات</p>
    </div>
    <dl class="facts">
      <div><dt>المقر الرئيسي</dt><dd>المملكة المتحدة - لندن</dd></div>
      <div><dt>تيليجرام</dt><dd><a href="https://t.me/sndnewsa">t.me/sndnewsa</a></dd></div>
      <div><dt>إكس</dt><dd><a href="https://x.com/Snd_pal">@Snd_pal</a></dd></div>
      <div><dt>البريد الإلكتروني</dt><dd>من الإعدادات</dd></div>
    </dl>
  </div>
</div>'''
    return frame('من نحن | وكالة سند للأنباء', body)


# ── 404: the nun's dot has fallen ──
FALLEN = ''.join(
    f'<path class="fallen__bar" d="M{x},150 L{x+44},150 L{x+154},40 L{x+110},40 Z"/>'
    f'<path class="fallen__sky" d="M{x+40},160 L{x+58},160 L{x+66},152 L{x+48},152 Z"/>'
    for x in (10, 88, 166))


def notfound():
    body = f'''<div class="container page">
  <section class="not-found">
    <svg class="fallen" viewBox="0 0 360 170" aria-hidden="true" focusable="false">{FALLEN}<line class="fallen__ground" x1="0" y1="169" x2="360" y2="169"/><circle class="fallen__sun" cx="330" cy="145" r="24"/></svg>
    <span class="kicker">خطأ 404</span>
    <h1>الصفحة غير موجودة</h1>
    <p>ربما تغير الرابط أو نقلت الصفحة أو حذفت جرب البحث أو ابدأ من الصفحة الرئيسية</p>
    <form class="search-form" action="search.html" role="search"><label class="visually-hidden" for="nf-q">ابحث في الموقع</label><input id="nf-q" type="search" name="q" placeholder="عم تبحث"><button type="submit" aria-label="البحث"><svg class="ico" aria-hidden="true"><use href="#i-search"/></svg></button></form>
    <a class="button" href="index.html">العودة إلى الرئيسية</a>
  </section>
</div>'''
    return frame('الصفحة غير موجودة | وكالة سند للأنباء', body)


for name, fn in [('index', home), ('article', article), ('category', category), ('search', search), ('about', about), ('404', notfound)]:
    (ROOT / f'{name}.html').write_text(fn(), encoding='utf8')
print('built')
