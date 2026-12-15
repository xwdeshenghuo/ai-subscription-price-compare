#!/usr/bin/env python3
"""Offline V5 URL checks. Test-only dependency: beautifulsoup4.

python examples/v5_audit_seo.py --out ../audit --baseline ../before/sitemap.xml
Optional --online is a saved list of GET results keyed by "request".
Reports are intentionally not written to the public website.
"""
import argparse
import collections
from functools import partial
import html
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import threading
from urllib.parse import unquote, urlsplit, urljoin
from urllib.robotparser import RobotFileParser
from urllib.request import build_opener, ProxyHandler
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

ORIGIN = "https://shukaplanet.com/"
OLD = "https://xwdeshenghuo.github.io/ai-subscription-price-compare/"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def urls(file):
    return [e.text.strip() for e in ET.parse(file).iterfind(".//{*}loc")]


def read(path):
    return path.read_text(encoding="utf-8-sig")


def compact(text):
    return re.sub(r"\s+", "", text).lower()


def nodes(obj):
    if isinstance(obj, list):
        for item in obj:
            yield from nodes(item)
    elif isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from nodes(v)


def local(root, path):
    file = (root / unquote(path).lstrip("/")).resolve()
    if not file.is_relative_to(root):
        return None
    return file / "index.html" if file.is_dir() else file


