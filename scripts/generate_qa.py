#!/usr/bin/env python3
"""Generate data-driven Q&A pages from shukaplanet.com/api/prices.json.

Usage: python3 scripts/generate_qa.py [--input prices.json]
No third-party deps. Re-runnable; output qa/README.md + qa/*.md + data/qa-summary.json.
Only verifiable facts from the feed are written; warranty/stock are merchant-stated.
"""
import argparse, gzip, http.client, json, re, statistics, subprocess, sys, urllib.request
from collections import Counter
from pathlib import Path

API = "https://shukaplanet.com/api/prices.json"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import independent_layers  # noqa: E402  独立站样本分层（AD 线，与价格报告同口径）

def load(path):
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    local = ROOT / "api" / "prices.json"
    if local.is_file():
        # Pipeline mode: build_static just regenerated this file; fresher than
        # the live site and immune to the urllib truncation seen via some proxies.
        return json.loads(local.read_text(encoding="utf-8"))
    last = None
    for _ in range(3):
        req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0 (shuka-price-qa generator)",
                                                    "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return json.loads(body.decode("utf-8"))
        except (http.client.IncompleteRead, json.JSONDecodeError, OSError) as e:
            last = e
    # Fallback: curl (some proxy paths truncate urllib reads; curl is reliable here)
    out = subprocess.run(["curl", "-s", "--compressed", "--max-time", "30", "-A", "Mozilla/5.0", API],
                         capture_output=True, text=True, timeout=40)
    if out.returncode == 0 and out.stdout.strip():
        return json.loads(out.stdout)
    raise last

def warranty_days(w):
    if not w: return None
    m = re.search(r"(\d+)\s*天", str(w))
    if m: return int(m.group(1))
    if "1个月" in str(w) or "一个月" in str(w): return 30
    m = re.search(r"(\d+)\s*个月", str(w))
    if m: return int(m.group(1)) * 30
    if "24小时" in str(w): return 1
    return None

def seg(items):
    ps = sorted(i["price"] for i in items)
    if not ps: return None
    return {"count": len(ps), "min": ps[0], "median": statistics.median(ps), "max": ps[-1]}

def cheapest(items, n=3):
    return sorted(items, key=lambda i: i["price"])[:n]

def finished_tier(i):
    """成品号规格分档（仅凭标题明示词，分不了标未知，不猜）。

    背景（Q 线异常1）：成品号混着残期/半价资格/整月/多月四种规格，
    混算中位与最低价会误导。标题没明示周期的一律「规格未知」。
    """
    t = i.get("title") or ""
    if "半价" in t:
        return "半价资格"
    if re.search(r"残期|已活|挽留|日抛|剩余\s*\d+\s*天", t):
        return "残期/短周期"
    if re.search(r"[2-9]\d*\s*个月|年卡|一年", t):
        return "多月/其他周期"
    if re.search(r"一个月|整月|月卡", t):
        return "整月"
    return "规格未知"

TIER_ORDER = ["整月", "残期/短周期", "半价资格", "多月/其他周期", "规格未知"]

def fmt(v):
    return f"¥{v:g}"

