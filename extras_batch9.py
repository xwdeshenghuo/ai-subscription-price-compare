#!/usr/bin/env python3
"""推广矩阵第九批(2026-12-13):不需登录15项,SEO长尾/工具/数据。
创作正文等Gemini:本批只做结构化清单/计算器/数据页,不写营销长文。
数字来自当日报价st;自营Plus122/Go37/Gemini117/YouTube85(2026-12-13核实)。"""
import json

def build_batch9(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]
    foot = ("<p>今日直充带质保中位价 ¥%s（%s，%d条样本）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天。整理：数卡星球。能官方付款优先官方，验证码不要发给任何商家。</p>"
            % (med, date_str, st["warr_n"]))
    # 1 工具:降价阈值
    page("tools/price-alert-threshold/", "AI订阅降价提醒阈值计算器：低于多少值得下手",
         "按今日中位价算降价阈值，低于阈值再考虑下单，避免被裸低价误导。数卡星球整理。",
         tool_css + """
<label>今日中位价（元）</label><input id="m" type="number" value="__MED__" step="0.01">
<label>你想等的降幅（%）</label><input id="d" type="number" value="10" step="1">
<div class="out" id="out"></div><script>
function c(){var t=(+m.value||0)*(1-(+d.value||0)/100);
out.innerHTML='目标价约 <b>¥'+t.toFixed(2)+'</b>。低于这个价先核质保写法：保满30天和保首登不是一种产品。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""".replace("__MED__", str(med)) + foot, "../../")
    # 2 工具:订阅vs API
    page("tools/subscription-vs-api/", "AI订阅还是API划算：盈亏平衡计算器",
         "输入订阅月费与API每千次成本和用量，算哪边便宜。数卡星球整理。",
         tool_css + """
<label>订阅月费（元，默认今日中位价）</label><input id="s" type="number" value="__MED__" step="0.01">
<label>API每千次调用成本（元，按服务商公开价填）</label><input id="a" type="number" value="10" step="0.01">
<label>每月调用次数</label><input id="n" type="number" value="5000" step="100">
<div class="out" id="out"></div><script>
function c(){var api=(+a.value||0)*(+n.value||0)/1000,sub=+s.value||0;
out.innerHTML='API约 <b>¥'+api.toFixed(2)+'/月</b>，订阅约 <b>¥'+sub.toFixed(2)+'/月</b>。'+(api<sub?'当前用量API更便宜，注意接口真伪与限流。':'当前用量订阅更省心。');}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""".replace("__MED__", str(med)) + foot, "../../")
    # 3 长尾清单:Plus值不值得
    page("guide/chatgpt-plus-worth-it/", "ChatGPT Plus值不值得买：下单前自查清单",
         "按使用频率、官方付款条件和今日中位价自查，再决定买不买Plus。数卡星球整理。",
         tool_css + """
<label><input type="checkbox"> 每周至少用3天免费版且经常撞限额</label>
<label><input type="checkbox"> 需要文件/图片/高级模型等付费功能</label>
<label><input type="checkbox"> 已先试官方付款（能官方优先官方）</label>
<label><input type="checkbox"> 报价在今日中位价附近且质保写明30天</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=3?'多数条件满足，可以按中位价附近选直充带质保。':'条件不足，先用免费版，别为低频使用付费。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>""" + foot, "../../")
    # 4 长尾:Claude vs Plus对照表(只结构,不编自营价)
    page("guide/claude-pro-vs-plus/", "Claude Pro和ChatGPT Plus怎么选：对照清单",
         "按用途、付款方式、质保写法对照两档订阅，不编造未上架价格。数卡星球整理。",
         tool_css + """
<table><tr><th>看什么</th><th>怎么判断</th></tr>
<tr><td>主要用途</td><td>长文/代码偏Claude，通用/生态偏Plus，先用免费版各试一周</td></tr>
<tr><td>付款</td><td>能官方付款优先官方；绑卡失败先看报错码词典</td></tr>
<tr><td>第三方报价</td><td>只比同档：直充带质保对直充带质保，成品号单独比</td></tr>
<tr><td>质保</td><td>标题写明时长与掉订阅处理，缺一项先问客服</td></tr></table>
<p>本站自营当前以Plus为主，Claude类未上架前不标价、不预售。</p>""" + foot, "../../")
    # 5 长尾:Gemini自查(117成本未核提示)
    page("guide/gemini-advanced-check/", "Gemini Advanced/Google AI Pro下单前自查",
         "地区、家庭组、渠道与质保逐项核对后再下单。数卡星球整理。",
         tool_css + """
<label><input type="checkbox"> 账号地区与订阅地区一致</label>
<label><input type="checkbox"> 家庭组规则看清（成员地区/年龄限制）</label>
<label><input type="checkbox"> 渠道写明（官网/iOS等）且质保30天</label>
<label><input type="checkbox"> 价格是今日价不是旧截图</label>
<div class="out" id="out"></div><script>
function c(){var n=document.querySelectorAll('input:checked').length;
out.textContent=n>=4?'四项齐全再下单页核最后一遍。':'还差 '+(4-n)+' 项，先核清再付。';}
document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>""" + foot, "../../")
    # 6 长尾:学生优惠资格(不代办)
    page("guide/student-discount-check/", "AI订阅学生优惠资格自查（不代办认证）",
         "只做资格信息自查：学校邮箱、在读证明、官方入口。数卡星球整理，不代办学生认证。",
         tool_css + """
<p>顺序：1. 看官方学生优惠页的资格原文；2. 备学校邮箱或在读证明；3. 只在官方入口提交；4. 认证失败找官方支持。</p>
<p>本站不代办学生认证、不出售认证服务。没有资格就按今日中位价选直充带质保，别买来路不明的学生号。</p>""" + foot, "../../")
    # 7 英文长尾
    page("en/chatgpt-plus-price/", "ChatGPT Plus price today: median direct top-up",
         "Daily median price for direct top-up with 30-day warranty, tracked by Shuka Planet.",
         tool_css + """
<p>Today (%s): direct top-up with warranty median <b>¥%s</b> across %d listings. Operator's own Plus: ¥122, 30-day warranty (disclosed).</p>
<p>Compare like with like: warranty length and delivery type matter more than the lowest headline price. Prefer official payment when available. Never send verification codes to any seller.</p>
<p><a href="../../">shukaplanet.com</a> · <a href="../">English index</a></p>""" % (date_str, med, st["warr_n"]), "../../")
    # 8 英文长尾2
    page("en/ai-subscription-warranty/", "AI subscription warranty explained: 30 days vs first login",
         "Why warranty length changes the real price of AI subscriptions. By Shuka Planet.",
         tool_css + """
<table><tr><th>Warranty</th><th>What it means</th></tr>
<tr><td>First login only</td><td>Cheapest, no cover if subscription drops</td></tr>
<tr><td>30 days</td><td>Covered for the full month per seller rules</td></tr></table>
<p>Daily median (direct top-up with warranty): ¥%s on %s. Disclosure: operator sells direct top-up. Prefer official payment.</p>""" % (med, date_str), "../../")
    # 9 数据页:今日中位价
    page("tools/median-price-today/", "今日AI订阅中位价：直充带质保/裸低价/成品号",
         "每日更新三类报价中位价与样本数，定价坐标一页看清。数卡星球整理。",
         tool_css + """
<table><tr><th>类型</th><th>样本</th><th>中位价</th></tr>
<tr><td>直充带质保</td><td>%d条</td><td>¥%s</td></tr>
<tr><td>裸低价（其余）</td><td>%d条</td><td>¥%s</td></tr>
<tr><td>成品号</td><td>%d条</td><td>¥%s</td></tr></table>
<p>数据日期 %s，每日构建自动更新。机器可读版：<a href="../../api/median.json">api/median.json</a>、<a href="../../prices.csv">prices.csv</a>。</p>"""
         % (st["warr_n"], med, st["bare_n"], st["bare_med"], st["fin_n"], st["fin_med"], date_str) + foot, "../../")
    # 10 数据:median.json
    write("api/median.json", json.dumps({
        "date": date_str, "source": "shukaplanet.com daily tracker",
        "direct_warranty": {"n": st["warr_n"], "median_cny": med, "lo": st["warr_lo"], "hi": st["warr_hi"]},
        "bare": {"n": st["bare_n"], "median_cny": st["bare_med"]},
        "finished_account": {"n": st["fin_n"], "median_cny": st["fin_med"]},
        "own_disclosed": {"Plus": 122, "Go": 37, "Gemini": 117, "YouTube": 85, "warranty_days": 30},
    }, ensure_ascii=False, indent=2) + "\n")
    # 11 数据:价格带CSV
    bands = [("direct_warranty", st["warr_n"], med), ("bare", st["bare_n"], st["bare_med"]),
             ("finished_account", st["fin_n"], st["fin_med"])]
    write("data/price_bands.csv", "date,type,n,median_cny\n" + "".join(
        "%s,%s,%s,%s\n" % (date_str, t, n, m) for t, n, m in bands))
    # 12 脚本:长尾页索引生成
    write("examples/seo_longtail_index.py",
          '#!/usr/bin/env python3\n"""列出站内长尾/工具页URL供IndexNow推送与内链检查。用法: python3 examples/seo_longtail_index.py"""\n'
          'import os\nbase=os.path.join(os.path.dirname(__file__),"..")\nurls=[]\n'
          'for d in ("guide","tools","en","faq","handbook"):\n'
          ' p=os.path.join(base,d)\n'
          ' if os.path.isdir(p):\n'
          '  for name in sorted(os.listdir(p)):\n'
          '   if os.path.isfile(os.path.join(p,name,"index.html")):\n'
          '    urls.append("https://shukaplanet.com/%s/%s/"%(d,name))\n'
          'print("\\n".join(urls)); print("total",len(urls))\n')
    # 13 文档:关键词地图(结构,正文等Gemini)
    write("docs/seo-keyword-map.md",
          "# SEO长尾关键词地图（结构表，正文等Gemini Markdown）\n\n"
          "|意图|落地页|状态|\n|---|---|---|\n"
          "|Plus多少钱/值不值得|guide/chatgpt-plus-worth-it + 首页报价|已上线结构页|\n"
          "|绑卡报错|guide/error-* 逐码页|已上线|\n"
          "|续费失败|guide/renewal-failed|已上线|\n"
          "|Claude还是Plus|guide/claude-pro-vs-plus|已上线结构页|\n"
          "|Gemini地区/家庭组|guide/gemini-region + gemini-advanced-check|已上线|\n"
          "|学生优惠|guide/student-discount-check|已上线(不代办)|\n"
          "|中位价/今日价|tools/median-price-today + api/median.json|已上线|\n"
          "|英文价|en/chatgpt-plus-price|已上线|\n\n"
          "规则：每页只答一个意图；署名数卡星球；不堆词、不灌水；创作长文等Gemini。\n")
    # 14 脚本:IndexNow清单
    write("examples/indexnow_list.py",
          '#!/usr/bin/env python3\n"""生成IndexNow待推URL清单(读sitemap.xml,只打印不发送)。"""\n'
          'import os,re\np=os.path.join(os.path.dirname(__file__),"..","sitemap.xml")\n'
          'urls=re.findall(r"<loc>([^<]+)</loc>",open(p,encoding="utf-8").read())\n'
          'print("\\n".join(urls)); print("total",len(urls))\n')
    # 15 文档:落地页检查表
    write("docs/landing-page-checklist.md",
          "# 承接页上线检查表（保账号）\n\n"
          "- [ ] 数字来自当日报价，标日期与样本数\n"
          "- [ ] 自营披露：站长自营+质保30天\n"
          "- [ ] 能官方付款优先官方；验证码不发商家\n"
          "- [ ] 无VPN/接码/黑卡/成品号推销\n"
          "- [ ] 署名数卡星球，不留违规联系方式\n"
          "- [ ] 创作长文等Gemini Markdown，结构页不冒充原创长文\n"
          "- [ ] sitemap收录+IndexNow推送+curl 200\n")
