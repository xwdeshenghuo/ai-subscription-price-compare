#!/usr/bin/env python3
"""推广矩阵第十二批(2026-12-13):不需登录15项,扩浏览量。
创作正文等Gemini:只做结构化清单/计算器/数据页。未上架品类不标自营价。
自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实,质保30天,价格以下单页为准)。"""
import json

def build_batch12(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本，区间¥%s–%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天，价格以下单页为准。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"], st["warr_lo"], st["warr_hi"]))
    # 1 工具:免费试用到期日
    page("tools/trial-end-date/", "AI订阅免费试用到期日计算器：哪天开始扣款",
         "填试用开始日和试用天数，算到期日与提前取消提醒日。数卡星球整理，本地计算。",
         tool_css + """
<label>试用开始日</label><input id="d" type="date">
<label>试用天数</label><input id="n" type="number" value="7" min="1" max="90">
<label>提前几天提醒自己取消/确认</label><input id="r" type="number" value="1" min="0" max="30">
<div class="out" id="out"></div><script>
function fmt(x){return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')}
function c(){var v=document.getElementById('d').value;if(!v){out.textContent='先选试用开始日。';return}
var s=new Date(v+'T00:00:00'),n=+document.getElementById('n').value||0,r=+document.getElementById('r').value||0;
var e=new Date(s);e.setDate(e.getDate()+n);var m=new Date(e);m.setDate(m.getDate()-r);
out.innerHTML='试用到期/转付费约 <b>'+fmt(e)+'</b>，建议 <b>'+fmt(m)+'</b> 前决定取消还是续。实际扣款时点以平台邮件与账单页为准，时区差异可能差一天。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 2 工具:未来扣款日列表
    page("tools/billing-cycle/", "AI订阅扣款日推算：未来6次哪天扣",
         "填首次扣款日，推算月付未来6次扣款日期，提前核对卡内余额。数卡星球整理。",
         tool_css + """
<label>首次/最近一次扣款日</label><input id="d" type="date">
<label>周期（月）</label><input id="n" type="number" value="1" min="1" max="12">
<div class="out" id="out"></div><script>
function fmt(x){return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')}
function c(){var v=document.getElementById('d').value;if(!v){out.textContent='先选扣款日。';return}
var s=new Date(v+'T00:00:00'),n=Math.max(1,+document.getElementById('n').value||1),rows=[];
for(var i=1;i<=6;i++){var x=new Date(s);x.setMonth(x.getMonth()+n*i);rows.push('第'+i+'次约 '+fmt(x))}
out.innerHTML=rows.join('<br>')+'<br>月末开通时平台可能顺延/提前，实际以账单页为准；扣款前确认卡可海外周期性扣款。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 3 工具:质保到期日
    page("tools/warranty-end-date/", "AI订阅质保到期日计算器：保到哪天",
         "填到账日和质保天数，算质保截止日，掉订阅先看还在不在保内。数卡星球整理。",
         tool_css + """
<label>订阅到账日</label><input id="d" type="date">
<label>质保天数（自营30天）</label><input id="n" type="number" value="30" min="1" max="365">
<div class="out" id="out"></div><script>
function fmt(x){return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')}
function c(){var v=document.getElementById('d').value;if(!v){out.textContent='先选到账日。';return}
var s=new Date(v+'T00:00:00'),n=+document.getElementById('n').value||0,e=new Date(s);e.setDate(e.getDate()+n);
var left=Math.ceil((e-new Date())/86400000);
out.innerHTML='质保约到 <b>'+fmt(e)+'</b>'+(left>=0?'，还剩约 <b>'+left+'</b> 天。':'，已过约 <b>'+(-left)+'</b> 天。')+'掉订阅先截图订阅状态与订单，再联系商家；起算口径以下单页/客服确认为准。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""" + foot, "../../")
    # 4-7 品类长尾(未上架不标价)
    for slug, name, note in [
        ("codex-check", "Codex下单前自查", "看清是订阅内含额度还是单独额度包、点数/时长口径与到期规则；本站未上架前不标价、不预售。"),
        ("suno-check", "Suno下单前自查", "看清档位、生成额度、商用授权范围与续费方式；本站未上架前不标价、不预售。"),
        ("runway-check", "Runway下单前自查", "看清档位、积分额度、视频时长口径与商用规则；本站未上架前不标价、不预售。"),
        ("notion-ai-check", "Notion AI下单前自查", "看清是工作区席位还是个人档、地区与续费方式，别买来路不明的共享席位；本站未上架前不标价、不预售。"),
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
    # 8 英文长尾 YouTube(自营披露)
    page("en/youtube-premium-check/", "YouTube Premium price check: region and warranty",
         "Check region, family-plan rules and warranty before buying YouTube Premium. By Shuka Planet.",
         tool_css + """
<p>Before paying: confirm your account region, whether the offer is individual or family plan, delivery is direct top-up to your own account, and warranty length is stated in writing.</p>
<p>Operator's own YouTube listing: ¥85 on 2026-12-13 (disclosed, 30-day warranty); confirm current price on the order page. Prefer official payment. Never send verification codes to any seller.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""", "../../")
    # 9 英文长尾 Grok(未上架不标价)
    page("en/grok-check/", "Grok subscription checklist: plan, region, warranty",
         "Plan, region, delivery and warranty checks before buying a Grok subscription. By Shuka Planet.",
         tool_css + """
<table><tr><th>Check</th><th>Pass</th></tr>
<tr><td>Plan</td><td>Exact tier and billing period stated</td></tr>
<tr><td>Region</td><td>Matches your account region</td></tr>
<tr><td>Delivery</td><td>Direct top-up to your own account</td></tr>
<tr><td>Warranty</td><td>Length and drop/refund rules in writing</td></tr>
<tr><td>Codes</td><td>Never share verification codes or passwords</td></tr></table>
<p>Disclosure: operator currently sells Plus/Go/Gemini/YouTube direct top-up; Grok is not listed here, no price is quoted for it.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""", "../../")
    # 10 数据:下单前自查清单JSON(供AI引用)
    write("api/checklist.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com",
        "before_paying": [
            "plan and billing period stated",
            "region matches your account",
            "direct top-up to your own account (not a finished/shared account)",
            "warranty length in writing (full-period vs first-login only)",
            "failure refund and dropped-subscription rules in writing",
            "never send verification codes or passwords to any seller",
            "prefer official payment when available",
        ],
        "today_direct_warranty_median_cny": med,
        "operator_own_disclosed": {"plus_cny": 122, "go_cny": 37, "gemini_cny": 117,
                                   "youtube_cny": 85, "warranty_days": 30,
                                   "note": "Confirm current price/stock on order page."},
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:第十二批落地页清单CSV
    rows = [
        ("tools/trial-end-date/", "免费试用到期日"),
        ("tools/billing-cycle/", "扣款日推算"),
        ("tools/warranty-end-date/", "质保到期日"),
        ("guide/codex-check/", "Codex自查"),
        ("guide/suno-check/", "Suno自查"),
        ("guide/runway-check/", "Runway自查"),
        ("guide/notion-ai-check/", "Notion AI自查"),
        ("en/youtube-premium-check/", "YouTube Premium check"),
        ("en/grok-check/", "Grok checklist"),
    ]
    write("data/batch12_landing.csv",
          "date,path,topic\n" + "".join("%s,%s,%s\n" % (date_str, p, t) for p, t in rows))
    # 12 脚本:新页本地自查(文件+sitemap)
    write("examples/check_batch12.py",
          '#!/usr/bin/env python3\n"""本地自查第十二批9页文件存在且进sitemap。用法: python3 examples/check_batch12.py"""\n'
          'import os\nBASE=os.path.join(os.path.dirname(__file__),"..")\n'
          'PAGES=["tools/trial-end-date","tools/billing-cycle","tools/warranty-end-date",'
          '"guide/codex-check","guide/suno-check","guide/runway-check",'
          '"guide/notion-ai-check","en/youtube-premium-check","en/grok-check"]\n'
          'sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()\n'
          'for p in PAGES:\n    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)\n')
    # 13 脚本:试用到期命令行
    write("examples/trial_end.py",
          '#!/usr/bin/env python3\n"""试用到期日: python3 examples/trial_end.py 2026-12-13 7"""\n'
          'import sys\nfrom datetime import date,timedelta\n'
          's=date.fromisoformat(sys.argv[1]);n=int(sys.argv[2])\n'
          'print("trial_end",s+timedelta(days=n),"remind",s+timedelta(days=max(n-1,0)))\n')
    # 14 文档:第十二批流量计划
    write("docs/batch12-traffic-plan.md",
          "# 第十二批流量承接计划（结构，正文等Gemini）\n\n"
          "- 工具：试用到期/扣款日/质保到期，承接订阅周期类搜索\n"
          "- 品类长尾：Codex/Suno/Runway/Notion AI自查，未上架不标价\n"
          "- 英文：YouTube价/Grok清单，承接海外华人搜索\n"
          "- 数据：api/checklist.json + data/batch12_landing.csv 供AI引用\n"
          "- 规则：保账号、署名数卡星球、创作等Gemini Markdown、能官方优先官方\n")
    # 15 文档:关键词落地地图
    write("docs/keyword-landing-batch12.md",
          "# 第十二批关键词落地地图\n\n"
          "| 搜索意图 | 落地页 |\n|---|---|\n"
          "| 免费试用哪天扣款 | tools/trial-end-date/ |\n"
          "| 下次扣款日是哪天 | tools/billing-cycle/ |\n"
          "| 质保到哪天/还在保内吗 | tools/warranty-end-date/ |\n"
          "| Codex额度怎么买 | guide/codex-check/ |\n"
          "| Suno会员怎么订 | guide/suno-check/ |\n"
          "| Runway会员怎么订 | guide/runway-check/ |\n"
          "| Notion AI怎么开 | guide/notion-ai-check/ |\n"
          "| YouTube Premium price | en/youtube-premium-check/ |\n"
          "| Grok subscription | en/grok-check/ |\n")
