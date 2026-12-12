/* iwillnotlookaway.org — invito al canale Telegram (v253)
   - box a fine pezzo (solo pagine con data-piece sullo script)
   - barra in basso su mobile dopo metà lettura, chiudibile (sessionStorage, solo per la sessione)
   - link «Telegram» nel footer di tutte le pagine
   Nessun contatto con Telegram finché il lettore non clicca. */
(function () {
  var URL = 'https://t.me/iwillnotlookaway';
  var T = {
    it: { h: 'Continua a non distogliere lo sguardo.', p: 'Un messaggio per ogni nuova uscita, nient’altro.', b: 'Segui su Telegram', bar: 'Ogni nuova uscita, su Telegram', go: 'Segui', x: 'Chiudi' },
    en: { h: 'Don’t look away.', p: 'One message for each new piece. Nothing else.', b: 'Follow on Telegram', bar: 'Every new piece, on Telegram', go: 'Follow', x: 'Close' },
    fr: { h: 'Sans détourner le regard.', p: 'Un message à chaque nouvelle publication, rien d’autre.', b: 'Suivre sur Telegram', bar: 'Chaque nouvelle publication, sur Telegram', go: 'Suivre', x: 'Fermer' },
    de: { h: 'Nicht wegschauen.', p: 'Eine Nachricht pro neuer Veröffentlichung, sonst nichts.', b: 'Auf Telegram folgen', bar: 'Jede neue Veröffentlichung, auf Telegram', go: 'Folgen', x: 'Schließen' },
    es: { h: 'Sin apartar la mirada.', p: 'Un mensaje por cada nueva publicación, nada más.', b: 'Seguir en Telegram', bar: 'Cada nueva publicación, en Telegram', go: 'Seguir', x: 'Cerrar' },
    pt: { h: 'Sem desviar o olhar.', p: 'Uma mensagem a cada nova publicação, nada mais.', b: 'Seguir no Telegram', bar: 'Cada nova publicação, no Telegram', go: 'Seguir', x: 'Fechar' },
    tr: { h: 'Gözünü kaçırmadan.', p: 'Her yeni yayında tek bir mesaj, başka bir şey yok.', b: 'Telegram’da takip et', bar: 'Her yeni yayın, Telegram’da', go: 'Takip et', x: 'Kapat' },
    ru: { h: 'Не отводя взгляда.', p: 'Одно сообщение о каждой новой публикации — и ничего больше.', b: 'Подписаться в Telegram', bar: 'Все новые публикации — в Telegram', go: 'Подписаться', x: 'Закрыть' },
    zh: { h: '不移开目光。', p: '每有新内容，发一条消息，仅此而已。', b: '在 Telegram 关注', bar: '每篇新内容，尽在 Telegram', go: '关注', x: '关闭' },
    ar: { h: 'لا تُشِح بنظرك.', p: 'رسالة واحدة مع كل منشور جديد، لا أكثر.', b: 'تابِع على تيليغرام', bar: 'كل منشور جديد على تيليغرام', go: 'تابِع', x: 'إغلاق' },
    he: { h: 'לא להסיט את המבט.', p: 'הודעה אחת על כל פרסום חדש, ותו לא.', b: 'מעקב בטלגרם', bar: 'כל פרסום חדש, בטלגרם', go: 'מעקב', x: 'סגירה' }
  };
  var d = document.documentElement;
  var lang = String(d.getAttribute('lang') || 'it').slice(0, 2).toLowerCase();
  if (!T[lang]) lang = 'en';
  var t = T[lang];
  var me = document.currentScript;
  var isPiece = !!(me && me.hasAttribute('data-piece'));
  var KEY = 'iwnla_tg_bar';

  var css =
    '.tg-box{margin:34px 0 26px;padding:20px 22px;border:1px solid var(--line,#2a2a2a);border-inline-start:3px solid var(--ember,#8b2020);background:var(--surface,#141414)}' +
    '.tg-box .tg-h{margin:0 0 6px;font-size:1.08rem;font-weight:700;color:var(--bone,#ece8e0);line-height:1.35}' +
    '.tg-box .tg-p{margin:0 0 14px;font-size:.95rem;color:var(--ghost,#d8d4cc);line-height:1.5}' +
    '.tg-btn{display:inline-block;background:var(--blood,#6b1414);border:1px solid var(--ember,#8b2020);color:var(--bone,#ece8e0)!important;text-decoration:none!important;font-weight:600;font-size:.92rem;padding:10px 18px;border-radius:2px}' +
    '.tg-btn:hover,.tg-btn:focus{background:var(--ember,#8b2020)}' +
    '#tg-bar{position:fixed;left:0;right:0;bottom:0;z-index:250;background:rgba(8,8,8,.97);border-top:1px solid var(--blood,#6b1414);padding:10px 14px calc(10px + env(safe-area-inset-bottom));transform:translateY(110%);transition:transform .25s ease;display:none}' +
    '#tg-bar.on{transform:none}' +
    '#tg-bar .in{max-width:560px;margin:0 auto;display:flex;align-items:center;gap:10px}' +
    '#tg-bar p{flex:1;margin:0;font-size:.86rem;color:var(--ghost,#d8d4cc);line-height:1.35}' +
    '#tg-bar .tg-btn{padding:9px 16px;font-size:.82rem;white-space:nowrap}' +
    '#tg-bar .x{background:none;border:0;color:var(--dust,#8a8a8a);font-size:1.3rem;line-height:1;padding:6px;cursor:pointer}' +
    '@media (max-width:900px){#tg-bar{display:block}}' +
    '@media print{.tg-box,#tg-bar,.tg-ft{display:none!important}}';

  function el(tag, attrs, html) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (html != null) e.innerHTML = html;
    return e;
  }
  function link(cls, ev, text) {
    var a = el('a', { 'class': cls, href: URL, target: '_blank', rel: 'noopener noreferrer', 'data-umami-event': ev + '-' + lang });
    a.textContent = text;
    return a;
  }
  function dismissed() { try { return sessionStorage.getItem(KEY) === '0'; } catch (e) { return false; } }
  function dismiss() { try { sessionStorage.setItem(KEY, '0'); } catch (e) {} }

  function run() {
    if (document.getElementById('tg-style')) return;
    var s = el('style', { id: 'tg-style' }); s.textContent = css; document.head.appendChild(s);

    // 1. link nel footer (tutte le pagine)
    var ft = document.querySelector('footer');
    if (ft) {
      var ps = ft.querySelectorAll('p'), best = null, n = 0;
      var fb = ft.querySelector('a[href*="facebook.com"],a[href*="linkedin.com"]');
      if (fb && fb.parentNode && fb.parentNode.tagName === 'P') { best = fb.parentNode; n = 2; }
      else for (var i = 0; i < ps.length; i++) { var c = ps[i].querySelectorAll('a').length; if (c > n) { n = c; best = ps[i]; } }
      var fa = link('tg-ft', 'tg-footer', 'Telegram');
      if (best && n >= 2) { best.appendChild(document.createTextNode(' · ')); best.appendChild(fa); }
      else { var fp = el('p', { 'class': 'tg-ft' }); fp.appendChild(fa); ft.appendChild(fp); }
    }
    if (!isPiece) return;

    // 2. box a fine pezzo
    var art = document.querySelector('article');
    if (!art) return;
    var box = el('aside', { 'class': 'tg-box', 'aria-label': 'Telegram' });
    var h = el('p', { 'class': 'tg-h' }); h.textContent = t.h;
    var p = el('p', { 'class': 'tg-p' }); p.textContent = t.p;
    box.appendChild(h); box.appendChild(p); box.appendChild(link('tg-btn', 'tg-box', t.b));
    var anchor = art.querySelector(':scope > .actions') || art.querySelector(':scope > .chips') || art.querySelector(':scope > .back');
    if (anchor) art.insertBefore(box, anchor); else art.appendChild(box);

    // 3. barra mobile dopo metà lettura, nascosta quando il box è in vista
    if (dismissed()) return;
    var bar = el('div', { id: 'tg-bar', role: 'region', 'aria-label': 'Telegram' });
    var inn = el('div', { 'class': 'in' });
    var bp = el('p'); bp.textContent = t.bar;
    var go = link('tg-btn', 'tg-bar', t.go);
    var x = el('button', { type: 'button', 'class': 'x', 'aria-label': t.x }); x.textContent = '×';
    inn.appendChild(bp); inn.appendChild(go); inn.appendChild(x); bar.appendChild(inn);
    document.body.appendChild(bar);
    var boxSeen = false, off = false;
    function close() { off = true; bar.classList.remove('on'); dismiss(); setTimeout(function () { if (bar.parentNode) bar.parentNode.removeChild(bar); }, 300); }
    x.addEventListener('click', close);
    go.addEventListener('click', function () { dismiss(); });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) { boxSeen = es[0].isIntersecting; tick(); }).observe(box);
    }
    function tick() {
      if (off) return;
      var top = art.getBoundingClientRect().top + window.pageYOffset;
      var prog = (window.pageYOffset + window.innerHeight - top) / Math.max(1, art.offsetHeight);
      var ck = document.getElementById('iwnla-ck');
      var ckOpen = !!(ck && ck.offsetHeight > 0 && getComputedStyle(ck).display !== 'none' && getComputedStyle(ck).visibility !== 'hidden');
      bar.classList.toggle('on', prog > 0.5 && !boxSeen && !ckOpen);
    }
    window.addEventListener('scroll', tick, { passive: true });
    tick();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
