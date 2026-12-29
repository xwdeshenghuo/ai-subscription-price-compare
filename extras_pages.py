#!/usr/bin/env python3
"""推广矩阵第二批站内承接页(2026-12-13):工具/FAQ/指南/RSS/OpenAPI/英文页/手册。
由 build_static.build() 每日调用,数字全部来自当日真实报价,不编造。
对应 promotion-methods.md:#40 #41 #43 #47 #49 #74 #89 #107 #125 #138 #142 #143/#163 #153
"""
import json
import os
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
    # Match the storefront and public reports. The old arguments are kept
    # so existing batch generators can continue calling this helper.
    from v5_data import classify, median as med
    warr, bare, finished = [], [], []
    regions = {}
    for it in items:
        price = it.get("price")
        if price is None:
            continue
        profile = classify(it)
        mode = profile["mode"]
        (warr if mode == "直充带质保" else bare).append(float(price))
        if profile["delivery"] == "成品账号":
            finished.append(float(price))
        for kw in ("菲区", "美区", "土区", "埃及", "港区", "日区", "欧区", "英区"):
            if kw in (it.get("title") or ""):
                regions.setdefault(kw, []).append(float(price))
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
    from v5_data import load
    market = load(data, kept)
    catalog = {p["id"]: p for p in market["products"]}
    plus = catalog["chatgpt-plus"]
    price = plus["price"]
    go = catalog["chatgpt-go"]
    youtube = catalog["youtube-premium"]["price"]
    disclosure = ("自营 Plus ¥%s，%s（报价日期 %s）" %
                  (price, esc(plus["conditions"]), plus["collected_at"])) if price else "暂无自营报价"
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
<p>地区来自商品标题，本站未逐单核实交付地区。样本少于 2 条的地区不列。直充带质保中位价 ¥%s（%d 条）。%s。完整报价见<a href="../../#quotes">严选报价</a>。</p>
<script>
function calc(){var a=+amt.value||0,f=+fx.value||0,t=+tax.value||0;
out.innerHTML='换算约 <b>¥'+(a*f*(1+t/100)).toFixed(2)+'</b> / 月';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc)});calc();
</script>""" % (date_str, rows, st["warr_med"], st["warr_n"], disclosure), "../../")

    # ---- #49 直充 vs 成品号对照工具 ----
    page("tools/direct-vs-account/", "直充和成品号怎么选：价格与风险对照",
         "用今日真实报价中位价对照直充带质保与成品号的价差、交付方式和售后边界，帮你按账号情况选。数卡星球整理。",
         TOOL_CSS + """
<p>先看今日真实数字（%s，每日自动更新）：</p>
<table><tr><th>类型</th><th>样本</th><th>中位价</th><th>交付</th><th>售后边界</th></tr>
<tr><td>直充带质保</td><td>%d 条</td><td>¥%s</td><td>充到你自己的账号</td><td>商家标注质保，时长和赔付范围须另行确认</td></tr>
<tr><td>成品号</td><td>%d 条</td><td>¥%s</td><td>商家给的现成账号</td><td>账号不是你的，改密/找回/封号风险自担</td></tr>
<tr><td>裸低价（含成品号）</td><td>%d 条</td><td>¥%s</td><td>各家不一</td><td>未满足直充带质保比较条件，交付与质保需单独核实</td></tr></table>
<h2>三问自查</h2>
<label>你有自己长期用的账号吗？</label>
<select id="q1"><option value="1">有，里面有对话记录</option><option value="0">没有，新号随便</option></select>
<label>订阅中途掉了，你能接受重新买吗？</label>
<select id="q2"><option value="0">不能，要稳</option><option value="1">能，便宜优先</option></select>
<label>预算</label>
<select id="q3"><option value="0">中位价附近，买省心</option><option value="1">越低越好</option></select>
<div class="out" id="out"></div>
<p>%s。完整价格见<a href="../../#quotes">严选报价</a>。本站与 OpenAI 无隶属关系，价格库存以下单页为准。</p>
<script>
function calc(){var s=+q1.value*2+(+q2.value)+(+q3.value);
out.innerHTML=s<=1?'建议：<b>直充带质保</b>，充自己账号，掉订阅有质保兜底。':
(s>=3?'你偏向低价：成品号/裸低价便宜，但账号与售后风险要自己担，下单前看清质保写法。':
'两可：预算紧可选裸低价里标题写清规则的；怕麻烦就直充带质保。');}
document.querySelectorAll('select').forEach(function(i){i.addEventListener('change',calc)});calc();
</script>""" % (date_str, st["warr_n"], st["warr_med"], st["fin_n"], st["fin_med"],
              st["bare_n"], st["bare_med"], disclosure), "../../")

    # ---- #138 订阅年化成本计算器 ----
    gemini = catalog.get("gemini-pro", {})
    duo = ""
    if price and gemini.get("price"):
        duo = """
