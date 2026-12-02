import tempfile
import unittest
from pathlib import Path
from scripts.build_archive import LANGUAGES, build_catalog

def page(lang, title, canonical, alternates):
    links = f'<link rel="canonical" href="{canonical}">'
    for code, url in alternates.items():
        links += f'<link rel="alternate" hreflang="{code}" href="{url}">'
    return f'''<!doctype html><html lang="{lang}"><head>
<meta name="description" content="Description {lang}">
<meta property="og:title" content="{title}">
<meta property="og:image" content="https://iwillnotlookaway.org/image-{lang}.jpg">
{links}<script type="application/ld+json">{{"@type":"NewsArticle","headline":"{title}","datePublished":"2026-12-02"}}</script>
</head><body><p class="cat tc-an">ANALISI</p><h1>{title}</h1></body></html>'''

class BuildArchiveTests(unittest.TestCase):
    def test_groups_by_italian_hreflang_not_slug_or_feed_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            it_url = "https://iwillnotlookaway.org/s/it/articolo-it.html"
            en_url = "https://iwillnotlookaway.org/s/en/different-slug-en.html"
            alternates = {"it": it_url, "en": en_url, "x-default": it_url}
            (root / "s/it").mkdir(parents=True)
            (root / "s/en").mkdir(parents=True)
            (root / "s/it/articolo-it.html").write_text(page("it", "Titolo IT", it_url, alternates), encoding="utf-8")
            (root / "s/en/different-slug-en.html").write_text(page("en", "Title EN", en_url, alternates), encoding="utf-8")
            catalog = build_catalog(root)
            self.assertEqual(catalog["article_count"], 1)
            article = catalog["articles"][0]
            self.assertEqual(article["primary_url"], it_url)
            self.assertEqual(article["available_languages"], ["it", "en"])
            self.assertEqual(article["status"], "PUBLISHED_EXTERNAL")

    def test_ignores_non_article_pages_and_orphan_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "s/en").mkdir(parents=True)
            (root / "s/en/page.html").write_text('<html><head><link rel="canonical" href="https://iwillnotlookaway.org/s/en/page.html"></head><body>Index</body></html>', encoding="utf-8")
            self.assertEqual(build_catalog(root)["article_count"], 0)

    def test_does_not_use_x_default_or_external_url_as_italian_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "s/en").mkdir(parents=True)
            en_url = "https://iwillnotlookaway.org/s/en/page.html"
            italian_url = "https://iwillnotlookaway.org/s/it/page.html"
            x_default_only = {"x-default": italian_url}
            (root / "s/en/page.html").write_text(
                page("en", "Title EN", en_url, x_default_only), encoding="utf-8"
            )
            self.assertEqual(build_catalog(root)["article_count"], 0)

            external_italian = {"it": "https://example.com/s/it/page.html"}
            (root / "s/en/page.html").write_text(
                page("en", "Title EN", en_url, external_italian), encoding="utf-8"
            )
            self.assertEqual(build_catalog(root)["article_count"], 0)

    def test_language_registry_has_eleven_languages(self):
        self.assertEqual(len(LANGUAGES), 11)
        self.assertEqual(LANGUAGES[0], "it")

if __name__ == "__main__":
    unittest.main()
