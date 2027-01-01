"""Replace only the marked annual product cards from the verified publication list."""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = r'<!-- annual-books:start -->.*?<!-- annual-books:end -->'

def render():
    books = json.loads((ROOT / 'data/annual-homeschool-math.json').read_text())
    cards = []
    for book in books:
        sku, url = book['sku'], book['tpt']
        assert sku.isdigit() and re.fullmatch(r'https://www\.teacherspayteachers\.com/Product/[^/]+-' + sku, url)
        assert book['pages'] > 0 and book['days'] > 0 and book['standards'] > 0
        name = html.escape(book['name'])
        cards.append(f'<article class="card"><h2>{name} Maths (US)</h2><p>{book["days"]} planned days · {book["pages"]} pages · {book["standards"]} main US Common Core Maths standards covered.</p><p><a href="{html.escape(url, quote=True)}">View {name} workbook and price on TpT</a></p></article>')
    assert len({b['sku'] for b in books}) == len(books)
    return '<!-- annual-books:start -->\n' + '\n'.join(cards) + '\n<!-- annual-books:end -->'

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    page = ROOT / 'homeschool-maths/index.html'
    before = page.read_text()
    after, n = re.subn(MARK, lambda _: render(), before, flags=re.S)
    assert n == 1
    if args.check:
        assert before == after, 'Annual workbook cards need refreshing'
    elif before != after:
        page.write_text(after)
