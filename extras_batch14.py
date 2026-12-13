#!/usr/bin/env python3
"""推广矩阵第十四批(2026-12-13):不需登录15项,扩浏览量。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实,质保30天,价格以下单页为准)。"""
import json

def build_batch14(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本，区间¥%s–%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天，价格以下单页为准。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # 1 工具:预算能订几个月
    page("tools/budget-months/", "AI订阅预算计算器：这笔预算能订几个月",
         "填总预算和月价，算能订满几个月、还剩多少钱。数卡星球整理，本地计算。",
         tool_css + """
<label>总预算（元）</label><input id="b" type="number" value="500" min="0">
<label>月价（元/月）</label><input id="m" type="number" value="122" min="1">
<div class="out" id="out"></div><script>
function c(){var b=+document.getElementById('b').value||0,m=Math.max(1,+document.getElementById('m').value||1);
var n=Math.floor(b/m),left=b-n*m;
out.innerHTML='按此月价能订满约 <b>'+n+'</b> 个月，还剩约 <b>¥'+left.toFixed(0)+'</b>。价格会变，续费前对照当日报价；高客单年付先核质保与退款，别为凑预算一次买太久。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 2 工具:用几次回本
    page("tools/usage-breakeven/", "AI订阅回本计算器：每月用几次才划算",
         "填月价和单次价值，算每月至少用几次回本、每次折合多少钱。数卡星球整理。",
         tool_css + """
<label>月价（元/月）</label><input id="m" type="number" value="122" min="0">
<label>预计每月使用次数</label><input id="n" type="number" value="20" min="1">
<label>单次愿意付（元，可选）</label><input id="v" type="number" value="10" min="0">
<div class="out" id="out"></div><script>
function c(){var m=+document.getElementById('m').value||0,n=Math.max(1,+document.getElementById('n').value||1),v=+document.getElementById('v').value||0;
out.innerHTML='每月用 '+n+' 次，每次折合约 <b>¥'+(m/n).toFixed(2)+'</b>。'+(v>0?'按单次 ¥'+v+' 算，每月至少用约 <b>'+Math.ceil(m/v)+'</b> 次才回本。':'')+'用得少先看免费档或低价档，别为偶尔用一次订高档。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 3 工具:价格涨跌幅
    page("tools/price-change/", "AI订阅涨跌幅计算器：涨了多少、降了多少",
         "填旧价和新价，算涨跌金额与百分比。数卡星球整理，本地计算。",
         tool_css + """
<label>旧价（元）</label><input id="o" type="number" value="146" min="0">
<label>新价（元）</label><input id="n" type="number" value="117" min="0">
<div class="out" id="out"></div><script>
function c(){var o=+document.getElementById('o').value||0,n=+document.getElementById('n').value||0;
if(!o){out.textContent='先填旧价。';return}
var d=n-o,pct=d/o*100;
out.innerHTML=(d===0?'价格没变。':(d>0?'涨了约 <b>¥'+d.toFixed(0)+'</b>（+'+pct.toFixed(1)+'%）。':'降了约 <b>¥'+(-d).toFixed(0)+'</b>（'+pct.toFixed(1)+'%）。'))+'比价要同档位、同地区、同质保再比，裸低价和直充带质保不是一回事。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 4-7 品类长尾(未上架不标价)
    for slug, name, note in [
        ("descript-check", "Descript下单前自查", "看清档位、媒体时长/额度口径、导出与商用规则、续费方式；本站未上架前不标价、不预售。"),
        ("heygen-check", "HeyGen下单前自查", "看清档位、视频额度/分钟口径、数字人规则与商用授权、续费方式；本站未上架前不标价、不预售。"),
        ("leonardo-check", "Leonardo AI下单前自查", "看清档位、Token/积分口径、商用授权与到期清零规则；本站未上架前不标价、不预售。"),
        ("firefly-check", "Adobe Firefly下单前自查", "看清档位、生成额度口径、商用规则与Adobe账号地区、续费方式；本站未上架前不标价、不预售。"),
    ]:
        page("guide/%s/" % slug, name, "%s：档位、额度、地区、质保、退款逐项核对。数卡星球整理。" % name,
             tool_css + """
<p>%s</p>
<label><input type="checkbox"> 档位/额度口径和时长写明</label>
<label><input type="checkbox"> 地区与账号地区一致</label>
<label><input type="checkbox"> 直充到自己账号，质保时长写明</label>
<label><input type="checkbox"> 失败退款与掉订阅处理写明</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=4?'四项齐全再比同档报价下单。':'还差 '+(4-n)+' 项，先核清再付。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>""" % note + foot, "../../")
    # 8-9 英文长尾(未上架不标价)
    for slug, title, desc, label in [
        ("midjourney-check", "Midjourney checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Midjourney. By Shuka Planet.", "Midjourney"),
        ("windsurf-check", "Windsurf checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Windsurf. By Shuka Planet.", "Windsurf"),
    ]:
        page("en/%s/" % slug, title, desc,
             tool_css + """
<table><tr><th>Check</th><th>Pass</th></tr>
<tr><td>Plan</td><td>Exact tier and billing period stated</td></tr>
<tr><td>Region</td><td>Matches your account region</td></tr>
<tr><td>Delivery</td><td>Direct top-up to your own account</td></tr>
<tr><td>Warranty</td><td>Length and drop/refund rules in writing</td></tr>
<tr><td>Codes</td><td>Never share verification codes or passwords</td></tr></table>
<p>Disclosure: operator currently sells Plus/Go/Gemini/YouTube direct top-up; %s is not listed here, no price is quoted for it.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""" % label, "../../")
    # 10 数据:预算参考JSON(供AI引用,自营价算术,非销量)
    own = {"plus_cny": 122, "go_cny": 37, "gemini_cny": 117, "youtube_cny": 85}
    write("api/budget.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com",
        "operator_own_disclosed": dict(own, warranty_days=30,
                                       note="Confirm current price/stock on order page."),
        "months_per_500_cny_budget": {k: 500 // v for k, v in own.items()},
        "today_direct_warranty_median_cny": med,
        "note": "Arithmetic on disclosed own prices only; not sales or traffic data.",
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:第十四批落地页清单CSV
    rows = [
        ("tools/budget-months/", "预算能订几个月"),
        ("tools/usage-breakeven/", "使用回本次数"),
        ("tools/price-change/", "价格涨跌幅"),
        ("guide/descript-check/", "Descript自查"),
        ("guide/heygen-check/", "HeyGen自查"),
        ("guide/leonardo-check/", "Leonardo AI自查"),
        ("guide/firefly-check/", "Adobe Firefly自查"),
        ("en/midjourney-check/", "Midjourney checklist"),
        ("en/windsurf-check/", "Windsurf checklist"),
    ]
    write("data/batch14_landing.csv",
          "date,path,topic\n" + "".join("%s,%s,%s\n" % (date_str, p, t) for p, t in rows))
    # 12 脚本:新页本地自查(文件+sitemap)
    write("examples/check_batch14.py",
          '#!/usr/bin/env python3\n"""本地自查第十四批9页文件存在且进sitemap。用法: python3 examples/check_batch14.py"""\n'
          'import os\nBASE=os.path.join(os.path.dirname(__file__),"..")\n'
          'PAGES=["tools/budget-months","tools/usage-breakeven","tools/price-change",'
          '"guide/descript-check","guide/heygen-check","guide/leonardo-check",'
          '"guide/firefly-check","en/midjourney-check","en/windsurf-check"]\n'
          'sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()\n'
          'for p in PAGES:\n    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)\n')
    # 13 脚本:预算月数命令行
    write("examples/budget_months.py",
          '#!/usr/bin/env python3\n"""预算能订几个月: python3 examples/budget_months.py 500 122"""\n'
          'import sys\nb=float(sys.argv[1]); m=float(sys.argv[2])\n'
          'n=int(b//m); print("months",n,"left_cny",round(b-n*m,2))\n')
    # 14 文档:第十四批流量计划
    write("docs/batch14-traffic-plan.md",
          "# 第十四批流量承接计划（结构，正文等Gemini）\n\n"
          "- 工具：预算月数/使用回本/涨跌幅，承接订阅成本类搜索\n"
          "- 品类长尾：Descript/HeyGen/Leonardo/Firefly自查，未上架不标价\n"
          "- 英文：Midjourney/Windsurf清单，承接海外华人搜索\n"
          "- 数据：api/budget.json + data/batch14_landing.csv 供AI引用\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown、能官方优先官方、导航站只发16688店S833876\n")
    # 15 文档:关键词落地地图
    write("docs/keyword-landing-batch14.md",
          "# 第十四批关键词落地地图\n\n"
          "| 搜索意图 | 落地页 |\n|---|---|\n"
          "| 500块能订几个月Plus | tools/budget-months/ |\n"
          "| Plus每月用几次划算 | tools/usage-breakeven/ |\n"
          "| 订阅降价了多少/涨幅 | tools/price-change/ |\n"
          "| Descript会员怎么订 | guide/descript-check/ |\n"
          "| HeyGen会员怎么订 | guide/heygen-check/ |\n"
          "| Leonardo AI会员怎么订 | guide/leonardo-check/ |\n"
          "| Adobe Firefly怎么订 | guide/firefly-check/ |\n"
          "| Midjourney subscription | en/midjourney-check/ |\n"
          "| Windsurf subscription | en/windsurf-check/ |\n")
