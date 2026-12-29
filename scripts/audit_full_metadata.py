#!/usr/bin/env python3
"""Read-only sitemap metadata audit; optional production GET header verification."""
import argparse
import csv
import re
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from audit_seo import authoritative_urls, local_html

class Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.canonicals = []
        self.titles = []
        self.in_title = False
        self.done = False
    def handle_starttag(self, tag, attrs):
        if self.done: return
        a = dict(attrs)
        if tag == "body": self.done = True
        if tag == "title": self.titles.append(""); self.in_title = True
        if tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            self.meta.setdefault(k, []).append(a.get("content") or "")
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href") or "")
    def handle_endtag(self, tag):
        if tag == "head": self.done = True
        if tag == "title": self.in_title = False
    def handle_data(self, data):
        if self.in_title and not self.done: self.titles[-1] += data

def inspect(url, source, headers="", status="", final=""):
    h = Head(); h.feed(source)
    title = " ".join(" ".join(h.titles).split())
    descs = h.meta.get("description", [])
    desc = " ".join(" ".join(descs).split())
    robots = ", ".join(v for k, vals in h.meta.items() if k in ("robots","googlebot","bingbot") for v in vals)
    errors, warnings = [], []
    if len(h.titles) != 1 or not title: errors.append("title_count_or_empty")
    if len(descs) != 1 or not desc: errors.append("description_count_or_empty")
    if h.canonicals != [url]: errors.append("canonical_mismatch_or_count")
    if re.search(r"\b(noindex|none)\b", robots+" "+headers, re.I): errors.append("noindex")
    if status and status != 200: errors.append("http_status")
    if final and final != url: errors.append("redirect")
    if len(title) > 70: warnings.append("long_title")
    if len(desc) > 180: warnings.append("long_description")
    codes = re.findall(r"\bAC9[A-Z0-9]+\b", desc.upper())
    if len(codes) != len(set(codes)): warnings.append("repeated_code")
    for key in ("og:title","og:description","og:url","og:image","twitter:card","twitter:title","twitter:description"):
        if not any(h.meta.get(key, [])): warnings.append("missing_"+key)
    return dict(url=url,title=title,description=desc,canonical=" | ".join(h.canonicals),robots=robots,x_robots_tag=headers,status=status,final_url=final,errors=errors,warnings=warnings)

def check(url, live):
    try:
        if live:
            req = Request(url, headers={"User-Agent":"SkillrHub-SEO-Audit/1.0"})
            with urlopen(req, timeout=20) as response:
                return inspect(url,response.read().decode("utf-8",errors="replace"),", ".join(response.headers.get_all("X-Robots-Tag",[])),response.status,response.geturl())
        p = local_html(url)
        if p is None: raise ValueError("missing local HTML")
        return inspect(url,p.read_text(encoding="utf-8"))
    except Exception as exc:
        return dict(url=url,title="",description="",canonical="",robots="",x_robots_tag="",status="",final_url="",errors=["fetch_or_parse_failed"],warnings=[],detail=str(exc))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--live",action="store_true")
    p.add_argument("--output",default="seo-metadata-audit.csv")
    p.add_argument("--strict",action="store_true")
    p.add_argument("--inventory-root", type=Path, help="For a live check, use the deployed/base sitemap inventory instead of unpublished candidate routes.")
    args=p.parse_args()
    if args.inventory_root is not None and not args.live:
        p.error("--inventory-root is supported only with --live")
    inventory = (authoritative_urls(args.inventory_root, require_children=True)
                 if args.inventory_root is not None else authoritative_urls())
    if args.inventory_root is not None:
        print(f"Strict live audit inventory: {args.inventory_root}")
    urls=sorted(set(inventory))
    if not urls: raise SystemExit("Empty sitemap inventory")
    with ThreadPoolExecutor(max_workers=4 if args.live else 8) as pool:
        rows=list(pool.map(lambda u:check(u,args.live),urls))
    for key in ("title","description"):
        counts=Counter(r[key].casefold() for r in rows if r[key])
        for row in rows:
            if row[key] and counts[row[key].casefold()]>1: row["warnings"].append("duplicate_"+key)
    fields=list(rows[0].keys())
    if "detail" not in fields: fields.append("detail")
    with open(args.output,"w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row,"errors":";".join(row["errors"]),"warnings":";".join(row["warnings"])})
    summary=dict(mode="production" if args.live else "repository",inventory=len(inventory),unique=len(urls),duplicate_urls=len(inventory)-len(urls),checked=len(rows),errors=dict(Counter(x for r in rows for x in r["errors"])),warnings=dict(Counter(x for r in rows for x in r["warnings"])))
    print(json.dumps(summary,indent=2))
    Path(args.output+".json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    if args.strict and (summary["errors"] or summary["duplicate_urls"]): raise SystemExit(1)

if __name__=="__main__": main()
