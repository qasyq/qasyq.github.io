const labels={ready:'Готово к вводу',cost:'Доработать себестоимость',missing:'Нужны данные'};
const descriptions={ready:'Цена при COGS 40% — до 1 000 ₸ включительно. Ориентировочные закупочные цены отмечены в карточках.',cost:'Рецептура рассчитана, но цена при COGS 40% превышает порог.',missing:'Не хватает выхода, состава или подтверждённой цены.'};
const esc=s=>String(s??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=v=>v==null||v===''?'—':new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2}).format(v)+' ₸';
const price=d=>d.price40??(d.cost!=null?Math.ceil(d.cost/0.4/10)*10:null);
const qty=(n,u)=>[n??'—',u||''].join(' ').trim();
let dishes=[];
const categories=['Подарочные блюда','Супы','Горячее','Завтраки','Десерты','Салаты','Детское','Закуски и выпечка','Гарниры'];
let activeCategory=null;
const photos={'Салат Рубин':'salat-rubin.jpg','Салат Пекин':'salat-pekin.png','Куриная грудка с ореховым соусом':'chicken-cashew.png','Мексиканский суп':'mexican-soup.png','Дапанжи':'dapanji.png','Спагетти Альфредо':'alfredo.png'};
const yieldText=d=>!d.yield||['Не сверен','Не подтверждён','None'].includes(d.yield)?'Выход готовой порции не подтверждён':d.yield;
function card(d,s){return `<button class="card" data-id="${esc(d.id)}">${photos[d.name]?`<img class="card-photo" src="photos/${photos[d.name]}" alt="Фото: ${esc(d.name)}" loading="lazy">`:''}<div class="card-top"><h3>${esc(d.name)}</h3><span class="arrow">↗</span></div><p>${esc(d.description)}</p>${s==='missing'&&d.reason?`<div class="card-issue">Уточнить: ${esc(d.reason)}</div>`:''}<div class="card-foot"><span>${esc(yieldText(d))}</span><span class="card-prices"><span>${d.cost==null&&d.knownCost!=null?'Учтено от':'Себес'} <b>${d.status==='missing'&&d.cost!=null?'≈ ':''}${fmt(d.cost??d.knownCost)}</b></span><span>Цена 40% <b class="${s==='missing'?'unknown':''}">${d.status==='missing'&&price(d)!=null?'≈ ':''}${fmt(price(d))}</b></span></span></div></button>`}
function render(){
 document.querySelector('#categoryHome').hidden=!!activeCategory;
 document.querySelector('#detailView').hidden=!activeCategory;
 document.querySelector('#categories').innerHTML=categories.map(c=>{const list=dishes.filter(d=>d.category===c);return `<button type="button" class="category-tile" data-category="${esc(c)}"><span class="tile-eyebrow">РАЗДЕЛ / ${list.length} ПОЗИЦИЙ</span><strong>${esc(c)}</strong><span class="tile-total">Всего <b>${list.length}</b></span><span class="tile-status ready"><i></i>Готово к вводу <b>${list.filter(d=>d.status==='ready').length}</b></span><span class="tile-status cost"><i></i>Доработать себес <b>${list.filter(d=>d.status==='cost').length}</b></span><span class="tile-status missing"><i></i>Уточнить ТТК / цены <b>${list.filter(d=>d.status==='missing').length}</b></span>${c==='Детское'&&!list.length?'<small>Действующее детское меню сюда не дублируем.</small>':''}<span class="tile-arrow">Открыть раздел ↗</span></button>`}).join('');
 document.querySelectorAll('.category-tile').forEach(el=>el.addEventListener('click',()=>{activeCategory=el.dataset.category;render();window.scrollTo(0,0)}));
 if(!activeCategory)return;
 document.querySelector('#categoryTitle').textContent=activeCategory;
 document.querySelector('#categorySubtitle').textContent=`${dishes.filter(d=>d.category===activeCategory).length} позиций · три статуса отработки`;
 const fresh=dishes.filter(d=>d.category===activeCategory&&d.updated==='07.12.2026'&&d.status!=='missing');
 document.querySelector('#recent').innerHTML=fresh.length?`<span>ПЕРЕСЧИТАНО 07.12 · ${fresh.length} из ${dishes.filter(d=>d.category===activeCategory).length}</span>`:'';
 document.querySelectorAll('#recent button').forEach(el=>el.addEventListener('click',()=>openDish(dishes.find(d=>d.id===el.dataset.id))));
 const q=document.querySelector('#search').value.trim().toLowerCase();
 const filtered=dishes.filter(d=>d.category===activeCategory&&[d.name,d.description,...(d.ingredients||[]).map(x=>x.name)].join(' ').toLowerCase().includes(q));
 document.querySelector('#stats').innerHTML=['ready','cost','missing'].map(s=>`<div class="stat ${s}"><i></i><b>${filtered.filter(d=>d.status===s).length}</b><span>${esc(labels[s])}</span></div>`).join('');
 document.querySelector('#board').innerHTML=['ready','cost','missing'].map((s,i)=>{
   const list=filtered.filter(d=>d.status===s);
   const groups=list.length?`<div class="cards">${list.map(d=>card(d,s)).join('')}</div>`:'';
   const empty=activeCategory==='Детское'?'Детское меню уже в работе; в реестр новых отработок оно не включено.':'В этом статусе позиций нет.';
   return `<section class="lane ${s}"><div class="lane-head"><div class="kicker"><span>0${i+1} / ${s==='ready'?'ЗАПУСК':s==='cost'?'ЭКОНОМИКА':'ОТРАБОТКА'}</span><span>${list.length} ПОЗИЦИЙ</span></div><h2>${esc(labels[s])}</h2><p>${esc(descriptions[s])}</p></div>${groups||`<div class="empty">${empty}</div>`}</section>`;
 }).join('');
 document.querySelectorAll('.card').forEach(el=>el.addEventListener('click',()=>openDish(dishes.find(d=>d.id===el.dataset.id))));
}
function table(headers,rows){return `<div class="table-wrap"><table><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`}
function openDish(d){
 if(!d)return;
 document.querySelector('#modalStatus').textContent=labels[d.status];document.querySelector('#modalStatus').className='modal-status '+d.status;
 document.querySelector('#modalTitle').textContent=d.name;document.querySelector('#modalDescription').textContent=d.description||'';
 const cities=d.cities?Object.entries(d.cities).map(([n,v])=>`<span>${esc(n)}: <b>${v==null&&d.knownCities?.[n]!=null?'учтено от '+fmt(d.knownCities[n]):fmt(v)}</b></span>`).join(' · '):'';
 const summary=`<div class="summary-grid"><div class="metric"><span>ВЫХОД ПОРЦИИ</span><b>${esc(yieldText(d))}</b></div><div class="metric"><span>${d.cost==null&&d.knownCost!=null?'УЧТЁННЫЙ МИНИМУМ':'СЕБЕСТОИМОСТЬ'}</span><b>${fmt(d.cost??d.knownCost)}</b><small>${esc(d.city||'')}</small></div><div class="metric"><span>ПРОДАЖА · COGS 40%</span><b>${d.status==='missing'&&price(d)!=null?'≈ ':''}${fmt(price(d))}</b><small>${d.status==='missing'?'Ориентир, не утверждено':'Предлагаемая цена'}</small></div></div>`;
 let serving=d.serving?.length?table(['Компонент / ПФ','На порцию','Актау','Костанай','Усть-Каменогорск'],d.serving.map(x=>[`<b>${esc(x.name)}</b>`,esc(qty(x.qty,x.unit)),fmt(x.costs?.['Актау']),fmt(x.costs?.['Костанай']),fmt(x.costs?.['Усть-Каменогорск'])])):'<p class="subnote">Отдельная карта сборки на порцию не найдена в доступном источнике. Ниже — сырьевой расчёт по закупочному брутто.</p>';
 const pfs=(d.pfs||[]).map((p,i)=>`<details class="pf" ${i===0?'open':''}><summary>${esc(p.name)} <span>ПАРТИЯ · ${esc(p.yield||'выход не указан')}　⌄</span></summary><div class="pf-content">${p.ingredients?.length?(p.ingredients.some(x=>x.costs)?table(['Сырьё / вложенный ПФ','На 100 порций','Актау','Костанай','Усть-Каменогорск'],p.ingredients.map(x=>[`<b>${esc(x.name)}</b>`,esc(qty(x.qty,x.unit)),fmt(x.costs?.['Актау']),fmt(x.costs?.['Костанай']),fmt(x.costs?.['Усть-Каменогорск'])])):table(['Сырьё / вложенный ПФ','На 100 порций','Стоимость партии¹'],p.ingredients.map(x=>[`<b>${esc(x.name)}</b>`,esc(qty(x.qty,x.unit)),fmt(x.cost)]))):'<p class="subnote">Состав ПФ не найден.</p>'}${p.totals?`<div class="tech"><b>Стоимость партии без упаковки:</b> ${Object.entries(p.totals).map(([c,v])=>esc(c)+": "+fmt(v)).join(" · ")}</div>`:""}${p.batchCost17!=null?`<div class="tech"><b>Стоимость партии по расчёту 17.11:</b> ${fmt(p.batchCost17)}</div>`:p.batchCost!=null?`<div class="tech"><b>Итого сырьё по закупке 25.11:</b> ${fmt(p.batchCost)}</div>`:''}${p.tech?`<div class="tech"><b>Технология:</b> ${esc(p.tech)}</div>`:''}</div></details>`).join('')||'<p class="subnote">ПФ на 100 порций отсутствует: нужно получить исходную отработку.</p>';
 const raw=d.ingredients?.length?((d.perPortion||d.sourceFileIndex)?`<h3 class="section-head">Состав · на порцию</h3><p class="subnote">Стоимость компонентов по городам с раскрытием действующих ПФ и их выходов. Прочерк означает недостающую цену, а не ноль.</p>${table(['Ингредиент / ПФ','Закладка','Актау','Костанай','Усть-Каменогорск'],d.ingredients.map(x=>[esc(x.name),esc(x.qty),fmt(x.costs?.['Актау']),fmt(x.costs?.['Костанай']),fmt(x.costs?.['Усть-Каменогорск'])]))}`:`<h3 class="section-head">Закупочное сырьё · на порцию</h3><p class="subnote">Раскрытые ПФ, включая учтённые в источнике зачистку и отходы. Для старой сводки показан город максимальной себестоимости.</p>${table(['Ингредиент','Брутто','Цена единицы','Доля в порции'],d.ingredients.map(x=>[esc(x.name),esc(x.qty),fmt(x.unitPrice),fmt(x.cost)]))}`):'';
 const warn=d.reason&&d.status==='missing'?`<div class="warning"><b>Что именно нужно закрыть:</b> ${esc(d.reason)}</div>`:d.reason?`<div class="warning"><b>Задача по цене:</b> ${esc(d.reason)}</div>`:'';
 const note=d.costNote|| (d.id==='dish-chebureki-beef-2711'?'¹ Стоимость ингредиентов ПФ показана для партии на 100 порций по закупкам Костаная до 25.11. Вложенный фарш раскрыт по действующей ТТК iiko, включая отходы говядины и куриного бедра. Упаковка и расход масла пока условны.':d.pfs?.some(x=>x.name==='Сырьевой разбор по закупке')?'Сырьё партии ×100 — арифметический ориентир, не утверждённый производственный выход ПФ.':'¹ Стоимость строк сырья — закупки по 25.11, если цена найдена; стоимость блюда и партии ПФ — отдельный расчёт 17.11. Эти снимки не складываются между собой.');
 document.querySelector('#modalBody').innerHTML=`<div class="modal-inner">${photos[d.name]?`<figure class="dish-photo"><img src="photos/${photos[d.name]}" alt="Фото блюда ${esc(d.name)}"><figcaption>Фото из переданной папки блюд${d.name==='Куриная грудка с ореховым соусом'?' · на фото подача с рисом, гарнир рассчитывается отдельно':''}</figcaption></figure>`:''}${summary}${warn}${cities?`<p class="subnote" style="margin:13px 0 0">Себестоимость по городам: ${cities}</p>`:''}<h3 class="section-head">01 / Отдача одной порции</h3>${serving}${d.tech?`<div class="tech"><b>Сборка и подача:</b> ${esc(d.tech)}</div>`:''}<h3 class="section-head">02 / ПФ на 100 порций</h3><p class="subnote">Открывайте ПФ, чтобы увидеть сырьё, закладку и технологию. Вложенные ПФ уже входят в себестоимость блюда. Их не нужно прибавлять повторно.</p>${pfs}${raw}<div class="source"><b>Источник:</b> ${esc(d.source)} · Обновлено ${esc(d.updated)}.${note?' '+esc(note):''}<br>Цену при COGS 40% считаем по максимальной себестоимости целой порции и округляем вверх до 10 ₸.</div></div>`;
 const dlg=document.querySelector('#dishDialog');dlg.showModal();dlg.scrollTop=0;
}
document.querySelector('#closeDialog').onclick=()=>document.querySelector('#dishDialog').close();
document.querySelector('#backToCategory').onclick=()=>document.querySelector('#dishDialog').close();
document.querySelector('#backToCategories').onclick=()=>{activeCategory=null;document.querySelector('#search').value='';render();window.scrollTo(0,0)};
document.querySelector('#dishDialog').addEventListener('click',e=>{if(e.target.id==='dishDialog')e.target.close()});
document.querySelector('#search').addEventListener('input',render);
document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();document.querySelector('#search').focus()}});
fetch('data.json?v=15',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('data');return r.json()}).then(data=>{dishes=data;render()}).catch(()=>{document.querySelector('#categories').innerHTML='<div class="warning">Не удалось загрузить реестр. Обновите страницу.</div>'});
if ('serviceWorker' in navigator) window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(()=>{}));
let installPrompt;
const installButton=document.querySelector('#installApp');
window.addEventListener('beforeinstallprompt',event=>{event.preventDefault();installPrompt=event;installButton.hidden=false});
installButton.addEventListener('click',async()=>{if(!installPrompt)return;installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;installButton.hidden=true});
window.addEventListener('appinstalled',()=>{installPrompt=null;installButton.hidden=true});
