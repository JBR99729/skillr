#!/usr/bin/env python3
"""Conservative repair of canonical sitemap pages. Dry-run by default."""
import argparse
import csv
import html
import re
from pathlib import Path
from audit_seo import authoritative_urls, local_html
from audit_full_metadata import Head, inspect
from update_topic_learning_seo import copy_for, topic_units, EXACT_CURRICULUM_HEADINGS, STATE_TOPIC_SEO
from apply_free_sample_topic_seo import targets

def escape(value):
    return html.escape(value, quote=True)

def repair(source, url, unit, samples):
    before = inspect(url, source)
    if before['errors']:
        return source, 'critical issue: manual review'
    code = unit['code'] if unit else ''
    if code in EXACT_CURRICULUM_HEADINGS or code in STATE_TOPIC_SEO:
        return source, 'protected curriculum experiment'
    head, marker, rest = source.partition('</head>')
    if not marker:
        return source, 'manual review: unusual head'
    title, desc = before['title'], before['description']
    if unit:
        title, desc = copy_for(source, unit, sample=code in samples)
    if not title or not desc:
        raise ValueError(url)
    # Do not invent product claims or shorten non-topic titles automatically.
    values = {'description': desc, 'og:title': title, 'og:description': desc,
              'og:url': url, 'twitter:title': title, 'twitter:description': desc}
    head = re.sub(r'(<title\b[^>]*>).*?(</title>)',
                  lambda m:m[1]+escape(title)+m[2],head,count=1,flags=re.I|re.S)
    seen = set()
    def replace(m):
        tag=m[0]
        match=re.search(r'\b(?:name|property)=["\']([^"\']+)["\']',tag,re.I)
        key=match[1].lower() if match else ''
        if key not in values: return tag
        if key in seen: raise ValueError('duplicate metadata '+key+' '+url)
        seen.add(key)
        return re.sub(r'\bcontent=(["\']).*?\1',lambda _: 'content="'+escape(values[key])+'"',tag,count=1,flags=re.S|re.I)
    head=re.sub(r'<meta\b[^>]*>',replace,head,flags=re.I)
    for key,value in values.items():
        if key not in seen:
            attr='property' if key.startswith('og:') else 'name'
            head+='\n<meta '+attr+'="'+key+'" content="'+escape(value)+'">'
    if not re.search(r'\bname=["\']twitter:card["\']',head,re.I):
        head+='\n<meta name="twitter:card" content="summary">'
    candidate=head+marker+rest
    after=inspect(url,candidate)
    assert not after['errors'], (url,after['errors'])
    assert before['canonical']==after['canonical'] and before['robots']==after['robots'],url
    # Everything except explicitly targeted head tags must remain unchanged.
    def scrub(value):
        value=re.sub(r'<title\b[^>]*>.*?</title>','',value,flags=re.I|re.S)
        def omit(m):
            k=re.search(r'\b(?:name|property)=["\']([^"\']+)["\']',m[0],re.I)
            return '' if k and k[1].lower() in {*values,'twitter:card'} else m[0]
        return re.sub(r'<meta\b[^>]*>',omit,value,flags=re.I).rstrip()
    assert scrub(source.partition('</head>')[0])==scrub(head),url
    assert candidate.partition('</head>')[2]==rest,url
    return candidate,'changed' if candidate!=source else 'unchanged'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    p.add_argument('--output',default='metadata-repair.csv')
    args=p.parse_args()
    units={'https://skillrhub.com'+u['url']:u for u in topic_units()}
    samples=targets()
    rows=[]; candidates=[]
    for url in sorted(set(authoritative_urls())):
        path=local_html(url)
        if path is None:
            rows.append(dict(url=url,status='missing HTML'));continue
        source=path.read_text(encoding='utf-8')
        try:
            candidate,status=repair(source,url,units.get(url),samples)
            old=inspect(url,source);new=inspect(url,candidate)
            rows.append(dict(url=url,status=status,old_title=old['title'],new_title=new['title'],old_description=old['description'],new_description=new['description']))
            if candidate!=source: candidates.append((path,candidate))
        except Exception as exc:
            rows.append(dict(url=url,status='manual review: '+str(exc)))
    with open(args.output,'w',encoding='utf-8',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=['url','status','old_title','new_title','old_description','new_description'])
        writer.writeheader();writer.writerows(rows)
    if args.write:
        for path,candidate in candidates: path.write_text(candidate,encoding='utf-8')
    print(f'Checked {len(rows)} sitemap pages; {len(candidates)} candidate repairs; write={args.write}')
    from collections import Counter
    print(dict(Counter(row['status'].split(':')[0] for row in rows)))

if __name__=='__main__': main()
