"""Regression checks for the narrow owner-authorized four-page free excerpt path."""
import copy
import json
import unittest
from validate_product_preview_sync import ROOT, FREE_EXCERPT_PROOFS, FREE_SITE_EXCERPT_ID, FREE_EXCERPT_SOURCE, NGSS_FREE_PROOFS, NATIVE_BUNDLE_PREVIEW_PROOFS, validate_free_excerpt, validate_native_bundle_preview


class FreeExcerptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = {
            p["tptUrl"].rsplit("-", 1)[-1]: p
            for p in json.loads((ROOT / "data/print-and-go-products.json").read_text())
        }
        cls.inventory = {
            p["productId"]: p
            for p in json.loads((ROOT / "data/tpt-active-product-inventory.json").read_text())["products"]
        }
        cls.manifest = {
            r["productId"]: r
            for r in json.loads((ROOT / "data/tpt-product-preview-manifest.json").read_text())["products"]
        }

    def setUp(self):
        pid = "19021907"
        self.record = copy.deepcopy(self.manifest[pid])
        self.product = copy.deepcopy(self.catalogue[pid])
        self.native_row = copy.deepcopy(self.inventory[pid])

    def reject(self):
        with self.assertRaises((AssertionError, KeyError)):
            validate_free_excerpt(self.record, self.product, self.native_row)

    def test_reviewed_exact_free_sources(self):
        for pid in set(FREE_EXCERPT_PROOFS) | {FREE_SITE_EXCERPT_ID} | set(NGSS_FREE_PROOFS):
            with self.subTest(pid=pid):
                validate_free_excerpt(self.manifest[pid], self.catalogue[pid], self.inventory[pid])

    def test_paid_product_rejected(self):
        self.product["free"] = False
        self.reject()

    def test_paid_native_row_rejected(self):
        self.native_row["free"] = False
        self.reject()

    def test_unknown_free_product_rejected(self):
        self.record["productId"] = "99999999"
        self.reject()

    def test_bundle_rejected(self):
        self.product["isBundle"] = True
        self.reject()

    def test_key_page_rejected(self):
        self.record["images"][0]["sourcePage"] = 4
        self.reject()

    def test_second_image_rejected(self):
        self.record["images"].append(copy.deepcopy(self.record["images"][0]))
        self.reject()

    def test_wrong_pdf_digest_rejected(self):
        self.record["source"]["sha256"] = "0" * 64
        self.reject()

    def test_wrong_cover_digest_rejected(self):
        self.record["source"]["nativeListingCoverSha256"] = "0" * 64
        self.reject()

    def test_wrong_size_rejected(self):
        self.record["source"]["nativeFileByteCount"] += 1
        self.reject()

    def test_wrong_code_rejected(self):
        self.record["code"] = "1.NBT.A.2"
        self.reject()

    def test_wrong_listing_rejected(self):
        self.record["source"]["nativeListingTitle"] = "Unrelated worksheet"
        self.reject()

    def test_site_source_rejects_other_pages_and_unmatched_provenance(self):
        pid = FREE_SITE_EXCERPT_ID
        for field, value in (("sourcePage", 6), ("sourcePage", 1)):
            with self.subTest(field=field, value=value):
                record = copy.deepcopy(self.manifest[pid])
                record["images"][0][field] = value
                with self.assertRaises(AssertionError):
                    validate_free_excerpt(record, self.catalogue[pid], self.inventory[pid])
        for field, value in (("nativeFileName", "other.pdf"), ("siteHostedSourcePath", "/unrelated.pdf"), ("ownerOriginalSha256", "0" * 64), ("nativeFileByteCount", 55042)):
            with self.subTest(field=field):
                record = copy.deepcopy(self.manifest[pid])
                record["source"][field] = value
                with self.assertRaises(AssertionError):
                    validate_free_excerpt(record, self.catalogue[pid], self.inventory[pid])
        paid = dict(self.catalogue[pid], free=False)
        with self.assertRaises(AssertionError):
            validate_free_excerpt(self.manifest[pid], paid, self.inventory[pid])

    def test_ngss_only_model_page_two(self):
        for pid in NGSS_FREE_PROOFS:
            for page in (1,3,4):
                record=copy.deepcopy(self.manifest[pid])
                record['images'][0]['sourcePage']=page
                with self.assertRaises(AssertionError):
                    validate_free_excerpt(record,self.catalogue[pid],self.inventory[pid])
            with self.assertRaises(AssertionError):
                validate_free_excerpt(self.manifest[pid],dict(self.catalogue[pid],free=False),self.inventory[pid])
    def test_exact_native_bundle_promos(self):
        for pid in NATIVE_BUNDLE_PREVIEW_PROOFS:
            validate_native_bundle_preview(self.manifest[pid],self.catalogue[pid],self.inventory[pid])
            record=copy.deepcopy(self.manifest[pid]);record['source']['sha256']='0'*64
            with self.assertRaises(AssertionError):
                validate_native_bundle_preview(record,self.catalogue[pid],self.inventory[pid])
    def test_other_galleries_keep_paid_rules(self):
        for pid, record in self.manifest.items():
            if record["source"]["sourceType"] == FREE_EXCERPT_SOURCE:
                self.assertIn(pid, set(FREE_EXCERPT_PROOFS) | {FREE_SITE_EXCERPT_ID} | set(NGSS_FREE_PROOFS))
            else:
                self.assertEqual(record["source"]["sourceType"], "seller-product-preview-pdf")
                self.assertGreaterEqual(len(record["images"]), 3)
                self.assertLessEqual(len(record["images"]), 5)


if __name__ == "__main__":
    unittest.main()
