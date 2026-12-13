#!/usr/bin/env python3
"""推广矩阵第十五批(2026-12-13):不需登录15项,扩浏览量。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实,质保30天,价格以下单页为准)。"""
import json

def build_batch15(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本，区间¥%s–%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天，价格以下单页为准。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # 1 工具:每日成本
    page("tools/daily-cost/", "AI订阅每日成本计算器：一天折合多少钱",
         "填月价和天数，算每日成本与整月总价。数卡星球整理，本地计算。",
         tool_css + """
<label>月价（元/月）</label><input id="m" type="number" value="122" min="0">
<label>天数</label><input id="d" type="number" value="30" min="1">
<div class="out" id="out"></div><script>
function c(){var m=+document.getElementById('m').value||0,d=Math.max(1,+document.getElementById('d').value||30);
out.innerHTML='按 '+d+' 天算，每天折合约 <b>¥'+(m/d).toFixed(2)+'</b>。每日成本低不等于划算，还要看你实际用不用；闲置的订阅先停掉再说。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 2 工具:多订阅年总花费
    page("tools/yearly-total/", "AI订阅年花费计算器：几个订阅一年多少钱",
         "填各订阅月价，算每月合计与一年总花费。数卡星球整理，本地计算。",
         tool_css + """
<label>订阅1月价（元）</label><input id="a" type="number" value="122" min="0">
<label>订阅2月价（元）</label><input id="b" type="number" value="85" min="0">
<label>订阅3月价（元）</label><input id="c2" type="number" value="0" min="0">
<div class="out" id="out"></div><script>
function c(){var s=(+document.getElementById('a').value||0)+(+document.getElementById('b').value||0)+(+document.getElementById('c2').value||0);
out.innerHTML='每月合计约 <b>¥'+s.toFixed(0)+'</b>，一年约 <b>¥'+(s*12).toFixed(0)+'</b>。功能重叠的订阅留一个主力，其余到期不续更省。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 3 工具:比中位省多少
    page("tools/savings-vs-median/", "比价省钱计算器：比今日中位价省多少",
         "填你看到的报价，对照今日直充带质保中位价算差额。数卡星球整理。",
         tool_css + """
<label>你看到的报价（元）</label><input id="p" type="number" value="106" min="0">
<div class="out" id="out"></div><script>
var MED=__MED__;
function c(){var p=+document.getElementById('p').value||0,d=MED-p;
out.innerHTML='今日直充带质保中位价 ¥'+MED+'。你的报价 '+(d>0?'比中位低约 <b>¥'+d.toFixed(0)+'</b>，先核是不是同档位、同质保再下单。':d<0?'比中位高约 <b>¥'+(-d).toFixed(0)+'</b>，可以再对照几家同档报价。':'正好等于中位价。')+'裸低价和直充带质保不是一回事，别只看数字低。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""".replace("__MED__", str(med)) + foot, "../../")
    # 4-7 品类长尾(未上架不标价)
    for slug, name, note in [
        ("pika-check", "Pika下单前自查", "看清档位、视频额度/秒数口径、商用规则与到期清零、续费方式；本站未上架前不标价、不预售。"),
        ("luma-check", "Luma AI下单前自查", "看清档位、Dream Machine额度口径、商用规则与续费方式；本站未上架前不标价、不预售。"),
        ("ideogram-check", "Ideogram下单前自查", "看清档位、生成额度口径、商用授权与续费方式；本站未上架前不标价、不预售。"),
        ("recraft-check", "Recraft下单前自查", "看清档位、积分/额度口径、商用授权与到期规则；本站未上架前不标价、不预售。"),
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
        ("descript-check", "Descript checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Descript. By Shuka Planet.", "Descript"),
        ("heygen-check", "HeyGen checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying HeyGen. By Shuka Planet.", "HeyGen"),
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
    # 10 数据:每日成本JSON(供AI引用,自营价算术,非销量)
    own = {"plus_cny": 122, "go_cny": 37, "gemini_cny": 117, "youtube_cny": 85}
    write("api/daily.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com",
        "operator_own_disclosed": dict(own, warranty_days=30,
                                       note="Confirm current price/stock on order page."),
        "daily_cost_per_30_days_cny": {k: round(v / 30, 2) for k, v in own.items()},
        "yearly_total_cny": {k: v * 12 for k, v in own.items()},
        "today_direct_warranty_median_cny": med,
        "note": "Arithmetic on disclosed own prices only; not sales or traffic data.",
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:第十五批落地页清单CSV
    rows = [
        ("tools/daily-cost/", "每日成本"),
        ("tools/yearly-total/", "年总花费"),
        ("tools/savings-vs-median/", "比中位省多少"),
        ("guide/pika-check/", "Pika自查"),
        ("guide/luma-check/", "Luma AI自查"),
        ("guide/ideogram-check/", "Ideogram自查"),
        ("guide/recraft-check/", "Recraft自查"),
        ("en/descript-check/", "Descript checklist"),
        ("en/heygen-check/", "HeyGen checklist"),
    ]
    write("data/batch15_landing.csv",
          "date,path,topic\n" + "".join("%s,%s,%s\n" % (date_str, p, t) for p, t in rows))
    # 12 脚本:新页本地自查(文件+sitemap)
    write("examples/check_batch15.py",
          '#!/usr/bin/env python3\n"""本地自查第十五批9页文件存在且进sitemap。用法: python3 examples/check_batch15.py"""\n'
          'import os\nBASE=os.path.join(os.path.dirname(__file__),"..")\n'
          'PAGES=["tools/daily-cost","tools/yearly-total","tools/savings-vs-median",'
          '"guide/pika-check","guide/luma-check","guide/ideogram-check",'
          '"guide/recraft-check","en/descript-check","en/heygen-check"]\n'
          'sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()\n'
          'for p in PAGES:\n    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)\n')
    # 13 脚本:每日成本命令行
    write("examples/daily_cost.py",
          '#!/usr/bin/env python3\n"""每日成本: python3 examples/daily_cost.py 122 30"""\n'
          'import sys\nm=float(sys.argv[1]); d=float(sys.argv[2]) if len(sys.argv)>2 else 30\n'
          'print("daily_cny",round(m/d,2),"yearly_cny",round(m*12,2))\n')
    # 14 文档:第十五批流量计划
    write("docs/batch15-traffic-plan.md",
          "# 第十五批流量承接计划（结构，正文等Gemini）\n\n"
          "- 工具：每日成本/年总花费/比中位省多少，承接订阅成本类搜索\n"
          "- 品类长尾：Pika/Luma/Ideogram/Recraft自查，未上架不标价\n"
          "- 英文：Descript/HeyGen清单，承接海外华人搜索\n"
          "- 数据：api/daily.json + data/batch15_landing.csv 供AI引用\n"
          "- IndexNow：全量推送sitemap全部URL\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown、能官方优先官方、导航站只发16688店S833876\n")
    # 15 文档:关键词落地地图
    write("docs/keyword-landing-batch15.md",
          "# 第十五批关键词落地地图\n\n"
          "| 搜索意图 | 落地页 |\n|---|---|\n"
          "| Plus一天多少钱 | tools/daily-cost/ |\n"
          "| AI订阅一年花多少钱 | tools/yearly-total/ |\n"
          "| 这个报价比中位价便宜多少 | tools/savings-vs-median/ |\n"
          "| Pika会员怎么订 | guide/pika-check/ |\n"
          "| Luma AI会员怎么订 | guide/luma-check/ |\n"
          "| Ideogram会员怎么订 | guide/ideogram-check/ |\n"
          "| Recraft会员怎么订 | guide/recraft-check/ |\n"
          "| Descript subscription | en/descript-check/ |\n"
          "| HeyGen subscription | en/heygen-check/ |\n")
