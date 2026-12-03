#!/usr/bin/env python3
"""Conservative metadata-only repairs of submitted HTML. Report unresolved editorial cases."""
import argparse
from collections import Counter
import html
import re
from pathlib import Path
from audit_all_metadata import review
from audit_seo import local_html

HEAD = re.compile(r'<head\b[^>]*>[\s\S]*?</head\s*>', re.I)
TITLE = re.compile(r'(<title\b[^>]*>)([\s\S]*?)(</title\s*>)', re.I)
META = re.compile(r'<meta\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*>', re.I)
ATTR = re.compile(r'([\w:-]+)\s*=\s*(["\'])(.*?)\2', re.S)
CODE = re.compile(r'/((?:ac9)[a-z0-9]+)', re.I)

def clean(s):
    return ' '.join(s.split())

def topic_title(row):
    old = row['title']
    code = CODE.search(row['url']).group(1).upper()
    parts = old.split(' | ')
    # Only remove known boilerplate; preserve other authored title segments.
    if len(old) <= 70 and code in old.upper():
        return old
    core = parts[0]
    if len(parts) > 1 and all(re.fullmatch(
        r'(?:Free Examples(?:, Practice & Sample Worksheet| & Practice)?|'
        r'Free Sample & Practice|Practice & Worksheets|SkillrHub|'
        r'NSW & VIC Curriculum|AC9[A-Z0-9]+)', p, re.I) for p in parts[1:]):
        core = parts[0]
    elif len(parts) > 1:
        return old
    core = re.sub(r'\s*\(?\b' + re.escape(code) + r'\b\)?\s*', ' ', core, flags=re.I)
    core = clean(core).strip(' :-–|')
    candidate = core + ' | ' + code
    if len(candidate) > 70:
        core = re.sub(r'\band\b', '&', core, flags=re.I)
        candidate = core + ' | ' + code
    return candidate if len(candidate) <= 70 and core else old

def topic_description(row):
    old = row['description']
    if len(old) <= 160:
        return old
    # Exact legacy boilerplate removal only, not arbitrary truncation.
    candidate = old.replace(' Read the topic guide, try learning activities and explore available online practice.', ' Read the guide and try available practice.')
    candidate = re.sub(r'\b(AC9[A-Z0-9]+)\s+\(\1\)', r'(\1)', candidate, flags=re.I)
    candidate = candidate.replace('Free examples and practice for ', 'Free examples for ', 1) if candidate.startswith('Free examples and practice for ') and 'available practice' in candidate else candidate
    # Match the exact sitewide copy template. Keep the authored topic and access facts.
    match = re.fullmatch(r'Free examples (?:and practice )?for (.+?)\. Read the (?:topic guide, try learning activities and explore available online practice|guide and try available practice)\. Paid worksheet packs are optional\.', candidate)
    if match:
        short = 'Free examples: ' + match[1] + '. Try available practice. Paid worksheet packs optional.'
        if len(short) < len(candidate):
            candidate = short
    match = re.fullmatch(r'Free examples and practice for (.+?)\. Free sample worksheet on TpT; account needed to download\. Complete paid packs are optional\.', candidate)
    if match:
        short = 'Free examples: ' + match[1] + '. Free TpT sample (account required). Paid packs optional.'
        if len(short) < len(candidate):
            candidate = short
    return candidate if len(candidate) < len(old) else old

def update_head(head, title, description):
    head, count = TITLE.subn(lambda m: m[1]+html.escape(title)+m[3], head)
    if count != 1:
        raise ValueError('expected one title')
    wanted = {'description':description,'og:title':title,'og:description':description,
              'twitter:title':title,'twitter:description':description}
    seen = Counter()
    def change(m):
        tag = m[0]
        attrs = {a.lower():html.unescape(v) for a,q,v in ATTR.findall(tag)}
        key = (attrs.get('name') or attrs.get('property') or '').lower()
        if key not in wanted:
            return tag
        seen[key] += 1
        if seen[key] > 1:
            # Do not silently resolve conflicting duplicates.
            raise ValueError('duplicate '+key)
        if 'content' not in attrs:
            raise ValueError('missing content attribute '+key)
        if attrs['content'] == wanted[key]:
            return tag
        return re.sub(r'(\bcontent\s*=\s*)(["\'])(.*?)\2',
                      lambda x:x[1]+'"'+html.escape(wanted[key], quote=True)+'"',tag,count=1,flags=re.I|re.S)
    # Ignore archived comments and script contents.
    pieces = re.split(r'(<!--[\s\S]*?-->|<script\b[^>]*>[\s\S]*?</script\s*>)',head,flags=re.I)
    head = ''.join(p if i%2 else META.sub(change,p) for i,p in enumerate(pieces))
    additions = []
    for key,value in wanted.items():
        if not seen[key] and value:
            attr = 'property' if key.startswith('og:') else 'name'
            additions.append(f'<meta {attr}="{key}" content="{html.escape(value,quote=True)}">')
    return re.sub(r'</head\s*>',lambda m:'\n'.join(additions)+('\n' if additions else '')+m[0],head,count=1,flags=re.I)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    rows = review()
    titles = Counter(r['title'].casefold() for r in rows)
    duplicates = Counter(r['description'].casefold() for r in rows)
    plan = []
    unresolved = []
    # Never alter a URL with an existing canonical/indexability defect.
    unsafe = {'canonical differs or duplicated', 'indexing directive blocks'}
    for row in rows:
        path = local_html(row['url'])
        if unsafe.intersection(row['issues']) or not path or not row['title'] or not row['description']:
            unresolved.append((row['url'],'missing source/title/description or unsafe canonical/indexability'))
            continue
        title, desc = row['title'], row['description']
        if row['category'] == 'topic':
            title, desc = topic_title(row), topic_description(row)
        if row['category'] == 'product' and duplicates[desc.casefold()] > 1 and titles[title.casefold()] == 1:
            candidate = title.rstrip('.') + '. ' + desc
            if len(candidate) <= 160:
                desc = candidate
        # Explicitly report subjective editorial exceptions rather than invent copy.
        if len(title)>70 or len(desc)>160 or len(desc)<100:
            unresolved.append((row['url'],'editorial length review'))
        source = path.read_text(encoding='utf-8')
        m = HEAD.search(source)
        if not m:
            unresolved.append((row['url'],'missing head'))
            continue
        try:
            head = update_head(m[0],title,desc)
        except ValueError as exc:
            unresolved.append((row['url'],str(exc)))
            continue
        after = source[:m.start()]+head+source[m.end():]
        if after != source:
            plan.append((path,after,title != row['title'],desc != row['description']))
    print(f'Metadata repairs: {len(plan)} pages; {sum(p[2] for p in plan)} titles; {sum(p[3] for p in plan)} descriptions.')
    print(f'Editorial exceptions: {len(unresolved)}')
    for url,reason in unresolved:
        print('REVIEW',url,reason)
    if args.write:
        for path,after,_,_ in plan:
            path.write_text(after,encoding='utf-8')
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
