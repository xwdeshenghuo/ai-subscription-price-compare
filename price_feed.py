#!/usr/bin/env python3
"""价格变更 RSS feed + 订阅入口页（C线A+，2026-12-30）。

借 gg.deals/ITAD 的降价提醒机制：只在真实异动时出条目。
数据源（全部为站内已公开的抓价产物，不新增抓取）：
- api/history.json：ChatGPT Plus 直充带质保中位价日历史
- api/category-history.json：Claude/Gemini/Grok/Cursor 直充中位价日历史
条目口径：相邻两个实际采集日的中位价发生变化才生成一条，
含上一采集日价格、涨跌额/幅、样本数与区间。缺失日期不插值，
样本中位价波动含样本构成变化，不等于某一家商家改价，文案如实标注。
无邮件后端：只做 RSS，不收集邮箱。
由 build_static.build() 在 export(market) 后调用，失败不拖垮构建；
也可单独运行 python3 price_feed.py 重新生成。
"""
import html
import json
import os
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com/"
FEED_URL = SITE + "price-changes.xml"
PAGE_URL = SITE + "price-alerts/"
CST = timezone(timedelta(hours=8))
CALIBER_NOTE = "口径说明：本站三个价格 feed 样本定义不同，数字不同不是矛盾——price-index.xml 为全样本公开挂牌中位（¥60–300、样本量大、含低价裸充）；feed.xml 与 price-changes.xml 为直充带质保子集中位（样本量小、中位通常更高）。引用时请连同采集日期与样本量一起注明。"

CATEGORY_NAMES = {
    "claude-pro": "Claude Pro",
    "gemini-pro": "Gemini Pro",
    "grok-plus": "Grok Plus",
    "grok-premium": "Grok Premium",
    "cursor-pro": "Cursor Pro",
}
CATEGORY_LINKS = {
    "claude-pro": SITE + "products/claude-pro/",
    "gemini-pro": SITE + "products/gemini-pro/",
    "grok-plus": SITE + "products/grok-plus/",
    "grok-premium": SITE + "products/grok-premium/",
    "cursor-pro": SITE + "products/cursor-pro/",
}


def _fmt(v):
    return ("¥%.2f" % v).rstrip("0").rstrip(".") if v is not None else "—"


def _change_items(rows, product_id, name, link, median_key="median",
                  count_key="count", lo_key="min", hi_key="max"):
    """rows 按日期升序；相邻采集日中位价变化才出条目。"""
    items = []
    prev = None
    medians = []
    for row in rows:
        med = row.get(median_key)
        if med is None:
            continue
        medians.append((row["date"], med))
        if prev is not None and med != prev[1]:
            delta = round(med - prev[1], 2)
            pct = delta / prev[1] * 100 if prev[1] else 0
            direction = "涨" if delta > 0 else "跌"
            hist = [m for _, m in medians]
            desc = (
                "%s 直充带质保样本中位价 %s（上一采集日 %s 为 %s，%s %s，%+.1f%%）。"
                "本日样本 %s 条，区间 %s–%s；已记录 %d 个采集日，中位价历史区间 %s–%s。"
                "中位价波动含样本构成变化，不等于某一家商家改价；"
                "价格与库存以下单页为准。数据：数卡星球每日抓价。"
                % (name, _fmt(med), prev[0], _fmt(prev[1]), direction,
                   _fmt(abs(delta)), pct, row.get(count_key) or "—",
                   _fmt(row.get(lo_key)), _fmt(row.get(hi_key)),
                   len(hist), _fmt(min(hist)), _fmt(max(hist))))
            items.append({
                "product_id": product_id,
                "name": name,
                "date": row["date"],
                "prev_date": prev[0],
                "median": med,
                "prev_median": prev[1],
                "delta": delta,
                "pct": round(pct, 1),
                "count": row.get(count_key),
                "title": "%s 中位价%s至 %s（%s，上一采集日 %s）"
                         % (name, direction, _fmt(med), row["date"], _fmt(prev[1])),
                "link": link + "?utm_source=rss&utm_medium=price-changes",
                "guid": "%s#%s-%s" % (FEED_URL, product_id, row["date"]),
                "description": desc,
            })
        prev = (row["date"], med)
    return items


