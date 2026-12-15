#!/usr/bin/env python3
"""Read-only URL sampling for V5. Never order, submit a URL, or send analytics.

The network check is explicit. First inspect the URL list printed without
--online, then use --online --hosts hosts.txt (approved HTTPS hosts, one per
line). Sources are HTML links from the given sitemap and optional --extra URLs.
--reuse accepts a previous JSON list with request/status/url; --retry accepts
a URL to fallback result mapping. Use --out outside the public site.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import time
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit, urljoin
from xml.etree import ElementTree as ET


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = (dict(attrs).get("href") or "").strip().split("#")[0]
        u = urlsplit(href)
        if u.scheme in {"http","https"} and u.hostname and u.hostname != "shukaplanet.com":
            self.out.add(href)


def load_json(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def allowed(url, hosts):
    try:
        u = urlsplit(url)
        return u.scheme == "https" and u.hostname in hosts and u.port in (443,None) and u.username is None
    except ValueError:
        return False


class ApprovedRedirect(HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(urljoin(req.full_url,newurl),self.hosts):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def probe(url, hosts, method):
    rec = dict(request=url, method=method, time=datetime.now().astimezone().isoformat(timespec="seconds"))
    if not allowed(url,hosts):
        return {**rec, "status":0, "error":"未在允许列表"}
    request = Request(url,method=method,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"})
    try:
        with build_opener(ApprovedRedirect(hosts)).open(request,timeout=10) as resp:
            rec.update(status=resp.status, url=resp.url)
    except HTTPError as e:
        rec.update(status=e.code,url=e.url)
        if 300 <= e.code < 400 and e.headers.get("Location"):
            rec["target_host"] = urlsplit(urljoin(url,e.headers["Location"])).hostname
        e.close()
    except (OSError,ValueError) as e:
        rec.update(status=0,error=str(e)[:120])
    finally:
        time.sleep(.35)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument("--out",type=Path)
    ap.add_argument("--hosts",type=Path)
    ap.add_argument("--extra",type=Path)
    ap.add_argument("--reuse",type=Path)
    ap.add_argument("--retry",type=Path)
    ap.add_argument("--online",action="store_true")
    args=ap.parse_args()
    root=args.root.resolve()
    links=Links()
    for node in ET.parse(root / "sitemap.xml").iterfind(".//{*}loc"):
        rel=urlsplit(node.text).path.lstrip("/")
        target=(root / rel / "index.html").resolve()
        if not target.is_relative_to(root):
            ap.error("Unexpected path in sitemap")
        links.feed(target.read_text(encoding="utf-8-sig"))
        links.close()
    if args.extra:
        links.out.update(line.strip() for line in args.extra.read_text(encoding="utf-8-sig").splitlines() if line.strip())
    if not args.online:
        print(*sorted(links.out),sep="\n")
        return
    if not args.hosts or not args.out or args.out.resolve().is_relative_to(root):
        ap.error("请指定 --hosts 允许列表及 --out 站外路径")
    hosts=set(args.hosts.read_text(encoding="utf-8-sig").splitlines())
    cached={e["request"]:e for e in load_json(args.reuse)} if args.reuse else {}
    retry=load_json(args.retry) if args.retry else {}

    def test(url):
        if url in cached:
            rec=dict(cached[url],reused=True)
        else:
            rec=probe(url,hosts,"HEAD")
        if url in retry:
            rec={**rec,"first_status":rec.get("status"),"method":"GET",**retry[url]}
        elif rec["status"]>=400 or not rec["status"]:
            rec={**probe(url,hosts,"GET"),"first_status":rec["status"]}
        # A successful response can still lead to a different provider.
        dest = urlsplit(rec.get("url") or url)
        if dest.hostname != urlsplit(url).hostname:
            rec["review_redirect_to"] = dest.hostname
        if dest.query and rec.get("url") != url:
            rec["url"] = dest._replace(query="",fragment="").geturl()
        return rec

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(test,sorted(links.out)))
    print(Counter(row["status"] for row in rows))
    print("Reused:",sum(bool(r.get("reused")) for r in rows))
    print("Review redirected hosts:",[r["review_redirect_to"] for r in rows if "review_redirect_to" in r])
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding="utf-8")
    return int(any(r["status"] in [404,410] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
