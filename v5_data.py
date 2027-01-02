"""Single read model for Shuka's public pages, reports and market snapshots."""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlsplit

from extras_priceai import PRODUCTS, GEO_OFFICIAL

BASE = Path(__file__).resolve().parent
DIRECT, FINISHED, SHARED, CONDITIONAL, CREDITS, UNKNOWN = (
    "本人账号直充", "成品账号", "共享账号", "资格型商品", "额度包", "待核实商品"
)
GROUPS = (DIRECT, FINISHED, SHARED, CONDITIONAL, CREDITS, UNKNOWN)
PENDING = "商家标注，授权未核实"
OWN_AUTH = "数卡星球独立提供服务，厂商授权未核实"
# The plan descriptors and USD reference prices stay in the existing catalog.
# Only own_products.json supplies the audited CNY prices and quantities.
BRANDS = {
    "chatgpt-plus": ("OpenAI", "https://chatgpt.com/pricing/", DIRECT),
    "chatgpt-go": ("OpenAI", "https://chatgpt.com/pricing/", CONDITIONAL),
    "gemini-pro": ("Google", "https://one.google.com/about/google-ai-plans/", "iOS渠道"),
    "youtube-premium": ("YouTube", "https://www.youtube.com/premium", "人工发货"),
    "claude-pro": ("Anthropic", "https://claude.com/pricing", DIRECT),
    "grok-plus": ("xAI", "https://grok.com/plans", CONDITIONAL),
    "grok-premium": ("xAI", "https://grok.com/plans", "CDK兑换"),
    "claude-max": ("Anthropic", "https://claude.com/pricing", "下单前核对"),
    "codex-credits": ("OpenAI", "https://learn.chatgpt.com/docs/pricing", CREDITS),
    "cursor-pro": ("Cursor", "https://cursor.com/", UNKNOWN),
    "perplexity-pro": ("Perplexity", "https://www.perplexity.ai/pro", UNKNOWN),
    "chatgpt-pro-100": ("OpenAI", "https://chatgpt.com/pricing/", "下单前核对"),
    "chatgpt-pro-200": ("OpenAI", "https://chatgpt.com/pricing/", "下单前核对"),
    "claude-max-5x": ("Anthropic", "https://claude.com/pricing", "下单前核对"),
    "gemini-ultra-5x": ("Google", "https://one.google.com/about/google-ai-plans/", "下单前核对"),
    "gemini-ultra-20x": ("Google", "https://one.google.com/about/google-ai-plans/", "下单前核对"),
    "gemini-plus": ("Google", "https://one.google.com/about/google-ai-plans/", "下单前核对"),
    "midjourney": ("Midjourney", "https://www.midjourney.com/", UNKNOWN),
    "bundle-premium": ("Grok / X / Cursor", "", CONDITIONAL),
}
RISKS = {
    DIRECT: "确认充值账号和订阅生效时间",
    FINISHED: "核对账号归属、找回与续费条件",
    SHARED: "多人共享，核对隐私和权限限制",
    CONDITIONAL: "须确认账号资格和适用地区",
    CREDITS: "按额度计费，不能等同于月付订阅",
    UNKNOWN: "交付或规格不明确，先向商家核实",
}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _clean(text):
    return re.sub(r"[\s\u200b-\u200f\ufeff]", "", unicodedata.normalize("NFKC", text or "")).lower()


def warranty(title):
    """Extract duration only when its wording explicitly describes warranty."""
    t = _clean(title)
    t = re.sub(r"封号(?:不保|不质保)|不保封号", "", t)
    if re.search(r"无质保|不质保|不含质保|不提供质保|质保(?:无|0天)", t):
        return "无质保"
    if "质保" not in t:
        return "未注明"
    length = r"(\d+天|\d+小时|(?:\d+|一)个月)"
    match = (re.search(r"质保(?:订阅和封号|订阅|封号)?[:·|/-]?" + length, t)
             or re.search(length + r"[:·|/-]?(?:官方|全程)?质保", t))
    if match:
        return match[1].replace("一", "1")
    if re.search(r"全程质保|质保全程", t):
        return "全程（标题标注）"
    return "有质保，期限未明"


