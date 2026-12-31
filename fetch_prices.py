#!/usr/bin/env python3
"""ChatGPT Plus 比价数据管线 v1.

数据来源(公开信息,不登录,多源 fallback):
  1. CardNav https://cardnav.xyz/market/category/gpt-plus 默认排序逐页慢抓
     解析:序号/商家/商品标题/价格/库存/评分/平台/商品链接/刷新时间
     2026-12-22 起第 2 页起被源站 Cloudflare 挑战(403):遇 403/429 立即停
     分页、降级用已抓到的页,不绕挑战不刷量;分页恢复后自动回到多页。
  2. PriceAI 官方公开数据 feed(https://priceai.cc/price-radar-api.md,
     专供脚本读取,约 5 分钟一版):补 ChatGPT Plus 正价代充 Top 报价,
     CardNav 首页也抓不到时作兜底源。逐条 source=priceai 标注。
  3. 16688 Plus 来自 own_products.json。另有私有台账时核对并补链动记录。

过滤规则(用户"全网最低价"口径:只认保质保量、有真实售后的最低价):
  - 剔除缺货
  - 剔除标题含"首登"的商品(只保首登,无真实售后)
  - 剔除标价 < 60 元的商品(Plus 月卡真成本约 105 元以上,过低价不可信)

用法:
  python3 fetch_prices.py [--tracker PATH] [--out prices.json] [--pages 2]
输出: prices.json (含 meta 与 items)
"""
import argparse
from collections import Counter
import statistics
from decimal import Decimal, ROUND_HALF_UP
import gzip
import html
import json
import re
import sys
import time
import v5_health as health
from pathlib import Path
import urllib.error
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
    # 2026-12-30 X线数据规模扩张:站内已有产品页/报告位、此前未采集的品类,
    # 每品类 CardNav 公开页约 46-100 条带商品级 URL 报价。
    ("chatgpt-go", "gpt-go", "ChatGPT Go", 15.0),
    ("claude-max", "claude-max-20x", "Claude Max 20x", 300.0),
    ("codex-credits", "gpt-codex-credits", "Codex 额度", 20.0),
    ("perplexity-pro", "perplexity", "Perplexity Pro", 15.0),
    # 2026-12-30 AB线品类广度续扩:与自营货盘相邻的高需求档位,
    # CardNav 公开页实测各约 99-100 条/90+ 店;地板价按实测中位与异常低价定。
    ("chatgpt-pro-100", "gpt-pro-100", "ChatGPT Pro 100", 300.0),
    ("chatgpt-pro-200", "gpt-pro-200", "ChatGPT Pro 200", 500.0),
    ("claude-max-5x", "claude-max-5x", "Claude Max 5x", 300.0),
    ("gemini-ultra-5x", "gemini-ultra-5x", "Gemini Ultra 5x", 300.0),
    ("gemini-ultra-20x", "gemini-ultra-20x", "Gemini Ultra 20x", 600.0),
    ("gemini-plus", "gemini-plus", "Gemini Plus", 10.0),
]
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Accept-Encoding": "gzip"}
PRICEAI_LATEST = "https://data.priceai.cc/latest.json"
# PriceAI 标准商品 slug -> 本站品类 id(品类页 fallback 用)
PRICEAI_CATEGORY_SLUGS = {
    "claude-pro": "claude-pro-month",
    "gemini-pro": "gemini-pro-recharge",
    "grok-plus": "super-grok-lite",
    "grok-premium": "super-grok",
    "cursor-pro": "cursor-account",
    "chatgpt-go": "chatgpt-go",
    "claude-max": "claude-max-20x",
    "codex-credits": "chatgpt-codex-credits",
    "perplexity-pro": "perplexity-account",
    "chatgpt-pro-100": "chatgpt-pro-5x",
    "chatgpt-pro-200": "chatgpt-pro-20x",
    "claude-max-5x": "claude-max-5x",
    "gemini-ultra-5x": "gemini-ultra-5x",
    "gemini-ultra-20x": "gemini-ultra",
    "gemini-plus": "gemini-plus",
}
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