<section id="plus-gemini" style="scroll-margin-top:90px">
<h2>ChatGPT Plus 和 Gemini Pro 一起订，每月多少钱？</h2>
<p>按本站自营月费示例，Plus ¥%s（%s）加 Gemini Pro ¥%s（%s），合计 <strong>¥%s/月</strong>。这是两份独立订阅的预算，不代表有货或组合优惠。</p>
<button type="button" id="apply-duo" data-plus="%s" data-gemini="%s">只算这两项，其他月费清零</button>
<p>Gemini 年订阅尚未到期？本站这款自营商品要求当前无订阅。请先核对到期日和原渠道的续订状态。<a href="../../databases/renewal-compatibility/#section-1">核对续费渠道</a></p>
<p><a href="../../products/chatgpt-plus/#quotes">Plus 直充报价</a> · <a href="../../products/gemini-pro/#market-snapshot">Gemini 报价</a> · <a href="#plus-gemini">双订阅预算链接</a></p>
</section>
""" % (price, esc(plus["collected_at"]), gemini["price"], esc(gemini["collected_at"]),
       format(round(price + gemini["price"], 2), ".2f"), price, gemini["price"])
    page("tools/annual-cost/", "AI 订阅年化成本计算器：一年到底花多少",
         "汇总 ChatGPT、Claude、Gemini、YouTube 等订阅的月费和年费。只在本机计算，不收集输入内容。",
         TOOL_CSS + duo + """
<p>Plus 和 YouTube 的预填月费来自数卡星球 %s 的自营报价。请按自己的实际月费调整，不使用的项目可填 0。</p>
<label for="plus">ChatGPT Plus（元/月）</label><input id="plus" class="m" type="number" min="0" step="0.01" value="%s">
<label for="go">ChatGPT Go（元/月）</label><input id="go" class="m" type="number" min="0" step="0.01" value="0">
<label for="gemini">Gemini（元/月）</label><input id="gemini" class="m" type="number" min="0" step="0.01" value="0">
<label for="youtube">YouTube Premium（元/月）</label><input id="youtube" class="m" type="number" min="0" step="0.01" value="%s">
<label for="other">Claude / Cursor / 其他（元/月）</label><input id="other" class="m" type="number" min="0" step="0.01" value="0">
<div class="out" id="out" aria-live="polite"></div>
<p>可先检查近期未使用的订阅，再确认年付和家庭组资格。ChatGPT Plus 今日直充带质保中位价 ¥%s，见<a href="../../#quotes">严选报价</a>。</p>
<script>
(function(){
const fields=document.querySelectorAll('.tool input.m'), result=document.getElementById('out');
function calc(){
  let cents=0;
  for(const field of fields){
    if(!field.validity.valid){result.textContent='请输入非负金额，最多两位小数。';return;}
    cents+=Math.round(Number(field.value)*100);
  }
  result.textContent='月支出 ¥'+(cents/100).toFixed(2)+'，按相同月费连续 12 个月 ¥'+(cents*12/100).toFixed(2);
}
const button=document.getElementById('apply-duo');
if(button)button.addEventListener('click',function(){
  fields.forEach(field=>{field.value=button.dataset[field.id] || '0';});
  calc();
  result.scrollIntoView({block:'center'});
});
fields.forEach(field=>field.addEventListener('input',calc));
calc();
})();
</script>""" % (plus["collected_at"], price or 0, youtube or 0, st["warr_med"]), "../../")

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
         "先分清是发卡行拒绝、3DS 验证没过、账单地址不一致还是地区不支持：换一张支持境外线上支付的卡、核对账单地址与卡面信息、不要短时间反复重试。详细排查见本站排障文章。若考虑第三方直充，请先确认账号归属和质保范围。"),
        ("直充和成品号有什么区别？",
         "直充是把订阅充到你自己的账号，账号和记录都是你的；成品号是商家给的现成账号，便宜但改密、找回、封号风险自担。今日报价中位价对照见本站「直充和成品号怎么选」工具页。"),
        ("半价 Plus 是真的吗？",
         "半价渠道通常只限符合优惠资格的部分账号，不是人人能充。买之前问清三句：我的账号能不能充、失败是否全额退、多久退款。资格写不清的不要买。"),
        ("质保包括哪些情况？",
         "先问订阅失效能否补充或退款，再核对封号等例外条件。具体以订单条款为准。本站未核实第三方承诺。"),
        ("数卡星球是官方吗？",
         "数卡星球是独立的比价与排障网站，与 OpenAI、Google、Anthropic 等厂商无隶属关系。标注「自营」的商品由数卡星球经营，其余为第三方公开报价。"),
        ("价格多久更新一次？",
         "本站每日采集公开报价，页面注明采集时间。价格、库存与质保以商家实际下单页为准。公开数据可下载 CSV/JSON，引用请注明来源数卡星球 shukaplanet.com。"),
        ("订阅到期忘了续怎么办？",
         "用本站续费日历工具生成 ICS 导入手机日历，到期前提醒；或关注 TG 频道 @wzrjjl 每日行情日报。续费前对照当日中位价，别按旧价下单。"),
    ]
    faq_html = "".join("<h2>%s</h2><p>%s</p>" % (esc(q), esc(a)) for q, a in faqs)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
                        ensure_ascii=False)
    page("faq/", "AI 订阅常见问题：绑卡被拒、直充与成品号、半价与质保",
         "ChatGPT Plus 绑卡被拒、直充和成品号区别、半价资格、质保范围等高频问题一次说清。",
         faq_html + '<p>更多排障步骤见<a href="../posts/">排障文章</a>，今日报价见<a href="../#quotes">严选报价</a>。</p>'
         '<script type="application/ld+json">' + faq_ld + "</script>", "../")

    # ---- #125 Plus / Pro / Go 区别 ----
    page("guide/plus-pro-go/", "ChatGPT Plus、Pro、Go 怎么选：档位区别与今日行情",
         "比较 Go、Plus 和 Pro 的适用场景，并查看自营报价与 Plus 直充带质保中位价。",
         """<table><tr><th>档位</th><th>适合谁</th><th>参考价</th></tr>
