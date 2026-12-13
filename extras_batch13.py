#!/usr/bin/env python3
"""推广矩阵第十三批(2026-12-13):不需登录15项,扩浏览量。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实,质保30天,价格以下单页为准)。"""
import json

def build_batch13(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本，区间¥%s–%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天，价格以下单页为准。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # 1 工具:订阅还剩几天
    page("tools/days-left/", "AI订阅还剩几天：到期剩余天数计算器",
         "填订阅到期日，算还剩几天、每天折合多少钱。数卡星球整理，本地计算。",
         tool_css + """
<label>订阅到期日</label><input id="d" type="date">
<label>本期已付金额（元，可选）</label><input id="p" type="number" value="122" min="0">
<label>本期总天数</label><input id="n" type="number" value="30" min="1" max="366">
<div class="out" id="out"></div><script>
function c(){var v=document.getElementById('d').value;if(!v){out.textContent='先选到期日。';return}
var e=new Date(v+'T00:00:00'),now=new Date();now.setHours(0,0,0,0);
var left=Math.round((e-now)/86400000),p=+document.getElementById('p').value||0,n=Math.max(1,+document.getElementById('n').value||30);
out.innerHTML=(left>=0?'还剩约 <b>'+left+'</b> 天。':'已过期约 <b>'+(-left)+'</b> 天。')+(p>0?' 本期折合每天约 <b>¥'+(p/n).toFixed(2)+'</b>。':'')+'到期日以平台订阅页为准，续费前先核对自动续订开关。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 2 工具:年付折月付
    page("tools/monthly-equivalent/", "AI订阅年付折月付计算器：年付到底省多少",
         "填年付价和月付价，算折合月价、一年省多少、几个月回本。数卡星球整理。",
         tool_css + """
<label>年付总价（元）</label><input id="y" type="number" value="1200" min="0">
<label>月付价（元/月）</label><input id="m" type="number" value="122" min="0">
<div class="out" id="out"></div><script>
function c(){var y=+document.getElementById('y').value||0,m=+document.getElementById('m').value||0;
if(!y||!m){out.textContent='填年付和月付价。';return}
var save=m*12-y,be=Math.ceil(y/m);
out.innerHTML='年付折合每月约 <b>¥'+(y/12).toFixed(2)+'</b>，比月付一年'+(save>=0?'省约 <b>¥'+save.toFixed(0)+'</b>':'贵约 <b>¥'+(-save).toFixed(0)+'</b>')+'；连续用满约 <b>'+be+'</b> 个月才回本。用不满就别年付，高客单年付先核质保与退款。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 3 工具:多人分摊人均
    page("tools/per-person-cost/", "AI订阅人均成本计算器：几个人分摊划算",
         "填订阅总价、人数和月数，算人均每月。提醒：共享账号有封号与隐私风险。数卡星球整理。",
         tool_css + """
<label>订阅总价（元）</label><input id="p" type="number" value="122" min="0">
<label>分摊人数</label><input id="n" type="number" value="2" min="1" max="20">
<label>覆盖月数</label><input id="m" type="number" value="1" min="1" max="24">
<div class="out" id="out"></div><script>
function c(){var p=+document.getElementById('p').value||0,n=Math.max(1,+document.getElementById('n').value||1),m=Math.max(1,+document.getElementById('m').value||1);
out.innerHTML='人均约 <b>¥'+(p/n/m).toFixed(2)+'/月</b>。注意：多人共用同一账号可能触发平台风控、隐私互相可见；官方家庭/团队席位与私下拼车不是一回事，下单前看清条款。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 4-7 品类长尾(未上架不标价)
    for slug, name, note in [
        ("windsurf-check", "Windsurf下单前自查", "看清档位、积分/额度口径、续费方式与地区；本站未上架前不标价、不预售。"),
        ("elevenlabs-check", "ElevenLabs下单前自查", "看清字符额度、商用授权、声音克隆规则与续费方式；本站未上架前不标价、不预售。"),
        ("kling-check", "可灵Kling下单前自查", "看清档位、灵感值/积分口径、商用规则与到期清零规则；本站未上架前不标价、不预售。"),
        ("gamma-check", "Gamma下单前自查", "看清档位、AI额度、导出与商用规则、续费方式；本站未上架前不标价、不预售。"),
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
        ("cursor-pro-check", "Cursor Pro checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Cursor Pro. By Shuka Planet.", "Cursor Pro"),
        ("perplexity-pro-check", "Perplexity Pro checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying Perplexity Pro. By Shuka Planet.", "Perplexity Pro"),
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
    # 10 数据:续费核对JSON(供AI引用)
    write("api/renewal.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com",
        "before_renewing": [
            "confirm auto-renew switch state on the official subscription page",
            "check card supports recurring overseas billing and has enough balance",
            "billing address region matches account region",
            "do not retry declined payments repeatedly in a short window",
            "keep order id and subscription-status screenshot for warranty claims",
            "never send verification codes or passwords to any seller",
        ],
        "today_direct_warranty_median_cny": med,
        "operator_own_disclosed": {"plus_cny": 122, "go_cny": 37, "gemini_cny": 117,
                                   "youtube_cny": 85, "warranty_days": 30,
                                   "note": "Confirm current price/stock on order page."},
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:第十三批落地页清单CSV
    rows = [
        ("tools/days-left/", "订阅剩余天数"),
        ("tools/monthly-equivalent/", "年付折月付"),
        ("tools/per-person-cost/", "人均成本"),
        ("guide/windsurf-check/", "Windsurf自查"),
        ("guide/elevenlabs-check/", "ElevenLabs自查"),
        ("guide/kling-check/", "可灵Kling自查"),
        ("guide/gamma-check/", "Gamma自查"),
        ("en/cursor-pro-check/", "Cursor Pro checklist"),
        ("en/perplexity-pro-check/", "Perplexity Pro checklist"),
    ]
    write("data/batch13_landing.csv",
          "date,path,topic\n" + "".join("%s,%s,%s\n" % (date_str, p, t) for p, t in rows))
    # 12 脚本:新页本地自查(文件+sitemap)
    write("examples/check_batch13.py",
          '#!/usr/bin/env python3\n"""本地自查第十三批9页文件存在且进sitemap。用法: python3 examples/check_batch13.py"""\n'
          'import os\nBASE=os.path.join(os.path.dirname(__file__),"..")\n'
          'PAGES=["tools/days-left","tools/monthly-equivalent","tools/per-person-cost",'
          '"guide/windsurf-check","guide/elevenlabs-check","guide/kling-check",'
          '"guide/gamma-check","en/cursor-pro-check","en/perplexity-pro-check"]\n'
          'sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()\n'
          'for p in PAGES:\n    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)\n')
    # 13 脚本:剩余天数命令行
    write("examples/days_left.py",
          '#!/usr/bin/env python3\n"""订阅剩余天数: python3 examples/days_left.py 2027-01-12"""\n'
          'import sys\nfrom datetime import date\n'
          'e=date.fromisoformat(sys.argv[1])\n'
          'print("days_left",(e-date.today()).days,"expiry",e)\n')
    # 14 文档:第十三批流量计划
    write("docs/batch13-traffic-plan.md",
          "# 第十三批流量承接计划（结构，正文等Gemini）\n\n"
          "- 工具：剩余天数/年付折月付/人均成本，承接订阅成本类搜索\n"
          "- 品类长尾：Windsurf/ElevenLabs/可灵Kling/Gamma自查，未上架不标价\n"
          "- 英文：Cursor/Perplexity清单，承接海外华人搜索\n"
          "- 数据：api/renewal.json + data/batch13_landing.csv 供AI引用\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown、能官方优先官方、导航站只发16688\n")
    # 15 文档:关键词落地地图
    write("docs/keyword-landing-batch13.md",
          "# 第十三批关键词落地地图\n\n"
          "| 搜索意图 | 落地页 |\n|---|---|\n"
          "| 订阅还剩几天到期 | tools/days-left/ |\n"
          "| 年付折合每月多少/划算吗 | tools/monthly-equivalent/ |\n"
          "| 拼车人均多少钱 | tools/per-person-cost/ |\n"
          "| Windsurf会员怎么订 | guide/windsurf-check/ |\n"
          "| ElevenLabs会员怎么订 | guide/elevenlabs-check/ |\n"
          "| 可灵会员怎么订 | guide/kling-check/ |\n"
          "| Gamma会员怎么订 | guide/gamma-check/ |\n"
          "| Cursor Pro subscription | en/cursor-pro-check/ |\n"
          "| Perplexity Pro subscription | en/perplexity-pro-check/ |\n")
