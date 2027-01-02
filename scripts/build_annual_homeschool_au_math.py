"""Refresh Australian annual homeschool cards from verified active native listings only."""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = r'<!-- annual-au-maths-books:start -->.*?<!-- annual-au-maths-books:end -->'
RETIRED = {'18028311', '18029471', '18035388', '18035869', '18048259'}
SCIENCE_MARK = r'<!-- annual-au-science-books:start -->.*?<!-- annual-au-science-books:end -->'
BUNDLE_MARK = r'<!-- annual-au-maths-science-bundles:start -->.*?<!-- annual-au-maths-science-bundles:end -->'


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


def render_science_and_bundles():
    maths = json.loads((ROOT / 'data/annual-homeschool-au-math.json').read_text())
    register = json.loads((ROOT / 'data/annual-homeschool-au-science.json').read_text())
    assert set(register) == {'science', 'bundles'}
    science, bundles = register['science'], register['bundles']
    assert science and bundles
    all_books = maths + science + bundles
    assert len({b['sku'] for b in all_books}) == len(all_books)
    for books in (science, bundles):
        assert len({b['grade'] for b in books}) == len(books)
        for b in books:
            assert b['sku'].isdigit() and b['sku'] not in RETIRED
            assert re.fullmatch(r'https://www\.teacherspayteachers\.com/Product/[^/]+-' + b['sku'], b['tpt'])
            assert re.fullmatch(r'Foundation|Year [1-9][0-9]*', b['grade'])
            assert b['slug'] == b['grade'].lower().replace(' ', '-')
            assert type(b['pages']) is int and b['pages'] > 0
            assert re.fullmatch(r'[0-9a-f]{64}', b['previewSha256'])
    science_cards, bundle_cards = [], []
    for b in science:
        assert all(type(b[k]) is int and b[k] > 0 for k in ('weeks', 'originalUnits', 'learnerRecords', 'practicePages', 'suggestedLearnerSheets'))
        assert type(b['optionalChecks']) is int and b['optionalChecks'] >= 0
        assert b['learnerRecords'] == b['practicePages'] == b['weeks']
        assert b['suggestedLearnerSheets'] == b['learnerRecords'] + b['practicePages'] + b['optionalChecks']
        assert b['suggestedLearnerSheets'] < b['pages']
        optional = f' The book also includes {b["optionalChecks"]} optional progress checks across the year.' if b['optionalChecks'] else ''
        grade, url = html.escape(b['grade']), html.escape(b['tpt'], quote=True)
        science_cards.append(f'<article class="hs-annual-card"><h3>{grade} Science</h3><p>{b["weeks"]} guided weeks · {b["pages"]} pages.</p><p>Covers all {b["originalUnits"]} original Australian Curriculum v9 Science content descriptions for {grade}, with supervised investigations, dated learner evidence and adult answer guidance.</p><p>Start with two learner print sheets per week: a record and a practice sheet.{optional} Keep answers and parent guidance on screen where practical.</p><a class="hs-primary" href="{url}">View {grade} Science workbook on TpT</a></article>')
    by_maths = {b['sku']: b for b in maths}
    by_science = {b['sku']: b for b in science}
    for b in bundles:
        m, sc = by_maths[b['mathsSku']], by_science[b['scienceSku']]
        assert b['grade'] == m['grade'] == sc['grade'] and b['pages'] == m['pages'] + sc['pages']
        grade, url = html.escape(b['grade']), html.escape(b['tpt'], quote=True)
        bundle_cards.append(f'<article class="hs-annual-card"><h3>{grade} Maths &amp; Science</h3><p>Two separate printable workbooks · {b["pages"]} total pages.</p><p>Includes the same {grade} Maths workbook ({m["days"]} flexible planned days) and {grade} Science workbook ({sc["weeks"]} guided weeks). Keep their schedules separate and print only what is needed.</p><p>If you already own one of these books, check the individual listings before buying the bundle.</p><a class="hs-primary" href="{url}">View {grade} Maths &amp; Science bundle on TpT</a></article>')
    return (
        '<!-- annual-au-science-books:start -->\n' + '\n'.join(science_cards) + '\n<!-- annual-au-science-books:end -->',
        '<!-- annual-au-maths-science-bundles:start -->\n' + '\n'.join(bundle_cards) + '\n<!-- annual-au-maths-science-bundles:end -->',
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    page = ROOT / 'homeschooling-australia/index.html'
    before = page.read_text()
    after, count = re.subn(MARK, lambda _: render(), before, flags=re.S)
    assert count == 1
    science, bundles = render_science_and_bundles()
    for marker, markup in ((SCIENCE_MARK, science), (BUNDLE_MARK, bundles)):
        after, count = re.subn(marker, lambda _: markup, after, flags=re.S)
        assert count == 1
    if args.check:
        assert before == after, 'Australian annual homeschool cards need refreshing'
    elif before != after:
        page.write_text(after)
