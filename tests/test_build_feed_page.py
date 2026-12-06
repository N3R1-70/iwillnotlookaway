import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.build_feed_page import LIST_SIZE, build_page, collect

ROOT = Path(__file__).resolve().parents[1]


def page(lang, slug, title, date, cat="ANALISI", jtype="NewsArticle", series=None, series_href=None):
    nav = ""
    if series:
        nav = (f'<p class="serie-top"><a href="{series_href}">{series}</a></p>'
               f'<nav class="serie-nav" aria-label="{series}"></nav>')
    return f'''<!doctype html><html lang="{lang}"><head>
<link rel="canonical" href="https://iwillnotlookaway.org/s/{lang}/{slug}.html">
<meta name="description" content="Descr {title}">
<script type="application/ld+json">{{"@type":"{jtype}","headline":"{title}","datePublished":"{date}"}}</script>
</head><body><p class="cat">{cat}</p>{nav}<h1>{title}</h1></body></html>'''


class FeedPageTests(unittest.TestCase):
    def make_site(self, root):
        for lang in ("it", "en"):
            d = root / "s" / lang
            d.mkdir(parents=True)
            for n in range(20):
                (d / f"nd-{n}.html").write_text(page(lang, f"nd-{n}", f"T{n:02d}", f"2026-10-{n + 1:02d}"), encoding="utf-8")
            (d / "op-x.html").write_text(page(lang, "op-x", "Opinion", "2026-11-01", "OPINIONE", "OpinionNewsArticle"), encoding="utf-8")
            (d / "glo-x.html").write_text(page(lang, "glo-x", "Glossario", "2026-11-02", "GLOSSARIO", "Article"), encoding="utf-8")
            (d / "nd-y.html").write_text(page(lang, "nd-y", "Main", "2026-11-02"), encoding="utf-8")
            (d / "serie-a.html").write_text(page(lang, "serie-a", "Index", "2026-11-03", "SERIE"), encoding="utf-8")
            for k in (1, 2):
                (d / f"nd-s{k}.html").write_text(page(lang, f"nd-s{k}", f"S{k}", "2026-11-03",
                    series=f"Serie «Blocco» · {k} di 2", series_href=f"/s/{lang}/serie-a.html"), encoding="utf-8")

    def test_order_series_block_and_categories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_site(root)
            items = collect(root, "it")
            self.assertEqual(items[0]["cat"], "serie")           # block collapsed, newest
            self.assertEqual(items[0]["title"], "Blocco")
            self.assertEqual([i["title"] for i in items[1:3]], ["Main", "Glossario"])  # glossary after main piece
            self.assertEqual(items[3]["cat"], "op")              # opinions included
            self.assertFalse(any(i["title"] == "Index" for i in items))
            dates = [i["date"] for i in items]
            self.assertEqual(dates, sorted(dates, reverse=True))

    def test_page_is_deterministic_with_valid_jsonld(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_site(root)
            html1, html2 = build_page(root), build_page(root)
            self.assertEqual(html1, html2)
            raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', html1, re.S).group(1)
            data = json.loads(raw)
            self.assertEqual(data["mainEntity"]["numberOfItems"], LIST_SIZE + 1)
            for lang in ("it", "en"):
                section = re.search(rf'<section class="v v-{lang}".*?</section>', html1, re.S).group(0)
                self.assertEqual(section.count('<li>'), LIST_SIZE)
            self.assertIn('<link rel="canonical" href="https://iwillnotlookaway.org/feed/"/>', html1)

    def test_committed_page_matches_site(self):
        committed = ROOT / "feed" / "index.html"
        if not committed.exists():
            self.skipTest("feed/index.html not built yet")
        self.assertEqual(committed.read_text(encoding="utf-8"), build_page(ROOT))


if __name__ == "__main__":
    unittest.main()
