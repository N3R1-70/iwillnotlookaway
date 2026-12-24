/* tipi.js — filtri per tipo nelle pagine degli argomenti ed elenco delle Analisi (v263).
   Senza JavaScript restano le schede e i contatori di sempre. Nessuna dipendenza, nessuna richiesta di rete. */
(function () {
  'use strict';
  var T = {"it": {"cerca": "Cerca nei titoli", "paesi": "Tutti i Paesi e i temi", "mesi": "Tutti i mesi", "conta": "Analisi: %n", "togli": "Togli i filtri", "altri": "Mostra altri", "niente": "Nessuna analisi con questi filtri. Prova a toglierne uno.", "serie": "Serie · %n analisi", "tutti": "Tutti", "tipo": "Mostra solo un tipo", "sep": ", ", "ca": "Attualità", "an": "Analisi", "op": "Opinioni", "ma": "Manifesti"}, "en": {"cerca": "Search the titles", "paesi": "All countries and topics", "mesi": "All months", "conta": "Analyses: %n", "togli": "Clear filters", "altri": "Show more", "niente": "No analysis matches these filters. Try removing one.", "serie": "Series · %n analyses", "tutti": "All", "tipo": "Show one type only", "sep": ", ", "ca": "Current Affairs", "an": "Analysis", "op": "Opinions", "ma": "Manifestos"}, "fr": {"cerca": "Chercher dans les titres", "paesi": "Tous les pays et sujets", "mesi": "Tous les mois", "conta": "Analyses : %n", "togli": "Effacer les filtres", "altri": "Afficher plus", "niente": "Aucune analyse avec ces filtres. Essayez d’en retirer un.", "serie": "Série · %n analyses", "tutti": "Tous", "tipo": "Afficher un seul type", "sep": ", ", "ca": "Actualités", "an": "Analyses", "op": "Opinions", "ma": "Manifestes"}, "de": {"cerca": "In den Titeln suchen", "paesi": "Alle Länder und Themen", "mesi": "Alle Monate", "conta": "Analysen: %n", "togli": "Filter entfernen", "altri": "Mehr anzeigen", "niente": "Keine Analyse mit diesen Filtern. Entfernen Sie einen davon.", "serie": "Serie · %n Analysen", "tutti": "Alle", "tipo": "Nur eine Art anzeigen", "sep": ", ", "ca": "Aktuelles", "an": "Analysen", "op": "Meinungen", "ma": "Manifeste"}, "es": {"cerca": "Buscar en los títulos", "paesi": "Todos los países y temas", "mesi": "Todos los meses", "conta": "Análisis: %n", "togli": "Quitar los filtros", "altri": "Mostrar más", "niente": "Ningún análisis con estos filtros. Prueba a quitar uno.", "serie": "Serie · %n análisis", "tutti": "Todos", "tipo": "Mostrar un solo tipo", "sep": ", ", "ca": "Actualidad", "an": "Análisis", "op": "Opiniones", "ma": "Manifiestos"}, "pt": {"cerca": "Pesquisar nos títulos", "paesi": "Todos os países e temas", "mesi": "Todos os meses", "conta": "Análises: %n", "togli": "Remover os filtros", "altri": "Mostrar mais", "niente": "Nenhuma análise com estes filtros. Experimente remover um.", "serie": "Série · %n análises", "tutti": "Todos", "tipo": "Mostrar só um tipo", "sep": ", ", "ca": "Atualidade", "an": "Análises", "op": "Opiniões", "ma": "Manifestos"}, "tr": {"cerca": "Başlıklarda ara", "paesi": "Tüm ülkeler ve konular", "mesi": "Tüm aylar", "conta": "Analiz: %n", "togli": "Filtreleri kaldır", "altri": "Daha fazla göster", "niente": "Bu filtrelerle analiz bulunamadı. Birini kaldırmayı deneyin.", "serie": "Dizi · %n analiz", "tutti": "Tümü", "tipo": "Yalnızca bir türü göster", "sep": ", ", "ca": "Güncel", "an": "Analiz", "op": "Görüşler", "ma": "Manifesto"}, "zh": {"cerca": "搜索标题", "paesi": "所有国家和主题", "mesi": "所有月份", "conta": "分析：%n", "togli": "清除筛选", "altri": "显示更多", "niente": "没有符合这些条件的分析，请去掉一项再试。", "serie": "系列 · %n 篇分析", "tutti": "全部", "tipo": "只显示一种类型", "sep": "、", "ca": "时事", "an": "分析", "op": "观点", "ma": "宣言"}, "ar": {"cerca": "ابحث في العناوين", "paesi": "كل البلدان والمواضيع", "mesi": "كل الأشهر", "conta": "عدد التحليلات: %n", "togli": "إزالة عوامل التصفية", "altri": "عرض المزيد", "niente": "لا توجد تحليلات بهذه المعايير. جرّب إزالة أحدها.", "serie": "سلسلة · عدد التحليلات: %n", "tutti": "الكل", "tipo": "عرض نوع واحد فقط", "sep": "، ", "ca": "الأحداث الجارية", "an": "تحليلات", "op": "آراء", "ma": "بيانات"}, "he": {"cerca": "חיפוש בכותרות", "paesi": "כל המדינות והנושאים", "mesi": "כל החודשים", "conta": "ניתוחים: %n", "togli": "ניקוי הסינון", "altri": "הצג עוד", "niente": "אין ניתוח שמתאים לסינון הזה. נסו להסיר אחד מהמסננים.", "serie": "סדרה · ניתוחים: %n", "tutti": "הכול", "tipo": "הצגת סוג אחד בלבד", "sep": ", ", "ca": "אקטואליה", "an": "ניתוחים", "op": "דעות", "ma": "מניפסטים"}, "ru": {"cerca": "Поиск по заголовкам", "paesi": "Все страны и темы", "mesi": "Все месяцы", "conta": "Материалов: %n", "togli": "Сбросить фильтры", "altri": "Показать ещё", "niente": "Ничего не найдено. Попробуйте убрать один из фильтров.", "serie": "Серия · материалов: %n", "tutti": "Все", "tipo": "Показать только один тип", "sep": ", ", "ca": "Актуальное", "an": "Анализ", "op": "Мнения", "ma": "Манифесты"}};
  var lang = (document.documentElement.lang || 'it').slice(0, 2), t = T[lang] || T.en;
  var loc = lang === 'ar' ? 'ar-u-nu-latn' : lang;
  function el(n, c, x) { var e = document.createElement(n); if (c) e.className = c; if (x != null) e.textContent = x; return e; }

  /* ---- argomenti: un pulsante per tipo ---- */
  function filtri() {
    var h = document.querySelector('.phead'), items = [].slice.call(document.querySelectorAll('.plist .tag-item'));
    if (!h || !items.length || !h.querySelector('.tc-count')) return;
    var n = {}, box = el('div', 'fb'); box.setAttribute('role', 'group'); box.setAttribute('aria-label', t.tipo);
    items.forEach(function (a) { var m = /tc-(\w\w)/.exec((a.querySelector('.ti-cat') || {}).className || ''); a.dataset.t = m ? m[1] : ''; n[a.dataset.t] = (n[a.dataset.t] || 0) + 1; });
    function b(k, lab) { var x = el('button'); x.type = 'button'; x.dataset.f = k; x.setAttribute('aria-pressed', k === ''); if (k) x.appendChild(el('span', 'ty ty-' + k, lab)); else x.textContent = lab; box.appendChild(x); }
    b('', t.tutti + ' ' + items.length);
    ['ca', 'an', 'op', 'ma'].forEach(function (k) { if (n[k]) b(k, t[k] + ' ' + n[k]); });
    if (box.children.length < 3) return;
    box.addEventListener('click', function (e) {
      var x = e.target.closest('button'); if (!x) return;
      [].forEach.call(box.children, function (y) { y.setAttribute('aria-pressed', y === x); });
      items.forEach(function (a) { a.hidden = !!x.dataset.f && a.dataset.t !== x.dataset.f; });
    });
    h.insertBefore(box, h.querySelector('.tc-legend') || h.querySelector('.tc-count'));
  }

  /* ---- elenco delle Analisi ---- */
  function elenco() {
    var d = document.getElementById('elenco-dati'); if (!d) return;
    var D = JSON.parse(d.textContent), block = document.querySelector('.news-block.active'), wrap = block && block.parentNode; if (!wrap) return;
    var C = [];
    [].forEach.call(block.querySelectorAll('.news-card'), function (c) {
      var h = c.querySelector('.news-title'), a = c.querySelector('.btn-read'); if (!h || !a) return;
      var href = a.getAttribute('href'), k = href.split('/').pop().replace('.html', ''), x = D.p[k] || [];
      C.push({ h: href, t: h.textContent, d: x[0] || '', g: (x[1] || []).map(function (i) { return D.g[i]; }), s: x[2] || '', n: x[3] || 0, i: C.length, txt: x[0] ? '' : (c.querySelector('.news-date') || {}).textContent || '' });
    });
    C.sort(function (a, b) { return a.d === b.d ? a.i - b.i : !a.d ? -1 : !b.d ? 1 : a.d < b.d ? 1 : -1; });
    function data(s) { return new Date(s + 'T12:00:00'); }
    function mese(s) { var m = data(s).toLocaleDateString(loc, { month: 'long', year: 'numeric' }); return m.charAt(0).toLocaleUpperCase(lang) + m.slice(1); }
    function giorno(s) { return data(s).toLocaleDateString(loc, { day: 'numeric', month: 'long' }); }
    function norm(s) { return s.toLocaleLowerCase(lang).normalize('NFD').replace(/[\u0300-\u036f\u0591-\u05c7\u064b-\u065f]/g, ''); }
    var fl = el('div', 'fl'), q = el('input'), g = el('select'), m = el('select');
    q.type = 'search'; q.placeholder = t.cerca; q.setAttribute('aria-label', t.cerca); g.setAttribute('aria-label', t.paesi); m.setAttribute('aria-label', t.mesi);
    var G = {}; C.forEach(function (c) { c.g.forEach(function (x) { G[x] = (G[x] || 0) + 1; }); });
    g.add(new Option(t.paesi, '')); Object.keys(G).sort(function (a, b) { return a.localeCompare(b, lang); }).forEach(function (x) { g.add(new Option(x + ' (' + G[x] + ')', x)); });
    m.add(new Option(t.mesi, '')); C.map(function (c) { return c.d.slice(0, 7); }).filter(function (x, i, a) { return x && a.indexOf(x) === i; }).forEach(function (x) { m.add(new Option(mese(x + '-01'), x)); });
    fl.append(q, g, m);
    var fc = el('p', 'fc'), num = el('span'), via = el('button', '', t.togli), li = el('div', 'eln'), piu = el('button', 'pi', t.altri), max = 12;
    num.setAttribute('aria-live', 'polite'); via.type = piu.type = 'button'; fc.append(num, ' ', via);
    function riga(c) { var a = el('a', 'ri'); a.href = c.h; a.appendChild(el('b', '', c.t)); a.appendChild(el('span', '', [c.d ? giorno(c.d) : c.txt].concat(c.g.slice(0, 3).join(t.sep)).filter(Boolean).join(' · '))); return a; }
    function dis() {
      var s = norm(q.value.trim()), f = s || g.value || m.value, V = [], S = {};
      var R = C.filter(function (c) { return (!s || norm(c.t + ' ' + (D.s[c.s] || '') + ' ' + c.g.join(' ')).indexOf(s) >= 0) && (!g.value || c.g.indexOf(g.value) >= 0) && (!m.value || c.d.indexOf(m.value) === 0); });
      R.forEach(function (c) { if (f || !c.s) { V.push([c]); return; } if (S[c.s]) S[c.s].push(c); else V.push(S[c.s] = [c]); });
      li.textContent = ''; var u = null;
      V.slice(0, max).forEach(function (v) {
        var k = v[0].d ? mese(v[0].d) : ''; if (k && k !== u) { li.appendChild(el('h2', 'me', k)); u = k; }
        if (v.length < 2) { li.appendChild(riga(v[0])); return; }
        var x = el('details'), y = el('summary'); y.appendChild(el('b', '', D.s[v[0].s])); y.appendChild(el('span', 'ty ty-se', t.serie.replace('%n', v.length))); x.appendChild(y);
        v.slice().sort(function (a, b) { return a.n - b.n; }).forEach(function (c) { x.appendChild(riga(c)); }); li.appendChild(x);
      });
      if (!V.length) li.appendChild(el('p', 'fc', t.niente));
      num.textContent = t.conta.replace('%n', R.length); via.hidden = !f; piu.hidden = V.length <= max;
    }
    [q, g, m].forEach(function (x) { x.addEventListener('input', function () { max = 12; dis(); }); });
    via.addEventListener('click', function () { q.value = g.value = m.value = ''; max = 12; dis(); q.focus(); });
    piu.addEventListener('click', function () { max += 12; dis(); });
    wrap.insertBefore(fl, block); wrap.insertBefore(fc, block); wrap.insertBefore(li, block); wrap.insertBefore(piu, block);
    wrap.classList.add('eln-on'); dis();
  }
  try { filtri(); elenco(); } catch (e) { var w = document.querySelector('.eln-on'); if (w) w.classList.remove('eln-on'); }
})();
