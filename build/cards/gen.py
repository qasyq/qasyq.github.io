"""Генерирует фотокарточки отдачи QASYQ (A5, половина листа A4) по шаблону бефстроганова."""
import json, re, os, html, asyncio
from PIL import Image, ImageChops

import subprocess, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KB = os.path.join(ROOT, 'mirror', 'qasyq-knowledge')
FONTS = os.environ.get('FONTS', '/tmp/fonts')
TMP = '/tmp/cards'; os.makedirs(TMP + '/img', exist_ok=True); os.makedirs(TMP + '/html', exist_ok=True)
SRC = os.path.join(HERE, 'src'); os.makedirs(SRC, exist_ok=True)
D = json.load(open(os.path.join(HERE, 'cards.json'), encoding='utf-8'))
OUT = os.path.join(KB, 'assets', 'iiko-current')
HEAD = open(os.path.join(HERE, 'style.html'), encoding='utf-8').read().replace('{{FONTS}}', FONTS).replace('</style></head><body>', '')
EXTRA_CSS = '''
.ph .none{height:38mm;display:grid;place-items:center;background:#efece5;color:#8a867d;font:800 9pt Manrope,sans-serif;text-transform:uppercase;letter-spacing:.07em;text-align:center}
.steps.n3{grid-template-columns:repeat(3,1fr)}.steps.n5{grid-template-columns:repeat(5,1fr)}
.steps.n5 .st div{font-size:7.8pt}
.st svg{flex:1 1 auto;height:0!important;min-height:13mm;max-height:34mm;width:100%}
td{font-size:9.6pt}
.mth{margin:3mm 7mm 0;padding:2mm 3mm;border:1px solid #e4dfd4;border-radius:2.5mm;background:#fff}.mth h3{margin:0 0 .8mm;font:800 7pt Manrope,sans-serif;text-transform:uppercase;letter-spacing:.06em;color:#F57C00}.mth p{margin:.5mm 0 0;font:400 7.4pt/1.3 Inter,sans-serif;color:#333}.mth b{font-weight:700}
.cmp.dense td{padding:.45mm 0;font-size:8.4pt}.cmp.dense td:last-child{font-size:9.5pt}.cmp.dense td small{font-size:6.4pt}.cmp.dense .out{padding:1.6mm 3mm;margin-top:1.2mm}.cmp.dense .out strong{font-size:12pt}
'''
# ---------- казахский ----------
KK = {}
for _f in (os.path.join(HERE, '..', 'kk.json'), os.path.join(HERE, '..', 'kk-extra.json'), os.path.join(HERE, 'kk-cards.json')):
    try: KK.update(json.load(open(_f, encoding='utf-8')))
    except Exception: pass
def kz(s):
    """казахский вариант строки; если перевода нет — русский"""
    if not s: return s
    if s in KK: return KK[s].replace('ЖФ', 'ПФ')
    t = s[:1].upper() + s[1:]
    if t in KK: v = KK[t].replace('ЖФ', 'ПФ'); return v[:1].lower() + v[1:] if s[:1].islower() else v
    m = re.match(r'^(.*?)\s*ПФ(\s*\(новый\))?$', s, flags=re.I)
    if m:
        b = kz(m.group(1))
        if b != m.group(1): return b + ' ПФ' + (' (жаңа)' if m.group(2) else '')
    return s
MISS = set()
def kzs(n):   # короткое имя для шагов, в нижнем регистре
    r = kz(nice(n)); r = re.sub(r'\s*(ЖФ|ПФ)\b.*$', '', r).strip()
    if r == nice(n).strip(): MISS.add(nice(n)); return short(n)
    return r[:1].lower() + r[1:]
DATE = 'iiko ' + os.environ.get('CARDS_DATE', '17.11.2026')

# ---------- справочники ----------
GREENS = ('лук зеленый', 'лук зелёный', 'укроп')
GARNISH = {'Окорочок', 'Курица по Грузински', 'Курица карри', 'Шницель куриный', 'Казан кебаб', 'Котлета по-домашнему',
           'Мясо по-тайски', 'Курица по-тайски', 'Бефстроганов', 'Курица терияки', 'Котлета по киевски', 'Тефтели',
           'Куриные котлеты', 'Фрикассе куриное', 'Курица в соусе динамит', 'Бифштекс', 'Куриная грудка с ореховым соусом',
           'Курица с овощами', 'Острая курица Шрирача', 'Сырная курица', 'Фрикадельки в сливочном соусе',
           'Фрикадельки в сырном соусе', 'Крылышки терияки', 'Курица терияки со сладким чили'}
