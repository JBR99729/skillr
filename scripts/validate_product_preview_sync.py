#!/usr/bin/env python3
"""Validate verified product preview records without altering catalogue or topic pages.

The manifest contains only public preview provenance (filename, digest, page and
actual dimensions). It must not contain source download links, private paths, or
full buyer files. Run after a preview-bearing product sync.
"""
import hashlib
import json
import re
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
# Reviewed owner-authorized originals, not native seller promotional PDFs.
# Active native Free PDF title, exact file byte count and matching cover corroborate each source.
FREE_EXCERPT_SOURCE = "seller-authorized-free-resource-excerpt"
FREE_EXCERPT_ARCHIVE_SHA256 = "2bfe3ef950363ac05befc322a43a38e18ae49f6b339574e9d0887fbed6c40222"
FREE_EXCERPT_PROOFS = {
    '19021888': ('K.CC.A.1', 702693, '35d9c2c8f30fd039f14c4d4f4dce26cbeaada8978ef6e174b5ab5eec579592b3', 'a524aa89184071e842bdb92b25a2ec84339301db824800dc79737341c2257853', 'aa55a4a284adc2423987a587c4fdd484ae21fd4332445c2a4d982357d5cb8e45'),
    '19021907': ('1.NBT.A.1', 946516, '39e993a5f752d1c3f5dac518980db9f332ce828fab81cf958d41842404b41b43', '8244ebdeafcc138ead5d3b32e8ba93c5d8713dd5674983c675606e5dd3cbe1c8', 'c7be1891b309a9503a030f7ef001f643ab09bc30bd41056d047d54ede92ef76d'),
    '19021922': ('2.OA.B.2', 547078, '780dde8d6f7475fb05bdbeeaee710ceacf5e56fbc299b1ad6baa34a09b36dd79', '26525bf6764134102b7bbc416f93494c88b7a1c6e593abd610cf5aded2fcb493', 'fa0531495fc59c44d2c969adf405efc09a845c28fbb425c871f8505569867c86'),
    '19021927': ('3.OA.A.1', 780696, '13b8c769268232bd4fc3e592d373c5003d23407905d100b59739c720d6e33783', '8f557971a33788c87aee736b4c921e79733e284141b74b093ebf9fc16b28e022', 'f9d72ed41bb7210117ea3416a7496e64629b4768fc3078ab91b5c89118cd6867'),
    '19021933': ('4.NBT.A.1', 514372, '9eab7a710388248b5858f1bad25604a1fb36cd64e663f5c14feb2a58b895efc2', 'c5ee9eb090b3fcfcaa93c3ac5fda352a4c4d3647d0e357f7f7c5ce570b59d2d8', 'ed492128c8105bcaba442aba2ed9e2ff91e5a03e611609482776e6307f86105d'),
    '19021944': ('5.NBT.A.1', 470732, 'bd53791295d3dd9cba910804c195c57518a76a7bc16f1ba0077ccf7728d7e70c', 'c750de89514633e41902915f9c9202d081e00ae3542c66a3d5e3102ed37d5693', 'c1acb414afc55df922f103cc6cc5c01f6473d31d6daaa5c56b761863c8924550'),
    '19021950': ('6.NS.C.6', 697371, 'fa13789ffe3d4e1bfd4166d89faa911e5d34c782048a0e00447507718c7cdd09', 'e020d8fe4fa4adf01353920eaf61a7b7275e17e8384a98c875ab30749f90122c', 'e8ed271cde4947c738d34bb4240d5cff1d21f1a2f2dac72e355b3ae741693be1'),
}