def collect_items(base=BASE):
    items = []
    hist_path = os.path.join(base, "api", "history.json")
    if os.path.exists(hist_path):
        with open(hist_path, encoding="utf-8") as f:
            hist = json.load(f).get("history", [])
        items += _change_items(hist, "chatgpt-plus", "ChatGPT Plus",
                               SITE + "guide/price-history/")
    cat_path = os.path.join(base, "api", "category-history.json")
    if os.path.exists(cat_path):
        with open(cat_path, encoding="utf-8") as f:
            cats = json.load(f).get("categories", {})
        for cid, rows in cats.items():
            if cid not in CATEGORY_NAMES:
                continue
            items += _change_items(
                rows, cid, CATEGORY_NAMES[cid], CATEGORY_LINKS[cid],
                median_key="direct_median", count_key="direct_count",
                lo_key=None, hi_key=None)
    items.sort(key=lambda i: (i["date"], i["product_id"]), reverse=True)
    return items[:50]


def render_rss(items):
    now = format_datetime(datetime.now(CST))
    body = []
    for it in items:
        pub = format_datetime(
            datetime.strptime(it["date"], "%Y-%m-%d").replace(
                hour=12, tzinfo=CST))
        body.append(
            "<item><title>%s</title><link>%s</link>"
            "<guid isPermaLink=\"false\">%s</guid><pubDate>%s</pubDate>"
            "<description>%s</description></item>"
            % (html.escape(it["title"]), html.escape(it["link"]),
               html.escape(it["guid"]), pub, html.escape(it["description"])))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
        "<title>数卡星球 · AI 订阅价格变更提醒</title>"
        "<link>%s</link>"
        "<description>ChatGPT Plus、Claude Pro、Gemini Pro 等 AI 订阅直充带质保"
        "样本中位价异动提醒：只在相邻采集日中位价变化时更新，含上一采集日价格对比。"
        "中位价波动含样本构成变化，不等于某一家商家改价。整理：数卡星球。%s</description>"
        "<language>zh-CN</language><ttl>360</ttl>"
        '<atom:link href="%s" rel="self" type="application/rss+xml"/>'
        "<lastBuildDate>%s</lastBuildDate>"
        "%s</channel></rss>\n" % (PAGE_URL, CALIBER_NOTE, FEED_URL, now, "".join(body)))


