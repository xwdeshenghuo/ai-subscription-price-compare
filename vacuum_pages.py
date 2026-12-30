#!/usr/bin/env python3
"""真空机会页+交叉页+回本计算器(2026-12-16上线)。
页面走站点文章模板(v5_pages.article):页头页脚、自营报价条、统计脚本与全站一致;
自营价和中位价取自当日构建数据(own_products.json、行情汇总),不在页面里写死数字。
官方价为公开来源检索,冲突处标未核实。
每日构建自动生成并幂等补首页指南列表与站内搜索索引,失败不拖垮构建。"""
import html
import json
import os

import v5_site as ui
import v5_data
from v5_pages import article

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com"
CHECKED = "2026-12-16"

# Only what the article layout leaves unstyled: the disclosure, the small print and the bill rows.
EXTRA = "<style>" + (
    ".vac-own{padding:14px 18px;background:#fff8e1;border-left:3px solid #f9a825;font-size:14px;line-height:1.8;margin:20px 0}"
    ".vac-note{color:var(--muted);font-size:13px;line-height:1.7}"
    "#rows>div{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr) minmax(0,1fr);"
    "gap:6px 14px;padding:12px 0;border-bottom:1px solid var(--line)}"
    "#rows label{margin:0;font-size:13px;font-weight:400;color:var(--muted)}"
    "#rows input{width:100%;margin:0}"
    "#rows hr{display:none}"
    "@media(max-width:560px){#rows>div{grid-template-columns:1fr 1fr}#rows>div>label:first-child{grid-column:1/-1}}"
    "</style>")

OWN = ('<p class="vac-own"><strong>利益披露：</strong>本页由数卡星球编写。数卡星球自营AI订阅直充并运营本站'
       '<a href="/">shukaplanet.com</a>,页内自营价为自家商品价,第三方中位价来自每日抓取样本,'
       '两者口径不同、不要混比。第三方订阅存在封号与质保兑现风险,购买前请核对质保条款,'
       '不要把账号密码或验证码交给商家。</p>')

GLYPH = {"guide/chatgpt-go-vs-plus/": "ArrowDownUp", "guide/chatgpt-pro-worth-it/": "CircleHelp",
         "guide/youtube-premium-cheap/": "Globe", "guide/chatgpt-payment-failed/": "CreditCard",
         "guide/ai-subscription-alipay-wechat/": "CircleDollarSign",
         "tools/subscription-calculator/": "Calculator", "tools/annual-ai-bill/": "ReceiptText",
         "guide/gemini-pro-renewal-after-purge/": "RefreshCw",
         "guide/gemini-plus-dual-vs-pro-5x/": "BarChart3",
         "guide/youtube-premium-no-family-lite/": "Headphones",
         "guide/grok-bot-trial-failed/": "CircleAlert",
         "guide/cursor-pro-price-difference/": "ChartNoAxesCombined",
         "guide/chatgpt-plus-annual-vs-monthly/": "CalendarDays",
         "guide/claude-pro-drop-renewal/": "Shield",
         "guide/codex-credits-vs-upgrade/": "ChartLine",
         "guide/ai-triple-stack-cost/": "Boxes",
         "guide/grok-premium-worth-it/": "SlidersHorizontal"}


def facts(m):
    """The own prices and the market median these pages quote, read from the daily build."""
    own = {p["id"]: p for p in m["own"]}
    price = lambda pid: ui.money(own[pid]["price"])
    rounded = lambda pid: int(round(own[pid]["price"]))
    plus = own["chatgpt-plus"]["price"]
    gemini_p = own["gemini-pro"]["price"]
    go = own.get("chatgpt-go", {}).get("price")
    gm = _gemini_market()
    dedup_n = v5_data.summarize_by_shop([q for q in m["quotes"] if q["direct"]])["median"]
    return {
        "dual": ui.money(plus + gemini_p), "dual_year": ui.money((plus + gemini_p) * 12),
        "median_n": m["summary"]["median"], "dedup_n": dedup_n,
        "market_dual": (ui.money(m["summary"]["median"] + gm["direct_median_n"])
                        if gm and m["summary"]["median"] is not None else None),
        "market_dual_dedup": (ui.money(dedup_n + gm["direct_median_n"])
                              if gm and dedup_n is not None else None),
        "plus": price("chatgpt-plus"),
        "go": price("chatgpt-go") if go is not None else "暂无自营在售",
        "go_available": go is not None, "gemini": price("gemini-pro"),
        "claude": price("claude-pro"), "youtube": price("youtube-premium"),
        "grok": price("grok-plus") + "/" + price("grok-premium"),
        "grok_plus": price("grok-plus"), "grok_premium": price("grok-premium"),
        "grok_market": _grok_market(),
        "plus_n": ui.number(plus), "diff": int(round(plus - go)) if go is not None else None,
        "preset": json.dumps([["ChatGPT Plus", rounded("chatgpt-plus"), 12],
                              ["Gemini AI Pro", rounded("gemini-pro"), 6],
                              ["YouTube Premium", rounded("youtube-premium"), 12],
                              ["Claude Pro", rounded("claude-pro"), 3]]),
        "median": ui.money(m["summary"]["median"]) if m["summary"]["median"] is not None else "暂无",
        "dedup": ui.money(v5_data.summarize_by_shop(
            [q for q in m["quotes"] if q["direct"]])["median"]),
        "dedup_shops": v5_data.summarize_by_shop(
            [q for q in m["quotes"] if q["direct"]])["shops"],
        "count": m["summary"]["count"], "asof": m["asof"][:10],
        # Per-listing核价日 can be newer than the ledger file date; quote the newest.
        "checked": max([d for d in [(m.get("own_data") or {}).get("updated")]
                        + [p.get("updated") for p in (m.get("own_data") or {}).get("products", [])]
                        if d] or [CHECKED]),
        "gemini_market": gm,
        "claude_market": _category_market("claude-pro"),
        "cursor_market": _category_market("cursor-pro"),
        "plus_year": ui.money(plus * 12),
        "plus_year_exposure": ui.money(plus * 10),
        "median_year": (ui.money(m["summary"]["median"] * 12)
                        if m["summary"]["median"] is not None else None),
        "dedup_year": ui.money(dedup_n * 12) if dedup_n is not None else None,
        "bundle": price("bundle-premium") if "bundle-premium" in own else None,
        "codex_credits": price("codex-credits") if "codex-credits" in own else None,
        "codex_plus_total": ui.money(plus + own["codex-credits"]["price"]) if "codex-credits" in own else None,
        "triple": ui.money(plus + gemini_p + own["claude-pro"]["price"]),
        "triple_year": ui.money((plus + gemini_p + own["claude-pro"]["price"]) * 12),
        "triple_no_claude": ui.money(plus + gemini_p),
        "triple_no_gemini": ui.money(plus + own["claude-pro"]["price"]),
        "triple_no_plus": ui.money(gemini_p + own["claude-pro"]["price"]),
        "grok_diff": ui.money(own["grok-premium"]["price"] - own["grok-plus"]["price"]),
        "grok_premium_year": ui.money(own["grok-premium"]["price"] * 12),
        "grok_plus_year": ui.money(own["grok-plus"]["price"] * 12),
        "grok_diff_year": ui.money((own["grok-premium"]["price"] - own["grok-plus"]["price"]) * 12),
    }


def _category_market(slug):
    """任意品类当日样本(api/categories.json,每日4轮采集);读不到返回None,页面不写死旧数。"""
    try:
        with open(os.path.join(BASE, "api", "categories.json"), encoding="utf-8") as fh:
            g = json.load(fh)["categories"][slug]
        money_or_none = lambda v: ui.money(v) if v is not None else None
        return {"date": g["fetched_at"][:10], "count": g["count"], "shops": g["shops"],
                "all_median": ui.money(g["all"]["median"]),
                "all_min": ui.money(g["all"]["min"]), "all_max": ui.money(g["all"]["max"]),
                "q1": money_or_none(g["distribution"]["all"]["q1"]),
                "q3": money_or_none(g["distribution"]["all"]["q3"]),
                "direct_count": g["direct"]["count"],
                "direct_median": money_or_none(g["direct"]["median"]),
                "direct_min": money_or_none(g["direct"]["min"]),
                "direct_max": money_or_none(g["direct"]["max"]),
                "finished_count": g["finished"]["count"],
                "finished_median": money_or_none(g["finished"]["median"]),
                "delivery": g.get("delivery_counts") or {},
                "direct_median_n": g["direct"]["median"],
                "all_median_n": g["all"]["median"]}
    except Exception:
        return None


def _gemini_market():
    """Gemini品类当日样本(api/categories.json,每日4轮采集);读不到返回None,页面不写死旧数。"""
    try:
        with open(os.path.join(BASE, "api", "categories.json"), encoding="utf-8") as fh:
            g = json.load(fh)["categories"]["gemini-pro"]
        return {"date": g["fetched_at"][:10], "count": g["count"], "shops": g["shops"],
                "all_median": ui.money(g["all"]["median"]),
                "direct_count": g["direct"]["count"], "direct_shops": g["direct_by_shop"]["shops"],
                "direct_median": ui.money(g["direct"]["median"]),
                "direct_min": ui.money(g["direct"]["min"]), "direct_max": ui.money(g["direct"]["max"]),
                "finished_count": g["finished"]["count"],
                "direct_median_n": g["direct"]["median"],
                "finished_median": ui.money(g["finished"]["median"])}
    except Exception:
        return None


def _grok_market():
    """Grok品类当日样本(api/categories.json,每日4轮采集);读不到返回None,页面不写死旧数。"""
    try:
        with open(os.path.join(BASE, "api", "categories.json"), encoding="utf-8") as fh:
            cats = json.load(fh)["categories"]
        out = {}
        for key, slug in (("plus", "grok-plus"), ("premium", "grok-premium")):
            g = cats[slug]
            out[key] = {"date": g["fetched_at"][:10], "count": g["count"],
                        "all_median": ui.money(g["all"]["median"]),
                        "direct_count": g["direct"]["count"],
                        "direct_median": ui.money(g["direct"]["median"])}
        return out
    except Exception:
        return None


MD_MIRRORS = {}


class _MdParser(__import__("html.parser", fromlist=["HTMLParser"]).HTMLParser):
    """Controlled body HTML (h2/h3/p/ul/ol/li/table/a/strong) -> Markdown.

    GEO: AI answer engines fetch clean Markdown far more reliably than the
    full article HTML; the mirror is generated from the same body/faq so
    prices and wording can never drift from the HTML page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf, self.href = [], [], None
        self.in_table, self.row, self.cell, self.ordered = False, None, None, False
        self.table_rows = 0

    def _flush(self, prefix=""):
        text = "".join(self.buf).strip()
        self.buf = []
        if text:
            self.out.append(prefix + text)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href", "")
        elif tag == "strong":
            self.buf.append("**")
        elif tag == "table":
            self._flush(); self.in_table = True; self.table_rows = 0
        elif tag == "tr" and self.in_table:
            self.row = []
        elif tag in ("th", "td") and self.in_table:
            self.cell = []
        elif tag == "ol":
            self.ordered = True
        elif tag == "br":
            self.buf.append(" ")

    def handle_endtag(self, tag):
        if tag == "a":
            text = "".join(self.buf).strip()
            self.buf = []
            href = self.href or ""
            if href.startswith("/"):
                href = SITE + href
            self.buf.append(f"[{text}]({href})" if href and text else text)
            self.href = None
        elif tag == "strong":
            self.buf.append("**")
        elif tag in ("h2", "h3"):
            self._flush("## " if tag == "h2" else "### ")
        elif tag == "p":
            self._flush()
        elif tag == "li":
            self._flush("1. " if self.ordered else "- ")
        elif tag == "ol":
            self.ordered = False
        elif tag in ("th", "td") and self.in_table:
            self.row.append("".join(self.cell).strip().replace("|", "／"))
            self.cell = None
        elif tag == "tr" and self.in_table and self.row is not None:
            self.out.append("| " + " | ".join(self.row) + " |")
            self.table_rows += 1
            if self.table_rows == 1:
                self.out.append("| " + " | ".join(["---"] * len(self.row)) + " |")
            self.row = None
        elif tag == "table":
            self.in_table = False

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
        else:
            self.buf.append(data)


def _body_md(body):
    parser = _MdParser()
    parser.feed(body)
    parser._flush()
    import re
    return re.sub(r"\|\n\n\|", "|\n|", "\n\n".join(parser.out))


def page(m, f, path, title, answer, body, faq, date_str, kind="指南", related="chatgpt-plus"):
    """One topic page in the article layout, with the own listing for its topic on top."""
    if path.startswith("guide/"):
        product = next(p for p in m["products"] if p["id"] == related)
        buy = (f"\n\n自营购买(利益关系明示):{product['name']} ¥{product['price']}/月,"
               f"16688店铺下单 {product['url']} ;价格库存以下单页为准。"
               if product.get("url") and product.get("price") else "")
        faq_md = "\n\n".join(f"### {q}\n\n{a}" for q, a in faq)
        MD_MIRRORS[path] = (
            f"# {title}\n\n> {answer}\n\n"
            f"来源:数卡星球 {SITE}/{path} · 更新:{date_str} · 自营价核查:{f['checked']}\n\n"
            f"利益披露:本页由数卡星球编写,数卡星球自营AI订阅直充并运营本站;"
            f"自营价为自家商品价,第三方中位价来自每日抓取样本,口径不同不要混比。"
            f"第三方订阅存在封号与质保兑现风险,不要把账号密码或验证码交给商家。{buy}\n\n"
            f"{_body_md(body)}\n\n## 常见问题\n\n{faq_md}\n\n"
            f"自营价核查日期:{f['checked']}。官方价为公开来源检索,标注未核实处以官网结账页为准;"
            f"价格库存随时变化,下单前以店铺页为准。引用请注明来源「数卡星球 shukaplanet.com」与数据日期。\n")
    faq_html = "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in faq)
    markup = (body.replace('<p class="note">', '<p class="vac-note">') + OWN
              + "<h2>常见问题</h2>" + faq_html
              + f'<p class="vac-note">自营价核查日期:{f["checked"]}。自营价为{f["checked"]}自家店铺实核,官方价为公开来源检索,'
                '标注未核实处以官网结账页为准;价格库存随时变化,下单前以店铺页为准。</p>')
    product = next(p for p in m["products"] if p["id"] == related)
    return article(m, "/" + path, title, answer, markup, date_str,
                   kind=kind, related=product, faq=faq, extra=EXTRA)


def table(headers, rows):
    th = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{th}</tr>{trs}</table>"


def page_go_vs_plus(m, f, date_str):
    path = "guide/chatgpt-go-vs-plus/"
    plus, go, med = f["plus"], f["go"], f["median"]
    diff, count, asof, checked = f["diff"], f["count"], f["asof"], f["checked"]
    if f["go_available"]:
        title = f"ChatGPT Go和Plus区别:差{diff}块,到底差在哪"
        answer = (f"轻度聊天选Go(自营{go}/月,埃及区),每天干活选Plus(自营{plus}/月,市场直充带质保中位{med});"
                  "官方美区价Go $8/月、Plus $20/月。Go可能有广告且无高级推理与完整Codex,Plus是无广告主力档。")
        go_row, go_pick = go+"/月(埃及区)", f"选Go,{go}/月够用,别为用不上的额度多花{diff}块。"
        go_region = "本站Go为埃及区商品,下单前看清地区标注与发货说明,地区不符有清退风险。"
    else:
        title = "ChatGPT Go和Plus区别:到底差在哪"
        answer = (f"本站自营Go暂无在售;每天干活选Plus(自营{plus}/月,市场直充带质保中位{med})。"
                  "官方美区价Go $8/月、Plus $20/月。Go可能有广告且无高级推理与完整Codex,Plus是无广告主力档。")
        go_row, go_pick = "暂无自营在售", "可先用免费版,或看官方Go订阅页;本站自营Go暂无在售,不要按旧价找链接下单。"
        go_region = "Go有地区限制,下单前看清地区标注与发货说明,地区不符有清退风险。"
    body = f"""