# This older Australian free pack had no native promotional PDF. Its original
# authorized Library PDF matches the already-published source bytes exactly;
# native title, filename, curriculum code, page count and length corroborate it.
# The native listing cover is recorded separately, not claimed to match the PDF.
FREE_SITE_EXCERPT_ID = "17492537"
FREE_SITE_PDF_SHA256 = "4a3e3bfb61bab5dc5365e4f46888af4dcd459f8f6c39392d1867954232198572"
FREE_SITE_IMAGE_SHA256 = "6d67ee368544fd29500c8e878c198496215165e898db42f57f07cd87f1a22582"
FREE_SITE_COVER_SHA256 = "4b233dcc900d5e29d94cb9ba5d77d3dd3e1c354fe8c1c56ad6030be95a953f83"
FREE_SITE_SOURCE_PATH = "/downloads/free-resources/skillr-free-year-3-telling-time-mini-pack.pdf"

def validate_site_free_excerpt(r, p, native_row):
    pid = r["productId"]
    s = r["source"]
    assert pid == FREE_SITE_EXCERPT_ID and p.get("free") is True and native_row.get("free") is True, pid
    assert p.get("available") and not p.get("isBundle") and p.get("resourceType") == r["format"] == "worksheet", pid
    assert p.get("curriculumCodes") == ["AC9M3M04"] and r["code"] == "AC9M3M04", pid
    assert r["detailUrl"] == p["url"] == "/products/year-3-telling-time-free/", pid
    assert not r.get("topicPreviewUrl") and not r.get("bundlePreviewComponent"), pid
    assert s["sourceType"] == FREE_EXCERPT_SOURCE and s["sourceOrigin"] == "seller-authorized-site-original", pid
    assert s["sourcePageCount"] == s["resourcePageCount"] == p["verifiedListingFacts"]["pages"] == 7, pid
    assert s["fileName"] == "skillr-free-year-3-telling-time-mini-pack.pdf", pid
    assert s["sha256"] == s["ownerOriginalSha256"] == s["siteHostedSourceSha256"] == FREE_SITE_PDF_SHA256, pid
    assert s["siteHostedSourcePath"] == FREE_SITE_SOURCE_PATH, pid
    raw = (ROOT / FREE_SITE_SOURCE_PATH.lstrip("/")).read_bytes()
    assert len(raw) == s["nativeFileByteCount"] == 55043 and hashlib.sha256(raw).hexdigest() == FREE_SITE_PDF_SHA256, pid
    assert s["nativeFileName"] == "Year3TellingTimeFREEWorksheetsAnalogClocksAC9M3M04.pdf", pid
    assert s["nativeListingCoverSha256"] == FREE_SITE_COVER_SHA256, pid
    assert s["nativeListingEvidence"] == "active-free-pdf-matching-title-code-file-name-page-count-and-byte-count", pid
    assert s["nativeProductId"] == pid and s["nativeListingTitle"] == p["title"] == native_row["title"] and s["reviewedAt"], pid
    assert len(r["images"]) == 1 and r["images"][0]["sourcePage"] == 3, pid
    a = r["images"][0]
    assert a["src"] == "/assets/product-previews/17492537/preview-03.webp" and (a["width"], a["height"]) == (1200, 1698), pid
    assert hashlib.sha256((ROOT / a["src"].lstrip("/")).read_bytes()).hexdigest() == FREE_SITE_IMAGE_SHA256, pid
    assert a["caption"].endswith(" — selected free-resource excerpt.") and not a.get("sourceCropRect") and not a.get("sourcePanel"), pid


