#!/usr/bin/env python3
"""ChatGPT Plus 比价数据管线 v1.

数据来源(公开信息,不登录):
  1. CardNav https://cardnav.xyz/market/category/gpt-plus 默认排序前 2 页(每页 100 条)
     解析:序号/商家/商品标题/价格/库存/评分/平台/商品链接/刷新时间
  2. 16688 Plus 来自 own_products.json。另有私有台账时核对并补链动记录。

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
import sys
import time
import v5_health as health
from pathlib import Path
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

CARDNAV_BASE = "https://cardnav.xyz/market/category/gpt-plus"
CARDNAV_HOST = "https://cardnav.xyz"
EXTRA_CATEGORIES = [
    ("claude-pro", "claude-pro", "Claude Pro", 30.0),
    ("gemini-pro", "gemini-pro", "Gemini Google AI Pro", 20.0),
    ("grok-plus", "grok-plus", "Grok Plus", 20.0),
    ("grok-premium", "grok-premium", "Grok Premium", 30.0),
    ("cursor-pro", "cursor-pro", "Cursor Pro", 30.0),
]
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
CST = timezone(timedelta(hours=8))

PRICE_FLOOR = 60.0  # 低于此价的 Plus 月卡不可信
FIRST_LOGIN_WORD = "首登"
DEFAULT_TRACKER = Path("/home/hatch/workspace/money-system/card-auto-store/bijia-tracker.md")

# 咱两家店的 Plus 商品(台账核对用;价格以台账最新条目为准,此处只定商品身份)
OWN_SHOPS = [
    {
        "key": "16688-plus",
        "shop": "数卡星球(16688店)",
        "shop_url": "https://cardnav.xyz/market/shop/16688-s833876",
        "title": "Plus 1个月|质保30天",
        "variant": "直充",
        "url": "https://www.16688.com.cn/shop/S833876",
        "price_re": r"(?<![A-Za-z])(?:ChatGPT\s*)?Plus\s*[¥￥]\s*(\d+(?:\.\d+)?)",
    },
    {
        "key": "wzyp-plus-finished",
        "shop": "数卡星球(链动小铺)",
        "shop_url": "https://cardnav.xyz/market/shop/wzyp-vjx8a2b1",
        "title": "Plus 成品账号",
        "variant": "成品号",
        "url": "https://wzyp.cn/shop/VJX8A2B1",
        "price_re": r"(?:Plus\s*成品(?:账号|号)?|成品(?:账号|号)?\s*Plus)\s*[:：|]?\s*[¥￥]\s*(\d+(?:\.\d+)?)",
    },
    {
        "key": "wzyp-plus-ph",
        "shop": "数卡星球(链动小铺)",
        "shop_url": "https://cardnav.xyz/market/shop/wzyp-vjx8a2b1",
        "title": "Plus 菲区",
        "variant": "直充",
        "url": "https://wzyp.cn/shop/VJX8A2B1",
        "price_re": r"(?:Plus\s*菲区|菲区\s*Plus)\s*[:：|]?\s*[¥￥]\s*(\d+(?:\.\d+)?)",
    },
    {
        "key": "wzyp-plus-half",
        "shop": "数卡星球(链动小铺)",
        "shop_url": "https://cardnav.xyz/market/shop/wzyp-vjx8a2b1",
        "title": "菲律宾 Plus 半价",
        "variant": "半价",
        "url": "https://wzyp.cn/shop/VJX8A2B1",
        "price_re": r"(?:菲律宾\s*Plus\s*半价|Plus\s*半价)\s*[:：|]?\s*[¥￥]\s*(\d+(?:\.\d+)?)",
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
    text = Path(path).read_text(encoding="utf-8")
    blocks = text.split("## 实查更新")
    latest = blocks[1] if len(blocks) > 1 else text
    m_date = re.search(r"(\d{4}-\d{2}-\d{2})", latest)
    date = m_date.group(1) if m_date else ""
    out = {"date": date, "items": []}
    m_s16688 = re.search(r"16688 ?店评分 \*\*([\d.]+)\*\*", latest)
    m_swzyp = re.search(r"链动店评分 \*\*([\d.]+)\*\*", latest)
    score_16688 = float(m_s16688.group(1)) if m_s16688 else None
    score_wzyp = float(m_swzyp.group(1)) if m_swzyp else None
    for cfg in OWN_SHOPS:
        is_16688 = "16688" in cfg["key"]
        marker = "16688" if is_16688 else "链动"
        # An amount elsewhere in the ledger is not evidence of this SKU's price.
        # Accept only explicit shop + product + price records for this update.
        prices = {float(match[1]) for line in latest.splitlines() if marker in line
                  for match in re.finditer(cfg["price_re"], line, re.I)}
        if not prices or not date:
            print(f"WARN: 台账未找到带日期的 {cfg['key']} 明确报价，跳过")
            continue
        if len(prices) != 1:
            raise ValueError(f"台账中 {cfg['key']} 存在冲突报价")
        price = prices.pop()
        out["items"].append({
            "rank": None,
            "shop": cfg["shop"],
            "shop_url": cfg["shop_url"],
            "title": cfg["title"],
            "variant": cfg["variant"],
            "price": price,
            "currency": "CNY",
            "stock": "",
            "verified_live": False,
            "score": score_16688 if is_16688 else score_wzyp,
            "score_type": "shop",
            "platform": "16688" if is_16688 else "链动小铺",
            "source": "tracker",
            "url": cfg["url"],
            "refreshed": date,
        })
    return out


def load_tracker(path=None):
    """Prefer the audited catalog for the 16688 SKU; reject contradictory ledger prices."""
    tracker_path = Path(path) if path else DEFAULT_TRACKER
    if path or tracker_path.exists():
        tracker = parse_tracker(tracker_path)
    else:
        print("未发现私有台账，仅并入站内已记录的 16688 商品，不推算其他店铺。")
        tracker = {"date": "", "items": []}
    catalog = json.loads(Path(__file__).with_name("own_products.json").read_text(encoding="utf-8"))
    plus = next((p for p in catalog["products"] if p["name"] == "ChatGPT Plus"), None)
    # bijia-tracker stopped 2026-12-09: neither its old 链动 prices nor its
    # stale 16688 price may override or block the audited catalog. Only a
    # ledger newer than that stop date is used to cross-check the Plus price.
    if tracker["date"] and tracker["date"] <= "2026-12-09":
        print(f"台账停在 {tracker['date']}，旧价不再并入也不再校验自营清单。")
        tracker = {"date": "", "items": []}
    records = []
    if plus:
        if any(q["price"] != plus["price"] for q in tracker["items"] if q["platform"] == "16688"):
            raise ValueError("ChatGPT Plus 台账与自营清单价格冲突，未更新采集文件。")
        current = OWN_SHOPS[0]
        # The public description is editable. Drive the next capture from the
        # structured warranty field, never infer coverage from marketing copy.
        title = "Plus 1个月|本人账号直充"
        if "warranty_label" not in plus:
            title = "Plus 1个月|" + plus["note"]  # pre-v5.1 catalogs
        elif re.fullmatch(r"\d+(?:天|小时|个月)", plus["warranty_label"] or ""):
            title += "，质保" + plus["warranty_label"]
        records.append({"rank": None, "shop": catalog["shop"], "shop_url": current["shop_url"],
                        "title": title, "variant": current["variant"],
                        "price": plus["price"], "currency": "CNY", "stock": "", "verified_live": False,
                        "score": None, "score_type": "shop", "platform": "16688", "source": "tracker",
                        "url": plus["url"], "refreshed": plus.get("updated", catalog["updated"])})
    return {"items": records, "date": "", "catalog_date": catalog["updated"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracker", help="人工台账路径，默认台账不存在时仅使用自营清单")
    ap.add_argument("--no-build", action="store_true", help="只采集供检查，不写静态页面")
    ap.add_argument("--out", default="prices.json")
    ap.add_argument("--pages", type=int, default=5)
    ap.add_argument("--categories-only", action="store_true", help="仅采集非 Plus 多品类公开报价到 data/multi-category-prices.json")
    ap.add_argument("--with-categories", action="store_true", help="采集 Plus 后同步采集其他主流品类")
    ap.add_argument("--health-dir", help="站外采集报告目录，默认在仓库同级 .shuka-health")
    ap.add_argument("--check", action="store_true", help="仅检查上次采集是否已超过 36 小时")
    args = ap.parse_args()

    if args.categories_only:
        collect_categories()
        return

    if args.pages < 1:
        ap.error("--pages 至少为 1")
    folder = health.report_dir(args.health_dir)
    stats = {"stage": "freshness" if args.check else "fetch", "warnings": []}
    try:
        if args.check:
            health.freshness(Path(args.out))
        else:
            collect(args, stats, folder)
    except Exception as error:
        code = error.code if isinstance(error, health.Alert) else {
            "fetch": "FETCH_FAILED", "parse": "PARSE_FAILED",
            "tracker": "TRACKER_UNAVAILABLE" if isinstance(error, OSError) else "TRACKER_CONFLICT",
            "freshness": "NO_VALID_SNAPSHOT",
            "validation": "VALIDATION_FAILED", "build": "STATIC_BUILD_FAILED",
            "write": "WRITE_FAILED"
        }.get(stats["stage"], "COLLECTION_FAILED")
        health.report(folder, stats, "failed", code)
        print(f"采集检查失败 {code}，请查看站外报告。", file=sys.stderr)
        raise
    health.report(folder, stats, "warning" if stats["warnings"] else "ok", "COMPLETE")


def collect(args, stats, folder):
    crawled = []
    for page in range(1, args.pages + 1):
        url = CARDNAV_BASE if page == 1 else f"{CARDNAV_BASE}?page={page}"
        stats.update(stage="fetch", page=page)
        html_text = fetch(url)
        stats["stage"] = "parse"
        rows = parse_rows(html_text)
        if not rows or not any(it["shop"] and it["title"] for it in rows):
            raise ValueError(f"第 {page} 页未解析到有效的公开报价，保留上次采集文件。")
        stats.setdefault("counts", []).append(len(rows))
        if len(rows) < 70 or any(not it["shop"] or not it["title"] for it in rows):
            raise health.Alert("PARTIAL_PAGE")
        crawled.extend(rows)
        if page < args.pages:
            time.sleep(2)

    # 去重(按商品链接+规格+标题，避免同页不同规格或低于地板价的日卡误触发冲突)
    seen, uniq = {}, []
    for it in crawled:
        key = (it["url"], it.get("variant") or "", it.get("title") or "")
        if key in seen:
            if seen[key] != it["price"]:
                raise ValueError("同一商品链接与规格出现不同报价，未更新采集文件。")
            continue
        seen[key] = it["price"]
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
    stats["stage"] = "tracker"
    tracker = load_tracker(args.tracker)
    merged = 0
    for t in tracker["items"]:
        dup = any(k["shop"] == t["shop"] and k["title"] == t["title"]
                  for k in kept)
        if t["platform"] == "16688":
            if any(k["url"] == t["url"] and k["price"] != t["price"] for k in kept):
                raise ValueError("16688 公开报价与自营清单价格冲突，未更新采集文件。")
            kept = [k for k in kept if k["url"] != t["url"]]
            dup = False
        if dup:
            continue
        kept.append(t)
        merged += 1

    now = datetime.now(CST).isoformat(timespec="seconds")
    data = {
        "meta": {
            "category": "ChatGPT Plus 代充",
            "fetched_at": now,
            "tracker_date": tracker["date"], "catalog_date": tracker["catalog_date"],
            "sources": [
                f"CardNav {CARDNAV_BASE} (默认排序前{args.pages}页)",
                "数卡星球自营清单 own_products.json",
            ] + (["人工台账 bijia-tracker.md"] if tracker["date"] else []),
            "cardnav_total_items": None,
            "cardnav_total_shops": None,
            "crawled": len(uniq),
            "dropped": dropped,
            "listed": len(kept),
            "own_shops_merged": merged,
            "filters": "剔除缺货;剔除标题含'首登'(只保首登);剔除标价<60元",
            "note": "价格与库存按来源记录，以下单时商家信息为准，台账记录不代表实时核验。",
        },
        "items": kept,
    }
    stats["stage"] = "validation"
    if not any(r["source"] == "cardnav" for r in kept):
        raise ValueError("过滤后无公开报价，未更新采集文件。")
    target = Path(args.out).resolve()
    health.check(data, target, args.pages, stats)
    if args.with_categories:
        collect_categories()
    health.commit_snapshot(data, target, folder, not args.no_build, stats)
    print(f"crawled={len(uniq)} dropped={dropped} merged_own={merged} listed={len(kept)}")


def collect_categories(out_path=None):
    """Fetch live public market quotes for non-Plus AI subscriptions from CardNav."""
    import v5_data
    now = datetime.now(CST).isoformat(timespec="seconds")
    base_dir = Path(__file__).resolve().parent
    categories = {}
    for pid, slug, name, floor in EXTRA_CATEGORIES:
        url = f"{CARDNAV_HOST}/market/category/{slug}"
        rows = parse_rows(fetch(url))
        seen, kept = {}, []
        for it in rows:
            if it["url"] in seen:
                continue
            seen[it["url"]] = it["price"]
            if it["stock"] == "缺货" or FIRST_LOGIN_WORD in it["title"] or it["price"] < floor:
                continue
            classified = v5_data.classify(it)
            kept.append({**it, **classified, "product_id": pid})
        kept.sort(key=lambda r: r["price"])
        direct = [r for r in kept if r["direct"]]
        finished = [r for r in kept if r["delivery"] == v5_data.FINISHED]
        bare = [r for r in kept if not r["direct"]]
        categories[pid] = {
            "id": pid,
            "name": name,
            "source_url": url,
            "fetched_at": now,
            "crawled": len(rows),
            "count": len(kept),
            "shops": len({v5_data.shop_key(r) for r in kept if v5_data.shop_key(r)}),
            "all": v5_data.summarize(kept),
            "direct": v5_data.summarize(direct),
            "direct_by_shop": v5_data.summarize_by_shop(direct),
            "finished": v5_data.summarize(finished),
            "bare": v5_data.summarize(bare),
            "top_quotes": [
                {k: r.get(k) for k in ("shop", "title", "price", "delivery", "warranty", "mode", "platform", "stock", "url")}
                for r in (direct[:5] + [x for x in kept if x not in direct[:5]])[:10]
            ],
        }
        time.sleep(1)
    payload = {"version": 1, "fetched_at": now, "source": "CardNav", "categories": categories}
    text = json.dumps(payload, ensure_ascii=False, indent=1) + "\n"
    dest = Path(out_path) if out_path else (base_dir / "data/multi-category-prices.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    api_dest = base_dir / "api/categories.json"
    api_dest.parent.mkdir(parents=True, exist_ok=True)
    api_dest.write_text(text, encoding="utf-8")
    summary = ", ".join(f"{k}:{v['count']}条/{v['shops']}店" for k, v in categories.items())
    print(f"multi-category updated: {summary}")
    return payload


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("未完成采集检查。", file=sys.stderr)
        raise SystemExit(1) from None
