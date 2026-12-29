#!/usr/bin/env python3
"""商家 catalog feed 接入器原型(AE线):拉取+校验+去重+入池干跑。

背景:AC线实证 goaiplus/lufeiai 等商家在 robots 明示放行目录 API,
主动要被聚合。本模块给「商家提供 catalog feed」入驻通道做接入侧:
商家按 /merchant/ 公布的规格提供只读 JSON feed,我们拉取后逐行校验,
与比价池按商品级 URL 去重,只产出干跑报告,不直接写池(入池须人工核验)。

支持两种 feed 形状:
  1. 本站规格:{"shop":..,"items":[{product,price,currency,stock,url,
     updated_at,warranty,mode}]} 或 items 数组本身(与 feed-check 自检页同字段)。
  2. 商家目录 API 形状(如 goaiplus /api/catalog 的 products+plans):
     复用 fetch_independent.parse_goaiplus 适配,商品级 URL 由商家在
     提交时声明(product_url),不猜。

校验口径与 merchant/feed-check/feedcheck.js 对齐:必填字段、占位价区间、
https 商品级链接、重复行、updated_at 新鲜度(超24h提醒、超72h报错)、
质保未注明提醒;另加:mode 须在公布口径内、url 与 feed 同域(防冒充他人
商品页)、currency 只收 CNY(外币换算=假精度,AC线口径)、robots 须明示
放行 feed 路径(未明示=不拉,禁区不绕)。

用法:
  python3 tools/merchant_feed.py --url https://example.com/api/catalog \
      --shop 商家名 --product-url https://example.com/product/chatgpt
  python3 tools/merchant_feed.py --file feed.json --shop 商家名
输出 JSON 干跑报告:accepted / rejected(逐行原因) / duplicates(与池重复)。
"""
import argparse
import json
import pathlib
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

MODES = ("直充带质保", "直充无质保", "成品号", "共享/合租", "资格型", "规格未知")
PRICE_MIN, PRICE_MAX = 1, 100000
FRESH_WARN_H, FRESH_FAIL_H = 24, 72
UA = ("Mozilla/5.0 (compatible; ShukaPlanetPriceCheck/1.0; "
      "+https://shukaplanet.com/merchant/)")