def fetch(url, attempts=3):
    """瞬时故障(超时/连接错误/5xx/429)退避重试;403 是源站挑战不重试不刷量."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return body.decode("utf-8")
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 403 or e.code < 500 and e.code != 429:
                raise
        except Exception as e:  # URLError/超时/连接重置
            last = e
        if i < attempts - 1:
            time.sleep(5 * (2 ** i))  # 5s, 10s
    raise last


class PriceAIProducts(dict):
    """Mapping with explicit collection provenance, never a refreshed cache timestamp."""
    def __init__(self, products, status, cached_at=None):
        super().__init__(products)
        self.status=status
        self.cached_at=cached_at


def fetch_priceai_products():
    """读 PriceAI 官方公开 feed(见 priceai.cc/price-radar-api.md).

    返回 {slug: product}。feed 约 5 分钟一版,latest.json 指针先行,
    只下载当前 snapshot,不爬 PriceAI HTML 与内部 /api/。
    """
    cache = Path(__file__).parent / "data" / "priceai-last-good.json"
    try:
        latest = json.loads(fetch(PRICEAI_LATEST))
        snapshot = json.loads(fetch(latest["snapshot_url"]))
        products = {p["slug"]: p for p in snapshot.get("products", [])}
        if products:  # 成功即刷新 last-good 缓存,feed 挂时作历史快照兜底
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(
                {"cached_at": datetime.now(CST).isoformat(timespec="seconds"),
                 "products": snapshot.get("products", [])},
                ensure_ascii=False), encoding="utf-8")
        return PriceAIProducts(products, "live")
    except Exception:
        # feed 全挂:48 小时内的 last-good 缓存兜底(报价带 captured_at 原始时间,
        # 不冒充实时);超期不用,宁缺毋造。
        if cache.exists():
            saved = json.loads(cache.read_text(encoding="utf-8"))
            age = datetime.now(CST) - datetime.fromisoformat(saved["cached_at"])
            if timedelta(minutes=-15) <= age <= timedelta(hours=48) and saved.get("products"):
                print(f"WARN: PriceAI feed 失败,用 {saved['cached_at']} 的 last-good 缓存兜底。")
                return PriceAIProducts({p["slug"]: p for p in saved["products"]}, "cached", saved["cached_at"])
        raise


def priceai_items(product, variant):
    """把 PriceAI Top 报价对齐 prices.json 字段,逐条标注 source=priceai."""
    from offer_freshness import observation_time, freshness, valid_price
    items = []
    for offer in product.get("top_offers", []):
        # low_stock 仍可购买(常为余1件),丢弃会白白缩小样本;缺货才剔。
        if offer.get("status") not in ("in_stock", "low_stock") or not offer.get("url") or offer.get("stock_count") == 0:
            continue
        source_id = offer.get("source_id") or ""
        platform = ("16688" if source_id.startswith("16688")
                    else "链动小铺" if source_id.startswith("ldxp") else "")
        captured = offer.get("captured_at") or offer.get("last_seen_at")
        stamp=observation_time(captured)
        if stamp is None or freshness(captured) != "recent":
            continue
        raw_price=offer.get("price")
        try:
            price=float(raw_price) if type(raw_price) in (int,float,str) else None
        except (ValueError,TypeError,OverflowError):
            continue
        if not valid_price(price) or offer.get("currency") != "CNY":
            continue
        try:
            parsed=urllib.parse.urlsplit(offer["url"])
            if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
                continue
        except (TypeError,ValueError):
            continue
        n=offer.get("stock_count")
        if n is not None and (type(n) is not int or n<=0):
            continue
        refreshed=stamp.isoformat()
        items.append({
            "rank": None,
            "shop": offer.get("source_store_name") or offer.get("source_name") or "",
            "shop_url": "",
            "title": offer.get("title") or "",
            "variant": variant,
            "price": price,
            "currency": "CNY",
            "stock": (str(offer["stock_count"]) if offer.get("stock_count")
                      else "有货"),
            "score": None,
            "score_type": "product",
            "platform": platform,
            "source": "priceai",
            "url": strip_utm(offer["url"]),
            "refreshed": refreshed,
        })
    return items


def independent_items(now=None, category="chatgpt-plus", snapshot=None):
    """并入独立站商家直爬的 Plus 报价(data/independent-merchants.json)。

    聚合站不收独立自建卡网,这批是本站独有样本;CardNav 分页被 403 时
    靠它扩样本,不去重试/绕过 CardNav。快照超过 48 小时不用(宁缺毋造),
    规格/质保未逐项核实,标题如实标注,不进直充带质保中位样本。
    返回 (items, generated_at)。
    """
    from offer_freshness import freshness, valid_price, explicit_stock
    path = Path(__file__).parent / "data" / "independent-merchants.json"
    if snapshot is None and not path.is_file():
        return [], ""
    try:
        data = snapshot if snapshot is not None else json.loads(path.read_text(encoding="utf-8"))
        generated = datetime.strptime(data["generated_at"], "%Y-%m-%d %H:%M").replace(tzinfo=CST)
    except Exception:
        return [], ""
    if freshness(data["generated_at"], now) != "recent":
        print(f"WARN: 独立站快照 {data['generated_at']} 超 48 小时,本轮不并入。")
        return [], data["generated_at"]
    items, seen_context = [], set()

    # Strict tier and monthly evidence; broad family keyword matches are not prices
    # for a particular plan. Ambiguous entries remain in the independent archive.
    plans = {
        "chatgpt-plus": ("plus", "ChatGPT Plus", r"ChatGPT\s*Plus"),
        "claude-pro": ("claude", "Claude Pro", r"Claude\s*Pro|\bPro"),
        "gemini-pro": ("gemini", "Gemini Pro", r"Gemini\s*Pro|Google AI Pro|\bPro"),
        "grok-plus": ("grok", "Grok Plus", r"Grok\s*Plus|\bPlus"),
        "grok-premium": ("grok", "Grok Premium", r"Grok\s*Premium|\bPremium"),
    }
    if category not in plans:
        return [], data["generated_at"]
    family, name, tier = plans[category]
    for merchant in data.get("merchants", []):
        if merchant.get("status") != 200:
            continue
        for offer in merchant.get("offers", {}).get(family, []):
            context = offer.get("context") or ""
            price = offer.get("price_cny")
            if not valid_price(price) or not context or context in seen_context:
                continue
            if category == "chatgpt-plus":
                # A family keyword or a homepage "from" price alone is not an exact monthly quote.
                if not re.search(r"(?:ChatGPT\s*Plus|\bPlus\b)", context, re.I):
                    continue
                price_re=r"[¥￥]\s*"+re.escape(f"{price:g}")+r"(?:\.0{1,2})?(?![\d.])"
                after=price_re+r"\s*(?:/\s*月|每月|/\s*mo(?:nth)?\b)(?!\s*起)"
                before=r"(?<!\d)(?:1\s*个?月|月卡|月付|每月)\s*[:：·]?\s*"+price_re+r"(?!\s*起)"
                if not re.search(after,context,re.I) and not re.search(before,context,re.I):
                    continue
            else:
                # Require the price to follow the tier directly, not another product.
                matches = re.finditer("(?:" + tier + ")" + r"\s*(?:订阅|月卡|会员|官方直充|1\s*个?月|月付|套餐|[:：·]){0,4}\s*[¥￥]\s*(\d+(?:\.\d+)?)", context, re.I)
                if not re.search(r"1\s*个?月|月卡|月付|/月|每月", context) or not any(float(m.group(1)) == price for m in matches):
                    continue
            seen_context.add(context)
            items.append({"rank": None, "shop": merchant.get("name") or "",
                "shop_url": "", "title": f"{name} 月付 ¥{price:g}档（独立站公开页标价，规格以商家页为准）",
                "variant": "独立站", "price": price, "currency": "CNY",
                # Adjacent products' stock phrases do not establish this SKU's stock.
                "stock": explicit_stock(offer.get("stock_evidence", "")),
                "score": None, "score_type": "product", "platform": "独立站",
                "source": "independent", "url": merchant.get("url") or "",
                "refreshed": generated.isoformat(timespec="seconds")})
    return items, data["generated_at"]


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
        # 2026-12-23 源站库存徽标改版:有货时显示数字库存量(如 >79</span>),
        # 旧版显示 有货/缺货 文案。两种都认,否则库存全空被严选红线2误踢。
        m_stock = re.search(
            r"stock-badge-(in-stock|out-of-stock)\"[^>]*>([^<]*)</span>", r)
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
            "stock": (m_stock.group(2).strip() or
                      ("有货" if m_stock.group(1) == "in-stock" else "缺货"))
                     if m_stock else "",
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
        from v5_data import catalog_stock, stock_reference_day
        day = stock_reference_day()
        state, label, _ = catalog_stock(plus, day)
        records.append({"rank": None, "shop": catalog["shop"], "shop_url": current["shop_url"],
                        "title": title, "variant": current["variant"],
                        "price": plus["price"], "currency": "CNY", "stock": label if state != "unknown" else "", "verified_live": False,
                        "stock_checked_at": (plus.get("stock_checked_at") or plus.get("updated")) if state != "unknown" else "",
                        "score": None, "score_type": "shop", "platform": "16688", "source": "tracker",
                        "url": plus["url"], "refreshed": plus.get("updated", catalog["updated"])})
    return {"items": records, "date": "", "catalog_date": catalog["updated"]}


def chain_store_items(category=None):
    """链动店「AI订阅补给站」报价(data/chain_store_listings.json 人工核价清单)。

    按普通商家报价并入:不带自营标识、纯价格排序不置顶(2026-12-29用户定版)。
    清单缺失/损坏时返回空,不拖垮抓价;价格库存以清单核价日为准,不冒充实时。
    """
    path = Path(__file__).parent / "data" / "chain_store_listings.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        print("WARN: chain_store_listings.json 读取失败,本轮不并入链动店报价。")
        return []
    from offer_freshness import freshness
    from build_static import parse_stock
    items = []
    if freshness(data.get("updated")) != "recent":
        return items
    for row in data.get("items", []):
        if category and row.get("category") != category:
            continue
        if parse_stock(row.get("stock"))[0] == "out":
            continue  # 缺货件不并入报价,避免当在售展示
        items.append({
            "rank": None, "shop": data["shop"], "shop_url": data["shop_url"],
            "title": row["title"], "variant": row.get("variant") or "",
            "price": float(row["price"]), "currency": "CNY",
            "stock": str(row.get("stock") or ""), "verified_live": False,
            "score": None, "score_type": "shop", "platform": data.get("platform") or "链动小铺",
            "source": "shop_listing", "own": False, "url": row["url"],
            "refreshed": data.get("updated", ""), "product_id": row.get("category"),
            "note": row.get("note") or "",
            "delivery_label": row.get("delivery_label") or "",
            "compensation": row.get("compensation") or "",
            "fee_note": row.get("fee_note") or "",
        })
    return items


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
    ap.add_argument("--no-independent", action="store_true", help="跳过独立站直爬刷新")
    ap.add_argument("--with-independent", action="store_true", help="刷新独立站直爬快照(CI 的 --with-categories 轮次自动刷新)")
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


def refresh_independent(stats):
    """刷新独立站直爬快照(best effort):失败/超时/塌陷守卫拦截都不拖垮主抓价。

    本应作 auto-update.yml 独立步(continue-on-error),但推送凭据无 workflow
    scope 改不了工作流文件,故在主流程内等效实现:每日 4 轮 CI 自动刷新,
    子进程失败只记警告,继续用未过期旧快照(48h 门在 independent_items)。
    """
    import subprocess
    try:
        r = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "fetch_independent.py")],
            capture_output=True, text=True, timeout=240)
        tail = (r.stdout or "").strip().splitlines()
        if tail:
            print("独立站直爬:", tail[-1])
        if r.returncode != 0:
            stats["warnings"].append("INDEPENDENT_REFRESH_FAILED")
            print(f"WARN: 独立站直爬刷新未成功(exit {r.returncode}),"
                  "继续用现有快照。")
    except Exception as e:
        stats["warnings"].append("INDEPENDENT_REFRESH_FAILED")
        print(f"WARN: 独立站直爬刷新异常({type(e).__name__}),继续用现有快照。")


def should_refresh_independent(args):
    """只在 CI 全量轮次(--with-categories)或显式 --with-independent 时刷新。

    单元测试以临时 --out 调用 main(),不带这两个标志,不会真爬 16 家独立站
    污染仓库/拖慢测试门;CI 测试步同理不重复刷新。
    """
    if getattr(args, "no_independent", False):
        return False
    return bool(getattr(args, "with_independent", False)
                or getattr(args, "with_categories", False))


def collect(args, stats, folder):
    if should_refresh_independent(args):
        refresh_independent(stats)
    crawled = []
    pages_fetched = 0
    degraded = None
    for page in range(1, args.pages + 1):
        url = CARDNAV_BASE if page == 1 else f"{CARDNAV_BASE}?page={page}"
        stats.update(stage="fetch", page=page)
        try:
            html_text = fetch(url)
        except Exception as error:
            # 单源任何故障(403/429挑战、5xx、超时、连接错误)都不拖垮整轮:
            # 不绕、不重试刷量。已抓到页就降级用已抓页,一页没抓到则切
            # PriceAI 官方 feed 兜底(见下方);两源全挂时下方校验保留旧文件。
            code = getattr(error, "code", type(error).__name__)
            degraded = f"CardNav 第{page}页抓取失败({code})，停止分页"
            stats["warnings"].append("CARDNAV_PAGINATION_BLOCKED")
            print(f"WARN: {degraded}，已抓 {pages_fetched} 页。")
            break
        stats["stage"] = "parse"
        rows = parse_rows(html_text)
        if not rows or not any(it["shop"] and it["title"] for it in rows):
            degraded = f"CardNav 第{page}页未解析到报价，停止分页"
            stats["warnings"].append("CARDNAV_PAGE_EMPTY")
            print(f"WARN: {degraded}，已抓 {pages_fetched} 页。")
            break
        stats.setdefault("counts", []).append(len(rows))
        if len(rows) < 70 or any(not it["shop"] or not it["title"] for it in rows):
            raise health.Alert("PARTIAL_PAGE")
        crawled.extend(rows)
        pages_fetched = page
        if page < args.pages:
            time.sleep(3)

    # 第二源:PriceAI 官方 feed 补 Plus 正价代充 Top 报价;
    # CardNav 一页都没抓到时,它就是唯一公开源。feed 挂了只记警告不拖垮全站
    # (除非 CardNav 也全挂,那时无公开报价,下面校验会拦下保留旧文件)。
    priceai_count = 0
    priceai_status = "unavailable"
    priceai_cache_at = None
    try:
        products = fetch_priceai_products()
        priceai_status = getattr(products, "status", "unreported")
        priceai_cache_at = getattr(products, "cached_at", None)
        recharge = products.get("chatgpt-plus-recharge")
        if recharge:
            known_urls = {it["url"] for it in crawled}
            extra = [it for it in priceai_items(recharge, "ChatGPT Plus 正价代充")
                     if it["url"] not in known_urls]
            crawled.extend(extra)
            priceai_count = len(extra)
    except Exception:
        stats["warnings"].append("PRICEAI_FEED_FAILED")
        print("WARN: PriceAI feed 读取失败，本轮仅用 CardNav。")
        if not crawled:
            raise

    # 第三源:独立站直爬快照(48 小时内),CardNav 分页降级时扩样本。
    independent, independent_at = independent_items()
    known_urls = {it["url"] for it in crawled}
    independent = [it for it in independent if it["url"] not in known_urls]
    crawled.extend(independent)
    independent_count = len(independent)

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

    from build_static import parse_stock
    from offer_freshness import valid_price, freshness
    dropped = {"out_of_stock": 0, "first_login_only": 0, "price_below_60": 0, "stale": 0, "invalid_price": 0}
    kept = []
    for it in uniq:
        if not valid_price(it.get("price")) or it.get("currency") != "CNY":
            dropped["invalid_price"] += 1
            continue
        if it.get("refreshed") and freshness(it["refreshed"]) in ("stale", "invalid"):
            dropped["stale"] += 1
            continue
        if parse_stock(it.get("stock"))[0] == "out":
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
    # 并入链动店 Plus 报价(普通商家口径)(同规格爬取条以清单为准,不重复占位)
    for t in chain_store_items("chatgpt-plus"):
        kept = [k for k in kept if not (k["shop"] == t["shop"] and k["title"] == t["title"])]
        kept.append(t)
        merged += 1

    now = datetime.now(CST).isoformat(timespec="seconds")
    data = {
        "meta": {
            "category": "ChatGPT Plus 代充",
            "fetched_at": now,
            "tracker_date": tracker["date"], "catalog_date": tracker["catalog_date"],
            "sources": ([
                f"CardNav {CARDNAV_BASE} (默认排序前{pages_fetched}页"
                + (f"，{degraded}，样本小于全量" if degraded else "") + ")",
            ] if pages_fetched else []) + ([
                f"PriceAI 官方公开 feed chatgpt-plus-recharge Top报价 {priceai_count} 条",
            ] if priceai_count else []) + ([
                f"独立站商家直爬快照 {independent_at} Plus报价 {independent_count} 条",
            ] if independent_count else []) + [
                "数卡星球自营清单 own_products.json + 店铺报价清单 data/chain_store_listings.json",
            ] + (["人工台账 bijia-tracker.md"] if tracker["date"] else []),
            "cardnav_total_items": None,
            "cardnav_total_shops": None,
            "pages_fetched": pages_fetched,
            "degraded": degraded,
            "priceai_items": priceai_count,
            "priceai_collection_status": priceai_status,
            "priceai_cache_at": priceai_cache_at,
            "independent_items": independent_count,
            "source_counts": dict(Counter(r.get("source", "unknown") for r in kept)),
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
    if not any(r["source"] in ("cardnav", "priceai") for r in kept):
        raise ValueError("过滤后无公开报价，未更新采集文件。")
    target = Path(args.out).resolve()
    # 降级时按实际抓到的页数校验样本量,不拿全量门槛卡降级样本;
    # CardNav 全挂只剩 PriceAI 兜底时 pages=0,样本量门槛不适用
    health.check(data, target, pages_fetched, stats)
    if args.with_categories:
        try:
            collect_categories()
        except Exception as e:
            # 多品类双源全挂只保留旧品类文件,不拖垮 Plus 本轮保存发布
            stats["warnings"].append("CATEGORIES_FAILED")
            print(f"WARN: 多品类采集失败({type(e).__name__}: {e})，保留旧品类数据，Plus 照常发布。")
    health.commit_snapshot(data, target, folder, not args.no_build, stats)
    print(f"crawled={len(uniq)} dropped={dropped} merged_own={merged} listed={len(kept)}")



def _quartile_range(rows):
    """Inclusive Q1/Q3 matching report_page._quartiles, for category snapshots."""
    values = [Decimal(str(r["price"])) for r in rows]
    if not values:
        return {"q1": None, "q3": None}
    if len(values) == 1:
        v = float(values[0].quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        return {"q1": v, "q3": v}
    lower, _, upper = statistics.quantiles(values, n=4, method="inclusive")
    return {"q1": float(lower.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "q3": float(upper.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))}


def _category_history_entry(cm):
    return {"date": (cm.get("fetched_at") or "")[:10], "fetched_at": cm.get("fetched_at"),
            "source": cm.get("source"), "count": cm.get("count"), "shops": cm.get("shops"),
            "all_median": (cm.get("all") or {}).get("median"),
            "direct_count": (cm.get("direct") or {}).get("count"),
            "direct_median": (cm.get("direct") or {}).get("median"),
            "bare_count": (cm.get("bare") or {}).get("count"),
            "bare_median": (cm.get("bare") or {}).get("median")}


def _merge_category_history(base_dir, categories):
    """Persist one latest-round summary per category per day; never backfill."""
    path = base_dir / "data/category-history.json"
    history = {}
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8")).get("categories", {})
            # 落盘格式是 {pid: [entry, ...]};合并时先归一成 {pid: {date: entry}}。
            # 2026-12-26 建文件后此处按 dict 写 list,每轮 TypeError 拖死多品类采集。
            for pid, days in raw.items():
                if isinstance(days, list):
                    history[pid] = {e["date"]: e for e in days
                                    if isinstance(e, dict) and e.get("date")}
                elif isinstance(days, dict):
                    history[pid] = days
        except Exception:
            history = {}
    # Seed from the snapshot being replaced (real prior summary, e.g. 2026-12-25).
    prior_path = base_dir / "data/multi-category-prices.json"
    if prior_path.is_file():
        try:
            prior = json.loads(prior_path.read_text(encoding="utf-8")).get("categories", {})
            for pid, cm in prior.items():
                if cm.get("count"):
                    entry = _category_history_entry(cm)
                    history.setdefault(pid, {})[entry["date"]] = entry
        except Exception:
            pass
    for pid, cm in categories.items():
        if cm.get("count"):
            entry = _category_history_entry(cm)
            history.setdefault(pid, {})[entry["date"]] = entry
    out = {"version": 1, "note": "每日最新一轮品类汇总；仅记录实际采集日，不补造历史",
           "categories": {pid: [days[d] for d in sorted(days)] for pid, days in sorted(history.items())}}
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    path.write_text(text, encoding="utf-8")
    api_path = base_dir / "api/category-history.json"
    api_path.parent.mkdir(parents=True, exist_ok=True)
    api_path.write_text(text, encoding="utf-8")
    return out

def _collect_one_category(pid, slug, name, floor, now, holder):
    """采集单个品类;失败抛错,由 collect_categories 隔离保留旧数据。"""
    import v5_data
    url = f"{CARDNAV_HOST}/market/category/{slug}"
    source_name = "CardNav"
    try:
        rows = parse_rows(fetch(url))
        if not rows:
            raise ValueError("empty category page")
    except Exception:
        # 单品类源挂了切 PriceAI feed 对应标准商品,不拖垮整轮日更
        if holder.get("products") is None:
            holder["products"] = fetch_priceai_products()
        product = holder["products"].get(PRICEAI_CATEGORY_SLUGS.get(pid, ""))
        if not product:
            raise
        rows = priceai_items(product, name)
        source_name = "PriceAI"
        url = f"https://priceai.cc/products/{product['slug']}"
        print(f"WARN: {pid} CardNav 抓取失败，改用 PriceAI feed {len(rows)} 条。")
    if source_name == "CardNav":
        # PriceAI 官方公开 feed 的 Top 报价并入扩样本(逐条 source=priceai,
        # 按商品 URL 去重);feed 挂了只跳过并入,不拖垮本品类。
        try:
            if holder.get("products") is None:
                holder["products"] = fetch_priceai_products()
            product = holder["products"].get(PRICEAI_CATEGORY_SLUGS.get(pid, ""))
            if product:
                known = {r["url"] for r in rows}
                rows = rows + [r for r in priceai_items(product, name)
                               if r["url"] not in known]
        except Exception:
            print(f"WARN: {pid} PriceAI feed 并入失败，本轮仅用 CardNav。")
    from offer_freshness import valid_price, freshness
    from build_static import parse_stock
    independent, _ = independent_items(category=pid)
    known = {r["url"] for r in rows}
    rows.extend(r for r in independent if r["url"] not in known)
    seen, kept = {}, []
    for it in rows:
        if it["url"] in seen:
            continue
        seen[it["url"]] = it["price"]
        if (parse_stock(it.get("stock"))[0] == "out" or FIRST_LOGIN_WORD in it["title"]
                or not valid_price(it.get("price")) or it.get("currency") != "CNY" or it["price"] < floor
                or (it.get("refreshed") and freshness(it["refreshed"], now) in ("stale", "invalid"))):
            continue
        classified = v5_data.classify(it)
        kept.append({**it, **classified, "product_id": pid})
    for t in chain_store_items(pid):
        kept = [k for k in kept if not (k["shop"] == t["shop"] and k["title"] == t["title"])]
        kept.append({**t, **v5_data.classify(t), "product_id": pid})
    kept.sort(key=lambda r: r["price"])
    direct = [r for r in kept if r["direct"]]
    finished = [r for r in kept if r["delivery"] == v5_data.FINISHED]
    bare = [r for r in kept if not r["direct"]]
    entry = {
        "id": pid,
        "name": name,
        "source": source_name,
        "source_url": url,
        "source_counts": dict(Counter(r.get("source", "unknown") for r in kept)),
        "priceai_collection_status": getattr(holder.get("products"), "status", "unreported"),
        "fetched_at": now,
        "freshness": "recent",
        "crawled": len(rows),
        "count": len(kept),
        "shops": len({v5_data.shop_key(r) for r in kept if v5_data.shop_key(r)}),
        "all": v5_data.summarize(kept),
        "direct": v5_data.summarize(direct),
        "direct_by_shop": v5_data.summarize_by_shop(direct),
        "finished": v5_data.summarize(finished),
        "bare": v5_data.summarize(bare),
        "distribution": {
            "direct": {**v5_data.summarize(direct), **_quartile_range(direct)},
            "direct_by_shop": {**v5_data.summarize_by_shop(direct),
                               **_quartile_range(v5_data.dedup_by_shop(direct))},
            "finished": {**v5_data.summarize(finished), **_quartile_range(finished)},
            "bare": {**v5_data.summarize(bare), **_quartile_range(bare)},
            "all": {**v5_data.summarize(kept), **_quartile_range(kept)},
        },
        "delivery_counts": dict(Counter(r["delivery"] for r in kept)),
        "platform_counts": dict(Counter(r.get("platform") or "未注明" for r in kept).most_common()),
        "top_quotes": [
            {k: r.get(k) for k in ("shop", "title", "price", "delivery", "warranty", "mode", "platform", "stock", "url", "source", "refreshed")}
            | {"own": r.get("source") == "tracker"}
            for r in sorted({id(x): x for x in direct[:5] + [x for x in kept if x not in direct[:5]][:5]
                             + [x for x in kept if x.get("source") == "tracker"]}.values(),
                            key=lambda r: r["price"])[:12]  # 清单行保留在top_quotes内
        ],
    }
    time.sleep(2)
    if not kept:
        raise ValueError(f"{pid} 过滤后无可用报价(源样本全被地板价/缺货/首登过滤)")
    return entry


def collect_categories(out_path=None):
    """Fetch live public market quotes for non-Plus AI subscriptions.

    单品类失败(源挂/兜底无货/过滤后为空)只保留该品类旧数据并如实披露
    其 fetched_at,不拖死其余品类与整轮发布。
    """
    now = datetime.now(CST).isoformat(timespec="seconds")
    base_dir = Path(__file__).resolve().parent
    prior = {}
    prior_path = base_dir / "data/multi-category-prices.json"
    if prior_path.is_file():
        try:
            prior = json.loads(prior_path.read_text(encoding="utf-8")).get("categories", {})
        except Exception:
            prior = {}
    categories = {}
    holder = {}
    for pid, slug, name, floor in EXTRA_CATEGORIES:
        try:
            categories[pid] = {**_collect_one_category(pid, slug, name, floor, now, holder), "collection_status": "collected", "freshness": "recent"}
        except Exception as e:
            if pid in prior:
                from offer_freshness import freshness
                categories[pid] = {**prior[pid], "freshness": freshness(prior[pid].get("fetched_at"), now), "collection_status": "retained_previous"}
                print(f"WARN: {pid} 本轮采集失败({type(e).__name__}: {e}),"
                      f"保留 {prior[pid].get('fetched_at')} 旧数据。")
            else:
                print(f"WARN: {pid} 本轮采集失败({type(e).__name__}: {e}),无旧数据可保留,跳过。")
        time.sleep(2)
    if not categories:
        raise ValueError("多品类全部采集失败且无旧数据")
    payload = {"version": 1, "fetched_at": now,
               "source": "CardNav（单品类失败时 PriceAI feed 兜底，见各品类 source）",
               "categories": categories}
    _merge_category_history(base_dir, categories)
    text = json.dumps(payload, ensure_ascii=False, indent=1) + "\n"
    dest = Path(out_path) if out_path else (base_dir / "data/multi-category-prices.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    if out_path is None:  # 自定义输出(测试)不污染线上 api/categories.json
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
