#!/usr/bin/env python3
"""推广矩阵第十一批(2026-12-13):不需登录15项,扩浏览量。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实,质保30天,价格以下单页为准)。"""
import json

def build_batch11(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本，区间¥%s–%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天，价格以下单页为准。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # 1 工具:续费总成本预测
    page("tools/renewal-cost-forecast/", "AI订阅续费总成本预测：未来12个月花多少",
         "填当前月费、预计涨幅和续费月数，算未来总支出。数卡星球整理，本地计算。",
         tool_css + """
<label>当前月费（元，默认今日中位价）</label><input id="m" type="number" value="__MED__" step="0.01">
<label>预计每月涨幅（%，不确定填0）</label><input id="g" type="number" value="0" step="0.1">
<label>续费月数</label><input id="n" type="number" value="12" min="1" max="36">
<div class="out" id="out"></div><script>
function c(){var m=+m0(),g=(+document.getElementById('g').value||0)/100,n=Math.max(1,+document.getElementById('n').value||1),s=0;
function m0(){return +document.getElementById('m').value||0}
for(var i=0;i<n;i++){s+=m*Math.pow(1+g,i)}
out.innerHTML='未来'+n+'个月约 <b>¥'+s.toFixed(2)+'</b>，月均约 <b>¥'+(s/n).toFixed(2)+'</b>。续费前对照当日中位价，别按旧截图续。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""".replace("__MED__", str(med)) + foot, "../../")
    # 2 工具:报价位置估算(只按区间粗估并明示)
    page("tools/price-position/", "AI订阅报价位置估算：你的报价在区间哪头",
         "输入报价，对照今日直充带质保区间与中位价看位置。粗估工具，数卡星球整理。",
         tool_css + """
<label>商家报价（元）</label><input id="p" type="number" value="122" step="0.01">
<div class="out" id="out"></div><script>
var LO=__LO__,MED=__MED__,HI=__HI__;
function c(){var p=+document.getElementById('p').value||0,t;
if(p<LO)t='低于今日直充带质保区间下限，先核是不是成品号/只保首登，别只看低价。';
else if(p<=MED)t='在区间下半段且不高于中位，重点核质保30天与直充到自己账号。';
else if(p<=HI)t='在区间上半段，问清贵在哪：质保/渠道/交付，答不清就换中位附近的。';
else t='高于今日区间上限，先对照官方价与中位价，别为信息差多付。';
out.innerHTML='今日区间 ¥'+LO+'–'+HI+'，中位 ¥'+MED+'。'+t+'<br>说明：按区间位置粗估，不是真实分位数，样本每日更新。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>"""
         .replace("__LO__", str(st["warr_lo"])).replace("__MED__", str(med)).replace("__HI__", str(st["warr_hi"])) + foot, "../../")
    # 3 工具:店铺可信度自查(清单不打分造假)
    page("tools/shop-checklist/", "AI订阅店铺下单前自查清单",
         "质保、交付、退款、联系方式逐项核对再付。数卡星球整理，不给第三方店铺打分。",
         tool_css + """
<label><input type="checkbox"> 标题写明直充到自己账号（不是成品号/拼车）</label>
<label><input type="checkbox"> 质保时长写明（保满30天与只保首登分清）</label>
<label><input type="checkbox"> 充不上退款规则与时限写明</label>
<label><input type="checkbox"> 不用提供验证码/密码（要的一律不买）</label>
<label><input type="checkbox"> 报价与今日中位价差距能解释清</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=5?'五项齐全再下单，聊天与订单截图留好。':'还差 '+(5-n)+' 项，先问客服答清再付。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>
<p>本站不给第三方店铺评分背书，只提供自查方法；站长自营披露见页脚。</p>""" + foot, "../../")
    # 4-7 品类长尾(未上架不标价,Go为自营)
    for slug, name, note in [
        ("chatgpt-go-check", "ChatGPT Go下单前自查", "看清Go与Plus功能/限额区别，先用免费版确认够用；站长自营Go ¥37、质保30天，价格以下单页为准。"),
        ("claude-pro-check", "Claude Pro下单前自查", "看清档位、地区与账号风控边界，封号通常不在售后范围；本站未上架前不标价、不预售。"),
        ("midjourney-check", "Midjourney下单前自查", "看清Basic/Standard档位、并发与商用规则、续费方式；本站未上架前不标价、不预售。"),
        ("ai-bundle-check", "Spotify/Canva等AI工具订阅下单前自查", "逐个看清地区、家庭组/年付规则与质保写法，别买打包来路不明的账号；本站未上架前不标价、不预售。"),
    ]:
        page("guide/%s/" % slug, name, "%s：档位、地区、质保、退款逐项核对。数卡星球整理。" % name,
             tool_css + """
<p>%s</p>
<label><input type="checkbox"> 档位和时长写明（月卡/年卡）</label>
<label><input type="checkbox"> 地区与账号地区一致</label>
<label><input type="checkbox"> 直充到自己账号，质保时长写明</label>
<label><input type="checkbox"> 失败退款与掉订阅处理写明</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=4?'四项齐全再比同档报价下单。':'还差 '+(4-n)+' 项，先核清再付。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>""" % note + foot, "../../")
    # 8 英文长尾 Go
    page("en/chatgpt-go-price/", "ChatGPT Go price check: what to verify",
         "Check Go vs Plus limits, region and warranty before buying. By Shuka Planet.",
         tool_css + """
<p>Before paying: confirm Go limits fit your use, account region matches, delivery is direct top-up to your own account, and 30-day warranty is stated in writing.</p>
<p>Operator's own Go listing: ¥37 on 2026-12-13 (disclosed, 30-day warranty); confirm current price on the order page. Prefer official payment. Never send verification codes to any seller.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""", "../../")
    # 9 英文长尾 Claude
    page("en/claude-pro-check/", "Claude Pro subscription checklist",
         "Region, plan, warranty and account-risk checks before buying Claude Pro. By Shuka Planet.",
         tool_css + """
<table><tr><th>Check</th><th>Pass</th></tr>
<tr><td>Plan</td><td>Pro vs Max and billing period stated</td></tr>
<tr><td>Region</td><td>Matches your account region</td></tr>
<tr><td>Delivery</td><td>Direct top-up to your own account</td></tr>
<tr><td>Warranty</td><td>Length and drop/refund rules in writing</td></tr>
<tr><td>Codes</td><td>Never share verification codes or passwords</td></tr></table>
<p>Disclosure: operator currently sells Plus/Go/Gemini/YouTube direct top-up; Claude is not listed here, no price is quoted for it.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""", "../../")
    # 10 数据:价格带JSON
    write("api/bands.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com daily tracker",
        "direct_warranty": {"n": st["warr_n"], "median_cny": med,
                            "lo_cny": st["warr_lo"], "hi_cny": st["warr_hi"]},
        "bare": {"n": st["bare_n"], "median_cny": st["bare_med"]},
        "finished_account": {"n": st["fin_n"], "median_cny": st["fin_med"]},
        "note": "Compare like with like: delivery type and warranty length first. Confirm price/stock on order page.",
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:第十一批落地页清单CSV
    rows = [
        ("tools/renewal-cost-forecast/", "续费总成本预测"),
        ("tools/price-position/", "报价位置估算"),
        ("tools/shop-checklist/", "店铺下单前自查"),
        ("guide/chatgpt-go-check/", "ChatGPT Go自查"),
        ("guide/claude-pro-check/", "Claude Pro自查"),
        ("guide/midjourney-check/", "Midjourney自查"),
        ("guide/ai-bundle-check/", "Spotify/Canva等自查"),
        ("en/chatgpt-go-price/", "ChatGPT Go price check"),
        ("en/claude-pro-check/", "Claude Pro checklist"),
    ]
    write("data/batch11_landing.csv",
          "date,path,topic\n" + "".join("%s,%s,%s\n" % (date_str, p, t) for p, t in rows))
    # 12 脚本:新页本地自查(文件+sitemap)
    write("examples/check_batch11.py",
          '#!/usr/bin/env python3\n"""本地自查第十一批9页文件存在且进sitemap。用法: python3 examples/check_batch11.py"""\n'
          'import os\nBASE=os.path.join(os.path.dirname(__file__),"..")\n'
          'PAGES=["tools/renewal-cost-forecast","tools/price-position","tools/shop-checklist",'
          '"guide/chatgpt-go-check","guide/claude-pro-check","guide/midjourney-check",'
          '"guide/ai-bundle-check","en/chatgpt-go-price","en/claude-pro-check"]\n'
          'sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()\n'
          'for p in PAGES:\n    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)\n')
    # 13 脚本:行情分享文案生成(只打印,人工发)
    write("examples/share_card_text.py",
          '#!/usr/bin/env python3\n"""读api/bands.json打印可分享的一行行情文案(只打印,人工确认后发)。"""\n'
          'import json,os\np=os.path.join(os.path.dirname(__file__),"..","api","bands.json")\n'
          'd=json.load(open(p,encoding="utf-8"));w=d["direct_warranty"]\n'
          'print("%s ChatGPT Plus直充带质保中位¥%s(%d条,区间¥%s-%s) 整理:数卡星球 shukaplanet.com"\n'
          '      %(d["date"],w["median_cny"],w["n"],w["lo_cny"],w["hi_cny"]))\n')
    # 14 文档:第十一批流量计划
    write("docs/batch11-traffic-plan.md",
          "# 第十一批流量承接计划（结构，正文等Gemini）\n\n"
          "- 工具：续费预测/报价位置/店铺自查，承接比价后决策搜索\n"
          "- 品类长尾：Go/Claude/Midjourney/工具包自查，未上架不标价\n"
          "- 英文：Go价/Claude清单，承接海外华人搜索\n"
          "- 数据：api/bands.json + data/batch11_landing.csv 供AI引用\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown、能官方优先官方\n")
    # 15 文档:关键词落地地图
    write("docs/keyword-landing-batch11.md",
          "# 第十一批关键词落地地图\n\n"
          "| 搜索意图 | 落地页 |\n|---|---|\n"
          "| 订阅一年花多少/续费总成本 | tools/renewal-cost-forecast/ |\n"
          "| 这个报价贵不贵 | tools/price-position/ |\n"
          "| 这家店靠谱吗怎么看 | tools/shop-checklist/ |\n"
          "| ChatGPT Go值得买吗 | guide/chatgpt-go-check/ |\n"
          "| Claude Pro怎么买 | guide/claude-pro-check/ |\n"
          "| Midjourney怎么订 | guide/midjourney-check/ |\n"
          "| Spotify/Canva订阅 | guide/ai-bundle-check/ |\n"
          "| ChatGPT Go price | en/chatgpt-go-price/ |\n"
          "| Claude Pro subscription | en/claude-pro-check/ |\n")
