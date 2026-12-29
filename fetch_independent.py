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

import analytics

BASE = pathlib.Path(__file__).parent
SITES = [
    ("瑶瑶ai训练师", "https://kw.yaoyao.chat/"),
    ("奶糖小店", "https://getai.trade/"),
    # 首页无价、商品页有价的改抓商品页(2026-12-30 AA线实访)
    ("GETGPT Pro", "https://getgpt.pro/chatgpt-plus"),
    ("Ai66", "https://ai66.org/"),
    ("Pay2GPT", "https://pay2gpt.com/"),
    ("GetVIP", "https://getvip.pro/chatgpt-plus"),
    ("考拉Plus", "https://pluskoala.com/"),
    ("星桥订阅", "https://xingqiaosub.com/"),
    ("PayForGPT", "https://payforgpt.com/"),
    ("AIXiamo", "https://aixiamo.com/"),
    # 2026-12-30 AA线扩站:逐站实访 robots 放行+公开页真价+原文可判定
    ("HuolalaAI", "https://huolalaopenai.com/"),
    ("OKSub", "https://oksub.net/"),
    ("华夏代充", "https://bywpt.cn/"),
    ("12GPT", "https://12gpt.com/"),
    ("Plus宇宙", "https://www.pluscosmo.com/"),
    ("GPTPro Shop", "https://gptpro.shop/"),
    ("小羊Plus", "https://xiaoyangplus.com/"),
    ("欧安AI充值", "https://oachong.com/"),
    ("CGPTPLUS", "https://cgptplus.com/"),
    ("ProdClub", "https://prodclub.ai/chatgpt-plus"),
    ("时差商店", "https://www.shichangstore.com/chatgpt-daichong/"),
    ("GPT20X", "https://gpt20x.com/chatgpt-plus"),
    ("2013AI代充网", "https://chatgpt.2013ai.com/"),
    # 2026-12-30 AC线 SPA 核查:首页原文有价,此前因小写 plus/半价语境漏抓
    ("扣德斯AI", "https://czdy.codexplus.vip/"),
    ("码核AI", "https://cwxaichong.com/"),
]
# 目录 API 站(2026-12-30 AC线逐站核 robots):只接 robots 明示放行、
# 公开只读、无需登录的目录接口。GOAIPlus robots: Allow: /api/catalog$。
API_SITES = [
    ("GOAIPlus", "https://goaiplus.shop/product/chatgpt",
     "https://goaiplus.shop/api/catalog"),
]
# 已移除(2026-12-30 AA线):AIchongzhi 与 Ai66 价格线全同(Plus178/Pro880)疑似镜像;
# 合租俱乐部 ¥96 实为 Google One 拼车假阳性;苏哲AI 403、秒冲ai/AITopUp/
# AccountShare 首页与 sitemap 商品页均无公开价,零产出不占样本数。
EXCLUDE = ("成品号", "Codex", "额度", "Go ", "Go¥", "Go ¥")
# Plus 专属排除:其他产品线(Gemini/Grok/Google AI Plus)的 Plus 字样、
# 优惠金额(立减¥100)与官方价折合数都不是 Plus 售价。只对 plus 生效,
# 否则会误杀 gemini/grok 本身的提取。
EXCLUDE_PLUS = ("Google", "Gemini", "Grok", "拼车", "立减", "折合", "券后", "半价")
# Plus 备选原文规则:商家 FAQ 明写「正规质保月卡（¥X）」且同段与半价款
# 对照(码核AI),主规则会被前面的半价 ¥ 挡住;只认这一明确措辞。
PLUS_ALT = re.compile(r"正规质保月卡[（(][¥￥]\s?(\d{2,4}(?:\.\d+)?)[）)]")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ShukaPlanetPriceCheck/1.0; +https://shukaplanet.com/)"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def plus_count(merchants):
    """Plus 报价条数,镜像站原文相同只计一次(与 fetch_prices 口径一致)。"""
    seen, count = set(), 0
    for m in merchants:
        for o in m.get("offers", {}).get("plus", []):
            ctx = o.get("context") or ""
            if ctx and ctx in seen:
                continue
            seen.add(ctx)
            count += 1
    return count