def classify(item):
    """Delivery and coverage are orthogonal. Do not infer either from price."""
    t = _clean(item.get("title"))
    v = _clean(item.get("variant"))
    # Shop-level labels may list many services. Only a single clear variant
    # may disambiguate a sparse title, never silently override a contradiction.
    single = not re.search(r"[/、,与+]", v)
    own = item.get("source") == "tracker" and item.get("platform") == "16688"
    shared = r"拼车|共享|合租|车位|家庭组|多人共用|共享号|拼团"
    credit = r"额度包|点数包|积分包|额度充值|充值额度|codex(?:\d+额度|额度|积分)|\d+(?:点数|积分)"
    finished = r"成品|成号|现成账号|带邮箱|账号密码|账密发货|全新账号"
    special = r"半价|资格号|资格专用|需资格|限新客|新用户专用|仅限学生|学生资格"
    direct = r"直[冲充]|[冲充](?:值到?|到)?(?:你|您|自己|本人|个人)(?:的)?(?:账号|帐号|账户|号)"
    def found(regex):
        return re.search(regex, t) or (single and re.search(regex, v))
    if re.search(shared, re.sub(r"非共享|不共享|非拼车|不拼车", "", t)) or (single and re.search(shared, v)):
        delivery = SHARED
    elif found(credit):
        delivery = CREDITS
    elif re.search(finished, t):
        delivery = FINISHED
    elif re.search(special, re.sub("非半价|无需半价资格", "", t)):
        delivery = CONDITIONAL
    elif re.search(r"非直充|不支持直充|非本人|不是直充|年卡|季卡|日卡|周卡|首登|(?:[2-9]|1[02])个月", t):
        delivery = UNKNOWN
    elif single and re.search(finished, v):
        delivery = UNKNOWN if re.search(direct, t) else FINISHED
    elif single and re.search(special, v):
        delivery = CONDITIONAL
    elif ("codex" in t and not re.search(r"自己|本人|个人账号|chatgpt", t)):
        delivery = UNKNOWN
    elif (own or re.search(direct, t)
          or (single and re.search(direct, v) and re.search("代充|充值|官充|自助", t))):
        delivery = DIRECT
    else:
        delivery = UNKNOWN
    cover = warranty(t)
    comparable = (delivery == DIRECT and cover not in ("未注明", "无质保", "1天", "24小时")
                  and "不退不换" not in t)
    evidence = "数卡星球自营" if own else "商品标题及规格"
    # Field base (2026-12-30 peer crawl): delivery label, compensation grade and
    # fee caliber are read only from explicit title/note wording; anything the
    # listing does not state stays 未知 instead of being inferred from price.
    text = _clean((item.get("title") or "") + " " + (item.get("note") or ""))
    if "session" in text:
        delivery_label = "卡密自助兑换"
    elif re.search(r"卡密|cdk|兑换码|激活码", text):
        delivery_label = "卡密自助兑换"
    elif delivery == DIRECT:
        delivery_label = "本人账号直充"
    elif delivery == FINISHED:
        delivery_label = "成品账号交付"
    elif delivery == CONDITIONAL:
        delivery_label = "资格型商品"
    elif delivery == CREDITS:
        delivery_label = "额度包"
    elif delivery == SHARED:
        delivery_label = "共享账号"
    else:
        delivery_label = "未知"
    if cover == "无质保" or re.search(r"掉订阅无售后|不补发|不退款", text):
        compensation = "无质保/不赔付（商家标注）"
    elif re.search(r"保封|质保封号|封号质保|封号包赔", text):
        compensation = "保封号（商家标注）"
    elif re.search(r"补时长|保满|补满", text):
        compensation = "补时长（商家标注）"
    elif "退差价" in text:
        compensation = "掉订阅退差价（商家标注）"
    elif cover not in ("未注明", "无质保"):
        compensation = ("保掉订阅·封号不保（商家标注）" if re.search(r"封号(?:不保|不质保|无售后)|不保封号", text)
                        else "保掉订阅（商家标注，封号口径未明）")
    else:
        compensation = "未知"
    if re.search(r"免(?:支付)?手续费|手续费(?:我们出|商家出|全免)", text):
        fee_note = "免手续费（商家标注）"
    elif re.search(r"手续费(?:另计|自理|买家出)|另加手续费", text):
        fee_note = "手续费另计（商家标注）"
    elif "实付" in text:
        fee_note = "标价为实付口径（商家标注）"
    else:
        fee_note = "实付口径未明，以下单页为准"
    # Explicit listing fields (own/chain catalogs, hand-verified) win over derivation.
    delivery_label = item.get("delivery_label") or delivery_label
    compensation = item.get("compensation") or compensation
    fee_note = item.get("fee_note") or fee_note
    return {"delivery": delivery, "warranty": cover, "direct": comparable, "evidence": evidence,
            "delivery_label": delivery_label, "compensation": compensation, "fee_note": fee_note,
            "mode": "直充带质保" if comparable else "裸低价", "risk": RISKS[delivery],
            "verification": "站内台账" if own else "待核实" if delivery == UNKNOWN else "商家标注",
            "verified": False, "authorization": OWN_AUTH if own else PENDING, "authorized": False}


