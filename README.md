# NestBaby public website

This repository is the source of truth for the public landing, support, privacy and account-deletion pages. The copies in the NestBaby app repository under `docs/` are stale. Keep the public `privacy.html` and `support.html` paths available because the app and store listing link to them.

| Path | Contents |
| --- | --- |
| `index.html`, `vi/index.html` | English and Vietnamese landing pages |
| `support.html`, `vi/support.html` | Help centre, email template and matching FAQ structured data |
| `privacy.html`, `vi/privacy.html` | Authoritative English policy and Vietnamese summary |
| `delete-account.html`, `vi/delete-account.html` | Account and data deletion instructions |
| `404.html`, `vi/404.html` | Page-not-found screens |
| `assets/site.css`, `assets/landing/` | Shared styles, store badges, screenshots, paper artwork and social cards |
| `robots.txt`, `sitemap.xml` | Crawler instructions and page discovery |
| `tools/site_metadata.py`, `tools/check_links.py` | Optional metadata refresh and offline site checks |

## Preview and check

From the repository root with Python 3.9 or later:

```sh
python3 -m http.server 8000
```

Open [the local preview](http://localhost:8000/) or [the Vietnamese preview](http://localhost:8000/vi/). The site serves the checked-in HTML and CSS directly.

```sh
python3 -B tools/check_links.py
```

The checker validates the HTML structure, local links and fragments, assets and generated crawler metadata. When updating an FAQ, edit its visible answer and the corresponding FAQPage JSON-LD.

## Deploy or move the site

Publish the repository root on GitHub Pages using the configured publishing branch. GitHub Pages serves the files directly.

`SITE_URL` in `tools/site_metadata.py` is the source for the public base URL, including any project path and a trailing slash. To move to a custom domain, set that one value, run the following commands, and review and publish the regenerated metadata alongside the site. Run the refresh after changing a page title or description as well.

```sh
python3 -B tools/site_metadata.py
python3 -B tools/check_links.py
```

The refresh writes canonical, hreflang, Open Graph and Twitter URLs, plus `sitemap.xml` and `robots.txt`. GitHub Pages project sites expose this repository’s `robots.txt` under the project path. On a custom domain served at its root, crawlers can discover it at the standard location. Internal navigation and asset paths stay relative.
