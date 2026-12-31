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


def validate_free_excerpt(r, p, native_row):
    pid = r["productId"]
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
