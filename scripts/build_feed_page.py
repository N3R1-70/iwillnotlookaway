#!/usr/bin/env python3
"""Build feed/index.html, the mobile "link in bio" landing page for social traffic.

Reads the published pages in s/it/ and s/en/ (same HTML parser as
build_archive.py), sorts them from newest to oldest and writes one static page
with an Italian and an English view. Deterministic: the output only changes
when the published pages change, so the CI commit step stays quiet otherwise.
Uses only the Python standard library.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

try:  # run as `python scripts/build_feed_page.py`
    from build_archive import ArticleHTMLParser, clean
except ImportError:  # imported as `scripts.build_feed_page` (tests)
    from scripts.build_archive import ArticleHTMLParser, clean

BASE_URL = "https://iwillnotlookaway.org/"
PAGE_URL = BASE_URL + "feed/"
OG_IMAGE = BASE_URL + "feed/og-feed.jpg"
FEED_LANGS = ("it", "en")
LIST_SIZE = 15  # items below the featured card
TELEGRAM = "https://t.me/iwillnotlookaway"
FACEBOOK = "https://www.facebook.com/iwillnotlookaway"
LINKEDIN = "https://www.linkedin.com/company/iwillnotlookaway"
PAGE_TYPES = {"Article", "NewsArticle", "ReportageNewsArticle", "AnalysisNewsArticle",
              "OpinionNewsArticle", "BlogPosting"}

# category label on the page -> internal key
CATEGORY_KEYS = {
    "ANALISI": "an", "ANALYSIS": "an",
    "ATTUALITÀ": "ca", "CURRENT AFFAIRS": "ca",
    "OPINIONE": "op", "OPINION": "op",
    "MANIFESTO": "ma",
    "GLOSSARIO": "glo", "GLOSSARY": "glo",
    "DOCUMENTO": "doc", "DOCUMENT": "doc",
    "SERIE": None, "SERIES": None,  # series index pages are not publications
}
# same-day tie-break: the main piece before its companion glossary entry
CATEGORY_RANK = {"serie": 0, "an": 0, "ca": 0, "op": 0, "ma": 0, "doc": 1, "glo": 2}

ALL_HOMES = [("it", "Italiano", "/"), ("en", "English", "/en/"), ("fr", "Français", "/fr/"),
             ("de", "Deutsch", "/de/"), ("es", "Español", "/es/"), ("pt", "Português", "/pt/"),
             ("tr", "Türkçe", "/tr/"), ("ru", "Русский", "/ru/"), ("zh", "中文", "/zh/"),
             ("ar", "العربية", "/ar/"), ("he", "עברית", "/he/")]

T = {
    "it": {
        "sub": "Diritto internazionale e geopolitica: fatti, sentenze, fonti primarie.",
        "latest": "Ultima pubblicazione",
        "list": "Le uscite precedenti",
        "all": "Tutte le pubblicazioni sul sito",
        "follow_h": "Ricevi le prossime direttamente",
        "follow_p": "Ogni nuova pubblicazione arriva sul canale Telegram e nel feed RSS, senza passare dall'algoritmo dei social.",
        "telegram": "Canale Telegram", "rss": "Feed RSS",
        "bar": "Ogni nuova uscita, su Telegram", "bar_btn": "Segui", "close": "Chiudi",
        "other": "Altre lingue",
        "legal": ("Note legali", "/s/it/note-legali.html"),
        "privacy": ("Privacy e cookie", "/s/it/privacy.html"),
        "cookie": "Gestisci cookie",
        "cta": {"an": "Leggi l'analisi completa", "ca": "Leggi la notizia completa",
                "op": "Leggi l'opinione", "ma": "Leggi il manifesto",
                "glo": "Leggi la scheda", "doc": "Leggi il documento",
                "serie": "Leggi la serie"},
        "cat": {"an": "Analisi", "ca": "Attualità", "op": "Opinione", "ma": "Manifesto",
                "glo": "Glossario", "doc": "Documento", "serie": "Serie"},
        "months": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
                   "agosto", "settembre", "ottobre", "novembre", "dicembre"],
    },
    "en": {
        "sub": "International law and geopolitics: facts, rulings, primary sources.",
        "latest": "Latest publication",
        "list": "Earlier publications",
        "all": "All publications on the site",
        "follow_h": "Get the next ones directly",
        "follow_p": "Every new publication goes out on the Telegram channel and the RSS feed, with no social-media algorithm in between.",
        "telegram": "Telegram channel", "rss": "RSS feed",
        "bar": "Every new piece, on Telegram", "bar_btn": "Follow", "close": "Close",
        "other": "Other languages",
        "legal": ("Legal notice", "/s/en/legal-notice.html"),
        "privacy": ("Privacy and cookies", "/s/en/privacy.html"),
        "cookie": "Manage cookies",
        "cta": {"an": "Read the full analysis", "ca": "Read the full story",
                "op": "Read the opinion", "ma": "Read the manifesto",
                "glo": "Read the entry", "doc": "Read the document",
                "serie": "Read the series"},
        "cat": {"an": "Analysis", "ca": "Current affairs", "op": "Opinion", "ma": "Manifesto",
                "glo": "Glossary", "doc": "Document", "serie": "Series"},
        "months": ["January", "February", "March", "April", "May", "June", "July",
                   "August", "September", "October", "November", "December"],
    },
}

SERIES_RE = re.compile(r'aria-label="((?:Serie|Series)\s[^"]+)"')
SERIES_HREF_RE = re.compile(r'<p class="serie-top"><a href="([^"]+)"')
SERIES_NAME_RE = re.compile(r'^(?:Serie|Series)\s+[«“"](.+)[»”"]\s+·\s+\d+\s+(?:di|of)\s+\d+$')
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def find_item(value: Any) -> dict[str, Any] | None:
    if isinstance(value, list):
        for item in value:
            found = find_item(item)
            if found:
                return found
    elif isinstance(value, dict):
        types = value.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if any(str(t).rsplit("/", 1)[-1] in PAGE_TYPES for t in types):
            return value
        for key in ("@graph", "mainEntity"):
            if key in value:
                found = find_item(value[key])
                if found:
                    return found
    return None


def parse_page(path: Path, lang: str) -> dict[str, Any] | None:
    text = path.read_text(encoding="utf-8")
    parser = ArticleHTMLParser()
    parser.feed(text)
    item = None
    for raw in parser.json_ld:
        try:
            item = find_item(json.loads(raw))
        except json.JSONDecodeError:
            continue
        if item:
            break
    if not item:
        return None
    published = clean(str(item.get("datePublished", ""))) or ""
    if not DATE_RE.match(published):
        return None
    label = (parser.category or "").upper()
    if label not in CATEGORY_KEYS:
        return None
    cat = CATEGORY_KEYS[label]
    if cat is None:
        return None
    title = clean(str(item.get("headline", ""))) or clean(parser.meta.get("og:title")) or parser.h1
    if not title:
        return None
    url = urljoin(BASE_URL, parser.links.get("canonical") or f"/s/{lang}/{path.name}")
    if not url.startswith(BASE_URL + f"s/{lang}/"):
        return None
    image = parser.meta.get("og:image")
    series = SERIES_RE.search(text)
    series_href = SERIES_HREF_RE.search(text)
    return {
        "lang": lang, "url": url, "title": title, "cat": cat,
        "description": clean(parser.meta.get("description")) or clean(str(item.get("description", ""))) or "",
        "image": urljoin(BASE_URL, image) if image else None,
        "date": published[:10],
        "series": html.unescape(series.group(1)) if series else None,
        "series_url": urljoin(BASE_URL, html.unescape(series_href.group(1))) if series_href else None,
    }


def series_block(root: Path, lang: str, members: list[dict[str, Any]]) -> dict[str, Any] | None:
    """One entry for a series part published all at once (it counts as one piece)."""
    first = members[0]
    name = SERIES_NAME_RE.match(first["series"] or "")
    url = first["series_url"]
    if not name or not url or not url.startswith(BASE_URL + f"s/{lang}/"):
        return None
    path = root / url[len(BASE_URL):]
    if not path.is_file():
        return None
    parser = ArticleHTMLParser()
    parser.feed(path.read_text(encoding="utf-8"))
    image = parser.meta.get("og:image")
    count = len(members)
    label = (f"{count} pezzi pubblicati insieme" if lang == "it"
             else f"{count} pieces published together")
    return {
        "lang": lang, "url": url, "title": html.unescape(name.group(1)), "cat": "serie",
        "description": clean(parser.meta.get("description")) or first["description"],
        "image": urljoin(BASE_URL, image) if image else first["image"],
        "date": first["date"], "series": label, "series_url": None,
    }


def collect(root: Path, lang: str) -> list[dict[str, Any]]:
    items = []
    for path in sorted((root / "s" / lang).glob("*.html")):
        item = parse_page(path, lang)
        if item:
            items.append(item)
    # a series part published all on the same day collapses into one entry
    blocks: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for item in items:
        if item["series_url"]:
            blocks.setdefault((item["series_url"], item["date"]), []).append(item)
    for members in blocks.values():
        if len(members) < 2:
            continue
        block = series_block(root, lang, members)
        if block:
            items = [i for i in items if i not in members] + [block]
    items.sort(key=lambda i: (i["title"].casefold()))
    items.sort(key=lambda i: CATEGORY_RANK[i["cat"]])
    items.sort(key=lambda i: i["date"], reverse=True)
    return items


def fmt_date(iso: str, lang: str) -> str:
    y, m, d = DATE_RE.match(iso).groups()
    return f"{int(d)} {T[lang]['months'][int(m) - 1]} {y}"


def e(value: str) -> str:
    return html.escape(value, quote=True)


def render_lang(lang: str, items: list[dict[str, Any]]) -> str:
    t = T[lang]
    top, rest = items[0], items[1:LIST_SIZE + 1]
    meta = [f'<span class="c c-{top["cat"]}">{e(t["cat"][top["cat"]])}</span>',
            f'<time datetime="{top["date"]}">{e(fmt_date(top["date"], lang))}</time>']
    series = f'<p class="ser">{e(top["series"])}</p>' if top["series"] else ""
    out = [f'<section class="v v-{lang}" lang="{lang}">',
           '<article class="top">',
           f'<p class="k">{e(t["latest"])}</p>',
           f'<p class="meta">{" · ".join(meta)}</p>', series,
           f'<h2><a href="{e(top["url"])}">{e(top["title"])}</a></h2>',
           f'<p class="sum">{e(top["description"])}</p>',
           f'<a class="cta" href="{e(top["url"])}" data-umami-event="feed-cta-{lang}">{e(t["cta"][top["cat"]])} →</a>',
           '</article>',
           f'<h3 class="lh">{e(t["list"])}</h3>', '<ol class="list">']
    for it in rest:
        ser = f'<span class="s">{e(it["series"])}</span>' if it["series"] else ""
        out.append(
            f'<li><a href="{e(it["url"])}"><span class="meta"><span class="c c-{it["cat"]}">{e(t["cat"][it["cat"]])}</span>'
            f' · <time datetime="{it["date"]}">{e(fmt_date(it["date"], lang))}</time></span>'
            f'<span class="t">{e(it["title"])}</span>{ser}</a></li>')
    home = "/" if lang == "it" else f"/{lang}/"
    out += ['</ol>', f'<p class="all"><a href="{home}">{e(t["all"])} →</a></p>',
            '<aside class="follow">', f'<h3>{e(t["follow_h"])}</h3>', f'<p>{e(t["follow_p"])}</p>',
            '<div class="fb">',
            f'<a class="b tg" href="{TELEGRAM}" rel="noopener" data-umami-event="feed-telegram-{lang}">{e(t["telegram"])}</a>',
            f'<a class="b" href="/s/{lang}/feed.xml" type="application/rss+xml" data-umami-event="feed-rss-{lang}">{e(t["rss"])}</a>',
            f'<a class="b" href="{FACEBOOK}" rel="noopener" data-umami-event="feed-facebook-{lang}">Facebook</a>',
            f'<a class="b" href="{LINKEDIN}" rel="noopener" data-umami-event="feed-linkedin-{lang}">LinkedIn</a>',
            '</div></aside>',
            f'<nav class="langs" aria-label="{e(t["other"])}"><p>{e(t["other"])}</p>',
            " ".join(f'<a href="{h}" hreflang="{c}" lang="{c}">{e(n)}</a>' for c, n, h in ALL_HOMES),
            '</nav>',
            f'<footer><a href="{t["legal"][1]}">{e(t["legal"][0])}</a> · <a href="{t["privacy"][1]}">{e(t["privacy"][0])}</a>'
            f' · <button type="button" class="ck" data-iwnla-cookie>{e(t["cookie"])}</button></footer>',
            '</section>']
    return "\n".join(x for x in out if x)


CSS = """
:root{--void:#080808;--deep:#0e0e0e;--surface:#141414;--line:#2a2a2a;--ash:#5a5a5a;--dust:#8a8a8a;--pale:#b8b4ac;--ghost:#d8d4cc;--bone:#ece8e0;--blood:#6b1414;--ember:#8b2020;--glow:#a83030}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--void);color:var(--ghost);font-family:'Source Serif 4',Georgia,serif;font-size:17px;line-height:1.5;padding-bottom:84px}
a{color:inherit}.wrap{max-width:560px;margin:0 auto;padding:0 18px}
header{padding:16px 0 14px;border-bottom:1px solid var(--line);text-align:center}
.logo{display:block;margin:0 auto;width:240px;max-width:72%;height:auto}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
h1{font-family:'EB Garamond',serif;font-weight:600;font-size:1.05rem;letter-spacing:.18em;text-transform:uppercase;color:var(--bone);margin:10px 0 4px}
.sub{margin:8px 0 0;color:var(--dust);font-size:.9rem}
.sw{display:inline-flex;margin:12px 0 0;border:1px solid var(--line);border-radius:2px}
.sw a{padding:8px 18px;font-size:.78rem;font-weight:600;letter-spacing:.14em;text-decoration:none;color:var(--dust);min-width:56px}
html[data-lang=it] .sw a[data-l=it],html[data-lang=en] .sw a[data-l=en]{background:var(--blood);color:var(--bone)}
html[data-lang=it] .v-en,html[data-lang=en] .v-it{display:none}
.k{margin:18px 0 10px;color:var(--glow);font-size:.72rem;font-weight:600;letter-spacing:.24em;text-transform:uppercase}
.top{border:1px solid var(--line);border-top:2px solid var(--ember);background:var(--surface);padding:16px 16px 18px}
.meta{margin:0;color:var(--dust);font-size:.78rem;letter-spacing:.06em}
.c{font-weight:600;letter-spacing:.14em;text-transform:uppercase}
.c-an{color:#7a8b96}.c-ca{color:#a8823c}.c-op{color:#8b7a96}.c-ma{color:#a83030}.c-glo,.c-doc{color:var(--pale)}.c-serie{color:var(--glow)}
.ser,.s{color:var(--pale);font-style:italic;font-size:.85rem}.ser{margin:4px 0 0}.s{display:block;margin-top:2px}
.top h2{font-family:'EB Garamond',serif;font-weight:600;font-size:1.65rem;line-height:1.15;color:var(--bone);margin:8px 0 8px}
.top h2 a{text-decoration:none}
.sum{margin:0 0 16px;color:var(--pale);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.cta{display:block;text-align:center;background:var(--blood);border:1px solid var(--ember);color:var(--bone);text-decoration:none;font-weight:600;font-size:.9rem;letter-spacing:.08em;padding:15px 16px;border-radius:2px}
.cta:active,.cta:hover{background:var(--ember)}
.lh{margin:26px 0 4px;color:var(--dust);font-size:.72rem;font-weight:600;letter-spacing:.24em;text-transform:uppercase}
.list{list-style:none;margin:0;padding:0}
.list li{border-bottom:1px solid var(--line)}
.list a{display:block;padding:13px 0;text-decoration:none}
.list .meta{margin:0 0 3px;font-size:.72rem}
.t{display:block;color:var(--bone);font-family:'EB Garamond',serif;font-size:1.16rem;line-height:1.25}
.all{margin:18px 0 0;text-align:center}.all a{color:var(--glow);font-size:.9rem}
.follow{margin:28px 0 0;padding:18px;background:var(--surface);border:1px solid var(--line);border-left:2px solid var(--ember)}
.follow h3{margin:0 0 6px;font-family:'EB Garamond',serif;font-size:1.25rem;color:var(--bone);font-weight:600}
.follow p{margin:0 0 14px;color:var(--pale);font-size:.92rem}
.fb{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.b{display:block;text-align:center;text-decoration:none;border:1px solid var(--line);color:var(--ghost);padding:12px 6px;font-size:.84rem;font-weight:600;border-radius:2px}
.b.tg{grid-column:1/-1;background:var(--blood);border-color:var(--ember);color:var(--bone)}
.langs{margin:26px 0 0;text-align:center;font-size:.85rem;color:var(--dust)}
.langs p{margin:0 0 6px;font-size:.72rem;letter-spacing:.2em;text-transform:uppercase}
.langs a{display:inline-block;margin:3px 6px;color:var(--pale)}
footer{margin:24px 0 0;padding:16px 0;border-top:1px solid var(--line);text-align:center;font-size:.8rem;color:var(--ash)}
footer a{color:var(--dust)}.ck{background:none;border:0;padding:0;color:var(--dust);font:inherit;text-decoration:underline;cursor:pointer}
#bar{position:fixed;left:0;right:0;bottom:0;z-index:200;background:rgba(8,8,8,.97);border-top:1px solid var(--blood);padding:10px 14px calc(10px + env(safe-area-inset-bottom))}
#bar .in{max-width:560px;margin:0 auto;display:flex;align-items:center;gap:10px}
#bar p{flex:1;margin:0;font-size:.86rem;color:var(--ghost)}
#bar .go{background:var(--blood);border:1px solid var(--ember);color:var(--bone);text-decoration:none;font-weight:600;font-size:.82rem;padding:9px 16px;border-radius:2px}
#bar .x{background:none;border:0;color:var(--dust);font-size:1.3rem;line-height:1;padding:6px;cursor:pointer}
html.nobar #bar{display:none}html.nobar body{padding-bottom:0}
html[data-lang=it] #bar .en,html[data-lang=en] #bar .it{display:none}
"""

HEAD_JS = """(function(){var d=document.documentElement,l='it';try{var q=new URLSearchParams(location.search).get('lang');if(q==='it'||q==='en'){l=q}else{var s=localStorage.getItem('iwnla_feed_lang');if(s==='it'||s==='en'){l=s}else if(!/^it\\b/i.test(navigator.language||'it')){l='en'}}}catch(x){}d.lang=l;d.setAttribute('data-lang',l);try{if(sessionStorage.getItem('iwnla_feed_bar')==='0')d.className+=' nobar'}catch(x){}})();"""

BODY_JS = """(function(){var d=document.documentElement;document.querySelectorAll('.sw a').forEach(function(a){a.addEventListener('click',function(ev){ev.preventDefault();var l=a.getAttribute('data-l');d.lang=l;d.setAttribute('data-lang',l);try{localStorage.setItem('iwnla_feed_lang',l);history.replaceState(null,'','?lang='+l)}catch(x){}})});var x=document.querySelector('#bar .x');if(x)x.addEventListener('click',function(){d.className+=' nobar';try{sessionStorage.setItem('iwnla_feed_bar','0')}catch(e){}})})();"""


def build_page(root: Path) -> str:
    views = {lang: collect(root, lang) for lang in FEED_LANGS}
    for lang, items in views.items():
        if len(items) < LIST_SIZE + 1:
            raise SystemExit(f"Only {len(items)} publications found for {lang}; page not written.")
    it_items = views["it"][:LIST_SIZE + 1]
    description = ("Le ultime analisi e notizie di I Will Not Look Away su diritto internazionale "
                   "e geopolitica, dalla più recente. In italiano e in inglese.")
    title = "I Will Not Look Away — Le ultime pubblicazioni"
    jsonld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "@id": PAGE_URL, "url": PAGE_URL, "name": title, "description": description,
        "inLanguage": ["it", "en"],
        "isPartOf": {"@type": "WebSite", "name": "I Will Not Look Away", "url": BASE_URL},
        "publisher": {"@type": "Organization", "name": "I Will Not Look Away", "url": BASE_URL,
                      "logo": {"@type": "ImageObject", "url": BASE_URL + "logo.png"}},
        "mainEntity": {"@type": "ItemList", "itemListOrder": "https://schema.org/ItemListOrderDescending",
                       "numberOfItems": len(it_items),
                       "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": i["url"], "name": i["title"]}
                                           for n, i in enumerate(it_items)]},
    }
    head = f"""<!DOCTYPE html>
<html lang="it" data-lang="it">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>
<script>{HEAD_JS}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="b2509e95-d74b-4969-993d-0af16b77907d" data-domains="iwillnotlookaway.org"></script>
<script defer src="/js/consent.js"></script>
<title>{e(title)}</title>
<meta name="description" content="{e(description)}"/>
<link rel="canonical" href="{PAGE_URL}"/>
<meta name="robots" content="index,follow,max-image-preview:large"/>
<meta name="theme-color" content="#080808"/>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="I Will Not Look Away"/>
<meta property="og:url" content="{PAGE_URL}"/>
<meta property="og:title" content="{e(title)}"/>
<meta property="og:description" content="{e(description)}"/>
<meta property="og:image" content="{OG_IMAGE}"/>
<meta property="og:image:secure_url" content="{OG_IMAGE}"/>
<meta property="og:image:type" content="image/jpeg"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta property="og:image:alt" content="I Will Not Look Away — le ultime pubblicazioni / latest publications"/>
<meta property="og:locale" content="it_IT"/>
<meta property="og:locale:alternate" content="en_GB"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{e(title)}"/>
<meta name="twitter:description" content="{e(description)}"/>
<meta name="twitter:image" content="{OG_IMAGE}"/>
<link rel="icon" href="/favicon.ico" sizes="any"/>
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png"/>
<link rel="apple-touch-icon" href="/apple-touch-icon.png"/>
<link rel="alternate" type="application/rss+xml" title="I Will Not Look Away — IT" href="{BASE_URL}s/it/feed.xml"/>
<link rel="alternate" type="application/rss+xml" title="I Will Not Look Away — EN" href="{BASE_URL}s/en/feed.xml"/>
<link rel="stylesheet" href="/assets/fonts/fonts.css"/>
<style>{CSS.strip()}</style>
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
</head>"""
    body = f"""<body>
<div class="wrap">
<header>
<a href="/" aria-label="I Will Not Look Away"><img class="logo" src="/logo.png" width="1603" height="539" alt="I Will Not Look Away"/></a>
<h1 class="vh">I Will Not Look Away — Le ultime pubblicazioni / Latest publications</h1>
<p class="sub"><span class="v v-it">{e(T['it']['sub'])}</span><span class="v v-en" lang="en">{e(T['en']['sub'])}</span></p>
<nav class="sw" aria-label="Lingua / Language"><a href="?lang=it" data-l="it" hreflang="it">IT</a><a href="?lang=en" data-l="en" hreflang="en">EN</a></nav>
</header>
<main>
{render_lang('it', views['it'])}
{render_lang('en', views['en'])}
</main>
</div>
<div id="bar" role="region" aria-label="Telegram"><div class="in">
<p><span class="it">{e(T['it']['bar'])}</span><span class="en" lang="en">{e(T['en']['bar'])}</span></p>
<a class="go" href="{TELEGRAM}" rel="noopener" data-umami-event="feed-telegram-bar"><span class="it">{e(T['it']['bar_btn'])}</span><span class="en" lang="en">{e(T['en']['bar_btn'])}</span></a>
<button type="button" class="x" aria-label="{e(T['it']['close'])} / {e(T['en']['close'])}">×</button>
</div></div>
<script>{BODY_JS}</script>
</body>
</html>
"""
    return head + "\n" + body


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root")
    cli.add_argument("--output", type=Path, default=Path("feed/index.html"), help="Output HTML path")
    args = cli.parse_args()
    root = args.root.resolve()
    output = args.output if args.output.is_absolute() else root / args.output
    page = build_page(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and output.read_text(encoding="utf-8") == page:
        print(f"{output} already up to date.")
        return 0
    output.write_text(page, encoding="utf-8")
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