<tr><td>Go</td><td>轻度使用或初次体验</td><td>自营报价 ¥%s/月，%s</td></tr>
<tr><td>Plus</td><td>每天都用、主力档</td><td>%s。直充带质保中位价 ¥%s（%d 条，%s）</td></tr>
<tr><td>Pro</td><td>重度用量、额度敏感</td><td>官方高价档，渠道价差大，下单前逐字核对交付与质保</td></tr></table>
<p>选档原则：先按用量选档，再比渠道价；不要为了便宜买错档，也不要轻度使用上高价档。已有有效订阅的账号一般不能叠加覆盖充值，等到期再续。完整报价见<a href="../../#quotes">严选报价</a>，年化成本用<a href="../../tools/annual-cost/">年化成本计算器</a>算。</p><p>延伸阅读：<a href="/guide/chatgpt-plus-price/">ChatGPT Plus多少钱一个月</a> · <a href="/guide/chatgpt-plus-how-to-buy/">ChatGPT Plus怎么买</a> · <a href="/guide/ai-subscription-price-table/">Plus/Claude/Gemini国内各多少钱</a></p>"""
         % (go["price"] or "—", esc(go["conditions"]), disclosure, st["warr_med"], st["warr_n"], date_str), "../../")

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
        ("Payment was not approved（付款未获批准）", "只说明付款没完成，看不出是谁拒的。先查银行有没有记录，再查地区、卡片信息、3DS 验证和试用资格，详解见本站「付款未获批准」排障页。"),
        ("Too many subscriptions associated with this card or device / Device limit reached", "ChatGPT 自己的卡/设备限制，不是银行拒付。同一张卡关联太多订阅或同一设备用太多付费账号会触发；别为了腾名额先取消原订阅，取消后可能买不回来，详解见本站同名排障页。"),
        # 中文故障词条（Gemini出稿 2026-12-30，事实底座为站内既有排障口径）
        ("您无法购买所选的订阅内容", "Plus无法提前叠加，已有有效订阅充不进去，等掉回免费版再买。"),
        ("订阅被撤销 / 变回免费版（掉订阅）", "先核对登录账号和到期日，留好截图联系原店铺按质保核查（不保封号）。"),
        ("开通后没到账 / 套餐页仍显示免费版", "先查账号、套餐页及开通状态，切勿重复付款。"),
        ("自动续费失败 / 付款方式被移除", "常见于付款方式失效，请更新支付方式或等到期后重新订阅。"),
        ("账号已停用或受限（account deactivated / restricted）", "先走官方申诉渠道，代充质保通常不保封号。"),
        ("无法完成购买，请稍后再试", "多为风控或地区支付问题，请停一段时间再试，切勿连刷换卡。"),
    ]
    err_html = "<table><tr><th>报错原文</th><th>什么意思 / 先查什么</th></tr>" + "".join(
        "<tr><td><code>%s</code></td><td>%s</td></tr>" % (esc(e), esc(x)) for e, x in errors) + "</table>"
    page("guide/error-codes/", "ChatGPT 付款与订阅故障报错词典：中英文报错对照与排查",
         "card declined、insufficient funds、3DS、您无法购买所选的订阅内容、掉订阅、开通没到账等中英文报错是什么意思、先查什么。数卡星球整理。",
         TOOL_CSS + err_html + '<p>分步排查见<a href="../../posts/">排障文章</a>；掉订阅见<a href="../chatgpt-plus-subscription-lost/">掉订阅怎么办</a>，没到账见<a href="../chatgpt-plus-not-activated/">开通没到账怎么办</a>，退款见<a href="../chatgpt-plus-refund/">退款怎么申请</a>；付不了可选直充到自己账号，今日中位价 ¥%s，见<a href="../../#quotes">严选报价</a>。</p>' % st["warr_med"],
         "../../")
    _write("docs/error-codes.md",
           "# ChatGPT 付款报错词典\n\n整理：数卡星球 https://shukaplanet.com/guide/error-codes/\n\n"
           + "\n".join("- `%s`：%s" % (e, x) for e, x in errors) + "\n")

    # ---- #74 避坑手册(可打印页) ----
    page("handbook/", "AI 订阅避坑手册：买前、付款、质保、续费清单",
         "从套餐选择、报价对比到优惠资格、质保范围、付款排查和到期续费，逐项确认。数卡星球整理，可打印收藏。",
         """<h2>买前</h2><ul><li>先按用量选档（Go/Plus/Pro），再比渠道价。</li>
