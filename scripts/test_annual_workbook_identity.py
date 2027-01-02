import copy
import re
import unittest
from annual_workbook_identity import load_identities, annual_metadata
from sync_tpt_store import metadata, new_page, curriculum_framework, learn_schema, US
from product_detail_url import new_product_detail_url


class AnnualWorkbookTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load_identities()

    def row(self, ident):
        entry = self.manifest[ident]
        return {'productId': ident, 'title': entry['title'], 'url': entry['tptUrl'], 'free': False, 'isBundle': entry['subject'] == 'maths-science'}

    def test_nine_explicit_identities_and_counts(self):
        expected = {
            '19079419': (0,'maths',22), '19080035': (1,'maths',21),
            '19080311': (2,'maths',26), '19080626': (3,'maths',25),
            '19080873': (4,'maths',28), '19081646': (5,'maths',26),
            '19082075': (0,'science',13), '19082352': (1,'science',12),
            '19082509': (2,'science',14),
        }
        self.assertTrue(set(expected) <= set(self.manifest))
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

    def test_au_annual_identity_original_codes_and_counts(self):
        expected = {
            '19083262': (0,'maths',12,671), '19083470': (1,'maths',15,714),
            '19083746': (2,'maths',18,1003), '19084289': (3,'maths',23,1583),
            '19084442': (4,'maths',23,1869), '19084775': (5,'maths',24,2928),
            '19084969': (6,'maths',24,2433), '19085338': (0,'science',9,170),
            '19085362': (1,'science',10,161),
        }
        self.assertTrue(set(expected) <= set(self.manifest))
        for ident,(year,subject,count,pages) in expected.items():
            with self.subTest(ident=ident):
                p=annual_metadata(self.row(ident),self.manifest)
                self.assertEqual((p['market'],p['year'],p['subject'],len(p['curriculumCodes']),p['pageCount']),('au',year,subject,count,pages))
                self.assertEqual(p['curriculumCodes'],sorted(self.manifest[ident]['curriculumCodes']))
                self.assertEqual(p['yearLabel'],'Foundation' if year == 0 else f'Year {year}')
                self.assertNotIn('usGrade',p)
                self.assertFalse(p['isBundle'] or p['hasSlides'])
                self.assertEqual(p['resourceType'],'workbook')
                self.assertEqual(p['format'],'Printable workbook')
                self.assertTrue(all(code.startswith('AC9'+('M' if subject=='maths' else 'S')+('F' if year==0 else str(year))) for code in p['curriculumCodes']))

    def test_native_mixed_bundles_exact_member_union(self):
        expected = {
            '19082719':('us',0,35,841,{'19079419','19082075'}),
            '19082770':('us',1,33,975,{'19080035','19082352'}),
            '19082818':('us',2,40,1515,{'19080311','19082509'}),
            '19085371':('au',0,21,841,{'19083262','19085338'}),
            '19085401':('au',1,25,875,{'19083470','19085362'}),
        }
        for ident,(market,year,count,pages,members) in expected.items():
            with self.subTest(ident=ident):
                p=annual_metadata(self.row(ident),self.manifest)
                self.assertEqual((p['market'],p['year'],p['subject'],len(p['curriculumCodes']),p['pageCount']), (market,year,'maths-science',count,pages))
                self.assertEqual(set(p['memberIds']),members)
                self.assertEqual(set(p['curriculumCodes']),set().union(*(self.manifest[mid]['curriculumCodes'] for mid in members)))
                self.assertEqual(set(p['subjects']),{'maths','science'})
                self.assertEqual(p['format'],'Printable workbook bundle')
                self.assertEqual(p['resourceType'],'bundle')
                self.assertTrue(p['isBundle'] and p['hasPrintables'])
                self.assertFalse(p['hasSlides'])
                p.update(title=self.row(ident)['title'],id='tpt-'+ident,tptUrl=self.row(ident)['url'],free=False,description='Two standalone annual printable homeschool workbooks.',image='/icons/skillrhub-mark.svg')
                p['url']=new_product_detail_url(p['title'],ident,p['curriculumCodes'])
                p['seoTitle'],p['metaDescription']=metadata(p)
                self.assertLess(len(p['seoTitle']),70)
                self.assertLessEqual(len(p['metaDescription']),159)
                schema=learn_schema(p,'https://skillrhub.com'+p['url'])
                alignment={x['targetName']:x['educationalFramework'] for x in schema['educationalAlignment']}
                self.assertEqual(set(alignment),set(p['curriculumCodes']))
                for c,v in alignment.items():
                    self.assertEqual(v,'Australian Curriculum v9.0' if market=='au' else 'Common Core State Standards for Mathematics' if US.fullmatch(c) else 'Next Generation Science Standards')
                self.assertEqual(schema['inLanguage'],'en-US' if market=='us' else 'en-AU')
                if market=='us':
                    self.assertIn('Common Core math',p['metaDescription'])
                    self.assertIn('NGSS Science',p['metaDescription'])
                else:
                    self.assertIn('Australian Curriculum v9',p['metaDescription'])
                    self.assertNotIn('Common Core',p['metaDescription'])
                page=new_page(p,{})
                if market=='us':
                    self.assertIn('/homeschool-maths/',page)
                    self.assertIn('/homeschool-science/',page)
                else:
                    self.assertIn('/homeschooling-australia/#annual-maths-workbooks',page)
                    self.assertIn('/homeschooling-australia/#annual-science-workbooks',page)
                    self.assertIn('/homeschooling-australia/#annual-maths-science-bundles',page)
                    self.assertNotIn('/homeschool-maths/',page)
                    self.assertNotIn('/homeschool-science/',page)
                self.assertIn('two independent workbooks',page)
                self.assertIn(p['tptUrl'],page)
                self.assertNotIn('standalone printable workbook.',page)
                self.assertIn('subject=maths-science',page)

    def test_wrong_market_grade_subject_members_and_counts_rejected(self):
        mixed='19085371'
        for mutate in [
            lambda x:x[mixed].update(memberIds=['19083470','19085338']),
            lambda x:x[mixed].update(memberIds=['19083262','19083262']),
            lambda x:x[mixed].update(memberIds=['19079419','19082075']),
            lambda x:x[mixed].update(curriculumCodes=x[mixed]['curriculumCodes'][:-1]),
            lambda x:x[mixed].update(pageCount=840),
            lambda x:x[mixed].update(market='us'),
            lambda x:x[mixed].update(subject='maths'),
        ]:
            copied=copy.deepcopy(self.manifest); mutate(copied)
            with self.assertRaises(AssertionError):
                annual_metadata(self.row(mixed),copied)
        with self.assertRaises(AssertionError):
            annual_metadata(dict(self.row(mixed),memberIds=['19083262','19085362']),self.manifest)
        with self.assertRaises(AssertionError):
            annual_metadata(dict(self.row(mixed),isBundle=False),self.manifest)
        for ident,wrong in [('19085338','AC9S1U01'),('19083262','K.CC.A.1'),('19082509','1-PS4-1')]:
            copied=copy.deepcopy(self.manifest);copied[ident]['curriculumCodes'][0]=wrong
            with self.assertRaises(AssertionError):
                annual_metadata(self.row(ident),copied)

    def test_all_registered_identities_are_valid(self):
        for ident in self.manifest:
            with self.subTest(ident=ident):
                annual_metadata(self.row(ident),self.manifest)


if __name__ == '__main__':
    unittest.main()