def median(values):
    if not values:
        return None
    n = statistics.median(Decimal(str(v)) for v in values)
    return float(n.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def shop_key(row):
    """Normalize merchant identity so 'SHITAI' and 'SHIT AI' collapse into one shop."""
    name = _clean(row.get("shop") or "")
    if name:
        return re.sub(r"[【】\[\]()（）|｜·\-_:：,，.。/\\]", "", name)
    return (row.get("shop_url") or "").strip().lower()


def dedup_by_shop(quotes):
    """Keep the lowest-priced quote per unique merchant to neutralize multi-SKU flooding."""
    best = {}
    for q in quotes:
        k = shop_key(q)
        if not k:
            continue
        if k not in best or q["price"] < best[k]["price"]:
            best[k] = q
    return sorted(best.values(), key=lambda q: q["price"])


def summarize(quotes):
    values = [q["price"] for q in quotes]
    return {"count": len(values), "min": min(values, default=None), "max": max(values, default=None),
            "median": median(values)}


def summarize_by_shop(quotes):
    deduped = dedup_by_shop(quotes)
    s = summarize(deduped)
    return {"shops": s["count"], "min": s["min"], "max": s["max"], "median": s["median"]}


def load_categories(root=None):
    """Load optional live multi-category market snapshot if present."""
    path = Path(root or BASE) / "data/multi-category-prices.json"
    if not path.is_file():
        return {}
    try:
        from offer_freshness import freshness
        categories = read(path).get("categories", {})
        return {pid: {**c, "freshness": freshness(c.get("fetched_at"))} for pid,c in categories.items()}
    except Exception:
        return {}


def stock_reference_day(asof=None):
    today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
    return max(today, (asof or today)[:10])


def catalog_stock(row, day):
    """Only same-day observations qualify as currently in stock; no quantity guesses."""
    from build_static import parse_stock
    checked = row.get("stock_checked_at") or ""
    if row.get("stock_check_failed") or checked[:10] != day[:10]:
        return "unknown", "库存待核实", None
    n = row.get("stock")
    if n is not None:
        if type(n) is not int or n < 0:
            raise ValueError("自营库存数量无效")
        return ("in", f"余 {n} 件", n) if n else ("out", "缺货", 0)
    state, label = parse_stock(row.get("stock_label"))
    return state, label if state != "unknown" else "库存待核实", None


def catalog_payment(row, day):
    if row.get("payment_check_failed") or (row.get("payment_checked_at") or "")[:10] != day[:10]:
        return []
    methods = row.get("payment_methods")
    return list(dict.fromkeys(m for m in methods if isinstance(m,str) and m in ("支付宝", "微信支付"))) if isinstance(methods,list) else []


def _catalog(own, day=None):
    day = day or stock_reference_day()
    by_name = {row["name"]: row for row in own["products"]}
    products, indexed = [], {}
    definitions = [(p[0], p[1], p[5]) for p in PRODUCTS]
    definitions.append(("bundle-premium", "三合一 Premium 半价", "三合一Premium半价"))
    definitions.append(("claude-max", "Claude Max 20x", "Claude Max 20x"))
    # 2026-12-30 AB线:无自营报价的比价品类,own_name 不命中台账即未上架,
    # 只提供产品页/报告位承接采集数据,防矩阵链接 404。
    definitions.append(("chatgpt-pro-100", "ChatGPT Pro 100", "ChatGPT Pro 100"))
    definitions.append(("chatgpt-pro-200", "ChatGPT Pro 200", "ChatGPT Pro 200"))
    definitions.append(("claude-max-5x", "Claude Max 5x", "Claude Max 5x"))
    definitions.append(("gemini-ultra-5x", "Gemini Ultra 5x", "Gemini Ultra 5x"))
    definitions.append(("gemini-ultra-20x", "Gemini Ultra 20x", "Gemini Ultra 20x"))
    definitions.append(("gemini-plus", "Gemini Plus", "Gemini Plus"))
    for key, name, own_name in definitions:
        brand, official, category = BRANDS[key]
        r = by_name.get(own_name, {})
        state, stock, n = catalog_stock(r, day) if r else ("unknown", "未上架", None)
        conditions = r.get("note", "暂无自营报价，适用条件以官方页面为准")
        p = dict(id=key, name=name, brand=brand, official_url=official,
                 official_price=GEO_OFFICIAL.get(key, [None])[0],
                 price=r.get("price"), period="250 额度" if key == "codex-credits" else "月",
                 delivery=category if r else UNKNOWN, warranty=r.get("warranty_label",warranty(conditions)),
                 terms=r.get("coverage","具体保障范围请查看商品说明。"),
                 requirement=r.get("requirement",conditions), fulfillment=r.get("fulfillment",category),
                 limits=r.get("limits",""), credentials_required=r.get("credentials_required",False),
                 usage_note=r.get("usage_note",""),
                 delivery_label=r.get("delivery_label","未知"), compensation=r.get("compensation","未知"),
                 fee_note=r.get("fee_note","实付口径未明，以下单页为准"),
                 highlights=[h for h in r.get("highlights",[]) if isinstance(h,str) and h.strip()],
                 conditions=conditions, stock=stock, stock_count=n, stock_state=state,
                 stock_checked_at=r.get("stock_checked_at") or r.get("updated", ""),
                 public_purchase_ready=r.get("public_purchase_ready"), payment_methods=catalog_payment(r, day), payment_checked_at=r.get("payment_checked_at", ""), shop=own["shop"] if r else "",
                 url=r.get("url", ""), source="数卡星球自营" if r else "站内参考",
                 collected_at=r.get("updated",own["updated"]) if r else "", verification="站内台账" if r else "待核实",
                 authorization=OWN_AUTH if r else "暂无自营商品", authorized=False, verified=False)
        if key != "bundle-premium":
            products.append(p)
        if r:
            indexed[own_name] = p
    return products, [indexed[k] for k in by_name if k in indexed]


def _quote(row, asof):
    from build_static import parse_stock
    from offer_freshness import freshness
    own = row.get("source") == "tracker"
    return {**row, **classify(row), "own": own, "product_id": row.get("product_id") or "chatgpt-plus",
            "collected_at": row.get("refreshed") or asof,
            "freshness": freshness(row.get("refreshed") or asof),
            "stock_text": parse_stock(row.get("stock"))[1] if freshness(row.get("refreshed") or asof) == "recent" else "库存待核实"}


def load(data=None, kept=None):
    from build_static import whitelist_filter
    if data is None:
        data = read(BASE / "prices.json")
    asof = data["meta"]["fetched_at"]
    if any(not _valid_price(q.get("price")) for q in data["items"]):
        raise ValueError("原始采集中存在空值、非正数或非有限价格")
    if kept is None:
        kept = whitelist_filter(data["items"], asof[:10])[0]
    own_data = read(BASE / "own_products.json")
    products, own = _catalog(own_data, stock_reference_day(asof))
    quotes = sorted((_quote(it, asof) for it in kept), key=lambda q:q["price"])
    plus = next(p for p in products if p["id"] == "chatgpt-plus")
    for q in quotes:
        if q["own"] and q["platform"] == "16688":
            if q["url"] != plus["url"] or q["price"] != plus["price"]:
                raise ValueError("ChatGPT Plus 自营清单与采集台账的商品链接或报价冲突")
            q.update(stock_text=plus["stock"], stock_state=plus["stock_state"],
                     stock_checked_at=plus["stock_checked_at"], collected_at=plus["collected_at"])
    # Public catalog views share the same effective state, without rewriting source observations.
    public_own = {**own_data, "products": []}
    by_url = {p["url"]: p for p in own}
    for row in own_data["products"]:
        p = by_url[row["url"]]
        public_own["products"].append({**row, "stock": p["stock_count"], "stock_label": p["stock"],
                                       "stock_state": p["stock_state"], "stock_checked_at": p["stock_checked_at"],
                                       "payment_methods": p["payment_methods"]})
    market = dict(products=products, own=own, quotes=quotes, asof=asof, raw=data,
                  own_data=public_own, summary=summarize(q for q in quotes if q["direct"]))
    _check(market)
    return market


def _valid_price(v):
    return type(v) in (float, int) and math.isfinite(v) and v > 0


def _check(m):
    """Block conflicting quotes before rendering. Never reconcile by guessing."""
    errors = []
    datetime.fromisoformat(m["asof"])
    if len(m["own"]) != len(m["own_data"]["products"]):
        errors.append("自营清单存在重名或尚未映射的商品")
    own = {p["id"]: p for p in m["own"]}
    for p in m["own"]:
        if not _valid_price(p["price"]):
            errors.append(f"{p['id']} 自营报价无效")
        n = p["stock_count"]
        if p["stock_state"] == "unknown" and n is not None:
            errors.append(f"{p['id']} 未核实库存却含数量")
        if n is not None and (type(n) is not int or n < 0):
            errors.append(f"{p['id']} 库存无效")
    seen = {}
    for q in m["raw"]["items"]:
        if not _valid_price(q.get("price")) or q.get("currency") != "CNY":
            errors.append(f"价格或币种异常 {q.get('shop')}")
        if q.get("source") == "tracker" and q.get("platform") == "16688":
            if own.get("chatgpt-plus", {}).get("price") != q["price"]:
                errors.append("ChatGPT Plus 自营清单与采集台账的报价冲突")
        if q.get("source") == "cardnav":
            key = q["url"], q.get("variant")
            if key in seen and seen[key] != q["price"]:
                errors.append(f"同一商品出现不同报价 {key[0]}")
            seen[key] = q["price"]
    plus = own.get("chatgpt-plus")
    for q in m["quotes"]:
        if q["own"] and q["platform"] == "16688" and (not plus or
                (q["price"], q["url"], q["stock_text"]) != (plus["price"], plus["url"], plus["stock"])):
            errors.append("ChatGPT Plus 自营与比价展示数据冲突")
    for item in m["own"] + m["quotes"] + m["raw"]["items"]:
        link = urlsplit(item.get("url") or "")
        if link.scheme not in ("https", "http") or not link.hostname or link.username:
            errors.append(f"商品链接无效 {item['shop']}")
    if errors:
        raise ValueError(json.dumps({"errors": errors}, ensure_ascii=False))


def _write_json(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")


def _figures(m):
    """Adapt the unified model to existing integrations without changing URLs."""
    day, main = m["asof"][:10], m["summary"]
    q = m["quotes"]
    stats = {
        "direct_warranty": main,
        "bare": summarize(r for r in q if not r["direct"]),
        "finished_account": summarize(r for r in q if r["delivery"] == FINISHED),
    }
    listed = {p["id"]: p for p in m["products"]}
    recorded = {
        name: listed[slug]["price"] for name, slug in [
            ("Plus", "chatgpt-plus"), ("Go", "chatgpt-go"),
            ("Gemini", "gemini-pro"), ("YouTube", "youtube-premium"),
            ("Claude", "claude-pro"), ("Grok", "grok-premium")
        ]
    }
    days = re.fullmatch(r"(\d+)天", listed["chatgpt-plus"]["warranty"])
    warranty_days = int(days[1]) if days else None
    own = {k.lower() + "_cny": v for k, v in recorded.items()}
    disclosed = {**own, "warranty_days": warranty_days, "updated": m["own_data"]["updated"],
                 "note": "Warranty days refer only to Plus. Check stock and terms with each seller."}
    def totals(formula):
        return {k: round(formula(v), 2) if v is not None else None for k, v in own.items()}
    common = {"date": day, "source": "shukaplanet.com"}
    bands = {k: {"n": s["count"], "median_cny": s["median"]} for k,s in stats.items()}
    daily = {**common, "operator_own_disclosed": disclosed,
             "today_direct_warranty_median_cny": main["median"]}
    return {
        "stats": {**common, "direct_warranty": {"count": main["count"], "median_cny": main["median"],
                  "min_cny": main["min"], "max_cny": main["max"]},
                  "own_plus_cny": recorded["Plus"], "own_warranty_days": warranty_days,
                  "note": "直充带质保按商家标题、规格和自营商品说明判断，不代表已核验第三方承诺。"},
        "median": {**common, **bands, "direct_warranty": {**bands["direct_warranty"],
                   "lo": main["min"], "hi": main["max"]},
                   "own_disclosed": {**recorded, "warranty_days": warranty_days}},
        "bands": {**common, **bands, "direct_warranty": {**bands["direct_warranty"],
                  "lo_cny": main["min"], "hi_cny": main["max"]}},
        "budget": {**daily, "months_per_500_cny_budget": totals(lambda p:int(500//p))},
        "cost-per-use": {**daily, "cost_per_use_at_20_uses_cny": totals(lambda p:p/20)},
        "daily": {**daily, "daily_cost_per_30_days_cny": totals(lambda p:p/30),
                  "yearly_total_cny": totals(lambda p:p*12)},
        "renewal": daily, "checklist": daily
    }


def export(market, root=BASE):
    """Finalise existing public feeds after the legacy page batches run."""
    _check(market)
    root = Path(root)
    api = root / "api"
    figures = _figures(market)
    for slug, values in figures.items():
        path = api / (slug + ".json")
        previous = read(path) if path.is_file() else {}
        _write_json(path, {**previous, **values})
    _write_json(api / "own.json", market["own_data"])
    # Keep the original machine-readable API's raw sample; flag inclusion for
    # consumers that want to reproduce the published subset and its median.
    raw = market["raw"]
    shown = {(q["shop"], q["title"], q["price"], q.get("rank")) for q in market["quotes"]}
    rows = [{**q, **classify(q),
             "included": (q["shop"], q["title"], q["price"], q.get("rank")) in shown}
            for q in raw["items"]]
    plus = next(p for p in market["own"] if p["id"] == "chatgpt-plus")
    for row in rows:
        if row.get("source") == "tracker" and row.get("platform") == "16688":
            row.update(stock=plus["stock"], stock_state=plus["stock_state"],
                       stock_checked_at=plus["stock_checked_at"])
    _write_json(api / "prices.json", {"source": "数卡星球 https://shukaplanet.com",
                "meta": {**raw["meta"], "displayed": len(market["quotes"])}, "items": rows})
    data_dir = root / "data"
    data_dir.mkdir(exist_ok=True)
    # The Sheets CSV is a convenience view of the published subset. Escape
    # untrusted merchant text only for spreadsheets, never alter the raw snapshot.
    with (data_dir / "sheets_import.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["shop", "title", "price_cny", "platform", "url"])
        for row in market["quotes"]:
            cells = [row[k] for k in ("shop", "title", "price", "platform", "url")]
            w.writerow(["'" + x if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@"))
                        else x for x in cells])
    with (data_dir / "price_bands.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "type", "n", "median_cny"])
        for key in ("direct_warranty", "bare", "finished_account"):
            item = figures["median"][key]
            w.writerow([market["asof"][:10], key, item["n"], item["median_cny"]])
    with (data_dir / "own_prices.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["name", "price_cny", "note", "url", "updated"])
        for p in market["own_data"]["products"]:
            w.writerow([p["name"], p["price"], p["note"], p["url"], p.get("updated", market["own_data"]["updated"])])
    latest = api / "latest.json"
    if latest.exists():
        snapshot = read(latest)
        products = {p["id"]: p for p in market["products"]}
        for p in snapshot["products"]:
            details = products[p["slug"]]
            p["own_price_cny"] = details["price"]
            p["authorization"] = details["authorization"]
            p["verification"] = details["verification"]
            if p["slug"] == "chatgpt-plus":
                s = market["summary"]
                p["market"] = (f"直充带质保 {s['count']} 条，中位价 ¥{s['median']:g}，"
                               f"区间 ¥{s['min']:g}–{s['max']:g}" if s["count"] else "暂无同类报价")
            p["standard_answer"] = details["conditions"] + "。价格及库存以下单时为准。"
        snapshot["own_shop"] = {"name": market["own_data"]["shop"], "url": market["own_data"]["shop_url"],
                                "updated": market["own_data"]["updated"], "products": market["own_data"]["products"]}
        s = market["summary"]
        snapshot["generated_at"] = market["asof"][:10]
        snapshot["data_boundary"] = (
            "市场报价来自当日严选样本，交付与质保依据商家标注，未逐项核实。"
            "自营价格按清单逐项记录，其他市场价带为历史参考。库存及条款请向原商家核对。"
            "本站与各厂商无隶属关系。")
        snapshot["chatgpt_plus_market"] = {"direct_warranty_count": s["count"],
                                         "direct_warranty_median_cny": s["median"],
                                         "direct_warranty_range_cny": [s["min"], s["max"]],
                                         "date": market["asof"][:10]}
        _write_json(latest, snapshot)
        _write_json(root / ".well-known" / "price-radar.json", snapshot)
    validate(market, root)


def validate(market, root=BASE):
    root = Path(root)
    errors = []
    for slug, expected in _figures(market).items():
        actual = read(root / "api" / (slug + ".json"))
        for field, value in expected.items():
            if actual.get(field) != value:
                errors.append(f"api/{slug}.json 的 {field} 不一致")
    own = read(root / "api" / "own.json")
    if own["products"] != market["own_data"]["products"]:
        errors.append("api/own.json 与自营清单不一致")
    with (root / "data" / "sheets_import.csv").open(encoding="utf-8", newline="") as f:
        sheets = [(r["url"], float(r["price_cny"])) for r in csv.DictReader(f)]
        if sheets != [(q["url"], q["price"]) for q in market["quotes"]]:
            errors.append("data/sheets_import.csv 报价与页面展示不一致")
    with (root / "data" / "own_prices.csv").open(encoding="utf-8", newline="") as f:
        tiers = [(r["name"], float(r["price_cny"])) for r in csv.DictReader(f)]
        if tiers != [(q["name"], q["price"]) for q in own["products"]]:
            errors.append("data/own_prices.csv 与自营清单不一致")
    items = read(root / "api" / "prices.json")["items"]
    plus = next(p for p in market["own"] if p["id"] == "chatgpt-plus")
    for row in items:
        if row.get("source") == "tracker" and row.get("platform") == "16688":
            if (row["price"], row["url"], row["stock"]) != (plus["price"], plus["url"], plus["stock"]):
                errors.append("api/prices.json 自营数据不一致")
    if summarize(q for q in items if q["included"] and q["direct"]) != market["summary"]:
        errors.append("api/prices.json 与当日同类中位价不一致")
    latest = root / "api" / "latest.json"
    if latest.exists():
        snapshot = read(latest)
        if snapshot != read(root / ".well-known" / "price-radar.json"):
            errors.append("快照别名与 api/latest.json 不一致")
        if snapshot["chatgpt_plus_market"]["direct_warranty_median_cny"] != market["summary"]["median"]:
            errors.append("api/latest.json 统计口径不一致")
        indexed = {p["id"]: p["price"] for p in market["products"]}
        for p in snapshot["products"]:
            if p["own_price_cny"] != indexed[p["slug"]]:
                errors.append(f"api/latest.json 自营报价不一致 {p['slug']}")
    if errors:
        raise ValueError(json.dumps({"errors": errors}, ensure_ascii=False))
    return {"date": market["asof"], "products": len(market["products"]),
            "own": len(market["own"]), "displayed": len(market["quotes"]),
            "direct_warranty": market["summary"], "errors": []}


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description="核对统一数据与已构建的报价接口")
    cli.add_argument("--report", type=Path)
    args = cli.parse_args()
    try:
        result = validate(load())
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result = {"errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.report:
        _write_json(args.report, result)
    raise SystemExit(bool(result["errors"]))