ERROR_ZH = '''# AI 订阅付款报错/错误码速查（ChatGPT / Claude / Google）

> 整理：数卡星球 · 更新：__FETCHED__ · 每条附官方来源；官方口径变化时以官方页为准。本页不提供绕风控、翻墙、接码教程。
> English: [error-codes.en.md](error-codes.en.md) · 站内详解：[付款失败怎么办](https://shukaplanet.com/guide/chatgpt-payment-failed/) · [报错代码总表](https://shukaplanet.com/guide/error-codes/)

先记住三条：①别连着重试，试卡次数多了可能触发限制；②报错原文先截图（遮住卡号等个人信息）；③银行有没有这笔记录，是区分「银行拒」还是「平台拒」的第一证据。

| 报错原文 | 常见原因（官方口径） | 怎么办 | 何时该换渠道 |
|---|---|---|---|
| `Your card was declined` / `Your card has been declined` | 发卡行拦截线上/境外交易、余额不足、卡信息或账单地址错误。OpenAI 与 Anthropic 都说明：他们通常拿不到银行的具体拒付原因 | 核对卡号/有效期/CVC/账单地址；确认余额；联系发卡行放行线上与境外交易；或换一张卡 | 发卡行明确不放行、或手里没有支持境外线上支付的卡时，再考虑本人账号直充 |
| `Authentication required` / `3D Secure attempt failed` / 无法完成验证 | 银行 3DS/SCA 验证没完成：弹窗被拦、OTP/App 确认超时、发卡行未开通 3DS | 允许弹窗与跳转、关广告拦截后重试一次并完成银行验证；仍失败联系发卡行开通 3DS | 发卡行不支持 3DS 且无其他卡时 |
| `Billing address mismatch` / zip code failed validation | 账单地址与发卡行记录不一致（Claude 官方：拼写、重音符号等小差异也可能触发） | 按银行预留地址逐字填写，真实地址优先，不要编造地址 | 地址无误仍反复失败且银行确认无拦截记录时 |
| `Insufficient funds` | 余额不足，或税费让实扣高于标价 | 补足余额（留税费余量）再试 | — |
| `Region / country not supported`、卡发行地不支持 | OpenAI 要求用户与发卡行都在支持地区；Claude 要求账单地址与卡发行国一致且在支持名单内 | 先查官方支持地区名单，核对账号地区、账单地址、卡发行国三者 | 三者无法合规对齐时，不要用他人卡或伪造地址绕过 |
| `Too many subscriptions associated with this card or device` / `Device limit reached` | ChatGPT 自己的卡/设备限制，不是银行拒付：同一张卡或设备关联太多付费订阅 | 用已有合规账号的选项；认为误判走官方申诉（附报错截图、账号邮箱、购买平台与是否已扣款）。不要为腾名额先取消原订阅，取消后可能买不回来 | 申诉无果且急用时，考虑本人账号直充；不要换着账号连刷 |
| 续费失败 / `Automatic renewal failed` | 卡过期、余额不足、银行拦截自动扣款；或订阅在 Apple/Google Play 扣款却去网页改卡 | 先确认订阅在哪个平台开通（网页/App Store/Google Play），就在哪个平台更新付款方式；加新卡不等于失败续费已付清，要看账单状态 | 原平台付款方式无法恢复时，等到期降回免费版再换渠道开通，避免双重订阅 |
| 扣款了还是 Free / `Charged but subscription not activated` | 登录的不是订阅账号（Apple 隐藏邮箱常见）、App 未同步购买记录 | 核对订阅账号邮箱与登录方式；App 内恢复购买；仍不行联系官方并附收据或卡号后四位。不要重复付款 | 官方确认无法定位订阅时 |
| `Subscription already active` / 您无法购买所选的订阅内容 | 账号已有有效订阅，Plus 不能提前叠加 | 等到期降回免费版后再续；或先取消自动续订等周期结束 | —（提前买只会造成未到账争议） |
| Claude 网页付款被拒（无具体报错） | Claude 网页只收信用卡/借记卡，不收 PayPal/Venmo 等第三方支付；账单地与卡发行国不一致也会被拒 | 换信用卡/借记卡，核对账单地址与发行国；在 iOS/Android 订阅的，付款方式由 App Store/Google Play 决定 | 没有合规卡时考虑直充渠道，先核质保与凭证要求 |
| Google Play 付款被拒 / 订阅付款失败 | 付款方式被拒或余额不足可能导致订阅被取消；部分付款方式不能用于订阅 | 在 Google Play 订阅页更新主付款方式并加备用方式；去 payments.google.com 查账户提醒、完成身份/付款方式验证；银行拒付就联系银行或换方式 | 付款方式验证过不了、且订阅已被取消时，重新订阅或换渠道 |

## 官方来源（2026-12-30 实查）

- OpenAI：[Why was my credit card declined?](https://help.openai.com/en/articles/7232916-why-was-my-credit-card-declined) · [Troubleshooting Plus/Pro renewal payments](https://help.openai.com/en/articles/7242622-troubleshooting-chatgpt-plus-or-pro-renewal-payments) · [Understanding card and device limits](https://help.openai.com/en/articles/20001559-understanding-card-and-device-limits-in-chatgpt)
- Anthropic：[Why was my card declined?](https://support.claude.com/en/articles/9402418-why-was-my-card-declined) · [Paid plan billing FAQs](https://support.claude.com/en/articles/8325618-paid-plan-billing-faqs)
- Google：[Fix problems with subscriptions](https://support.google.com/googleplay/answer/9818348) · [Manage recurring payments and subscriptions](https://support.google.com/googlepay/answer/7644008)

---
利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（__OWN__）。官方渠道能付通时优先官方；实在付不了再比较直充渠道的交付类型与质保口径，不要把账号密码、验证码或 会话 交给任何商家。
'''

