const button=document.querySelector('#kb-install');
let request;
const standalone=matchMedia('(display-mode: standalone)');
function sync(){button.hidden=standalone.matches||navigator.standalone===true}
sync();standalone.addEventListener('change',sync);
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();request=e});
window.addEventListener('appinstalled',()=>{request=null;button.hidden=true});
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/kb-sw.js').catch(()=>{});
button.onclick=async()=>{
 if(request){const p=request;request=null;try{await p.prompt();await p.userChoice;return}catch{}}
 const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
 const d=document.createElement('dialog');d.setAttribute('aria-label','Установка базы знаний');d.innerHTML='<h2>Установить базу знаний</h2><p></p><button type="button">Понятно</button>';d.querySelector('p').textContent=ios?'Откройте базу в Safari. Нажмите «Поделиться» → «На экран Домой» → «Добавить».':'Откройте меню браузера и выберите «Установить приложение» или «Добавить на главный экран». Если пункта нет, откройте сайт напрямую в Chrome или Edge.';d.className='kb-help';document.body.append(d);d.querySelector('button').onclick=()=>d.close();d.onclose=()=>{d.remove();button.focus()};d.showModal()
};
