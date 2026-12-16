"""Bridge legacy article/tool fragments to the current read model.

Only specific slots or fields are updated. Never search-and-replace an amount
across a page: it could be a user-entered value, a tax rate or an old snapshot.
"""
import re
from html import escape
from urllib.parse import urlsplit


def _route(url):
    return urlsplit(url).path.strip("/")


def _amount(value):
    return "—" if value is None else f"{value:.2f}".rstrip("0").rstrip(".")


def _catalog(m):
    return {p["id"]: p for p in m["products"] + m["own"]}


def summary(route, text, m):
    """Return plain text only. The calling template handles HTML escaping."""
    route = _route(route)
    text = re.sub(r"(?:数卡星球整理，|数卡星球整理。?|整理：数卡星球。?| By Shuka Planet\.)", "", text)
    text = text.replace("官方价锚", "官方参考价").replace("站长自营在售价", "自营参考价")
    text = text.replace("把排查结果甩给朋友", "分享排查结果").replace("不编造未上架价格", "核对交付限制")
    if route.startswith("platforms"):
        text = text.replace("全部档位聚合", "订阅档位对比").replace("官方锚", "官方参考价")
    # Legacy descriptions had prices and unsupported warranty promises.
    if "¥" in text and route.startswith(("guide/", "en/")):
        text = {
            "guide/claude-pro-check": "核对 Claude Pro 账号要求、交付方式与质保范围。",
            "guide/grok-check": "分别核对 Grok Plus 与 Grok Premium 的账号条件和质保范围。",
            "guide/codex-check": "核对 Codex 额度包的适用账号、交付方式与退换条件。",
            "en/claude-pro-check": "Check account eligibility, delivery and warranty exclusions.",
            "en/grok-check": "Check your eligibility for each tier before comparing Grok prices.",
        }.get(route, text)
        text = re.sub(r" Daily price data:.*$", "", text)
    return text.strip()


def _record(p, english):
    """Show a dated reference; a catalog entry does not authorize a purchase CTA."""
    if p.get("price") is None:
        return "<p>No store price on file.</p>" if english else "<p>暂无自营报价。</p>"
    name = escape(p["name"])
    date = escape(p["collected_at"])
    amount = _amount(p["price"])
    if english:
        notice = ("The seller asks for your password. Never share your password or "
                  "verification codes. Use the official channel instead."
                  if p.get("credentials_required") else
                  "Confirm account eligibility and written coverage before paying.")
        return (f"<p>{name} · Shuka Planet store price ¥{amount} as of {date}. "
                f'{notice} <a href="/products/{p["id"]}/">Terms in Chinese</a>.</p>')
    details = [p.get("requirement") or p["conditions"], p.get("terms"), p.get("limits")]
    terms = "".join(escape(t.rstrip("。")) + "。" for t in details if t)
    return (f'<p><a href="/products/{p["id"]}/">{name}</a> 自营报价 ¥{amount}'
            f'（{date}）。{terms}</p>')


def _platform(route, body, catalog):
    def row(match):
        cell, key = match.group(1, 2)
        p = catalog.get(key)
        if not p:
            return match[0]
        official = p.get("official_price")
        if official is None:
            label = "按额度计费" if key == "codex-credits" else "以官方页面为准"
        else:
            label = "$" + _amount(official) + "/月"
        own = "¥" + _amount(p["price"]) if p["price"] is not None else "暂无报价"
        return f"{cell}<td>{label}</td><td>{own}</td></tr>"

    if route == "platforms":
        first_plan = {"chatgpt": "chatgpt-plus", "claude": "claude-pro",
                      "gemini": "gemini-pro", "grok": "grok-premium"}

        def reference(match):
            p = catalog.get(first_plan.get(match[2]))
            if not p:
                return match[0]
            value = p.get("official_price")
            label = "以官方页面为准" if value is None else f"{escape(p['name'])} ${_amount(value)}/月"
            return f"{match[1]}<td>{label}</td>"

        return re.sub(r'(<td><a href="([a-z-]+)/">[^<]*</a></td>)<td>[^<]*</td>',
                      reference, body).replace("官方价锚", "官方参考价")
    body = re.sub(r'(<tr>\s*<td><a href="/products/([a-z0-9-]+)/">[^<]*</a></td>)'
                  r'\s*<td>[^<]*</td>\s*<td>[^<]*</td></tr>', row, body)
    body = re.sub(r"<p>[^<]*官方(?:价锚|参考价)：[^<]*</p>", "<p>表中美元金额为官方参考月费，人民币金额为数卡星球自营报价。购买前请核对地区、税费和账号要求，自营价格与适用条件以下单页为准。</p>", body)
    return body.replace("官方价锚", "官方参考价").replace("站长自营价", "自营参考价")