ERROR_EN = '''# AI Subscription Payment Error Quick Reference (ChatGPT / Claude / Google)

> Maintained by 数卡星球 (Shuka Planet) · Updated: __FETCHED__ · Every row cites official sources; official pages prevail if they change. No circumvention, VPN, or SMS-code tutorials here.
> 中文版: [error-codes.md](error-codes.md)

Three rules first: (1) do not retry repeatedly — repeated card attempts can trigger limits; (2) screenshot the exact error text (hide card numbers); (3) whether your bank has a record of the attempt is the first evidence separating a bank decline from a platform block.

| Error text | Common causes (official wording) | What to do | When to switch channel |
|---|---|---|---|
| `Your card was declined` / `Your card has been declined` | Issuing bank blocked online/international use, insufficient funds, wrong card or billing details. OpenAI and Anthropic both note they usually do not receive the bank's specific decline reason | Recheck number/expiry/CVC/billing address; confirm funds; ask your bank to allow online and international transactions; or try another card | Your bank will not allow it, or you have no card that supports international online payments — then consider own-account top-up |
| `Authentication required` / `3D Secure attempt failed` | Bank 3DS/SCA step not completed: pop-up blocked, OTP/app approval timed out, or 3DS not enabled | Allow pop-ups/redirects, disable ad blockers, retry once and complete bank approval; if it still fails, ask your bank to enable 3DS | Your bank does not support 3DS and you have no other card |
| `Billing address mismatch` / zip code failed validation | Billing address differs from bank records (Claude: even spelling or accent differences can trigger a decline) | Enter the address exactly as on file with your bank; use a real address, never fabricate one | Address is correct, failures repeat, and your bank has no decline record |
| `Insufficient funds` | Balance too low, or taxes make the charge higher than the list price | Top up with headroom for taxes, then retry | — |
| `Region / country not supported`, unsupported card issuance | OpenAI requires both you and your card issuer to be in a supported region; Claude requires billing address and card origin country to match and be supported | Check the official supported-regions list; align account region, billing address, and card issuance country | They cannot be aligned compliantly — do not use someone else's card or a fake address |
| `Too many subscriptions associated with this card or device` / `Device limit reached` | ChatGPT's own card/device limit, not a bank decline: too many paid subscriptions on one card or device | Use options on an existing permitted account; if you believe it is wrong, appeal to Support with the warning screenshot, account email, purchase platform, and whether you were charged. Do not cancel an existing subscription to free a slot — you may not be able to buy it back | Appeal fails and you need access urgently — consider own-account top-up; do not cycle through accounts |
| Renewal failed / `Automatic renewal failed` | Expired card, insufficient funds, bank blocked recurring charge; or the subscription bills via Apple/Google Play while you updated the card on the web | Confirm which platform bills you (web/App Store/Google Play) and update payment there; adding a new card does not prove a failed renewal was paid — check invoice status | The original platform payment cannot be restored — wait until the plan drops to Free, then resubscribe via another channel to avoid double billing |
| Charged but still on Free plan | Signed in to a different account than the subscribed one (Apple Hide My Email is a common cause), or the app has not synced the purchase | Verify the subscription account email and sign-in method; restore purchases in the app; otherwise contact support with the receipt or card last four digits. Do not pay again | Support cannot locate the subscription |
| `Subscription already active` / cannot purchase the selected subscription | An active subscription already exists; Plus cannot be stacked in advance | Wait until it expires back to Free, or cancel auto-renew and wait out the cycle | — (buying early only creates activation disputes) |
| Claude web payment declined (no specific error) | Claude web accepts credit/debit cards only, not PayPal/Venmo; billing location must match card origin country | Use a credit/debit card and align billing address with issuance country; iOS/Android subscriptions follow App Store/Google Play payment options | No compliant card available — compare top-up channels by delivery type and warranty first |
| Google Play payment declined / subscription payment failed | A declined or underfunded payment method can cancel the subscription; some methods cannot be used for subscriptions | Update the primary payment method in Google Play subscriptions and add a backup; check alerts and complete identity/payment verification at payments.google.com; if the bank is declining, contact the bank or switch methods | Verification cannot be completed and the subscription was cancelled — resubscribe or switch channel |

## Official sources (checked 2026-12-30)

- OpenAI: [Why was my credit card declined?](https://help.openai.com/en/articles/7232916-why-was-my-credit-card-declined) · [Troubleshooting Plus/Pro renewal payments](https://help.openai.com/en/articles/7242622-troubleshooting-chatgpt-plus-or-pro-renewal-payments) · [Understanding card and device limits](https://help.openai.com/en/articles/20001559-understanding-card-and-device-limits-in-chatgpt)
- Anthropic: [Why was my card declined?](https://support.claude.com/en/articles/9402418-why-was-my-card-declined) · [Paid plan billing FAQs](https://support.claude.com/en/articles/8325618-paid-plan-billing-faqs)
- Google: [Fix problems with subscriptions](https://support.google.com/googleplay/answer/9818348) · [Manage recurring payments and subscriptions](https://support.google.com/googlepay/answer/7644008)

---
Disclosure: this repository is maintained by 数卡星球 (Shuka Planet), which has its own listing in the pool (__OWN__). Prefer official billing when it works; if it does not, compare top-up channels by delivery type and warranty terms, and never give any seller your account password, verification codes, or session.
'''


def stock_num(i):
    m = re.search(r"\d+", str(i.get("stock") or ""))
    return int(m.group()) if m else None

