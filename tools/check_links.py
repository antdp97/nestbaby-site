"""Check the static site from disk without making network requests."""

from collections import Counter
from html.parser import HTMLParser
import json
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit

from site_metadata import LANGUAGES, PAGES, ROOT, SITE_URL, generated_files, page_path, page_url

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
EXTERNAL_ASSETS = {"fonts.googleapis.com", "fonts.gstatic.com"}
SITE_PATH = urlsplit(SITE_URL).path


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.stack = []
        self.ids = set()
        self.refs = []
        self.elements = Counter()
        self.errors = []
        self.questions = []
        self.faq = []
        self.lang = ""
        self.ld_json = False
        self.feed(html)
        self.close()
        if self.stack:
            self.errors.append("Unclosed elements: " + ", ".join(self.stack))

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        self.elements[tag] += 1
        if len(attr) != len(attrs):
            self.errors.append(f"Duplicate attribute on {tag}")
        if tag not in VOID:
            self.stack.append(tag)
        if tag == "html":
            self.lang = attr.get("lang")
        if tag == "img" and "alt" not in attr:
            self.errors.append("Image without alt attribute")
        if tag == "meta":
            key = attr.get("property") or attr.get("name")
            self.elements[f"meta:{key}"] += 1
            if key in {"og:url", "og:image", "twitter:image"}:
                self.refs.append((attr["content"], "metadata"))
        if tag == "link" and attr.get("rel") in {"canonical", "alternate"}:
            self.refs.append((attr["href"], "metadata"))
        else:
            for key in ("href", "src", "poster"):
                if key in attr:
                    self.refs.append((attr[key], "link" if tag == "a" else "asset"))
        if "id" in attr:
            if attr["id"] in self.ids:
                self.errors.append(f"Duplicate id: {attr['id']}")
            self.ids.add(attr["id"])
        for target in attr.get("aria-labelledby", "").split():
            self.refs.append(("#" + target, "link"))
        if tag == "script":
            self.ld_json = attr.get("type") == "application/ld+json"

    def handle_endtag(self, tag):
        if not self.stack or tag != self.stack[-1]:
            self.errors.append(f"Unexpected closing tag </{tag}> at line {self.getpos()[0]}")
        else:
            self.stack.pop()
        if tag == "script":
            self.ld_json = False

    def handle_data(self, data):
        if self.stack and self.stack[-1] == "summary" and data.strip():
            self.questions.append(data.strip())
        if self.ld_json:
            try:
                obj = json.loads(data)
                if obj["@type"] == "FAQPage":
                    self.faq = obj["mainEntity"]
            except (ValueError, KeyError) as error:
                self.errors.append(f"Invalid FAQ JSON-LD: {error}")


def resolve(raw, source_url, pages, kind):
    parsed = urlsplit(raw)
    if parsed.scheme in {"mailto", "tel"}:
        return False
    if parsed.netloc and parsed.netloc != urlsplit(SITE_URL).netloc:
        if kind != "link" and parsed.hostname not in EXTERNAL_ASSETS:
            raise ValueError(f"unexpected external {kind} {raw}")
        return False
    if kind != "metadata" and (parsed.netloc or parsed.path.startswith("/")):
        raise ValueError(f"internal links and assets must be relative: {raw}")
    target = urlsplit(urljoin(source_url, raw))
    if not target.path.startswith(SITE_PATH):
        raise ValueError(f"target is outside the site: {raw}")
    path = ROOT / unquote(target.path[len(SITE_PATH):])
    if path.is_dir():
        path /= "index.html"
    if not path.is_file() or not path.resolve().is_relative_to(ROOT):
        raise ValueError(f"missing target: {raw}")
    if target.fragment:
        anchors = pages[path].ids if path in pages else set()
        if unquote(target.fragment) not in anchors:
            raise ValueError(f"missing fragment: {raw}")
    return True


def main():
    errors = []
    pages = {}
    for language in LANGUAGES:
        for file in PAGES:
            path = ROOT / page_path(language, file)
            page = Page(path.read_text(encoding="utf-8"))
            pages[path] = page
            for item in ("html", "head", "title", "meta:description", "body", "header", "main", "h1", "footer"):
                if page.elements[item] != 1:
                    page.errors.append(f"Expected one {item}")
            if page.lang != language:
                page.errors.append(f"Expected lang={language}")
            if file == "support.html":
                questions = [entry.get("name") for entry in page.faq]
                if not questions or questions != page.questions:
                    page.errors.append("FAQ JSON-LD questions must match the visible questions")
            errors.extend(f"{path.relative_to(ROOT)}: {error}" for error in page.errors)
    checked = 0
    for path, page in pages.items():
        relative = path.relative_to(ROOT)
        for raw, kind in page.refs:
            try:
                checked += resolve(raw, page_url(page.lang, path.name), pages, kind)
            except ValueError as error:
                errors.append(f"{relative}: {error}")
    for path in (ROOT / "assets").rglob("*.css"):
        relative = path.relative_to(ROOT)
        css = path.read_text(encoding="utf-8")
        for raw in re.findall(r"""url\(\s*['"]?([^)'"]+)['"]?\s*\)""", css):
            try:
                checked += resolve(raw.strip(), urljoin(SITE_URL, relative.as_posix()), pages, "asset")
            except ValueError as error:
                errors.append(f"{relative}: {error}")
    for path, expected in generated_files():
        if not path.is_file() or path.read_text(encoding="utf-8") != expected:
            errors.append(f"{path.relative_to(ROOT)}: stale URL metadata. Run tools/site_metadata.py.")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"PASS: {len(pages)} HTML pages, {checked} local link, fragment, asset and metadata checks.")
    print("PASS: reciprocal hreflang, FAQ questions, sitemap and robots metadata.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
