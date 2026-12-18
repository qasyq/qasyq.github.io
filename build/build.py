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

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

# --- База знаний ---
SECTION = {'legal': 'Правовые документы', 'food-safety': 'Пищевая безопасность', 'dishes': 'Блюда', 'cashiers': 'Кассиры'}
for src in glob.glob(KB + '/**/*', recursive=True):
    if os.path.isdir(src): continue
    rel = os.path.relpath(src, KB)
    if rel in ('kb.webmanifest', 'kb-sw.js', 'assets/install.js', 'assets/install.css'): continue
    dst = os.path.join(OUT, 'kb', rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not rel.endswith('.html'):
        shutil.copy2(src, dst); continue
    t = rd(src)
    t = re.sub(r'<script[^>]*install\.js[^>]*></script>|<link[^>]*install\.css[^>]*>', '', t)
    t = re.sub(r'<button id="kb-install"[^>]*>.*?</button>', '', t, flags=re.S)
    t = re.sub(r'<a class="notify-nav service-nav"[^>]*>.*?</a>', '', t, flags=re.S)
    t = re.sub(r'<a class="document-notify"[^>]*>.*?</a>', '', t, flags=re.S)
    t = t.replace(OLD_KB, '').replace(OLD_ML, BASE + '/bank')
    t = re.sub(r'((?:href|src)=")/(?!/)', r'\1' + BASE + '/kb/', t)
    t = re.sub(r'(url\(["\']?)/(?!/)', r'\1' + BASE + '/kb/', t)
    CUR[0] = rel
    t = GLINK.sub(to_viewer, t)
    for a, b in NEWTAB:
        t = t.replace(a, b)
    sec = 'dishes' if rel.startswith('assets/') else rel.split('/')[0]
    t = common(t, 'База знаний' + (' · ' + SECTION[sec] if sec in SECTION else ''))
    wr(dst, t)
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
wr(os.path.join(OUT, 'journals/index.html'), sub(None, rd(os.path.join(SRC, 'journals.html'))).replace('{{HEAD}}', HEAD))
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
