#!/usr/bin/env python3
"""Build feed/index.html, the mobile "link in bio" landing page for social traffic.

Reads the published pages in s/<lang>/ for all 11 site languages (same HTML
parser as build_archive.py), sorts them from newest to oldest and writes one
static page with one view per language; a small inline script shows the view
matching ?lang=, the saved choice or the browser language. Deterministic: the
output only changes when the published pages change. Standard library only.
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
FEED_LANGS = ("it", "en", "fr", "de", "es", "pt", "tr", "ru", "zh", "ar", "he")
RTL = {"ar", "he"}
NO_GOOGLE = {"ru", "zh"}  # MASTER: no Google infrastructure on RU/ZH pages
LIST_SIZE = 15  # items below the featured card
TELEGRAM = "https://t.me/iwillnotlookaway"
FACEBOOK = "https://www.facebook.com/iwillnotlookaway"
LINKEDIN = "https://www.linkedin.com/company/iwillnotlookaway"
PAGE_TYPES = {"Article", "NewsArticle", "ReportageNewsArticle", "AnalysisNewsArticle",
              "OpinionNewsArticle", "BlogPosting"}
# same-day tie-break: the main piece before its companion glossary entry
CATEGORY_RANK = {"serie": 0, "an": 0, "ca": 0, "op": 0, "ma": 0, "doc": 1, "glo": 2}

CAT_RE = re.compile(r'<p class="(cat(?:\s+[\w-]+)*)">')
SERIES_RE = re.compile(r'<nav class="serie-nav"[^>]*\saria-label="([^"]+)"')
SERIES_HREF_RE = re.compile(r'<p class="serie-top"><a href="([^"]+)"')
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
SITE_SUFFIX_RE = re.compile(r"\s+[—–-]\s+I Will Not Look Away$")

T: dict[str, dict[str, Any]] = {
    "it": {
        "name": "Italiano", "home": "/",
        "sub": "Diritto internazionale e geopolitica: fatti, sentenze, fonti primarie.",
        "latest": "Ultima pubblicazione", "list": "Le uscite precedenti",
        "all": "Tutte le pubblicazioni sul sito",
        "follow_h": "Ricevi le prossime direttamente",
        "follow_p": "Ogni nuova pubblicazione arriva sul canale Telegram e nel feed RSS, senza passare dall'algoritmo dei social.",
        "telegram": "Canale Telegram", "rss": "Feed RSS",
        "bar": "Ogni nuova uscita, su Telegram", "bar_btn": "Segui", "close": "Chiudi",
        "legal": ("Note legali", "/s/it/note-legali.html"),
        "privacy": ("Privacy e cookie", "/s/it/privacy.html"), "cookie": "Gestisci cookie",
        "cta": {"an": "Leggi l'analisi completa", "ca": "Leggi la notizia completa", "op": "Leggi l'opinione",
                "ma": "Leggi il manifesto", "glo": "Leggi la scheda", "doc": "Leggi il documento", "serie": "Leggi la serie"},
        "cat": {"an": "Analisi", "ca": "Attualità", "op": "Opinione", "ma": "Manifesto",
                "glo": "Glossario", "doc": "Documento", "serie": "Serie"},
        "block": "{n} pezzi pubblicati insieme",
        "months": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
                   "agosto", "settembre", "ottobre", "novembre", "dicembre"],
        "date": "{d} {m} {y}",
    },
    "en": {
        "name": "English", "home": "/en/",
        "sub": "International law and geopolitics: facts, rulings, primary sources.",
        "latest": "Latest publication", "list": "Earlier publications",
        "all": "All publications on the site",
        "follow_h": "Get the next ones directly",
        "follow_p": "Every new publication goes out on the Telegram channel and the RSS feed, with no social-media algorithm in between.",
        "telegram": "Telegram channel", "rss": "RSS feed",
        "bar": "Every new piece, on Telegram", "bar_btn": "Follow", "close": "Close",
        "legal": ("Legal notice", "/s/en/legal-notice.html"),
        "privacy": ("Privacy and cookies", "/s/en/privacy.html"), "cookie": "Manage cookies",
        "cta": {"an": "Read the full analysis", "ca": "Read the full story", "op": "Read the opinion",
                "ma": "Read the manifesto", "glo": "Read the entry", "doc": "Read the document", "serie": "Read the series"},
        "cat": {"an": "Analysis", "ca": "Current affairs", "op": "Opinion", "ma": "Manifesto",
                "glo": "Glossary", "doc": "Document", "serie": "Series"},
        "block": "{n} pieces published together",
        "months": ["January", "February", "March", "April", "May", "June", "July",
                   "August", "September", "October", "November", "December"],
        "date": "{d} {m} {y}",
    },
    "fr": {
        "name": "Français", "home": "/fr/",
        "sub": "Droit international et géopolitique : faits, décisions, sources primaires.",
        "latest": "Dernière publication", "list": "Publications précédentes",
        "all": "Toutes les publications du site",
        "follow_h": "Recevez les prochaines directement",
        "follow_p": "Chaque nouvelle publication arrive sur la chaîne Telegram et dans le flux RSS, sans passer par l'algorithme des réseaux sociaux.",
        "telegram": "Chaîne Telegram", "rss": "Flux RSS",
        "bar": "Chaque nouvelle publication, sur Telegram", "bar_btn": "Suivre", "close": "Fermer",
        "legal": ("Mentions légales", "/s/fr/mentions-legales.html"),
        "privacy": ("Confidentialité et cookies", "/s/fr/confidentialite.html"), "cookie": "Gérer les cookies",
        "cta": {"an": "Lire l'analyse complète", "ca": "Lire l'article complet", "op": "Lire l'opinion",
                "ma": "Lire le manifeste", "glo": "Lire la fiche", "doc": "Lire le document", "serie": "Lire la série"},
        "cat": {"an": "Analyse", "ca": "Actualité", "op": "Opinion", "ma": "Manifeste",
                "glo": "Glossaire", "doc": "Document", "serie": "Série"},
        "block": "{n} articles publiés ensemble",
        "months": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
                   "août", "septembre", "octobre", "novembre", "décembre"],
        "date": "{d} {m} {y}",
    },
    "de": {
        "name": "Deutsch", "home": "/de/",
        "sub": "Völkerrecht und Geopolitik: Fakten, Urteile, Primärquellen.",
        "latest": "Neueste Veröffentlichung", "list": "Frühere Veröffentlichungen",
        "all": "Alle Veröffentlichungen auf der Website",
        "follow_h": "Die nächsten direkt erhalten",
        "follow_p": "Jede neue Veröffentlichung erscheint im Telegram-Kanal und im RSS-Feed, ohne den Umweg über den Algorithmus der sozialen Netzwerke.",
        "telegram": "Telegram-Kanal", "rss": "RSS-Feed",
        "bar": "Jede neue Veröffentlichung, auf Telegram", "bar_btn": "Folgen", "close": "Schließen",
        "legal": ("Rechtliche Hinweise", "/s/de/rechtliche-hinweise.html"),
        "privacy": ("Datenschutz und Cookies", "/s/de/datenschutz.html"), "cookie": "Cookies verwalten",
        "cta": {"an": "Die ganze Analyse lesen", "ca": "Den ganzen Beitrag lesen", "op": "Die Meinung lesen",
                "ma": "Das Manifest lesen", "glo": "Den Eintrag lesen", "doc": "Das Dokument lesen", "serie": "Die Serie lesen"},
        "cat": {"an": "Analyse", "ca": "Aktuelles", "op": "Meinung", "ma": "Manifest",
                "glo": "Glossar", "doc": "Dokument", "serie": "Serie"},
        "block": "{n} Beiträge, gemeinsam veröffentlicht",
        "months": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
                   "August", "September", "Oktober", "November", "Dezember"],
        "date": "{d}. {m} {y}",
    },
    "es": {
        "name": "Español", "home": "/es/",
        "sub": "Derecho internacional y geopolítica: hechos, sentencias, fuentes primarias.",
        "latest": "Última publicación", "list": "Publicaciones anteriores",
        "all": "Todas las publicaciones del sitio",
        "follow_h": "Recibe las próximas directamente",
        "follow_p": "Cada nueva publicación llega al canal de Telegram y al feed RSS, sin pasar por el algoritmo de las redes sociales.",
        "telegram": "Canal de Telegram", "rss": "Feed RSS",
        "bar": "Cada nueva publicación, en Telegram", "bar_btn": "Seguir", "close": "Cerrar",
        "legal": ("Aviso legal", "/s/es/aviso-legal.html"),
        "privacy": ("Privacidad y cookies", "/s/es/privacidad.html"), "cookie": "Gestionar cookies",
        "cta": {"an": "Leer el análisis completo", "ca": "Leer la noticia completa", "op": "Leer la opinión",
                "ma": "Leer el manifiesto", "glo": "Leer la ficha", "doc": "Leer el documento", "serie": "Leer la serie"},
        "cat": {"an": "Análisis", "ca": "Actualidad", "op": "Opinión", "ma": "Manifiesto",
                "glo": "Glosario", "doc": "Documento", "serie": "Serie"},
        "block": "{n} piezas publicadas juntas",
        "months": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
                   "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
        "date": "{d} de {m} de {y}",
    },
    "pt": {
        "name": "Português", "home": "/pt/",
        "sub": "Direito internacional e geopolítica: factos, decisões, fontes primárias.",
        "latest": "Última publicação", "list": "Publicações anteriores",
        "all": "Todas as publicações do site",
        "follow_h": "Receba as próximas diretamente",
        "follow_p": "Cada nova publicação chega ao canal do Telegram e ao feed RSS, sem passar pelo algoritmo das redes sociais.",
        "telegram": "Canal do Telegram", "rss": "Feed RSS",
        "bar": "Cada nova publicação, no Telegram", "bar_btn": "Seguir", "close": "Fechar",
        "legal": ("Aviso legal", "/s/pt/aviso-legal.html"),
        "privacy": ("Privacidade e cookies", "/s/pt/privacidade.html"), "cookie": "Gerir cookies",
        "cta": {"an": "Ler a análise completa", "ca": "Ler a notícia completa", "op": "Ler a opinião",
                "ma": "Ler o manifesto", "glo": "Ler a ficha", "doc": "Ler o documento", "serie": "Ler a série"},
        "cat": {"an": "Análise", "ca": "Atualidade", "op": "Opinião", "ma": "Manifesto",
                "glo": "Glossário", "doc": "Documento", "serie": "Série"},
        "block": "{n} textos publicados em conjunto",
        "months": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
                   "agosto", "setembro", "outubro", "novembro", "dezembro"],
        "date": "{d} de {m} de {y}",
    },
    "tr": {
        "name": "Türkçe", "home": "/tr/",
        "sub": "Uluslararası hukuk ve jeopolitik: olgular, kararlar, birincil kaynaklar.",
        "latest": "Son yayın", "list": "Önceki yayınlar",
        "all": "Sitedeki tüm yayınlar",
        "follow_h": "Sonrakileri doğrudan alın",
        "follow_p": "Her yeni yayın, sosyal medya algoritmasına uğramadan Telegram kanalına ve RSS akışına gelir.",
        "telegram": "Telegram kanalı", "rss": "RSS akışı",
        "bar": "Her yeni yayın, Telegram'da", "bar_btn": "Takip et", "close": "Kapat",
        "legal": ("Yasal uyarı", "/s/tr/yasal-uyari.html"),
        "privacy": ("Gizlilik ve çerezler", "/s/tr/gizlilik.html"), "cookie": "Çerezleri yönet",
        "cta": {"an": "Analizin tamamını okuyun", "ca": "Haberin tamamını okuyun", "op": "Görüşü okuyun",
                "ma": "Manifestoyu okuyun", "glo": "Maddeyi okuyun", "doc": "Belgeyi okuyun", "serie": "Diziyi okuyun"},
        "cat": {"an": "Analiz", "ca": "Güncel", "op": "Görüş", "ma": "Manifesto",
                "glo": "Sözlük", "doc": "Belge", "serie": "Dizi"},
        "block": "Birlikte yayımlanan {n} yazı",
        "months": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
                   "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
        "date": "{d} {m} {y}",
    },
    "ru": {
        "name": "Русский", "home": "/ru/",
        "sub": "Международное право и геополитика: факты, решения, первоисточники.",
        "latest": "Последняя публикация", "list": "Предыдущие публикации",
        "all": "Все публикации на сайте",
        "follow_h": "Получайте новые публикации напрямую",
        "follow_p": "Каждая новая публикация выходит в Telegram-канале и в RSS-ленте, без алгоритмов социальных сетей.",
        "telegram": "Telegram-канал", "rss": "RSS-лента",
        "bar": "Все новые публикации — в Telegram", "bar_btn": "Подписаться", "close": "Закрыть",
        "legal": ("Правовая информация", "/s/ru/legal-notice.html"),
        "privacy": ("Конфиденциальность и cookie", "/s/ru/privacy.html"), "cookie": None,
        "cta": {"an": "Читать анализ полностью", "ca": "Читать материал полностью", "op": "Читать мнение",
                "ma": "Читать манифест", "glo": "Читать статью", "doc": "Читать документ", "serie": "Читать серию"},
        "cat": {"an": "Анализ", "ca": "Актуальное", "op": "Мнение", "ma": "Манифест",
                "glo": "Глоссарий", "doc": "Документ", "serie": "Серия"},
        "block": "{n} материалов, опубликованных вместе",
        "months": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля",
                   "августа", "сентября", "октября", "ноября", "декабря"],
        "date": "{d} {m} {y}",
    },
    "zh": {
        "name": "中文", "home": "/zh/",
        "sub": "国际法与地缘政治：事实、裁决、原始资料。",
        "latest": "最新发布", "list": "此前发布",
        "all": "网站全部内容",
        "follow_h": "直接获取后续内容",
        "follow_p": "每篇新内容都会发布在 Telegram 频道和 RSS 订阅源，不经过社交媒体的算法。",
        "telegram": "Telegram 频道", "rss": "RSS 订阅",
        "bar": "每篇新内容，尽在 Telegram", "bar_btn": "关注", "close": "关闭",
        "legal": ("法律声明", "/s/zh/legal-notice.html"),
        "privacy": ("隐私与 Cookie", "/s/zh/privacy.html"), "cookie": None,
        "cta": {"an": "阅读完整分析", "ca": "阅读完整报道", "op": "阅读观点", "ma": "阅读宣言",
                "glo": "阅读词条", "doc": "阅读文件", "serie": "阅读系列"},
        "cat": {"an": "分析", "ca": "时事", "op": "观点", "ma": "宣言",
                "glo": "词汇表", "doc": "文件", "serie": "系列"},
        "block": "同时发布的 {n} 篇",
        "months": [str(i) for i in range(1, 13)],
        "date": "{y}年{m}月{d}日",
    },
    "ar": {
        "name": "العربية", "home": "/ar/",
        "sub": "القانون الدولي والجغرافيا السياسية: وقائع وأحكام ومصادر أولية.",
        "latest": "أحدث منشور", "list": "منشورات سابقة",
        "all": "جميع منشورات الموقع",
        "follow_h": "تلقَّ المنشورات القادمة مباشرة",
        "follow_p": "يصل كل منشور جديد إلى قناة تيليغرام وإلى موجز RSS، من دون المرور بخوارزمية وسائل التواصل الاجتماعي.",
        "telegram": "قناة تيليغرام", "rss": "موجز RSS",
        "bar": "كل منشور جديد على تيليغرام", "bar_btn": "تابِع", "close": "إغلاق",
        "legal": ("الإشعار القانوني", "/s/ar/legal-notice.html"),
        "privacy": ("الخصوصية وملفات تعريف الارتباط", "/s/ar/privacy.html"),
        "cookie": "إدارة ملفات تعريف الارتباط",
        "cta": {"an": "اقرأ التحليل كاملاً", "ca": "اقرأ الخبر كاملاً", "op": "اقرأ الرأي", "ma": "اقرأ البيان",
                "glo": "اقرأ المدخل", "doc": "اقرأ الوثيقة", "serie": "اقرأ السلسلة"},
        "cat": {"an": "تحليل", "ca": "أحداث جارية", "op": "رأي", "ma": "بيان",
                "glo": "مسرد المصطلحات", "doc": "وثيقة", "serie": "سلسلة"},
        "block": "{n} مواد نُشرت معاً",
        "months": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
                   "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
        "date": "{d} {m} {y}",
    },
    "he": {
        "name": "עברית", "home": "/he/",
        "sub": "משפט בינלאומי וגיאופוליטיקה: עובדות, פסיקות, מקורות ראשוניים.",
        "latest": "הפרסום האחרון", "list": "פרסומים קודמים",
        "all": "כל הפרסומים באתר",
        "follow_h": "קבלו את הבאים ישירות",
        "follow_p": "כל פרסום חדש מגיע לערוץ הטלגרם ולפיד ה-RSS, בלי לעבור דרך האלגוריתם של הרשתות החברתיות.",
        "telegram": "ערוץ טלגרם", "rss": "פיד RSS",
        "bar": "כל פרסום חדש, בטלגרם", "bar_btn": "מעקב", "close": "סגירה",
        "legal": ("הודעה משפטית", "/s/he/legal-notice.html"),
        "privacy": ("פרטיות ועוגיות", "/s/he/privacy.html"), "cookie": "ניהול עוגיות",
        "cta": {"an": "לקריאת הניתוח המלא", "ca": "לקריאת הידיעה המלאה", "op": "לקריאת הדעה",
                "ma": "לקריאת המניפסט", "glo": "לקריאת הערך", "doc": "לקריאת המסמך", "serie": "לקריאת הסדרה"},
        "cat": {"an": "ניתוח", "ca": "אקטואליה", "op": "דעה", "ma": "מניפסט",
                "glo": "מילון מונחים", "doc": "מסמך", "serie": "סדרה"},
        "block": "{n} פרסומים שיצאו יחד",
        "months": ["בינואר", "בפברואר", "במרץ", "באפריל", "במאי", "ביוני", "ביולי",
                   "באוגוסט", "בספטמבר", "באוקטובר", "בנובמבר", "בדצמבר"],
        "date": "{d} {m} {y}",
    },
}
SWITCH_LABEL = {"zh": "中文"}  # others: the uppercase code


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


def category_key(text: str, slug: str) -> str | None:
    """Language-independent: CSS class for the four sections, slug for the rest."""
    m = CAT_RE.search(text)
    if not m:
        return None
    classes = m.group(1).split()
    if "tc-an" in classes:
        return "doc" if slug.startswith("doc-") else "an"
    for cls, key in (("tc-ca", "ca"), ("tc-op", "op"), ("tc-ma", "ma")):
        if cls in classes:
            return key
    if slug.startswith("glo-"):
        return "glo"
    return None  # series index pages and anything unclassified


def parse_page(path: Path, lang: str) -> dict[str, Any] | None:
    text = path.read_text(encoding="utf-8")
    cat = category_key(text, path.name)
    if cat is None:
        return None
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
    title = clean(str(item.get("headline", ""))) or clean(parser.meta.get("og:title")) or parser.h1
    if not title:
        return None
    url = urljoin(BASE_URL, parser.links.get("canonical") or f"/s/{lang}/{path.name}")
    if not url.startswith(BASE_URL + f"s/{lang}/"):
        return None
    series = SERIES_RE.search(text)
    series_href = SERIES_HREF_RE.search(text)
    return {
        "lang": lang, "url": url, "title": title, "cat": cat,
        "description": clean(parser.meta.get("description")) or clean(str(item.get("description", ""))) or "",
        "date": published[:10],
        "series": html.unescape(series.group(1)) if series else None,
        "series_url": urljoin(BASE_URL, html.unescape(series_href.group(1))) if series_href else None,
    }


def series_block(root: Path, lang: str, members: list[dict[str, Any]]) -> dict[str, Any] | None:
    """One entry for a series part published all at once (it counts as one piece)."""
    first = members[0]
    url = first["series_url"]
    if not url or not url.startswith(BASE_URL + f"s/{lang}/"):
        return None
    path = root / url[len(BASE_URL):]
    if not path.is_file():
        return None
    parser = ArticleHTMLParser()
    parser.feed(path.read_text(encoding="utf-8"))
    name = clean(parser.meta.get("og:title")) or parser.h1
    if not name:
        return None
    return {
        "lang": lang, "url": url, "title": SITE_SUFFIX_RE.sub("", name), "cat": "serie",
        "description": clean(parser.meta.get("description")) or first["description"],
        "date": first["date"], "series": T[lang]["block"].format(n=len(members)), "series_url": None,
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
    items.sort(key=lambda i: i["title"].casefold())
    items.sort(key=lambda i: CATEGORY_RANK[i["cat"]])
    items.sort(key=lambda i: i["date"], reverse=True)
    return items


def fmt_date(iso: str, lang: str) -> str:
    y, m, d = DATE_RE.match(iso).groups()
    return T[lang]["date"].format(d=int(d), m=T[lang]["months"][int(m) - 1], y=y)


def e(value: str) -> str:
    return html.escape(value, quote=True)


def render_lang(lang: str, items: list[dict[str, Any]]) -> str:
    t = T[lang]
    top, rest = items[0], items[1:LIST_SIZE + 1]
    dir_attr = ' dir="rtl"' if lang in RTL else ""
    meta = (f'<span class="c c-{top["cat"]}">{e(t["cat"][top["cat"]])}</span> · '
            f'<time datetime="{top["date"]}">{e(fmt_date(top["date"], lang))}</time>')
    series = f'<p class="ser">{e(top["series"])}</p>' if top["series"] else ""
    out = [f'<section class="v v-{lang}" lang="{lang}"{dir_attr}>',
           '<article class="top">',
           f'<p class="k">{e(t["latest"])}</p>',
           f'<p class="meta">{meta}</p>', series,
           f'<h2><a href="{e(top["url"])}">{e(top["title"])}</a></h2>',
           f'<p class="sum">{e(top["description"])}</p>',
           f'<a class="cta" href="{e(top["url"])}" data-umami-event="feed-cta-{lang}">{e(t["cta"][top["cat"]])}</a>',
           '</article>',
           f'<h3 class="lh">{e(t["list"])}</h3>', '<ol class="list">']
    for it in rest:
        ser = f'<span class="s">{e(it["series"])}</span>' if it["series"] else ""
        out.append(
            f'<li><a href="{e(it["url"])}"><span class="meta"><span class="c c-{it["cat"]}">{e(t["cat"][it["cat"]])}</span>'
            f' · <time datetime="{it["date"]}">{e(fmt_date(it["date"], lang))}</time></span>'
            f'<span class="t">{e(it["title"])}</span>{ser}</a></li>')
    cookie = (f' · <button type="button" class="ck" data-iwnla-cookie>{e(t["cookie"])}</button>'
              if t["cookie"] else "")
    out += ['</ol>', f'<p class="all"><a href="{t["home"]}">{e(t["all"])}</a></p>',
            '<aside class="follow">', f'<h3>{e(t["follow_h"])}</h3>', f'<p>{e(t["follow_p"])}</p>',
            '<div class="fb">',
            f'<a class="b tg" href="{TELEGRAM}" rel="noopener" data-umami-event="feed-telegram-{lang}">{e(t["telegram"])}</a>',
            f'<a class="b" href="/s/{lang}/feed.xml" type="application/rss+xml" data-umami-event="feed-rss-{lang}">{e(t["rss"])}</a>',
            f'<a class="b" href="{FACEBOOK}" rel="noopener" data-umami-event="feed-facebook-{lang}">Facebook</a>',
            f'<a class="b" href="{LINKEDIN}" rel="noopener" data-umami-event="feed-linkedin-{lang}">LinkedIn</a>',
            '</div></aside>',
            f'<footer><a href="{t["legal"][1]}">{e(t["legal"][0])}</a> · <a href="{t["privacy"][1]}">{e(t["privacy"][0])}</a>{cookie}</footer>',
            '</section>']
    return "\n".join(x for x in out if x)


def lang_css() -> str:
    show = ",".join(f"html[data-lang={l}] .v-{l}" for l in FEED_LANGS)
    active = ",".join(f"html[data-lang={l}] .sw a[data-l={l}]" for l in FEED_LANGS)
    return f".v{{display:none}}{show}{{display:revert}}{active}{{background:var(--blood);color:var(--bone);border-color:var(--ember)}}"


CSS = """
:root{--void:#080808;--deep:#0e0e0e;--surface:#141414;--line:#2a2a2a;--ash:#5a5a5a;--dust:#8a8a8a;--pale:#b8b4ac;--ghost:#d8d4cc;--bone:#ece8e0;--blood:#6b1414;--ember:#8b2020;--glow:#a83030}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--void);color:var(--ghost);font-family:'Source Serif 4',Georgia,serif;font-size:17px;line-height:1.5;padding-bottom:84px}
[lang=ar]{font-family:'Amiri','Source Serif 4',serif}[lang=he]{font-family:'Frank Ruhl Libre','Source Serif 4',serif}
a{color:inherit}.wrap{max-width:560px;margin:0 auto;padding:0 18px}
header{padding:16px 0 14px;text-align:center}
.logo{display:block;margin:0 auto;width:240px;max-width:72%;height:auto}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.sub{margin:8px 0 0;color:var(--dust);font-size:.9rem}
.sw{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin:12px 0 0}
.sw a{min-width:44px;padding:7px 8px;border:1px solid var(--line);border-radius:2px;font-size:.74rem;font-weight:600;letter-spacing:.1em;text-decoration:none;color:var(--dust);text-align:center}
.k{margin:0 0 10px;color:var(--glow);font-size:.72rem;font-weight:600;letter-spacing:.24em;text-transform:uppercase}
[lang=ar] .k,[lang=he] .k,[lang=zh] .k,[lang=ar] .c,[lang=he] .c,[lang=zh] .c,[lang=ar] .lh,[lang=he] .lh,[lang=zh] .lh{letter-spacing:0}
.top{margin-top:16px;border:1px solid var(--line);border-top:2px solid var(--ember);background:var(--surface);padding:16px 16px 18px}
.meta{margin:0;color:var(--dust);font-size:.78rem;letter-spacing:.06em}
.c{font-weight:600;letter-spacing:.14em;text-transform:uppercase}
.c-an{color:#7a8b96}.c-ca{color:#a8823c}.c-op{color:#8b7a96}.c-ma{color:#a83030}.c-glo,.c-doc{color:var(--pale)}.c-serie{color:var(--glow)}
.ser,.s{color:var(--pale);font-style:italic;font-size:.85rem}.ser{margin:4px 0 0}.s{display:block;margin-top:2px}
.top h2{font-family:'EB Garamond',serif;font-weight:600;font-size:1.65rem;line-height:1.15;color:var(--bone);margin:8px 0 8px}
[lang=ar] h2,[lang=ar] .t,[lang=he] h2,[lang=he] .t,[lang=zh] h2,[lang=zh] .t{font-family:inherit}
.top h2 a{text-decoration:none}
.sum{margin:0 0 16px;color:var(--pale);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.cta{display:block;text-align:center;background:var(--blood);border:1px solid var(--ember);color:var(--bone);text-decoration:none;font-weight:600;font-size:.9rem;letter-spacing:.06em;padding:15px 16px;border-radius:2px}
.cta::after{content:" →"}[dir=rtl] .cta::after{content:" ←"}
.cta:active,.cta:hover{background:var(--ember)}
.lh{margin:26px 0 4px;color:var(--dust);font-size:.72rem;font-weight:600;letter-spacing:.24em;text-transform:uppercase}
.list{list-style:none;margin:0;padding:0}
.list li{border-bottom:1px solid var(--line)}
.list a{display:block;padding:13px 0;text-decoration:none}
.list .meta{margin:0 0 3px;font-size:.72rem}
.t{display:block;color:var(--bone);font-family:'EB Garamond',serif;font-size:1.16rem;line-height:1.25}
.all{margin:18px 0 0;text-align:center}.all a{color:var(--glow);font-size:.9rem}
.follow{margin:28px 0 0;padding:18px;background:var(--surface);border:1px solid var(--line);border-inline-start:2px solid var(--ember)}
.follow h3{margin:0 0 6px;font-family:'EB Garamond',serif;font-size:1.25rem;color:var(--bone);font-weight:600}
[lang=ar] .follow h3,[lang=he] .follow h3,[lang=zh] .follow h3{font-family:inherit}
.follow p{margin:0 0 14px;color:var(--pale);font-size:.92rem}
.fb{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.b{display:block;text-align:center;text-decoration:none;border:1px solid var(--line);color:var(--ghost);padding:12px 6px;font-size:.84rem;font-weight:600;border-radius:2px}
.b.tg{grid-column:1/-1;background:var(--blood);border-color:var(--ember);color:var(--bone)}
footer{margin:24px 0 0;padding:16px 0;border-top:1px solid var(--line);text-align:center;font-size:.8rem;color:var(--ash)}
footer a{color:var(--dust)}.ck{background:none;border:0;padding:0;color:var(--dust);font:inherit;text-decoration:underline;cursor:pointer}
#bar{position:fixed;left:0;right:0;bottom:0;z-index:200;background:rgba(8,8,8,.97);border-top:1px solid var(--blood);padding:10px 14px calc(10px + env(safe-area-inset-bottom))}
#bar .in{max-width:560px;margin:0 auto;display:flex;align-items:center;gap:10px}
#bar p{flex:1;margin:0;font-size:.86rem;color:var(--ghost)}
#bar .go{background:var(--blood);border:1px solid var(--ember);color:var(--bone);text-decoration:none;font-weight:600;font-size:.82rem;padding:9px 16px;border-radius:2px;white-space:nowrap}
#bar .x{background:none;border:0;color:var(--dust);font-size:1.3rem;line-height:1;padding:6px;cursor:pointer}
html.nobar #bar{display:none}html.nobar body{padding-bottom:0}
"""

LANGS_JS = json.dumps(list(FEED_LANGS))
NOG_JS = json.dumps(sorted(NO_GOOGLE))

# Picks the view before first paint. consent.js (which can load Google Analytics
# after consent) is only injected for languages other than RU/ZH.
HEAD_JS = ("(function(){var L=" + LANGS_JS + ",N=" + NOG_JS + ",d=document.documentElement,l='it';"
           "function ok(x){return L.indexOf(x)>-1}"
           "try{var q=new URLSearchParams(location.search).get('lang');"
           "if(ok(q)){l=q}else{var s=localStorage.getItem('iwnla_feed_lang');"
           "if(ok(s)){l=s}else{var n=navigator.languages||[navigator.language||'it'];"
           "for(var i=0;i<n.length;i++){var c=String(n[i]).slice(0,2).toLowerCase();if(c==='iw')c='he';if(ok(c)){l=c;break}}}}}catch(x){}"
           "d.lang=l;d.setAttribute('data-lang',l);"
           "try{if(sessionStorage.getItem('iwnla_feed_bar')==='0')d.className+=' nobar'}catch(x){}"
           "window.iwnlaFeedConsent=function(x){if(N.indexOf(x)>-1||window.iwnlaFeedConsentOn)return;"
           "window.iwnlaFeedConsentOn=1;var c=document.createElement('script');c.src='/js/consent.js';c.defer=true;"
           "document.head.appendChild(c)};window.iwnlaFeedConsent(l)})();")

BODY_JS = ("(function(){var d=document.documentElement;"
           "document.querySelectorAll('.sw a').forEach(function(a){a.addEventListener('click',function(ev){"
           "ev.preventDefault();var l=a.getAttribute('data-l');d.lang=l;d.setAttribute('data-lang',l);"
           "window.iwnlaFeedConsent(l);"
           "try{localStorage.setItem('iwnla_feed_lang',l);history.replaceState(null,'','?lang='+l)}catch(x){}})});"
           "var x=document.querySelector('#bar .x');if(x)x.addEventListener('click',function(){d.className+=' nobar';"
           "try{sessionStorage.setItem('iwnla_feed_bar','0')}catch(e){}})})();")


def build_page(root: Path) -> str:
    views = {lang: collect(root, lang) for lang in FEED_LANGS}
    for lang, items in views.items():
        if len(items) < LIST_SIZE + 1:
            raise SystemExit(f"Only {len(items)} publications found for {lang}; page not written.")
    it_items = views["it"][:LIST_SIZE + 1]
    description = ("Le ultime analisi e notizie di I Will Not Look Away su diritto internazionale "
                   "e geopolitica, dalla più recente. In 11 lingue.")
    title = "I Will Not Look Away — Le ultime pubblicazioni"
    jsonld = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "@id": PAGE_URL, "url": PAGE_URL, "name": title, "description": description,
        "inLanguage": list(FEED_LANGS),
        "isPartOf": {"@type": "WebSite", "name": "I Will Not Look Away", "url": BASE_URL},
        "publisher": {"@type": "Organization", "name": "I Will Not Look Away", "url": BASE_URL,
                      "logo": {"@type": "ImageObject", "url": BASE_URL + "logo.png"}},
        "mainEntity": {"@type": "ItemList", "itemListOrder": "https://schema.org/ItemListOrderDescending",
                       "numberOfItems": len(it_items),
                       "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": i["url"], "name": i["title"]}
                                           for n, i in enumerate(it_items)]},
    }
    locales = ["en_GB", "fr_FR", "de_DE", "es_ES", "pt_PT", "tr_TR", "ru_RU", "zh_CN", "ar_AR", "he_IL"]
    rss_links = "\n".join(
        f'<link rel="alternate" type="application/rss+xml" title="I Will Not Look Away — {l.upper()}" href="{BASE_URL}s/{l}/feed.xml"/>'
        for l in FEED_LANGS)
    locale_tags = "\n".join(f'<meta property="og:locale:alternate" content="{x}"/>' for x in locales)
    head = f"""<!DOCTYPE html>
<html lang="it" data-lang="it">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>
<script>{HEAD_JS}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="b2509e95-d74b-4969-993d-0af16b77907d" data-domains="iwillnotlookaway.org"></script>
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
{locale_tags}
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{e(title)}"/>
<meta name="twitter:description" content="{e(description)}"/>
<meta name="twitter:image" content="{OG_IMAGE}"/>
<link rel="icon" href="/favicon.ico" sizes="any"/>
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png"/>
<link rel="apple-touch-icon" href="/apple-touch-icon.png"/>
{rss_links}
<link rel="stylesheet" href="/assets/fonts/fonts.css"/>
<style>{CSS.strip()}
{lang_css()}</style>
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
</head>"""
    switch = "".join(
        f'<a href="?lang={l}" data-l="{l}" hreflang="{l}" lang="{l}" title="{e(T[l]["name"])}">{SWITCH_LABEL.get(l, l.upper())}</a>'
        for l in FEED_LANGS)
    subs = "".join(f'<span class="v v-{l}" lang="{l}">{e(T[l]["sub"])}</span>' for l in FEED_LANGS)
    bar_txt = "".join(f'<span class="v v-{l}" lang="{l}">{e(T[l]["bar"])}</span>' for l in FEED_LANGS)
    bar_btn = "".join(f'<span class="v v-{l}" lang="{l}">{e(T[l]["bar_btn"])}</span>' for l in FEED_LANGS)
    sections = "\n".join(render_lang(l, views[l]) for l in FEED_LANGS)
    body = f"""<body>
<div class="wrap">
<header>
<a href="/" aria-label="I Will Not Look Away"><img class="logo" src="/logo.png" width="1603" height="539" alt="I Will Not Look Away"/></a>
<h1 class="vh">I Will Not Look Away — Le ultime pubblicazioni / Latest publications</h1>
<p class="sub">{subs}</p>
<nav class="sw" aria-label="Lingua / Language">{switch}</nav>
</header>
<main>
{sections}
</main>
</div>
<div id="bar" role="region" aria-label="Telegram"><div class="in">
<p>{bar_txt}</p>
<a class="go" href="{TELEGRAM}" rel="noopener" data-umami-event="feed-telegram-bar">{bar_btn}</a>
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
