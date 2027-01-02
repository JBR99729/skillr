"""Regression checks for access claims, decimal parsing and exact-code actions."""
import json
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from html import unescape
from repair_priority_seo import ROOT, listing_description, repair_actions


class PrioritySEOTests(unittest.TestCase):
    def test_decimal_in_curriculum_version_does_not_destroy_description(self):
        row = {'text': 'Title\nCreated by\nSkillrhub\nTeach fractions using Australian Curriculum v9.0 — AC9M4N03. Show 0.25 with models. Includes answers.\nGrade 4'}
        self.assertEqual(listing_description(row), 'Teach fractions using Australian Curriculum v9.0 — AC9M4N03. Show 0.25 with models.')

    def test_unpublished_code_never_links_to_another_bank(self):
        source = '<div class="worksheet-resource-actions" role="group" aria-label="AC9E4LY05 resources"><a href="/lesson/">Topic Guide</a><a href="https://app.skillrhub.com/">Activities</a></div>'
        result = repair_actions(source, {})
        self.assertNotIn('app.skillrhub.com', result)
        self.assertIn('Online practice not yet available', result)
        self.assertIn('href="/lesson/"', result)
        self.assertEqual(repair_actions(result, {}), result)

    def test_verified_local_free_sample_label_is_preserved(self):
        from normalize_resource_messaging import transform
        source = '<a href="/products/tpt-17881860/">Try the free Year 1 addition and subtraction worksheet sample</a>'
        self.assertEqual(transform(source, 'example.html'), source)
        self.assertNotEqual(transform('<p>Free worksheets</p>', 'example.html'), '<p>Free worksheets</p>')

    def test_exact_curriculum_keyword_product_route_preserves_verified_copy(self):
        from normalize_resource_messaging import transform
        source = '<p>SkillrHub topic guides and available online practice are free. Complete teaching resources and paid printable packs are optional purchases on TpT.</p>'
        product_route = 'products/9th-grade-evaluating-functions-slides-hsf-if-a-2-19053797/index.html'
        self.assertEqual(transform(source, product_route), source)
        self.assertNotEqual(transform(source, 'products/unverified-product/index.html'), source)

    def test_reviewed_mixed_access_copy_and_resource_link_are_preserved(self):
        from normalize_resource_messaging import transform
        source = '<a class="cta-link" href="/worksheets/">Free samples and paid packs</a>'
        self.assertEqual(transform(source, 'how-to-use-skillr.html'), source)
        self.assertNotEqual(transform('<a href="/worksheets/">Free worksheets</a>', 'example.html'), '<a href="/worksheets/">Free worksheets</a>')

    def test_annual_books_do_not_replace_single_topic_worksheet_fallback(self):
        from normalize_resource_messaging import pack_for, transform, ANNUAL_IDS
        for code in ('AC9SFH01', 'AC9SFI01', 'AC9S1U03', 'AC9MFN01'):
            product = pack_for(code)
            if product:
                self.assertNotIn(product['tptUrl'].rsplit('-', 1)[-1], ANNUAL_IDS)
        html = '<a href="/worksheets/#free-tpt-samples">Free worksheet samples</a>'
        self.assertEqual(transform(html, 'blogs/full-year-homeschool-math-workbook.html'), html)
        self.assertNotEqual(transform('<a href="/worksheets/">Free worksheet samples</a>', 'example.html'), '<a href="/worksheets/">Free worksheet samples</a>')
        page = (ROOT / 'us-resources/index.html').read_text()
        section = re.search(r'<section\b[^>]*id="free-science-worksheets"[^>]*>[\s\S]*?</section>', page)[0]
        self.assertEqual(transform(section, 'us-resources/index.html'), section)
        paid = section.replace('/products/free-kindergarten-pushes-pulls-science-mini-lesson-k-ps2-1-19066490/', '/products/foundation-maths-homeschool-curriculum-19083262/')
        self.assertNotEqual(transform(paid, 'us-resources/index.html'), paid)


    def test_all_worksheet_rows_match_published_bank_availability(self):
        banks = {b['code']: b for b in json.loads((ROOT / 'data/app-question-banks.json').read_text())['codes']}
        rows = 0
        for path in (ROOT / 'worksheets').rglob('index.html'):
            for code, body in re.findall(r'<div class="worksheet-resource-actions"[^>]*aria-label="(AC9[A-Z0-9]+) resources"[^>]*>(.*?)</div>', path.read_text(), re.S):
                bank = banks.get(code, {}); rows += 1
                links = [unescape(x) for x in re.findall(r'href="(https://app.skillrhub.com/[^\"]*)"', body)]
                self.assertEqual(len(links), (1 + bool(bank.get('assessment'))) if bank.get('practice') else 0, (path, code))
                if bank.get('practice'):
                    params = parse_qs(urlparse(links[0]).query)
                    self.assertEqual(params.get('skill'), [code])
                    self.assertIn('try' if bank.get('guestPractice') else 'login', params)
                    if bank.get('assessment'):
                        self.assertEqual(parse_qs(urlparse(links[1]).query).get('assessment'), [code])
        self.assertGreater(rows, 600)

    def test_product_descriptions_previews_and_offers_are_preserved(self):
        products = json.loads((ROOT / 'data/print-and-go-products.json').read_text())
        old = json.loads(subprocess.check_output(['git', 'show', 'origin/main:data/print-and-go-products.json'], cwd=ROOT, text=True))
        previous = {p['id']: p for p in old}
        checked = 0
        current = {p['id']: p for p in products}
        self.assertTrue(set(previous).issubset(current), 'Existing product disappeared')
        inventory = {r['productId']:r for r in json.loads((ROOT / 'data/tpt-active-product-inventory.json').read_text())['products']}
        retired_replacements = {
            'tpt-18028311': 'tpt-19083262',
            'tpt-18029471': 'tpt-19083470',
            'tpt-18035388': 'tpt-19083746',
            'tpt-18035869': 'tpt-19084289',
            'tpt-18048259': 'tpt-19084442',
        }
        manifest_ids = {r['productId'] for r in json.loads((ROOT / 'data/tpt-product-preview-manifest.json').read_text())['products']}
        for product in products:
            if product['id'] in previous:
                for field in ['id', 'title', 'price', 'currency', 'tptUrl', 'url', 'curriculumCodes']:
                    self.assertEqual(product.get(field), previous[product['id']].get(field), (product['id'], field))
                if product['id'] in retired_replacements:
                    replacement = current[retired_replacements[product['id']]]
                    prior = previous[product['id']]
                    self.assertIs(product.get('available'), False)
                    self.assertTrue(replacement.get('available'))
                    self.assertEqual((replacement['market'], replacement['year'], replacement['subject']), (product['market'], product['year'], product['subject']))
                    self.assertEqual(replacement['url'], product['replacementUrl'])
                    self.assertEqual(product['retiredAt'], '2027-01-02')
                    self.assertNotIn(product['id'].removeprefix('tpt-'), inventory)
                    self.assertNotIn(product['id'].removeprefix('tpt-'), manifest_ids)
                    self.assertNotIn('previewImages', product)
                    path = ROOT / ('products/' + product['id']) / 'index.html'
                    notice = path.read_text()
                    self.assertIn('content="noindex,follow"', notice)
                    self.assertIn('href="' + replacement['url'] + '"', notice)
                else:
                    self.assertEqual(product.get('available'), previous[product['id']].get('available'), (product['id'], 'available'))
            else:
                pid = product['tptUrl'].rsplit('-',1)[-1]
                self.assertEqual(product['id'], 'tpt-'+pid)
                row = inventory[pid]
                self.assertTrue(product.get('available'))
                self.assertEqual((product['title'],product['tptUrl'],product['image'],product['free']), (row['title'],row['url'],row['image'],row['free']))
                self.assertNotIn('price', product)
                self.assertNotIn('currency', product)
                self.assertTrue(product['curriculumCodes'])
                self.assertTrue(product['previewImages'])
            # Gallery-bearing resources may retain a different original resource URL.
            # Test the actual published gallery route, not the legacy landing page.
            path = ROOT / (product.get('previewUrl') or product['url']).lstrip('/') / 'index.html'
            if not product.get('available') or not path.is_file():
                continue
            source = path.read_text(); checked += 1
            self.assertFalse(re.match(r'^0\s*[—–-]', product['description']))
            if product['id'] == 'tpt-19023832' and not product.get('previewImages'):
                # Known pre-existing term bundle packaging hold. Preserve the exact
                # unreleased gallery state rather than inventing a product block.
                prior_source = subprocess.check_output(
                    ['git', 'show', 'origin/main:' + str(path.relative_to(ROOT))],
                    cwd=ROOT, text=True)
                self.assertEqual(source, prior_source)
            else:
                self.assertEqual(source.count('priority-product-details:start'), 1, product['id'])
            for script in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', source, re.S):
                obj = json.loads(script)
                for node in obj.get('@graph', [obj]):
                    if node.get('@type') == 'Product':
                        self.assertEqual(node['description'], product['description'], product['id'])
            for preview in product.get('previewImages', []):
                self.assertTrue((ROOT / preview['src'].lstrip('/')).is_file())
                self.assertIn(preview['src'], source)
        self.assertGreater(checked, 250)


if __name__ == '__main__':
    unittest.main()
