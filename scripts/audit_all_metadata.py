#!/usr/bin/env python3
"""Read-only metadata inventory of every URL in the authoritative sitemap."""
import csv
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit
from audit_seo import authoritative_urls, local_html

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.head = self.title = self.h1 = False
        self.titles, self.headings = [], []
        self.meta = defaultdict(list)
        self.canonical = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'head':
            self.head = True
        if tag == 'h1':
            self.h1 = True
            self.headings.append('')
        if not self.head:
            return
        if tag == 'title':
            self.title = True
            self.titles.append('')
        if tag == 'meta':
            key = (a.get('name') or a.get('property') or '').lower()
            if key:
                self.meta[key].append(a.get('content') or '')
        if tag == 'link' and 'canonical' in (a.get('rel') or '').lower().split():
            self.canonical.append(a.get('href') or '')
    def handle_endtag(self, tag):
        if tag == 'head':
            self.head = False
        elif tag == 'title':
            self.title = False
        elif tag == 'h1':
            self.h1 = False
    def handle_data(self, data):
        if self.head and self.title:
            self.titles[-1] += data
        if self.h1:
            self.headings[-1] += data

def norm(s):
    return ' '.join(s.split())

def category(url):
    path = urlsplit(url).path
    if re.match(r'^/(foundation|year\d+)/(maths|english|science)/ac9', path):
        return 'topic'
    if path.startswith('/worksheets/'):
        return 'worksheet'
    if path.startswith('/products/'):
        return 'product'
    if '/blogs/' in path:
        return 'blog'
    return 'landing'

def review():
    rows = []
    for url in sorted(set(authoritative_urls())):
        row = dict(url=url, category=category(url), title='', description='', h1='', issues=[])
        path = local_html(url)
        if path is None:
            row['issues'].append('missing HTML')
            rows.append(row)
            continue
        page = Metadata()
        page.feed(path.read_text(encoding='utf-8'))
        titles = list(map(norm, page.titles))
        descriptions = list(map(norm, page.meta['description']))
        t = row['title'] = titles[0] if titles else ''
        d = row['description'] = descriptions[0] if descriptions else ''
        row['h1'] = ' | '.join(map(norm, page.headings))
        issues = row['issues']
        if len(titles) != 1 or not t:
            issues.append('missing or multiple title')
        if len(descriptions) != 1 or not d:
            issues.append('missing or multiple description')
        if len(t) > 70:
            issues.append('title over 70')
        if t and len(t) < 30:
            issues.append('title under 30')
        if len(d) > 160:
            issues.append('description over 160')
        if d and len(d) < 100:
            issues.append('description under 100')
        if row['category'] == 'topic':
            code = re.search(r'/ac9[a-z0-9]+', url, re.I).group()[1:]
            if code.lower() not in t.lower():
                issues.append('curriculum code absent in title')
        for key, expected in [('og:title', t), ('twitter:title', t),
                              ('og:description', d), ('twitter:description', d)]:
            values = list(map(norm, page.meta[key]))
            if not values:
                issues.append(key + ' absent')
            elif values != [expected]:
                issues.append(key + ' differs or duplicated')
        if page.canonical != [url]:
            issues.append('canonical differs or duplicated')
        if any(re.search(r'\b(noindex|none)\b', v, re.I)
               for key in ['robots','bingbot','googlebot'] for v in page.meta[key]):
            issues.append('indexing directive blocks')
        rows.append(row)
    for field in ['title', 'description']:
        counts = Counter(r[field].casefold() for r in rows if r[field])
        for r in rows:
            if r[field] and counts[r[field].casefold()] > 1:
                r['issues'].append('duplicate ' + field)
    return rows

def main():
    rows = review()
    output = Path('metadata-review.csv')
    with output.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['url','category','title','title_length',
            'description','description_length','h1','issues'])
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r, title_length=len(r['title']), description_length=len(r['description']),
                                 issues='; '.join(r['issues'])))
    print('Metadata inventory:', len(rows), 'canonical sitemap URLs')
    for category_name in sorted({r['category'] for r in rows}):
        subset = [r for r in rows if r['category'] == category_name]
        print(category_name, len(subset), dict(Counter(i for r in subset for i in r['issues'])))
    print('Editorial warnings are review candidates, not proof of ranking or indexing failures.')

if __name__ == '__main__':
    main()