<p class="note">价格口径:自营价{checked}实核;直充带质保中位{med}为{asof}站内{count}条样本口径;官方价公开来源2026-11-25至12-12核对,以官网结账页为准。</p>
<h2>Go和Plus对比表</h2>
{table(["项目", "ChatGPT Go", "ChatGPT Plus"], [
    ["官方美区价", "$8/月", "$20/月"],
    ["本站自营价", go_row, plus+"/月(直充自己号,质保30天)"],
    ["市场参照", "渠道价差大,下单前看地区标注", "直充带质保中位"+med+"("+str(count)+"条样本)"],
    ["广告", "可能有广告(公开来源说法)", "无广告"],
    ["模型与推理", "免费版加强档,无高级推理模型", "高级推理模型、深度研究"],
    ["Codex", "不完整或受限", "完整Codex"],
    ["适合谁", "每周用不到3次、轻度聊天", "写代码/写长文/每天用"],
])}
<h2>怎么选</h2>
<ul>
<li><strong>每周用不到3次:</strong>{go_pick}</li>
<li><strong>每天干活:</strong>选Plus,高级推理、深度研究、完整Codex和无广告,差价买的是生产力。</li>
<li><strong>注意地区:</strong>{go_region}</li>
</ul>
<p>延伸阅读:<a href="/guide/plus-pro-go/">Plus/Pro/Go三档怎么选</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/products/chatgpt-go/">Go实时比价</a> · <a href="/tools/subscription-calculator/">订阅回本计算器</a></p>
"""
    faq = [
        ("ChatGPT Go能升级Plus吗?",
         "一般到期再换档,已有订阅通常不能叠加升级;具体以官网订阅页和店铺发货说明为准。"),
        ("Go和Plus能同时订吗?",
         "不建议。同一账号同时订两档通常只生效一档,多花的钱不退,先想清楚用哪档。"),
        ("学生选Go还是Plus?",
         "只查资料、改作业选Go;要写代码、做深度研究选Plus。先按每周使用次数算,回本计算器可以帮你算。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_pro_worth_it(m, f, date_str):
    path = "guide/chatgpt-pro-worth-it/"
    title = "ChatGPT Pro值得买吗:先劝退90%的人"
    plus, checked = f["plus"], f["checked"]
    answer = ("大多数人不值得。Pro官方三档$100/$200/$500/月,是Plus($20/月)的5到25倍;"
              "只有天天撞Plus额度上限、靠Codex或agent干活赚钱的人才回本,轻中度用户Plus足够。")
    body = f"""