def _tools(route, body, catalog, stats):
    def prefill(match):
        p = catalog[match[1]]
        amount = _amount(p["price"]) if p.get("price") is not None else ""
        return f'value="{amount}" step="any"' if 'step="' not in match[2] else f'value="{amount}"'

    body = re.sub(r'data-price-field="([a-z0-9-]+)" value=""(?=([^>]*))', prefill, body)
    if route == "tools/subscription-list":
        for slug, label in (("chatgpt-plus", "ChatGPT Plus"), ("youtube-premium", "YouTube Premium")):
            price = catalog[slug]["price"]
            amount = "" if price is None else _amount(price)
            body = re.sub(re.escape(label) + r",[\d.]*,(?:\d{4}-\d\d-\d\d)?", f"{label},{amount},", body)
    if route == "tools/annual-cost":
        body = re.sub(r"<p>月费看着小，.*?</p>", "<p>按实际订阅填写月费。不使用的项目填 0。</p>", body)
    if route == "tools/direct-vs-account":
        body = body.replace("掉订阅有质保兜底", "核对掉订后的处理条件")
    if route == "tools/median-price-today":
        body = body.replace("裸低价（其余）", "裸低价（含成品号）")
    if not stats["count"]:
        # An empty sample is not a quote of zero. Keep other tools operational.
        body = body.replace("¥None", "暂无数据").replace('value="None"', 'value=""')
        if route in {"tools/price-position", "tools/savings-vs-median"}:
            body = re.sub(r"<script>.*?</script>", "<p>没有可比的直充样本，暂不计算差额。</p>", body, flags=re.S)
        if route == "tools/currency-converter":
            body = body.replace("var MED=None;", "var MED=null;")
    return body


def clean(route, html, m):
    """Clean the inner fragment before wrapping it in the V5 article shell."""
    route = _route(route)
    catalog = _catalog(m)
    english = route == "en" or route.startswith("en/")
    body = re.sub(r'<p data-catalog="([a-z0-9-]+)"></p>',
                  lambda slot: _record(catalog[slot[1]], english), html)
    if route.startswith("tools/"):
        body = _tools(route, body, catalog, m["summary"])
    if route.startswith("platforms"):
        body = _platform(route, body, catalog)

    if route.startswith("posts/"):
        body = re.sub(r'<p>(价格与库存以商家实际下单页为准。|更多实时报价见本站比价页：[^<]+|每日行情与售后在 Telegram 频道[^<]+)</p>', '', body)
        body = re.sub(r"<li><strong>实在无法自行解决时：</strong>.*?</li>",
                      '<li>仍未解决时，保留扣款时间和报错信息，通过原支付渠道查询处理进度。</li>', body, flags=re.S)
        body = re.sub(r'卡里余额够不够 \$[\d.]+ 加上可能产生的税费与跨境手续费',
                      '余额是否足以覆盖实际账单、税费与跨境手续费', body)

    if route.startswith("guide/"):
        body = re.sub(r"<p>付不了可选直充到自己账号，.*?</p>", "", body)
        body = re.sub(r"；付不了可选直充到自己账号，.*?</p>", "。</p>", body)
        body = re.sub(r'<p>本站报价以 ChatGPT Plus 为主（今日[^<]*.*?</p>', '<p>选购前可先查看<a href="/faq/">常见问题</a>。</p>', body)
        body = re.sub(r"<p>站长自营 Gemini 在售价以店内详情为准；.*?</p>", "", body)
        body = re.sub(r"；Plus 今日中位价 .*?</p>", "。</p>", body)
        body = body.replace("本站每日报价以 ChatGPT Plus 为主，这三个产品本站暂无自营现货，不编参考价。", "")
        body = body.replace("或走直充渠道", "或咨询官方支持")
    # The shared sidebar already links back to comparison, product and support.
    body = re.sub(r"<p>今日直充带质保中位价 [^<]*站长自营：Plus [^<]*</p>", "", body)
    body = re.sub(r"<p>站长自营全清单见 .*?</p>", "", body)
    body = re.sub(r'<p><b>站长自营：.*?</b>[^<]*<a [^>]*>16688下单页</a>[^<]*</p>', "", body)
    body = body.replace("整理：数卡星球。", "").replace("<p></p>", "")
    body = body.replace("多数渠道质保只保掉订阅，封号通常不在质保内，下单前逐字看详情。",
                        "掉订和账号受限的处理规则可能不同，应分别核实。")
    body = body.replace("机器可读副本：", "下载原文：")
    return body