COLD = {'Орешки', 'Панна-котта Манго', 'Пахлава Актау', 'Чак чак'}
# фото из банка фотографий на Google Диске (папка 1qAcHF-JkUG3ao1F7s8wxgYpR_WXBLIqV), id файла
DRIVE = {'Авторские манты с Луком и Говядиной': '1QRj3qSUyOFoBRDKu_2dyx3wd4IuwcgeC', 'Авторские манты с Тыквой и Говядиной': '1QRj3qSUyOFoBRDKu_2dyx3wd4IuwcgeC',
         'Крок': '1L0F9sX_0NvdgAqTo3ORH33XBzHj_fKoB', 'Ленивые манты с картошкой и мясом': '1HcFywkkLnHu8Rwm64pH_VdPoKTsJWOtH',
         'Ленивые манты с тыквой и мясом': '1Ce2VO6XfVqqkf9cKkOQsgUBTb336pvkC', 'Сырники': '15gToCwxYt7E3D9vr5fbo4tgDGU12xZyG',
         'Пахлава Актау': '1OA6NRG0W4Afubr7MHCCIVMae2vITDlo8', 'Спагетти Альфредо': '1xJqd2MKKwhvPUtmFCsTFELkKr1tOvG0H',
         'Дапанжи': '18vhU4iQ0KIX_Gg8oUk3hnBvjRRxgPiRO', 'Борщ с говядиной': '1H-aDYYnW86nKzDsmwkrCZ9n8zoVFXKtL',
         'Куриная грудка с ореховым соусом': '1aiVGFvwcbqmNADsOgUCTFSzM7qwgIR9D', 'Салат Пекин': '1j-SuVlDObX2ZiRPyj3ronDUZlvYy_IK_',
         'Бефстроганов': '1vnDFzbcu_ox9MzwlfyT9UqAsBT3zA9S3',
         'Говядина в томатном соусе': '1hrwicrLB4SUi7VHie7zxaP2c2SXXIeur', 'Говядина с грибами и запечённым картофелем': '1ASqWUS795odLkVkJiK4t7PvOFazT1a6I',
         'Суп с курицей Венгерский': '1EXGCSvv4cqK6gXzn9IsQDTn8kZ1kUbdo', 'Охотничий суп': '1Q5YgxAethJEykDpsRg4Ix4IEd_2RdV0m',
         'Салат «Нежность»': '1onLMrCXkzEzbnZT0qnvNMbHwyA99Z8rn'}
def drive_img(fid):
    p = os.path.join(SRC, 'drive-' + fid + '.img')
    if not os.path.exists(p):
        try:
            data = urllib.request.urlopen('https://drive.usercontent.google.com/download?id=' + fid + '&export=download', timeout=60).read()
            if data[:2] in (b'\xff\xd8', b'\x89P'): open(p, 'wb').write(data)
            else: print('WARN: drive photo is not an image', fid); return None
        except Exception as e:
            print('WARN: drive photo not loaded', fid, e); return None
    return p
def old_img(it):
    """Фото из старой карточки: берём один раз из исходного PDF и храним в src/."""
    p = os.path.join(SRC, os.path.basename(it['file']).replace('.pdf', '.jpg'))
    if os.path.exists(p): return p
    pdf = os.path.join(KB, it['file'])
    info = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    if 'ReportLab' not in info: return None       # уже новая карточка — исходного фото в ней нет
    subprocess.run(['pdfimages', '-j', '-f', '1', '-l', '1', pdf, TMP + '/x'])
    xs = sorted(f for f in os.listdir(TMP) if f.startswith('x-'))
    if not xs: return None
    os.replace(os.path.join(TMP, xs[0]), p)
    for f in xs[1:]: os.remove(os.path.join(TMP, f))
    return p
BADPHOTO = {'Курица с овощами'}   # в старой карточке чужое фото (лагман)
SECNAME = {'Горячее': 'горячие блюда', 'Супы': 'супы', 'Салаты': 'салаты', 'Детское': 'детское меню', 'Новое меню': 'новое меню'}
RICE_NOTE = 'рис 170 г или макароны 130 г'

def qty(s):
    s = s.replace(' ', '').replace('*', '')
    m = re.match(r'([\d.,]+)(г|мл|шт\.?)', s)
    if not m: return None, None
    return float(m.group(1).replace(',', '.')), {'г': 'г', 'мл': 'мл'}.get(m.group(2), 'шт.')

def nice(n):
    n = re.sub(r'\s+', ' ', n).strip()
    n = re.sub(r'\bпф\b', 'ПФ', n, flags=re.I)
    return n[:1].upper() + n[1:]

def fmt(v, u): return (str(int(v)) if v == int(v) else str(v).replace('.', ',')) + ' ' + u

def piece_weight(name):
    m = re.search(r'(\d+)\s*гр?\b', name)
    return int(m.group(1)) if m else None

def short(n):
    n = re.sub(r'\s*\d+\s*гр?\b', '', n); n = re.sub(r'\s*ПФ\b', '', nice(n), flags=re.I)
    return n.strip().lower()