# Exact January 1 owner-authorized science mini-lesson originals and native bundle promo receipts.
# An owner-authorized free excerpt is not a native buyer file or promotional PDF.
NGSS_FREE_PROOFS = {'19066490': {'source': {'fileName': 'SkillrHub_Free_KPS21_Pushes_and_Pulls_Mini_Lesson.pdf', 'sha256': '05f2b2b3d153e70deb0146709b018af49108a121eece5a0444c932d062238218', 'sourceType': 'seller-authorized-free-resource-excerpt', 'sourceOrigin': 'seller-authorized-upload-original', 'sourcePageCount': 4, 'resourcePageCount': 4, 'nativeFileByteCount': 1383366, 'nativeListingCoverSha256': '292db76c022e3dfdadf9ae7ce59f1ba162d9dd6497792c3b5ceed3628fe6722c', 'nativeListingEvidence': 'active-free-pdf-matching-title-code-page-count-and-byte-count', 'nativeFileName': 'FREEKindergartenPushesPullsScienceMiniLessonNGSSKPS21.pdf', 'nativeProductId': '19066490', 'nativeListingTitle': 'FREE Kindergarten Pushes & Pulls Science Mini-Lesson | NGSS K-PS2-1', 'reviewedAt': '2027-01-01'}, 'image': {'src': '/assets/product-previews/19066490/preview-02.webp', 'alt': 'K-PS2-1 resource preview: Compare push strength and direction — selected free-resource excerpt.', 'caption': 'Compare push strength and direction — selected free-resource excerpt.', 'width': 1200, 'height': 1553, 'sourcePage': 2}, 'imageSha256': 'd4138e18ffe82ec9fd95b92ee74474b422235d1450e159d032da3ea31e0531ad'}, '19066380': {'source': {'fileName': 'SkillrHub_Free_1PS41_Sound_and_Vibrations_Mini_Lesson.pdf', 'sha256': '77eb6f116925239b41ff8d8577e5f5a9f9ee5b0d7e3131c137bdeb720cc878b2', 'sourceType': 'seller-authorized-free-resource-excerpt', 'sourceOrigin': 'seller-authorized-upload-original', 'sourcePageCount': 4, 'resourcePageCount': 4, 'nativeFileByteCount': 846148, 'nativeListingCoverSha256': '4bf255aa0ef8c0c88a9b7286ced8098666a7d3ddc6dc2b119bc5a2255501a948', 'nativeListingEvidence': 'active-free-pdf-matching-title-code-page-count-and-byte-count', 'nativeFileName': 'FREE1stGradeSoundVibrationsScienceMiniLessonNGSS1PS41.pdf', 'nativeProductId': '19066380', 'nativeListingTitle': 'FREE 1st Grade Sound & Vibrations Science Mini-Lesson | NGSS 1-PS4-1', 'reviewedAt': '2027-01-01'}, 'image': {'src': '/assets/product-previews/19066380/preview-02.webp', 'alt': '1-PS4-1 resource preview: Observe how a moving strip makes sound — selected free-resource excerpt.', 'caption': 'Observe how a moving strip makes sound — selected free-resource excerpt.', 'width': 1200, 'height': 1553, 'sourcePage': 2}, 'imageSha256': 'c02d05877deed8708b28d81f1800942e7017f7f0c1d89a6d29a9b64d2fe9a5a4'}}
NATIVE_BUNDLE_PREVIEW_PROOFS = {'19066213': {'source': {'fileName': 'demo2ndGradeFastSlowEarthChangesBundleSlidesWorksheets2ESS1119066213.pdf', 'sha256': 'dec1f8a7f558f0a98f9e67253274fd0ee8e138463280f396f2df5977fa0c1dca', 'sourceType': 'seller-product-preview-pdf', 'sourcePageCount': 7, 'reviewedAt': '2027-01-01', 'resourceCombinedPageCount': 137}, 'images': [{'src': '/assets/product-previews/19066213/preview-02.webp', 'alt': '2-ESS1-1 resource preview: Model an observation', 'caption': 'Model an observation', 'width': 1200, 'height': 975, 'sourcePage': 2}, {'src': '/assets/product-previews/19066213/preview-03.webp', 'alt': '2-ESS1-1 resource preview: Work through a slow change', 'caption': 'Work through a slow change', 'width': 1200, 'height': 975, 'sourcePage': 3}, {'src': '/assets/product-previews/19066213/preview-05.webp', 'alt': '2-ESS1-1 resource preview: Daily worksheet practice', 'caption': 'Daily worksheet practice', 'width': 1200, 'height': 975, 'sourcePage': 5}], 'imageSha256': ['06c5edb74fe2cedabc62956330930c02d77e09105b831758cd5be05b6e71289a', '494d6deafd3a09eaaaffd84d77010733e582181905c10c613e0f66b53b4a2d59', '71b90708f5ec0c43daff3216eac60573b9baacecdfc0115613561452857338ef'], 'codes': ['2-ESS1-1']}, '19066413': {'source': {'fileName': 'demoKindergartenScienceTerm1BundlePushesPullsMotionNGSS19066413.pdf', 'sha256': 'c507b45fc9a68b61fbe75782f2bb193cf311eef96dadf4451c71d308a6acfa68', 'sourceType': 'seller-product-preview-pdf', 'sourcePageCount': 3, 'reviewedAt': '2027-01-01', 'resourceCombinedPageCount': 86}, 'images': [{'src': '/assets/product-previews/19066413/preview-01.webp', 'alt': 'K-PS2-1 resource preview: Term 1 teaching and worksheet overview', 'caption': 'Term 1 teaching and worksheet overview', 'width': 1200, 'height': 834, 'sourcePage': 1}, {'src': '/assets/product-previews/19066413/preview-02.webp', 'alt': 'K-PS2-1 resource preview: Investigate push and pull effects', 'caption': 'Investigate push and pull effects', 'width': 1200, 'height': 834, 'sourcePage': 2}, {'src': '/assets/product-previews/19066413/preview-03.webp', 'alt': 'K-PS2-1 resource preview: Compare design changes in motion', 'caption': 'Compare design changes in motion', 'width': 1200, 'height': 834, 'sourcePage': 3}], 'imageSha256': ['9de6cec5bcd655aaa73a41a46d68db5a4413dba39afb86f3117169be266c1b1a', 'bf7a7c745c115a7b4461fa5ca10a2721c83874deb581552c3367c52171e658d0', '8be1c363e0fea66b8f79fde3a367549d1f04561d63f453cdcf23661c0b6abf0c'], 'codes': ['K-PS2-1', 'K-PS2-2']}, '19066436': {'source': {'fileName': 'demoKindergartenScienceTerm2BundleSunlightShadeWeatherNGSS19066436.pdf', 'sha256': '924e3b8b9b488247dea07b096bc6a45d8c168713fb0fbf6f153a6dfe0b5089c5', 'sourceType': 'seller-product-preview-pdf', 'sourcePageCount': 5, 'reviewedAt': '2027-01-01', 'resourceCombinedPageCount': 221}, 'images': [{'src': '/assets/product-previews/19066436/preview-02.webp', 'alt': 'K-PS3-1 resource preview: Observe sunlight and warmth', 'caption': 'Observe sunlight and warmth', 'width': 1200, 'height': 834, 'sourcePage': 2}, {'src': '/assets/product-previews/19066436/preview-03.webp', 'alt': 'K-PS3-1 resource preview: Build and test shade', 'caption': 'Build and test shade', 'width': 1200, 'height': 834, 'sourcePage': 3}, {'src': '/assets/product-previews/19066436/preview-04.webp', 'alt': 'K-PS3-1 resource preview: Record local weather patterns', 'caption': 'Record local weather patterns', 'width': 1200, 'height': 834, 'sourcePage': 4}, {'src': '/assets/product-previews/19066436/preview-05.webp', 'alt': 'K-PS3-1 resource preview: Forecasts and weather safety', 'caption': 'Forecasts and weather safety', 'width': 1200, 'height': 834, 'sourcePage': 5}], 'imageSha256': ['050dde58097e1b6f3e8cefb4f64528348392313f8f1ea36099b446fc70686bb6', '759421821163ff3196a36198ee2291a6f882e8d3867991db3c660e2469cf103d', '04724fdc373882297ac43d8b782d77c6a9e9427d914c7be9982e1bf7fd2e0703', '2c258e02ff8772816adbe5cb1937502f234e9c118f04585c2bbedf2449e9cc54'], 'codes': ['K-PS3-1', 'K-PS3-2', 'K-ESS2-1', 'K-ESS3-2']}, '19066457': {'source': {'fileName': 'demoKindergartenScienceTerm3BundleLivingThingsOurEnvironmentNGSS19066457.pdf', 'sha256': '88b15980420c424df970121afa30235523443ee1fea4406a36732a9582102145', 'sourceType': 'seller-product-preview-pdf', 'sourcePageCount': 5, 'reviewedAt': '2027-01-01', 'resourceCombinedPageCount': 181}, 'images': [{'src': '/assets/product-previews/19066457/preview-02.webp', 'alt': 'K-LS1-1 resource preview: Observe what living things need', 'caption': 'Observe what living things need', 'width': 1200, 'height': 834, 'sourcePage': 2}, {'src': '/assets/product-previews/19066457/preview-03.webp', 'alt': 'K-LS1-1 resource preview: How living things change places', 'caption': 'How living things change places', 'width': 1200, 'height': 834, 'sourcePage': 3}, {'src': '/assets/product-previews/19066457/preview-04.webp', 'alt': 'K-LS1-1 resource preview: Model needs and habitats', 'caption': 'Model needs and habitats', 'width': 1200, 'height': 834, 'sourcePage': 4}, {'src': '/assets/product-previews/19066457/preview-05.webp', 'alt': 'K-LS1-1 resource preview: Communicate ways to help places', 'caption': 'Communicate ways to help places', 'width': 1200, 'height': 834, 'sourcePage': 5}], 'imageSha256': ['0ce062e0b3c93d6350db25db7d1d09bff5de5d43a429769f2cb3a00ea4aaff66', 'a803a8940b85def7d8d170bb28c9ad112f0166cc8c8b01a136dcc47dc19ef7e3', '08592625a557be446940eccf682f55f4f839740b2fea456217e1952e39aee322', '37a946cbfab7ccafdd8a0e7ae4fc5725da4c42ea7251f6446bac576263f9211b'], 'codes': ['K-LS1-1', 'K-ESS2-2', 'K-ESS3-1', 'K-ESS3-3']}, '19066467': {'source': {'fileName': 'demoKindergartenScienceTerm4BundleEngineeringDesignNGSS19066467.pdf', 'sha256': 'b02612d4d30bed5b970d75bc8ac3b2a26993a3e80cb222b5441a1b4db837a46b', 'sourceType': 'seller-product-preview-pdf', 'sourcePageCount': 4, 'reviewedAt': '2027-01-01', 'resourceCombinedPageCount': 232}, 'images': [{'src': '/assets/product-previews/19066467/preview-02.webp', 'alt': 'K-2-ETS1-1 resource preview: Find and define the problem', 'caption': 'Find and define the problem', 'width': 1200, 'height': 834, 'sourcePage': 2}, {'src': '/assets/product-previews/19066467/preview-03.webp', 'alt': 'K-2-ETS1-1 resource preview: Sketch or model a solution', 'caption': 'Sketch or model a solution', 'width': 1200, 'height': 834, 'sourcePage': 3}, {'src': '/assets/product-previews/19066467/preview-04.webp', 'alt': 'K-2-ETS1-1 resource preview: Test and compare two designs', 'caption': 'Test and compare two designs', 'width': 1200, 'height': 834, 'sourcePage': 4}], 'imageSha256': ['eedff93887472f6cf92268f9d6992744d6b34bd346273ea7b20eca2b87ed9fc5', 'e643fe839c96d1e6ab32eaf2f8f6b1cd3e79a75eefe742f1f8e948aae86f37bd', '30f25dc799d511eb68d77cf0dbd176f4c96e2a03fb955f3baaf339d685e5c0b1'], 'codes': ['K-2-ETS1-1', 'K-2-ETS1-2', 'K-2-ETS1-3']}}

