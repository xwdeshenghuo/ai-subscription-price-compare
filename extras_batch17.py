#!/usr/bin/env python3
"""推广矩阵第十七批(2026-12-14):不需登录15项,扩浏览量。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(质保30天,价格以下单页为准)。"""
import json

def build_batch17(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本，区间¥%s–%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天，价格以下单页为准。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # 1 工具:单次使用成本
    page("tools/cost-per-use/", "AI订阅单次成本计算器：用一次折合多少钱",
         "填月价和每月使用次数，算单次成本。数卡星球整理，本地计算。",
         tool_css + """
<label>月价（元/月）</label><input id="m" type="number" value="122" min="0">
<label>每月使用次数</label><input id="n" type="number" value="20" min="1">
<div class="out" id="out"></div><script>
function c(){var m=+document.getElementById('m').value||0,n=Math.max(1,+document.getElementById('n').value||1);
out.innerHTML='单次成本约 <b>¥'+(m/n).toFixed(2)+'</b>。用得越少单次越贵；一个月用不到几次的订阅，到期先停、要用再开。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 2 工具:闲置浪费
    page("tools/idle-cost/", "AI订阅闲置浪费计算器：没用的天数浪费多少钱",
         "填月价和闲置天数，算闲置浪费。数卡星球整理，本地计算。",
         tool_css + """
<label>月价（元/月）</label><input id="m" type="number" value="122" min="0">
<label>每月闲置天数</label><input id="d" type="number" value="10" min="0" max="30">
<div class="out" id="out"></div><script>
function c(){var m=+document.getElementById('m').value||0,d=Math.min(30,Math.max(0,+document.getElementById('d').value||0));
out.innerHTML='闲置浪费约 <b>¥'+(m*d/30).toFixed(0)+'/月</b>，一年约 ¥'+(m*d/30*12).toFixed(0)+'。闲置过半先取消自动续费，别为不用付费。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 3 工具:换渠道省多少
    page("tools/switch-savings/", "换渠道省钱计算器：现价换到报价一年省多少",
         "填现价和新报价，算每月与一年差额。数卡星球整理。",
         tool_css + """
<label>现在每月付（元）</label><input id="a" type="number" value="150" min="0">
<label>新报价（元/月）</label><input id="b" type="number" value="122" min="0">
<div class="out" id="out"></div><script>
function c(){var a=+document.getElementById('a').value||0,b=+document.getElementById('b').value||0,d=a-b;
out.innerHTML=d>0?'每月省约 <b>¥'+d.toFixed(0)+'</b>，一年约 ¥'+(d*12).toFixed(0)+'。换之前先核同档位、同质保、直充自己账号。':d<0?'新报价每月贵约 ¥'+(-d).toFixed(0)+'，除非质保/服务更好否则不值得换。':'两边一样价，看质保和售后。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 4-7 品类长尾(未上架不标价)
    for slug, name, note in [
        ("krea-check", "Krea AI下单前自查", "看清档位、生成额度/商用授权、到期清零与续费方式；本站未上架前不标价、不预售。"),
        ("freepik-check", "Freepik下单前自查", "看清档位、下载额度、商用授权范围与续费方式；本站未上架前不标价、不预售。"),
        ("canva-check", "Canva下单前自查", "看清是个人版还是团队席位、进谁的团队、素材授权与到期处理；本站未上架前不标价、不预售。"),
        ("spotify-check", "Spotify下单前自查", "看清个人/家庭/合租口径、地区、掉订阅处理与续费方式；本站未上架前不标价、不预售。"),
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
        ("pika-check", "Pika checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Pika. By Shuka Planet.", "Pika"),
        ("luma-check", "Luma AI checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Luma AI. By Shuka Planet.", "Luma AI"),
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
    # 10 数据:单次成本JSON
    own = {"plus_cny": 122, "go_cny": 37, "gemini_cny": 117, "youtube_cny": 85}
    write("api/cost-per-use.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com",
        "operator_own_disclosed": dict(own, warranty_days=30,
                                       note="Confirm current price/stock on order page."),
        "cost_per_use_at_20_uses_cny": {k: round(v / 20, 2) for k, v in own.items()},
        "today_direct_warranty_median_cny": med,
        "note": "Arithmetic on disclosed own prices only; not sales or traffic data.",
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:落地页清单CSV
    rows = [
        ("tools/cost-per-use/", "单次成本"), ("tools/idle-cost/", "闲置浪费"),
        ("tools/switch-savings/", "换渠道省多少"), ("guide/krea-check/", "Krea自查"),
        ("guide/freepik-check/", "Freepik自查"), ("guide/canva-check/", "Canva自查"),
        ("guide/spotify-check/", "Spotify自查"), ("en/pika-check/", "Pika checklist"),
        ("en/luma-check/", "Luma checklist"),
    ]
    write("data/batch17_landing.csv",
          "date,path,topic\n" + "".join("%s,%s,%s\n" % (date_str, p, t) for p, t in rows))
    # 12 脚本:自查
    write("examples/check_batch17.py",
          '#!/usr/bin/env python3\n"""本地自查第十七批9页。用法: python3 examples/check_batch17.py"""\n'
          'import os\nBASE=os.path.join(os.path.dirname(__file__),"..")\n'
          'PAGES=["tools/cost-per-use","tools/idle-cost","tools/switch-savings",'
          '"guide/krea-check","guide/freepik-check","guide/canva-check",'
          '"guide/spotify-check","en/pika-check","en/luma-check"]\n'
          'sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()\n'
          'for p in PAGES:\n    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)\n')
    # 13 脚本:单次成本命令行
    write("examples/cost_per_use.py",
          '#!/usr/bin/env python3\n"""单次成本: python3 examples/cost_per_use.py 122 20"""\n'
          'import sys\nm=float(sys.argv[1]); n=float(sys.argv[2]) if len(sys.argv)>2 else 20\n'
          'print("per_use_cny",round(m/n,2))\n')
    # 14 文档:流量计划(备包,正文等Gemini)
    write("docs/batch17-traffic-plan.md",
          "# 第十七批流量承接计划（结构，正文等Gemini）\n\n"
          "- 工具：单次成本/闲置浪费/换渠道省多少\n"
          "- 品类长尾：Krea/Freepik/Canva/Spotify自查，未上架不标价\n"
          "- 英文：Pika/Luma清单\n"
          "- 数据：api/cost-per-use.json + data/batch17_landing.csv\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown、能官方优先官方、导航站只发16688店S833876\n")
    # 15 文档:关键词地图
    write("docs/keyword-landing-batch17.md",
          "# 第十七批关键词落地地图\n\n| 搜索意图 | 落地页 |\n|---|---|\n"
          "| Plus用一次多少钱 | tools/cost-per-use/ |\n"
          "| 订阅闲置浪费多少钱 | tools/idle-cost/ |\n"
          "| 换渠道一年省多少 | tools/switch-savings/ |\n"
          "| Krea会员怎么订 | guide/krea-check/ |\n"
          "| Freepik会员怎么订 | guide/freepik-check/ |\n"
          "| Canva会员怎么订 | guide/canva-check/ |\n"
          "| Spotify会员怎么订 | guide/spotify-check/ |\n"
          "| Pika subscription | en/pika-check/ |\n"
          "| Luma AI subscription | en/luma-check/ |\n")
