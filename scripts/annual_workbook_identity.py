"""Verified annual-workbook identities for catalogue ingestion only.

Do not derive grade, market or curriculum framework from a title or from the
first standard. Shared NGSS engineering codes do not establish the grade.
Mixed-subject native bundles contain exactly two verified annual workbooks
of the same market and year; their curriculum codes are the exact union.
"""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
CCSS_PARENT = re.compile(r'(?:K|[1-9]\d*)\.[A-Z]{1,3}\.[A-Z]\.\d+')
NGSS = re.compile(r'(?:K|[1-9]\d*|K-2)-(?:PS|LS|ESS|ETS)\d-\d+')
AC_PARENT = re.compile(r'AC9([MS])(F|[1-9]\d*)[A-Z]+\d{2}')
LEGACY_US_IDS = {
    '19079419', '19080035', '19080311', '19080626', '19080873', '19081646',
    '19082075', '19082352', '19082509',
}


def load_identities():
    return json.loads((ROOT / 'data/annual-workbook-identities.json').read_text())


def normalized_title(title):
    return ' '.join(re.findall(r'[a-z0-9]+', title.casefold()))


def identity_market(ident, identity):
    # Backward compatibility restricted to the nine deployed original US rows.
    market = str(identity.get('market', 'us' if ident in LEGACY_US_IDS else '')).lower()
    assert market in {'au', 'us'}, ('Missing or invalid annual market', ident)
    return market


def validate_codes(codes, market, year, subject):
    assert isinstance(codes, list) and codes and len(codes) == len(set(codes)), ('Invalid annual codes', codes)
    supported = {'maths', 'science'} if subject == 'maths-science' else {subject}
    grade = 'K' if year == 0 else str(year)
    observed = set()
    for code in codes:
        if market == 'au':
            match = AC_PARENT.fullmatch(code)
            assert match and match[2] == ('F' if year == 0 else str(year)), ('Wrong AU original code/year', code)
            code_subject = 'maths' if match[1] == 'M' else 'science'
        elif CCSS_PARENT.fullmatch(code) and code.startswith(grade + '.'):
            code_subject = 'maths'
        elif NGSS.fullmatch(code) and (
            code.startswith(grade + '-') or (year < 3 and code in {'K-2-ETS1-1', 'K-2-ETS1-2', 'K-2-ETS1-3'})
        ):
            code_subject = 'science'
        else:
            raise AssertionError(('Wrong US parent code/grade', code))
        assert code_subject in supported, ('Wrong annual subject', code)
        observed.add(code_subject)
    assert observed == supported, ('Incomplete annual subject coverage', observed, supported)


def annual_metadata(row, identities, previous=None):
    """Return verified fields, without mutating the seller or previous row."""
    ident = str(row['productId'])
    identity = identities.get(ident)
    if identity is None:
        return None
    market = identity_market(ident, identity)
    assert row['url'] == identity['tptUrl'], ('Annual SKU URL mismatch', ident)
    assert normalized_title(row['title']) == normalized_title(identity['title']), ('Annual SKU title mismatch', ident)
    year, subject = identity['year'], identity['subject']
    assert type(year) is int and year >= 0 and subject in {'maths', 'science', 'maths-science'}
    mixed = subject == 'maths-science'
    assert row.get('free') is False and row.get('isBundle') is mixed, ('Annual listing format mismatch', ident)
    parents = identity['curriculumCodes']
    validate_codes(parents, market, year, subject)
    member_ids = identity.get('memberIds', [])
    if mixed:
        assert isinstance(member_ids, list) and len(member_ids) == 2, ('Annual bundle needs two members', ident)
        member_ids = [str(x) for x in member_ids]
        assert len(set(member_ids)) == 2 and ident not in member_ids
        if row.get('memberIds') is not None:
            assert set(map(str, row['memberIds'])) == set(member_ids), ('Observed bundle members mismatch', ident)
        member_entries = []
        for member_id in member_ids:
            member = identities[member_id]
            assert identity_market(member_id, member) == market and member['year'] == year
            assert member['subject'] in {'maths', 'science'} and not member.get('memberIds')
            validate_codes(member['curriculumCodes'], market, year, member['subject'])
            member_entries.append(member)
        assert {m['subject'] for m in member_entries} == {'maths', 'science'}
        assert set(parents) == set().union(*(m['curriculumCodes'] for m in member_entries)), ('Wrong annual bundle code union', ident)
        if all(m.get('pageCount') is not None for m in member_entries):
            assert identity.get('pageCount') == sum(m['pageCount'] for m in member_entries), ('Annual bundle page count mismatch', ident)
    else:
        assert not member_ids, ('Standalone cannot contain members', ident)
    if 'subjects' in identity:
        assert set(identity['subjects']) == ({'maths', 'science'} if mixed else {subject}), ('Annual subject labels mismatch', ident)
    grade = 'K' if year == 0 else str(year)
    codes = list(parents)
    # Preserve already-observed exact Common Core child tags on the original
    # standalone maths editions only. Bundle union remains exact parent codes.
    if previous and market == 'us' and subject == 'maths' and previous.get('market') == market and previous.get('subject') == subject and previous.get('year') == year:
        for code in previous.get('curriculumCodes', []):
            if any(re.fullmatch(re.escape(parent) + r'[a-z]', code) for parent in parents) and code not in codes:
                codes.append(code)
    label = ('Math' if market == 'us' else 'Maths')
    if subject == 'science': label = 'Science'
    elif mixed: label += ' & Science'
    result = {
        'market': market, 'subject': subject, 'year': year, 'curriculumCodes': sorted(codes),
        'yearLabel': ('Kindergarten' if year == 0 else f'Grade {year}') if market == 'us' else ('Foundation' if year == 0 else f'Year {year}'),
        'subjectLabel': label, 'resourceType': 'bundle' if mixed else 'workbook',
        'isBundle': mixed, 'hasSlides': False, 'hasPrintables': True,
        'format': 'Printable workbook bundle' if mixed else 'Printable workbook',
    }
    if market == 'us': result['usGrade'] = grade
    if mixed:
        result.update(subjects=['maths', 'science'], memberIds=member_ids)
    if 'pageCount' in identity:
        assert type(identity['pageCount']) is int and identity['pageCount'] > 0
        result['pageCount'] = identity['pageCount']
    if 'previewSha256' in identity:
        assert re.fullmatch(r'[0-9a-f]{64}', identity['previewSha256']), ('Invalid exact preview digest', ident)
        result['previewSha256'] = identity['previewSha256']
    if identity.get('curriculumCoverage'):
        result['curriculumCoverage'] = identity['curriculumCoverage']
    return result
