#!/usr/bin/env python3
"""Read-only P0 audit of canonical curriculum topic routes; no content rewrites."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://skillrhub.com"
YEARS = ["foundation", *[f"year{i}" for i in range(1, 11)]]
TOPIC = re.compile(r"/(?:foundation|year(?:[1-9]|10))/(?:maths|english|science)/(ac9[a-z0-9]+)(?:-[^/]+)?/", re.I)

class Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.canonicals = []
        self.robots = []
        self.refresh = False

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        if not self.in_head:
            return
        a = dict(attrs)
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href") or "")
        if tag == "meta":
            if (a.get("name") or "").lower() in {"robots", "bingbot", "googlebot"}:
                self.robots.append(a.get("content") or "")
            if (a.get("http-equiv") or "").lower() == "refresh":
                self.refresh = True

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False

def blocked(value):
    return bool(re.search(r"\b(?:noindex|none)\b", value, re.I))

def inspect(source, url):
    head = Head()
    head.feed(source)
    errors = []
    if head.canonicals != [url]:
        errors.append(f"canonical expected {url}, found {head.canonicals}")
    if any(blocked(value) for value in head.robots):
        errors.append(f"blocking robots directive: {head.robots}")
    if head.refresh:
        errors.append("meta refresh on canonical topic")
    return errors

def locations(path):
    return [n.text.strip() for n in ET.parse(path).getroot().findall(".//{*}loc") if n.text]

def audit(root):
    errors = []
    child_urls = locations(root / "sitemap.xml")
    urls = []
    for year in YEARS:
        child = f"sitemap-{year}.xml"
        if child_urls.count(f"{SITE}/{child}") != 1:
            errors.append(f"root sitemap must list {child} exactly once")
        for url in locations(root / child):
            parsed = urlsplit(url)
            match = TOPIC.fullmatch(parsed.path)
            if not match:
                continue
            if parsed.scheme != "https" or parsed.netloc != "skillrhub.com" or parsed.query or parsed.fragment:
                errors.append(f"invalid topic URL: {url}")
                continue
            urls.append(url)
    for url, count in Counter(urls).items():
        if count != 1:
            errors.append(f"duplicate topic URL: {url}")
    for code, count in Counter(TOPIC.fullmatch(urlsplit(u).path).group(1).lower() for u in urls).items():
        if count != 1:
            errors.append(f"duplicate curriculum code: {code}")
    submitted = set(urls)
    for url in sorted(submitted):
        path = root / urlsplit(url).path.lstrip("/") / "index.html"
        if not path.is_file():
            errors.append(f"{url}: missing local HTML")
            continue
        errors.extend(f"{url}: {e}" for e in inspect(path.read_text(encoding="utf-8"), url))
    # Find self-canonical topic guides absent from the submitted inventory.
    # Redirect aliases and intentional non-self-canonical routes are not promoted.
    for year in YEARS:
        for path in (root / year).glob("*/*/index.html"):
            route = "/" + path.relative_to(root).parent.as_posix() + "/"
            if not TOPIC.fullmatch(route):
                continue
            url = SITE + route
            if url in submitted:
                continue
            head = Head()
            head.feed(path.read_text(encoding="utf-8"))
            if url in head.canonicals and not head.refresh:
                errors.append(f"{url}: self-canonical topic missing from sitemap")
    return sorted(submitted), errors

def live(url):
    try:
        request = Request(url, headers={"User-Agent": "SkillrHub-SEO-Audit/1.0"})
        with urlopen(request, timeout=20) as response:
            errors = []
            if response.status != 200 or response.geturl() != url:
                errors.append(f"HTTP {response.status}, final URL {response.geturl()}")
            if any(blocked(v) for v in response.headers.get_all("X-Robots-Tag", [])):
                errors.append("blocking X-Robots-Tag")
            if response.headers.get_content_type() != "text/html":
                errors.append("non-HTML response")
            errors.extend(inspect(response.read().decode("utf-8", errors="replace"), url))
            return [f"{url}: {e}" for e in errors]
    except Exception as exc:
        return [f"{url}: live check failed: {exc}"]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    urls, errors = audit(ROOT)
    print(f"P0: {len(urls)} unique submitted curriculum topic URLs checked in source.")
    if args.live:
        with ThreadPoolExecutor(max_workers=4) as pool:
            for result in pool.map(live, urls):
                errors.extend(result)
        print(f"P0: {len(urls)} live URLs requested (ordinary audit agent, not Bingbot).")
    for error in errors:
        print("FAIL:", error)
    print(f"P0: {len(errors)} findings.")
    return bool(errors)

if __name__ == "__main__":
    sys.exit(main())