def validate_ngss_free_excerpt(r,p,native_row):
    pid=r['productId']; proof=NGSS_FREE_PROOFS[pid]
    assert p.get('available') and p.get('free') is True and native_row.get('free') is True, pid
    assert not p.get('isBundle') and p['resourceType']==r['format']=='worksheet', pid
    assert p['subject']=='science' and p['market']=='us' and p['curriculumCodes']==[r['code']], pid
    assert r['source']==proof['source'] and r['source']['nativeListingTitle']==p['title']==native_row['title'], pid
    assert r['source']['nativeProductId']==pid and r['source']['sourcePageCount']==r['source']['resourcePageCount']==p['verifiedListingFacts']['pages']==4, pid
    assert r['images']==[proof['image']] and r['images'][0]['sourcePage']==2, pid
    assert r['detailUrl']==p['url'] and not r.get('topicPreviewUrl') and not r.get('bundlePreviewComponent'), pid
    a=r['images'][0]
    assert hashlib.sha256((ROOT/a['src'].lstrip('/')).read_bytes()).hexdigest()==proof['imageSha256'], pid

def validate_native_bundle_preview(r,p,native_row):
    pid=r['productId'];proof=NATIVE_BUNDLE_PREVIEW_PROOFS[pid]
    assert p.get('available') and p.get('isBundle') and not p.get('free') and not native_row.get('free'), pid
    assert p['title']==native_row['title'] and p['curriculumCodes']==proof['codes'], pid
    assert r['format']=='bundle' and r['source']==proof['source'] and r['images']==proof['images'], pid
    assert r['source']['sourcePageCount']<r['source']['resourceCombinedPageCount'], pid
    assert sum(p['verifiedListingFacts'][k] for k in ('slides','pages'))==r['source']['resourceCombinedPageCount'], pid
    assert not r.get('topicPreviewUrl') and not r.get('bundlePreviewComponent'), pid
    for a,digest in zip(r['images'],proof['imageSha256']):
        assert hashlib.sha256((ROOT/a['src'].lstrip('/')).read_bytes()).hexdigest()==digest, pid

