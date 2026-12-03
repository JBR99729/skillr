#!/usr/bin/env python3
"""Conservative repair of canonical sitemap pages. Dry-run by default."""
import argparse
import csv
import html
import json
import re
from pathlib import Path
from audit_seo import authoritative_urls, local_html
from audit_full_metadata import Head, inspect
from update_topic_learning_seo import (
    EXACT_CURRICULUM_HEADINGS, STATE_TOPIC_SEO, copy_for, sync_learning_schema, topic_units,
)
from apply_free_sample_topic_seo import targets
from topic_search_copy import resource_variant_description

# Existing catalogue covers with verified public image responses.
VERIFIED_PRODUCT_COVERS = {
    '/products/tpt-17901393/',
    '/products/tpt-17901544/',
    '/products/tpt-17901926/',
    '/products/tpt-17902041/',
    '/products/tpt-17902653/',
    '/products/tpt-17903608/',
    '/products/tpt-17910617/',
    '/products/tpt-17911863/',
    '/products/tpt-17912990/',
    '/products/tpt-17913187/',
    '/products/tpt-18058457/',
    '/products/tpt-18058610/',
    '/products/tpt-18060036/',
    '/products/tpt-18060084/',
    '/products/tpt-18060238/',
    '/products/tpt-18060345/',
    '/products/tpt-18060451/',
    '/products/tpt-18060575/',
    '/products/tpt-18060614/',
    '/products/tpt-18060653/',
    '/products/tpt-18061229/',
    '/products/tpt-18061284/',
    '/products/tpt-18061408/',
    '/products/tpt-18061512/',
    '/products/tpt-18061675/',
    '/products/tpt-18061697/',
}

def escape(value):
    return html.escape(value, quote=True)

def repair(source, url, unit, samples, product=None):
    before = inspect(url, source)
    if before['errors']:
        return source, 'critical issue: manual review'
    code = unit['code'] if unit else ''
    protected = code in EXACT_CURRICULUM_HEADINGS or code in STATE_TOPIC_SEO
    head, marker, rest = source.partition('</head>')
    if not marker:
        return source, 'manual review: unusual head'
    title, desc = before['title'], before['description']
    if unit and not protected:
        title, desc = copy_for(source, unit, sample=code in samples)
    if product and product.get('seoVariant'):
        # The count is already verified and used in the listing title.
        desc = resource_variant_description(product['metaDescription'], product['seoVariant'])
    if not title or not desc:
        raise ValueError(url)
    # Do not invent product claims or shorten non-topic titles automatically.
    values = {'description': desc, 'og:title': title, 'og:description': desc,
              'og:url': url, 'twitter:title': title, 'twitter:description': desc}
    if protected:
        parsed = Head()
        parsed.feed(head)
        values = {} if any(parsed.meta.get('og:url', [])) else {'og:url': url}
    if product and product.get('image') and product['url'] in VERIFIED_PRODUCT_COVERS:
        cover = product['image']
        values.update({'og:image': cover, 'twitter:image': cover})
    if not protected:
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
    if not protected and not re.search(r'\bname=["\']twitter:card["\']',head,re.I):
        head+='\n<meta name="twitter:card" content="summary">'
    candidate = head + marker + rest
    if unit and not protected:
        head = sync_learning_schema(head, unit, before['title'], title, desc)
        candidate = head + marker + rest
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
    original_head = source.partition('</head>')[0]
    if unit and not protected:
        original_head = sync_learning_schema(original_head, unit, before['title'], title, desc)
    assert scrub(original_head) == scrub(head), url
    assert candidate.partition('</head>')[2]==rest,url
    if candidate != source:
        return candidate, 'changed'
    return source, 'protected curriculum experiment' if protected else 'unchanged'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    p.add_argument('--output',default='metadata-repair.csv')
    args=p.parse_args()
    units={'https://skillrhub.com'+u['url']:u for u in topic_units()}
    samples=targets()
    catalogue_path = Path(__file__).resolve().parents[1] / 'data/print-and-go-products.json'
    catalogue_source = catalogue_path.read_text(encoding='utf-8')
    catalogue = json.loads(catalogue_source)
    products = {'https://skillrhub.com' + product['url']: product for product in catalogue}
    rows=[]; candidates=[]
    catalogue_changes = 0
    for url in sorted(set(authoritative_urls())):
        path=local_html(url)
        if path is None:
            rows.append(dict(url=url,status='missing HTML'));continue
        source=path.read_text(encoding='utf-8')
        try:
            candidate,status=repair(source, url, units.get(url), samples, products.get(url))
            old=inspect(url,source);new=inspect(url,candidate)
            rows.append(dict(url=url,status=status,old_title=old['title'],new_title=new['title'],old_description=old['description'],new_description=new['description']))
            if candidate!=source: candidates.append((path,candidate))
            product = products.get(url)
            if product and product.get('seoVariant') and product['metaDescription'] != new['description']:
                product['metaDescription'] = new['description']
                catalogue_changes += 1
        except Exception as exc:
            rows.append(dict(url=url,status='manual review: '+str(exc)))
    with open(args.output,'w',encoding='utf-8',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=['url','status','old_title','new_title','old_description','new_description'])
        writer.writeheader();writer.writerows(rows)
    failures = [row for row in rows if row['status'].startswith(('manual review', 'critical issue', 'missing HTML'))]
    if failures:
        raise SystemExit(f'Repair halted for {len(failures)} pages; see {args.output}')
    if args.write:
        for path,candidate in candidates: path.write_text(candidate,encoding='utf-8')
        if catalogue_changes:
            catalogue_path.write_text(json.dumps(catalogue, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Checked {len(rows)} sitemap pages; {len(candidates)} page repairs; {catalogue_changes} catalogue descriptions; write={args.write}')
    from collections import Counter
    print(dict(Counter(row['status'].split(':')[0] for row in rows)))

if __name__=='__main__': main()
