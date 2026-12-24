"""Собирает портал QASYQ в папку _site из mirror/ (старые сайты), build/ (общие файлы) и репозитория rotation."""
import os, re, shutil, glob, json, sys

BASE = os.environ.get('BASE', '').rstrip('/')        # подпапка сайта; для qasyq.github.io пусто
SITE = os.environ.get('SITE', 'https://qasyq.github.io').rstrip('/')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'build')
OUT = os.path.join(ROOT, '_site')
KB = os.path.join(ROOT, 'mirror', 'qasyq-knowledge')
ML = os.path.join(ROOT, 'mirror', 'qasyq-menu-lab')
ROT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', 'rotation')
OLD_KB = 'https://qasyq-knowledge.ivory-mouse-8906.chatgpt.site'
OLD_ML = 'https://qasyq-menu-lab.ivory-mouse-8906.chatgpt.site'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(t)
def sub(_, s): return s.replace('{{BASE}}', BASE).replace('{{SITE}}', SITE)

HEAD = sub(None, rd(os.path.join(SRC, 'head.html')))
BAR = sub(None, rd(os.path.join(SRC, 'bar.html')))

CF = re.compile(r'<script>\(function\(\)\{function c\(\).*?</script>', re.S)

def common(t, title_section):
    t = CF.sub('', t)
    t = re.sub(r'<link rel="(?:manifest|apple-touch-icon|canonical)"[^>]*>', '', t)
    t = re.sub(r'<meta (?:property|name)="(?:og:|twitter:)[^>]*>', '', t)
    t = re.sub(r'<meta name="(?:theme-color|apple-mobile-web-app-[a-z-]+)"[^>]*>', '', t)
    bar = BAR.replace('{{SECTION}}', title_section)
    if '</head>' in t:
        t = t.replace('</head>', HEAD + '</head>', 1)
        t = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + bar, t, count=1)
    else:
        t = t.replace('<main', HEAD + bar + '<main', 1)
    return t

# --- Документы Google Drive открываются внутри портала: /kb/doc/?k=вид&id=ID&n=название&l=язык ---
from urllib.parse import quote
from html import unescape
CUR = ['']
GLINK = re.compile(r'<a ([^>]*?)href="(https://(?:docs|drive)\.google\.com/[^"]+)"([^>]*)>')
def attr(s, name):
    m = re.search(name + r'="([^"]*)"', s)
    return unescape(m.group(1)) if m else ''
def to_viewer(m):
    pre, url, post = m.group(1), unescape(m.group(2)), m.group(3)
    allattrs = pre + ' ' + post
    if '/folders/' in url:
        kind, mid = 'folder', re.search(r'/folders/([\w-]+)', url)
    else:
        mid = re.search(r'/d/([\w-]+)', url) or re.search(r'[?&]id=([\w-]+)', url)
        office = 'rtpof=true' in url
        kind = 'file' if (office or 'drive.google.com' in url) else ('sheet' if '/spreadsheets/' in url else ('doc' if '/document/' in url else 'file'))
    if not mid:
        return m.group(0)
    title = attr(allattrs, 'title')
    label = re.split(r'\s+[—–-]\s+(?:открыть|PDF|XLSX|DOCX|Google)|,\s*открыть', attr(allattrs, 'aria-label'))[0].strip()
    name = label or re.sub(r'\.(pdf|xlsx|docx)$', '', title, flags=re.I)
    fn = (title or label).lower()
    lang = '' if (kind == 'folder' or not CUR[0].startswith('legal')) else ('kz' if re.search(r'(^|[^a-zа-я])(kz|каз)([^a-zа-я]|$)', fn) else 'ru')
    href = BASE + '/kb/doc/?k=' + kind + '&amp;id=' + mid.group(1) + ('&amp;n=' + quote(name) if name else '') + ('&amp;l=' + lang if lang else '')
    rest = re.sub(r'\s*(target|rel)="[^"]*"', '', pre + post)
    rest = rest.replace('открыть в новой вкладке', 'открыть').replace('открыть документ в новой вкладке', 'открыть документ')
    return '<a ' + rest.strip() + ' href="' + href + '">'