def render_page(items):
    rows = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%+.1f%%</td></tr>"
        % (it["date"], html.escape(it["name"]), _fmt(it["prev_median"]),
           _fmt(it["median"]), it["pct"])
        for it in items[:10]) or \
        "<tr><td colspan=\"5\">暂无异动记录</td></tr>"
    page = """<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>AI 订阅价格变更提醒（RSS）· 数卡星球</title>
<meta name="description" content="订阅 RSS，只在 ChatGPT Plus、Claude Pro、Gemini Pro 等直充带质保样本中位价变化时收到提醒，含上一采集日价格对比。不收集邮箱。">
<link rel="canonical" href="{page}">
<link rel="alternate" type="application/rss+xml" title="数卡星球 · AI 订阅价格变更提醒" href="{feed}">
<link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<meta name="theme-color" content="#ffffff"><meta property="og:site_name" content="数卡星球">
<meta property="og:title" content="AI 订阅价格变更提醒（RSS）· 数卡星球">
<meta property="og:description" content="只在样本中位价变化时更新的价格变更 RSS，含历史价对比。">
<meta property="og:type" content="website"><meta property="og:url" content="{page}">
<meta property="og:image" content="https://shukaplanet.com/assets/og-card.png">
<link rel="stylesheet" href="/assets/market-v5.css"><link rel="stylesheet" href="/assets/reading-v5.css">
<style>.tool table{{border-collapse:collapse;margin:14px 0;width:100%}}
.tool th,.tool td{{border:1px solid #e0e0da;padding:8px 10px;text-align:left;font-size:14px}}
.tool th{{background:#f6f6f4}}
.feed-url{{display:block;width:100%;max-width:560px;padding:10px;font-size:15px;box-sizing:border-box;
border:1px solid #d8d8d2;border-radius:8px;background:#fff;margin:10px 0}}
.tool button{{padding:10px 18px;font-size:15px;border:0;border-radius:8px;background:#1c2b21;color:#fff;cursor:pointer}}</style>
</head>
<body id="top"><a class="skip" href="#main">跳至正文</a>
<header class="mast"><div class="wrap bar"><a href="/" class="brand"><img src="/assets/brand/planet.svg" alt="" width="28" height="28">数卡星球</a></div></header>
<main id="main" class="wrap"><article class="article">
<h1>AI 订阅价格变更提醒</h1>
<p class="excerpt">不用每天刷比价页：订阅下面的 RSS，只在样本中位价变化时收到一条，写清上一采集日是多少、涨跌多少。</p>
<div class="prose tool">
<h2>订阅地址</h2>
<input class="feed-url" id="feed-url" readonly value="{feed}" aria-label="价格变更 RSS 地址">
<button type="button" id="copy-feed">复制 RSS 地址</button>
<p>把地址粘贴到任意 RSS 阅读器（Feedly、Inoreader、NetNewsWire、Reeder 等）即可订阅。
本站没有邮件订阅后端，所以不收集邮箱，也不会给你发邮件。</p>
<h2>提醒口径</h2>
<ul>
<li>覆盖 ChatGPT Plus（每日抓价）与 Claude Pro、Gemini Pro、Grok、Cursor Pro（有新采集时）。</li>
<li>只统计直充且商家标注质保的报价样本中位价；相邻两个实际采集日中位价没变，就不发条目。</li>
<li>中位价波动含样本构成变化，不等于某一家商家改价，也不代表最低价；下单前以商家页面价格与库存为准。</li>
<li>缺失采集日不补造数据，条目里标注的是实际采集日期。</li>
<li>口径：本页与 feed.xml 为直充带质保子集中位；全样本挂牌中位见 <a href="/price-index.xml">price-index.xml</a>，样本定义不同、数字不同不是矛盾。</li>
</ul>
<h2>最近异动</h2>
<table><tr><th>采集日</th><th>品类</th><th>上一采集日中位价</th><th>本日中位价</th><th>涨跌</th></tr>
{rows}</table>
<p>完整历史见 <a href="/guide/price-history/">Plus 价格历史</a> ·
<a href="/feed.xml">每日行情 RSS</a> · <a href="/">今日报价</a>。
本站与 OpenAI、Google、Anthropic 无隶属关系，引用数据请注明来源：数卡星球。</p>
</div></article></main>
<script>document.getElementById('copy-feed').addEventListener('click',function(){{
var i=document.getElementById('feed-url');i.select();
if(navigator.clipboard){{navigator.clipboard.writeText(i.value);}}
this.textContent='已复制';}});</script>
<script defer src="/assets/market-v5.js"></script>
</body></html>
""".format(page=PAGE_URL, feed=FEED_URL, rows=rows)
    try:
        from analytics import inject
        page = inject(page)
    except Exception:
        pass
    return page


def build_price_feed(base=BASE):
    items = collect_items(base)
    with open(os.path.join(base, "price-changes.xml"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write(render_rss(items))
    page_dir = os.path.join(base, "price-alerts")
    os.makedirs(page_dir, exist_ok=True)
    with open(os.path.join(page_dir, "index.html"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write(render_page(items))
    print("价格变更 feed: %d 条异动 -> price-changes.xml + price-alerts/" % len(items))
    return items


if __name__ == "__main__":
    build_price_feed()
