#!/usr/bin/env python3
"""Build a deterministic multilingual catalog from published site HTML.

Only pages carrying Article/NewsArticle JSON-LD are included. Translation groups
are keyed by the Italian canonical URL declared in hreflang, never by slug or
feed ordering. Uses only the Python standard library.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

BASE_URL = "https://iwillnotlookaway.org/"
LANGUAGES = ("it", "en", "fr", "de", "zh", "ar", "es", "pt", "tr", "he", "ru")
ARTICLE_TYPES = {"Article", "NewsArticle", "ReportageNewsArticle", "AnalysisNewsArticle", "OpinionNewsArticle"}

def clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = re.sub(r"\s+", " ", value).strip()
    return value or None

class ArticleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.meta_tags: list[str] = []
        self.links: dict[str, str] = {}
        self.json_ld: list[str] = []
        self.script_depth = 0
        self.script_parts: list[str] = []
        self.capture: str | None = None
        self.capture_parts: list[str] = []
        self.h1: str | None = None
        self.category: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            key = a.get("name", "").lower() or a.get("property", "").lower()
            if key and a.get("content"):
                self.meta[key] = a["content"]
                if key == "article:tag":
                    value = clean(a["content"])
                    if value:
                        self.meta_tags.append(value)
        elif tag == "link":
            rel = set(a.get("rel", "").lower().split())
            if "canonical" in rel and a.get("href"):
                self.links["canonical"] = a["href"]
            if "alternate" in rel and a.get("hreflang") and a.get("href"):
                self.links[a["hreflang"].lower()] = a["href"]
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.script_depth += 1
            self.script_parts = []
        elif tag == "h1":
            self.capture = "h1"
            self.capture_parts = []
        elif tag == "p" and "cat" in a.get("class", "").split():
            self.capture = "category"
            self.capture_parts = []

    def handle_data(self, data: str) -> None:
        if self.script_depth:
            self.script_parts.append(data)
        if self.capture:
            self.capture_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.script_depth:
            self.script_depth -= 1
            if not self.script_depth:
                value = "".join(self.script_parts).strip()
                if value:
                    self.json_ld.append(value)
                self.script_parts = []
        if tag == "h1" and self.capture == "h1":
            self.h1 = clean("".join(self.capture_parts))
            self.capture = None
        elif tag == "p" and self.capture == "category":
            self.category = clean("".join(self.capture_parts))
            self.capture = None

def find_article(value: Any) -> dict[str, Any] | None:
    if isinstance(value, list):
        for item in value:
            found = find_article(item)
            if found:
                return found
    elif isinstance(value, dict):
        types = value.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if any(str(t).rsplit("/", 1)[-1] in ARTICLE_TYPES for t in types):
            return value
        for key in ("@graph", "mainEntity", "mainEntityOfPage"):
            if key in value:
                found = find_article(value[key])
                if found:
                    return found
    return None

def parse_page(path: Path, root: Path) -> dict[str, Any] | None:
    relative = path.relative_to(root).as_posix()
    match = re.match(r"^s/([a-z]{2})/[^/]+\.html$", relative)
    if not match or match.group(1) not in LANGUAGES:
        return None
    lang = match.group(1)
    parser = ArticleHTMLParser()
    try:
        parser.feed(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return None
    article = None
    for raw in parser.json_ld:
        try:
            article = find_article(json.loads(raw))
        except json.JSONDecodeError:
            continue
        if article:
            break
    if not article:
        return None

    canonical = urljoin(BASE_URL, parser.links.get("canonical", f"/{relative}"))
    parsed = urlparse(canonical)
    if parsed.scheme != "https" or parsed.netloc != "iwillnotlookaway.org":
        return None
    alternates = {
        key: urljoin(BASE_URL, value)
        for key, value in parser.links.items()
        if key in LANGUAGES or key == "x-default"
    }
    # The Italian page is the only authoritative group anchor. A translated
    # page must explicitly advertise hreflang="it"; x-default is not a
    # reliable substitute because it may point to a language-neutral page.
    italian_url = canonical if lang == "it" else alternates.get("it")
    if not italian_url:
        return None
    italian_parsed = urlparse(italian_url)
    if (
        italian_parsed.scheme != "https"
        or italian_parsed.netloc != "iwillnotlookaway.org"
        or not re.match(r"^/s/it/[^/]+\.html$", italian_parsed.path)
    ):
        return None
    title = clean(str(article.get("headline", ""))) or clean(parser.meta.get("og:title")) or parser.h1
    if not title:
        return None
    published = clean(str(article.get("datePublished", "")))
    image = parser.meta.get("og:image")
    if image:
        image = urljoin(BASE_URL, image)
    return {
        "lang": lang, "canonical_url": canonical, "italian_url": italian_url,
        "title": title,
        "description": clean(parser.meta.get("description")) or clean(str(article.get("description", ""))),
        "category": parser.category, "image": image,
        "date_published": published,
        "date_source": "jsonld.datePublished" if published else None,
        "date_modified": clean(str(article.get("dateModified", ""))),
        "tags": sorted(set(parser.meta_tags)), "alternates": alternates,
    }

def build_catalog(root: Path) -> dict[str, Any]:
    pages = []
    for path in sorted((root / "s").glob("*/*.html")):
        page = parse_page(path, root)
        if page:
            pages.append(page)

    groups: dict[str, dict[str, dict[str, Any]]] = {}
    for page in pages:
        group = groups.setdefault(page["italian_url"], {})
        previous = group.get(page["lang"])
        if previous is None or page["canonical_url"] == page["alternates"].get(page["lang"]):
            group[page["lang"]] = page

    articles = []
    for italian_url, variants_by_lang in groups.items():
        italian = variants_by_lang.get("it")
        if not italian:
            continue
        variants = []
        for lang in LANGUAGES:
            page = variants_by_lang.get(lang)
            if not page:
                continue
            if lang != "it" and italian["alternates"].get(lang) != page["canonical_url"]:
                continue
            variants.append({
                "lang": lang, "title": page["title"], "description": page["description"],
                "category": page["category"], "image": page["image"],
                "canonical_url": page["canonical_url"],
                "date_published": page["date_published"], "date_source": page["date_source"],
                "date_modified": page["date_modified"], "tags": page["tags"],
            })
        if not variants:
            continue
        articles.append({
            "id": hashlib.sha256(italian_url.encode("utf-8")).hexdigest()[:20],
            "status": "PUBLISHED_EXTERNAL", "primary_language": "it",
            "primary_url": italian_url, "title": italian["title"],
            "description": italian["description"], "category": italian["category"],
            "image": italian["image"], "date_published": italian["date_published"],
            "date_source": italian["date_source"], "date_modified": italian["date_modified"],
            "available_languages": [v["lang"] for v in variants],
            "translation_count": len(variants), "variants": variants,
        })
    articles.sort(key=lambda item: (item["date_published"] or "", item["title"].casefold()), reverse=True)
    return {
        "schema_version": 1, "source": "published_site_html",
        "site": BASE_URL.rstrip("/"), "languages": list(LANGUAGES),
        "article_count": len(articles),
        "variant_count": sum(item["translation_count"] for item in articles),
        "articles": articles,
    }

def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root")
    cli.add_argument("--output", type=Path, default=Path("data/archive.json"), help="Output JSON path")
    cli.add_argument("--strict", action="store_true", help="Fail if no published articles are found")
    args = cli.parse_args()
    root = args.root.resolve()
    output = args.output if args.output.is_absolute() else root / args.output
    catalog = build_catalog(root)
    if args.strict and not catalog["article_count"]:
        raise SystemExit("No published NewsArticle pages found; archive was not written.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {catalog['article_count']} articles and {catalog['variant_count']} language variants to {output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