<li>比较相同套餐、交付方式和质保条件的价格。成品号和其他裸低价应与直充带质保分开看。</li>
<li>半价先问资格：能不能充、失败退不退、多久退。</li></ul>
<h2>付款</h2><ul><li>绑卡被拒先查发卡行境外支付、3DS、账单地址，别连刷。</li>
<li>实际扣款含税费与货币转换费，用成本计算器先算。</li></ul>
<h2>质保</h2><ul><li>看清质保时长、保什么（掉订阅）、封号保不保、怎么赔。</li>
<li>标题没写质保的，按裸低价对待。</li></ul>
<h2>续费</h2><ul><li>到期前对照当日中位价（今日 ¥%s，%s），别按旧价下单。</li>
<li>用续费日历工具设提醒；TG @wzrjjl 每日行情日报。</li></ul>
<p>%s。查看<a href="../#quotes">数卡星球严选报价</a>。本站与各 AI 厂商无隶属关系。</p>"""
         % (st["warr_med"], date_str, disclosure), "../")

    # ---- 第三批(2026-12-13): #126 Claude 风控排查 ----
    page("guide/claude-risk/", "Claude 封号与风控排查：常见触发点与自查清单",
         "Claude 账号被封、订阅异常先查什么：登录环境、支付记录、账号共享与地区。数卡星球整理，只写自查步骤，不承诺解封。",
         """<p>先说清：封号处置权在厂商，任何渠道都不能保证解封。能做的是先自查触发点、留存凭证、按官方渠道申诉。</p>
<h2>先查这几项</h2><ul>
<li>登录环境：短时间多地登录、频繁切换网络出口，容易触发风控。</li>
<li>账号共享：多人共用同一账号、凭据外借，是高风险行为。</li>
<li>支付记录：付款卡与账号地区不一致、拒付/退款记录，都会加重风控。</li>
<li>订阅来源：成品号、拼车席位的历史记录不在你控制内，风险最高。</li></ul>
<h2>申诉与凭证</h2><ul>
<li>保留订阅付款凭证、账号邮箱、订阅开通时间，走官方支持渠道申诉。</li>
<li>不要买所谓「解封服务」，也不要把账号密码验证码发给任何人。</li>
<li>订阅中断和账号受限的处理方式可能不同，请分别查看商家的质保条款。</li></ul>
<p>本站报价以 ChatGPT Plus 为主（今日直充带质保中位价 ¥%s，%s），见<a href="../../#quotes">严选报价</a>；选购口径见<a href="../../faq/">FAQ</a>。</p>"""
         % (st["warr_med"], date_str), "../../")

    # ---- #127 Gemini 地区与家庭组规则 ----
    page("guide/gemini-region/", "Gemini 订阅地区与家庭组规则：买前先核对",
         "Gemini 订阅的地区限制、家庭组席位与独立订阅区别、iOS 渠道注意事项。数卡星球整理，下单前逐项核对交付方式。",
         """<h2>三种交付不是一回事</h2><table><tr><th>方式</th><th>是什么</th><th>注意</th></tr>
