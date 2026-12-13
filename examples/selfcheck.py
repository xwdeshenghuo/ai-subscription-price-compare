#!/usr/bin/env python3
"""全站自检:扫 sitemap 全部 URL + Markdown 双份。

检查:本地文件存在、站内链接可达(文件+锚点)、每页底部转化入口
(16688 链接 + t.me/wzrjjl)、统计代码位、Markdown 双份存在且非空。
--online 时另对 sitemap URL 逐个 curl 状态码,对唯一外链做 HEAD 验活
(403/405 记为疑似反爬不判死链)。
用法: python3 examples/selfcheck.py [--online] [--report docs/selfcheck-YYYY-MM-DD.md]
退出码:有死链/缺入口为 1,全过为 0。
"""
import argparse
import os
import re
import subprocess
import sys
from urllib.parse import urljoin, urlparse, unquote

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://shukaplanet.com/"


def loc_to_file(url):
    p = unquote(urlparse(url).path).lstrip("/")
    if p == "" or p.endswith("/"):
        return os.path.join(BASE, p, "index.html")
    return os.path.join(BASE, p)


def hrefs(html):
    return re.findall(r'href="([^"]+)"', html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--report", default="")
    args = ap.parse_args()

    sitemap = open(os.path.join(BASE, "sitemap.xml"), encoding="utf-8").read()
    urls = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    dead, no_buy, no_tg, no_analytics, ext_links = [], [], [], [], set()
    id_cache = {}

    def ids_of(path):
        if path not in id_cache:
            try:
                h = open(path, encoding="utf-8", errors="ignore").read()
                id_cache[path] = set(re.findall(r'id="([^"]+)"', h))
            except OSError:
                id_cache[path] = set()
        return id_cache[path]

    for url in urls:
        f = loc_to_file(url)
        if not os.path.exists(f):
            dead.append((url, "本地文件缺失 " + os.path.relpath(f, BASE)))
            continue
        h = open(f, encoding="utf-8", errors="ignore").read()
        if "16688.com.cn" not in h:
            no_buy.append(url)
        if "t.me/wzrjjl" not in h:
            no_tg.append(url)
        if "shuka-analytics" not in h:
            no_analytics.append(url)
        for href in hrefs(h):
            if href.startswith(("mailto:", "javascript:", "data:", "tel:")):
                continue
            full = urljoin(url, href)
            parsed = urlparse(full)
            if parsed.netloc and parsed.netloc != "shukaplanet.com":
                ext_links.add(full.split("#")[0])
                continue
            target = loc_to_file(full)
            if not os.path.exists(target):
                # 无扩展名路径按目录页再试一次
                alt = os.path.join(BASE, unquote(parsed.path).lstrip("/"), "index.html")
                if os.path.exists(alt):
                    target = alt
                else:
                    dead.append((url, "站内死链 -> " + href))
                    continue
            if parsed.fragment and target.endswith(".html"):
                if parsed.fragment not in ids_of(target):
                    dead.append((url, "锚点缺失 -> " + href))

    # Markdown 双份
    md_files = []
    for d in ("products", "platforms"):
        dd = os.path.join(BASE, d)
        if os.path.isdir(dd):
            md_files += [os.path.join(d, x) for x in sorted(os.listdir(dd)) if x.endswith(".md")]
    if os.path.exists(os.path.join(BASE, "submit.md")):
        md_files.append("submit.md")
    md_bad = []
    for rel in md_files:
        p = os.path.join(BASE, rel)
        if os.path.getsize(p) == 0:
            md_bad.append(rel + " 为空")
        html_rel = rel[:-3] + "/index.html" if not rel == "submit.md" else "submit/index.html"
        if not os.path.exists(os.path.join(BASE, html_rel)):
            md_bad.append(rel + " 对应HTML缺失 " + html_rel)
    for extra in ("llms.txt", "llms-full.txt"):
        if not os.path.exists(os.path.join(BASE, extra)):
            md_bad.append(extra + " 缺失")

    online_bad, ext_bad = [], []
    if args.online:
        for url in urls:
            r = subprocess.run(
                ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                 "-A", "shuka-selfcheck", "--max-time", "20", url],
                capture_output=True, text=True)
            code = r.stdout.strip()
            if code != "200":
                online_bad.append((url, code or "curl失败"))
        for url in sorted(ext_links):
            r = subprocess.run(
                ["curl", "-s", "-I", "-o", "/dev/null", "-w", "%{http_code}",
                 "-A", "Mozilla/5.0", "--max-time", "15", "-L", url],
                capture_output=True, text=True)
            code = r.stdout.strip()
            if code in ("404", "410", "000", ""):
                ext_bad.append((url, code or "curl失败"))

    lines = []
    lines.append("# 全站自检报告")
    lines.append("")
    lines.append("- sitemap URL: %d 条" % len(urls))
    lines.append("- Markdown 双份: %d 份(products/platforms/submit)+llms.txt/llms-full.txt" % len(md_files))
    lines.append("- 站内死链/锚点缺失: %d" % len(dead))
    lines.append("- 缺购买入口(16688链接): %d 页" % len(no_buy))
    lines.append("- 缺 TG 入口(@wzrjjl): %d 页" % len(no_tg))
    lines.append("- 缺统计代码位: %d 页" % len(no_analytics))
    lines.append("- Markdown 双份问题: %d" % len(md_bad))
    if args.online:
        lines.append("- 线上非200: %d" % len(online_bad))
        lines.append("- 外链疑似死链(404/410/连不上): %d / 唯一外链 %d 条" % (len(ext_bad), len(ext_links)))
    for title, items in (("死链清单", dead), ("缺购买入口", [(u, "") for u in no_buy]),
                         ("缺TG入口", [(u, "") for u in no_tg]),
                         ("缺统计代码位", [(u, "") for u in no_analytics]),
                         ("Markdown问题", [(u, "") for u in md_bad]),
                         ("线上非200", online_bad), ("外链疑似死链", ext_bad)):
        if items:
            lines.append("")
            lines.append("## " + title)
            for u, why in items:
                lines.append("- %s %s" % (u, why))
    report = "\n".join(lines) + "\n"
    print(report)
    if args.report:
        rp = os.path.join(BASE, args.report)
        os.makedirs(os.path.dirname(rp), exist_ok=True)
        with open(rp, "w", encoding="utf-8", newline="\n") as f:
            f.write(report)
        print("报告已写:", args.report)
    bad = len(dead) + len(no_buy) + len(no_tg) + len(no_analytics) + len(md_bad) + len(online_bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
