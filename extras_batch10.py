#!/usr/bin/env python3
"""推广矩阵第十批(2026-12-13):不需登录15项,扩品类长尾/工具/数据。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实,质保30天)。"""
import json

def build_batch10(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"]))
    # 1 工具:价差
    page("tools/price-spread/", "AI订阅价差计算器：比中位价贵多少",
         "输入商家报价，与今日直充带质保中位价比价差。数卡星球整理。",
         tool_css + """
<label>商家报价（元）</label><input id="p" type="number" value="122" step="0.01">
<label>今日中位价（元）</label><input id="m" type="number" value="__MED__" step="0.01">
<div class="out" id="out"></div><script>
function c(){var d=(+p.value||0)-(+m.value||0);
out.innerHTML='价差 <b>¥'+d.toFixed(2)+'</b>。'+(d>15?'明显高于中位，先问清贵在哪：质保/渠道/交付。':d<-15?'明显低于中位，先核质保写法，别只看低价。':'在中位附近，重点核质保与交付方式。');}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""".replace("__MED__", str(med)) + foot, "../../")
    # 2 工具:月预算
    page("tools/subscription-budget/", "AI订阅月预算分配器",
         "填月预算和各订阅月费，看还剩多少、该砍哪个。数卡星球整理，本地计算。",
         tool_css + """
<label>月预算（元）</label><input id="b" type="number" value="200">
<label>Plus月费</label><input class="m" type="number" value="122">
<label>其他订阅合计月费</label><input class="m" type="number" value="85">
<div class="out" id="out"></div><script>
function c(){var s=0;document.querySelectorAll('.m').forEach(function(i){s+=+i.value||0});var r=(+b.value||0)-s;
out.innerHTML='已用 <b>¥'+s.toFixed(2)+'</b>，剩余 <b>¥'+r.toFixed(2)+'</b>。'+(r<0?'超预算，先砍一个月没打开过的。':'在预算内，续费前对照当日中位价。');}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 3 工具:退款核对
    page("tools/refund-checklist/", "AI订阅退款/售后核对清单",
         "下单前把失败退款、掉订阅、封号边界逐项问清再付。数卡星球整理。",
         tool_css + """
<label><input type="checkbox"> 充不上是否全额退、多久退</label>
<label><input type="checkbox"> 质保期内掉订阅补还是退</label>
<label><input type="checkbox"> 封号在不在售后范围（通常不在）</label>
<label><input type="checkbox"> 交付要不要验证码（要验证码的不要买）</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=4?'四项问清再下单，聊天记录留好。':'还差 '+(4-n)+' 项没问清，先问客服再付。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>""" + foot, "../../")
    # 4-7 扩品类长尾(未上架不标价)
    for slug, name, note in [
        ("cursor-pro-check", "Cursor Pro下单前自查", "看清档位（Pro/Ultra）、用量规则与官方付款条件；本站未上架前不标价、不预售。"),
        ("perplexity-pro-check", "Perplexity Pro下单前自查", "看清年付/月付、学生资格原文与续费价；本站未上架前不标价、不预售。"),
        ("grok-check", "Grok/SuperGrok下单前自查", "看清档位与平台（X内购/官网）区别、地区限制；本站未上架前不标价、不预售。"),
        ("youtube-premium-check", "YouTube Premium下单前自查", "看清地区、家庭组规则与渠道；站长自营YouTube ¥85、质保30天，价格以下单页为准。"),
    ]:
        page("guide/%s/" % slug, name, "%s：档位、地区、质保逐项核对。数卡星球整理。" % name,
             tool_css + """
<p>%s</p>
<label><input type="checkbox"> 档位和时长写明（月卡/年卡）</label>
<label><input type="checkbox"> 地区与账号地区一致</label>
<label><input type="checkbox"> 直充到自己账号，质保30天写明</label>
<label><input type="checkbox"> 失败退款规则写明</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=4?'四项齐全再比价下单。':'还差 '+(4-n)+' 项，先核清。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>""" % note + foot, "../../")
    # 8 英文长尾
    page("en/gemini-price/", "Gemini / Google AI Pro price check",
         "What to verify before buying Gemini: region, family group, channel, warranty. By Shuka Planet.",
         tool_css + """
<p>Check before paying: account region matches subscription region, family-group rules, delivery channel (official/iOS), and 30-day warranty in writing.</p>
<p>Operator's own Gemini listing: ¥117 on 2026-12-13 (disclosed, 30-day warranty); confirm current price on the order page. Prefer official payment. Never send verification codes to any seller.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""", "../../")
    # 9 英文清单
    page("en/direct-topup-checklist/", "Direct top-up checklist for AI subscriptions",
         "Five checks before buying a direct top-up: own account, warranty, refund, region, codes. By Shuka Planet.",
         tool_css + """
<table><tr><th>Check</th><th>Pass</th></tr>
<tr><td>Own account</td><td>Subscription lands on your account</td></tr>
<tr><td>Warranty</td><td>30 days stated in title/detail</td></tr>
<tr><td>Refund</td><td>Failure = full refund, timeframe stated</td></tr>
<tr><td>Region</td><td>Matches your account region</td></tr>
<tr><td>Codes</td><td>Never share verification codes</td></tr></table>
<p>Daily median (direct top-up with warranty): ¥%s on %s. Disclosure: operator sells direct top-up.</p>""" % (med, date_str), "../../")
    # 10 数据:自营JSON
    write("api/own.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com operator disclosure",
        "shop": "数卡星球", "warranty_days": 30,
        "items": [{"name": "ChatGPT Plus", "price_cny": 122},
                  {"name": "ChatGPT Go", "price_cny": 37},
                  {"name": "Gemini Google AI Pro", "price_cny": 117},
                  {"name": "YouTube Premium", "price_cny": 85}],
        "note": "Confirm current price/stock on order page. Gemini cost verification pending; do not promote until verified.",
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:自营CSV
    write("data/own_prices.csv",
          "date,name,price_cny,warranty_days\n"
          + "".join("%s,%s,%d,30\n" % (date_str, n, p) for n, p in
                    [("ChatGPT Plus", 122), ("ChatGPT Go", 37),
                     ("Gemini Google AI Pro", 117), ("YouTube Premium", 85)]))
    # 12 脚本:sitemap自查
    write("examples/check_sitemap.py",
          '#!/usr/bin/env python3\n"""本地自查sitemap条数与重复URL。用法: python3 examples/check_sitemap.py"""\n'
          'import os,re,collections\np=os.path.join(os.path.dirname(__file__),"..","sitemap.xml")\n'
          'urls=re.findall(r"<loc>([^<]+)</loc>",open(p,encoding="utf-8").read())\n'
          'dup=[u for u,c in collections.Counter(urls).items() if c>1]\n'
          'print("total",len(urls),"unique",len(set(urls)),"dup",dup)\n')
    # 13 脚本:行情摘要
    write("examples/quote_summary.py",
          '#!/usr/bin/env python3\n"""读api/median.json打印一行行情摘要(供TG日报核对)。"""\n'
          'import json,os\np=os.path.join(os.path.dirname(__file__),"..","api","median.json")\n'
          'd=json.load(open(p,encoding="utf-8"));w=d["direct_warranty"]\n'
          'print(d["date"],"直充带质保",w["n"],"条 中位¥",w["median_cny"],"区间¥",w["lo"],"-",w["hi"])\n')
    # 14 文档:第十批流量计划
    write("docs/batch10-traffic-plan.md",
          "# 第十批流量承接计划（结构，正文等Gemini）\n\n"
          "- 扩品类长尾：Cursor/Perplexity/Grok/YouTube自查页，未上架不标价\n"
          "- 工具：价差/月预算/退款核对，承接比价后决策\n"
          "- 英文：Gemini价/直充清单，承接海外华人搜索\n"
          "- 数据：api/own.json + data/own_prices.csv 供AI引用\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown\n")
    # 15 文档:内链地图
    write("docs/internal-link-map.md",
          "# 内链地图\n\n"
          "首页报价 -> tools/median-price-today -> tools/price-spread -> guide/*-check\n"
          "报错页 guide/error-* -> tools/refund-checklist -> faq/\n"
          "英文 en/* -> 首页 / en/ 索引\n"
          "数据 api/median.json + api/own.json 供外部引用，注明来源数卡星球\n")
