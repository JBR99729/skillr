"""Check one shared resource banner loader reaches sitemap HTML pages."""
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, unquote
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent.parent
hooks = (
    "pwa-register.js", "pwa-register-loader.js", "assets/site-analytics.js",
    "assets/learning-navigation.js", "share-button.js", "assets/skillr-resource-banner.js",
)
paths = set()
for sitemap in root.glob("sitemap*.xml"):
    for location in ET.parse(sitemap).getroot().findall(".//{*}loc"):
        path = unquote(urlparse(location.text).path).lstrip("/")
        path = path + "index.html" if not path or path.endswith("/") else path
        if path.endswith(".html") and (root / path).is_file():
            paths.add(path)
missing = []
for path in sorted(paths):
    html = (root / path).read_text(encoding="utf-8")
    if not any(re.search(r'<script[^>]+src=["\'][^"\']*' + re.escape(hook), html) for hook in hooks):
        missing.append(path)
for hook in ("pwa-register.js", "assets/site-analytics.js", "assets/learning-navigation.js", "share-button.js"):
    if "skillr-resource-banner-loader" not in (root / hook).read_text(encoding="utf-8"):
        missing.append(hook + " (shared loader missing)")
print(f"{len(paths)} sitemap HTML routes inspected; {len(missing)} missing hooks")
for path in missing:
    print(path)
sys.exit(bool(missing) or not paths)
