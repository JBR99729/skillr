import copy
import re
import unittest
from annual_workbook_identity import load_identities, annual_metadata
from sync_tpt_store import metadata, new_page, curriculum_framework, US
from product_detail_url import new_product_detail_url


class AnnualWorkbookTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load_identities()

    def row(self, ident):
        entry = self.manifest[ident]
        return {'productId': ident, 'title': entry['title'], 'url': entry['tptUrl'], 'free': False, 'isBundle': False}

    def test_nine_explicit_identities_and_counts(self):
        expected = {
            '19079419': (0,'maths',22), '19080035': (1,'maths',21),
            '19080311': (2,'maths',26), '19080626': (3,'maths',25),
            '19080873': (4,'maths',28), '19081646': (5,'maths',26),
            '19082075': (0,'science',13), '19082352': (1,'science',12),
            '19082509': (2,'science',14),
        }
        self.assertEqual(set(self.manifest), set(expected))
        for ident, (year, subject, count) in expected.items():
            with self.subTest(ident=ident):
                row = self.row(ident)
                p = annual_metadata(row, self.manifest)
                self.assertEqual((p['year'],p['subject'],len(p['curriculumCodes'])),(year,subject,count))
                self.assertEqual(p['market'],'us')
                self.assertEqual(p['usGrade'],'K' if year==0 else str(year))
                self.assertEqual(p['resourceType'],'workbook')
                self.assertTrue(p['hasPrintables'])
                self.assertFalse(p['isBundle'] or p['hasSlides'])
                if subject=='science':
                    self.assertTrue({'K-2-ETS1-1','K-2-ETS1-2','K-2-ETS1-3'} <= set(p['curriculumCodes']))
                    self.assertFalse(any(US.fullmatch(c) for c in p['curriculumCodes']))
                else:
                    self.assertTrue(all(US.fullmatch(c) for c in p['curriculumCodes']))

    def test_preserve_previous_child_and_native_identity_fields(self):
        row = self.row('19079419')
        old = {'market':'us','subject':'maths','year':0,'curriculumCodes':['K.CC.B.4a','5.NF.B.4a'],'id':'tpt-19079419','url':'/products/published-existing/','previewUrl':'/verified-preview/','image':'/verified-cover.webp','previewProvenance':{'public':True}}
        before = copy.deepcopy(old)
        patch = annual_metadata(row, self.manifest, old)
        self.assertEqual(old,before)
        self.assertIn('K.CC.B.4a',patch['curriculumCodes'])
        self.assertNotIn('5.NF.B.4a',patch['curriculumCodes'])
        old.update(patch)
        for field in ('id','url','previewUrl','image','previewProvenance'):
            self.assertEqual(old[field],before[field])

    def test_no_guess_from_title_and_wrong_native_identity_rejected(self):
        row=self.row('19082509')
        self.assertIsNone(annual_metadata(dict(row,productId='unrecognised'),self.manifest))
        for changes in ({'url':self.manifest['19082352']['tptUrl']},{'isBundle':True},{'free':True},{'title':'Grade 2 Maths Workbook'}):
            with self.assertRaises(AssertionError):
                annual_metadata(dict(row,**changes),self.manifest)

    def test_generated_native_metadata_and_navigation(self):
        for ident in ('19079419','19081646','19082075','19082352','19082509'):
            row=self.row(ident)
            p=annual_metadata(row,self.manifest)
            p.update(title=row['title'],id='tpt-'+ident,tptUrl=row['url'],free=False,description='Full-year printable homeschool workbook.',image='/icons/skillrhub-mark.svg')
            p['url']=new_product_detail_url(row['title'],ident,p['curriculumCodes'])
            p['seoTitle'],p['metaDescription']=metadata(p)
            source=new_page(p,{})
            self.assertIn('Workbook',p['seoTitle'])
            self.assertIn('standalone printable workbook',source)
            self.assertIn(p['tptUrl'],source)
            self.assertLess(len(p['seoTitle']),70)
            self.assertLessEqual(len(p['metaDescription']),159)
            if p['subject']=='science':
                self.assertIn('NGSS Science',p['metaDescription'])
                self.assertNotIn('Common Core',p['metaDescription'])
                self.assertIn('Next Generation Science Standards',source)
                self.assertIn('/us-resources/#standard-k-2-ets1-1',source)
                self.assertIn('/homeschool-science/',source)
            else:
                self.assertIn('Common Core',p['metaDescription'])
                self.assertIn('/homeschool-maths/',source)
            self.assertNotIn('A bundle may include',source)


if __name__ == '__main__':
    unittest.main()
