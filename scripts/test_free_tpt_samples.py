import re
import json
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote
import unittest
from pathlib import Path

from build_free_tpt_samples import ROOT, SNAPSHOT, resources, build
from normalize_resource_messaging import transform


class FreeSampleTests(unittest.TestCase):
    def test_all_generated_internal_destinations_exist(self):
        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []
                self.ids = set()
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'a' and 'href' in attrs:
                    self.links.append(attrs['href'])
                if 'id' in attrs:
                    self.ids.add(attrs['id'])
        parser = Links()
        source = (ROOT / 'worksheets/index.html').read_text()
        parser.feed(source)
        for href in parser.links:
            target = urlparse(href)
            if target.netloc and target.netloc != 'skillrhub.com':
                continue
            if not target.path:
                if target.fragment:
                    self.assertIn(target.fragment, parser.ids)
                continue
            path = ROOT / unquote(target.path).lstrip('/')
            if target.path.endswith('/'):
                path = path / 'index.html'
            self.assertTrue(path.is_file(), href)

    def test_only_observed_free_listings_and_matching_lessons(self):
        block = build()  # Fails on paid, missing, unavailable or mismatched listings.
        ids = re.findall(r'data-free-tpt-sample="(\d+)"', block)
        expected = [p['listingId'] for p in resources()]
        self.assertEqual(set(ids), set(expected))
        self.assertEqual(len(ids), len(set(ids)))
        observed = json.loads(SNAPSHOT.read_text())
        inventory = json.loads((ROOT / 'data/tpt-active-product-inventory.json').read_text())['products']
        catalogue = json.loads((ROOT / 'data/print-and-go-products.json').read_text())
        native_free = {p['productId'] for p in inventory if p.get('free') is True}
        catalogue_free = {p['tptUrl'].rsplit('-', 1)[-1] for p in catalogue if p.get('available') and p.get('free') is True}
        self.assertEqual(len(ids), observed['expectedCount'])
        self.assertEqual(set(ids), native_free)
        self.assertEqual(set(ids), catalogue_free)
        self.assertTrue(all(p.get('free') is True for p in resources()))
        self.assertTrue({"19021888", "19021907", "19021922", "19021927", "19021933", "19021944", "19021950"}.issubset(ids))
        self.assertEqual(sum(p['kind'] == 'worksheets' for p in resources()), sum(p['hasPrintables'] for p in catalogue if p.get('available') and p.get('free') is True))
        self.assertEqual(sum(p['kind'] == 'slides' for p in resources()), sum(not p['hasPrintables'] for p in catalogue if p.get('available') and p.get('free') is True))
        self.assertNotIn('.pdf', block)

    def test_cleanup_preserves_real_samples_and_existing_paid_policy(self):
        for name in ['index.html', 'worksheets/index.html']:
            source = (ROOT / name).read_text()
            self.assertEqual(transform(source, name), source, name)
        self.assertNotIn('Free worksheets', transform('<p>Free worksheets</p>', 'example.html'))

    def test_indexability_and_sample_section_survive(self):
        source = (ROOT / 'worksheets/index.html').read_text()
        self.assertEqual(source.count('id="free-tpt-samples"'), 1)
        self.assertIn('href="https://skillrhub.com/worksheets/"', source)
        self.assertIn('<meta name="robots" content="index, follow">', source)
        self.assertIn('free_tpt_sample_click', source)
        self.assertIn('https://app.skillrhub.com/?try=1', source)

    def test_ai_guides_match_the_verified_collection(self):
        items = resources()
        index = json.loads((ROOT / 'ai-index.json').read_text())['free_tpt_resources']
        self.assertEqual(index['total_resources'], len(items))
        self.assertEqual(index['printable_worksheet_resources'], sum(p['kind'] == 'worksheets' for p in items))
        self.assertEqual(index['teaching_resources'], sum(p['kind'] == 'slides' for p in items))
        for market, key in [('au', 'australian_printable_resources'), ('us', 'us_printable_resources')]:
            self.assertEqual(index[key], sum(p['kind'] == 'worksheets' and p['market'] == market for p in items))
        full = (ROOT / 'llms-full.txt').read_text().split('<!-- free-tpt-resources:start -->')[1].split('<!-- free-tpt-resources:end -->')[0]
        for item in items:
            self.assertIn(item['tptUrl'], full)
        free_urls = {item['tptUrl'] for item in items}
        observed_urls = set(re.findall(r'https://www\.teacherspayteachers\.com/Product/[^\s)]+', full))
        self.assertEqual(observed_urls, free_urls)
        for name in ['llms.txt', 'llms-full.txt']:
            text = (ROOT / name).read_text()
            self.assertIn('TpT requires an account to download', text)
            self.assertIn('https://skillrhub.com/worksheets/#free-tpt-samples', text)


if __name__ == '__main__':
    unittest.main()