NEWTAB = [('Документы открываются в новой вкладке. Этот раздел остаётся под рукой.', 'Документы открываются прямо в портале: их можно читать и скачивать.'),
          (' открываются в новой вкладке', ' открываются прямо в портале'), (' открывается в новой вкладке', ' открывается прямо в портале'),
          (', открыть в новой вкладке', ', открыть'), (' в новой вкладке', '')]

# --- Правовые документы: ежедневная сверка с папкой Google Диска ---
import urllib.request
LEGAL_FOLDER = '1TTcXhealVZgmwmvMXrIHXazpZoZuSgmL'
def drive_list(fid):
    """Список файлов публичной папки: [(id, ссылка, имя файла)]; None — если папку прочитать не удалось."""
    if os.environ.get('LEGAL_LIST'):                       # для локальной проверки: JSON-файл со списком
        return [tuple(x) for x in json.load(open(os.environ['LEGAL_LIST'], encoding='utf-8'))]
    try:
        req = urllib.request.Request('https://drive.google.com/embeddedfolderview?id=' + fid, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'ru'})
        html = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
    except Exception as e:
        print('WARN: legal folder not read:', e); return None
    out = []
    for m in re.finditer(r'<div class="flip-entry" id="entry-([\w-]+)".*?<a href="([^"]+)".*?<div class="flip-entry-title">(.*?)</div>', html, re.S):
        out.append((m.group(1), unescape(m.group(2)), unescape(m.group(3)).strip()))
    return out
def doc_label(fn):
    s = re.sub(r'\.(pdf|docx?|xlsx?)$', '', fn, flags=re.I)
    s = re.sub(r'[\s_]*(kz_?rus?|kz_ru|рус_?каз|каз_?рус)\b', '', s, flags=re.I)
    s = re.sub(r'\s+v\d+$', '', s)
    s = re.sub(r'\s*_\s*', ' ', s).strip()
    return s[:1].upper() + s[1:]
def doc_type(url, fn):
    ext = fn.rsplit('.', 1)[-1].lower() if '.' in fn else ''
    if ext in ('pdf', 'docx', 'doc', 'xlsx', 'xls'): return ext.upper()
    if '/spreadsheets/' in url: return 'Google Sheets'
    if '/document/' in url: return 'Google Docs'
    if '/presentation/' in url: return 'Google Slides'
    return 'Файл'
CARD = re.compile(r'<div class="document-card">(.*?)</div>(?=<div class="document-card">|</section>)', re.S)
def sync_legal(t):
    items = drive_list(LEGAL_FOLDER)
    if not items:
        print('WARN: legal folder empty or unreadable, page left as is'); return t
    ids = {i for i, _, _ in items}
    cards = CARD.findall(t)
    have = {}
    for c in cards:
        m = re.search(r'/d/([\w-]+)', c)
        if m: have[m.group(1)] = c
    icon = re.search(r'<span class="document-icon">.*?</span>', cards[0], re.S).group(0) if cards else ''
    new = []
    for i, url, fn in items:
        if i in have: continue
        lab, typ = doc_label(fn), doc_type(url, fn)
        url = url.split('?')[0] + '?usp=drivesdk'
        new.append('<div class="document-card"><a class="document-link" href="' + url.replace('&', '&amp;') + '" target="_blank" rel="noopener noreferrer" title="' + fn.replace('"', '&quot;')
                   + '" aria-label="' + lab.replace('"', '&quot;') + ' — ' + typ + ', открыть в новой вкладке">' + icon
                   + '<span class="document-text"><span class="document-label">' + lab + '</span><span class="document-meta">' + typ + '</span></span><span class="document-action">Открыть</span></a></div>')
    kept = [c for c in cards if (re.search(r'/d/([\w-]+)', c) or [None, None])[1] in ids]
    gone = len(cards) - len(kept)
    body = ''.join(new) + ''.join('<div class="document-card">' + c + '</div>' for c in kept)
    t = re.sub(r'(<section class="document-grid"[^>]*>).*?(</section>)', lambda m: m.group(1) + body + m.group(2), t, count=1, flags=re.S)
    t = re.sub(r'(<span class="document-total"><strong>)\d+', lambda m: m.group(1) + str(len(new) + len(kept)), t, count=1)
    print('legal: %d docs (%d new, %d removed)' % (len(new) + len(kept), len(new), gone))
    return t

