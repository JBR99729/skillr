"""Exact published annual-workbook identities for catalogue ingestion only.

Parent standards are from reviewed annual curriculum indexes/selection or
weekly ledgers. A known SKU has explicit grade and framework; shared K–2
engineering standards must never determine an individual grade.
"""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
CCSS_PARENT = re.compile(r'(?:K|[1-9]\d*)\.[A-Z]{1,3}\.[A-Z]\.\d+')
NGSS = re.compile(r'(?:K|[1-9]\d*|K-2)-(?:PS|LS|ESS|ETS)\d-\d+')


def load_identities():
    return json.loads((ROOT / 'data/annual-workbook-identities.json').read_text())


def normalized_title(title):
    return ' '.join(re.findall(r'[a-z0-9]+', title.casefold()))


def annual_metadata(row, identities, previous=None):
    """Return verified identity fields, never mutate the seller or prior row."""
    identity = identities.get(str(row['productId']))
    if identity is None:
        return None
    assert row['url'] == identity['tptUrl'], ('Annual SKU URL mismatch', row['productId'])
    assert normalized_title(row['title']) == normalized_title(identity['title']), ('Annual SKU title mismatch', row['productId'])
    assert row.get('free') is False and row.get('isBundle') is False, ('Annual workbook must be a standalone paid PDF', row['productId'])
    year, subject = identity['year'], identity['subject']
    assert type(year) is int and year >= 0 and subject in {'maths', 'science'}
    grade = 'K' if year == 0 else str(year)
    parents = identity['curriculumCodes']
    assert parents and len(parents) == len(set(parents))
    if subject == 'science':
        assert all(NGSS.fullmatch(c) and (c.startswith(grade + '-') or c.startswith('K-2-ETS1-')) for c in parents)
    else:
        assert all(CCSS_PARENT.fullmatch(c) and c.startswith(grade + '.') for c in parents)
    codes = list(parents)
    # Carry exact previously observed child tags only if they belong to a
    # verified parent in this workbook and the prior subject/grade agrees.
    if previous and previous.get('market') == 'us' and previous.get('subject') == subject and previous.get('year') == year and subject == 'maths':
        for code in previous.get('curriculumCodes', []):
            if any(re.fullmatch(re.escape(parent) + r'[a-z]', code) for parent in parents) and code not in codes:
                codes.append(code)
    return {
        'market': 'us', 'subject': subject, 'year': year, 'curriculumCodes': sorted(codes),
        'usGrade': grade, 'yearLabel': 'Kindergarten' if year == 0 else f'Grade {year}',
        'subjectLabel': 'Science' if subject == 'science' else 'Math',
        'resourceType': 'workbook', 'isBundle': False, 'hasSlides': False, 'hasPrintables': True,
        'format': 'Printable workbook',
    }
