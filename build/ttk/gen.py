import json,re,datetime as dt,collections,sys
TODAY=dt.date(2026,12,24).isoformat()
A=json.load(open('assembly_charts.json'));P=json.load(open('products.json'));P=P if isinstance(P,list) else P.get('response',P)
pm={p['id']:p for p in P}
U={'cd19b5ea':'шт','6040d92d':'порц','7ba81c3a':'кг','69859c74':'л','d444d0d1':'шт'}
unit=lambda p:U.get((p.get('mainUnit') or '')[:8],'')
# active chart per product
ch=collections.defaultdict(list)
for c in A['assemblyCharts']:
    if c['dateFrom'][:10]<=TODAY and (not c.get('dateTo') or c['dateTo'][:10]>TODAY): ch[c['assembledProductId']].append(c)
def chart(pid):
    L=ch.get(pid)
    if not L: return None
    L.sort(key=lambda c:(c['dateFrom'],-len((c.get('effectiveDirectWriteoffStoreSpecification') or {}).get('departments') or [])))
    return L[-1]
# current dishes
S=json.load(open('sales7.json'))
rot=open('/home/claude/rot/index.html').read();body=rot[rot.find('WEEKS=['):]
body=body[:body.find('\n];')]
OUT=set();INN=[]
norm=lambda x:re.sub(r'\s+',' ',re.sub(r'[«»"\-–.,]',' ',x.lower().replace('ё','е'))).strip()
for wk in re.split(r"\n \{n:",body)[1:]:
    m=re.search(r"from:'(\d{4}-\d\d-\d\d)'",wk)
    if not m or m.group(1)>TODAY: continue
    OUT|={norm(o) for o in re.findall(r"out:'([^']+)'",wk)}
    INN+=[o.strip() for o in re.findall(r"inn:'([^']+)'",wk)]
CAT={'#     Горячие блюда':'Горячие блюда','#     Супы':'Супы','#     Салаты':'Салаты','#     Завтраки':'Завтраки','#     Детское меню':'Детское меню','#     Сэндвичи':'Сэндвичи','#     Гарниры':'Гарниры','ГАРНИР':'Гарниры','Новые':'Новые блюда','Актау':'Десерты','Костанай':'Десерты','УК':'Десерты'}
dishes={}
for r in S['rows']:
    g=CAT.get(r['group']);n=r['dish'].strip()
    if not g or norm(n) in OUT or re.sub(r'^салат ','',norm(n)) in OUT or n.lower() in ('без гарнира',) : continue
    if float(r['portions'])<5 and g!='Новые блюда': continue
    if r['dish_id'] in pm and r['dish_id'] not in dishes: dishes[r['dish_id']]=g
byname={}
for p in P:
    if p['type']=='DISH' and not p.get('deleted'): byname.setdefault(p['name'].strip().lower(),p['id'])
missing_inn=[]
for n in INN:
    pid=byname.get(n.lower())
    if pid and pid not in dishes: dishes[pid]='Новые блюда'
    elif not pid: missing_inn.append(n)
# new dishes group -> real category guess
for pid,g in list(dishes.items()):
    if g=='Новые блюда':
        low=pm[pid]['name'].lower()
        dishes[pid]='Супы' if re.search('суп|борщ',low) else 'Салаты' if 'салат' in low else 'Десерты' if re.search('панна|котта|десерт',low) else 'Горячие блюда'
# walk
WS=json.load(open('wsmap.json'))
PACK=re.compile(r'бокс|контейнер|крышк|пакет|стакан|ложк|вилк|прибор|салфетк|соусник|ланч|упаков|плёнк|пленк|этикет|наклейк',re.I)
cards={};miss=[]
def walk(pid,depth=0):
    if pid in cards or depth>8: return
    c=chart(pid);p=pm.get(pid)
    if not c or not p: miss.append(p['name'] if p else pid); return
    items=[]
    for it in sorted(c['items'],key=lambda i:i.get('sortWeight',0)):
        q=pm.get(it['productId'])
        if not q: continue
        sub=q['type'] in ('PREPARED','DISH') and chart(q['id']) is not None
        items.append({'id':q['id'] if sub else None,'n':q['name'].strip(),'u':unit(q),'b':round(it['amountIn'],4),'o':round(it['amountOut'],4),'t':q['type']})
        if sub: walk(q['id'],depth+1)
    cards[pid]={'id':pid,'n':p['name'].strip(),'t':p['type'],'u':unit(p),'out':c['assembledAmount'],'from':c['dateFrom'][:10],'num':p.get('num') or '','items':items}