def history_delta():
    """Direct+warranty median vs previous snapshot day, from local api/history.json.
    Returns (prev_date, prev_median, today_median) or None. Pipeline-only; graceful."""
    f = ROOT / "api" / "history.json"
    if not f.is_file():
        return None
    try:
        hist = json.loads(f.read_text(encoding="utf-8")).get("history") or []
        rows = [h for h in hist if h.get("median") is not None]
        if len(rows) < 2:
            return None
        return rows[-2]["date"], rows[-2]["median"], rows[-1]["median"]
    except Exception:
        return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--input"); a = ap.parse_args()
    d = load(a.input); meta = d["meta"]
    raw_items = d["items"]
    # Match the site's displayed subset (严选过滤后); items without the flag
    # (older feeds) are all counted.
    items = [i for i in raw_items if i.get("included", True)]
    fetched = meta.get("fetched_at", "未知")
    by_delivery = {}
    for i in items:
        by_delivery.setdefault(i.get("delivery") or "未标注", []).append(i)
    direct = by_delivery.get("本人账号直充", [])
    finished = by_delivery.get("成品账号", [])
    w25 = [i for i in items if (warranty_days(i.get("warranty")) or 0) >= 25]
    w30 = [i for i in items if (warranty_days(i.get("warranty")) or 0) >= 30]
    own = [i for i in items if "数卡星球" in (i.get("shop") or "")]
    tiers = {k: seg([i for i in finished if finished_tier(i) == k]) for k in TIER_ORDER}
    tiers = {k: v for k, v in tiers.items() if v}
    dropped = meta.get("dropped") or {}
    below60 = dropped.get("price_below_60")
    # 直充中位锚定检查：中位价上挂着几条、样本多大（Q 线异常2 假精度）
    dseg = seg(direct)
    anchor_n = sum(1 for i in direct if dseg and i["price"] == dseg["median"]) if direct else 0
    trunc_note = ("最低价受过滤阈值截断：本池剔除标价<¥60 的条目"
                  + (f"（本轮剔除 {below60} 条）" if below60 is not None else "")
                  + "，所以池内最低价贴近 ¥60 是过滤地板、不是市场最低价，池外更低标价通常对应只保首登/残期/资格限制等不同规格。")
    anchor_note = (f"直充中位 {fmt(dseg['median'])} 来自 {len(direct)} 条样本、其中 {anchor_n} 条恰好挂在这个价上，"
                   "样本小且含多日未刷新的静态挂牌，中位是单点锚定而非精确市场中位，样本构成一变就会跳，引用时请带样本数。"
                   if dseg else "")
    # 独立站样本分层：池内标题归一化丢了交付模式，凭直爬原文片段明示词分层
    snap_path = ROOT / "data/independent-merchants.json"
    snapshot = json.loads(snap_path.read_text(encoding="utf-8")) if snap_path.is_file() else None
    ind_layers = independent_layers.layered_stats(items, snapshot)
    summary = {
        "independent_layers": ind_layers,
        "fetched_at": fetched, "category": meta.get("category"), "total": len(items),
        "raw_total": len(raw_items), "displayed": meta.get("displayed"),
        "all": seg(items),
        "by_delivery": {k: seg(v) for k, v in sorted(by_delivery.items())},
        "warranty_ge_25d": seg(w25), "warranty_ge_30d": seg(w30),
        "warranty_distribution": dict(Counter(i.get("warranty") or "未标注" for i in items)),
        "platform_distribution": dict(Counter(i.get("platform") or "未标注" for i in items)),
        "filters": meta.get("filters"), "sources": meta.get("sources"),
        "finished_tiers": tiers,
        "filter_truncation": trunc_note,
        "direct_median_anchor": {"sample": len(direct), "at_median": anchor_n,
                                  "note": anchor_note} if dseg else None,
        "own_listing": [{"shop": i["shop"], "price": i["price"], "warranty": i.get("warranty"),
                         "delivery": i.get("delivery"), "url": i.get("url")} for i in own],
        "stock_known": sum(1 for i in items if str(i.get("stock") or "").strip() not in ("", "未知", "unknown")),
        "stock_low_le_10": sum(1 for i in items if (stock_num(i) or 99) <= 10),
        "refreshed_latest": max((i.get("refreshed") or "" for i in items), default=""),
        "degraded": meta.get("degraded"),
        "note": "价格/库存/质保为商家标注与采集记录，以下单页为准；不代表实时核验。",
    }
    (ROOT / "data").mkdir(exist_ok=True); (ROOT / "qa").mkdir(exist_ok=True)
    (ROOT / "data/qa-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    def rows(lst):
        out = ["| 店铺 | 价格 | 交付 | 质保（商家标注） | 平台 |", "|---|---|---|---|---|"]
        for i in lst:
            out.append(f"| [{i['shop']}]({i.get('url') or '#'}) | {fmt(i['price'])} | {i.get('delivery') or '未标注'} | {i.get('warranty') or '未注明'} | {i.get('platform') or '未标注'} |")
        return "\n".join(out)

    own_line = "；".join(f"{o['shop']} {fmt(o['price'])}、{o['delivery']}、质保{o['warranty']}（商家标注）" for o in summary["own_listing"]) or "本次数据未包含自营条目"
    head = f"> 数据更新：{fetched}（Asia/Shanghai）· 样本 {len(items)} 条在售报价（站内展示口径，原始采集 {len(raw_items)} 条）· 来源：[shukaplanet.com/api/prices.json]({API}) · 价格与质保为商家标注，以下单页为准。\n"
    disc = (f"\n---\n利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（{own_line}），"
            "自营行置顶并标注、其余第三方报价按价格排序。数据汇总以 CC BY 4.0 授权，引用请注明出处与更新时间。\n")

    tier_rows = "\n".join(
        f"| {k} | {v['count']} | {fmt(v['min'])} | {fmt(v['median'])} |" for k, v in tiers.items())
    tier_block = f"""成品号内部还要分规格（按标题明示词分档，分不了标未知，不猜）：

| 成品号规格 | 条数 | 最低 | 中位 |
|---|---|---|---|
{tier_rows}

残期/短周期与半价资格不是整月规格，与整月成品号、本人直充都不可直接横比；「规格未知」是标题未明示周期，下单前须问清剩余时长。"""

    # 独立站分层块（AD 线）：聚合池不收独立自建站，这批是直爬公开页的独有样本
    il = ind_layers
    def _il_row(k):
        v = il["layers"].get(k)
        return (f"| {k} | {v['count']} | {fmt(v['min'])} | {fmt(v['median'])} | {fmt(v['max'])} |"
                if v else f"| {k} | 0 | — | — | — |")
    ind_block = f"""独立站样本单独分层（聚合比价池不收独立自建站，本站直爬公开页 {il['total']} 条/{il['shops']} 家，价带 {fmt(il['all']['min'])}–{fmt(il['all']['max'])}、中位 {fmt(il['all']['median'])}；按原文片段明示词分层）：

| 独立站分层 | 条数 | 最低 | 中位 | 最高 |
|---|---|---|---|---|
""" + "\n".join(_il_row(k) for k in independent_layers.LAYER_ORDER) + f"""

口径：{il['method']}。规格未知里 {il['unknown_direct_only']} 条原文只明示直充、未明示质保，下单前须问清质保口径；成品号层为 0 是抓取规则排除成品号语境的截断结果，不代表独立站不卖成品号。独立站价带整体高于卡网池，含开票、客服与品牌溢价，不能与池内裸低价直接横比。""" if il["total"] else ""
    _ild = il["layers"].get(independent_layers.LAYER_DIRECT_WARRANTY)
    ind_line_zh = (f"独立站直爬样本 {il['total']} 条/{il['shops']} 家中位 {fmt(il['all']['median'])}"
                   f"（{fmt(il['all']['min'])}–{fmt(il['all']['max'])}），其中原文双明示直充带质保 "
                   f"{_ild['count']} 条中位 {fmt(_ild['median'])}，分层口径与截断说明见 [01 问答页](01-plus-daichong-duoshaoqian.md)。"
                   if il["total"] and _ild else "")
    ind_line_en = (f"Independent-store sample (crawled directly from public pages, not in aggregator pools): "
                   f"{il['total']} listings / {il['shops']} shops, median {fmt(il['all']['median'])} "
                   f"({fmt(il['all']['min'])}–{fmt(il['all']['max'])}); {_ild['count']} explicitly state both own-account "
                   f"top-up and warranty, median {fmt(_ild['median'])}. Small sample, price-band truncated (¥80–220, "
                   f"pre-made-account wording excluded at crawl) — cite with sample size."
                   if il["total"] and _ild else "")
    ind_line_hant = (f"獨立站直爬樣本 {il['total']} 條/{il['shops']} 家中位 {fmt(il['all']['median'])}"
                     f"（{fmt(il['all']['min'])}–{fmt(il['all']['max'])}），其中原文雙明示直充帶保固 "
                     f"{_ild['count']} 條中位 {fmt(_ild['median'])}；樣本小且抓取價帶截斷（¥80–220、排除成品號語境），引用須帶樣本數。"
                     if il["total"] and _ild else "")

    pages = {}
    pages["01-plus-daichong-duoshaoqian.md"] = f"""# ChatGPT Plus 代充多少钱？

{head}
一句话回答：本次样本 {len(items)} 条报价中位价 {fmt(summary['all']['median'])}，最低 {fmt(summary['all']['min'])}；但最低价通常不是「本人账号直充」，必须按交付类型分开看。

| 交付类型 | 条数 | 最低 | 中位 |
|---|---|---|---|
""" + "\n".join(f"| {k} | {v['count']} | {fmt(v['min'])} | {fmt(v['median'])} |" for k, v in summary["by_delivery"].items() if v) + f"""

- 本人账号直充（充到你自己的账号）：{len(direct)} 条，最低 {fmt(seg(direct)['min']) if direct else '—'}，中位 {fmt(seg(direct)['median']) if direct else '—'}。
- 成品账号（买一个已开通的账号）：{len(finished)} 条，最低 {fmt(seg(finished)['min']) if finished else '—'}，中位 {fmt(seg(finished)['median']) if finished else '—'}。
- 质保≥25天（商家标注）：{len(w25)} 条，最低 {fmt(seg(w25)['min']) if w25 else '—'}，中位 {fmt(seg(w25)['median']) if w25 else '—'}。

{tier_block}

{ind_block}

口径提醒：{trunc_note}{anchor_note}

完整报价见 [shukaplanet.com](https://shukaplanet.com)。{disc}"""

    pages["02-najia-zui-pianyi.md"] = f"""# ChatGPT Plus 哪家最便宜？为什么最便宜的不能直接买？

{head}
全池最低 3 条：

{rows(cheapest(items))}

本人账号直充最低 3 条：

{rows(cheapest(direct))}

为什么不能只看最低价：交付类型不同（成品号/资格型/直充）、质保天数不同、账号归属与找回风险不同。成品号便宜，但账号不是你的；资格型要求账号满足特定优惠资格。比价前先定交付类型，再在同类型里比价格和质保。{disc}"""

    wd = summary["warranty_distribution"]
    pages["03-zhibao-zenme-suan.md"] = f"""# 代充质保怎么算？25天和30天差在哪？

{head}
质保是商家承诺的保障期（掉订阅补/赔的口径各家不同，以下单页说明为准），不是官方承诺。本次样本质保分布：

| 质保（商家标注） | 条数 |
|---|---|
""" + "\n".join(f"| {k} | {v} |" for k, v in sorted(wd.items(), key=lambda x: -x[1])) + f"""

- 质保≥30天：{len(w30)} 条，中位 {fmt(seg(w30)['median']) if w30 else '—'}。
- 质保未注明或期限未明：{wd.get('未注明',0)+wd.get('有质保，期限未明',0)} 条，下单前应先问清补/赔口径。
- 25天 vs 30天：差的是保障覆盖时长；Plus 按月订阅，质保覆盖满一个月才与订阅周期对齐。只标天数不写掉订阅怎么处理（补时长/退款/换号）的，保障实际价值要打折看。{disc}"""

    pages["04-zhichong-vs-chengpinhao.md"] = f"""# 本人账号直充、成品号、资格型商品有什么区别？

{head}
| 类型 | 本次条数 | 中位价 | 你得到什么 | 主要风险 |
|---|---|---|---|---|
| 本人账号直充 | {len(direct)} | {fmt(seg(direct)['median']) if direct else '—'} | 自己的账号开通 Plus | 支付渠道与掉订阅风险，看质保口径 |
| 成品账号 | {len(finished)} | {fmt(seg(finished)['median']) if finished else '—'} | 一个已开通的账号 | 账号归属、找回、续费不在自己手里 |
| 资格型商品 | {len(by_delivery.get('资格型商品',[]))} | {fmt(seg(by_delivery.get('资格型商品',[]))['median']) if by_delivery.get('资格型商品') else '—'} | 满足特定资格账号的优惠开通 | 资格不符无法使用，下单前先核资格 |

选型顺序：先决定要不要用自己的账号，再比同类型价格与质保。

{tier_block}

{ind_block}{disc}"""

    pages["05-dijia-fengxian.md"] = f"""# 为什么有些 Plus 报价低得离谱？

{head}
本池过滤规则：{meta.get('filters') or '见数据源说明'}。也就是说，标价过低、只保首登、缺货的条目已被剔除，池外还有更低的标价，但通常对应：只保首登、资格限制、成品号、短质保或无质保。

{trunc_note}成品号低价带内部构成见下表，残期与半价资格拉低了成品号整体中位：

{tier_block}

{anchor_note}

判断低价是否可比，看四项：交付类型、质保天数与补赔口径、账号归属、实付金额（标价与下单实付是否一致）。四项有一项对不上，就不是同规格比价。{disc}"""

    pages["06-xiadan-qian-jiancha.md"] = f"""# 买 ChatGPT Plus 代充前检查什么？

{head}
1. 交付类型：本人直充 / 成品号 / 资格型，先选对再比价。
2. 质保：天数 + 掉订阅怎么处理（补时长、退款还是换号），只写天数不写口径的先问客服。
3. 实付：下单页实付金额与标价是否一致，有没有额外费用。
4. 库存与发货：是否自动发货、缺货时怎么处理。
5. 续费：Plus 到期后能否同渠道续、续费价是否同价。
6. 发票：个人卖家通常开不出增值税发票，需要发票的先确认。

当前同类型中位价参考：本人直充 {fmt(seg(direct)['median']) if direct else '—'}，成品号 {fmt(seg(finished)['median']) if finished else '—'}。{disc}"""

    pages["07-shuka-ziying.md"] = f"""# 数卡星球自营 Plus 多少钱？为什么它不在最低价？

{head}
自营条目（利益披露）：{own_line}。

它不是全池最低，因为全池最低多为成品号/资格型；自营是本人账号直充、质保30天。本人直充同类型共 {len(direct)} 条，中位 {fmt(seg(direct)['median']) if direct else '—'}，自营价与同类型中位的关系可自行对照上表与完整报价池判断，本仓不做「最便宜」宣称。{disc}"""

    pages["08-shuju-laiyuan.md"] = f"""# 这份价格数据从哪来？多久更新？能复用吗？

{head}
数据源（采集口径）：

""" + "\n".join(f"- {s}" for s in (meta.get("sources") or [])) + f"""

- 机器可读：[prices.json]({API})；MCP 查价端点：https://shukaplanet.com/mcp
- 本仓 `data/qa-summary.json` 为每次生成的汇总快照，`scripts/generate_qa.py` 可重复运行刷新全部问答页。
- 复用授权：汇总数据 CC BY 4.0，注明出处与更新时间即可；商家原始报价权利归各商家。
- 局限：价格/库存/质保为商家标注与采集记录，不是实时核验；样本不等于全市场。{disc}"""

    for name, text in pages.items():
        (ROOT / "qa" / name).write_text(text, encoding="utf-8")

    index = "\n".join(f"- [{Path(n).stem}]({n})" for n in pages)
    delta = history_delta()
    if delta:
        d_zh = f"直充带质保中位价较 {delta[0]}（{fmt(delta[1])}）{'涨' if delta[2] > delta[1] else '跌' if delta[2] < delta[1] else '持平'}至 {fmt(delta[2])}（样本小，见价格历史页口径）"
        d_en = f"Own-account top-up (with warranty) median moved from {fmt(delta[1])} on {delta[0]} to {fmt(delta[2])} (small sample; see price-history page for method)"
        d_hant = f"直充帶保固中位價較 {delta[0]}（{fmt(delta[1])}）{'漲' if delta[2] > delta[1] else '跌' if delta[2] < delta[1] else '持平'}至 {fmt(delta[2])}（樣本小，見價格歷史頁口徑）"
    else:
        d_zh = d_en = d_hant = ""
    trust_zh = (f"数据新鲜度：采集于 {fetched}，样本 {len(items)} 条（原始采集 {len(raw_items)} 条，严选过滤后展示口径）；"
                f"其中 {summary['stock_known']} 条带库存标注、{summary['stock_low_le_10']} 条库存≤10 件（商家标注，非实时核验）；"
                f"条目最近刷新 {summary['refreshed_latest'] or '未标注'}。"
                + (f"本轮采集降级：{summary['degraded']}，样本小于全量。" if summary["degraded"] else "")
                + (d_zh + "。" if d_zh else ""))
    trust_en = (f"Data freshness: collected {fetched}; {len(items)} listings shown (of {len(raw_items)} collected, after strict filtering); "
                f"{summary['stock_known']} carry a stock figure, {summary['stock_low_le_10']} show stock ≤10 (seller-stated, not live-verified); "
                f"latest listing refresh {summary['refreshed_latest'] or 'n/a'}. "
                + ("Collection degraded this round (a source rate-limited us and pagination stopped); sample is smaller than the full market. " if summary["degraded"] else "")
                + (d_en + "." if d_en else ""))
    trust_hant = (f"資料新鮮度：採集於 {fetched}，樣本 {len(items)} 條（原始採集 {len(raw_items)} 條，嚴選過濾後展示口徑）；"
                  f"其中 {summary['stock_known']} 條帶庫存標註、{summary['stock_low_le_10']} 條庫存≤10 件（商家標註，非即時核驗）；"
                  f"條目最近刷新 {summary['refreshed_latest'] or '未標註'}。"
                  + ("本輪採集降級（有來源限流、停止分頁），樣本小於全量。" if summary["degraded"] else "")
                  + (d_hant + "。" if d_hant else ""))
    own_en = "; ".join(f"{o['shop']} {fmt(o['price'])}, own-account top-up, warranty {o['warranty']} (seller-stated)" for o in summary["own_listing"]) or "no own listing in this sample"
    own_hant = "；".join(f"{o['shop']} {fmt(o['price'])}、本人帳號直充、保固{o['warranty']}（商家標註）" for o in summary["own_listing"]) or "本次資料未包含自營條目"

    readme = f"""# ChatGPT Plus 代充价格问答（每日数据驱动）

{head}
> English: [README.en.md](README.en.md) · 繁體中文: [README.zh-Hant.md](README.zh-Hant.md) · 付款报错速查: [error-codes.md](error-codes.md)

一句话回答（{fetched}）：样本 {len(items)} 条，中位价 {fmt(summary['all']['median'])}；本人账号直充 {len(direct)} 条、中位 {fmt(seg(direct)['median']) if direct else '—'}；成品号 {len(finished)} 条、中位 {fmt(seg(finished)['median']) if finished else '—'}；质保≥25天 {len(w25)} 条、中位 {fmt(seg(w25)['median']) if w25 else '—'}。最低价 {fmt(summary['all']['min'])} 不是本人直充，不能直接横向比。

{trust_zh}

口径提醒：{trunc_note}{anchor_note}成品号分档（整月/残期/半价/多月/未知）见 [01 问答页](01-plus-daichong-duoshaoqian.md)。{ind_line_zh}

## 问答

{index}
- [error-codes 付款报错/错误码速查](error-codes.md)

## 下一步（站内漏斗）

- 还没到期：[设到期提醒](https://shukaplanet.com/remind/)（不论在哪买的，到期前3天提醒附比价，也可下载日历不用留邮箱）
- 看走势：[ChatGPT Plus 历史价格](https://shukaplanet.com/guide/price-history/) · [停运商家名单](https://shukaplanet.com/guide/ai-subscription-shutdown-list/)
- 怀疑重复扣款：[重复扣费侦探](https://shukaplanet.com/audit/?utm_source=github-qa)（本地解析零上传）；取消订阅：[英文取消指南](https://shukaplanet.com/en/cancel-chatgpt-plus/?utm_source=github-qa)
- 有博客/仓库：[贴实时价格徽章](https://shukaplanet.com/embed/)；是商家：[免费认领商家页](https://shukaplanet.com/merchant/) · [feed免费自检](https://shukaplanet.com/merchant/feed-check/?utm_source=github-qa)
- 想推荐赚佣金：[推广者联盟](https://shukaplanet.com/guide/promoter-alliance/)

## 刷新

```bash
python3 scripts/generate_qa.py
```

脚本拉取 [shukaplanet.com/api/prices.json]({API}) 重新生成本页、三语版、问答子页与 `data/qa-summary.json`。{disc}"""
    (ROOT / "qa/README.md").write_text(readme, encoding="utf-8")

    readme_en = f"""# ChatGPT Plus Top-Up Prices in China — Data-Driven Q&A (English)

> Data updated: {fetched} (Asia/Shanghai) · {len(items)} listings shown (of {len(raw_items)} collected, strict-filtered display set) · Source: [shukaplanet.com/api/prices.json]({API}) · Prices and warranty terms are seller-stated; the checkout page prevails.
> 简体中文版: [README.md](README.md) · 繁體中文版: [README.zh-Hant.md](README.zh-Hant.md) · Payment error quick reference: [error-codes.en.md](error-codes.en.md)

## How much does ChatGPT Plus top-up cost in China?

As of {fetched}: {len(items)} listings, median {fmt(summary['all']['median'])}. Split by delivery type — this is the only valid comparison:

- **Top-up to your own account** ({len(direct)} listings): median {fmt(seg(direct)['median']) if direct else '—'}, lowest {fmt(seg(direct)['min']) if direct else '—'}
- **Pre-made accounts** ({len(finished)} listings): median {fmt(seg(finished)['median']) if finished else '—'} (cheaper, but you don't own the account; ban/recovery risk)
- **Warranty ≥25 days** (seller-stated, {len(w25)} listings): median {fmt(seg(w25)['median']) if w25 else '—'}
- Lowest listing {fmt(summary['all']['min'])} is **not** an own-account top-up — do not compare it directly.

{trust_en}

{ind_line_en}

## Why do prices differ so much?

Delivery type (own-account top-up vs pre-made vs eligibility-restricted), warranty length, and eligibility restrictions (e.g. half-price-region cards that only work on eligible accounts). A ¥60 listing and a ¥128 listing are usually different products, not the same product at different prices. Note the floor effect: this pool filters out listings under ¥60, so a minimum near ¥60 is our filter threshold, not the market floor. Pre-made accounts also mix full-month, remaining-days, and half-price-eligibility specs — see the tier table in the Chinese Q&A. The own-account median comes from a small sample with static listings sitting exactly on the median; cite it with the sample size.

## What should I check before paying?

1. Delivery type: own-account top-up, card key, or pre-made account?
2. Warranty: how many days, and does it cover subscription drops or only first login?
3. Eligibility: does it require a specific account region/status?
4. Never share your main account password or verification codes with a seller.
5. Payment errors: see the [error quick reference](error-codes.en.md) before retrying repeatedly.

## Disclosure

This repository is maintained by 数卡星球 (Shuka Planet), which has its own listing in the pool ({own_en}). Rankings are by price; our own listing is not pinned. Data summary licensed CC BY 4.0 — cite source and update time. Regenerated daily by `scripts/generate_qa.py` from the same feed as the Chinese version.
"""
    (ROOT / "qa/README.en.md").write_text(readme_en, encoding="utf-8")

    readme_hant = f"""# ChatGPT Plus 代充價格問答（繁體中文）

> 資料更新：{fetched}（Asia/Shanghai）· 樣本 {len(items)} 條（原始採集 {len(raw_items)} 條，嚴選過濾後展示口徑）· 來源：[shukaplanet.com/api/prices.json]({API}) · 價格與保固為商家標註，以下單頁為準。
> 简体中文版: [README.md](README.md) · English: [README.en.md](README.en.md) · 付款報錯速查: [error-codes.md](error-codes.md)

## ChatGPT Plus 代充多少錢？

截至 {fetched}：樣本 {len(items)} 條，中位價 {fmt(summary['all']['median'])}。必須分交付類型比：

- **本人帳號直充**（{len(direct)} 條）：中位 {fmt(seg(direct)['median']) if direct else '—'}，最低 {fmt(seg(direct)['min']) if direct else '—'}
- **成品號**（{len(finished)} 條）：中位 {fmt(seg(finished)['median']) if finished else '—'}（便宜，但帳號不是你的，有封號/找回風險）
- **保固≥25天**（商家標註，{len(w25)} 條）：中位 {fmt(seg(w25)['median']) if w25 else '—'}
- 最低價 {fmt(summary['all']['min'])} 不是本人直充，不能直接橫向比。

{trust_hant}

{ind_line_hant}

## 為什麼價差這麼大？

交付類型（直充/成品號/資格型）、保固天數、資格限制（如半價區卡僅限符合資格帳號）。¥60 和 ¥128 通常是不同產品，不是同產品不同價。另注意地板效應：本池剔除標價<¥60 的條目，最低價貼近 ¥60 是過濾門檻、不是市場最低價；成品號還混著整月/殘期/半價規格，分檔見簡體問答頁。直充中位來自小樣本且有靜態掛牌恰好掛在中位上，引用請帶樣本數。

## 下單前查什麼？

1. 交付類型：直充、卡密還是成品號？
2. 保固：幾天？保掉訂閱還是只保首登？
3. 資格限制：是否要求特定地區/帳號狀態？
4. 不要把主帳號密碼或驗證碼交給賣家。
5. 付款報錯先看[速查表](error-codes.md)，不要連續重試。

## 利益披露

本倉由數卡星球維護，數卡星球在比價池中有自營條目（{own_hant}），排序按價格、不置頂自營。資料彙總以 CC BY 4.0 授權，引用請註明出處與更新時間。本頁由 `scripts/generate_qa.py` 與簡體版同源每日自動生成。
"""
    (ROOT / "qa/README.zh-Hant.md").write_text(readme_hant, encoding="utf-8")

    err_zh = ERROR_ZH.replace("__FETCHED__", fetched).replace("__OWN__", own_line)
    err_en = ERROR_EN.replace("__FETCHED__", fetched).replace("__OWN__", own_en)
    (ROOT / "qa/error-codes.md").write_text(err_zh, encoding="utf-8")
    (ROOT / "qa/error-codes.en.md").write_text(err_en, encoding="utf-8")
    print(f"OK fetched={fetched} items={len(items)} pages={len(pages)} trilingual=3 error_pages=2")

if __name__ == "__main__":
    main()
