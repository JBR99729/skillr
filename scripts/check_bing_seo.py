#!/usr/bin/env python3
"""Read-only Bing metadata check for the current search sitemap inventory.

PDFs, retired aliases, private app routes and legacy slide/quiz utilities are
not standalone HTML search destinations. The search integrity audit separately
checks the sitemap, canonical destinations and crawl policy.
"""
import re
from html.parser import HTMLParser

from audit_seo import authoritative_urls, local_html

MAX_TITLE_LENGTH = 70


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.in_title = False
        self.has_head = False
        self.titles = []
        self.descriptions = []
        self.noindex = False
        self.refresh = False
        self.h1_count = 0
        self.missing_alt = []

    def handle_starttag(self, tag, attributes):
        attrs = {key: value or '' for key, value in attributes}
        if tag == 'head':
            self.in_head = self.has_head = True
        if tag == 'h1':
            self.h1_count += 1
        if tag == 'img' and 'alt' not in attrs:
            self.missing_alt.append(attrs.get('src', '(no src)'))
        if not self.in_head:
            return
        if tag == 'title':
            self.titles.append('')
            self.in_title = True
        if tag == 'meta':
            name = attrs.get('name', '').lower()
            content = attrs.get('content', '')
            if name == 'description':
                self.descriptions.append(content)
            elif name in {'robots', 'bingbot', 'googlebot'} and re.search(r'\bnoindex\b', content, re.I):
                self.noindex = True
            if attrs.get('http-equiv', '').lower() == 'refresh':
                self.refresh = True

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        elif tag == 'head':
            self.in_head = self.in_title = False

    def handle_data(self, data):
        if self.in_head and self.in_title:
            self.titles[-1] += data


def defects(source):
    page = Page()
    page.feed(source)
    page.close()
    issues = []
    if not page.has_head:
        issues.append('missing HTML head')
    title = re.sub(r'\s+', ' ', page.titles[0]).strip() if page.titles else ''
    if len(page.titles) != 1 or not title:
        issues.append(f'expected one nonempty head title; found {len(page.titles)}')
    elif len(title) > MAX_TITLE_LENGTH:
        issues.append(f'title has {len(title)} characters (maximum {MAX_TITLE_LENGTH})')
    if len(page.descriptions) != 1 or not page.descriptions[0].strip():
        issues.append(f'expected one nonempty description; found {len(page.descriptions)}')
    if page.noindex:
        issues.append('noindex directive on a submitted page')
    if page.refresh:
        issues.append('meta refresh on a submitted page')
    if page.h1_count > 1:
        issues.append(f'{page.h1_count} H1 headings')
    for src in page.missing_alt:
        issues.append(f'image missing alt attribute: {src}')
    return issues


def main():
    issues = []
    checked = 0
    for url in sorted(set(authoritative_urls())):
        page = local_html(url)
        if page is None:
            # Missing targets are handled by the canonical search integrity audit.
            # Non-HTML resources cannot have HTML head metadata.
            continue
        checked += 1
        issues.extend(f'{url}: {issue}' for issue in defects(page.read_text(encoding='utf-8')))
    print(f'Bing SEO check: {checked} submitted HTML pages; {len(issues)} defects.')
    for issue in issues:
        print(issue)
    return 1 if issues else 0


if __name__ == '__main__':
    raise SystemExit(main())
