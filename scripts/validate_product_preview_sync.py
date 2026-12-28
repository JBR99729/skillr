#!/usr/bin/env python3
"""Validate verified product preview records without altering catalogue or topic pages.

The manifest contains only public preview provenance (filename, digest, page and
actual dimensions). It must not contain source download links, private paths, or
full buyer files. Run after a preview-bearing product sync.
"""
import json
import re
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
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
    active_ids = {p["productId"] for p in active["products"]}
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
