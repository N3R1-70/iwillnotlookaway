import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.build_feed_page import FEED_LANGS, LIST_SIZE, build_page, collect

ROOT = Path(__file__).resolve().parents[1]
CLASSES = {"an": "cat tc-an", "op": "cat tc-op", "glo": "cat", "serie": "cat"}


def page(lang, slug, title, date, cat="an", jtype="NewsArticle", series=None, series_href=None):
    nav = ""
    if series:
        nav = (f'<p class="serie-top"><a href="{series_href}">{series}</a></p>'
               f'<nav class="serie-nav" id="serie" aria-label="{series}"></nav>')
    return f'''<!doctype html><html lang="{lang}"><head>
<link rel="canonical" href="https://iwillnotlookaway.org/s/{lang}/{slug}.html">
<meta name="description" content="Descr {title}">
<meta property="og:title" content="{title} — I Will Not Look Away">
<script type="application/ld+json">{{"@type":"{jtype}","headline":"{title}","datePublished":"{date}"}}</script>
</head><body><p class="{CLASSES[cat]}">LABEL</p>{nav}<h1>{title}</h1></body></html>'''


class FeedPageTests(unittest.TestCase):
    def make_site(self, root):
        for lang in FEED_LANGS:
            d = root / "s" / lang
            d.mkdir(parents=True)
            w = lambda name, text: (d / name).write_text(text, encoding="utf-8")
            for n in range(20):
                w(f"nd-{n}.html", page(lang, f"nd-{n}", f"T{n:02d}", f"2026-10-{n + 1:02d}"))
            w("op-x.html", page(lang, "op-x", "Opinion", "2026-11-01", "op", "OpinionNewsArticle"))
            w("glo-x.html", page(lang, "glo-x", "Glossario", "2026-11-02", "glo", "Article"))
            w("nd-y.html", page(lang, "nd-y", "Main", "2026-11-02"))
            w("serie-a.html", page(lang, "serie-a", "Blocco", "2026-11-03", "serie", "CollectionPage"))
            for k in (1, 2):
                w(f"nd-s{k}.html", page(lang, f"nd-s{k}", f"S{k}", "2026-11-03",
                                        series=f"Serie «Blocco» · {k} di 2", series_href=f"/s/{lang}/serie-a.html"))

    def test_order_series_block_and_categories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_site(root)
            for lang in FEED_LANGS:
                items = collect(root, lang)
                self.assertEqual(items[0]["cat"], "serie")       # block collapsed, newest
                self.assertEqual(items[0]["title"], "Blocco")     # site suffix stripped
                self.assertEqual([i["title"] for i in items[1:3]], ["Main", "Glossario"])
                self.assertEqual(items[3]["cat"], "op")           # opinions included
                self.assertEqual(sum(1 for i in items if i["title"] == "Blocco"), 1)
                dates = [i["date"] for i in items]
                self.assertEqual(dates, sorted(dates, reverse=True))

    def test_page_is_deterministic_with_valid_jsonld(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_site(root)
            html1, html2 = build_page(root), build_page(root)
            self.assertEqual(html1, html2)
            raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', html1, re.S).group(1)
            self.assertEqual(json.loads(raw)["mainEntity"]["numberOfItems"], LIST_SIZE + 1)
            for lang in FEED_LANGS:
                section = re.search(rf'<section class="v v-{lang}".*?</section>', html1, re.S).group(0)
                self.assertEqual(section.count('<li>'), LIST_SIZE)
                self.assertEqual('dir="rtl"' in section.split(">", 1)[0], lang in ("ar", "he"))
                # RU/ZH: no cookie-manager button (no Google infrastructure there)
                self.assertEqual("data-iwnla-cookie" in section, lang not in ("ru", "zh"))
            self.assertNotIn('src="/js/consent.js"', html1)  # injected by script, never for RU/ZH
            self.assertIn('<link rel="canonical" href="https://iwillnotlookaway.org/feed/"/>', html1)

    def test_committed_page_matches_site(self):
        committed = ROOT / "feed" / "index.html"
        if not committed.exists():
            self.skipTest("feed/index.html not built yet")
        self.assertEqual(committed.read_text(encoding="utf-8"), build_page(ROOT))


if __name__ == "__main__":
    unittest.main()