def should_keep_old(new_count, old_data, now):
    """样本塌陷守卫:旧快照未过期(48h)且本轮 Plus 条数明显塌陷时保留旧快照。

    CI 网络抖动抓差一轮,不许把好样本冲掉;旧快照已过期则用新数据
    (哪怕少,新鲜优先,过期退出由 fetch_prices 的 48h 门负责)。
    """
    if not old_data:
        return False
    try:
        generated = datetime.strptime(
            old_data["generated_at"], "%Y-%m-%d %H:%M").replace(
                tzinfo=timezone(timedelta(hours=8)))
    except Exception:
        return False
    if now - generated > timedelta(hours=48):
        return False
    old_count = plus_count(old_data.get("merchants", []))
    return old_count >= 8 and new_count < max(8, old_count * 0.6)


PRODUCTS = {
    "plus": (r"(ChatGPT Plus|Plus)", 80, 220),
    "claude": (r"(Claude Pro|Claude)", 80, 350),
    "gemini": (r"(Gemini Pro|Gemini Advanced|Gemini)", 60, 350),
    "grok": (r"(SuperGrok|Grok Premium|Grok Plus|Grok)", 30, 450),
}


def extract(html, product="plus"):
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    kw, lo, hi = PRODUCTS[product]
    hits, seen = [], set()
    # IGNORECASE:商家页有小写「官网plus全部功能…¥180」写法(扣德斯AI)
    for m in re.finditer(kw + r"[^¥￥]{0,60}?[¥￥]\s?(\d{2,4}(?:\.\d+)?)",
                         text, flags=re.I):
        price = float(m.group(2))
        ctx = text[max(0, m.start() - 40):m.end() + 40]
        # 宽窗口供交付模式分层判定（直充/质保承诺常写在价格上方几行，
        # 窄窗口截不到）；排除词判定仍用窄窗口/seg，不因扩窗误杀真价。
        ctx_wide = text[max(0, m.start() - 220):m.end() + 220]
        if not lo <= price <= hi or any(x in ctx for x in EXCLUDE):
            continue
        # 只查关键词前15字到价格后4字:排除词在更远处(如真价后面跟的
        # 「立减」横幅)不该误杀真价本身。
        seg = text[max(0, m.start() - 15):m.end() + 4]
        if product == "plus" and any(x in seg for x in EXCLUDE_PLUS):
            continue
        if price in seen:
            continue
        seen.add(price)
        hits.append({"price_cny": price, "context": ctx.strip(),
                     "context_wide": ctx_wide.strip()})
    if product == "plus" and not hits:
        for m in PLUS_ALT.finditer(text):
            price = float(m.group(1))
            if lo <= price <= hi and price not in seen:
                seen.add(price)
                ctx = text[max(0, m.start() - 40):m.end() + 40]
                ctx_wide = text[max(0, m.start() - 220):m.end() + 220]
                hits.append({"price_cny": price, "context": ctx.strip(),
                             "context_wide": ctx_wide.strip()})
    return hits[:4]


def parse_goaiplus(data):
    """GOAIPlus /api/catalog(robots 明示放行) → offers。

    只取 listed+enabled+未归档的套餐;成品号产品跳过(与页面提取同口径);
    context 由接口原文段拼成,保留模式/质保可判定信息。
    """
    products = {p["id"]: p for p in data.get("products", [])}
    offers = {k: [] for k in PRODUCTS}
    for plan in data.get("plans", []):
        if not (plan.get("listed") and plan.get("enabled")
                and not plan.get("archived")):
            continue
        prod = products.get(plan.get("product_id"), {})
        if not prod.get("visible") or "成品" in prod.get("name", ""):
            continue
        name = plan.get("name", "")
        price = plan.get("price_cents", 0) / 100
        if "Plus" in name and 80 <= price <= 220:
            key = "plus"
        elif prod.get("id") == "gemini" and 60 <= price <= 350:
            key = "gemini"
        elif prod.get("id") == "claude" and 80 <= price <= 350:
            key = "claude"
        elif prod.get("id") == "grok" and 30 <= price <= 450:
            key = "grok"
        else:
            continue
        if any(o["price_cny"] == price for o in offers[key]):
            continue
        ctx = (f"{prod.get('name','')} {name} ¥{price:g} "
               f"{prod.get('method','')} {'/'.join(prod.get('homeLabels', []))}"
               "（商家目录接口 /api/catalog）").strip()
        offers[key].append({"price_cny": price, "context": ctx,
                            "context_wide": ctx})
    return offers