# ---------- картинки шагов ----------
SV = 'fill="none" stroke="#3d4b52" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
def tag(x, y, t, w=26):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="11" rx="3" fill="#F57C00" stroke="none"/>'
            f'<text x="{x + w / 2}" y="{y + 8}" font-family="Manrope, Inter, sans-serif" font-weight="800" font-size="7" text-anchor="middle" fill="#1a1a1a" stroke="none">{t}</text>')
def cont(kind):
    if kind == 'soup': return '<path d="M34 24h52l-4 28a4 4 0 0 1-4 3H42a4 4 0 0 1-4-3z" fill="#eef1f2"/>'
    if kind == 'bag': return '<path d="M36 18h48l-3 37H39z" fill="#f3e6cf"/><path d="M36 18l4-6h40l4 6"/>'
    if kind == 'dessert': return '<rect x="38" y="30" width="44" height="22" rx="4" fill="#eef1f2"/>'
    return '<rect x="30" y="26" width="60" height="26" rx="5" fill="#eef1f2"/>'
SCALE = '<rect x="22" y="56" width="76" height="5" rx="2" fill="#fff3e0"/>'
def look(name):
    n = name.lower()
    if any(k in n for k in ('бульон', 'суп', 'борщ', 'солянка', 'рассольник')): return 'liquid'
    if any(k in n for k in ('тесто для лагмана', 'спагетти', 'макарон', 'лапша')): return 'noodle'
    if any(k in n for k in ('рис', 'плов', 'каша', 'перловка')): return 'rice'
    if any(k in n for k in ('салат', 'пекин')): return 'salad'
    if any(k in n for k in ('манты', 'пельмени', 'вареники', 'баодзы', 'орама', 'сырники')): return 'dumpling'
    if any(k in n for k in ('котлет', 'шницель', 'окорочок', 'грудка', 'наггетсы', 'пирог', 'тыква')): return 'cutlet'
    if any(k in n for k in ('фрикадель', 'тефтел', 'голубц', 'сосиска')): return 'ball'
    if any(k in n for k in ('соус', 'подлива', 'заправка', 'зажарка', 'молоко', 'сливки')): return 'sauce'
    if any(k in n for k in ('панини', 'хлеб')): return 'bread'
    if any(k in n for k in ('пахлава', 'чак', 'орешки', 'панна')): return 'dessert'
    return 'strips'
SOUPCOL = [('борщ', '#c43b2f'), ('солянк', '#c8562a'), ('горох', '#d9b23a'), ('чечевич', '#d9822b'), ('гриб', '#c9b18f'),
           ('сыр', '#e6c25a'), ('мексик', '#c9662f'), ('рассольник', '#d7c08a')]
def soupcol(n):
    for k, c in SOUPCOL:
        if k in n.lower(): return c
    return '#ead9a0'
def draw(kind_items, kind):
    """kind_items: список (look, name) уже лежащих в таре."""
    g = ''
    cx = 60
    for lk, nm in kind_items:
        if lk == 'liquid':
            g += f'<path d="M37 32h46l-3 20a3 3 0 0 1-3 2H43a3 3 0 0 1-3-2z" fill="{soupcol(nm)}" stroke="none" opacity=".85"/>' if kind == 'soup' else f'<rect x="33" y="33" width="54" height="17" rx="3" fill="{soupcol(nm)}" stroke="none" opacity=".8"/>'
        elif lk == 'noodle':
            g += '<path d="M36 40q4-6 8 0t8 0 8 0 8 0 8 0 8 0M36 45q4-6 8 0t8 0 8 0 8 0 8 0 8 0" stroke="#e2b84a" stroke-width="2"/>'
        elif lk == 'rice':
            g += '<path d="M38 48a22 12 0 0 1 44 0z" fill="#f6ead0"/><path d="M48 42h2M56 38h2M64 41h2M70 44h2M58 45h2" stroke-width="1"/>'
        elif lk == 'salad':
            g += '<g stroke="none"><circle cx="44" cy="42" r="3" fill="#7bb34a"/><circle cx="52" cy="38" r="3" fill="#d8443a"/><circle cx="60" cy="42" r="3" fill="#f2a33a"/><circle cx="68" cy="38" r="3" fill="#7bb34a"/><circle cx="76" cy="42" r="3" fill="#d8443a"/><circle cx="56" cy="46" r="3" fill="#f6e7b0"/><circle cx="70" cy="46" r="3" fill="#7bb34a"/></g>'
        elif lk == 'dumpling':
            g += '<g fill="#f7efdc"><ellipse cx="46" cy="42" rx="7" ry="5"/><ellipse cx="60" cy="40" rx="7" ry="5"/><ellipse cx="74" cy="42" rx="7" ry="5"/></g>'
        elif lk == 'cutlet':
            g += '<ellipse cx="56" cy="41" rx="15" ry="7" fill="#b9814f"/>'
        elif lk == 'ball':
            g += '<g fill="#a8714a" stroke="none"><circle cx="46" cy="42" r="4.5"/><circle cx="56" cy="39" r="4.5"/><circle cx="66" cy="42" r="4.5"/><circle cx="76" cy="39" r="4.5"/></g>'
        elif lk == 'sauce':
            g += '<path d="M38 44c8 4 36 4 44 0" stroke="#e9dcc6" stroke-width="3.2"/>'
        elif lk == 'bread':
            g += '<rect x="40" y="30" width="40" height="12" rx="5" fill="#e9c58c"/>'
        elif lk == 'dessert':
            g += '<path d="M48 48l12-12 12 12z" fill="#d9a35a"/>'
        elif lk == 'garnish':
            g += '<path d="M66 49a11 8 0 0 1 22 0z" fill="#fbf8f1"/><path d="M72 46h2M77 43h2M82 46h2" stroke-width="1"/>'
        else:
            g += '<g fill="#9a6a4f" stroke="none"><rect x="38" y="36" width="14" height="5" rx="2.5"/><rect x="52" y="33" width="14" height="5" rx="2.5"/><rect x="66" y="37" width="14" height="5" rx="2.5"/></g>'
    return g