# --- Фотокарточки: на странице только блюда текущей ротации и то, что продаётся сейчас (build/cards/cards.json, поле cat) ---
CAT_ORDER = ['Новые блюда · ввод 16 декабря', 'Новые блюда · ввод 23 декабря', 'Горячее', 'Супы', 'Салаты', 'Завтраки и сэндвичи', 'Выпечка и десерты', 'Детское']
def cards_page(t):
    from html import escape
    cards = json.load(open(os.path.join(SRC, 'cards', 'cards.json'), encoding='utf-8'))
    shown = [c for c in cards if c.get('cat')]
    cats = [k for k in CAT_ORDER if any(c['cat'] == k for c in shown)] + sorted({c['cat'] for c in shown} - set(CAT_ORDER))
    html_ = ''
    for k, cat in enumerate(cats):
        items = [c for c in shown if c['cat'] == cat]
        btns = ''.join('<a class="recipe-button" href="/' + c['file'] + '" target="_blank" rel="noopener noreferrer" aria-label="'
                       + escape(c['name']) + ' — открыть документ в новой вкладке"><span>' + escape(c['name']) + '</span></a>' for c in items)
        html_ += ('<section class="photo-category" aria-labelledby="photo-c' + str(k) + '"><div class="photo-category-heading"><h2 id="photo-c' + str(k) + '">'
                  + escape(cat) + '</h2><span>' + str(len(items)) + ' позиций</span></div><div class="recipe-grid">' + btns + '</div></section>')
    i = t.find('<section class="photo-category"'); j = t.rfind('</section>', 0, t.find('</main>')) + len('</section>')
    if i < 0 or j < i: print('WARN: photo-cards page layout changed'); return t
    t = t[:i] + html_ + t[j:]
    t = re.sub(r'<a class="full-base-button".*?</a>', '', t, count=1, flags=re.S)
    allbtn = ('<p class="all-cards" style="margin:0 0 18px"><a class="recipe-button all-cards-button" href="/assets/iiko-current/photo-all.pdf" target="_blank" rel="noopener noreferrer" '
              'style="display:inline-flex;max-width:460px;background:#F57C00;color:#1a1a1a;font-weight:700"><span>Все карточки одним файлом · PDF, 2 карточки на листе А4</span></a></p>')
    t = t.replace('<section class="photo-category"', allbtn + '<section class="photo-category"', 1)
    t = re.sub(r'(<span class="document-total"><strong>)\d+', lambda m: m.group(1) + str(len(shown)), t, count=1)
    t = re.sub(r'<p class="page-description">.*?</p>', '<p class="page-description">Новые блюда этой и следующей недели по ротации и блюда, которые продаются сейчас. Формат — половина листа А4: фото, состав, шаги сборки и контроль выхода. Гарнир кладём, только если он пробит в заказе.</p>', t, count=1, flags=re.S)
    # при ҚАЗ открываем казахскую версию карточки (photo-…-kk.pdf)
    t = t.replace('</body>', "<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.recipe-button');"
                  "if(!a||!window.qasyqLang||qasyqLang.get()!=='kk')return;var h=a.getAttribute('href')||'';if(!/\\.pdf$/.test(h))return;"
                  "e.preventDefault();window.open(a.href.replace(/\\.pdf$/,'-kk.pdf'),'_blank','noopener');});</script></body>", 1)
    return t

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

