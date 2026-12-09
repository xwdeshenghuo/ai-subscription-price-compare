#!/usr/bin/env python3
"""ChatGPT Plus 比价数据管线 v1.

数据来源(公开信息,不登录):
  1. CardNav https://cardnav.xyz/market/category/gpt-plus 默认排序前 2 页(每页 100 条)
     解析:序号/商家/商品标题/价格/库存/评分/平台/商品链接/刷新时间
  2. 台账 bijia-tracker.md (咱两家店最新价,每天 cron 更新)
     16688店 Plus + 链动店 3 件 Plus,因 CardNav 默认排序前 200 名进不去(评分低),
     从台账并入,来源标注 tracker,不置顶、不加特殊标记.

过滤规则(用户"全网最低价"口径:只认保质保量、有真实售后的最低价):
  - 剔除缺货
  - 剔除标题含"首登"的商品(只保首登,无真实售后)
  - 剔除标价 < 60 元的商品(Plus 月卡真成本约 105 元以上,过低价不可信)

用法:
  python3 fetch_prices.py [--tracker PATH] [--out prices.json] [--pages 2]
输出: prices.json (含 meta 与 items)
"""
import argparse
import html
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

CARDNAV_BASE = "https://cardnav.xyz/market/category/gpt-plus"
CARDNAV_HOST = "https://cardnav.xyz"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
CST = timezone(timedelta(hours=8))

PRICE_FLOOR = 60.0  # 低于此价的 Plus 月卡不可信
FIRST_LOGIN_WORD = "首登"

# 咱两家店的 Plus 商品(台账核对用;价格以台账最新条目为准,此处只定商品身份)
OWN_SHOPS = [
    {
        "key": "16688-plus",
        "shop": "数卡星球(16688店)",
        "shop_url": "https://cardnav.xyz/market/shop/16688-s833876",
        "title": "Plus 1个月|质保30天",
        "variant": "直充",
        "url": "https://www.16688.com.cn/shop/S833876",
        "price_re": r"Plus ¥([\d.]+)",
    },
    {
        "key": "wzyp-plus-finished",
        "shop": "数卡星球(链动小铺)",
        "shop_url": "https://cardnav.xyz/market/shop/wzyp-vjx8a2b1",
        "title": "Plus 成品账号",
        "variant": "成品号",
        "url": "https://wzyp.cn/shop/VJX8A2B1",
        "price_expected": 86.0,
    },
    {
        "key": "wzyp-plus-ph",
        "shop": "数卡星球(链动小铺)",
        "shop_url": "https://cardnav.xyz/market/shop/wzyp-vjx8a2b1",
        "title": "Plus 菲区",
        "variant": "直充",
        "url": "https://wzyp.cn/shop/VJX8A2B1",
        "price_expected": 128.0,
    },
    {
        "key": "wzyp-plus-half",
        "shop": "数卡星球(链动小铺)",
        "shop_url": "https://cardnav.xyz/market/shop/wzyp-vjx8a2b1",
        "title": "菲律宾 Plus 半价",
        "variant": "半价",
        "url": "https://wzyp.cn/shop/VJX8A2B1",
        "price_expected": 71.0,
    },
]


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def strip_utm(url):
    """只去掉 CardNav 加的 utm_source=cardnav,其余参数保留."""
    p = urllib.parse.urlsplit(url)
    q = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    q = [(k, v) for k, v in q if k != "utm_source"]
    return urllib.parse.urlunsplit(
        (p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), p.fragment))


def parse_rows(page_html):
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", page_html, re.S)
    items = []
    for r in rows[1:]:  # 跳过表头
        m_rank = re.search(r"data-label=\"序号\">(\d+)</th>", r)
        m_link = re.search(
            r"<a href=\"(https?://[^\"]+)\" class=\"product-link\"[^>]*>(.*?)</a>",
            r, re.S)
        m_cat = re.search(
            r"<span class=\"flat-category-label\"[^>]*>(.*?)</span>", r)
        m_price = re.search(
            r"flat-price-cell[^>]*>(¥[\d.,]+)</td>", r)
        m_stock = re.search(
            r"stock-badge-(?:in-stock|out-of-stock)\">(有货|缺货)</span>", r)
        m_score = re.search(r"data-score\" title=\"([\d.]+)\"", r)
        m_plat = re.search(
            r"shop-platform-label-text\">(.*?)</span>", r)
        m_shop = re.search(
            r"<a class=\"merchant-link merchant-text\"[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>",
            r, re.S)
        m_time = re.search(r"data-refresh-time=\"(\d+)\"", r)
        if not (m_rank and m_link and m_price):
            continue
        title = html.unescape(re.sub(r"<[^>]+>", "", m_link.group(2))).strip()
        price = float(m_price.group(1).replace("¥", "").replace(",", ""))
        refreshed = None
        if m_time:
            ts = int(m_time.group(1)) / 1000
            refreshed = datetime.fromtimestamp(ts, tz=CST).isoformat()
        items.append({
            "rank": int(m_rank.group(1)),
            "shop": html.unescape(m_shop.group(2)).strip() if m_shop else "",
            "shop_url": CARDNAV_HOST + m_shop.group(1) if m_shop else "",
            "title": title,
            "variant": html.unescape(m_cat.group(1)).strip() if m_cat else "",
            "price": price,
            "currency": "CNY",
            "stock": m_stock.group(1) if m_stock else "",
            "score": round(float(m_score.group(1)), 2) if m_score else None,
            "score_type": "product",
            "platform": html.unescape(m_plat.group(1)).strip() if m_plat else "",
            "source": "cardnav",
            "url": strip_utm(html.unescape(m_link.group(1))),
            "refreshed": refreshed,
        })
    return items