def svg(body): return f'<svg viewBox="12 2 100 60" {SV}>{body}</svg>'
LID = '<path d="M28 18h64" stroke-width="2.4"/><path d="M34 14h52"/><rect x="74" y="44" width="20" height="10" rx="1.5" fill="#fff3e0"/><path d="M78 48h12M78 51h8" stroke-width="1"/>'
def tops(names):
    g = ''
    for n in names:
        n = n.lower()
        if 'кунжут' in n: g += '<g fill="#f4ecd8" stroke="#8a7d63" stroke-width=".5"><circle cx="50" cy="36" r="1.1"/><circle cx="58" cy="34" r="1.1"/><circle cx="66" cy="37" r="1.1"/><circle cx="74" cy="35" r="1.1"/></g>'
        elif 'лимон' in n: g += '<circle cx="68" cy="36" r="5" fill="#f6e27a"/><path d="M68 31v10M63 36h10" stroke-width=".8"/>'
        elif 'сухари' in n: g += '<g fill="#d9a35a" stroke="none"><rect x="46" y="33" width="4" height="4"/><rect x="58" y="31" width="4" height="4"/><rect x="70" y="34" width="4" height="4"/></g>'
        else: g += '<g fill="#4f9a3f" stroke="none"><circle cx="44" cy="34" r="1.4"/><circle cx="56" cy="31" r="1.4"/><circle cx="63" cy="36" r="1.4"/><circle cx="72" cy="33" r="1.4"/><circle cx="50" cy="38" r="1.4"/></g>'
    return g

# ---------- фото ----------
def trim(im):
    bg = Image.new(im.mode, im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).convert('L').point(lambda p: 255 if p > 12 else 0).getbbox()
    return im.crop(box) if box else im
def photo(it, i):
    src = None
    if it['name'] in DRIVE: src = drive_img(DRIVE[it['name']])
    if not src and it.get('photo') and it['name'] not in BADPHOTO: src = old_img(it)
    if not src: return None
    im = trim(Image.open(src).convert('RGB'))
    W, H = im.size; tr = 86 / 38
    # кадр вокруг центра тарелки: ширина 70% исходной, по высоте — пропорция кадра
    w = int(W * 0.70); h = int(w / tr)
    if h > H: h = H; w = int(h * tr)
    x = (W - w) // 2; y = max(0, min(H - h, int(H * 0.52 - h / 2)))
    p = f'{TMP}/img/{i:02d}.jpg'; im.crop((x, y, x + w, y + h)).resize((900, int(900 / tr))).save(p, quality=86)
    return p