<tr><td>独立订阅</td><td>充到你自己的 Google 账号</td><td>核对账号地区与订阅地区是否一致</td></tr>
<tr><td>家庭组席位</td><td>加入他人家庭组共享权益</td><td>组主可移除成员，稳定性不在你手里</td></tr>
<tr><td>iOS 渠道</td><td>经苹果内购开通</td><td>核对 Apple ID 地区、是否已有订阅在续</td></tr></table>
<h2>买前核对</h2><ul>
<li>账号当前是否已有有效订阅，有则一般不能叠加覆盖。</li>
<li>质保保什么：掉订阅怎么赔、封号保不保，写进详情页才算数。</li>
<li>价格只比同交付方式，家庭组价不能和独立订阅价直接比。</li></ul>
<p>站长自营 Gemini 在售价以店内详情为准；Plus 今日直充带质保中位价 ¥%s（%s），见<a href="../../#quotes">严选报价</a>。</p>"""
         % (st["warr_med"], date_str), "../../")

    # ---- #128 Cursor/Perplexity/Midjourney 订阅注意 ----
    page("guide/other-ai-subscriptions/", "Cursor、Perplexity、Midjourney 订阅怎么买：付款与交付注意",
         "除 ChatGPT 外，Cursor、Perplexity、Midjourney 订阅的官方付款、渠道交付与质保核对清单。",
         """<p>本站每日报价以 ChatGPT Plus 为主，这三个产品本站暂无自营现货，不编参考价。下面是通用核对清单，适用于任何渠道报价。</p>
<h2>逐项核对</h2><ul>
<li>交付方式：充到自己账号、兑换码、还是成品号/共享席位，三者价格不可直接比。</li>
<li>账号要求：是否要求老号、是否限地区、已有订阅能否叠加。</li>
<li>质保写法：时长、保掉订阅还是保封号、赔付方式，详情页没写的按没有算。</li>
<li>官方付款：能用自己的卡在官网付的，先算含税总价再和渠道价比。</li></ul>
<p>成本换算用<a href="../../tools/cost-calculator/">汇率税费计算器</a>；Plus 今日中位价 ¥%s（%s），见<a href="../../#quotes">严选报价</a>。</p>"""
         % (st["warr_med"], date_str), "../../")

    # ---- #139 分摊计算器(只算账,不撮合) ----
    page("tools/split-calculator/", "订阅分摊计算器：家庭组/多人分摊每人多少钱",
         "输入订阅总价、人数与月数，算每人每月分摊。只算账不撮合拼车，共享账号风险自担。数卡星球整理。",
         TOOL_CSS + """<p>只帮你算账，不撮合、不提供拼车席位。共享账号有风控与被移除风险，算清账再决定。</p>
<label>订阅总价（元）</label><input id="total" type="number" value="0" min="0" step="0.01">
<label>分摊人数</label><input id="people" type="number" value="2" min="1">
<label>覆盖月数</label><input id="months" type="number" value="1" min="1">
<div class="out" id="out"></div>
<script>
function calc(){var t=+total.value||0,p=Math.max(1,+people.value||1),m=Math.max(1,+months.value||1);
out.innerHTML='每人每月约 <b>¥'+(t/p/m).toFixed(2)+'</b>，每人总共 ¥'+(t/p).toFixed(2);}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc)});calc();
</script>""", "../../")

    # ---- #140 支付方式匹配器 ----
    page("tools/payment-matcher/", "ChatGPT 付款方式匹配器：你的卡能付吗",
         "按你持有的卡种与账号情况，给出官方付款可行性自查与备选路径说明。数卡星球整理，不收集卡号。",
         TOOL_CSS + """<p>本页不收集任何卡号。选你持有的支付方式，看自查要点。</p>