def main():
    now = datetime.now(timezone(timedelta(hours=8)))
    merchants = []
    for name, url in SITES:
        try:
            status, html = fetch(url)
            merchants.append({"name": name, "url": url, "status": status,
                              "offers": {k: extract(html, k) for k in PRODUCTS}})
        except Exception as e:  # 如实记录,不绕过
            merchants.append({"name": name, "url": url, "error": str(e)[:80],
                              "offers": {}})
        time.sleep(1)
    for name, url, api_url in API_SITES:
        try:
            status, body = fetch(api_url)
            merchants.append({"name": name, "url": url, "status": status,
                              "offers": parse_goaiplus(json.loads(body))})
        except Exception as e:  # 如实记录,不绕过
            merchants.append({"name": name, "url": url, "error": str(e)[:80],
                              "offers": {}})
        time.sleep(1)
    # 塌陷守卫:本轮抓差且旧快照未过期,保留旧快照不覆盖,退出码 1 让 CI 标红该步
    # (workflow 该步 continue-on-error,主抓价继续用旧快照)。
    old_path = BASE / "data/independent-merchants.json"
    old_data = None
    if old_path.is_file():
        try:
            old_data = json.loads(old_path.read_text(encoding="utf-8"))
        except Exception:
            old_data = None
    if should_keep_old(plus_count(merchants), old_data, now):
        print(f"WARN: 本轮 Plus 报价 {plus_count(merchants)} 条明显塌陷,"
              f"保留未过期旧快照 {old_data['generated_at']} 不覆盖。")
        raise SystemExit(1)
    data = {"generated_at": now.strftime("%Y-%m-%d %H:%M"), "timezone": "Asia/Shanghai",
            "products": list(PRODUCTS),
            "method": "公开页面直爬,原文片段保留供核验;价格以下单页为准",
            "merchants": merchants}
    (BASE / "data/independent-merchants.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (BASE / "api/independent-merchants.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    labels = {"plus": "ChatGPT Plus", "claude": "Claude Pro",
              "gemini": "Gemini Pro", "grok": "Grok"}
    sections, total = "", 0
    for key, label in labels.items():
        rows = sorted((o["price_cny"], m["name"], m["url"], o["context"])
                      for m in merchants for o in m["offers"].get(key, []))
        total += len(rows)
        trs = "".join(
            f'<tr><td>¥{pr:g}</td><td><a href="{u}" rel="nofollow noopener" target="_blank">{n}</a></td>'
            f'<td><small>{c}</small></td></tr>' for pr, n, u, c in rows)
        sections += (f"<h2>{label} 月付（{len(rows)}条）</h2>"
                     "<table><thead><tr><th>月付价</th><th>商家</th><th>页面原文片段</th></tr></thead>"
                     f"<tbody>{trs}</tbody></table>")
    failed = [m["name"] for m in merchants if not any(m["offers"].values())]
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>独立站商家 AI 订阅报价直爬表（{total}条）- 数卡星球</title>
<meta name="description" content="数卡星球直爬{len(merchants)}家独立站商家公开页面，整理ChatGPT Plus/Claude/Gemini/Grok月付报价与原文片段，聚合比价站不收录的独立站样本，{data['generated_at']}采集。">
<link rel="canonical" href="https://shukaplanet.com/merchants/independent/">
<link rel="stylesheet" href="/assets/market-v5.css"></head><body><main class="wrap">
<h1>独立站商家 AI 订阅报价（直爬公开页）</h1>
<p>聚合比价站不收录独立自建卡网，这批报价由数卡星球直接爬取商家公开页面整理，
采集时间 {data['generated_at']}（北京时间）。每条保留原文片段供核验，价格、质保与库存以下单页为准；
本站自营价不在此表内，见<a href="/products/chatgpt-plus/">Plus 商品页</a>。</p>
{sections}
<p>本轮未抓到任何月付报价的商家：{'、'.join(failed) if failed else '无'}（页面未公开标价或提取规则未命中，如实记录）。
机器可读数据：<a href="/api/independent-merchants.json">/api/independent-merchants.json</a>。
<a href="/merchants/">商家报价档案</a> · <a href="/">数卡星球首页</a></p>
</main><script defer src="/assets/market-v5.js"></script></body></html>"""
    # 与全站一致注入统计标记,否则 CI 安全门(test_checked_in_pages)会拦下整轮更新
    page = analytics.inject(page)
    out = BASE / "merchants/independent"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"商家 {len(merchants)} 家,报价 {total} 条,未抓到 {len(failed)} 家")


if __name__ == "__main__":
    main()
