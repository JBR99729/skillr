"""Refresh only the verified published annual Science workbook cards."""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = r'<!-- annual-science-books:start -->.*?<!-- annual-science-books:end -->'

def render():
    books = json.loads((ROOT / 'data/annual-homeschool-science.json').read_text())
    assert books and len({b['sku'] for b in books}) == len(books)
    cards = []
    for b in books:
        assert b['sku'].isdigit()
        assert re.fullmatch(r'https://www\.teacherspayteachers\.com/Product/[^/]+-' + b['sku'], b['tpt'])
        assert all(isinstance(b[k], int) and b[k] > 0 for k in ('pages','weeks','investigations','workedModels','practicePages','scienceExpectations','engineeringExpectations'))
        name = html.escape(b['name'])
        url = html.escape(b['tpt'], quote=True)
        cards.append(f'<article class="card"><h2>{name} Science (US)</h2><p>{b["pages"]} pages · {b["weeks"]} weeks · {b["investigations"]} weekly investigations and dated records · {b["scienceExpectations"]} {name} NGSS expectations + {b["engineeringExpectations"]} K–2 engineering expectations.</p><p><a href="{url}">View {name} Science workbook and price on TpT</a></p></article>')
    return '<!-- annual-science-books:start -->\n' + '\n'.join(cards) + '\n<!-- annual-science-books:end -->'

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args=parser.parse_args()
    page=ROOT / 'homeschool-science/index.html'
    before=page.read_text()
    after,n=re.subn(MARK, lambda _: render(), before, flags=re.S)
    assert n==1
    if args.check:
        assert before==after, 'Annual Science workbook cards need refreshing'
    elif before!=after:
        page.write_text(after)
