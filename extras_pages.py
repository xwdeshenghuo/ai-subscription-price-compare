#!/usr/bin/env python3
"""推广矩阵第二批站内承接页(2026-12-13):工具/FAQ/指南/RSS/OpenAPI/英文页/手册。
由 build_static.build() 每日调用,数字全部来自当日真实报价,不编造。
对应 promotion-methods.md:#40 #41 #43 #47 #49 #74 #89 #107 #125 #138 #142 #143/#163 #153
"""
import json
import os
import statistics
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com/"
CST = timezone(timedelta(hours=8))

TOOL_CSS = """<style>
.tool label{display:block;margin:14px 0 4px;font-size:14px}
.tool input,.tool select{width:100%;max-width:420px;padding:10px;font-size:16px;box-sizing:border-box;border:1px solid #d8d8d2;border-radius:8px;background:#fff}
.tool .out{background:#f4f6f2;border:1px solid #e2e6dc;border-radius:10px;padding:16px;margin:18px 0;font-size:17px;line-height:1.7}
.tool button{padding:10px 18px;font-size:15px;border:0;border-radius:8px;background:#1c2b21;color:#fff;cursor:pointer;margin:8px 8px 0 0}
.tool table{border-collapse:collapse;margin:14px 0;width:100%}
.tool th,.tool td{border:1px solid #e0e0da;padding:8px 10px;text-align:left;font-size:14px}
.tool th{background:#f6f6f4}
</style>"""