# ---------- карточка ----------
def build(i, it, lang='ru'):
    KZ = lang == 'kk'
    name = it['name']; sec = it['sec']
    taras = [re.sub(r'(\d)мл', r'\1 мл', t.strip().replace(' 1 шт.', '')) for t in (it['tara'] or '').split(';') if t.strip() and 'не указана' not in t]
    tara = (it['tara'] or '').split(';')[0].strip()
    tara_txt = ' и '.join(taras)
    kind = 'bag' if 'Пакет' in tara else ('dessert' if 'десерт' in tara else ('soup' if sec == 'Супы' or '500' in tara else 'box'))
    hot = not (sec == 'Салаты' or name in COLD or kind == 'bag')
    comps = []
    for row in it['comp']:
        n, q = row[0], row[1]
        v, u = qty(q)
        comps.append({'n': nice(n), 'v': v, 'u': u, 'raw': q})
        if len(row) > 2 and row[2]: comps[-1]['cut'] = row[2]   # нарезка из исходной ТТК
    # сливки — смешаны на станции
    cream = [c for c in comps if 'сливки' in c['n'].lower()]
    note_cream = ''
    if cream and len(comps) > 1:
        c = cream[0]; k = comps.index(c)
        main0 = comps[k - 1] if k > 0 and comps[k - 1]['u'] in ('г', 'мл') else max([x for x in comps if x is not c and x['u'] in ('г', 'мл')], key=lambda x: x['v'])
        comps.remove(c)
        main0['sub'] = f"{main0['n']} {fmt(main0['v'], main0['u'])} + {c['n'].lower()} {fmt(c['v'], c['u'])}, смешаны и разогреты на станции"
        main0['sub_k'] = f"{kz(main0['n'])} {fmt(main0['v'], main0['u'])} + {kz(c['n']).lower()} {fmt(c['v'], c['u'])}, станцияда араластырылып, жылытылған"
        main0['n_k'] = re.sub(r'\s*ПФ$', '', kz(main0['n'])) + ' (кілегеймен)'
        main0['n'] = re.sub(r'\s*ПФ$', '', main0['n']) + ' со сливками'
        main0['v'] = main0['v'] + c['v']; main0['u'] = 'г'
        note_cream = 'Сливки на порцию отдельно не добавляем: они уже в смеси на станции. '
    seas = [c for c in comps if c['n'].lower().split()[0] in ('соль', 'перец', 'кристаллик')]
    if len(seas) > 1:
        names = ', '.join(c['n'].lower() for c in seas)
        tot = sum(c['v'] or 0 for c in seas)
        grp = {'n': names[:1].upper() + names[1:], 'v': seas[0]['v'], 'u': seas[0]['u'], 'raw': 'по ' + seas[0]['raw'], 'each': True, 'tot': tot}
        k = comps.index(seas[0]); comps = [c for c in comps if c not in seas]; comps.insert(k, grp)
    greens = [c for c in comps if any(g in c['n'].lower() for g in GREENS)]
    toppings = greens + [c for c in comps if any(k in c['n'].lower() for k in ('кунжут', 'лимон', 'сухари'))]
    body = [c for c in comps if c not in toppings]
    # вес порции
    grams, pcs, exact = 0, [], True
    for c in comps:
        if c in greens or c['v'] is None: continue
        if c.get('each'): grams += c['tot']
        elif c['u'] in ('г', 'мл'): grams += c['v']
        else:
            pw = piece_weight(c['n'])
            if pw: grams += pw * c['v']
            else: pcs.append((c['v'], short(c['n']))); exact = False
    pc_n = sum(v for v, _ in pcs)
    out = (fmt(grams, 'г') if grams else '') + ((' + ' if grams else '') + fmt(pc_n, 'шт.') if pcs else '')
    pcs_note = ('шт.: ' + ', '.join(n for _, n in pcs)) if pcs else ''
    # главный компонент
    def wt(c):
        if c['u'] in ('г', 'мл'): return c['v'] or 0
        return (piece_weight(c['n']) or 50) * (c['v'] or 1)
    broth = [c for c in body if 'бульон' in c['n'].lower()]
    solids = [c for c in body if c not in broth]
    main = max(solids or body, key=wt)
    extras = [c for c in solids if c is not main]
    garn = name in GARNISH and kind == 'box'
    # шаги
    steps = []; inside = []
    kn = lambda c: (c['n_k'][:1].lower() + c['n_k'][1:]) if c.get('n_k') else kzs(c['n'])
    q = lambda c: ('по ' if c.get('each') else '') + (fmt(c['v'], c['u']) if c['v'] is not None else c['raw'])
    def addstep(text, items, tg=None, last=False, top=None, k=''):
        body_svg = (SCALE if not last and kind != 'bag' else '') + cont(kind) + draw(items, kind) + (tops(top) if top else '') + (LID if last and kind != 'bag' else '') + (tag(86, 6, tg, 26 if len(tg) < 7 else 34) if tg else '')
        steps.append(((k or text) if KZ else text, svg(body_svg)))
    if kind == 'bag':
        addstep(f'Подготовить <b>{html.escape(tara_txt.lower())}</b>.', [], k=f'Дайында: <b>{html.escape(tara_txt.lower())}</b>.')
        bread = [c for c in body if look(c['n']) == 'bread']; fill = [c for c in body if c not in bread]
        if bread: inside.append(('bread', bread[0]['n']))
        sauce = [c for c in fill if 'соус' in c['n'].lower()]; rest = [c for c in fill if c not in sauce]
        if sauce: addstep(f'Нанести на <b>панини</b> <b>{q(sauce[0])}</b> {html.escape(short(sauce[0]["n"]))}.', inside + [('sauce', '')], q(sauce[0]), k=f'Паниниге жақ: <b>{html.escape(kn(sauce[0]))} — {q(sauce[0])}</b>.'); inside.append(('sauce', ''))
        if rest:
            addstep('Выложить: ' + ', '.join(f'<b>{html.escape(short(c["n"]))} {q(c)}</b>' for c in rest) + '.', inside + [(look(c['n']), c['n']) for c in rest], k='Сал: ' + ', '.join(f'<b>{html.escape(kn(c))} {q(c)}</b>' for c in rest) + '.')
            inside += [(look(c['n']), c['n']) for c in rest]
        addstep('Сложить сэндвич, упаковать в пакет, промаркировать.', inside, last=True, k='Сэндвичті жинап, пакетке салып, маркировка жаса.')
    else:
        if len(taras) > 1: addstep(f'Подготовить <b>{html.escape(tara_txt.lower())}</b>.', [], k=f'<b>{html.escape(tara_txt[:1].upper() + tara_txt[1:].lower())}</b> — дайындап қой.')
        elif tara_txt: addstep(f'Поставить <b>{html.escape(tara_txt.lower())}</b> на весы, обнулить.', [], '0 г', k=f'<b>{html.escape(tara_txt[:1].upper() + tara_txt[1:].lower())}</b> — таразыға қойып, нөлдеп ал.')
        hw = 'горячего ' if hot and look(main['n']) not in ('liquid',) else ''
        verb = 'Налить' if look(main['n']) == 'liquid' else 'Выложить'
        if main['u'] == 'шт.': hw = 'горячие ' if hot else ''
        inside.append((look(main['n']), main['n']))
        addstep(f'{verb} <b>{html.escape(short(main["n"]))} — {q(main)}</b>' + (' со станции' if 'sub' in main else '') + (' (горячее)' if hot else '') + '.', list(inside), q(main),
                k=('Құй' if verb == 'Налить' else 'Сал') + f': <b>{html.escape(kn(main))} — {q(main)}</b>' + (' (станциядан)' if 'sub' in main else '') + (' (ыстықтай)' if hot else '') + '.')
        if extras:
            for c in extras: inside.append((look(c['n']), c['n']))
            addstep('Добавить: ' + ', '.join(f'<b>{html.escape(short(c["n"]))} — {q(c)}</b>' for c in extras) + '.', list(inside), q(extras[0]) if len(extras) == 1 else None,
                    k='Үстіне қос: ' + ', '.join(f'<b>{html.escape(kn(c))} — {q(c)}</b>' for c in extras) + '.')
        if broth:
            inside.append(('liquid', broth[0]['n']))
            addstep(f'Залить <b>{html.escape(short(broth[0]["n"]))} — {q(broth[0])}</b> (горячий).', list(inside), q(broth[0]), k=f'Құй: <b>{html.escape(kn(broth[0]))} — {q(broth[0])}</b> (ыстық).')
        if garn:
            addstep(f'Если пробит <b>гарнир</b> — в этот же бокс рядом: рис <b>170 г</b> или макароны <b>130 г</b>.', list(inside) + [('garnish', '')], 'гарнир', k='<b>Гарнир</b> пробит болса — осы бокстың ішіне, қасына: күріш <b>170 г</b> не макарон <b>130 г</b>.')
        if toppings:
            tnames = ', '.join(f'<b>{html.escape(short(c["n"]))} — {q(c)}</b>' for c in toppings)
            ktn = ', '.join(f'<b>{html.escape(kn(c))} — {q(c)}</b>' for c in toppings)
            addstep(f'Посыпать: {tnames}. Закрыть, промаркировать.', list(inside), last=True, top=[c['n'] for c in toppings], k=f'Үстіне сеп: {ktn}. Жауып, маркировка жаса.')
        else:
            addstep('Закрыть крышкой, промаркировать.', list(inside), last=True, k='Қақпағын жауып, маркировка жаса.')
    while len(steps) > 4:   # сливаем первые два шага
        (t1, _), (t2, s2) = steps[0], steps[1]; steps[0:2] = [(t1 + ' ' + t2, s2)]
    # таблица состава
    rows = ''
    for c in [main] + [x for x in body if x is not main] + toppings:
        sb = c.get('sub_k' if KZ else 'sub'); sub = f'<small>{html.escape(sb)}</small>' if sb else ''
        if c.get('cut'): sub += f'<small class="cut">{html.escape(kz(c["cut"]) if KZ else c["cut"])}</small>'
        nm = (c.get('n_k') or kz(c['n'])) if KZ else c['n']
        rows += f'<tr><td>{html.escape(nm)}{sub}</td><td>{q(c)}</td></tr>'
    for t in taras: rows += f'<tr class="box"><td>{"Ыдыс" if KZ else "Тара"}: {html.escape(t)}</td><td>1 шт.</td></tr>'
    if garn: rows += ('<tr class="box"><td>Гарнир пробит болса: осы бокстың ішіне<small>піскен күріш ПФ 170 г · макарон перья ПФ 130 г</small></td><td>170 / 130 г</td></tr>' if KZ else
                      '<tr class="box"><td>Гарнир, если пробит: в этот же бокс<small>рис отварной ПФ 170 г · макароны перья ПФ 130 г</small></td><td>170 / 130 г</td></tr>')
    excl = ['тары'] + (['зелени'] if greens else []) + (['гарнира'] if garn else [])
    excl_t = 'без ' + (', '.join(excl[:-1]) + ' и ' + excl[-1] if len(excl) > 1 else excl[0])
    kex = ['ыдыс'] + (['көк'] if greens else []) + (['гарнир'] if garn else [])
    excl_k = (', '.join(kex[:-1]) + ' мен ' + kex[-1] if len(kex) > 1 else kex[0]) + ' есептелмейді'
    p = photo(it, i)
    if p:
        pnote = ('Гарнир на фото кладём, только если он пробит в заказе. ' if garn else '') + 'Фото — пример подачи: нормы только по карте.'
        knote = ('Суреттегі гарнирді тек заказда пробит болса ғана саламыз. ' if garn else '') + 'Сурет — қалай беретінің үлгісі, нормалар тек картада.'
        ph = f'<div class="ph"><img src="{p}" alt=""><b>{"Беру үлгісі" if KZ else "Эталон подачи"}</b><p>{knote if KZ else pnote}</p></div>'
    else:
        ph = ('<div class="ph"><div class="none">Тағамның суреті<br>кейін болады</div><p>Картадағы құрам мен қадамдар бойынша ғана жина.</p></div>' if KZ else
              '<div class="ph"><div class="none">Фото блюда<br>ожидается</div><p>Собирать строго по составу и шагам карты.</p></div>')
    ctrl = f'Выход — {out}' + (f' ({pcs_note})' if pcs_note and grams else '') + f' {excl_t}. ' + note_cream + ('Гарнир — в этот же бокс, только если пробит в заказе. ' if garn else '') + 'Нормы строго по карте iiko.'
    kctrl = f'Шығымы — {out}, {excl_k}. ' + ('Кілегейді порцияға бөлек қоспаймыз — ол станциядағы қоспада бар. ' if note_cream else '') + ('Гарнир осы бокска, тек заказда пробит болса ғана. ' if garn else '') + 'Нормалар — тек iiko картасы бойынша.'
    n = len(steps)
    stp = ''.join(f'<div class="st"><div class="h"><i>{k + 1}</i><div>{t}</div></div>{s}</div>' for k, (t, s) in enumerate(steps))
    LOGO = os.path.join(KB, 'assets', 'qasyq-logo.svg')
    doc = (HEAD + EXTRA_CSS + '</style></head><body>'
           f'<header><img src="file://{LOGO}" alt="QASYQ"><div class="t"><h1>{html.escape((kz(name) if KZ else name).upper())}</h1><div class="k">{"Беру картасы" if KZ else "Карта отдачи"} · {html.escape(((kz(it.get('cat') or SECNAME.get(sec, sec))) if KZ else (it.get('cat') or SECNAME.get(sec, sec))).lower())} · {it.get('date') and html.escape(it['date']) or DATE}</div></div><span class="tag">1 порция</span></header>'
           f'<main align="start">{ph}<div class="cmp{" dense" if len(comps) + bool(tara_txt) + garn > 5 else ""}"><h2>{"Бір порцияның құрамы" if KZ else "Состав одной порции"}</h2><table>{rows}</table>'
           f'<div class="out"><span>{"Порцияның шығымы" if KZ else "Выход порции"}<small>{excl_k if KZ else excl_t}{" · " + html.escape(pcs_note) if pcs_note and grams and not KZ else ""}</small></span><strong>{out}</strong></div></div></main>'
           f'<section class="steps n{n}">{stp}</section>'
           + (f'<section class="mth"><h3>{"ТТК бойынша дайындау" if KZ else "Приготовление по ТТК"}</h3>' + ''.join(f'<p><b>{html.escape(kz(n) if KZ else n)}:</b> {html.escape(kz(t) if KZ else t)}</p>' for n, t in it['method']) + '</section>' if it.get('method') else '') +
           f'<footer><b>{"Бақылау" if KZ else "Контроль"}</b><p>{html.escape(kctrl if KZ else ctrl)}</p></footer></body></html>')
    if KZ: doc = doc.replace(' шт.<', ' дана<').replace(' шт.)', ' дана)').replace('<html lang="ru">', '<html lang="kk">')
    return doc, {'name': name, 'exact': exact, 'photo': bool(p), 'garn': garn, 'out': out, 'steps': n, 'file': it['file'].replace('.pdf', '-kk.pdf') if KZ else it['file']}