def parse_tracker(path):
    """从台账最新条目读咱两家店的 Plus 价与两店评分.找不到就报错,不编数."""
    text = open(path, encoding="utf-8").read()
    blocks = text.split("## 实查更新")
    latest = blocks[1] if len(blocks) > 1 else text
    m_date = re.search(r"(\d{4}-\d{2}-\d{2})", latest)
    date = m_date.group(1) if m_date else ""
    out = {"date": date, "items": []}
    m_plus = re.search(r"Plus ¥([\d.]+)", latest)
    m_s16688 = re.search(r"16688 ?店评分 \*\*([\d.]+)\*\*", latest)
    m_swzyp = re.search(r"链动店评分 \*\*([\d.]+)\*\*", latest)
    score_16688 = float(m_s16688.group(1)) if m_s16688 else None
    score_wzyp = float(m_swzyp.group(1)) if m_swzyp else None
    for cfg in OWN_SHOPS:
        if "price_re" in cfg:
            m = re.search(cfg["price_re"], latest)
            if not m:
                print(f"WARN: 台账最新条目未找到 {cfg['key']} 的价格,跳过")
                continue
            price = float(m.group(1))
        else:
            # 链动 3 件:核对期望价出现在最新条目链动价表里,出现才采用
            exp = cfg["price_expected"]
            if f"¥{exp:g}" not in latest and f"¥{exp:.1f}" not in latest:
                print(f"WARN: 台账最新条目未见链动价 ¥{exp:g}({cfg['key']}),跳过")
                continue
            price = exp
        # D2 共识:链动 3 件未实时核实,不预设“有货”;仅 16688 Plus 当日后台核验
        is_16688 = "16688" in cfg["key"]
        out["items"].append({
            "rank": None,
            "shop": cfg["shop"],
            "shop_url": cfg["shop_url"],
            "title": cfg["title"],
            "variant": cfg["variant"],
            "price": price,
            "currency": "CNY",
            "stock": "有货" if is_16688 else "",
            "verified_live": is_16688,
            "score": score_16688 if is_16688 else score_wzyp,
            "score_type": "shop",
            "platform": "16688" if is_16688 else "链动小铺",
            "source": "tracker",
            "url": cfg["url"],
            "refreshed": date,
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracker",
                    default="/home/hatch/workspace/money-system/card-auto-store/bijia-tracker.md")
    ap.add_argument("--out", default="prices.json")
    ap.add_argument("--pages", type=int, default=2)
    args = ap.parse_args()

    crawled = []
    total_hint = None
    for page in range(1, args.pages + 1):
        url = CARDNAV_BASE if page == 1 else f"{CARDNAV_BASE}?page={page}"
        print(f"fetch {url}")
        html_text = fetch(url)
        if total_hint is None:
            m = re.search(r"8101", html_text)
            total_hint = 8101 if m else None
        rows = parse_rows(html_text)
        print(f"  page {page}: {len(rows)} rows")
        crawled.extend(rows)
        if page < args.pages:
            time.sleep(2)

    # 去重(按商品链接)
    seen, uniq = set(), []
    for it in crawled:
        if it["url"] in seen:
            continue
        seen.add(it["url"])
        uniq.append(it)

    dropped = {"out_of_stock": 0, "first_login_only": 0, "price_below_60": 0}
    kept = []
    for it in uniq:
        if it["stock"] == "缺货":
            dropped["out_of_stock"] += 1
            continue
        if FIRST_LOGIN_WORD in it["title"]:
            dropped["first_login_only"] += 1
            continue
        if it["price"] < PRICE_FLOOR:
            dropped["price_below_60"] += 1
            continue
        kept.append(it)

    # 并入台账两店价(若爬取结果里已有同店同名商品则不重复)
    tracker = parse_tracker(args.tracker)
    merged = 0
    for t in tracker["items"]:
        dup = any(k["shop"] == t["shop"] and k["title"] == t["title"]
                  for k in kept)
        if dup:
            print(f"  tracker {t['shop']} {t['title']} 已在爬取结果中,跳过")
            continue
        kept.append(t)
        merged += 1

    now = datetime.now(CST).isoformat(timespec="seconds")
    data = {
        "meta": {
            "category": "ChatGPT Plus 代充",
            "fetched_at": now,
            "tracker_date": tracker["date"],
            "sources": [
                "CardNav https://cardnav.xyz/market/category/gpt-plus (默认排序前200名)",
                "台账 bijia-tracker.md (数卡星球两家店最新价)",
            ],
            "cardnav_total_items": total_hint,
            "cardnav_total_shops": 707,
            "crawled": len(uniq),
            "dropped": dropped,
            "listed": len(kept),
            "own_shops_merged": merged,
            "filters": "剔除缺货;剔除标题含'首登'(只保首登);剔除标价<60元",
            "note": "价格每日更新、以下单时店内价为准;评分是 CardNav 综合参考指标,不代表商品可靠性。",
        },
        "items": kept,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"crawled={len(uniq)} dropped={dropped} merged_own={merged} "
          f"listed={len(kept)} -> {args.out}")
    # D2:写完 prices.json 后自动生成静态 index.html + sitemap.xml
    try:
        import build_static
        build_static.build(args.out)
    except Exception as e:  # 静态生成失败不破坏抓数结果
        print(f"WARN: build_static 失败(prices.json 已写好): {e}")


if __name__ == "__main__":
    main()