def validate_free_excerpt(r, p, native_row):
    pid = r["productId"]
    if pid in NGSS_FREE_PROOFS:
        return validate_ngss_free_excerpt(r,p,native_row)
    if pid == FREE_SITE_EXCERPT_ID:
        return validate_site_free_excerpt(r, p, native_row)
    code, size, pdf_sha, cover_sha, excerpt_sha = FREE_EXCERPT_PROOFS[pid]
    source = r["source"]
    assert p.get("free") is True and native_row.get("free") is True, pid
    assert p.get("resourceType") == "worksheet" and not p.get("isBundle"), pid
    assert r["format"] == "worksheet" and p["curriculumCodes"] == [code] and r["code"] == code, pid
    assert not r.get("topicPreviewUrl") and not r.get("bundlePreviewComponent"), pid
    assert source["sourceType"] == FREE_EXCERPT_SOURCE and source["sourceOrigin"] == "seller-authorized-upload-archive", pid
    assert source["sourcePageCount"] == source["resourcePageCount"] == 4, pid
    assert p.get("verifiedListingFacts", {}).get("pages") == 4, pid
    assert source["sha256"] == pdf_sha and source["nativeFileByteCount"] == size, pid
    assert source["nativeListingCoverSha256"] == cover_sha and source["archiveSha256"] == FREE_EXCERPT_ARCHIVE_SHA256, pid
    assert source["nativeListingEvidence"] == "active-free-pdf-matching-byte-count-and-cover", pid
    assert source["nativeProductId"] == pid and source["nativeListingTitle"] == p["title"] == native_row["title"], pid
    assert source["fileName"] == "Free_Math_Review.pdf" and source["reviewedAt"], pid
    assert len(r["images"]) == 1 and r["images"][0]["sourcePage"] == 1, pid
    assert r["images"][0]["src"] == "/assets/product-previews/" + pid + "/preview-01.webp", pid
    assert (r["images"][0]["width"], r["images"][0]["height"]) == (1200, 1553), pid
    assert hashlib.sha256((ROOT / r["images"][0]["src"].lstrip("/")).read_bytes()).hexdigest() == excerpt_sha, pid
    assert r["images"][0]["caption"].endswith(" — selected free-resource excerpt."), pid
    assert not r["images"][0].get("sourceCropRect") and not r["images"][0].get("sourcePanel"), pid
    assert r["detailUrl"] == p["url"] == "/products/tpt-" + pid + "/", pid