for pid in dishes: walk(pid)
# classify
def ws_of(n):
    l=n.lower()
    if l in WS and WS[l]!='dk': return WS[l]
    if re.search(r'тесто|пельмен|мант|варени|орама|баодз|самс|чебурек|пирог|лепк',l): return 'molding'
    if re.search(r'кубик|соломк|брус|ломтик|слайс|кольц|полукольц|нарез|тёрк|терк|шинк|долька|четверт',l): return 'cutting'
    if re.search(r'фарш|котлет|фрикадел|тефтел|наггетс|шницел|маринов|зачищ|филе|мякоть|бедро|грудк|крыл|окороч|говяд|курин|мяс',l) and not re.search('соус|суп|отварн',l): return 'meat'
    if re.search(r'салат|заправк|соус для сэндвич|морковь по.корейск',l): return 'salads'
    return 'hot'
CUT=re.compile(r'кубик|соломк|брус|ломтик|слайс|кольц|нарез|тёрк|терк|шинк|долька|дольк|четверт|рубленн|измельч|пёрышк|перышк|шашк|половин|1/4',re.I)
SALT=re.compile(r'^(соль|вода|вода питьевая|перец черный молотый)$',re.I)
for pid,c in cards.items():
    if c['t']=='DISH': c['cat']=dishes.get(pid,'Гарниры');continue
    main=[i for i in c['items'] if not SALT.match(i['n'])]
    raw=[i for i in main if i['t']=='GOODS']
    if len(main)==1 and c['u']==main[0]['u'] and main[0]['b']>0:
        c['mono']=1; c['loss']=round((1-c['out']/main[0]['b'])*100,1) if c['out'] else None
        c['ws']='cut' if CUT.search(c['n']) else 'raw'
    else:
        c['ws']=ws_of(c['n'])
        if c['ws']=='cutting': c['ws']='cut'
# ПФ, которые идут только в салаты/сэндвичи (или в салатные ПФ) — салатный цех
par=collections.defaultdict(set)
for k,c in cards.items():
    for i in c['items']:
        if i['id']: par[i['id']].add(k)
COLD={'Салаты','Сэндвичи'}
for _ in range(4):
    for k,c in cards.items():
        if c.get('cat') or c.get('mono') or c.get('ws')=='salads': continue
        ps=par.get(k)
        if ps and all((cards[p].get('cat') in COLD) or cards[p].get('ws')=='salads' for p in ps): c['ws']='salads'
# ручные изменения, пока их нет в iiko (overrides.json): применяются, если карта iiko старше даты изменения
import os
OV=json.load(open('overrides.json')) if os.path.exists('overrides.json') else {}
for pid,o in OV.items():
    c=cards.get(pid)
    if not c or c['from']>=o['from']: continue
    for it in c['items']:
        if it['id'] in o.get('set',{}) or it['n'] in o.get('set',{}):
            v=o['set'].get(it['id']) or o['set'].get(it['n']);it['b']=it['o']=v
    if o.get('add'):
        k=next((i for i,it in enumerate(c['items']) if it['id']==o.get('add_after')),len(c['items'])-1)
        c['items'][k+1:k+1]=o['add']
    c['from']=o['from'];c['note']=o.get('note','')
    if 'loss' in o: c['loss']=o['loss']
    if o.get('remove'): c['items']=[it for it in c['items'] if it['n'] not in o['remove']]
    if 'out' in o: c['out']=o['out']
json.dump({'date':TODAY,'cards':cards,'dishes':list(dishes)},open('ttk.json','w'),ensure_ascii=False,separators=(',',':'))
cnt=collections.Counter(c.get('cat') or c.get('ws') for c in cards.values())
print(len(dishes),len(cards),cnt,'\nmissing charts:',sorted(set(miss)),'\nmissing inn:',missing_inn)