def fetch_text(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def robots_allows(feed_url, fetch=fetch_text):
    """robots 是否明示放行 feed 路径。返回 (allowed, evidence)。

    只认显式 Allow 命中且无更长 Disallow 覆盖;robots 取不到/无规则
    一律 False(商家主动入驻通道,未明示不拉)。
    """
    p = urllib.parse.urlparse(feed_url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        status, text = fetch(robots_url)
    except Exception as e:
        return False, f"robots 取不到: {e}"
    if status != 200:
        return False, f"robots HTTP {status}"
    path = p.path or "/"
    best_allow = best_disallow = -1
    evidence = ""
    in_star = False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [s.strip() for s in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            in_star = val == "*"
        elif in_star and key in ("allow", "disallow") and val:
            pat = val.rstrip("$")
            if path.startswith(pat) or (val.endswith("$") and path == pat):
                if key == "allow" and len(val) > best_allow:
                    best_allow, evidence = len(val), f"Allow: {val}"
                elif key == "disallow":
                    best_disallow = max(best_disallow, len(val))
    if best_allow >= 0 and best_allow >= best_disallow:
        return True, evidence
    return False, "robots 未明示放行该路径"


def parse_dt(s):
    if not s:
        return None
    s = str(s).strip().replace("Z", "+00:00")
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone(timedelta(hours=8)))
    return d


def normalize(data, shop, product_url=""):
    """两种形状 → 统一行列表。返回 (rows, shape)。"""
    if isinstance(data, dict) and "plans" in data and "products" in data:
        import fetch_independent as fi
        offers = fi.parse_goaiplus(data)
        rows = []
        for key, lst in offers.items():
            for o in lst:
                ctx = o.get("context", "")
                mode = "直充带质保" if "质保" in ctx else "规格未知"
                warranty = next((seg.split("（")[0]
                                 for seg in ctx.replace("/", " ").split()
                                 if "质保" in seg), "")
                rows.append({
                    "shop": shop, "product": ctx, "price": o["price_cny"],
                    "currency": "CNY", "stock": None, "url": product_url,
                    "updated_at": "", "warranty": warranty,
                    "mode": mode, "source": "商家feed(目录API)",
                })
        return rows, "catalog-api"
    items = data if isinstance(data, list) else (data or {}).get("items")
    if not isinstance(items, list):
        raise ValueError("JSON 需为数组、含 items 数组的对象,或 products+plans 目录形状")
    rows = []
    for r in items:
        r = r or {}
        rows.append({
            "shop": r.get("shop") or shop,
            "product": r.get("product") or r.get("title") or r.get("variant") or "",
            "price": r.get("price"),
            "currency": r.get("currency") or "CNY",
            "stock": r.get("stock"),
            "url": r.get("url") or "",
            "updated_at": r.get("updated_at") or r.get("refreshed") or "",
            "warranty": r.get("warranty") or "",
            "mode": r.get("mode") or "",
            "source": "商家feed",
        })
    return rows, "shuka-spec"


def validate(rows, feed_host="", now=None):
    """逐行校验。返回 (accepted, rejected);accepted 行带 warnings。"""
    now = now or datetime.now(timezone(timedelta(hours=8)))
    accepted, rejected, seen = [], [], set()
    for i, r in enumerate(rows):
        errors, warnings = [], []
        if not str(r["product"]).strip():
            errors.append("缺 product")
        price = r["price"]
        if isinstance(price, bool) or price is None or str(price) == "":
            errors.append(f"price 非数字: {price!r}")
            price = None
        else:
            try:
                price = float(price)
            except (TypeError, ValueError):
                errors.append(f"price 非数字: {price!r}")
                price = None
        if price is not None and not (PRICE_MIN < price <= PRICE_MAX):
            errors.append(f"price={price:g} 超出合理区间(疑似占位价/单位错误)")
        if r["currency"] != "CNY":
            errors.append(f"currency={r['currency']} 非 CNY,不换算入池")
        url = str(r["url"]).strip()
        if not url.startswith("https://"):
            errors.append("url 缺失或非 https 商品级链接")
        elif feed_host and urllib.parse.urlparse(url).netloc != feed_host:
            errors.append("url 与 feed 不同域(防冒充他人商品页/平台镜像重复入池)")
        if r["mode"] and r["mode"] not in MODES:
            errors.append(f"mode={r['mode']} 不在公布口径 {MODES}")
        if not r["mode"]:
            warnings.append("mode 未注明,按规格未知展示")
        if not str(r["warranty"]).strip():
            warnings.append("质保未注明")
        if r["stock"] in (0, "0"):
            warnings.append("库存为 0,入池将按缺货剔除")
        dt = parse_dt(r["updated_at"])
        if r["updated_at"] and dt is None:
            errors.append(f"updated_at 无法解析: {r['updated_at']}")
        elif dt is not None:
            age_h = (now - dt).total_seconds() / 3600
            if age_h > FRESH_FAIL_H:
                errors.append(f"updated_at 已 {age_h:.0f}h 未更新(>{FRESH_FAIL_H}h 下线口径)")
            elif age_h > FRESH_WARN_H:
                warnings.append(f"updated_at 已 {age_h:.0f}h 未更新")
        key = (r["shop"], url, str(r["product"]).strip(), price)
        if key in seen:
            errors.append("feed 内重复行")
        seen.add(key)
        row = dict(r, price=price, warnings=warnings)
        (rejected if errors else accepted).append(
            dict(row, line=i, errors=errors) if errors else row)
    return accepted, rejected


def dedupe_against_pool(accepted, pool_items):
    """与比价池按商品级 URL 去重。返回 (fresh, duplicates)。"""
    pool_urls = {(it.get("url") or "").rstrip("/") for it in pool_items}
    fresh, dups = [], []
    for r in accepted:
        if str(r["url"]).rstrip("/") in pool_urls:
            dups.append(dict(r, duplicate_of="pool-url"))
        else:
            fresh.append(r)
    return fresh, dups


def dry_run(data, shop, product_url="", feed_url="", pool_items=(),
            check_robots=True, fetch=fetch_text, now=None):
    report = {"shop": shop, "feed_url": feed_url, "dry_run": True,
              "note": "干跑不写池;入池须人工核验 feed 与公开商品页一致"}
    if feed_url and check_robots:
        allowed, evidence = robots_allows(feed_url, fetch=fetch)
        report["robots"] = {"allowed": allowed, "evidence": evidence}
        if not allowed:
            report.update(accepted=[], rejected=[], duplicates=[],
                          blocked="robots 未明示放行,不拉取不入池")
            return report
    rows, shape = normalize(data, shop, product_url)
    report["shape"] = shape
    feed_host = urllib.parse.urlparse(feed_url).netloc if feed_url else ""
    accepted, rejected = validate(rows, feed_host=feed_host, now=now)
    fresh, dups = dedupe_against_pool(accepted, pool_items)
    report.update(accepted=fresh, rejected=rejected, duplicates=dups,
                  counts={"rows": len(rows), "accepted": len(fresh),
                          "rejected": len(rejected), "duplicates": len(dups)})
    return report


def main():
    ap = argparse.ArgumentParser(description="商家 catalog feed 接入干跑")
    ap.add_argument("--url", help="feed URL(须 robots 明示放行)")
    ap.add_argument("--file", help="本地 feed JSON 文件(离线干跑)")
    ap.add_argument("--shop", required=True)
    ap.add_argument("--product-url", default="",
                    help="目录 API 形状时商家声明的商品级 URL")
    ap.add_argument("--pool", default=str(BASE / "api/prices.json"))
    ap.add_argument("--skip-robots", action="store_true",
                    help="仅离线调试;正式接入不得跳过")
    a = ap.parse_args()
    pool_items = []
    if pathlib.Path(a.pool).is_file():
        pool_items = json.loads(pathlib.Path(a.pool).read_text(
            encoding="utf-8")).get("items", [])
    if a.url:
        allowed, evidence = robots_allows(a.url)
        if not allowed and not a.skip_robots:
            print(json.dumps({"blocked": evidence}, ensure_ascii=False, indent=1))
            return 1
        _, body = fetch_text(a.url)
        data = json.loads(body)
        report = dry_run(data, a.shop, a.product_url, feed_url=a.url,
                         pool_items=pool_items, check_robots=False)
        report["robots"] = {"allowed": allowed, "evidence": evidence}
    elif a.file:
        data = json.loads(pathlib.Path(a.file).read_text(encoding="utf-8"))
        report = dry_run(data, a.shop, a.product_url, pool_items=pool_items,
                         check_robots=False)
    else:
        ap.error("--url 与 --file 至少给一个")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
