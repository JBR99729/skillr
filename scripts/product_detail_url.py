"""Generate a stable, readable first-party URL for a newly catalogued product.

Existing product URLs must be retained by the caller.
"""
import re
import unicodedata


def _slug(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def new_product_detail_url(title, product_id, verified_codes=()):
    product_id = str(product_id)
    if not re.fullmatch(r"[0-9]+", product_id):
        raise ValueError("Use the exact numeric TpT product ID")
    # Title lead is the seller's actual grade / topic / format.
    topic = _slug(title.split("|", 1)[0])
    codes = {_slug(code) for code in verified_codes if _slug(code)}
    # Avoid implying a multi-standard bundle covers only a selected standard.
    code = next(iter(codes)) if len(codes) == 1 else ""
    if code and (topic == code or topic.endswith("-" + code)):
        topic = topic[:-(len(code)+1)].strip("-") if topic != code else ""
    # Retain the verified curriculum code and unique ID even for long titles.
    topic = topic[:72].rstrip("-")
    if len(topic) == 72 and "-" in topic:
        topic = topic.rsplit("-", 1)[0]
    return "/products/" + "-".join(x for x in (topic or "resource", code, product_id) if x) + "/"