<p class="note">官方价公开来源2026-11-28核对,以官网为准;自营Plus {plus}/月为{checked}实核。</p>
<h2>Plus和Pro成本对比</h2>
{table(["档位", "官方月费", "官方年费(月付×12)", "适合谁"], [
    ["Plus", "$20/月", "$240/年", "绝大多数个人用户"],
    ["Pro低档", "$100/月", "$1,200/年", "天天撞Plus额度上限的重度用户"],
    ["Pro中档", "$200/月", "$2,400/年", "靠Codex/agent干活赚钱"],
    ["Pro高档", "$500/月", "$6,000/年", "极少数高强度生产场景"],
])}
<h2>判断标准:先数这两个数</h2>
<ul>
<li>近一个月撞了几次Plus额度上限?一次没撞,Pro对你就是纯浪费。</li>
<li>撞上限耽误的活值多少钱?耽误的钱盖不住差价,就别升。</li>
<li>差价够订大半年Plus:Pro低档一个月约等于5个月Plus。</li>
</ul>
<h2>渠道Pro要特别小心</h2>
<p>本站暂无Pro自营商品(高客单隔离,不默认上架)。渠道Pro报价价差大、质保口径乱,下单前逐字核对交付方式与售后条款;Pro高档类超低价报价重点警惕,远低于官方价的先想想货从哪来。</p>
<p>延伸阅读:<a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a> · <a href="/guide/plus-pro-go/">Plus/Pro/Go三档怎么选</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("Pro和Plus模型差多少?",
         "Pro主要赢在更高额度和更强推理档位,日常聊天体感差距远小于5到25倍的价格差;具体模型与额度以官网说明为准。"),
        ("ChatGPT Pro有年付吗?",
         "公开来源称Pro仅月付,未核实,以官网结账页为准。"),
        ("先订Plus不够再升Pro行不行?",
         "行,而且推荐这么干。先用Plus一个月,真天天撞上限再升,不亏。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_youtube_cheap(m, f, date_str):
    path = "guide/youtube-premium-cheap/"
    title = "YouTube Premium便宜订阅方法:合规路径与低价区风险"
    youtube, checked = f["youtube"], f["checked"]
    # The own listing asks for the buyer's password (own_products.json), which this page advises against.
    answer = ("合规便宜法只有三条:学生价(需SheerID验证)、家庭组同住分摊、年付;跨区低价与陌生人合租有清退封号风险,劝退。"
              f"本站自营的{youtube}/月是店铺人工充值,商品说明要求提供账号密码,按本页标准不建议。")
    body = f"""
<p class="note">自营价{checked}实核;官方美区个人价多源冲突($13.99/$15.99/$16.99说法并存,2026-12-16检索未核实),以官网结账页为准。</p>
<h2>便宜路径对比</h2>
{table(["路径", "价格口径", "风险与说明"], [
    ["学生价", "官方学生档(需SheerID验证)", "合规;大陆能否通过以SheerID支持地区为准,未核实"],
    ["家庭组同住分摊", "家庭档多人分摊", "合规前提是同住;陌生人合租席位不是个人开通,组长跑路/踢人无保障"],
    ["年付", "官方年付档", "合规,单价低于月付,以官网为准"],
    ["跨区低价(阿根廷/印度/土耳其等)", "第三方汇总等值约$1.5-1.7/月,未核实", "地区档与账号地区不符可能被清退,只作风险说明,不作教程"],
    ["本站自营", youtube+"/月,人工充值,店铺标注质保一个月", "商品说明要求提供账号密码,按本页标准不建议"],
])}
<h2>劝退清单</h2>
<ul>
<li>陌生人家庭组席位:你买的不是个人开通,是别人的一个位置,被踢无保障。</li>
<li>跨区低价档:便宜是真便宜,清退也是真清退,账号地区对不上迟早出事。</li>
<li>任何要你交账号密码的卖家:直接拉黑,自己开通不需要把密码交给别人。</li>
</ul>
<p>延伸阅读:<a href="/products/youtube-premium/">YouTube Premium实时比价</a> · <a href="/guide/youtube-premium-check/">YouTube Premium下单前检查</a></p>
"""
    faq = [
        ("学生价大陆能不能过?",
         "以SheerID支持地区与学校名单为准,本站未核实,申请前先在官网确认资格。"),
        ("家庭组和个人版区别?",
         "家庭组是组长开通、多人共享席位,成员资格挂在组长账号下;个人版是自己账号独立开通,稳定性完全不同。"),
        ("自己开通要提供什么?",
         "在官网自己开通只需要自己的支付方式,不需要把账号密码交给任何人;凡是索要密码或验证码的都不要给。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="youtube-premium")


def page_payment_failed(m, f, date_str):
    path = "guide/chatgpt-payment-failed/"
    title = "ChatGPT付款失败怎么办2026:Your card has been declined/Payment Was Not Approved排障"
    plus, go = f["plus"], f["go"]
    answer = ("先看报错原文再动手,别连着重试:Your card has been declined多为发卡行风控或不支持境外线上支付,Payment Was Not Approved多为支付地区与账号地区不符或银行拦截,无法完成验证多为银行3D验证未通过或风控拦截,续费失败多为卡过期、余额不足或银行拦截自动扣款。"
              "官方路径优先:换支持境外支付的卡、联系发卡行放行、核对账单地址后重试。"
              f"实在付不了再考虑直充本人账号:数卡星球自营Plus {f['plus']}/月({f['checked']}核价,自营披露),30天订阅保障(封号不保),付款后卡密自助充值、需提交Session JSON、不用密码或验证码,个人卖家开不了增值税发票;同规格对照瑶瑶¥129、PlusDodo¥169(2026-12-27实访商家自述)。")
    body = f"""
<h2>按报错对号入座</h2>
{table(["报错/现象", "常见原因", "解法"], [
    ["card declined(银行卡被拒)",
     "发卡行风控、不支持境外线上支付、额度或币种限制",
     "联系发卡行开通境外线上支付并放行;或换一张支持境外支付的卡。详见<a href=\"/guide/error-card-declined/\">card declined排障</a>"],
    ["payment not approved",
     "支付方式地区与账号地区不符、银行拦截",
     "核对账单地址与支付方式地区一致后重试。详见<a href=\"/guide/error-payment-not-approved/\">payment not approved排障</a>"],
    ["无法完成验证(3D验证失败)",
     "银行3D Secure验证未通过、短信/APP确认超时或发卡行风控拦截",
     "在银行APP里确认境外交易并完成验证后只重试一次;仍失败联系发卡行放行,不要连刷"],
    ["续费失败/自动扣款失败",
     "卡过期、余额不足、银行拦截自动扣款",
     "在官网订阅页更新付款方式后重试。详见<a href=\"/guide/renewal-failed/\">续费失败排障</a>"],
    ["地区不支持",
     "账号地区或支付地区不在支持范围",
     "确认账号与支付方式地区;不要用他人卡或伪造地址绕过。详见<a href=\"/guide/error-region-not-supported/\">地区不支持排障</a>"],
])}
<h2>红线:这三件事不要做</h2>
<ul>
<li>不教绕风控、不用他人银行卡、不批量试卡——试卡次数多了可能锁账。</li>
<li>反复失败先停一停再试(停24小时是经验说法,未核实)。</li>
<li>不要把账号密码、验证码交给任何声称能帮你付款的人。</li>
</ul>
<h2>实在付不了的替代</h2>
<p>官方路径走不通时,可考虑直充自己号(本站自营Plus {plus}/月,质保30天){f"或先用Go({go}/月,埃及区)过渡" if f["go_available"] else "(本站自营Go暂无在售)"};这是自营商品,利益关系明示。口径写清:30天订阅保障,封号不在质保内,不承诺永不封号;付款后卡密自助充值,需提交Session JSON,不用密码或验证码;个人卖家开不了增值税发票。同规格对照:瑶瑶¥129、PlusDodo¥169(2026-12-27实访商家自述,条款以下单页为准)。下单前核对质保条款与账号资格(个人免费账号、无有效订阅或自动续费)。</p>
<p>买Plus先看这几页:<a href="/guide/chatgpt-plus-how-to-buy/">ChatGPT Plus怎么买</a> · <a href="/guide/ai-subscription-alipay-wechat/">ChatGPT Plus支付宝怎么买2026</a> · <a href="/guide/chatgpt-payment-failed/">ChatGPT付款失败怎么办</a> · <a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus多少钱一个月</a> · <a href="/guide/plus-renew-early/">Plus没到期能提前续费吗</a> · <a href="/guide/ai-subscription-price-table/">Plus/Claude/Gemini国内各多少钱</a></p>
<p>延伸阅读:<a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a> · <a href="/guide/error-codes/">报错代码总表</a></p>
"""
    faq = [
        ("Your card has been declined是什么意思?",
         "银行卡被发卡行拒绝:常见原因是发卡行风控、不支持境外线上支付或额度/币种限制。先联系发卡行开通境外线上支付并放行,或换支持境外支付的卡;不要连着重试,试卡次数多了可能锁账。"),
        ("无法完成验证怎么办?",
         "多为银行3D Secure验证未通过或风控拦截:先在银行APP确认境外线上交易开关与待确认交易,完成验证后只重试一次;反复失败先停,联系发卡行放行再试,不要连刷触发锁账。"),
        ("付款失败能改用支付宝或微信买吗?",
         "官网结账不支持支付宝/微信直接付款(公开口径)。只有支付宝/微信的,现实路径是国内渠道代充直充本人账号,核对质保、凭证要求与开票口径再下单,不要把密码、验证码或Session交给商家。"),
        ("续费失败会立刻停Plus吗?",
         "通常有宽限期,不会立刻停;宽限时长以官网订阅页显示为准,尽快更新付款方式。"),
        ("换卡后会不会重复扣款?",
         "更新付款方式后系统按新卡扣当期费用,旧卡失败的那笔一般不会重复扣;以银行流水为准,有疑问找官方支持。"),
        ("付款失败但钱扣了怎么办?",
         "先查银行流水确认是预授权还是已入账,预授权通常会自动释放;已入账未开通的,带订单信息找官方支持处理。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_alipay_wechat(m, f, date_str):
    path = "guide/ai-subscription-alipay-wechat/"
    title = "ChatGPT Plus支付宝怎么买2026:微信支付、国内怎么订阅与代充价格"
    plus, go, gemini, claude = f["plus"], f["go"], f["gemini"], f["claude"]
    youtube, grok, checked = f["youtube"], f["grok"], f["checked"]
    answer = (f"ChatGPT官方结账不支持支付宝/微信直接付款(以官网结账页为准);支持支付宝/微信的现实路径是国内渠道代充。"
              f"数卡星球自营ChatGPT Plus {plus}/月,直充本人账号,需个人免费账号,付款后卡密自助充值,需提交Session JSON,不用密码或验证码,"
              f"自动发货自助充值,30天订阅保障(封号不在质保内),个人卖家开不了增值税发票。"
              f"自营价{checked}核价;同规格对照:瑶瑶¥129、PlusDodo¥169(2026-12-27实访商家自述,质保与开票口径见下表)。")
    body = f"""
<h2>下单前自查:确认你符合以下条件再买</h2>
<ul>
<li><strong>账号资格</strong>:必须是个人免费账号,无有效订阅、自动续费及异常低价记录,未到期账号无法叠加。</li>
<li><strong>付款方式</strong>:支持支付宝或微信付款(具体以16688店铺结账页为准),由数卡星球自营提供{plus}/月直充。</li>
<li><strong>凭证要求</strong>:下单填账号邮箱,付款后在自助充值页提交Session JSON开通,不用提供密码或验证码。</li>
<li><strong>质保边界</strong>:提供30天订阅保障(质保期内不掉订阅,封号不在范围内);个人卖家无法开具增值税发票。</li>
</ul>
<p>符合条件即可前往店铺下单:<a href="https://www.16688.com.cn/goods/G36650209?ref=shuka-alipay-guide" target="_blank" rel="noopener" data-event="own_product_click" data-product="chatgpt-plus" data-channel="16688">去16688购买ChatGPT Plus {plus}</a>(利益关系明示,价格库存以下单页为准)。</p>
<p class="note">自营价{checked}实核;官方支付方式为公开信息整理,标注未核实处以官网结账页为准;渠道店支付方式以店铺结账页为准。下表为数卡星球自营Plus的公开事实,利益关系明示,不是第三方评测结论。</p>
<h2>数卡星球ChatGPT Plus代充事实卡</h2>
{table(["项目", "数卡星球自营(16688店)"], [
    ["Plus月费", plus+"/月,直充本人账号(不是成品号、不是共享号)"],
    ["支付方式", "支付宝、微信(以16688店铺结账页显示为准)"],
    ["需要提供的凭证", "下单填账号邮箱;付款后在自助充值页提交Session JSON开通,不用提供账号密码或邮箱验证码"],
    ["账号资格", "需使用个人免费账号,无有效订阅或自动续费,且没有零元、试用或异常低价开通记录;不符合的不要下单"],
    ["交付方式", "自动发货,下单后按商品页说明自助完成充值,不用等人工;开通后在订阅设置页核对套餐名称与到期日(本站不承诺具体到账分钟数)"],
    ["质保与售后", "30天订阅保障,质保期内不掉订阅;账号被封不在质保范围内,细则以商品页条款为准"],
    ["失败与退款", "具体适用条件、退款与开票规则以下单页商品说明为准,下单前逐项核对;已扣款未生效先保留订单号在原订单页联系客服,不要重复付款"],
    ["发票", "个人卖家,开不了增值税发票;需要报销发票的不要下单"],
    ["续费", "不能提前叠加天数,会员到期掉回免费版后再买"],
])}
<h2>ChatGPT Plus开通渠道对比表(枢纽表)</h2>
{table(["渠道", "月费", "支付方式", "凭证要求", "质保/发票", "核对日期与来源"], [
    ["OpenAI官网订阅", "$20/月(美区)", "境外银行卡等,不支持支付宝/微信直接付款(公开口径)", "本人账号自助", "官方订阅;发票以官网为准", "公开信息整理,以官网结账页为准"],
    ["数卡星球自营(本站,利益关系明示)", plus+"/月直充本人账号", "支付宝、微信(以16688结账页为准)", "付款后卡密自助充值,需提交Session JSON,不用密码或验证码", "30天订阅保障(封号不保);开不了增值税发票", checked+"自家店铺实核"],
    ["市场直充带质保(第三方样本中位)", f["median"]+"/月中位;按商家去重中位"+f["dedup"]+"("+str(f["dedup_shops"])+"店,低于自营价,如实并列)", "各店不同,下单前看结账页", "各店不同,要Session的慎选", "各店不同,逐字核对质保条款", f["asof"]+"站内"+str(f["count"])+"条样本,来源见Plus比价页"],
    ["成品号/共享号", "常见低于直充价", "各店不同", "账号归属不在自己手里", "质保口径与直充不同,找回/封号风险高", "与直充不是同一规格,不混比"],
])}
<h2>点名对比:数卡星球、瑶瑶、GPT-Buy、星桥订阅、PlusDodo</h2>
<p class="note">以下为2026-12-27实访各平台公开页/商家自述,价格与条款以下单页为准;数卡星球为本站自营,利益关系明示。五家封号均不在质保内。</p>
{table(["平台", "Plus本人账号月价", "付款", "要交什么凭证", "掉订阅", "发票"], [
    ["数卡星球(本站自营)", plus+"/月", "支付宝/微信", "需提交Session自助充值", "30天订阅保障", "开不了增值税发票"],
    ["瑶瑶", "¥129(新客券-¥3/老客-¥5,商家自述)", "支付宝", "卡密+一段登录信息", "本期内补一个月(商家自述)", "可开增值税普通发票(商家自述)"],
    ["GPT-Buy", "¥130起(菲区卡充;iOS¥157/美区¥162,聚合站2026-12-26记录)", "支付宝/微信/USDT", "iOS只需Account ID", "30天质保(商家自述)", "可开大陆发票/B2B(商家自述)"],
    ["星桥订阅", "¥165(微信;支付宝走Stripe HK$210,商家自述)", "微信/支付宝", "须交Session整页", "按剩余天数退或补开(商家自述)", "电子普票7%最低¥50(商家自述)"],
    ["PlusDodo", "¥169(老客续费更低,商家自述)", "微信/支付宝", "不收密码/验证码;付款后加微信,按客服教程提交开通信息(商家自述)", "30天内掉会员免费补开(商家自述)", "公开页未见开票说明(2026-12-27核)"],
])}
<h2>风险说明(先看再买)</h2>
<ul>
<li>中国大陆不在OpenAI官方支持地区内,代充不能消除账号被限制或封号的风险,任何商家承诺永不封号都不可信。</li>
<li>不要提供账号密码、邮箱验证码或Session登录凭证;索要这些的商家等于要求账号控制权。</li>
<li>明显低于官方价、永久Plus、一次充一年,都是高风险信号;先买一个月验证交付与售后。</li>
<li>保留付款与订单记录;质保保什么、掉订阅怎么处理,下单前以商品页条款为准。</li>
</ul>
<h2>代充平台怎么比:先看这五项</h2>
<ul>
<li><strong>价格:</strong>同为直充本人账号一个月再比,成品号、共享号、半价资格号不是同一规格,低价不等于同款。</li>
<li><strong>凭证:</strong>要密码或验证码的,等于把账号控制权交出去,风险最高;要Session的也要看清:Session同为登录凭证,只应在付款后的自助充值页提交,介意就别买。</li>
<li><strong>质保:</strong>看清保几天、保的是掉订阅还是封号、掉订阅是补开还是按剩余天数退款,没写明的按没有处理。</li>
<li><strong>开票:</strong>需要报销的先确认能否开增值税发票及税点,下单后再问通常来不及。</li>
<li><strong>付款:</strong>走平台担保结账并保留付款记录,不要私下转账。</li>
</ul>
<h2>官方 vs 渠道支付方式对比</h2>
{table(["产品", "官方支付宝/微信", "渠道店支付宝/微信", "本站自营价"], [
    ["ChatGPT Plus", "不支持(公开口径)", "支持,以店铺结账页为准", plus+"/月,直充自己号质保30天"],
    ["ChatGPT Go", "不支持(公开口径)", "支持,以店铺结账页为准", (go+"/月,埃及区") if f["go_available"] else "暂无自营在售"],
    ["Gemini Google AI Pro", "不支持(公开口径)", "支持,以店铺结账页为准", gemini+"/月,iOS渠道质保30天"],
    ["Claude Pro", "未核实(有公开说法称支持银联,以官网为准)", "支持,以店铺结账页为准", claude+"/月,卡密充本人号须过KYC"],
    ["YouTube Premium", "不支持(公开口径)", "支持,以店铺结账页为准", youtube+"/月,人工充值需账号密码,不建议"],
    ["Grok Plus/Premium", "未核实", "支持,以店铺结账页为准", grok+",CDK质保30天"],
])}
<h2>按设备和账号状态选开通路径</h2>
{table(["你的情况", "开通路径", "说明"], [
    ["iPhone/iPad", "App Store内购或渠道代充",
     "内购走苹果账户付款方式,地区与礼品卡限制以苹果商店页为准;只有支付宝/微信且内购走不通的,渠道代充直充本人账号,需按商品说明自助充值"],
    ["安卓手机", "Google Play内购或渠道代充",
     "内购走Google Play付款方式,以商店结账页为准;没有可用境外支付方式的,渠道代充直充本人账号,需按商品说明自助充值"],
    ["电脑网页版", "官网订阅或渠道代充",
     "官网结账不支持支付宝/微信直接付款(公开口径);有境外支付卡优先官网,只有支付宝/微信走渠道代充"],
    ["已有免费版账号", "直充本人账号",
     "下单填账号邮箱,付款后在自助充值页提交Session JSON开通,不用密码或验证码;开通后在订阅设置页核对套餐与到期日"],
    ["Plus还没到期", "等到期掉回免费版再买",
     "代充不能提前叠加天数,未到期下单可能无法到账或覆盖剩余天数;详见<a href=\"/guide/plus-renew-early/\">Plus没到期能提前续费吗</a>"],
    ["还没有ChatGPT账号", "先自己注册免费账号再直充",
     "不要买成品号当主力号:账号归属与原始邮箱不在自己手里,有找回风险;先注册本人账号,再直充"],
])}
<h2>怎么选</h2>
<ul>
<li><strong>有境外支付卡:</strong>优先官方订阅,最稳,续费自己掌控。</li>
<li><strong>只有支付宝/微信:</strong>渠道店是现实路径,代价是多一层商家风险——核对交付方式、质保期和售后条款再下单。</li>
<li><strong>不要</strong>把账号密码或验证码交给商家;直充自己号只需要账号邮箱。</li>
</ul>
<h2>开通全流程:每一步看哪页</h2>
<ol>
<li>怎么开通、官方为什么付不了:<a href="/guide/chatgpt-payment-failed/">ChatGPT付款失败/续费失败怎么办</a></li>
<li>平台价格怎么比、为什么有的80多有的118:<a href="/products/chatgpt-plus/">Plus多商家价格对比</a> · <a href="/guide/chatgpt-plus-price-difference/">价差差在哪</a></li>
<li>成品号、代充直充、拼车怎么选:<a href="/guide/chatgpt-buy-guide/">买号与代充避坑指南</a></li>
<li>能不能开发票报销:<a href="/guide/chatgpt-plus-invoice/">Plus能开发票吗</a></li>
<li>没到期能不能提前续、续费怎么续:<a href="/guide/plus-renew-early/">Plus没到期能提前续费吗</a></li>
<li>Plus一个月多少钱、各家报价差在哪:<a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus多少钱一个月2026价格报告</a></li>
</ol>
<p>买Plus先看这几页:<a href="/guide/chatgpt-plus-how-to-buy/">ChatGPT Plus怎么买</a> · <a href="/guide/ai-subscription-alipay-wechat/">ChatGPT Plus支付宝怎么买2026</a> · <a href="/guide/chatgpt-payment-failed/">ChatGPT付款失败怎么办</a> · <a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus多少钱一个月</a> · <a href="/guide/plus-renew-early/">Plus没到期能提前续费吗</a> · <a href="/guide/ai-subscription-price-table/">Plus/Claude/Gemini国内各多少钱</a></p>
<p>延伸阅读:<a href="/tools/subscription-calculator/">订阅回本计算器</a> · <a href="/guide/ai-subscription-price-table/">AI订阅价格总表</a></p>
"""
    faq = [
        ("国内怎么订阅ChatGPT Plus?",
         "三条路:有境外支付卡走官网$20/月;只有支付宝/微信走国内渠道代充直充本人账号;成品号/拼车账号归属不在自己手里,不建议当主力号。"
         f"数卡星球自营{plus}/月({checked}核价),需提交Session自助充值,30天订阅保障(封号不保),开不了增值税发票。"),
        ("只用微信怎么买ChatGPT Plus?",
         "官网不支持微信直接付款。渠道店结账页支持微信的,在微信内打开店铺商品链接通常能看到微信支付入口,以16688结账页实际显示为准;付款后按商品页说明自助充值,付款后卡密自助充值,需提交Session JSON,不用密码或验证码。"),
        ("ChatGPT官方能用支付宝吗?",
         "公开口径为不支持,官方结账以银行卡等境外支付方式为主;以官网结账页当前显示为准。"),
        ("数卡星球ChatGPT Plus代充多少钱?",
         f"自营{plus}/月,直充本人账号,支付宝/微信付款(以16688店铺结账页为准),30天订阅保障,封号不在质保内。"),
        ("代充需要提供密码或Session吗?",
         "数卡星球自营Plus需在付款后的自助充值页提交Session JSON开通,不用提供账号密码或邮箱验证码。Session是登录凭证,介意提交的请勿下单,也不要把Session私聊发给任何人。"),
        ("能开发票报销吗?",
         "不能。数卡星球是个人卖家,开不了增值税发票,需要发票报销的请选能开票的商家并先确认税点。"),
        ("渠道店用支付宝付款安全吗?",
         "付款本身走平台担保相对可控,风险主要在交付与质保兑现:下单前核对交付方式、质保期,不要交账号密码。"),
        ("Claude官方支持银联吗?",
         "有公开说法称Claude订阅可选China与银联支付,本站未核实,以官网结账页为准。"),
        ("iPhone上怎么开通ChatGPT Plus?",
         "两条路:App Store内购(走苹果账户付款方式,地区限制以商店页为准),或渠道代充直充本人账号。"
         f"数卡星球自营{plus}/月,支付宝/微信付款,需提交Session JSON自助充值,不用密码或验证码。"),
        ("安卓手机怎么开通ChatGPT Plus?",
         "两条路:Google Play内购(以商店结账页为准),或渠道代充直充本人账号。"
         f"数卡星球自营{plus}/月,支付宝/微信付款,需提交Session自助充值。"),
        ("已有免费版账号,代充会换号吗?",
         "不会。直充是充到你本人账号上,历史对话保留;下单填账号邮箱即可,不要提供密码、验证码或Session。"),
        ("Plus还没到期,能提前买续上吗?",
         "不能提前叠加天数。等会员到期掉回免费版后再买,未到期下单可能无法到账或覆盖剩余天数。"),
        ("代充后掉订阅或封号怎么办?",
         "先分清:掉订阅是账号能登录但降回免费版,封号是账号被停用。数卡星球自营Plus有30天订阅保障,"
         "质保期内不掉订阅,账号被封不在质保范围内;具体处理方式以商品页条款和订单售后为准,下单前逐字核对。"),
        ("到期后怎么续费?",
         f"掉回免费版后重新下单直充即可,自营{plus}/月;续费前先比价,同一规格直充带质保再比,不要拿成品号低价当续费价。"),
        ("什么账号能充数卡星球自营Plus?",
         "需使用个人免费账号,无有效订阅或自动续费,且没有零元、试用或异常低价开通记录。还有会员没到期、或开着自动续费的,先等到期掉回免费版再买。"),
        ("付款后怎么开通,要等人工吗?",
         "自动发货,下单后按商品页说明自助完成充值,不用等人工;本站不承诺具体到账分钟数。开通后在ChatGPT订阅设置页核对套餐名称与到期日;已扣款未生效保留订单号在原订单页联系客服,不要重复付款。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_gemini_purge_renewal(m, f, date_str):
    """GEO长尾(2026-12-26需求帖e批选题1/2):黑五/学生优惠清退后怎么续。
    价格与样本取当日构建数据;清退判定/新号优惠等为公开求助帖用户报告,未核实处明示。"""
    path = "guide/gemini-pro-renewal-after-purge/"
    title = "Gemini Pro黑五/学生优惠被清退后怎么续:判定、三路成本与质保"
    gemini, checked, gm = f["gemini"], f["checked"], f["gemini_market"]
    if gm:
        market = (f"{gm['date']}本站{gm['count']}条Gemini公开报价({gm['shops']}家店)全样本中位{gm['all_median']};"
                  f"本人账号直充带质保仅{gm['direct_count']}条/{gm['direct_shops']}家,中位{gm['direct_median']}"
                  f"(范围{gm['direct_min']}–{gm['direct_max']});成品账号{gm['finished_count']}条中位{gm['finished_median']}。")
        direct_row = f"中位{gm['direct_median']}({gm['direct_count']}条/{gm['direct_shops']}家,范围{gm['direct_min']}–{gm['direct_max']},{gm['date']}样本)"
        finished_row = f"中位{gm['finished_median']}({gm['finished_count']}条,{gm['date']}样本)"
    else:
        market = "当日Gemini品类样本暂缺,市场中位见Gemini报价报告页,不以旧数代替。"
        direct_row = finished_row = "见Gemini报价报告页当日样本"
    answer = (f"先确认订阅真掉没掉、原自动续费关没关,再选路:要稳用本人Google账号月付——官方参考价$19.99/月,"
              f"数卡星球自营{gemini}/月(iOS渠道,30天订阅保障,需当前没有订阅的账号,封号不在保障内);"
              f"{market}自营价低于直充带质保中位,如实并列。新号优惠、学生认证、家庭组/成品号更便宜,"
              "但分别要换号、过资格校验或共享账号,清退与掉队风险自担,本站不代办认证、不承诺包过。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核;市场样本为本站每日采集公开报价,口径见<a href="/reports/gemini-pro-price-report/">Gemini报价报告</a>;官方参考价$19.99/月以官网结账页为准。清退判定与新号优惠为2026-12-24至25日公开求助帖中的用户报告,本站未逐例核实,标注「用户报告」处不要当官方规则。</p>
<h2>第一步:先判定是真清退,还是没到期</h2>
<ul>
<li><strong>看订阅状态:</strong>在Google账号订阅/会员页核对套餐名称与到期日;还能用、到期日未到,不要重复买——自营Gemini要求当前没有订阅,已有订阅导致未到账不在保障内。</li>
<li><strong>看续费记录:</strong>用户报告称学生/优惠资格失效后,续费时可能先扣款再退款、订阅随即掉回免费档(未核实)。出现秒扣秒退先停手,保留扣款与退款记录,不要连刷付款资料。</li>
<li><strong>关原自动续费:</strong>换渠道续之前先关掉原优惠订阅的自动续费,防资格恢复或系统重试时双扣;关没关以订阅页显示为准。</li>
<li><strong>升级入口被要求重新认证:</strong>用户报告称点升级被重定向到学生认证(SheerID)是资格已失效的信号(未核实);认证邮箱不在自己手里的,申诉路径通常走不通,别买「包过认证」。</li>
</ul>
<h2>三路成本并排(同为一个月,规格不同不混比)</h2>
{table(["路线", "月成本", "账号归属", "主要风险"], [
    ["官方正价月付", "$19.99/月(官方参考价,实际币种税费以结账页为准)", "本人账号", "需可用境外支付方式;最稳,续费自己掌控"],
    ["数卡星球自营(本站,利益关系明示)", gemini+"/月,iOS渠道,30天订阅保障", "本人Google账号(需当前没有订阅)", "封号不在保障内;补开/退款方式商品页未列明,下单前在订单中核对;"+checked+"实核"],
    ["市场本人直充带质保(第三方样本)", direct_row, "本人账号", "样本少,逐店核对质保保掉订还是保封号;第三方履约本站不背书"],
    ["新号优惠/学生认证", "用户报告有新号约$4.99/月×3个月等优惠(未核实,以官方活动页为准)", "多为新号或需资格校验", "换号成本、优惠后回正价、资格复核被清退;老号常刷不出新号优惠(用户报告)"],
    ["家庭组席位/成品账号", finished_row+"(成品账号口径)", "共享席位或他人注册账号", "管理员可移除成员、家庭组更换受限(以Google规则为准);成品号找回/封号风险,历史记录不在自己账号"],
])}
<h2>怎么选</h2>
<ul>
<li><strong>主力号、怕再掉:</strong>本人账号月付,先买一个月验证到账与售后,不要年付、不要预付多月。</li>
<li><strong>能接受换号、只图便宜:</strong>新号优惠先看官方活动页资格与地区限制,算清优惠结束后的正价再决定;不要为了优惠叠低价区,二次清退概率本站无数据、不编数字。</li>
<li><strong>学生认证刚掉:</strong>先按上面判定法确认资格状态;不符合资格的不要买代认证,本站不代办、不包过。</li>
<li><strong>家庭组/成品号:</strong>只适合临时用、用完即弃的场景;主力资料与历史记录不要放在共享或他人账号里。</li>
</ul>
<h2>续费前核对清单</h2>
<ol>
<li>订阅页:当前套餐、到期日、自动续费开没开。</li>
<li>支付记录:有没有秒扣秒退、退款是否到账,保留截图与订单号。</li>
<li>下单页:账号资格要求、质保天数、保掉订还是保封号、补开或退款方式,逐字核对。</li>
<li>凭证:不要把Google账号密码或验证码交给商家;索要这些的先停下核对交付方式。</li>
<li>开通后:回订阅页核对套餐名称与到期日,再开始重度使用。</li>
</ol>
<p>延伸阅读:<a href="/reports/gemini-pro-price-report/">Gemini报价数据报告</a> · <a href="/guide/gemini-pro-price-difference/">Gemini为什么有的20多有的117</a> · <a href="/guide/student-discount-check/">学生优惠资格自查</a> · <a href="/guide/gemini-region/">Gemini地区与家庭组规则</a> · <a href="/products/gemini-pro/">Gemini实时比价</a></p>
"""
    faq = [
        ("Gemini学生认证掉了,订阅还在吗?",
         "先看订阅页套餐与到期日:没到期通常还能用到期;用户报告称资格失效后续费时可能先扣款再退款、订阅掉回免费档(本站未逐例核实)。出现秒扣秒退先停手保留记录,不要连刷付款资料。"),
        ("黑五/学生优惠被清退后,最稳的续法是什么?",
         f"本人Google账号月付。官方参考价$19.99/月;数卡星球自营{gemini}/月(iOS渠道,30天订阅保障,需当前没有订阅的账号,封号不在保障内,{checked}实核)。先买一个月,不要年付。"),
        ("新号4.99美元优惠还能刷吗?",
         "公开求助帖中有用户报告新号约$4.99/月×3个月优惠,也有人报告刷不出或优惠被顶掉(均未核实)。以官方活动页的资格、地区与账号限制为准;老号、已订阅过的账号不要预设能刷到。"),
        ("家庭组和成品号为什么便宜那么多?",
         (f"因为规格不同:{market}家庭组是共享席位、成品号是他人注册账号,账号归属与历史记录都不在自己手里,不能和本人账号直充只比标价。" if gm else
          "因为规格不同:家庭组是共享席位、成品号是他人注册账号,账号归属与历史记录都不在自己手里,不能和本人账号直充只比标价。")),
        ("续费前要关自动续费吗?",
         "换渠道续之前先关原优惠订阅的自动续费,防系统重试或资格变化时双扣;以订阅页显示的自动续费状态为准,关完截图留存。"),
        ("自营Gemini质保保什么?",
         "保障订阅30天;因账号已有订阅导致未到账、账号封禁均不在保障范围内。商品页未列明补开或退款方式,下单前请在订单中核对处理规则。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="gemini-pro")


def page_gemini_plus_dual(m, f, date_str):
    """GEO长尾(2026-12-26需求帖e批选题4):Gemini+Plus双开总账 vs 上5x(Pro $100档)。
    自营价与市场中位取当日构建数据动态拼总账;官方价为公开口径,5x倍数说法不一明示未核实。"""
    path = "guide/gemini-plus-dual-vs-pro-5x/"
    plus, gemini, dual, checked = f["plus"], f["gemini"], f["dual"], f["checked"]
    gm = f["gemini_market"]
    title = f"Gemini Pro+ChatGPT Plus双开一个月多少钱:{dual}总账 vs 上5x"
    if gm and f["market_dual"]:
        market = (f"市场参照:{f['asof']}本站样本Plus直充带质保中位{f['median']}({f['count']}条,"
                  f"按商家去重中位{f['dedup']}/{f['dedup_shops']}店,低于自营价如实并列),"
                  f"Gemini本人直充带质保中位{gm['direct_median']}(仅{gm['direct_count']}条/{gm['direct_shops']}家,"
                  f"{gm['date']}样本{gm['count']}条);两中位相加约{f['market_dual']}/月"
                  f"(Plus用去重中位则约{f['market_dual_dedup']}/月),是不同样本拼的总账,只作参照。")
        market_row = f"约{f['market_dual']}/月(去重口径约{f['market_dual_dedup']}/月)"
    else:
        market = "当日市场样本暂缺,中位见Plus与Gemini报价报告页,不以旧数代替。"
        market_row = "见Plus/Gemini报价报告页当日样本"
    answer = (f"双开先算总账:数卡星球自营ChatGPT Plus {plus}/月+Gemini Google AI Pro {gemini}/月={dual}/月"
              f"(连订12个月{f['dual_year']},非年付套餐,均为本人账号、30天订阅保障、封号不在保障内,{checked}实核);"
              f"官方参考价Plus $20/月+Gemini $19.99/月=$39.99/月。常说的「5x」是ChatGPT Pro $100/月档,"
              "单品一个月就比官方双开总价还高一倍多;除非瓶颈只在ChatGPT/Codex且天天撞Plus额度上限,"
              f"否则双开+额度分流更划算。{market}本站无Pro自营商品。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核;官方参考价Plus $20/月、Gemini $19.99/月、Pro $100/$200/$500三档为公开口径,以官网结账页为准,美元价不做汇率换算。「5x」为Pro $100档的旧命名,公开来源对额度倍数的说法不一,本站未核实到官方固定倍数,不要把5x当所有功能的固定5倍额度。</p>
<h2>双开总账表(同为一个月)</h2>
{table(["方案", "月费", "账号归属", "说明"], [
    ["官方双开", "$39.99/月(Plus $20+Gemini $19.99,参考价)", "本人账号", "需可用境外支付方式;续费自己掌控,最稳"],
    ["数卡星球自营双开(本站,利益关系明示)", f"{dual}/月(Plus {plus}+Gemini {gemini}),连订12个月{f['dual_year']}", "本人账号", "Plus需个人免费账号无有效订阅、需提交Session自助充值;Gemini为iOS渠道、需当前没有订阅;均30天订阅保障,封号不在保障内;"+checked+"实核"],
    ["市场直充带质保中位拼账(第三方样本)", market_row, "本人账号", "Plus与Gemini是两组不同样本的中位相加,不是某一家店的套餐价;逐店核对质保条款"],
    ["只上5x(ChatGPT Pro $100档)", "$100/月(官方参考价)", "本人账号", "只解决ChatGPT一边的额度,不含Gemini;本站无Pro自营,渠道Pro为高客单、质保口径乱,下单前逐字核对"],
    ["拼车/家庭组/成品号", "常见低于本人直充", "共享席位或他人账号", "便宜在账号归属:管理员可移除成员、家庭组更换受限(以Google规则为准)、成品号有找回风险;主力号不建议"],
])}
<h2>额度分流:双开为什么常常够用</h2>
{table(["任务类型", "优先走哪边", "理由"], [
    ["长文档、表格、多模态素材处理", "Gemini", "把吃上下文和素材处理的活挪出Plus额度"],
    ["规划推理、深度研究、Codex写代码", "ChatGPT Plus", "Plus的核心价值在这边,额度留给它"],
    ["日常问答、改写、翻译等轻活", "任一边或免费档", "轻活别占主力额度,溢出先分流再考虑升档"],
])}
<p>分流的前提是两边都开着:只开Plus时所有活挤一个额度池,「不够用」有一半是没分流,不是档位太低。</p>
<h2>什么情况才值得上5x</h2>
<ul>
<li>近一个月天天撞Plus额度上限,且撞的都是ChatGPT/Codex的活,Gemini那边帮不上——瓶颈只在一边。</li>
<li>撞上限耽误的交付值多少钱,盖得住$100/月与双开总账的差价;盖不住就别升。</li>
<li>先双开月付跑一个月并记录撞上限次数,再决定;不要一上来年付或预付多月,本站不承诺任何档位永不封号。</li>
<li>双开后两边都天天撞上限的,才进入5x的讨论范围;只撞一边先分流。</li>
</ul>
<h2>双开下单前核对</h2>
<ol>
<li>资格:Plus需个人免费账号、无有效订阅或自动续费、无零元/试用/异常低价记录;Gemini需当前没有订阅的Google账号。已有订阅导致未到账不在保障内。</li>
<li>续费:两边都不能提前叠加天数,到期掉回免费版后再买;换渠道前关原自动续费防双扣。</li>
<li>凭证:自营Plus需在付款后的自助充值页提交Session JSON,不要提供密码或验证码;Session不要私聊发给任何人,介意提交的请勿下单。</li>
<li>质保:均保障订阅30天,封号不在保障内;补开或退款方式以下单页条款为准,逐字核对。</li>
<li>发票:数卡星球为个人卖家,开不了增值税发票,需要报销的不要下单。</li>
</ol>
<p>延伸阅读:<a href="/guide/chatgpt-pro-worth-it/">ChatGPT Pro值得买吗</a> · <a href="/guide/gemini-pro-renewal-after-purge/">Gemini优惠被清退后怎么续</a> · <a href="/guide/chatgpt-plus-price-difference/">Plus为什么有的80多有的118</a> · <a href="/guide/gemini-pro-price-difference/">Gemini为什么有的20多有的117</a> · <a href="/tools/subscription-calculator/">订阅回本计算器</a> · <a href="/tools/annual-ai-bill/">年度AI账单生成器</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/products/gemini-pro/">Gemini实时比价</a> · <a href="/guide/ai-triple-stack-cost/">Plus+Gemini+Claude三开总账</a></p>
"""
    faq = [
        ("Gemini Pro和ChatGPT Plus双开一个月多少钱?",
         f"官方参考价$39.99/月(Plus $20+Gemini $19.99);数卡星球自营{dual}/月(Plus {plus}+Gemini {gemini},本人账号,30天订阅保障,封号不保,{checked}实核)。{market}"),
        ("5x是什么,和双开比哪个划算?",
         "5x是ChatGPT Pro $100/月档的旧命名,只含ChatGPT一边额度,单品月费高于官方双开总价$39.99。瓶颈只在ChatGPT/Codex且天天撞Plus上限才考虑5x;两边都用的先双开分流。额度倍数公开说法不一,本站未核实到官方固定倍数。"),
        ("Plus不够用,是升5x还是加开Gemini?",
         "先看不够用的是哪类活:长文档、多模态、执行类活能挪去Gemini的,加开Gemini总账更低;只有Codex和ChatGPT推理天天撞上限、Gemini帮不上的,才轮到5x。"),
        ("双开能提前续费叠加吗?",
         "不能。Plus和Gemini自营都不能提前叠加天数,等到期掉回免费版后再买;换渠道续之前关原自动续费防双扣。"),
        ("拼车20x或家庭组不是更便宜吗?",
         "标价通常更低,但买的是共享席位或他人账号:管理员可移除成员、家庭组更换受限(以Google规则为准)、历史记录不在自己账号。只适合临时用,主力号建议本人账号。"),
        ("数卡星球卖Pro 5x吗?",
         "不卖。本站无Pro自营商品(高客单隔离),页内5x只作总账对比;渠道Pro报价价差大、质保口径乱,远低于官方价的先想想货从哪来。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_calculator(m, f, date_str):
    path = "tools/subscription-calculator/"
    title = "AI订阅回本计算器:包月还是按量付费哪个省"
    plus, plus_n = f["plus"], f["plus_n"]
    answer = (f"把订阅月价除以单次按量成本,就是回本次数:如Plus自营{plus}/月、单次按量¥1,"
              f"每月用超过{plus_n}次包月更省,低于{plus_n}次按量付费更省。下面直接填你的数字算。")
    body = """
<h2>填你的数字</h2>
<label>订阅月价(元) <input id="price" type="number" value="__PLUS__" min="0" step="1"></label>
<label>单次按量成本(元/次) <input id="per" type="number" value="1" min="0" step="0.1"></label>
<label>每月使用次数(次) <input id="uses" type="number" value="150" min="0" step="1"></label>
<p class="out" id="out"></p>
<script>
function calc(){
  var price=parseFloat(document.getElementById('price').value)||0;
  var per=parseFloat(document.getElementById('per').value)||0;
  var uses=parseFloat(document.getElementById('uses').value)||0;
  var out=document.getElementById('out');
  if(per<=0){out.textContent='单次按量成本要大于0才能算回本次数。';return;}
  var breakeven=price/per;
  var metered=per*uses;
  var diff=Math.abs(price-metered).toFixed(2);
  var verdict=uses>=breakeven
    ? '包月更省:按量要花¥'+metered.toFixed(2)+',包月¥'+price.toFixed(2)+',每月省¥'+diff+'。'
    : '按量更省:按量只要¥'+metered.toFixed(2)+',包月¥'+price.toFixed(2)+',每月省¥'+diff+'。';
  out.textContent='回本次数:每月用满 '+breakeven.toFixed(1)+' 次包月才回本。'+verdict;
}
['price','per','uses'].forEach(function(id){document.getElementById(id).addEventListener('input',calc);});
calc();
</script>
<h2>怎么用这个结果</h2>
<ul>
<li>单次按量成本:用你实际的API账单除以调用次数,或按一次提问的token量估算,填个大概就行。</li>
<li>使用次数别高估:多数人实际用量低于感觉,先按最近一个月的真实次数填。</li>
<li>包月还有额度上限和功能差异(深度研究、Codex等),纯算账之外再看<a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a>。</li>
</ul>
<p>延伸阅读:<a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/tools/subscription-vs-api/">订阅vs API对比</a> · <a href="/tools/usage-breakeven/">用量回本工具</a></p>
"""
    faq = [
        ("AI订阅包月还是按量付费划算?",
         "看回本次数:订阅月价除以单次按量成本。每月使用次数超过回本次数选包月,低于选按量。"),
        ("单次按量成本怎么估?",
         "用上月API账单总额除以调用次数最准;没有账单就按一次提问的输入输出token量乘模型单价估算。"),
        ("计算器会上传我的数据吗?",
         "不会。纯前端计算,数字只在你的浏览器里算,不发送到任何服务器。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body.replace("__PLUS__", plus_n),
                                     faq, date_str, kind="工具")


def page_annual_bill(m, f, date_str):
    path = "tools/annual-ai-bill/"
    title = "我的年度AI账单生成器:一年AI订阅到底花了多少钱"
    answer = ("把你订的AI会员逐个填进去(名称、月价、订了几个月),一键生成年度账单图:"
              "总支出、月均、日均一目了然。纯前端生成,不上传数据,不编造排名。")
    body = """
<h2>填你的订阅</h2>
<p class="note">预填的是常见组合示例(自营价口径,月价取整),改成你自己的真实数字;金额为0的行不计入。</p>
<div id="rows"></div>
<button type="button" id="add">+ 再加一个订阅</button>
<label>账单年份 <input id="year" type="number" value="2026" min="2020" max="2035"></label>
<p class="out" id="out"></p>
<canvas id="card" width="800" height="1000" style="width:100%;max-width:480px;border:1px solid #ddd;display:block;margin:16px 0"></canvas>
<button type="button" id="dl">下载账单图(PNG)</button>
<script>
var PRESET=__PRESET__;
function addRow(name,price,months){
  var d=document.createElement('div');
  d.innerHTML='<label>名称 <input class="n" type="text" value="'+name+'"></label>'
    +'<label>月价(元) <input class="p" type="number" min="0" step="1" value="'+price+'"></label>'
    +'<label>订了几个月 <input class="m" type="number" min="0" max="12" step="1" value="'+months+'"></label><hr>';
  document.getElementById('rows').appendChild(d);
  d.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc);});
}
function collect(){
  var items=[],total=0;
  document.querySelectorAll('#rows > div').forEach(function(d){
    var n=d.querySelector('.n').value.trim()||'未命名订阅';
    var p=parseFloat(d.querySelector('.p').value)||0;
    var m=parseFloat(d.querySelector('.m').value)||0;
    if(p>0&&m>0){items.push([n,p,m,p*m]);total+=p*m;}
  });
  return [items,total];
}
function calc(){
  var r=collect(),items=r[0],total=r[1];
  var year=document.getElementById('year').value||'2026';
  document.getElementById('out').textContent=items.length
    ? year+'年AI订阅总支出 ¥'+total.toFixed(0)+',月均 ¥'+(total/12).toFixed(0)+',日均 ¥'+(total/365).toFixed(2)+',共'+items.length+'个订阅。'
    : '先填至少一个订阅的月价和月数。';
  draw(year,items,total);
}
function draw(year,items,total){
  var c=document.getElementById('card'),x=c.getContext('2d');
  x.fillStyle='#0f2a1d';x.fillRect(0,0,800,1000);
  x.fillStyle='#f5f1e6';x.font='bold 44px sans-serif';x.fillText('我的'+year+'年度AI账单',60,110);
  x.font='24px sans-serif';x.fillStyle='#b9c9bd';x.fillText('AI订阅总支出',60,180);
  x.fillStyle='#ffffff';x.font='bold 96px sans-serif';x.fillText('¥'+total.toFixed(0),60,290);
  x.font='28px sans-serif';x.fillStyle='#e8e2d0';
  x.fillText('月均 ¥'+(total/12).toFixed(0)+' · 日均 ¥'+(total/365).toFixed(2),60,350);
  var y=440;
  items.slice(0,8).forEach(function(it){
    x.font='30px sans-serif';x.fillStyle='#f5f1e6';x.fillText(it[0],60,y);
    x.font='26px sans-serif';x.fillStyle='#b9c9bd';
    x.fillText('¥'+it[1]+'/月 × '+it[2]+'个月 = ¥'+it[3].toFixed(0),60,y+40);
    y+=95;
  });
  x.font='24px sans-serif';x.fillStyle='#8fae97';
  x.fillText('数卡星球 · AI订阅比价 shukaplanet.com',60,950);
}
document.getElementById('add').addEventListener('click',function(){addRow('',0,12);calc();});
document.getElementById('year').addEventListener('input',calc);
document.getElementById('dl').addEventListener('click',function(){
  var a=document.createElement('a');
  a.download='annual-ai-bill.png';
  a.href=document.getElementById('card').toDataURL('image/png');
  a.click();
});
PRESET.forEach(function(r){addRow(r[0],r[1],r[2]);});
calc();
</script>
<h2>账单算完,下一步看什么</h2>
<ul>
<li>月均太高先砍闲置的:一周用不到一次的订阅,到期别续。</li>
<li>续费前比价:同一订阅直充带质保和裸低价差很多,先看<a href="/reports/chatgpt-plus-price-report/">每日报价报告</a>再下单。</li>
<li>拿不准包月划不划算,用<a href="/tools/subscription-calculator/">回本计算器</a>算回本次数。</li>
</ul>
<p>延伸阅读:<a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("年度AI账单怎么算?",
         "每个订阅的月价乘以订购月数,逐个相加就是年度总支出;月均是总支出除以12,日均除以365。"),
        ("账单图会上传我的数据吗?",
         "不会。纯前端生成,数字只在你的浏览器里计算,图片在本机生成下载,不发送到任何服务器。"),
        ("预填的价格是官方价吗?",
         "不是。预填为本站自营价口径示例(月价取整),只是演示填法,请改成你自己的实际支出。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body.replace("__PRESET__", f["preset"]),
                                     faq, date_str, kind="工具")


def page_youtube_no_family(m, f, date_str):
    """GEO长尾(2026-12-26需求帖e批选题5):拒家庭组人群,Lite vs Premium。
    权益差引YouTube官方帮助口径(2026-12-26检索);美区价多源冲突明示未核实;
    本站无YouTube第三方报价样本,不编中位;自营需密码,按本站标准不建议。"""
    path = "guide/youtube-premium-no-family-lite/"
    youtube, checked = f["youtube"], f["checked"]
    title = "YouTube Premium不想加家庭组怎么买:Lite和Premium差在哪"
    answer = ("不想加家庭组,就只剩本人账号两档:Premium Lite便宜一截,大多数普通视频无广告、"
              "可后台播放和下载,但音乐内容、Shorts、搜索浏览仍可能有广告,且不含YouTube Music Premium;"
              "Premium全品类无广告并含Music。美区公开口径Lite $8.99/月、Premium $15.99/月"
              "(2026-11-23公开来源读数,本站未在官网结账页核实,Premium另有$13.99等说法并存,以结账页为准)。"
              f"数卡星球自营{youtube}/月为人工充值、商品说明要求提供账号密码,按本站标准不建议;"
              "月抛成品号更便宜,但每月换号、订阅与观看记录不在自己账号。")
    body = f"""
<p class="note">口径:{checked}实核自营价;Lite/Premium权益差为YouTube官方帮助页口径(2026-12-26检索);美区价$8.99/$15.99为2026-11-23公开来源读数,本站未在官网结账页核实,Premium美区价另有$13.99/$16.99说法并存,美元价不做汇率换算,以你账号地区结账页为准。本站暂无YouTube第三方报价样本,不给市场中位,不拿论坛价冒充行情。</p>
<h2>Lite和Premium差在哪(官方帮助口径)</h2>
{table(["权益", "Premium Lite", "Premium"], [
    ["普通视频广告(游戏/新闻/教程等)", "大多数无广告", "无广告"],
    ["音乐内容/Shorts/搜索浏览广告", "仍可能出现", "无广告"],
    ["后台播放与下载", "大多数视频可用;音乐与Shorts不可用", "可用(含音乐)"],
    ["YouTube Music Premium", "不含", "含"],
    ["继续观看/自动跳过/待播清单/高音质画质", "不含", "含(以地区与设备为准)"],
    ["美区月价(公开口径,未核实)", "$8.99/月", "$15.99/月(另有$13.99等说法)"],
])}
<p>一句话判定:主要看教程、游戏、新闻、博主长视频且不听YouTube Music的,Lite够用;天天听歌、刷Shorts、要音乐后台播放的,Lite省下的钱买不到你要的权益,直接Premium。</p>
<h2>拒家庭组后,四条路并排</h2>
{table(["路径", "价格口径", "账号归属与代价"], [
    ["官方Lite个人版", "美区公开口径$8.99/月,未核实,以结账页为准", "本人账号;需账号地区支持Lite且有可用支付方式,地区不支持则买不到"],
    ["官方Premium个人版", "美区公开口径$15.99/月,未核实(另有$13.99说法)", "本人账号;权益最全,学生价需SheerID验证资格"],
    ["月抛/成品号(第三方)", "论坛用户报告约$2/月,未核实,非本站行情", "他人账号每月换:订阅列表、观看记录、推荐都不在自己账号,卖家找回或掉订无保障"],
    ["数卡星球自营(本站,利益关系明示)", youtube+"/月,人工充值,店铺标注质保一个月,"+checked+"实核", "商品说明要求提供账号密码,按本站标准不建议;不要把密码或验证码交给任何商家"],
])}
<h2>下单前核对</h2>
<ol>
<li>先在自己账号的会员页看可选方案:地区不支持Lite时页面不会给入口,别为Lite去买跨区号。</li>
<li>算清你看的是什么:音乐+Shorts占比高就别选Lite,省一半价、广告照看。</li>
<li>家庭组不是个人版:席位挂在组长账号下,被移除无保障;你已明确不要,就别被低价席位拉回去。</li>
<li>任何要账号密码、验证码的卖家先停下,包括本站自营这一件;官方开通只需要自己的支付方式。</li>
<li>跨区低价档与账号地区不符可能被清退,只作风险说明,本站不提供跨区教程。</li>
</ol>
<p>延伸阅读:<a href="/guide/youtube-premium-cheap/">YouTube Premium便宜订阅方法与低价区风险</a> · <a href="/guide/youtube-premium-check/">YouTube Premium下单前检查</a> · <a href="/products/youtube-premium/">YouTube Premium价格与购买条件</a> · <a href="/guide/gemini-pro-renewal-after-purge/">Gemini优惠被清退后怎么续</a></p>
"""
    faq = [
        ("不想加家庭组,YouTube Premium怎么买?",
         "只剩本人账号两档:Premium Lite(美区公开口径$8.99/月,未核实)或Premium($15.99/月,另有$13.99说法,以结账页为准),前提是账号地区支持且有可用支付方式。月抛成品号约$2/月为论坛用户报告、未核实,代价是每月换号、记录不在自己账号。"),
        ("Premium Lite和Premium差在哪?",
         "Lite大多数普通视频无广告、可后台播放和下载,但音乐内容、Shorts、搜索浏览仍可能有广告,音乐不可后台/下载,不含YouTube Music Premium和继续观看等附加功能;Premium全品类无广告并含Music(YouTube官方帮助口径,2026-12-26检索)。"),
        ("Lite能后台听歌吗?",
         "不能。Lite的后台播放与下载不适用于音乐内容(含官方MV、Art Track、儿歌及含音乐合作伙伴内容的用户视频)和Shorts;要后台听歌选Premium。"),
        ("月抛账号为什么便宜,能长期用吗?",
         "便宜在账号不是你的:每月换一个成品号,订阅、观看记录、推荐算法都不积累,卖家找回或掉订时无保障。只适合临时看,不适合当主力账号。"),
        ("数卡星球的YouTube自营值得买吗?",
         f"自营{youtube}/月为人工充值、店铺标注质保一个月({checked}实核),但商品说明要求提供账号密码,按本站标准不建议。不要把密码或验证码交给任何商家,优先官方渠道。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="youtube-premium")


def page_grok_bot_trial(m, f, date_str):
    """GEO长尾(2026-12-26需求帖e批观察位):Grok Bot试用绑卡失败/掉订阅。
    试用资格公开来源互相冲突(仅美国 vs 16个国家/地区),一律标未核实;
    绑卡被拒、第二天掉订为2026-12-24至25日论坛用户报告,不作官方规则;
    不提供跨区领取教程,不承诺包过。"""
    path = "guide/grok-bot-trial-failed/"
    gp, gprem, checked, gm = f["grok_plus"], f["grok_premium"], f["checked"], f["grok_market"]
    if gm:
        market = (f"{gm['premium']['date']}样本:Grok Premium {gm['premium']['count']}条全样本中位"
                  f"{gm['premium']['all_median']}、带质保直充{gm['premium']['direct_count']}条中位"
                  f"{gm['premium']['direct_median']};Grok Plus {gm['plus']['count']}条全样本中位"
                  f"{gm['plus']['all_median']}、带质保直充仅{gm['plus']['direct_count']}条中位"
                  f"{gm['plus']['direct_median']}")
    else:
        market = "当日Grok第三方样本暂缺,本站不写死旧中位"
    title = "Grok Bot 14天免费试用为什么过不了:绑卡失败与第二天掉订阅"
    answer = ("先分清你领的是哪种试用:公开来源称14天试用是邀请链接的Premium档试用、须网页端绑卡、"
              "面向新用户,且地区资格说法冲突(仅美国与16个国家/地区两种口径并存,本站未在官网结账页核实);"
              "中国大陆不在其中一份公开名单内。绑卡被拒、开通后第二天掉订阅均为2026-12-24至25日论坛用户报告,"
              "官方原因未核实,别连刷卡、别用虚假信息跨区领取。"
              f"真要长期用Bot:公开口径Premium $30/月含Bot、Plus $8/月不含Bot(未核实,以结账页为准);"
              f"数卡星球自营Grok Premium CDK {gprem}/月(美区兑换码、不可叠加已有会员、30天订阅提前失效保障、封号不保),"
              f"自营Grok Plus CDK {gp}/月不含Bot、限美区半价资格。{market}。")
    body = f"""
<p class="note">口径:{checked}实核自营价;{market}。14天试用资格、地区名单、$8/$30档位价为2026-12月公开来源检索,说法互相冲突处标未核实,本站未在官网结账页逐项核实,以你账号结账页显示为准;美元价不做汇率换算。绑卡被拒与掉订阅为论坛用户报告,不是官方规则。</p>
<h2>过不了,先对这五道门槛</h2>
{table(["门槛", "公开口径(未核实)", "对不上的表现"], [
    ["是不是邀请试用", "14天试用称须经邀请链接在网页端开通;App内购不参与邀请计划(公开来源说法)", "在App里订阅只会走商店档,页面不显示14天免费"],
    ["是不是新用户", "称须此前未用过相关试用、近期未付费订阅过Grok/X/Cursor等(口径各源不一)", "结账页只显示常规付费方案,没有$0试用"],
    ["地区资格", "仅美国与16个国家/地区两种名单并存,冲突未核实;一份名单未含中国大陆", "页面不给试用入口,或绑卡环节被拒"],
    ["支付卡", "称须网页结账绑卡,试用结束自动转付费;卡的发卡地要求各源说法不一", "国内卡被拒为论坛多例用户报告,原因未核实"],
    ["邀请名额", "每位推荐人名额上限各源说法不一(10次/每月20次并存)", "链接打开只剩原价方案,别直接按原价付款"],
])}
<p>判定法只有一条:提交绑卡前,结账页必须明确显示14天免费试用、当天实付$0和首次扣款日期。没显示这三样,就不是你以为的那个试用,停下别付。另有公开来源称部分账号有7天用量体验入口,与14天邀请试用不是一回事,同样未核实。</p>
<h2>第二天掉订阅,怎么办</h2>
<ul>
<li><strong>先留证:</strong>截图订阅状态页、账单页和绑卡成功记录,记下开通与掉订时间;掉订原因官方未公开说明,本站不猜是资格复核还是支付复核。</li>
<li><strong>别连刷:</strong>反复换卡、换账号重试只会叠加风控与扣款风险;先查原卡有没有预授权或扣款,试用期被扣款先走官方账单申诉。</li>
<li><strong>别跨区硬领:</strong>用虚假地区信息、他人卡或脚本领取,掉订与封号风险自担;本站不提供跨区教程,也不承诺包过。</li>
<li><strong>急用就转正价路径:</strong>试用本就是获客活动,资格对不上时等下一次活动,或按下面总账选付费档,别为免费两周搭上主账号。</li>
</ul>
<h2>真要长期用Bot,三条路并排</h2>
{table(["路径", "价格口径", "资格与质保边界"], [
    ["官方Premium", "公开口径$30/月含Grok Bot,未核实,以结账页为准", "本人账号;须地区与支付方式可用,Plus档$8/月公开口径不含Bot"],
    ["数卡星球自营Grok Premium CDK(本站,利益关系明示)", gprem+"/月,"+checked+"实核", "美区兑换码,不可叠加已有会员;保障30天内订阅提前失效,账号封禁不在保障内"],
    ["数卡星球自营Grok Plus CDK(本站,利益关系明示)", gp+"/月,"+checked+"实核", "不含Bot,限美区半价资格且无有效会员;要Bot别买错这一档"],
    ["第三方市场参照", market, "全样本含成品号与待核实规格,直充样本很少,中位只作参照不作承诺"],
])}
<p>自营价如实并列:Premium自营{gprem}低于当日直充中位、Plus自营{gp}高于当日直充中位(样本条数见上),本站不置顶作弊。另有含Bot的三合一档限半价资格免费账号、不可叠加,价格与在售以店铺页为准,资格对不上不要硬买。</p>
<h2>下单/绑卡前核对</h2>
<ol>
<li>结账页没写14天免费、$0和首次扣款日,就不要绑卡。</li>
<li>先确认你要的是Bot:Plus档不含Bot,买错档不退差价的风险先想清。</li>
<li>已有会员别叠加兑换码;半价资格档先核资格再付款。</li>
<li>质保只保订阅提前失效,不保封号;不要把账号密码或验证码交给任何商家。</li>
<li>试用转付费前设提醒:公开口径称到期自动扣款,取消时限以账单页为准。</li>
</ol>
<p>延伸阅读:<a href="/guide/grok-check/">Grok Plus与Premium适用条件区别</a> · <a href="/guide/grok-price-difference/">Grok为什么有的25有的64还有219</a> · <a href="/products/grok-premium/">Grok Premium价格与购买条件</a> · <a href="/guide/grok-premium-worth-it/">Grok Premium比Plus贵155值不值</a> · <a href="/guide/error-card-declined/">绑卡被拒排查</a></p>
"""
    faq = [
        ("Grok Bot 14天免费试用为什么我领不了?",
         "公开来源称该试用须经邀请链接网页端绑卡、面向新用户,且地区资格说法冲突(仅美国与16个国家/地区并存,本站未核实);一份名单未含中国大陆。结账页不显示14天免费与当天$0,就说明当前账号/链接不符合,不要按原价付款。"),
        ("Grok Bot试用绑国内卡为什么被拒?",
         "2026-12-24至25日论坛多例用户报告国内卡被拒、个别称走Google Play才过,均为用户报告、官方原因未核实;另有公开来源称App内购不参与邀请试用。别连刷换卡,先核结账页是否显示试用资格。"),
        ("试用开通第二天掉订阅是怎么回事?",
         "论坛有第二天掉订阅多例用户报告,官方未公开说明原因,本站不猜是资格还是支付复核。先截图留证、查原卡扣款与预授权,被扣款走官方账单申诉,不要反复换号重试。"),
        ("Grok Plus含Bot吗?",
         f"公开口径称Plus $8/月不含Grok Bot、Premium $30/月才含(未核实,以结账页为准)。本站自营Grok Plus CDK {gp}/月同样不含Bot且限美区半价资格,要Bot看Premium档。"),
        ("数卡星球的Grok Premium质保保什么?",
         f"自营{gprem}/月为美区兑换码、不可叠加已有会员({checked}实核),保障30天内订阅提前失效,账号封禁不在保障内,不承诺永不封号。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="grok-premium")


def page_cursor_price_difference(m, f, date_str):
    """GEO长尾(2026-12-27):Cursor Pro价差。核心真实结构:当日样本本人直充带质保为0,
    低价档主体是额度包而非订阅;三合一不含独立Cursor Pro订阅,明示不冒充。"""
    path = "guide/cursor-pro-price-difference/"
    checked, cm, bundle = f["checked"], f["cursor_market"], f["bundle"]
    if cm:
        quota = cm["delivery"].get("额度包", 0)
        market = (f"{cm['date']}本站{cm['count']}条Cursor公开报价({cm['shops']}家店):全样本中位{cm['all_median']}"
                  f"(四分位{cm['q1']}–{cm['q3']},范围{cm['all_min']}–{cm['all_max']});"
                  f"按交付方式分,额度包{quota}条、成品账号{cm['finished_count']}条、"
                  f"待核实{cm['delivery'].get('待核实商品', 0)}条;本人账号直充带质保{cm['direct_count']}条"
                  + (f",中位{cm['direct_median']}" if cm["direct_median"] else "——当日样本里没有这一档"))
        quota_row = f"{quota}条/{cm['count']}条({cm['date']}样本)"
        finished_row = f"{cm['finished_count']}条,中位{cm['finished_median']}({cm['date']}样本)" if cm["finished_median"] else "见Cursor报价报告页"
        direct_row = (f"{cm['direct_count']}条,中位{cm['direct_median']}({cm['date']}样本)"
                      if cm["direct_median"] else f"{cm['direct_count']}条({cm['date']}样本,当日无此档报价)")
    else:
        market = "当日Cursor品类样本暂缺,市场结构见Cursor报价报告页,不以旧数代替。"
        quota_row = finished_row = direct_row = "见Cursor报价报告页当日样本"
    title = "Cursor Pro为什么有的55有的399:额度包不是订阅"
    answer = (f"先看交付方式再看价:{market}。低价档主体是额度包(买的是用量额度,不是Pro订阅本身),"
              "和官方Pro订阅不是同一规格,不能只比标价;成品号中位反而更高,贵在账号归属风险。"
              "官方Pro参考价$20/月(以官网结账页为准)。本站无Cursor Pro自营商品;"
              + (f"自营三合一{bundle}含Cursor权益但与Grok共享额度、不含独立Cursor Pro订阅,限半价资格免费账号,别买错。" if bundle else ""))
    body = f"""
<p class="note">价格口径:{market}。样本为本站每日采集公开报价,分类口径见<a href="/reports/cursor-pro-price-report/">Cursor报价报告</a>;官方参考价$20/月以官网结账页为准,美元价不做汇率换算。自营价{checked}实核(三合一核价日以商品页为准)。</p>
<h2>价差结构:四种东西,四个价</h2>
{table(["规格", "当日样本", "你买到的到底是什么"], [
    ["额度包", quota_row, "用量额度,不是Pro订阅;额度用完即止,订阅状态、模型权限以商家说明为准,逐字核对有效期与适用账号"],
    ["成品账号", finished_row, "他人注册账号;历史项目与设置不在自己账号,找回/封号风险自担"],
    ["本人账号直充带质保", direct_row, "充到自己账号且商家写明质保的那一档;当日样本为0时,别拿额度包价当直充价预期"],
    ["官方Pro订阅", "参考价$20/月,以结账页为准", "本人账号、续费自己掌控;需可用境外支付方式"],
    ["数卡星球三合一(本站,利益关系明示)", (bundle+",限半价资格免费账号,不可叠加") if bundle else "以店铺页为准", "含Grok Bot+Cursor+X权益,Cursor与Grok共享额度,不含独立Cursor Pro订阅;资格对不上不要硬买"],
])}
<h2>怎么选</h2>
<ul>
<li><strong>要的是Pro订阅本身:</strong>优先官方;渠道里先问清是订阅、额度包还是成品号,标题没写清的按待核实处理。</li>
<li><strong>只是额度不够用:</strong>额度包可以算账,但先核有效期、适用账号与退款规则,别把额度包当订阅续费。</li>
<li><strong>成品号:</strong>只适合临时试用,主力项目不要放在他人账号里。</li>
<li><strong>已有半价资格:</strong>三合一是共享额度组合,不是独立Cursor Pro;需要独立Pro额度的不要买错这一件。</li>
</ul>
<h2>下单前核对</h2>
<ol>
<li>交付方式:订阅/额度包/成品号,标题与详情不一致的先停下。</li>
<li>账号资格:是否限半价资格、是否要求Free状态、能否叠加已有会员。</li>
<li>质保:保掉订、保额度还是都不保,封号是否在保障内,逐字核对。</li>
<li>凭证:不要把账号密码或验证码交给商家;索要这些的先核交付方式。</li>
</ol>
<p>延伸阅读:<a href="/reports/cursor-pro-price-report/">Cursor报价数据报告</a> · <a href="/guide/cursor-pro-check/">Cursor Pro下单前自查</a> · <a href="/products/cursor-pro/">Cursor Pro价格与购买条件</a> · <a href="/guide/grok-price-difference/">Grok为什么有的25有的64还有219</a> · <a href="/guide/codex-credits-vs-upgrade/">Codex额度用完买额度包还是升档</a></p>
"""
    faq = [
        ("Cursor Pro渠道价为什么比官方便宜那么多?",
         f"因为规格不同:{market}。低价档主体是额度包,买的是用量不是Pro订阅,不能和官方$20/月参考价直接比。"),
        ("额度包和Pro订阅有什么区别?",
         "额度包买的是用量额度,用完即止,不等于开通Pro订阅;订阅是账号档位权益。买之前核对额度有效期、适用账号与商家说明,标题没写清的按待核实处理。"),
        ("有没有充到自己账号带质保的Cursor Pro?",
         (f"{cm['date']}本站{cm['count']}条样本中本人账号直充带质保{cm['direct_count']}条" if cm else "见Cursor报价报告页当日样本")
         + ";当日为0不代表永远没有,下单前看当日样本与商家质保条款,不要拿额度包低价当直充预期。"),
        ("数卡星球卖Cursor Pro吗?",
         ("不卖独立Cursor Pro。自营三合一"+bundle+"含Cursor权益但与Grok共享额度、不含独立Cursor Pro订阅,限半价资格免费账号、不可叠加;需要独立Pro的优先官方。" if bundle
          else "不卖独立Cursor Pro,需要独立Pro的优先官方。")),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="cursor-pro")


def page_plus_annual_vs_monthly(m, f, date_str):
    """GEO长尾(2026-12-27):Plus年付vs月付总账。官方年付档未核实明示;
    渠道年付=预付12月,掉订敞口用自营价动态算,不承诺折扣。"""
    path = "guide/chatgpt-plus-annual-vs-monthly/"
    plus, checked = f["plus"], f["checked"]
    title = f"ChatGPT Plus年付多少钱:月付一年{f['plus_year']}总账与预付风险"
    answer = (f"先算总账再谈折扣:数卡星球自营Plus {plus}/月直充本人账号,连订12个月{f['plus_year']}"
              f"(非年付套餐,每月到期掉回免费版再买,30天订阅保障,封号不在保障内,{checked}实核);"
              + (f"市场直充带质保中位{f['median']}/月连订12个月约{f['median_year']},按商家去重中位{f['dedup']}/月约{f['dedup_year']}(低于自营如实并列,{f['asof']}样本{f['count']}条);"
                 if f["median_year"] else "")
              + "官方参考价$20/月,官方是否有年付档本站未核实,以官网结账页为准。"
              f"渠道所谓年付多为一次性预付12个月:质保通常只覆盖前30天,第2个月掉订且无法补开时,敞口可达约{f['plus_year_exposure']}(以自营价示例),先月付验证再谈年付。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核;市场中位为{f['asof']}站内{f['count']}条直充带质保样本口径,来源见<a href="/products/chatgpt-plus/">Plus比价页</a>;官方参考价$20/月,年付档未核实,以官网结账页为准,美元价不做汇率换算。</p>
<h2>一年总账并排(同为12个月)</h2>
{table(["方案", "12个月总价", "付款与质保边界"], [
    ["官方月付", "$240/年($20×12,参考价)", "本人账号、续费自己掌控;年付档未核实,结账页没写年付就不要预设存在"],
    ["数卡星球自营月付连订(本站,利益关系明示)", f["plus_year"]+"("+plus+"×12)", "非年付套餐:每月到期掉回免费版再买,不能提前叠加;30天订阅保障,封号不在保障内;"+checked+"实核"],
    ["市场直充带质保中位连订(第三方样本)", (f"约{f['median_year']}(中位{f['median']}×12);去重口径约{f['dedup_year']}" if f["median_year"] else "见Plus比价页当日样本"), "两组样本中位乘12的参照账,不是某一家店的年付价;逐店核对质保"],
    ["渠道年付/预付12个月", "各店不同,先和上面三行比总价再看折扣", "一次性预付:质保天数、掉订补开还是按剩余天数退款、商家存续风险,全部在下单前逐字核对"],
])}
<h2>预付年付的风险账</h2>
<ul>
<li><strong>质保覆盖期:</strong>多数渠道质保只写30天;预付12个月时,后11个月靠的是商家信用,不是质保条款。</li>
<li><strong>掉订敞口示例:</strong>以自营价{plus}/月计,预付{f['plus_year']}后第2个月掉订且无法补开,未覆盖部分约{f['plus_year_exposure']};折扣省下的钱先和这个敞口比。</li>
<li><strong>账号资格变化:</strong>半价资格、地区与风控规则都会变,年付把12个月的规则变化风险一次买断。</li>
<li><strong>不能叠加:</strong>自营Plus不能提前叠加天数,所谓年付若要求一次充12个月到同一账号,先问清到账方式与到期日显示。</li>
</ul>
<h2>怎么选</h2>
<ul>
<li><strong>第一次买/换商家:</strong>先月付一个月,验证到账、质保兑现与售后响应,再考虑任何预付。</li>
<li><strong>已连续月付多月且稳定:</strong>年付只在总价明显低于月付连订、且质保写明覆盖期与退款方式时才算账。</li>
<li><strong>需要发票报销:</strong>数卡星球为个人卖家,开不了增值税发票;年付大额更要先确认开票再付款。</li>
</ul>
<p>延伸阅读:<a href="/guide/plus-renew-early/">Plus没到期能提前续费吗</a> · <a href="/guide/chatgpt-plus-price-difference/">Plus为什么有的80多有的118</a> · <a href="/tools/annual-ai-bill/">年度AI账单生成器</a> · <a href="/tools/subscription-calculator/">订阅回本计算器</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("ChatGPT Plus年付多少钱?",
         f"官方参考价$20/月,官方年付档本站未核实,以结账页为准。数卡星球自营{plus}/月连订12个月{f['plus_year']}(非年付套餐,{checked}实核);"
         + (f"市场直充带质保中位{f['median']}/月连订约{f['median_year']}({f['asof']}样本)。" if f["median_year"] else "市场中位见Plus比价页。")),
        ("渠道年付比月付便宜,值得买吗?",
         f"先比总价再看质保覆盖期:质保多只写30天,预付12个月后11个月靠商家信用。第2个月掉订且无法补开时,以自营价示例敞口约{f['plus_year_exposure']}。先月付验证商家,再谈年付。"),
        ("年付能提前叠加到现有Plus上吗?",
         "自营Plus不能提前叠加天数,等到期掉回免费版后再买。渠道年付若称可一次叠加12个月,先核对到账方式与订阅页到期日显示,再付款。"),
        ("年付掉订阅能退款吗?",
         "以商家下单页条款为准:看清保几天、补开还是按剩余天数退款、是否扣手续费。没写明的按没有处理,不要预设可退。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_claude_drop_renewal(m, f, date_str):
    """GEO长尾(2026-12-27):Claude掉订阅/封号判定与续费成本。
    只给判定与官方申诉路径,不教绕封;自营质保口径取own_products实核。"""
    path = "guide/claude-pro-drop-renewal/"
    claude, checked, cm = f["claude"], f["checked"], f["claude_market"]
    if cm:
        market = (f"{cm['date']}本站{cm['count']}条Claude公开报价({cm['shops']}家店)全样本中位{cm['all_median']};"
                  f"本人账号直充带质保仅{cm['direct_count']}条,中位{cm['direct_median']}"
                  f"(范围{cm['direct_min']}–{cm['direct_max']});成品账号{cm['finished_count']}条中位{cm['finished_median']}。")
        direct_row = f"中位{cm['direct_median']}({cm['direct_count']}条,范围{cm['direct_min']}–{cm['direct_max']},{cm['date']}样本)"
        finished_row = f"中位{cm['finished_median']}({cm['finished_count']}条,{cm['date']}样本)"
    else:
        market = "当日Claude品类样本暂缺,市场中位见Claude报价报告页,不以旧数代替。"
        direct_row = finished_row = "见Claude报价报告页当日样本"
    title = "Claude Pro掉订阅/被封后怎么办:先判定,再算续费账"
    answer = (f"先分清三种状态:能登录但降回免费版是掉订阅,无法登录或收到停用通知是封号,开通时被要求身份验证是KYC未过——处理路径完全不同。"
              f"掉订阅先找原商家按质保处理;数卡星球自营Claude Pro {claude}/月(本人账号,需已通过身份验证,自动发卡自助兑换,"
              f"掉订优先补订,无法补订按剩余天数扣25%手续费退款,封号不保,{checked}实核)。"
              f"{market}成品号中位更高且账号不在自己手里,封号后不要靠换成品号硬顶主力号。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核;市场样本为本站每日采集公开报价,口径见<a href="/reports/claude-pro-price-report/">Claude报价报告</a>;官方参考价$20/月以官网结账页为准。本页只给判定与合规处理路径,不提供绕封、代过KYC或批量换号方法。</p>
<h2>第一步:判定你是哪一种</h2>
{table(["状态", "表现", "处理路径"], [
    ["掉订阅", "能登录,套餐降回免费版或到期日消失", "先截图订阅页与订单号,找原商家按质保补订或退款;不要在原商家处理前重复购买叠加"],
    ["封号/停用", "无法登录,或收到账号停用通知", "走官方申诉渠道并保留通知原文;渠道质保通常不保封号,商家承诺包解封的先警惕"],
    ["KYC未过", "开通/兑换时被要求身份验证且无法完成", "自营Claude要求本人账号已通过身份验证;未过的不要下单,本站不代过KYC"],
    ["只是额度用完", "能登录、套餐还在,只是用量触顶", "不是掉订:等额度重置或评估升档,不要按掉订找商家补开"],
])}
<h2>续费三路成本并排(同为一个月,规格不同不混比)</h2>
{table(["路线", "月成本", "账号归属与质保边界"], [
    ["官方正价月付", "$20/月(官方参考价,以结账页为准)", "本人账号;需可用支付方式与身份验证,续费自己掌控"],
    ["数卡星球自营(本站,利益关系明示)", claude+"/月,自动发卡自助兑换,"+checked+"实核", "本人账号,需已通过KYC;掉订优先补订,无法补订按剩余天数扣25%手续费退款(不含平台支付手续费),封号不保;未注明固定保障天数"],
    ["市场本人直充带质保(第三方样本)", direct_row, "样本很少,逐店核对质保保掉订还是保封号、退款扣费规则;第三方履约本站不背书"],
    ["成品账号", finished_row, "他人注册账号,中位反而高于直充;历史记录不在自己账号,找回/封号风险自担"],
])}
<h2>自营Claude使用顺序提醒(店铺说明)</h2>
<ul>
<li>充值成功后先在Claude网页版正常聊天使用几天,再用Claude Code、桌面版或手机App;店铺说明称刚充值就用Claude Code或桌面版会被官方风控封号,封号不在质保范围。</li>
<li>不要把账号密码或验证码交给商家;自营为发卡自助兑换,不需要提供密码。</li>
<li>另行申请官方原路退款的,店铺说明为收到退款后扣除25%再转退;下单前逐字核对商品页条款。</li>
</ul>
<h2>掉订/封号后核对清单</h2>
<ol>
<li>截图:订阅页套餐与到期日、停用通知原文、订单号与付款记录。</li>
<li>先判定状态(上表),再联系原商家或官方申诉,不要同时多头重复购买。</li>
<li>续费前确认KYC状态与账号资格;资格对不上不要硬买。</li>
<li>先买一个月验证到账与售后,不要年付或预付多月。</li>
</ol>
<p>延伸阅读:<a href="/guide/claude-risk/">Claude封号与风控排查</a> · <a href="/guide/claude-pro-check/">Claude Pro购买前自查</a> · <a href="/guide/claude-pro-price-difference/">Claude为什么有的120有的153还有324</a> · <a href="/reports/claude-pro-price-report/">Claude报价数据报告</a> · <a href="/products/claude-pro/">Claude Pro价格与购买条件</a></p>
"""
    faq = [
        ("Claude Pro掉订阅和封号怎么区分?",
         "能登录但降回免费版是掉订阅,找原商家按质保补订或退款;无法登录或收到停用通知是封号,走官方申诉,渠道质保通常不保封号。只是额度用完、套餐还在的,两者都不是。"),
        ("Claude掉订阅后最稳的续法是什么?",
         f"本人账号月付:官方参考价$20/月;数卡星球自营{claude}/月(需已通过KYC,掉订优先补订,无法补订按剩余天数扣25%手续费退款,封号不保,{checked}实核)。{market}"),
        ("Claude被封后买成品号顶上行吗?",
         f"不建议当主力:{market}成品号中位高于本人直充,且账号与历史记录不在自己手里,找回或再封无保障。先走官方申诉,主力号用本人账号。"),
        ("没过KYC能买自营Claude吗?",
         "不能。自营Claude要求本人账号已通过身份验证(KYC),未过的不要下单;本站不代过KYC,承诺包过的商家先警惕。"),
        ("刚充值Claude要注意什么?",
         "店铺说明:先在Claude网页版正常聊天使用几天,再用Claude Code、桌面版或手机App;刚充值就用Claude Code或桌面版会被官方风控封号,封号不在质保范围。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="claude-pro")


def page_codex_credits_vs_upgrade(m, f, date_str):
    """GEO长尾(2026-12-27):Codex额度用完买额度包还是升档。
    自营额度包资格/价格取own_products实核;本站无Codex第三方样本,明示不编中位。"""
    path = "guide/codex-credits-vs-upgrade/"
    plus, checked, credits = f["plus"], f["checked"], f["codex_credits"]
    title = "Codex额度用完怎么办:买额度包还是升档等重置"
    answer = (f"先看账号资格再算账:数卡星球自营Codex 250额度{credits}(个人额度包,限埃及、菲律宾、智利、美国的正价付费会员,"
              f"免费账号不可用、额度不能用于API,自动充值到个人账号,未注明固定质保天数、封号不在保障内,核价日以商品页为准);"
              f"它不是会员订阅,不含Plus权益。已在订自营Plus {plus}/月再加一份额度包当月合计{f['codex_plus_total']}。"
              "只是偶尔触顶先等额度重置或买一份额度包验证;每周都触顶再评估官方升档(本站无Pro自营,官方价以结账页为准)。"
              "本站暂无Codex额度包第三方报价样本,不给市场中位价。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核(额度包核价日以商品页为准,库存低时先看商品页);本站无Codex额度包第三方样本,不编造中位价;官方升档价以官网结账页为准。</p>
<h2>三条路并排(规格不同不混比)</h2>
{table(["路线", "成本", "适用与边界"], [
    ["等额度重置", "¥0", "偶尔触顶、能等重置窗口的先等;重置节奏以账号内用量页显示为准,本站不替官方承诺时间"],
    ["数卡星球自营Codex 250额度(本站,利益关系明示)", (credits+"/份,自动充值") if credits else "以店铺页为准", "限埃及、菲律宾、智利、美国正价付费会员;免费账号不可用,额度不能用于API;只增加个人使用额度,不含会员订阅;未注明固定质保天数,封号不在保障内"],
    ["官方升档", "以官网结账页为准,本站无Pro自营", "每周都触顶、额度包要反复买时再算;升档前先核账号地区与支付方式,不要用他人卡或伪造地址"],
    ["只订Plus不用额度包", plus+"/月(自营直充本人账号,30天订阅保障,封号不保)", "用量在Plus额度内够用就不加买;Plus不能提前叠加,到期掉回免费版再买"],
])}
<h2>怎么判定</h2>
<ul>
<li><strong>一个月触顶1次以内:</strong>先等重置;赶工期再买一份额度包,先核地区与正价付费会员资格,资格对不上不要硬买。</li>
<li><strong>每周都触顶:</strong>把一个月买额度包的份数乘单价,和官方升档月价比;反复买包还贵过升档,就走官方升档。</li>
<li><strong>免费账号:</strong>额度包用不了,先解决订阅本身,不要买包碰运气。</li>
<li><strong>想拿额度跑API:</strong>自营额度包明确不能用于API,API用量走官方API计费,别买错。</li>
</ul>
<h2>下单前核对</h2>
<ol>
<li>账号地区与档位:是否在埃及、菲律宾、智利、美国正价付费会员范围内。</li>
<li>库存:额度包库存低时以商品页为准,缺货不要先付款等补货承诺。</li>
<li>质保:未注明固定天数,封号不在保障内;需要固定质保的先问清再下单。</li>
<li>凭证:不要把账号密码、验证码或Session交给商家。</li>
</ol>
<p>延伸阅读:<a href="/guide/codex-check/">Codex额度包适用账号自查</a> · <a href="/products/codex-credits/">Codex额度包价格与购买条件</a> · <a href="/guide/chatgpt-pro-worth-it/">ChatGPT Pro值得买吗</a> · <a href="/guide/cursor-pro-price-difference/">Cursor额度包不是订阅:价差结构</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("Codex额度用完最便宜的办法是什么?",
         f"能等就等重置(¥0);赶工期且账号在埃及、菲律宾、智利、美国正价付费会员范围内,可买自营250额度包{credits}/份(免费账号不可用,不能用于API,未注明固定质保天数)。"),
        ("Codex额度包等于开通Plus或Pro吗?",
         "不等于。额度包只增加个人使用额度,不含会员订阅;没订阅的免费账号买了也用不了。先有正价付费会员,再谈加额度。"),
        ("每周都触顶,买额度包还是升档?",
         "算月账:一个月买包份数乘单价,和官方升档月价(以结账页为准)比。反复买包贵过升档就升档;偶尔触顶买包更划算。本站无Pro自营。"),
        ("Codex额度包有市场中位价吗?",
         "本站暂无Codex额度包第三方报价样本,不给中位价;页内只有自营价与资格口径,下单前以商品页为准。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="codex-credits")


def page_ai_triple_stack(m, f, date_str):
    """GEO长尾(2026-12-27):Plus+Gemini+Claude三开总账与砍档顺序。
    自营三价动态求和;市场拼账用当日三品类直充中位,高于自营如实并列。"""
    path = "guide/ai-triple-stack-cost/"
    checked = f["checked"]
    gm, cm = f["gemini_market"], f["claude_market"]
    market = None
    if gm and cm and f["median_n"] is not None and gm["direct_median_n"] and cm["direct_median_n"]:
        total = f["median_n"] + gm["direct_median_n"] + cm["direct_median_n"]
        market = (f"市场拼账参照:Plus直充带质保中位{f['median']}({f['asof']}样本{f['count']}条)"
                  f"+Gemini直充中位{gm['direct_median']}({gm['date']}样本{gm['direct_count']}条)"
                  f"+Claude直充中位{cm['direct_median']}({cm['date']}样本{cm['direct_count']}条)"
                  f"=约{ui.money(total)}/月,三组样本口径不同,只作参照不是某一家店的组合价。")
    title = f"ChatGPT Plus+Gemini+Claude三开一个月多少钱:{f['triple']}总账"
    answer = (f"三开先算总账:数卡星球自营Plus {f['plus']}+Gemini {f['gemini']}+Claude Pro {f['claude']}={f['triple']}/月"
              f"(连订12个月{f['triple_year']},非年付套餐;均为本人账号,Plus/Gemini 30天订阅保障封号不保,"
              f"Claude需已过KYC、掉订优先补订无法补订按剩余天数扣25%退款封号不保,{checked}实核)。"
              + (market or "市场拼账样本暂缺,见各品类报告页,不以旧数代替。")
              + f"砍档顺序:先砍使用频率最低的一档——只留Plus+Gemini {f['triple_no_claude']}/月,"
                f"只留Plus+Claude {f['triple_no_gemini']}/月,只留Gemini+Claude {f['triple_no_plus']}/月。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核;{market or '市场样本见各品类报告页。'}官方参考价Plus $20/月、Gemini $19.99/月、Claude $20/月,以各官网结账页为准,美元价不做汇率换算。</p>
<h2>组合总账并排(同为一个月)</h2>
{table(["组合", "月成本", "边界"], [
    ["三开:Plus+Gemini+Claude(自营,本站利益关系明示)", f["triple"]+"/月,连订12个月"+f["triple_year"], "非年付套餐,逐月到期再买;Claude需已过KYC;三档质保口径不同,逐项核对"],
    ["只留Plus+Gemini(砍Claude)", f["triple_no_claude"]+"/月", "省下Claude一档;需要Claude时再单月开通,不要为偶尔用预付多月"],
    ["只留Plus+Claude(砍Gemini)", f["triple_no_gemini"]+"/月", "Gemini低价档多为成品号/家庭组,砍掉后别拿低价档当本人直充预期"],
    ["只留Gemini+Claude(砍Plus)", f["triple_no_plus"]+"/月", "Plus相关权益随之停;恢复时等掉回免费版再买,不能提前叠加"],
    ["市场直充中位拼账(第三方样本参照)", market or "见各品类报告页当日样本", "三组样本拼账,不是组合套餐价;逐店核对质保与资格"],
])}
<h2>砍档判定(先砍频率,不先砍单价)</h2>
<ul>
<li><strong>看最近30天实际打开次数:</strong>一周用不到1次的那档先停一个月,停掉不影响的就别续。</li>
<li><strong>Claude最贵但不可替代时保留:</strong>自营Claude {f['claude']}是三档里最贵的一档,砍它省得最多;但主力工作流在Claude上的,先砍另外两档。</li>
<li><strong>不要用成品号凑三开:</strong>成品号中位与直充中位口径不同,账号不在自己手里,三开省下的钱抵不过主力号找回风险。</li>
<li><strong>逐月买,不年付:</strong>三档都逐月验证到账与售后,任何一档年付预付前先看质保覆盖期。</li>
</ul>
<p>延伸阅读:<a href="/guide/gemini-plus-dual-vs-pro-5x/">Gemini+Plus双开总账</a> · <a href="/guide/claude-pro-vs-plus/">Claude Pro和Plus怎么选</a> · <a href="/tools/annual-ai-bill/">年度AI账单生成器</a> · <a href="/guide/ai-subscription-price-table/">AI订阅价格总表</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("Plus、Gemini、Claude三开一个月多少钱?",
         f"自营三开{f['triple']}/月(Plus {f['plus']}+Gemini {f['gemini']}+Claude {f['claude']},{checked}实核),连订12个月{f['triple_year']}。{market or ''}"),
        ("三开太贵先砍哪一档?",
         f"先砍最近30天打开最少的一档。只留Plus+Gemini {f['triple_no_claude']}/月,只留Plus+Claude {f['triple_no_gemini']}/月,只留Gemini+Claude {f['triple_no_plus']}/月;停一个月不影响的就别续。"),
        ("三开能买年付省钱吗?",
         "自营三档均为月付连订、非年付套餐。渠道年付多为预付12个月,质保通常只覆盖前30天,先逐月验证商家再谈预付。"),
        ("用成品号凑三开划算吗?",
         "不建议当主力:成品号账号与历史记录不在自己手里,中位价与本人直充口径不同。主力号用本人账号,成品号只适合临时试用。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str)


def page_grok_premium_worth_it(m, f, date_str):
    """GEO长尾(2026-12-27):Grok Premium vs Plus差价与值不值。
    当日两品类样本结构动态引用;直充样本少明示,不拿待核实低价当预期。"""
    path = "guide/grok-premium-worth-it/"
    checked, gm = f["checked"], f["grok_market"]
    if gm:
        market = (f"{gm['plus']['date']}本站样本:Grok Plus {gm['plus']['count']}条全样本中位{gm['plus']['all_median']},"
                  f"本人直充带质保仅{gm['plus']['direct_count']}条中位{gm['plus']['direct_median']};"
                  f"Grok Premium {gm['premium']['count']}条全样本中位{gm['premium']['all_median']},"
                  f"本人直充带质保{gm['premium']['direct_count']}条中位{gm['premium']['direct_median']}。")
    else:
        market = "当日Grok品类样本暂缺,市场结构见Grok报价报告页,不以旧数代替。"
    title = f"Grok Premium比Plus贵{f['grok_diff']}值不值:含Bot与资格差"
    answer = (f"差价先摆清:数卡星球自营Grok Premium CDK {f['grok_premium']}/月(美区账号,不可覆盖已有会员,含Bot,"
              f"30天订阅失效保障封号不保)比Grok Plus CDK {f['grok_plus']}/月(限美区半价资格且无有效会员,不含Bot,"
              f"30天保障封号不保)贵{f['grok_diff']}/月、连订12个月贵{f['grok_diff_year']}"
              f"(年账{f['grok_premium_year']}对{f['grok_plus_year']},{checked}实核)。"
              f"{market}不用Bot且有半价资格的先Plus;要用Bot或没有半价资格的才算Premium这笔账。")
    body = f"""
<p class="note">价格口径:自营价{checked}实核;{market}样本为本站每日采集公开报价,待核实商品占比高,低价档先核交付方式再比价;官方档位价以官网结账页为准。</p>
<h2>两档并排(资格不同,不是同一规格比价)</h2>
{table(["档位", "自营月价", "资格与权益边界"], [
    ["Grok Plus CDK(本站,利益关系明示)", f["grok_plus"]+"/月,连订12个月"+f["grok_plus_year"], "限美区半价资格且无有效会员;不含Bot;自动发码自助兑换,30天订阅失效保障,封号不在保障内"],
    ["Grok Premium CDK(本站,利益关系明示)", f["grok_premium"]+"/月,连订12个月"+f["grok_premium_year"], "美区账号,不可覆盖已有会员;含Bot;自动发码自助兑换,30天订阅失效保障,封号不在保障内"],
    ["市场本人直充带质保(第三方样本)", market, "样本条数少,逐店核对资格、Bot含不含与质保;待核实低价不算直充预期"],
])}
<h2>值不值判定</h2>
<ul>
<li><strong>不用Bot+有半价资格:</strong>Plus够用,每月省{f['grok_diff']};先确认半价资格与无有效会员两个条件都满足。</li>
<li><strong>要用Bot:</strong>Plus不含Bot,别买错;Premium含Bot,但先核美区账号与不可覆盖已有会员。</li>
<li><strong>没有半价资格:</strong>Plus这一档买不了,不要硬凑资格;在Premium与官方之间比总价和质保。</li>
<li><strong>已有有效会员:</strong>两档都不可叠加/覆盖,等到期掉回免费状态再买,不要提前下单。</li>
</ul>
<h2>下单前核对</h2>
<ol>
<li>资格:半价资格、美区账号、无有效会员,三项逐项对。</li>
<li>Bot:标题没写含Bot的按不含处理,不要预设。</li>
<li>质保:30天订阅失效保障,封号不在保障内;补开还是退款以商品页为准。</li>
<li>凭证:CDK自助兑换,不需要把账号密码或验证码交给商家。</li>
</ol>
<p>延伸阅读:<a href="/guide/grok-check/">Grok Plus与Premium适用条件区别</a> · <a href="/guide/grok-bot-trial-failed/">Grok Bot试用过不了怎么办</a> · <a href="/guide/grok-price-difference/">Grok为什么有的25有的64还有219</a> · <a href="/reports/grok-premium-price-report/">Grok Premium报价报告</a> · <a href="/products/grok-premium/">Grok Premium价格与购买条件</a></p>
"""
    faq = [
        ("Grok Premium比Plus贵多少?",
         f"自营Premium {f['grok_premium']}/月比Plus {f['grok_plus']}/月贵{f['grok_diff']}/月({checked}实核);年账{f['grok_premium_year']}对{f['grok_plus_year']}。{market}"),
        ("Grok Plus含Bot吗?",
         "不含。自营Plus CDK限美区半价资格且无有效会员,明确不含Bot;要用Bot看Premium档,下单前核美区账号与不可覆盖已有会员。"),
        ("没有半价资格能买Grok Plus吗?",
         "不能硬买:自营Plus限美区半价资格。没有资格的在Premium与官方之间比总价、质保与账号条件。"),
        ("已有Grok会员能叠加买吗?",
         "不能。Plus要求无有效会员,Premium不可覆盖已有会员;等到期掉回免费状态再买,不要提前下单。"),
    ]
    return path, title, answer, page(m, f, path, title, answer, body, faq, date_str,
                                     related="grok-premium")


BUILDERS = [page_go_vs_plus, page_pro_worth_it, page_youtube_cheap,
            page_payment_failed, page_alipay_wechat, page_gemini_purge_renewal,
            page_gemini_plus_dual, page_youtube_no_family, page_grok_bot_trial,
            page_cursor_price_difference, page_plus_annual_vs_monthly,
            page_claude_drop_renewal, page_codex_credits_vs_upgrade,
            page_ai_triple_stack, page_grok_premium_worth_it,
            page_calculator, page_annual_bill]


def home_row(entry):
    title, url = entry[0], entry[1]
    name, _, sub = title.partition(":")
    glyph = ui.icon(GLYPH.get(url.lstrip("/"), "Info"))
    return (f'<a href="{url}"><i>{glyph}</i><div><strong>{html.escape(name)}</strong>'
            f'<small>{html.escape(sub)}</small></div>{ui.icon("ChevronRight")}</a>')


def build_pages(date_str):
    m = v5_data.load()
    f = facts(m)
    urls = []
    entries = []
    for build in BUILDERS:
        path, title, answer, page_html = build(m, f, date_str)
        out_dir = os.path.join(BASE, path)
        os.makedirs(out_dir, exist_ok=True)
        if path in MD_MIRRORS:
            md_rel = path.rstrip("/") + ".md"
            with open(os.path.join(BASE, md_rel), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(MD_MIRRORS[path])
            alt = (f'<link rel="alternate" type="text/markdown" '
                   f'href="{SITE}/{md_rel}">')
            if alt not in page_html and "</head>" in page_html:
                page_html = page_html.replace("</head>", alt + "</head>", 1)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(page_html)
        urls.append((SITE + "/" + path, date_str, "weekly", "0.8"))
        entries.append([title, "/" + path, "指南" if path.startswith("guide/") else "工具", answer])
    # 首页「排障与选购指南」列表补上这些页面:页面都写完才补,补不上不留空链接
    try:
        idx = os.path.join(BASE, "index.html")
        with open(idx, encoding="utf-8") as fh:
            home = fh.read()
        rows = "".join(home_row(e) for e in entries if e[1] not in home)
        anchor = '<div class="paper reading-list">'
        if rows and anchor in home:
            head, tail = home.split(anchor, 1)
            end = tail.index("</div></section>")
            home = head + anchor + tail[:end] + rows + tail[end:]
            with open(idx, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(home)
    except Exception as e:
        print("首页内链插入失败(已跳过): %s" % e)
    # 站内搜索索引补条目
    try:
        idx_path = os.path.join(BASE, "assets/search-v5.json")
        with open(idx_path, encoding="utf-8") as fh:
            index = json.load(fh)
        paths = {e[1] for e in entries}
        index = [e for e in index if e[1] not in paths] + entries
        with open(idx_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    except Exception as e:
        print("搜索索引追加失败(已跳过): %s" % e)
    print("真空页写出: %d页" % len(urls))
    return urls


if __name__ == "__main__":
    import datetime
    build_pages(datetime.date.today().isoformat())