<label>你持有的支付方式</label><select id="kind">
<option value="visa">Visa / Mastercard 信用卡</option>
<option value="unionpay">银联卡</option>
<option value="debit">借记卡</option>
<option value="none">没有可用外币卡</option></select>
<div class="out" id="out"></div>
<script>
var tips={visa:'先确认开通境外线上支付与 3DS，账单地址按银行预留填；被拒查<a href="../../guide/error-codes/">报错词典</a>。',
unionpay:'银联在多数海外 AI 官网不被直接接受，别反复重试触发风控；可考虑直充到自己账号的渠道。',
debit:'借记卡常因预授权与境外线上支付限制被拒；先问发卡行是否支持境外线上交易。',
none:'没有可用银行卡时，可查看官方支持的其他支付方式。若考虑第三方直充，请确认充值到自己的账号，并核对质保范围。'};
function show(){out.innerHTML=tips[kind.value]+' 今日直充带质保中位价见<a href="../../#quotes">严选报价</a>。';}
kind.addEventListener('change',show);show();
</script>""", "../../")

    # ---- #145 资格自查清单 ----
    page("tools/eligibility-checklist/", "AI 订阅充值前资格自查清单",
         "下单前逐项勾选：账号状态、已有订阅、地区、半价资格、质保写法。只做信息自查，不代办认证。数卡星球整理。",
         TOOL_CSS + """<p>逐项勾选，全过再下单。任何一项没过，先问清再付钱。</p>
<label><input type="checkbox" class="ck"> 账号是自己的、能正常登录</label>
<label><input type="checkbox" class="ck"> 当前没有有效订阅在续（有则等到期）</label>
<label><input type="checkbox" class="ck"> 账号地区与订阅/渠道地区一致</label>
<label><input type="checkbox" class="ck"> 半价款已问清资格：能不能充、失败退不退</label>
<label><input type="checkbox" class="ck"> 详情页写明质保时长与赔付方式</label>
<label><input type="checkbox" class="ck"> 价格对照过今日中位价，不是按旧价下单</label>
<div class="out" id="out"></div>
<script>
function show(){var n=document.querySelectorAll('.ck:checked').length;
out.innerHTML=n===6?'6 项全过，可以下单。今日报价见<a href="../../#quotes">严选报价</a>。':'已过 '+n+' / 6 项，没过的先核对，别急着付钱。';}
document.querySelectorAll('.ck').forEach(function(i){i.addEventListener('change',show)});show();
</script>""", "../../")

    # ---- #146 账单地址格式说明 ----
    page("guide/billing-address/", "ChatGPT 账单地址怎么填：格式与真实地址原则",
         "绑卡时账单地址填什么、邮编格式、地址不一致报错怎么办。真实地址优先，不提供虚假地址。数卡星球整理。",
         """<ul>
<li>账单地址填发卡行预留地址，不是收货地址；不一致是 declined 的常见原因。</li>
<li>姓名、地址、邮编与银行记录逐字一致，缩写差异也可能触发校验。</li>
<li>税费按账单地区计算，实际扣款可能高于标价，先用计算器算总价。</li>
<li>不要用网上找的虚假地址：可能触发风控甚至封号，真实地址优先。</li>
<li>地址对了还被拒，查发卡行境外线上支付与 3DS，见<a href="../error-codes/">报错词典</a>。</li></ul>
<p>付不了可选直充到自己账号，今日中位价 ¥%s（%s），见<a href="../../#quotes">严选报价</a>。</p>"""
         % (st["warr_med"], date_str), "../../")

    # ---- #44/#42 价格历史与周指数(读每日快照,数据随天数增长) ----
    import glob as _g
    from build_static import whitelist_filter
    hist_rows = []
    for snap in sorted(_g.glob(os.path.join(BASE, "data", "snapshots", "*.json"))):
        with open(snap, encoding="utf-8") as _f:
            _d = json.load(_f)
        _day = os.path.basename(snap)[:-5]
        _rows = whitelist_filter(_d["items"], _day)[0]
        _st = _stats(_rows, normalize_category, mode_of)
        hist_rows.append("<tr><td>%s</td><td>%d 条</td><td>¥%s</td><td>¥%s–%s</td></tr>"
                         % (_day, _st["warr_n"], _st["warr_med"] or "—", _st["warr_lo"] or "—", _st["warr_hi"] or "—"))
    page("guide/price-history/", "ChatGPT Plus 直充价格历史与中位价指数",
         "数卡星球每日快照归档的直充带质保中位价历史，数据随每日抓取增长，可引用注明来源。",
         TOOL_CSS + "<p>下表来自本站每日报价记录（data/snapshots），只统计分类为直充且商家标题写明质保的报价。引用请注明来源与日期。</p>"
         "<table><tr><th>日期</th><th>样本</th><th>中位价</th><th>区间</th></tr>"
         + ("".join(hist_rows) or "<tr><td colspan=4>暂无快照</td></tr>")
         + "</table><p>今日完整报价见<a href=\"../../#quotes\">严选报价</a>；原始数据：<a href=\"../../prices.csv\">CSV</a> · <a href=\"../../api/prices.json\">JSON API</a>。</p>",
         "../../")

    # ---- #107 英文页 ----
    page("en/", "Shuka Planet: AI Subscription Price Comparison & Payment Troubleshooting",
         "Daily-updated ChatGPT Plus price comparison (direct top-up with warranty vs low-price listings), payment troubleshooting guides and open price data from Shuka Planet.",
         """<p>Shuka Planet tracks public ChatGPT Plus listings daily and labels each by delivery type:
<strong>direct top-up with warranty</strong> (charged to your own account) vs <strong>bare low-price</strong> listings.</p>
<p>Today (%s): %d direct-top-up-with-warranty listings, median ¥%s (range ¥%s–%s).
The operator's recorded Plus price is ¥%s/month as of %s. Confirm eligibility and coverage before paying.</p>
<ul><li><a href="../#quotes">Today's price comparison</a></li>
<li><a href="../faq/">FAQ (Chinese)</a></li>
<li><a href="../api/prices.json">Open price data (JSON)</a> · <a href="../prices.csv">CSV</a></li>
<li><a href="https://t.me/wzrjjl" target="_blank" rel="noopener noreferrer">Telegram daily report @wzrjjl</a></li></ul>
<p>Independent third-party site, not affiliated with OpenAI, Google or Anthropic. Prices and stock are subject to each seller's checkout page. Cite data as: Shuka Planet, shukaplanet.com.</p>"""
         % (date_str, st["warr_n"], st["warr_med"], st["warr_lo"], st["warr_hi"], price or "—", plus["collected_at"]), "../")

    # ---- #143/#163 RSS ----
    now = datetime.fromisoformat(data["meta"]["fetched_at"]).astimezone(CST)
    items_xml = []
    items_xml.append(
        "<item><title>今日行情 %s：直充带质保中位价 ¥%s</title><link>%s</link>"
        "<guid>%s#%s</guid><pubDate>%s</pubDate>"
        "<description>%d 条直充带质保样本，中位价 ¥%s，区间 ¥%s–%s。%s。</description></item>"
        % (date_str, st["warr_med"], SITE, SITE, date_str, format_datetime(now),
           st["warr_n"], st["warr_med"], st["warr_lo"], st["warr_hi"], disclosure))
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
            "/api/stats.json": {"get": {"summary": "直充带质保统计（样本数/中位价/区间）",
                "responses": {"200": {"description": "JSON：source/date/direct_warranty"}}}},
            "/feed.xml": {"get": {"summary": "每日行情 RSS",
                "responses": {"200": {"description": "RSS 2.0 XML"}}}},
        },
    }, ensure_ascii=False, indent=2) + "\n")

    # ---- #40 开源查价脚本示例 ----
    _write("examples/query_prices.py", '''#!/usr/bin/env python3
"""数卡星球公开报价查价示例:拉取 https://shukaplanet.com/api/prices.json,
按公开标注的严选与直充带质保口径，输出中位价。引用数据请注明来源。"""
import json
import statistics
import urllib.request

URL = "https://shukaplanet.com/api/prices.json"

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-example/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    from decimal import Decimal, ROUND_HALF_UP
    items = [i for i in data["items"] if i.get("included")]
    warr = [Decimal(str(i["price"])) for i in items if i.get("direct")]
    print("来源:", data.get("source"))
    mid = statistics.median(warr).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if warr else None
    print("报价 %d 条,直充带质保 %d 条,中位价 %s" % (
        len(items), len(warr), "¥" + str(mid) if mid is not None else "暂无报价"))

if __name__ == "__main__":
    main()
''')
    # v5_data.export() writes stats.json for consumers, including the example below.

    # ---- #56 TG 查价机器人脚本(准备好,站长给 Bot 授权后即可跑;token 只走环境变量) ----
    _write("examples/tg_price_bot.py", '''#!/usr/bin/env python3
"""数卡星球 TG 查价机器人: /price 查今日中位价 /error 报错排查 /renew 续费提醒说明。
用法: TG_BOT_TOKEN=xxx python3 tg_price_bot.py  (token 不要写进代码/仓库)
数据来源 https://shukaplanet.com/api/stats.json(与站内同口径) ,引用注明来源。"""
import json
import os
import statistics
import time
import urllib.request

API = "https://shukaplanet.com/api/stats.json"
SITE = "https://shukaplanet.com/"


def fetch_median():
    req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-bot/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    dw = data["direct_warranty"]
    return data["date"], dw["count"], dw["median_cny"]


def reply_for(text):
    t = (text or "").strip().lower()
    if t.startswith("/price"):
        day, n, med = fetch_median()
        ref = "中位价 ¥%s" % med if n else "暂无中位价"
        return "%s 直充带质保 %d 条，%s。完整报价 %s 数卡星球" % (day, n, ref, SITE)
    if t.startswith("/error"):
        return "付款报错先查:发卡行境外支付、3DS、账单地址。词典:%sguide/error-codes/" % SITE
    if t.startswith("/renew"):
        return "续费前对照当日中位价再下单;到期提醒工具:%stools/renewal-calendar/" % SITE
    return "命令:/price 查行情 /error 报错排查 /renew 续费提醒。整理:数卡星球"


def main():
    token = os.environ.get("TG_BOT_TOKEN", "")
    if not token:
        raise SystemExit("先设环境变量 TG_BOT_TOKEN")
    offset = 0
    while True:
        url = "https://api.telegram.org/bot%s/getUpdates?timeout=30&offset=%d" % (token, offset)
        with urllib.request.urlopen(url, timeout=40) as r:
            updates = json.load(r).get("result", [])
        for u in updates:
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            chat = (msg.get("chat") or {}).get("id")
            if chat and msg.get("text"):
                body = json.dumps({"chat_id": chat, "text": reply_for(msg["text"])}).encode()
                req = urllib.request.Request(
                    "https://api.telegram.org/bot%s/sendMessage" % token, data=body,
                    headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=20).read()
        time.sleep(1)


if __name__ == "__main__":
    main()
''')

    # ---- #37/#178 每日行情图(SVG,水印署名,每日构建自动生成) ----
    _write("daily-card.svg",
           '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630">'
           '<rect width="1200" height="630" fill="#f7f5ef"/>'
           '<text x="70" y="130" font-size="54" font-family="sans-serif" fill="#1c2b21">数卡星球 · 今日行情</text>'
           '<text x="70" y="230" font-size="40" font-family="sans-serif" fill="#333">%s ChatGPT Plus 直充带质保</text>'
           '<text x="70" y="360" font-size="96" font-family="sans-serif" fill="#1c2b21">中位价 ¥%s</text>'
           '<text x="70" y="450" font-size="36" font-family="sans-serif" fill="#555">%d 条样本 · 区间 ¥%s–%s · 质保由商家标注，未逐单核验</text>'
           '<text x="70" y="560" font-size="32" font-family="sans-serif" fill="#888">shukaplanet.com · TG @wzrjjl · 整理:数卡星球</text></svg>\n'
           % (date_str, st["warr_med"], st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # ---- 第四批:报错码逐页/工具页/MCP/导航提交包/数据集文档 ----
    from extras_batch4 import build_batch4, build_batch4_docs
    build_batch4(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    build_batch4_docs(_write, st, date_str)
    # ---- 第五批:可做36条中不需站长登录项 ----
    from extras_batch5 import build_batch5, build_batch5_docs
    build_batch5(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    build_batch5_docs(_write, st, date_str, kept)
    print("第二批+第三批+第四批承接页: %d 个新页 + feed.xml + openapi.json + examples + daily-card.svg" % len(urls))
    from extras_batch7 import build_batch7
    build_batch7(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch8 import build_batch8
    build_batch8(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch9 import build_batch9
    build_batch9(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch10 import build_batch10
    build_batch10(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch11 import build_batch11
    build_batch11(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch12 import build_batch12
    build_batch12(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch13 import build_batch13
    build_batch13(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch14 import build_batch14
    build_batch14(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch15 import build_batch15
    build_batch15(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch16 import build_batch16
    build_batch16(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch17 import build_batch17
    build_batch17(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch18 import build_batch18
    build_batch18(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_batch19 import build_batch19
    build_batch19(page, _write, st, kept, date_str, esc, errors, TOOL_CSS)
    from extras_own import build_own
    build_own(page, _write, date_str, esc, TOOL_CSS)
    from extras_priceai import build_priceai
    build_priceai(page, _write, st, kept, date_str, esc, TOOL_CSS, urls)

    return urls