def parse_site(root, targets, sitemap, online):
    parser = RobotFileParser()
    robots = read(root / "robots.txt")
    parser.parse(robots.splitlines())
    has_map = bool(re.search(r"(?im)^sitemap:\s*https://shukaplanet\.com/sitemap\.xml\s*$", robots))
    cfg = json.loads(read(root / "analytics.json"))
    cid = cfg.get("umami_website_id")
    links = collections.defaultdict(set)
    pages = {}
    ids = {}
    duplicates = {t: collections.defaultdict(list) for t in ("正文", "Title", "摘要")}
    ext = set()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = "http://127.0.0.1:%d" % server.server_port
    opener = build_opener(ProxyHandler({}))
    try:
        for url in targets:
            if not url.startswith(ORIGIN):
                raise ValueError("Unexpected origin in sitemap: " + url)
            path = urlsplit(url).path
            info = online.get(url, {})
            rec = pages[path] = {
                "路径": path, "修复": [], "复核": [], "站点地图": sitemap.count(url),
                "线上原站": info.get("status", "未测"), "本地": 0, "状态": "", "内链数": 0,
                "入链页": 0, "面包屑": "—", "商品": "—", "JSON-LD": "—",
                "Title": "", "摘要": "", "H1": "", "Canonical": "", "OG": "",
                "可抓取": "", "Umami": 0, "旧域引用": 0, "出错链接": [], "外链": 0,
            }
            fail, review = rec["修复"], rec["复核"]
            if sitemap.count(url) != 1:
                fail.append("站点地图未收录或重复")
            if not has_map:
                fail.append("robots.txt 未声明 sitemap")
            if info and (info.get("status") != 200 or info.get("canonical") != url):
                review.append("线上响应或规范网址待核")
            if re.search("noindex|none", " ".join([info.get("robots") or "", *(info.get("mrobots") or [])]), re.I):
                review.append("线上禁止索引")
            try:
                with opener.open(base + path, timeout=8) as r:
                    rec["本地"] = r.status
                    text = r.read().decode("utf-8")
            except OSError as e:
                rec["本地"] = getattr(e, "code", 0)
                fail.append("本地 HTTP 失败")
                continue
            soup = BeautifulSoup(text, "html.parser")
            ids[path] = {e["id"] for e in soup.select("[id]")}
            links[path] = set()
            content = soup.select_one("main") or soup.body or soup
            # SVG chart tooltips have their own <title> elements.
            title = soup.select("head > title")
            h1 = soup.find_all("h1")
            desc = soup.select('meta[name="description"]')
            cans = soup.select('link[rel~="canonical"]')
            rec["Title"] = title[0].get_text(strip=True) if title else ""
            rec["摘要"] = desc[0].get("content", "").strip() if desc else ""
            rec["H1"] = h1[0].get_text(strip=True) if h1 else ""
            rec["Canonical"] = cans[0].get("href") if cans else ""
            for k, seq in (("Title", title), ("摘要", desc), ("H1", h1), ("Canonical", cans)):
                if not rec[k] or len(seq) != 1:
                    fail.append(k+" 数量或内容不符")
            if rec["Canonical"] != url:
                fail.append("规范网址不匹配")
            if len(rec["摘要"]) > 200:
                review.append("摘要超 200 字")
            if len(rec["Title"]) > 85:
                review.append("标题超 85 字")
            for k in ("Title", "摘要"):
                if rec[k]:
                    duplicates[k][compact(rec[k])].append(path)
            # Keep block boundaries. A price followed by a date must not become e.g. 372026.
            visible = content.get_text(" ", strip=True).lower()
            duplicates["正文"][compact(visible)].append(path)
            robots_meta = " ".join(e.get("content","") for e in soup.select('meta[name="robots"],meta[name="googlebot"],meta[name="bingbot"]'))
            allowed = all(parser.can_fetch(bot, url) for bot in ("Googlebot", "Bingbot"))
            rec["可抓取"] = "允许" if allowed and not re.search("noindex|none", robots_meta, re.I) else "禁止"
            if rec["可抓取"] == "禁止":
                fail.append("禁止抓取或索引")
            og = {e["property"]: e.get("content", "").strip() for e in soup.select('meta[property^="og:"]')}
            fields = ("og:title", "og:type", "og:url", "og:description", "og:image")
            rec["OG"] = sum(bool(og.get(k)) for k in fields)
            if any(not og.get(k) for k in fields):
                fail.append("缺 " + "、".join(k for k in fields if not og.get(k)))
            if og.get("og:url") != url:
                fail.append("OG 网址不匹配")
            rec["Umami"] = len([e for e in soup.select("script[data-website-id]") if e.get("data-website-id")==cid and e.get("src")])
            if cid and rec["Umami"] != 1:
                fail.append("Umami 引用数不符")
            rec["旧域引用"] = text.count(OLD)
            if rec["旧域引用"]:
                review.append("含旧域链接")
            linked = set()
            for el in soup.select("a[href],img[src],script[src],link[rel~=stylesheet],link[rel~=icon],link[rel~=preload]"):
                href = el.get("href") or el.get("src")
                if not href or href == "#":
                    if el.name=="a":
                        review.append("空链接")
                    continue
                full = urljoin(url, href)
                dest = urlsplit(full)
                if dest.scheme not in ("http","https"):
                    continue
                if dest.hostname != "shukaplanet.com":
                    if el.name == "a":
                        ext.add(full.split("#")[0])
                        linked.add(full)
                    continue
                links[path].add((dest.path or "/", unquote(dest.fragment)))
            rec["外链"] = len(linked)
            for k in ("og:image",):
                media = og.get(k)
                if media and media.startswith(ORIGIN):
                    links[path].add((urlsplit(media).path, ""))
            graph = []
            for tag in soup.select('script[type="application/ld+json"]'):
                try:
                    graph.extend(nodes(json.loads(tag.get_text())))
                except ValueError:
                    fail.append("JSON-LD 无法解析")
            kinds = collections.Counter(e.get("@type") for e in graph if isinstance(e.get("@type"),str))
            rec["JSON-LD"] = ", ".join(k for k in kinds if k in ("Product","Offer","Article","BlogPosting","FAQPage","BreadcrumbList","WebSite","AggregateOffer")) or "—"
            if path!="/":
                nav = any("breadcrumb" in str(el.get("class","")).lower() or "面包屑" in el.get("aria-label","") or "breadcrumb" in el.get("aria-label","").lower() for el in soup.select("nav,ol,ul,div"))
                rec["面包屑"] = ("导航" if nav else "缺导航") + (" + 标记" if kinds["BreadcrumbList"] else " + 缺标记")
                if not nav:
                    fail.append("缺面包屑")
                elif not kinds["BreadcrumbList"]:
                    review.append("无面包屑标记")
            if kinds["AggregateRating"] or kinds["Review"]:
                review.append("需核实评价凭据")
            if re.fullmatch(r"/products/[^/]+/", path) and not kinds["Product"]:
                review.append("无商品标记，核实是否为中立信息页")
            if kinds["Product"]:
                rec["商品"] = f"{kinds['Product']} 商品，{kinds['Offer']} 报价，{kinds['AggregateOffer']} 区间"
                if not kinds["Offer"] and not kinds["AggregateOffer"]:
                    review.append("无报价，商品富结果资格待核")
                for obj in graph:
                    if obj.get("@type") == "Product" and not obj.get("image"):
                        review.append("商品未配图")
                    if obj.get("@type") not in ("Offer","AggregateOffer"):
                        continue
                    if not obj.get("priceCurrency"):
                        fail.append("商品货币缺失")
                    for field in ("price","lowPrice","highPrice"):
                        if field not in obj:
                            continue
                        try:
                            val = format(float(obj[field]), ".6f").rstrip("0").rstrip(".")
                        except (TypeError,ValueError):
                            fail.append("非数值标价")
                            continue
                        if not re.search(r"(?<![.\d])"+re.escape(val)+r"(?:\.0+)?(?![.\d])",visible.replace(",","")):
                            fail.append("价格不在正文 " + field + " " + val)
                    if obj.get("availability") and not re.search("库存|有货|售罄|缺货|stock", visible):
                        review.append("结构化库存未在正文说明")
        for field, index in duplicates.items():
            for matches in index.values():
                if len(matches)>1:
                    for path in matches:
                        pages[path]["修复"].append(field+" 完全重复")
        incoming = collections.defaultdict(set)
        for path, refs in links.items():
            rec = pages[path]
            rec["内链数"]=len(refs)
            for route, anchor in sorted(refs):
                target = local(root, route)
                normalized = route.removesuffix("index.html")
                if target and target.name=="index.html" and not normalized.endswith("/"):
                    normalized += "/"
                if not target or not target.is_file():
                    rec["出错链接"].append(route)
                elif anchor and normalized in ids and anchor not in ids[normalized]:
                    rec["出错链接"].append(route+"#"+anchor)
                elif normalized!=path and normalized in pages:
                    incoming[normalized].add(path)
            if rec["出错链接"]:
                rec["修复"].append("死链或缺少锚点")
        for path, rec in pages.items():
            rec["入链页"]=len(incoming[path])
            if path!="/" and not incoming[path]:
                rec["修复"].append("孤立页")
            for fld in ("修复","复核"):
                rec[fld]=sorted(set(rec[fld]))
            rec["状态"]="待修复" if rec["修复"] else "人工确认" if rec["复核"] else "通过"
    finally:
        server.shutdown()
        server.server_close()
    return list(pages.values()),sorted(ext)