ALL = False
async def render(jobs):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page(viewport={'width': 794, 'height': 559})
        res = []
        for i, doc, meta in jobs:
            hp = f'{TMP}/html/{i}.html'; open(hp, 'w').write(doc)
            await pg.goto('file://' + hp); await pg.wait_for_timeout(150)
            h = await pg.evaluate("(()=>{document.body.style.height='auto';return document.body.scrollHeight})()")
            z = 1.0
            if h > 559:
                z = max(0.68, 557 / h)
                await pg.evaluate(f"(()=>{{document.body.style.zoom={z};document.body.style.height=(148/{z})+'mm';document.body.style.width=(210/{z})+'mm'}})()")
                await pg.wait_for_timeout(80)
                h = await pg.evaluate("document.body.getBoundingClientRect().height*%s" % z)
            else:
                await pg.evaluate("document.body.style.height='148mm'")
            meta['zoom'] = round(z, 2)
            meta['html'] = await pg.content()
            pdf = os.path.join(KB, meta['file'])
            await pg.pdf(path=pdf, width='210mm', height='148mm', print_background=True)
            meta['overflow'] = h > 562; meta['pdf'] = pdf; res.append(meta)
        if ALL: await merge_all(pg, res)
        await b.close(); return res

# ---------- общий файл: все показанные карточки, по 2 на лист А4 ----------
CAT_FIXED = ['Горячее', 'Супы', 'Салаты', 'Завтраки и сэндвичи', 'Выпечка и десерты', 'Детское']
def shown_order():
    shown = [x for x in D if x.get('cat')]
    cats = sorted({x['cat'] for x in shown if x['cat'].startswith('Новые блюда')}) + [k for k in CAT_FIXED if any(x['cat'] == k for x in shown)]
    cats += sorted({x['cat'] for x in shown} - set(cats))
    return [x for k in cats for x in shown if x['cat'] == k]
