import unittest
from product_detail_url import new_product_detail_url

class NewProductUrlTest(unittest.TestCase):
    def test_math(self):
        self.assertEqual(new_product_detail_url("9th Grade Solving Equations by Graphing Slides | Algebra I | HSA-REI.D.11", "19050682", ["HSA.REI.D.11"]), "/products/9th-grade-solving-equations-by-graphing-slides-hsa-rei-d-11-19050682/")
    def test_ngss(self):
        self.assertEqual(new_product_detail_url("2nd Grade Plant Needs Worksheets | Sunlight & Water Fair Tests | 2-LS2-1", "19050435", ["2-LS2-1"]), "/products/2nd-grade-plant-needs-worksheets-2-ls2-1-19050435/")
    def test_same_title_distinct_ids(self):
        self.assertNotEqual(new_product_detail_url("Fractions", "123", ["4.NF.A.1"]), new_product_detail_url("Fractions", "124", ["4.NF.A.1"]))
    def test_no_invented_single_code(self):
        self.assertEqual(new_product_detail_url("Year 1 Maths Bundle", 123, ["AC9M1N01","AC9M1N02"]), "/products/year-1-maths-bundle-123/")
    def test_code_once(self):
        self.assertEqual(new_product_detail_url("Counting AC9M1N01", 123, ["AC9M1N01"]), "/products/counting-ac9m1n01-123/")
    def test_invalid_id(self):
        with self.assertRaises(ValueError): new_product_detail_url("Fractions", "no-id")

if __name__ == "__main__":
    unittest.main()
