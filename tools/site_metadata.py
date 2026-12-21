"""Refresh crawler metadata in the checked-in HTML and XML."""

import argparse
from html import escape
from pathlib import Path
import re
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://antdp97.github.io/nestbaby-site/"
PAGES = ("index.html", "support.html", "privacy.html", "delete-account.html", "404.html")
LANGUAGES = ("en", "vi")
MARKER = re.compile(r"(<!-- URL metadata: start -->\n).*?(  <!-- URL metadata: end -->)", re.S)
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML_NS = "http://www.w3.org/1999/xhtml"


def page_path(language, page):
    return ("vi/" if language == "vi" else "") + page


def page_url(language, page):
    path = page_path(language, page).removesuffix("index.html")
    return urljoin(SITE_URL, path)


def alternates(page):
    return {language: page_url(language, page) for language in LANGUAGES} | {
        "x-default": page_url("en", page),
    }


def metadata(html, language, page):
    title = re.search(r"<title>([^<]+)</title>", html).group(1)
    description = re.search(r'<meta name="description" content="([^"]+)">', html).group(1)
    url = escape(page_url(language, page), quote=True)
    image = escape(urljoin(SITE_URL, f"assets/landing/og-{language}.png"), quote=True)
    locale = "vi_VN" if language == "vi" else "en_US"
    image_alt = "Biểu tượng xe nôi NestBaby trên nền màu tím nhạt" if language == "vi" else "NestBaby stroller icon on lavender"
    tags = [f'<link rel="canonical" href="{url}">']
    tags.extend(
        f'<link rel="alternate" hreflang="{lang}" href="{escape(href, quote=True)}">'
        for lang, href in alternates(page).items()
    )
    for key, value in {
        "type": "website", "site_name": "NestBaby", "locale": locale, "url": url,
        "title": title, "description": description, "image": image,
        "image:width": "1200", "image:height": "630", "image:alt": image_alt,
    }.items():
        tags.append(f'<meta property="og:{key}" content="{value}">')
    for key, value in {
        "card": "summary_large_image", "title": title, "description": description,
        "image": image, "image:alt": image_alt,
    }.items():
        tags.append(f'<meta name="twitter:{key}" content="{value}">')
    return "".join(f"  {tag}\n" for tag in tags)


def sitemap():
    ET.register_namespace("xhtml", XHTML_NS)
    root = ET.Element("urlset", {"xmlns": SITEMAP_NS})
    for language in LANGUAGES:
        for page in PAGES:
            if page == "404.html":
                continue
            url = ET.SubElement(root, "url")
            ET.SubElement(url, "loc").text = page_url(language, page)
            for lang, href in alternates(page).items():
                ET.SubElement(url, f"{{{XHTML_NS}}}link", rel="alternate", hreflang=lang, href=href)
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def generated_files():
    for language in LANGUAGES:
        for page in PAGES:
            path = ROOT / page_path(language, page)
            html = path.read_text(encoding="utf-8")
            refreshed, count = MARKER.subn(
                lambda match: match[1] + metadata(html, language, page) + match[2], html
            )
            if count != 1:
                raise ValueError(f"Expected one URL metadata block in {path.relative_to(ROOT)}")
            yield path, refreshed
    yield ROOT / "sitemap.xml", sitemap()
    yield ROOT / "robots.txt", f"User-agent: *\nDisallow:\nSitemap: {urljoin(SITE_URL, 'sitemap.xml')}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check for stale metadata without writing files")
    args = parser.parse_args()
    stale = []
    for path, expected in generated_files():
        if path.is_file() and path.read_text(encoding="utf-8") == expected:
            continue
        stale.append(str(path.relative_to(ROOT)))
        if not args.check:
            path.write_text(expected, encoding="utf-8")
    if stale and args.check:
        parser.exit(1, "Refresh URL metadata in " + ", ".join(stale) + "\n")


if __name__ == "__main__":
    main()