def html_table(rows,label):
    fields = ["状态","路径","修复","复核","本地","线上原站","站点地图","可抓取","内链数","入链页","出错链接","旧域引用","外链","面包屑","OG","商品","JSON-LD","Umami","Canonical","H1","Title","摘要"]
    esc = lambda s:html.escape(str(s))
    doc = ['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>数卡星球 · SEO 逐页审计</title>
<style>
body{font:14px/1.55 system-ui,sans-serif;color:#1a2a41;margin:3%}
h1{font-size:23px}input,select{font:inherit;padding:.45rem;border:1px solid #bbcddd;border-radius:5px}
p{max-width:75em;color:#50627a}
section{overflow:auto;max-height:73vh;border:1px solid #dbdfe7}
table{border-spacing:0;text-align:left}td,th{white-space:nowrap;padding:.55em .8em;border-bottom:1px solid #e7ebf1}
th{position:sticky;top:0;color:#fff;background:#143b70;z-index:2}
td:nth-child(2),th:nth-child(2){position:sticky;left:0;box-shadow:3px 0 3px #20344e0b}
td:nth-child(2){background:#f4f8ff;max-width:36vw;white-space:normal;overflow-wrap:anywhere}
td:nth-child(3),td:nth-child(4),td:nth-child(n+19){white-space:normal;min-width:22em;overflow-wrap:anywhere}
th:nth-child(2){z-index:3}tr:hover td{background:#eff5ff}
[data-status="通过"] td:first-child{color:#127053}[data-status="待修复"] td:first-child{color:#b22525}
[data-status="人工确认"] td:first-child{color:#976305}strong{color:#174c9a}
</style>''']
    counts = collections.Counter(r['状态'] for r in rows)
    doc.append(f"<h1>数卡星球 · {esc(label)} SEO 逐页审计</h1><p>{len(rows)} 个网址　通过 {counts['通过']}　待修复 {counts['待修复']}　人工确认 {counts['人工确认']}</p>")
    doc.append('''<p>本地一列为静态预览的 HTTP 返回码。线上原站一列为发布前单独采集的结果。OG 满项 5 个，依次检查标题、类型、网址、摘要和图片。可抓取依据 robots.txt 与页面 meta，不能代替搜索引擎的实际索引记录。商品价格检查匹配正文数字，单独核对数据来源和授权。</p>
<p><input id="q" type="search" aria-label="搜索" placeholder="搜索网址、标题或问题"> <select id="status" aria-label="状态"><option value="">所有状态</option><option>通过</option><option>待修复</option><option>人工确认</option></select>　<strong id="total"></strong></p>
<section><table><thead><tr>''')
    doc.extend("<th>"+esc(k)+"</th>" for k in fields)
    doc.append("</tr></thead><tbody>")
    for row in rows:
        doc.append('<tr data-status="'+esc(row["状态"])+'">')
        for k in fields:
            v = row[k]
            if isinstance(v,list):
                v = " · ".join(v) or "—"
            doc.append("<td>"+esc(v)+"</td>")
        doc.append("</tr>")
    doc.append('''</tbody></table></section>
<script>
const q=document.querySelector('#q'),s=document.querySelector('#status');
function filter(){let n=0;
for (const row of document.querySelectorAll("tbody tr")) {
 row.hidden=!!((s.value && row.dataset.status!=s.value)||!row.textContent.toLowerCase().includes(q.value.toLowerCase()))
 if (!row.hidden) n++
}
document.querySelector('#total').textContent='显示 '+n+' 条'
}
q.oninput=filter;s.onchange=filter;filter()
</script></html>''')
    return "".join(doc)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--baseline",type=Path)
    p.add_argument("--online",type=Path)
    p.add_argument("--label",default="预览")
    args = p.parse_args()
    root = args.root.resolve()
    if args.out.resolve().is_relative_to(root):
        p.error("请将审计报告输出到公开站点之外。")
    args.out.mkdir(parents=True,exist_ok=True)
    sitemap = urls(root / "sitemap.xml")
    before = urls(args.baseline) if args.baseline else sitemap
    online = {row["request"]:row for row in json.loads(read(args.online))} if args.online else {}
    targets = list(dict.fromkeys(before+sitemap))
    rows,ext = parse_site(root,targets,sitemap,online)
    result = {
        "原有网址":len(before),"当前地图":len(sitemap),"新增":sorted(set(sitemap)-set(before)),
        "移除":sorted(set(before)-set(sitemap)),
        "结果":dict(collections.Counter(r["状态"] for r in rows)),
        "待修复":dict(collections.Counter(m for row in rows for m in row["修复"])),
        "人工确认":dict(collections.Counter(m for row in rows for m in row["复核"])),
        "外链":ext,"页面":rows,
    }
    stem = args.out / ("SEO-"+args.label)
    stem.with_suffix(".json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    stem.with_suffix(".html").write_text(html_table(rows,args.label),encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("外链","页面")},ensure_ascii=False))
    return int(bool(result["待修复"]))


if __name__=="__main__":
    raise SystemExit(main())