def _write(rel, content):
    p = os.path.join(BASE, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    return p


def _stats(items, normalize_category, mode_of):
    warr, bare, finished = [], [], []
    regions = {}
    for it in items:
        price = it.get("price")
        if price is None:
            continue
        cat = it.get("_reclass") or normalize_category(it.get("variant"))
        mode = mode_of(cat, it.get("title") or "")
        (warr if mode == "直充带质保" else bare).append(float(price))
        if cat == "成品号":
            finished.append(float(price))
        for kw in ("菲区", "美区", "土区", "埃及", "港区", "日区", "欧区", "英区"):
            if kw in (it.get("title") or ""):
                regions.setdefault(kw, []).append(float(price))
    def med(xs):
        return round(statistics.median(xs), 2) if xs else None
    return {
        "warr_n": len(warr), "warr_med": med(warr),
        "warr_lo": min(warr) if warr else None, "warr_hi": max(warr) if warr else None,
        "bare_n": len(bare), "bare_med": med(bare),
        "fin_n": len(finished), "fin_med": med(finished),
        "regions": {k: (len(v), med(v), min(v), max(v)) for k, v in sorted(regions.items()) if len(v) >= 2},
    }


def _article(title, excerpt, body_html, root):
    return ('  <article class="article">\n    <h1>%s</h1>\n    <p class="excerpt">%s</p>\n'
            '    <div class="prose tool">\n%s\n    </div>\n  </article>' % (title, excerpt, body_html))


def build_extras(data, kept, date_str, blog_shell, esc, normalize_category, mode_of, posts):
    st = _stats(kept, normalize_category, mode_of)
    urls = []

    def page(rel_dir, title, desc, body, root):
        url = SITE + rel_dir
        html = blog_shell(title, desc, _article(esc(title), esc(desc), body, root), root, url=url)
        _write(os.path.join(rel_dir, "index.html"), html)
        urls.append((url, date_str, "weekly", "0.7"))
        return url

    # ---- #47/#43 地区价计算器 + 渠道地区对照表(真实标题样本统计) ----
    rows = "".join(
        "<tr><td>%s</td><td>%d 条</td><td>¥%s</td><td>¥%s–%s</td></tr>" % (k, n, m, lo, hi)
        for k, (n, m, lo, hi) in st["regions"].items()) or "<tr><td colspan=4>今日样本不足</td></tr>"
    page("tools/region-price/", "ChatGPT Plus 地区价计算器与渠道地区对照",
         "输入某地区订阅的当地货币价与汇率，算人民币实际成本；附今日公开报价里各地区渠道的真实样本中位价对照。数卡星球整理，数据每日更新。",
         TOOL_CSS + """
<p>不同地区的官方订阅价、税费和渠道报价都不一样。先用计算器把当地货币价换算成人民币，再看下面今日公开报价的地区样本对照，别只比一个数字。</p>
<label>当地货币价格（例如美元价填 20）</label><input id="amt" type="number" value="20" step="0.01">
<label>汇率（人民币 / 当地货币，按银行实际扣款填）</label><input id="fx" type="number" value="7.20" step="0.0001">
<label>税率（百分比，不确定填 0）</label><input id="tax" type="number" value="0" step="0.1">
<div class="out" id="out"></div>
<h2>今日公开报价：标题写明地区的渠道样本（%s）</h2>
<table><tr><th>地区（商家标题原文）</th><th>样本</th><th>中位价</th><th>区间</th></tr>%s</table>
<p>说明：地区是商家标题的说法，本站不逐单核实交付地区；样本少于 2 条的地区不列。直充带质保今日中位价 ¥%s（%d 条），站长自营 Plus ¥122、质保 30 天，售价定行业中位数。完整报价见<a href="../../#quotes">严选报价</a>。</p>
<script>
function calc(){var a=+amt.value||0,f=+fx.value||0,t=+tax.value||0;
out.innerHTML='换算约 <b>¥'+(a*f*(1+t/100)).toFixed(2)+'</b> / 月';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc)});calc();
</script>""" % (date_str, rows, st["warr_med"], st["warr_n"]), "../../")

    # ---- #49 直充 vs 成品号对照工具 ----
    page("tools/direct-vs-account/", "直充和成品号怎么选：价格与风险对照",
         "用今日真实报价中位价对照直充带质保与成品号的价差、交付方式和售后边界，帮你按账号情况选。数卡星球整理。",
         TOOL_CSS + """
<p>先看今日真实数字（%s，每日自动更新）：</p>
<table><tr><th>类型</th><th>样本</th><th>中位价</th><th>交付</th><th>售后边界</th></tr>
<tr><td>直充带质保</td><td>%d 条</td><td>¥%s</td><td>充到你自己的账号</td><td>标题写明质保时长，掉订阅按商家规则处理</td></tr>
<tr><td>成品号</td><td>%d 条</td><td>¥%s</td><td>商家给的现成账号</td><td>账号不是你的，改密/找回/封号风险自担</td></tr>
<tr><td>裸低价（其余）</td><td>%d 条</td><td>¥%s</td><td>各家不一</td><td>标题未写质保，下单前逐字看详情</td></tr></table>
<h2>三问自查</h2>
<label>你有自己长期用的账号吗？</label>
<select id="q1"><option value="1">有，里面有对话记录</option><option value="0">没有，新号随便</option></select>
<label>订阅中途掉了，你能接受重新买吗？</label>
<select id="q2"><option value="0">不能，要稳</option><option value="1">能，便宜优先</option></select>
<label>预算</label>
<select id="q3"><option value="0">中位价附近，买省心</option><option value="1">越低越好</option></select>
<div class="out" id="out"></div>
<p>站长自营 Plus ¥122（直充带质保 30 天）与今日中位价 ¥%s 基本持平，见<a href="../../#quotes">严选报价</a>。本站与 OpenAI 无隶属关系，价格库存以下单页为准。</p>
<script>
function calc(){var s=+q1.value*2+(+q2.value)+(+q3.value);
out.innerHTML=s<=1?'建议：<b>直充带质保</b>，充自己账号，掉订阅有质保兜底。':
(s>=3?'你偏向低价：成品号/裸低价便宜，但账号与售后风险要自己担，下单前看清质保写法。':
'两可：预算紧可选裸低价里标题写清规则的；怕麻烦就直充带质保。');}
document.querySelectorAll('select').forEach(function(i){i.addEventListener('change',calc)});calc();
</script>""" % (date_str, st["warr_n"], st["warr_med"], st["fin_n"], st["fin_med"],
              st["bare_n"], st["bare_med"], st["warr_med"]), "../../")

    # ---- #138 订阅年化成本计算器 ----
    page("tools/annual-cost/", "AI 订阅年化成本计算器：一年到底花多少",
         "把 ChatGPT、Claude、Gemini、YouTube 等订阅月费加总，算月支出与年支出，看看哪些该砍。数卡星球整理，只算账不收集输入。",
         TOOL_CSS + """
<p>月费看着小，一年加总吓一跳。预填的是站长自营在售价（Plus ¥122、Go ¥37、Gemini ¥146、YouTube ¥85），不用就清零，改成你自己的实际月费。</p>
<label>ChatGPT Plus（元/月）</label><input class="m" type="number" value="122">
<label>ChatGPT Go（元/月）</label><input class="m" type="number" value="0">
<label>Gemini（元/月）</label><input class="m" type="number" value="0">
<label>YouTube Premium（元/月）</label><input class="m" type="number" value="85">
<label>Claude / Cursor / 其他（元/月）</label><input class="m" type="number" value="0">
<div class="out" id="out"></div>
<p>省钱顺序：先砍一个月没打开过的；再把年付/家庭组资格问清；最后比渠道价——今日直充带质保中位价 ¥%s，见<a href="../../#quotes">严选报价</a>。</p>
<script>
function calc(){var s=0;document.querySelectorAll('.m').forEach(function(i){s+=+i.value||0});
out.innerHTML='月支出 <b>¥'+s.toFixed(2)+'</b>，年支出 <b>¥'+(s*12).toFixed(2)+'</b>';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc)});calc();
</script>""" % st["warr_med"], "../../")

    # ---- #142 续费日历 ICS 生成 ----
    page("tools/renewal-calendar/", "AI 订阅续费提醒日历生成（ICS）",
         "填订阅名和到期日，生成可导入手机日历的 ICS 文件，到期前 3 天提醒续费，避免自动扣款失败或忘了续。数卡星球整理，本地生成不上传。",
         TOOL_CSS + """
<label>订阅名称</label><input id="name" type="text" value="ChatGPT Plus">
<label>到期日</label><input id="date" type="date">
<label>提前提醒（天）</label><input id="days" type="number" value="3" min="0" max="30">
<button type="button" id="dl">生成并下载 ICS</button>
<div class="out" id="out">填好点按钮，文件在浏览器本地生成，不上传任何数据。</div>
<p>续费前先看今日行情：直充带质保中位价 ¥%s（%s），<a href="../../#quotes">严选报价</a>每日更新；TG 频道 @wzrjjl 有每日行情日报。</p>
<script>
dl.onclick=function(){if(!date.value){out.textContent='先选到期日';return}
var d=date.value.replace(/-/g,''),n=name.value||'AI订阅',k=+days.value||0;
var ics=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//shukaplanet//renewal//CN','BEGIN:VEVENT',
'UID:'+Date.now()+'@shukaplanet.com','DTSTAMP:'+d+'T000000Z','DTSTART;VALUE=DATE:'+d,
'SUMMARY:'+n+' 到期续费提醒','DESCRIPTION:续费前查看数卡星球 shukaplanet.com 今日行情',
'BEGIN:VALARM','TRIGGER:-P'+k+'D','ACTION:DISPLAY','DESCRIPTION:'+n+' 即将到期','END:VALARM',
'END:VEVENT','END:VCALENDAR'].join('\\r\\n');
var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([ics],{type:'text/calendar'}));
a.download='renewal.ics';a.click();out.textContent='已生成 renewal.ics，导入手机日历即可。';};
</script>""" % (st["warr_med"], date_str), "../../")

    # ---- #89 FAQ 问答页 + FAQPage 结构化数据 ----
    faqs = [
        ("ChatGPT Plus 绑卡被拒怎么办？",
         "先分清是发卡行拒绝、3DS 验证没过、账单地址不一致还是地区不支持：换一张支持境外线上支付的卡、核对账单地址与卡面信息、不要短时间反复重试。详细排查见本站排障文章。实在付不了，可选直充到自己账号的渠道，下单前看清质保写法。"),
        ("直充和成品号有什么区别？",
         "直充是把订阅充到你自己的账号，账号和记录都是你的；成品号是商家给的现成账号，便宜但改密、找回、封号风险自担。今日报价中位价对照见本站「直充和成品号怎么选」工具页。"),
        ("半价 Plus 是真的吗？",
         "半价渠道通常只限符合优惠资格的部分账号，不是人人能充。买之前问清三句：我的账号能不能充、失败是否全额退、多久退款。资格写不清的不要买。"),
        ("质保 30 天保什么？",
         "一般保订阅在质保期内掉线/失效，按商家规则补或退；封号通常不在质保内。具体以商品详情页写法为准，本站只摘录商家标题原文，不核实第三方质保。站长自营 Plus 质保 30 天。"),
        ("数卡星球是官方吗？",
         "不是。本站是独立第三方比价与排障站点，与 OpenAI、Google、Anthropic 等厂商无隶属关系。标注「站长自营」的商品由本站维护者经营，其余为第三方公开报价。"),
        ("价格多久更新一次？",
         "报价每日自动抓取更新，页面标注数据时间；价格、库存与质保以商家实际下单页为准。公开数据可下载 CSV/JSON，引用请注明来源数卡星球 shukaplanet.com。"),
        ("订阅到期忘了续怎么办？",
         "用本站续费日历工具生成 ICS 导入手机日历，到期前提醒；或关注 TG 频道 @wzrjjl 每日行情日报。续费前对照当日中位价，别按旧价下单。"),
    ]
    faq_html = "".join("<h2>%s</h2><p>%s</p>" % (esc(q), esc(a)) for q, a in faqs)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
                        ensure_ascii=False)
    page("faq/", "AI 订阅常见问题：绑卡被拒、直充与成品号、半价与质保",
         "ChatGPT Plus 绑卡被拒、直充和成品号区别、半价资格、质保范围等高频问题一次说清。数卡星球整理，只写核实过的口径。",
         faq_html + '<p>更多排障步骤见<a href="../posts/">排障文章</a>，今日报价见<a href="../#quotes">严选报价</a>。</p>'
         '<script type="application/ld+json">' + faq_ld + "</script>", "../")

    # ---- #125 Plus / Pro / Go 区别 ----
    page("guide/plus-pro-go/", "ChatGPT Plus、Pro、Go 怎么选：档位区别与今日行情",
         "Go 是低价入门档、Plus 是主力档、Pro 是高用量档。结合站长自营在售价与今日直充带质保中位价，帮你按用量选档不花冤枉钱。",
         """<table><tr><th>档位</th><th>适合谁</th><th>参考价</th></tr>
<tr><td>Go</td><td>轻度使用、先试水</td><td>站长自营 ¥37/月</td></tr>
<tr><td>Plus</td><td>每天都用、主力档</td><td>官方 $20/月；站长自营直充 ¥122/月、质保 30 天；今日直充带质保中位价 ¥%s（%d 条，%s）</td></tr>
<tr><td>Pro</td><td>重度用量、额度敏感</td><td>官方高价档，渠道价差大，下单前逐字核对交付与质保</td></tr></table>
<p>选档原则：先按用量选档，再比渠道价；不要为了便宜买错档，也不要轻度使用上高价档。已有有效订阅的账号一般不能叠加覆盖充值，等到期再续。完整报价见<a href="../../#quotes">严选报价</a>，年化成本用<a href="../../tools/annual-cost/">年化成本计算器</a>算。</p>"""
         % (st["warr_med"], st["warr_n"], date_str), "../../")

    # ---- #41 报错词典页 + 仓库 docs ----
    errors = [
        ("Your card was declined", "发卡行拒绝。查卡是否开通境外线上支付、余额与限额，不要短时间反复重试。"),
        ("Insufficient funds", "余额不足或预授权占用。补足余额后再试，注意税费会让实际扣款高于标价。"),
        ("Authentication required / 3DS", "银行验证没完成。在银行 App 里确认这笔交易，或换一张支持 3DS 的卡。"),
        ("Billing address mismatch", "账单地址与发卡行记录不一致。按卡面/银行预留地址填写，真实地址优先。"),
        ("Region / country not supported", "账号或支付地区不支持。核对账号地区与支付方式地区是否一致。"),
        ("Subscription already active", "账号已有有效订阅，不能叠加覆盖。等到期后再续，或先取消自动续订。"),
        ("Too many attempts", "重试太频繁触发风控。停一段时间再试，期间不要换着卡连刷。"),
        ("Payment method not supported", "支付方式不被接受。换支持境外线上支付的卡，或走直充渠道。"),
    ]
    err_html = "<table><tr><th>报错原文</th><th>什么意思 / 先查什么</th></tr>" + "".join(
        "<tr><td><code>%s</code></td><td>%s</td></tr>" % (esc(e), esc(x)) for e, x in errors) + "</table>"
    page("guide/error-codes/", "ChatGPT 付款报错词典：英文报错对照与排查",
         "card declined、insufficient funds、3DS、地区不支持等常见英文付款报错是什么意思、先查什么。数卡星球整理。",
         TOOL_CSS + err_html + '<p>分步排查见<a href="../../posts/">排障文章</a>；付不了可选直充到自己账号，今日中位价 ¥%s，见<a href="../../#quotes">严选报价</a>。</p>' % st["warr_med"],
         "../../")
    _write("docs/error-codes.md",
           "# ChatGPT 付款报错词典\n\n整理：数卡星球 https://shukaplanet.com/guide/error-codes/\n\n"
           + "\n".join("- `%s`：%s" % (e, x) for e, x in errors) + "\n")

    # ---- #74 避坑手册(可打印页) ----
    page("handbook/", "AI 订阅避坑手册：买前、付款、质保、续费清单",
         "一页清单：选档、比价口径、半价资格、质保写法、绑卡排查、到期续费。数卡星球整理，可打印收藏。",
         """<h2>买前</h2><ul><li>先按用量选档（Go/Plus/Pro），再比渠道价。</li>
<li>只比同口径：直充带质保 vs 成品号/裸低价不是一回事。</li>
<li>半价先问资格：能不能充、失败退不退、多久退。</li></ul>
<h2>付款</h2><ul><li>绑卡被拒先查发卡行境外支付、3DS、账单地址，别连刷。</li>
<li>实际扣款含税费与货币转换费，用成本计算器先算。</li></ul>
<h2>质保</h2><ul><li>看清质保时长、保什么（掉订阅）、封号保不保、怎么赔。</li>
<li>标题没写质保的，按裸低价对待。</li></ul>
<h2>续费</h2><ul><li>到期前对照当日中位价（今日 ¥%s，%s），别按旧价下单。</li>
<li>用续费日历工具设提醒；TG @wzrjjl 每日行情日报。</li></ul>
<p>今日报价：<a href="../#quotes">数卡星球严选报价</a>（站长自营 Plus ¥122、质保 30 天，售价定行业中位数）。本站与各 AI 厂商无隶属关系。</p>"""
         % (st["warr_med"], date_str), "../")

    # ---- #107 英文页 ----
    page("en/", "Shuka Planet: AI Subscription Price Comparison & Payment Troubleshooting",
         "Daily-updated ChatGPT Plus price comparison (direct top-up with warranty vs low-price listings), payment troubleshooting guides and open price data from Shuka Planet.",
         """<p>Shuka Planet tracks public ChatGPT Plus listings daily and labels each by delivery type:
<strong>direct top-up with warranty</strong> (charged to your own account) vs <strong>bare low-price</strong> listings.</p>
<p>Today (%s): %d direct-top-up-with-warranty listings, median ¥%s (range ¥%s–%s).
The site operator's own Plus listing is ¥122/month with 30-day warranty, priced at the market median.</p>
<ul><li><a href="../#quotes">Today's price comparison</a></li>
<li><a href="../faq/">FAQ (Chinese)</a></li>
<li><a href="../api/prices.json">Open price data (JSON)</a> · <a href="../prices.csv">CSV</a></li>
<li><a href="https://t.me/wzrjjl" target="_blank" rel="noopener noreferrer">Telegram daily report @wzrjjl</a></li></ul>
<p>Independent third-party site, not affiliated with OpenAI, Google or Anthropic. Prices and stock are subject to each seller's checkout page. Cite data as: Shuka Planet, shukaplanet.com.</p>"""
         % (date_str, st["warr_n"], st["warr_med"], st["warr_lo"], st["warr_hi"]), "../")

    # ---- #143/#163 RSS ----
    now = datetime.now(CST)
    items_xml = []
    items_xml.append(
        "<item><title>今日行情 %s：直充带质保中位价 ¥%s</title><link>%s</link>"
        "<guid>%s#%s</guid><pubDate>%s</pubDate>"
        "<description>%d 条直充带质保样本，中位价 ¥%s，区间 ¥%s–%s；站长自营 Plus ¥122。数卡星球每日更新。</description></item>"
        % (date_str, st["warr_med"], SITE, SITE, date_str, format_datetime(now),
           st["warr_n"], st["warr_med"], st["warr_lo"], st["warr_hi"]))
    for p in posts:
        try:
            pub = format_datetime(datetime.strptime(p["date"], "%Y-%m-%d").replace(tzinfo=CST))
        except ValueError:
            pub = format_datetime(now)
        items_xml.append(
            "<item><title>%s</title><link>%sposts/%s/</link><guid>%sposts/%s/</guid>"
            "<pubDate>%s</pubDate><description>%s</description></item>"
            % (esc(p["title"]), SITE, p["slug"], SITE, p["slug"], pub, esc(p["excerpt"])))
    _write("feed.xml",
           '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
           "<title>数卡星球 · AI 订阅行情与排障</title><link>%s</link>"
           "<description>ChatGPT Plus 等海外 AI 订阅每日报价中位价与付款排障文章。整理：数卡星球。</description>"
           "<language>zh-CN</language>%s</channel></rss>\n" % (SITE, "".join(items_xml)))

    # ---- #153 OpenAPI ----
    _write("openapi.json", json.dumps({
        "openapi": "3.0.3",
        "info": {"title": "数卡星球 AI 订阅公开报价 API", "version": "1.0.0",
                 "description": "每日更新的 ChatGPT Plus 公开报价数据。引用请注明来源：数卡星球 shukaplanet.com。价格库存以下单页为准。",
                 "contact": {"url": SITE}},
        "servers": [{"url": SITE.rstrip("/")}],
        "paths": {
            "/api/prices.json": {"get": {"summary": "全部报价（带来源字段）",
                "responses": {"200": {"description": "JSON：source/meta/items"}}}},
            "/prices.csv": {"get": {"summary": "全部报价 CSV",
                "responses": {"200": {"description": "CSV 文件"}}}},
            "/prices.json": {"get": {"summary": "原始抓取报价 JSON",
                "responses": {"200": {"description": "JSON：meta/items"}}}},
        },
    }, ensure_ascii=False, indent=2) + "\n")

    # ---- #40 开源查价脚本示例 ----
    _write("examples/query_prices.py", '''#!/usr/bin/env python3
"""数卡星球公开报价查价示例:拉取 https://shukaplanet.com/api/prices.json,
按标题是否写明质保分直充带质保/裸低价,输出中位价。引用数据请注明来源。"""
import json
import statistics
import urllib.request

URL = "https://shukaplanet.com/api/prices.json"

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-example/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    items = [i for i in data["items"] if i.get("price") is not None]
    warr = [i["price"] for i in items if "质保" in (i.get("title") or "")]
    print("来源:", data.get("source"))
    print("报价 %d 条,标题写明质保 %d 条,中位价 ¥%.2f" % (
        len(items), len(warr), statistics.median(warr) if warr else 0))

if __name__ == "__main__":
    main()
''')
    print("第二批承接页: %d 个新页 + feed.xml + openapi.json + examples/query_prices.py" % len(urls))
    return urls