async def merge_all(pg, res):
    """общий файл: все карточки страницы, по 2 на лист А4 (через браузер — надёжно открывается везде)"""
    order = [x['file'] for x in shown_order()]
    for suf in ('', '-kk'):
        by = {m['file']: m['html'] for m in res if m.get('html') and m['file'].endswith(suf + '.pdf') and (suf or not m['file'].endswith('-kk.pdf'))}
        docs = [by[f.replace('.pdf', suf + '.pdf')] for f in order if f.replace('.pdf', suf + '.pdf') in by]
        if not docs: continue
        fr = lambda d: f'<iframe srcdoc="{html.escape(d, quote=True)}"></iframe>'
        body = ''.join('<div class="p">' + fr(docs[k]) + ('<i></i>' + fr(docs[k + 1]) if k + 1 < len(docs) else '') + '</div>' for k in range(0, len(docs), 2))
        doc = ('<!doctype html><html><head><meta charset="utf-8"><style>@page{size:210mm 297mm;margin:0}*{margin:0}'
               '.p{width:210mm;height:297mm;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;break-after:page;overflow:hidden}'
               'iframe{border:0;width:210mm;height:148mm;display:block;flex:none}i{display:block;width:200mm;height:0;border-top:.3mm dashed #c8c3b8;margin:.25mm 0}</style></head><body>' + body + '</body></html>')
        hp = f'{TMP}/html/all{suf}.html'; open(hp, 'w').write(doc)
        await pg.set_viewport_size({'width': 794, 'height': 1123})
        await pg.goto('file://' + hp); await pg.wait_for_timeout(1500)
        out = os.path.join(KB, 'assets', 'iiko-current', 'photo-all' + suf + '.pdf')
        await pg.pdf(path=out, width='210mm', height='297mm', print_background=True)
        print('merged', len(docs), '->', out)

if __name__ == '__main__':
    import sys
    ALL = len(sys.argv) < 2   # общий файл собираем только при полной пересборке
    sel = [int(x) for x in sys.argv[1:]] or [i for i, x in enumerate(D) if x.get('cat')]   # по умолчанию — только карточки, которые показываем
    jobs = []
    for i in sel:
        doc, meta = build(i, D[i]); jobs.append((i, doc, meta))
        if os.environ.get('CARDS_KK', '1') == '1':
            doc, meta = build(i, D[i], 'kk'); jobs.append((f'{i}k', doc, meta))
    res = asyncio.run(render(jobs))
    for r in res: r.pop('html', None)
    json.dump(res, open(os.path.join(TMP, 'result.json'), 'w'), ensure_ascii=False, indent=1)
    for r in res: print(r['name'], '|', r['out'], '| exact' if r['exact'] else '| PCS', '| photo' if r['photo'] else '| nophoto', '| OVERFLOW' if r['overflow'] else '', r.get('zoom'))