class LinksAndImages(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = []
        self.images = []
        self.feed(source)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img":
            self.images.append(a)

def main():
    active = json.loads((ROOT / "data/tpt-active-product-inventory.json").read_text())
    active_by_id = {p["productId"]: p for p in active["products"]}
    active_ids = set(active_by_id)
    catalogue = json.loads((ROOT / "data/print-and-go-products.json").read_text())
    ids = [re.search(r"(\d+)$", p["tptUrl"]).group(1) for p in catalogue]
    assert len(ids) == len(set(ids)), "Duplicate product IDs"
    by_id = dict(zip(ids, catalogue))
    manifest = json.loads((ROOT / "data/tpt-product-preview-manifest.json").read_text())["products"]
    assert len(manifest) == len({p["productId"] for p in manifest})
    assets = set()
    asset_sources = {}
    by_manifest = {r['productId']: r for r in manifest}
    topics = set()
    for r in manifest:
        pid = r["productId"]
        p = by_id[pid]
        assert pid in active_ids and p["available"], pid
        assert r["code"] in p["curriculumCodes"], pid
        free_excerpt = r["source"]["sourceType"] == FREE_EXCERPT_SOURCE
        if free_excerpt:
            validate_free_excerpt(r, p, active_by_id[pid])
        else:
            assert r["source"]["sourceType"] == "seller-product-preview-pdf", pid
        component = r.get("bundlePreviewComponent")
        assert component == p.get("bundlePreviewComponent"), pid
        owner = pid
        reference_images = None
        if component:
            assert p.get("isBundle") and component["bundleProductId"] == pid, pid
            owner = component["productId"]
            assert owner != pid and owner in active_ids and owner in by_manifest, pid
            original = by_manifest[owner]
            cp = by_id[owner]
            assert not cp.get("isBundle") and cp["available"] and not original.get("bundlePreviewComponent"), pid
            assert original["code"] == r["code"] and r["code"] in cp["curriculumCodes"], pid
            assert component["title"] == cp["title"] and component["listingUrl"] == p["tptUrl"], pid
            assert component["componentListingUrl"] == cp["tptUrl"], pid
            assert component["nativePreviewRoute"].startswith("/Preview/") and component["nativePreviewRoute"].endswith("-" + owner), pid
            assert "?" not in component["nativePreviewRoute"] and "#" not in component["nativePreviewRoute"], pid
            assert not r.get("topicPreviewUrl"), pid
            assert component["membershipSource"] == "native-tpt-public-main-preview-product" and component["sourceSha256"] == original["source"]["sha256"], pid
            assert r["source"] == original["source"], pid
            reference_images = {a["src"]: a for a in original["images"]}
            assert len(reference_images) == len(r["images"]), pid
        elif pid in NATIVE_BUNDLE_PREVIEW_PROOFS:
            validate_native_bundle_preview(r,p,active_by_id[pid])
        elif p.get("isBundle") and p.get("subject") == "maths-science":
            identities = json.loads((ROOT / "data/annual-workbook-identities.json").read_text())
            identity = identities[pid]
            source = r["source"]
            assert identity["memberIds"] == p["memberIds"] == source["memberIds"] == active_by_id[pid]["memberIds"], pid
            assert identity["previewSha256"] == source["sha256"] and identity["pageCount"] == source["resourcePageCount"], pid
            assert source["nativeProductId"] == pid and source["nativeListingTitle"] == p["title"], pid
            assert source["nativeListingEvidence"] == "byte-identical-native-download-and-approved-promotional-source", pid
            assert len(r["images"]) == 5 and len({a["sourcePage"] for a in r["images"]}) == 5 and not r.get("topicPreviewUrl"), pid
            for a in r["images"]:
                assert hashlib.sha256((ROOT/a["src"].lstrip("/")).read_bytes()).hexdigest() == a["sha256"], pid
        else:
            assert not p.get("isBundle"), pid
        assert re.fullmatch("[a-f0-9]{64}", r["source"]["sha256"]), pid
        assert p["previewSource"] == r["source"] and p["previewImages"] == r["images"], pid
        detail = r["detailUrl"]
        assert detail == (p.get("previewUrl") or p["url"]), pid
        assert detail.startswith("/products/") and detail.endswith("/"), pid
        f = ROOT / detail.lstrip("/") / "index.html"
        source = f.read_text()
        assert source.count("priority-product-details:start") == 1, pid
        parsed = LinksAndImages(source)
        assert p["tptUrl"] in parsed.links, pid
        assert f'href="https://skillrhub.com{detail}"' in source, pid
        if free_excerpt:
            assert "Selected excerpt from the original free worksheet" in source, pid
            page_label = "seven-page" if pid == FREE_SITE_EXCERPT_ID else "four-page"
            assert "Download the full free " + page_label + " pack on TpT" in source, pid
            assert "View the full preview and current price on TpT" not in source, pid
        else:
            assert 3 <= len(r["images"]) <= 5, pid
        assert len({a["src"] for a in r["images"]}) == len(r["images"]), pid
        if component:
            assert "Look inside one included resource" in source and "one included resource in this bundle" in source, pid
            assert set(reference_images) == {a["src"] for a in r["images"]}, pid
        for a in r["images"]:
            src = a["src"]
            assert src.startswith("/assets/product-previews/" + owner + "/"), pid
            if component:
                original_image = reference_images[src]
                assert all(a.get(k) == original_image.get(k) for k in ("src","sourcePage","width","height","sourcePanel","sourceCropRect")), src
                assert a["caption"].startswith("Included resource: ") and a["alt"].startswith("Included resource: "), src
                assert src not in asset_sources or asset_sources[src] == owner, src
            else:
                assert src not in asset_sources or asset_sources[src] == owner, src
            asset_sources[src] = owner
            assets.add(src)
            assert 1 <= a["sourcePage"] <= r["source"]["sourcePageCount"], src
            assert a["width"] > 0 and a["height"] > 0 and a["alt"].strip() and a["caption"].strip(), src
            assert (ROOT / src.lstrip("/")).is_file(), src
            image = [v for v in parsed.images if v.get("src") == src]
            assert len(image) == 1, src
            assert image[0].get("width") == str(a["width"]) and image[0].get("height") == str(a["height"]), src
        topic = r.get("topicPreviewUrl")
        if topic:
            assert topic not in topics, topic
            topics.add(topic)
            text = (ROOT / topic.lstrip("/") / "index.html").read_text()
            assert text.count("verified-product-preview:start") == 1, topic
            assert detail in LinksAndImages(text).links, topic
            assert any(a["src"] in text for a in r["images"]), topic
    print(json.dumps({"active_catalogue":len(active_ids), "active_with_preview_images":sum(bool(by_id[i].get("previewImages")) for i in active_ids if i in by_id), "manifest_products":len(manifest),"manifest_images":len(assets),"topic_preview_pages":len(topics)}))

if __name__ == "__main__":
    main()
