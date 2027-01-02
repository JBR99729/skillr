"""Refresh the Australian annual Maths cards from verified active native listings only."""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = r'<!-- annual-au-maths-books:start -->.*?<!-- annual-au-maths-books:end -->'
RETIRED = {'18028311', '18029471'}


def render():
    books = json.loads((ROOT / 'data/annual-homeschool-au-math.json').read_text())
    assert books and len({b['sku'] for b in books}) == len(books)
    assert len({b['grade'] for b in books}) == len(books)
    cards = []
    for b in books:
        sku, url = b['sku'], b['tpt']
        assert sku.isdigit() and sku not in RETIRED
        assert re.fullmatch(r'https://www\.teacherspayteachers\.com/Product/[^/]+-' + sku, url)
        assert re.fullmatch(r'Foundation|Year [1-9][0-9]*', b['grade'])
        assert all(type(b[k]) is int and b[k] > 0 for k in ('pages', 'days', 'weeks', 'originalUnits'))
        assert b['days'] == b['weeks'] * 5
        if 'previewSha256' in b:
            assert re.fullmatch(r'[0-9a-f]{64}', b['previewSha256'])
        grade_level = 0 if b['grade'] == 'Foundation' else int(b['grade'].split()[1])
        assert b['slug'] == ('foundation' if grade_level == 0 else f'year-{grade_level}')
        if b['coverageType'] == 'revised-f2':
            assert grade_level <= 2
            assert all(type(b[k]) is int and b[k] > 0 for k in ('revisedDescriptions', 'bridgeTasks'))
            coverage = f'{b["originalUnits"]} original Australian Curriculum v9 units plus {b["bridgeTasks"]} revised-scope bridge tasks, mapped to {b["revisedDescriptions"]} revised F–2 content descriptions.'
        elif b['coverageType'] == 'original-v9':
            assert grade_level >= 3 and not ({'revisedDescriptions', 'bridgeTasks'} & b.keys())
            coverage = f'{b["originalUnits"]} original Australian Curriculum v9 units, covering {b["originalUnits"]} Year {grade_level} content descriptions.'
        else:
            raise AssertionError(f'Unknown coverage type for {b["grade"]}')
        bank_keys = {'learnerBankSheets', 'adultAnswerPages', 'coreQuestionRange'}
        bank_details = ''
        if bank_keys & b.keys():
            assert bank_keys <= b.keys() and b['coverageType'] == 'original-v9'
            assert all(type(b[k]) is int and b[k] > 0 for k in ('learnerBankSheets', 'adultAnswerPages'))
            assert b['learnerBankSheets'] + b['adultAnswerPages'] <= b['pages']
            bounds = b['coreQuestionRange']
            assert isinstance(bounds, list) and len(bounds) == 2 and all(type(n) is int for n in bounds)
            assert 0 < bounds[0] <= bounds[1]
            bank_details = f'<p>Flexible resource bank: choose {bounds[0]}–{bounds[1]} core questions per focus bank. Includes {b["learnerBankSheets"]:,} learner bank sheets and {b["adultAnswerPages"]:,} adult answer pages.</p>'
        grade = html.escape(b['grade'])
        cards.append(f'<article class="hs-annual-card"><h3>{grade} Maths</h3><p>{b["weeks"]} weeks · {b["days"]} planned learning days · {b["pages"]} pages.</p><p>{coverage}</p>{bank_details}<a class="hs-primary" href="{html.escape(url, quote=True)}">View {grade} Maths workbook on TpT</a></article>')
    return '<!-- annual-au-maths-books:start -->\n' + '\n'.join(cards) + '\n<!-- annual-au-maths-books:end -->'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    page = ROOT / 'homeschooling-australia/index.html'
    before = page.read_text()
    after, count = re.subn(MARK, lambda _: render(), before, flags=re.S)
    assert count == 1
    if args.check:
        assert before == after, 'Australian annual workbook cards need refreshing'
    elif before != after:
        page.write_text(after)
