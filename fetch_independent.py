#!/usr/bin/env python3
"""独立站商家直爬:公开页面抓 ChatGPT Plus 月付报价,生成数据与页面。

聚合站(PriceAI/CardNav)不收独立自建卡网,这批数据是本站独有样本。
只抓公开首页/商店页,限速 1 秒/站,403/失败如实记录不绕。
提取规则:Plus 关键词后 60 字内出现 ¥ 价格,80-220 元区间,
排除成品号/Codex额度/Go 语境;每条保留原文片段供核验。
"""
import json
import pathlib
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = pathlib.Path(__file__).parent
SITES = [
    ("瑶瑶ai训练师", "https://kw.yaoyao.chat/"),
    ("奶糖小店", "https://getai.trade/"),
    ("苏哲AI", "https://suzhe.ai/store"),
    ("GETGPT Pro", "https://getgpt.pro/"),
    ("Ai66", "https://ai66.org/"),
    ("AIchongzhi", "https://aichongzhi.org/"),
    ("Pay2GPT", "https://pay2gpt.com/"),
    ("GetVIP", "https://getvip.pro/"),
    ("考拉Plus", "https://pluskoala.com/"),
    ("星桥订阅", "https://xingqiaosub.com/"),
    ("PayForGPT", "https://payforgpt.com/"),
    ("AIXiamo", "https://aixiamo.com/"),
    ("秒冲ai", "https://miaochong.org/"),
    ("AITopUp", "https://aitopup.io/"),
    ("合租俱乐部", "https://hezuclubs.com/"),
    ("AccountShare", "https://accountshare.ai/"),
]
EXCLUDE = ("成品号", "Codex", "额度", "Go ", "Go¥", "Go ¥")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ShukaPlanetPriceCheck/1.0; +https://shukaplanet.com/)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def extract(html):
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    hits, seen = [], set()
    for m in re.finditer(r"(ChatGPT Plus|Plus)[^¥￥]{0,60}?[¥￥]\s?(\d{2,4}(?:\.\d+)?)", text):
        price = float(m.group(2))
        ctx = text[max(0, m.start() - 40):m.end() + 40]
        if not 80 <= price <= 220 or any(x in ctx for x in EXCLUDE):
            continue
        if price in seen:
            continue
        seen.add(price)
        hits.append({"price_cny": price, "context": ctx.strip()})
    return hits[:4]


def main():
    now = datetime.now(timezone(timedelta(hours=8)))
    merchants = []
    for name, url in SITES:
        try:
            status, html = fetch(url)
            merchants.append({"name": name, "url": url, "status": status,
                              "plus_offers": extract(html)})
        except Exception as e:  # 如实记录,不绕过
            merchants.append({"name": name, "url": url, "error": str(e)[:80],
                              "plus_offers": []})
        time.sleep(1)
    data = {"generated_at": now.strftime("%Y-%m-%d %H:%M"), "timezone": "Asia/Shanghai",
            "product": "ChatGPT Plus 月付(独立站商家公开报价)",
            "method": "公开页面直爬,原文片段保留供核验;价格以下单页为准",
            "merchants": merchants}
    (BASE / "data/independent-merchants.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (BASE / "api/independent-merchants.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = []
    for m in merchants:
        for o in m["plus_offers"]:
            rows.append((o["price_cny"], m["name"], m["url"], o["context"]))
    rows.sort()
    trs = "".join(
        f'<tr><td>¥{p:g}</td><td><a href="{u}" rel="nofollow noopener" target="_blank">{n}</a></td>'
        f'<td><small>{c}</small></td></tr>' for p, n, u, c in rows)
    failed = [m["name"] for m in merchants if not m["plus_offers"]]
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>独立站商家 ChatGPT Plus 报价直爬表（{len(rows)}条）- 数卡星球</title>
<meta name="description" content="数卡星球直爬{len(merchants)}家独立站商家公开页面，整理ChatGPT Plus月付报价与原文片段，聚合比价站不收录的独立站样本，{data['generated_at']}采集。">
<link rel="canonical" href="https://shukaplanet.com/merchants/independent/">
<link rel="stylesheet" href="/assets/market-v5.css"></head><body><main class="wrap">
<h1>独立站商家 ChatGPT Plus 报价（直爬公开页）</h1>
<p>聚合比价站不收录独立自建卡网，这批报价由数卡星球直接爬取商家公开页面整理，
采集时间 {data['generated_at']}（北京时间）。每条保留原文片段供核验，价格、质保与库存以下单页为准；
本站自营 Plus ¥118/月不在此表内，见<a href="/products/chatgpt-plus/">Plus 商品页</a>。</p>
<table><thead><tr><th>月付价</th><th>商家</th><th>页面原文片段</th></tr></thead>
<tbody>{trs}</tbody></table>
<p>本轮未抓到 Plus 月付报价的商家：{'、'.join(failed) if failed else '无'}（页面未公开标价或提取规则未命中，如实记录）。
机器可读数据：<a href="/api/independent-merchants.json">/api/independent-merchants.json</a>。
<a href="/merchants/">商家报价档案</a> · <a href="/">数卡星球首页</a></p>
</main></body></html>"""
    out = BASE / "merchants/independent"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"商家 {len(merchants)} 家,Plus 报价 {len(rows)} 条,未抓到 {len(failed)} 家")


if __name__ == "__main__":
    main()
