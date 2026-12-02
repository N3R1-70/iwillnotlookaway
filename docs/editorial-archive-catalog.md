# Editorial archive catalog

## Purpose

Generate a read-only JSON catalog of articles already published on the I Will Not Look Away website. The catalog is a static-site data product; it does not create editorial requests and does not interact with the editorial queue, D1, agents, or approval workflow.

## Source and grouping

- Source pages: `s/{lang}/*.html`.
- A page is eligible only when its JSON-LD declares an `Article` or `NewsArticle` type.
- Translation groups are anchored to the Italian canonical URL advertised by `hreflang="it"` (or the page canonical for an Italian page).
- Each translated variant is included only when the Italian page advertises that exact canonical URL for its language.
- A translated page must explicitly advertise the Italian URL through `hreflang="it"`; `x-default` is never treated as proof of Italian identity. The Italian anchor must be an HTTPS URL on `iwillnotlookaway.org` under `/s/it/`.
- Slugs and feed ordering are never used as translation identifiers.
- Pages without an Italian identity anchor are omitted rather than guessed.

## Output

The generator writes `data/archive.json` with schema version 1. Each article includes:

- Stable `id`: first 20 hexadecimal characters of SHA-256 over the Italian canonical URL.
- `status: PUBLISHED_EXTERNAL`: marks pre-existing published content, separate from new editorial runs.
- Primary Italian title, description, category, image and dates.
- `date_source`: `jsonld.datePublished` when the source page provides it; otherwise null. No Git commit date is substituted.
- `available_languages`, `translation_count` and per-language `variants` with canonical URL, title, description, category, image, dates and tags.

Missing translations remain missing; the generator does not fabricate placeholders or assume all 11 languages exist.

## Run locally

```bash
python scripts/build_archive.py --root . --output data/archive.json --strict
python -m unittest discover -s tests -v
```

## Automation

The GitHub Actions workflow runs when published HTML pages or the generator change on `main`, and can also be started manually. It rebuilds the catalog, runs the tests, and commits `data/archive.json` only when its content changes.

The workflow does not deploy the site, modify Cloudflare, call the editorial API, or write to the editorial queue. The generated JSON is served as a static file from the site's `/data/archive.json` path once the branch containing it is merged and the site's normal static hosting has refreshed.
