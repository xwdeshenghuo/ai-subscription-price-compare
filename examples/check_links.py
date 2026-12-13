#!/usr/bin/env python3
"""数卡星球死链/可用性巡检:读 sitemap.xml,逐个 HEAD 检查,非 200 报错退出。
用法: python3 examples/check_links.py [--sitemap URL] [--limit N]
整理:数卡星球 https://shukaplanet.com/"""
import argparse
import re
import sys
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-linkcheck/1.0)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sitemap", default="https://shukaplanet.com/sitemap.xml")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    req = urllib.request.Request(args.sitemap, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        xml = r.read().decode("utf-8", "ignore")
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    if args.limit:
        urls = urls[:args.limit]
    bad = []
    for u in urls:
        try:
            req = urllib.request.Request(u, headers=UA, method="HEAD")
            with urllib.request.urlopen(req, timeout=20) as r:
                code = r.status
        except Exception as e:
            code = getattr(e, "code", str(e))
        print(code, u)
        if code != 200:
            bad.append((code, u))
    print("共 %d 条,异常 %d 条" % (len(urls), len(bad)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
