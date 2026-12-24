/* QASYQ · переключатель РУС / ҚАЗ. Переводит текст страницы по словарю /i18n/kk.json.
   Ключ словаря — русская фраза, где числа заменены на #. В казахском значении # подставляются по порядку,
   {1} {2} … — по номеру числа в русской фразе. */
(function () {
  var KEY = 'qasyq-lang', BASE = '{{BASE}}', DICT = null, lang = 'ru', busy = false;
  try { lang = localStorage.getItem(KEY) || ''; } catch (e) {}
  if (!lang) lang = (navigator.languages || [navigator.language || '']).some(function (l) { return /^kk/i.test(l); }) ? 'kk' : 'ru';
  var touched = new Set(), ATTRS = ['placeholder', 'aria-label', 'title', 'alt'];
  var CY = /[А-Яа-яЁё]/, NUM = /\d+/g, SKIP = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1, CODE: 1 };

  function tr(s) {
    if (!s || !CY.test(s)) return null;
    var m = s.match(/^(\s*(?:[·—]\s+)?)([\s\S]*?)((?:\s+[·—])?\s*)$/), core = m[2];
    if (!core || !CY.test(core)) return null;
    var out = look(core);
    if (out == null && core.length <= 400) {
      var parts = core.split(/(\s+[—·]\s+|\s*\n\s*)/);
      if (parts.length > 1) {
        var any = false;
        out = parts.map(function (p, i) { if (i % 2) return p; var t = look(p); if (t != null) any = true; return t == null ? p : t; }).join('');
        if (!any) out = null;
      }
    }
    return out == null ? null : m[1] + out + m[3];
  }
  function look(s) {
    if (DICT[s] != null) return DICT[s];
    var nums = s.match(NUM); if (!nums) return null;
    var k = DICT[s.replace(NUM, '#')]; if (k == null) return null;
    var i = 0;
    return k.replace(/\{(\d)\}|#/g, function (all, n) { return n ? (nums[n - 1] || '') : (nums[i++] || ''); });
  }
  function doNode(n) {
    if (n.nodeType === 3) {
      if (n.__ru == null) { var t = tr(n.nodeValue); if (t == null) return; n.__ru = n.nodeValue; n.__kk = t; touched.add(n); }
      else if (n.nodeValue !== n.__kk && n.nodeValue !== n.__ru) { n.__ru = null; return doNode(n); }
      if (n.nodeValue !== n.__kk) n.nodeValue = n.__kk;
      return;
    }
    if (n.nodeType !== 1 || SKIP[n.tagName] || (n.closest && n.closest('[data-noi18n]'))) return;
    for (var a = 0; a < ATTRS.length; a++) {
      var v = n.getAttribute(ATTRS[a]); if (!v) continue;
      var store = n.__ruA || (n.__ruA = {});
      if (store[ATTRS[a]] != null && v === store[ATTRS[a] + '_kk']) continue;
      var t2 = tr(v); if (t2 == null) continue;
      store[ATTRS[a]] = v; store[ATTRS[a] + '_kk'] = t2; touched.add(n); n.setAttribute(ATTRS[a], t2);
    }
    if ((n.tagName === 'INPUT') && /^(button|submit)$/i.test(n.type) && n.value) {
      var t3 = tr(n.value); if (t3 != null) { (n.__ruA || (n.__ruA = {})).value = n.value; touched.add(n); n.value = t3; }
    }
    for (var c = n.firstChild; c; c = c.nextSibling) doNode(c);
  }
  function restore() {
    touched.forEach(function (n) {
      if (n.nodeType === 3) { if (n.__ru != null) n.nodeValue = n.__ru; n.__ru = null; }
      else if (n.__ruA) { for (var k in n.__ruA) { if (/_kk$/.test(k)) continue; if (k === 'value') n.value = n.__ruA[k]; else n.setAttribute(k, n.__ruA[k]); } n.__ruA = null; }
    });
    touched.clear();
  }
  function translateAll() { if (lang === 'kk' && DICT) { busy = true; doNode(document.documentElement); busy = false; } document.documentElement.classList.remove('qp-wait'); }
  var mo = new MutationObserver(function (recs) {
    if (busy || lang !== 'kk' || !DICT) return;
    busy = true;
    recs.forEach(function (r) {
      if (r.type === 'characterData') doNode(r.target);
      else if (r.type === 'attributes') doNode(r.target);
      else r.addedNodes.forEach(doNode);
    });
    busy = false;
  });
  function load() {
    if (DICT) return Promise.resolve();
    return fetch(BASE + '/i18n/kk.json').then(function (r) { return r.json(); }).then(function (d) { DICT = d; }).catch(function () { DICT = {}; });
  }
  function set(l) {
    lang = l; try { localStorage.setItem(KEY, l); } catch (e) {}
    document.documentElement.lang = l === 'kk' ? 'kk' : 'ru';
    paint();
    if (l === 'kk') load().then(translateAll); else restore();
  }
  function paint() {
    document.querySelectorAll('.qp-lang button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.l === lang)); });
  }
  function ui() {
    var bar = document.querySelector('[data-lang-slot]') || document.querySelector('.qp-bar'); if (!bar || bar.querySelector('.qp-lang')) return;
    var w = document.createElement('div'); w.className = 'qp-lang'; w.setAttribute('data-noi18n', ''); w.setAttribute('role', 'group'); w.setAttribute('aria-label', 'Тіл / Язык');
    w.innerHTML = '<button type="button" data-l="ru">РУС</button><button type="button" data-l="kk">ҚАЗ</button>';
    w.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) set(b.dataset.l); });
    bar.appendChild(w); paint(); refreshBtn();
  }
  // кнопка «Обновить»: берём страницу из сети мимо кэша и перезагружаем
  function refreshBtn() {
    var bar = document.querySelector('.qp-bar'); if (!bar || bar.querySelector('.qp-rf')) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'qp-rf'; b.title = 'Обновить'; b.setAttribute('aria-label', 'Обновить');
    b.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.34-5.66"/><path d="M20 4v5h-5"/></svg>';
    b.addEventListener('click', function () {
      if (b.classList.contains('on')) return; b.classList.add('on');
      var go = function () { location.reload(); };
      var t = setTimeout(go, 8000);
      var jobs = [fetch(location.href, { cache: 'reload' }).catch(function () {})];
      if (navigator.serviceWorker && navigator.serviceWorker.getRegistration) jobs.push(navigator.serviceWorker.getRegistration().then(function (r) { return r && r.update(); }).catch(function () {}));
      Promise.all(jobs).then(function () { clearTimeout(t); go(); });
    });
    var lg = bar.querySelector('.qp-lang'); bar.insertBefore(b, lg || null);
    if (!document.getElementById('qp-rf-css')) { var st = document.createElement('style'); st.id = 'qp-rf-css';
      st.textContent = '.qp-rf{margin-left:auto;flex:none;display:inline-grid;place-items:center;width:36px;height:34px;border:1px solid #555;border-radius:9px;background:transparent;color:#d6d6cf;cursor:pointer;padding:0}.qp-rf:hover{color:#fff;border-color:#888}.qp-rf:focus-visible{outline:3px solid #F57C00;outline-offset:2px}.qp-rf~.qp-lang{margin-left:8px}.qp-rf.on svg{animation:qprf .8s linear infinite}@keyframes qprf{to{transform:rotate(360deg)}}';
      document.head.appendChild(st); }
  }
  window.qasyqLang = { get: function () { return lang; }, set: set, t: function (s) { return lang === 'kk' && DICT ? (tr(s) || s) : s; } };
  function start() {
    ui();
    mo.observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
    if (lang === 'kk') { document.documentElement.lang = 'kk'; load().then(translateAll); setTimeout(function () { document.documentElement.classList.remove('qp-wait'); }, 1500); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