# --- База знаний ---
SECTION = {'legal': 'Правовые документы', 'food-safety': 'Пищевая безопасность', 'dishes': 'Блюда', 'cashiers': 'Кассиры'}
for src in glob.glob(KB + '/**/*', recursive=True):
    if os.path.isdir(src): continue
    rel = os.path.relpath(src, KB)
    if rel in ('kb.webmanifest', 'kb-sw.js', 'assets/install.js', 'assets/install.css'): continue
    if re.match(r'assets/iiko-current/ttk-\d+\.pdf$', rel): continue   # старые ТТК-PDF: техкарты теперь собираются из iiko (build/ttk)
    dst = os.path.join(OUT, 'kb', rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not rel.endswith('.html'):
        shutil.copy2(src, dst); continue
    t = rd(src)
    t = re.sub(r'<script[^>]*install\.js[^>]*></script>|<link[^>]*install\.css[^>]*>', '', t)
    t = re.sub(r'<button id="kb-install"[^>]*>.*?</button>', '', t, flags=re.S)
    t = re.sub(r'<a class="notify-nav service-nav"[^>]*>.*?</a>', '', t, flags=re.S)
    t = re.sub(r'<a class="document-notify"[^>]*>.*?</a>', '', t, flags=re.S)
    if rel == 'legal/index.html':
        t = sync_legal(t)
    if rel == 'dishes/photo-cards/index.html':
        t = cards_page(t)
    t = t.replace(OLD_KB, '').replace(OLD_ML, BASE + '/bank')
    t = re.sub(r'((?:href|src)=")/(?!/)', r'\1' + BASE + '/kb/', t)
    t = re.sub(r'(url\(["\']?)/(?!/)', r'\1' + BASE + '/kb/', t)
    CUR[0] = rel
    t = GLINK.sub(to_viewer, t)
    for a, b in NEWTAB:
        t = t.replace(a, b)
    if rel in ('dishes/new/index.html', 'dishes/new/qasyq/index.html', 'assets/iiko-current/index.html'):
        t = re.sub(r'<main.*?</main>', lambda m: '<main class="wrap" id="main"><section class="page-heading"><div><p class="eyebrow">Блюда / ТТК</p><h1>Техкарты переехали</h1></div></section><p class="page-description">Все действующие техкарты — блюда, полуфабрикаты по цехам, нарезка и зачистка сырья — теперь в одном разделе и обновляются по iiko.</p><p><a class="folder-button" href="' + BASE + '/kb/dishes/recipes/">Открыть техкарты</a></p></main>', t, count=1, flags=re.S)
    if rel == 'dishes/index.html':
        _n = len(json.load(open(os.path.join(SRC, 'ttk', 'ttk.json'), encoding='utf-8'))['cards'])
        t = re.sub(r'<a[^>]*href="[^"]*/kb/dishes/new/"[^>]*>.*?</a>', '', t, flags=re.S)
        t = t.replace('Цех лепки, горячий, мясной, зачистка, нарезка, салатный цех и DK.', 'Блюда действующего меню, полуфабрикаты по цехам, отдельно — нарезка, зачистка и обработка сырья.')
        t = re.sub(r'\d+ техкарт(?=</span>)', str(_n) + ' техкарт', t)
    mt = re.match(r'dishes/recipes/(?:(\w+)/)?index\.html$', rel)
    if mt:
        TABMAP = {None: 'dishes', 'hot': 'hot', 'meat': 'meat', 'molding': 'molding', 'salads': 'salads', 'cutting': 'cut', 'cleaning': 'raw', 'dk': 'dishes'}
        page = sub(None, rd(os.path.join(SRC, 'ttk', 'page.html'))).replace('{{TAB}}', TABMAP.get(mt.group(1), 'dishes'))
        t = re.sub(r'<main.*?</main>', lambda m: page, t, count=1, flags=re.S)
    sec = 'dishes' if rel.startswith('assets/') else rel.split('/')[0]
    t = common(t, 'База знаний' + (' · ' + SECTION[sec] if sec in SECTION else ''))
    wr(dst, t)
shutil.copy2(os.path.join(SRC, 'ttk', 'ttk.json'), os.path.join(OUT, 'kb/dishes/recipes/ttk.json'))
css = os.path.join(OUT, 'kb/assets/style.css')
wr(css, re.sub(r'(url\(["\']?)/(?!/)', r'\1' + BASE + '/kb/', rd(css)))

# --- Банк блюд ---
for src in glob.glob(ML + '/**/*', recursive=True):
    if os.path.isdir(src): continue
    rel = os.path.relpath(src, ML)
    if rel in ('sw.js', 'manifest.webmanifest') or '{' in rel: continue
    dst = os.path.join(OUT, 'bank', rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if rel == 'index.html':
        t = rd(src)
        t = t.replace('<button id="installApp"', '<button id="installApp" style="display:none!important"')
        t = re.sub(r'<a class="back" href="[^"]*"[^>]*>[^<]*</a>', '<a class="back" href="' + BASE + '/kb/">↗ База знаний</a>', t)
        wr(dst, common(t, 'Банк блюд'))
    elif rel == 'app.js':
        t = rd(src).replace("navigator.serviceWorker.register('/sw.js')", "navigator.serviceWorker.register('" + BASE + "/sw.js',{scope:'" + BASE + "/'})")
        wr(dst, t)
    else:
        shutil.copy2(src, dst)

# --- Ротация ---
rot = os.path.join(ROT, 'index.html')
if os.path.exists(rot):
    wr(os.path.join(OUT, 'rotation/index.html'), common(rd(rot), 'Ротация меню'))
else:
    print('WARN: rotation not found at', rot)

# --- Общие файлы портала ---
for f in os.listdir(os.path.join(SRC, 'root')):
    p = os.path.join(SRC, 'root', f)
    if f.endswith(('.html', '.js', '.webmanifest', '.css')):
        wr(os.path.join(OUT, f), sub(None, rd(p)).replace('{{HEAD}}', HEAD))
    else:
        shutil.copy2(p, os.path.join(OUT, f))
for f in ('kb-192.png', 'kb-512.png'):
    shutil.copy2(os.path.join(KB, 'assets', f), os.path.join(OUT, f.replace('kb-', 'icon-')))
os.makedirs(os.path.join(OUT, 'journals'), exist_ok=True)
# бракераж: список блюд на сегодня = блюда, которые сейчас на странице фотокарточек (ротация + продаются)
def rot_out():
    """блюда, которые по ротации уже выведены (неделя началась) — убираем их из бракеража"""
    import datetime as _dt
    try: t = open(os.path.join(ROT, 'index.html'), encoding='utf-8').read()
    except Exception: return set()
    now = (_dt.datetime.utcnow() + _dt.timedelta(hours=5)).date().isoformat()
    out = set()
    i = t.find('WEEKS=[')
    if i < 0: return out
    body = t[i:t.find('\n];', i)]
    for wk in re.split(r"\n \{n:", body)[1:]:
        m = re.search(r"from:'(\d{4}-\d\d-\d\d)'", wk)
        if not m or m.group(1) > now: continue
        for o in re.findall(r"out:'([^']+)'", wk): out.add(o.strip().lower())
    return out
def qdish():
    """бракераж: не целые блюда, а то, что выходит из горячего и салатного цеха, — полуфабрикаты (ПФ) из состава блюд ротации"""
    import datetime as _dt
    cards = json.load(open(os.path.join(SRC, 'cards', 'cards.json'), encoding='utf-8'))
    MON = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря']
    now = (_dt.datetime.utcnow() + _dt.timedelta(hours=5)).date()
    SKIP = re.compile(r'лук зел|укроп|зелень|помидор|айсберг|сливки|кукуруз|кунжут', re.I)
    order = ['Горячее', 'Супы', 'Салаты', 'Завтраки и сэндвичи', 'Детское', 'Выпечка и десерты']
    comp = {}
    GONE = rot_out()
    for c in cards:
        cat, dish = c.get('cat'), c['name']
        if not cat or dish.strip().lower() in GONE: continue
        new = cat.startswith('Новые блюда')
        m = re.search(r'ввод (\d+) (\w+)', cat)
        if m and m.group(2) in MON:   # блюда следующей недели — только с дня ввода
            d = _dt.date(now.year, MON.index(m.group(2)) + 1, int(m.group(1)))
            if (d - now).days > 180: d = d.replace(year=d.year - 1)
            if (now - d).days > 180: d = d.replace(year=d.year + 1)
            if d > now: continue
        low = dish.lower()
        if new: cat = 'Супы' if re.search(r'суп|борщ', low) else 'Салаты' if 'салат' in low else 'Горячее'
        for r in c['comp']:
            raw = r[0]
            if not re.search(r'пф', raw, re.I) or SKIP.search(raw): continue
            n = re.sub(r'\s*\bпф\b', '', raw, flags=re.I).strip(' ,')
            n = re.sub(r',\s*готовый$', '', n)
            n = n[:1].upper() + n[1:]
            key = n.lower()
            x = comp.setdefault(key, {'n': n, 'cats': [], 'uses': [], 'new': 0})
            if cat not in x['cats']: x['cats'].append(cat)
            if dish not in x['uses']: x['uses'].append(dish)
            x['new'] |= int(new)
    out = []
    for x in comp.values():
        cat = sorted(x['cats'], key=lambda k: order.index(k) if k in order else 99)[0]
        low = x['n'].lower()
        if re.search(r'сухари|пахлава|пирог', low): k = 'none'
        elif re.search(r'мяс|говяд|кури|курин|бедро|грудк|котлет|тефтел|фрикадел|фрикасс|шницел|пельмен|баодз|орама|дапанж|плов|болоньез|лагман|динамит', low) and not re.search(r'^соус|подлива|зажарка|тесто|суп|бульон|лапша|макарон', low): k = 'meat'
        elif cat == 'Супы' or re.search(r'суп|борщ|бульон', low): k = 'soup'; cat = 'Супы'
        elif cat == 'Салаты' or re.search(r'салат|заправка|соус для сэндвича|панна|котта', low): k = 'cold'
        elif cat == 'Выпечка и десерты': k = 'none'
        else: k = 'hot'
        ws = 'salad' if (k == 'cold' and cat == 'Салаты') or re.search(r'салат', low) else 'hot'
        out.append([x['n'], k, cat, x['new'], x['uses'][:4], ws])
    out.sort(key=lambda x: (order.index(x[2]) if x[2] in order else 99, -x[3], x[0]))
    return json.dumps(out, ensure_ascii=False)
def qdish_dk():
    """бракераж на ДК (логист догревает и отдаёт): готовые блюда; если горячее блюдо собирается из нескольких ПФ — меряем каждую часть"""
    import datetime as _dt
    cards = json.load(open(os.path.join(SRC, 'cards', 'cards.json'), encoding='utf-8'))
    MON = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря']
    now = (_dt.datetime.utcnow() + _dt.timedelta(hours=5)).date()
    SKIP = re.compile(r'лук зел|укроп|зелень|помидор|айсберг|сливки|кукуруз|кунжут|заправка|соус для сэндвича|сухари', re.I)
    order = ['Горячее', 'Супы', 'Салаты', 'Завтраки и сэндвичи', 'Детское', 'Выпечка и десерты']
    out = []
    GONE = rot_out()
    for c in cards:
        cat, dish = c.get('cat'), c['name']
        if not cat or dish.strip().lower() in GONE: continue
        new = cat.startswith('Новые блюда')
        m = re.search(r'ввод (\d+) (\w+)', cat)
        if m and m.group(2) in MON:
            d = _dt.date(now.year, MON.index(m.group(2)) + 1, int(m.group(1)))
            if (d - now).days > 180: d = d.replace(year=d.year - 1)
            if (now - d).days > 180: d = d.replace(year=d.year + 1)
            if d > now: continue
        low = dish.lower()
        if new: cat = 'Супы' if re.search(r'суп|борщ', low) else 'Салаты' if 'салат' in low else 'Горячее'
        if cat == 'Супы' or re.search(r'суп|борщ|бульон', low): parts = [[dish, 'soup']]
        elif cat == 'Салаты': parts = [[dish, 'cold']]
        elif cat == 'Выпечка и десерты': parts = [[dish, 'cold' if re.search(r'панна|котта', low) else 'none']]
        else:
            parts = []
            for r in c['comp']:
                raw = r[0]
                if not re.search(r'пф', raw, re.I) or SKIP.search(raw): continue
                n = re.sub(r'\s*\bпф\b', '', raw, flags=re.I).strip(' ,')
                n = re.sub(r'\s*\d+\s*гр?\b', '', n).strip()
                n = n[:1].upper() + n[1:]
                if n not in [x[0] for x in parts]: parts.append([n, 'hot'])
            if len(parts) <= 1: parts = [[dish, 'hot']]
        out.append([dish, cat, 1 if new else 0, parts])
    out.sort(key=lambda x: (order.index(x[1]) if x[1] in order else 99, -x[2]))
    return json.dumps(out, ensure_ascii=False)
_qd, _qdk = qdish(), qdish_dk()
print('Бракераж: выведены по ротации —', ', '.join(sorted(rot_out())) or 'нет')
wr(os.path.join(OUT, 'journals/index.html'), sub(None, rd(os.path.join(SRC, 'journals.html'))).replace('{{HEAD}}', HEAD).replace('{{QDISH}}', _qd).replace('{{QDISHDK}}', _qdk))
wr(os.path.join(OUT, 'kb/doc/index.html'), sub(None, rd(os.path.join(SRC, 'doc.html'))).replace('{{HEAD}}', HEAD))
open(os.path.join(OUT, '.nojekyll'), 'w').close()
os.makedirs(os.path.join(OUT, 'i18n'), exist_ok=True)
KK = json.load(open(os.path.join(SRC, 'kk.json'), encoding='utf-8'))
for extra in sorted(glob.glob(os.path.join(SRC, 'kk-*.json'))):   # дополнения словаря (новые тексты)
    KK.update(json.load(open(extra, encoding='utf-8')))
wr(os.path.join(OUT, 'i18n', 'kk.json'), json.dumps(KK, ensure_ascii=False, separators=(',', ':')))

# --- картинка для превью ссылки (og.svg -> og.png в деплое через rsvg-convert) ---
og = rd(os.path.join(SRC, 'og.svg'))
logo = re.sub(r'<\?xml.*?\?>', '', rd(os.path.join(KB, 'assets', 'qasyq-logo.svg')))
tag = re.search(r'<svg\b[^>]*>', logo).group(0)
logo = logo.replace(tag, re.sub(r'\s(width|height|x|y)="[^"]*"', '', tag).replace('<svg', '<svg x="98" y="100" width="300" height="106"', 1), 1)
wr(os.path.join(OUT, 'og.svg'), re.sub(r'<image [^>]*/>', lambda _: logo, og))
import subprocess
try:
    subprocess.run(['rsvg-convert', os.path.join(OUT, 'og.svg'), '-o', os.path.join(OUT, 'og.png')], check=True)
except Exception as e:
    print('WARN: og.png not rendered:', e)

n = sum(len(f) for _, _, f in os.walk(OUT))
print('built', n, 'files into _site, BASE =', repr(BASE))
