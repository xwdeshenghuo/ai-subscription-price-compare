#!/usr/bin/env python3
"""推广矩阵第八批(2026-12-13):不需登录12项。数字来自当日真实报价;自营价Plus122/Go37/Gemini117(iOS渠道,CardNav+模真真2026-12-13核实)/YouTube85。"""
def build_batch8(page, write, st, kept, date_str, esc, errors, tool_css):
    med=st["warr_med"]
    foot="<p>今日直充带质保中位价 ¥%s（%s）。站长自营：Plus ¥122、Go ¥37、Gemini ¥117、YouTube ¥85，质保30天。整理：数卡星球。能官方付款优先官方。</p>"%(med,date_str)
    page("tools/warranty-checker/","质保核对清单：下单前逐项打勾","把商家标题里的质保写法拆成清单：保多久、掉订阅怎么处理、充自己号还是成品号。数卡星球整理。",tool_css+"""
    <p>低价不等于同一种产品。把详情页对照下面逐项打勾，缺一项就先问客服再下单。</p>
    <label><input type="checkbox"> 质保时长写明（例：质保订阅30天）</label>
    <label><input type="checkbox"> 交付方式写明（充自己号 / 成品号 / 家庭组）</label>
    <label><input type="checkbox"> 掉订阅处理写明（补发 / 退款 / 不保）</label>
    <label><input type="checkbox"> 渠道写明（官网直充 / iOS渠道等）</label>
    <label><input type="checkbox"> 价格与库存是今日的，不是截图旧价</label>
    <div class="out" id="out"></div><script>
    function c(){var n=document.querySelectorAll('input:checked').length;out.textContent=n>=5?'五项齐全，可以下单页再核最后一遍。':'还差 '+(5-n)+' 项没确认，先问清再付。';}
    document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>"""+foot,"../../")
    page("tools/team-cost/","小团队AI订阅月费估算器","按人数和单价估算团队每月/每年订阅成本，对照今日中位价。数卡星球整理。",tool_css+"""
    <label>人数</label><input id="n" type="number" value="5" min="1">
    <label>每人月费（元，默认今日中位价）</label><input id="p" type="number" value="__MED__" step="0.01">
    <div class="out" id="out"></div><script>
    function c(){var m=(+n.value||0)*(+p.value||0);out.innerHTML='每月约 <b>¥'+m.toFixed(2)+'</b>，每年约 <b>¥'+(m*12).toFixed(2)+'</b>。';}
    document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>""".replace("__MED__",str(med))+foot,"../../")
    page("guide/renewal-failed/","AI订阅续费失败排查顺序","续费扣款失败先查余额、卡过期、自动续费开关和官方账单页，别连刷。数卡星球整理。",tool_css+"""
    <p>顺序：1. 看官方账单页的失败原因原文；2. 查卡余额与有效期；3. 查自动续费/订阅开关；4. 查发卡行境外线上交易开关；5. 等几小时再试一次，连刷会加重风控。仍失败保留账单截图找官方支持，验证码不要发给任何商家。</p>"""+foot,"../../")
    page("guide/price-median-explained/","中位价怎么看：为什么不只看最低价","最低价常对应保首登或无质保；中位价才是同档直充带质保的真实坐标。数卡星球整理。",tool_css+"""
    <p>同一套餐，保首登、保2天、保满30天是三种风险产品。把报价按交付方式和质保分组后取中位数，才是能下单的坐标；只看最低价会被无质保报价误导。本站每日按直充带质保/裸低价分组标注。</p>"""+foot,"../../")
    page("en/renewal-failed/","AI subscription renewal failed? Checklist","Check billing page reason, balance, card expiry and issuer settings before retrying. By Shuka Planet.",tool_css+"""
    <p>Read the exact failure reason on the official billing page first. Then check balance, card expiry, auto-renew setting, and issuer international online payments. Wait before retrying; repeated attempts trigger risk control. Never send verification codes to any seller.</p>
    <p>Daily tracker: <a href="../../">shukaplanet.com</a>. Disclosure: operator also sells direct top-up (Plus ¥122, 30-day warranty). Prefer official payment.</p>""","../../")
    page("tools/quote-compare/","两家报价对比计算器：价差与质保一起算","输入两家价格和质保天数，算每天成本再比。数卡星球整理。",tool_css+"""
    <label>A家价格（元）</label><input id="pa" type="number" value="122">
    <label>A家质保天数</label><input id="da" type="number" value="30">
    <label>B家价格（元）</label><input id="pb" type="number" value="95">
    <label>B家质保天数</label><input id="db" type="number" value="2">
    <div class="out" id="out"></div><script>
    function c(){var a=(+pa.value||0)/Math.max(1,+da.value||1),b=(+pb.value||0)/Math.max(1,+db.value||1);
    out.innerHTML='A家约 ¥'+a.toFixed(2)+'/天，B家约 ¥'+b.toFixed(2)+'/天。质保天数差很多时，便宜的那家未必划算。';}
    document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',c)});c();</script>"""+foot,"../../")
    # docs/scripts 6项
    write("docs/benchmark-mozhenzhen-roadmap.md","# 对标模真真路线（站长定版2026-12-13）\n\n模真真(mozhenzhen.com)是2-4年后导航站终局对标，不是现在照抄。现在免费能实现多少实现多少，300多承接位沉淀1-2年流量与用户。\n\n底层逻辑：1)先卖卡（一天100张赚600-1000、每月赚5000就很多；月500也认但不许开摆，今年目标10万，年30万是逼想办法的标准）2)当AI时代卖铲人 3)卖卡沉淀用户后升级逻辑。帮人避坑，终极卖铲。\n\n免费版骨架（已落地）：搜索/比价/质保分组/排障工具/指南/数据API/MCP/TG私域。缺：流量、口碑评价、商家认领、验真。顺序：卖卡现金流→承接位沉淀→商家认领与点击报告→口碑→再升级。\n")
    write("docs/merchant-claim-pack.md","# 商家认领/纠错包（备包，需站长确认后发布）\n\n商家可申请：更新介绍/品类/售后说明、纠正价格与质保写法。认领不影响客观排名，不卖排名。提交信息：店铺名、公开店铺链接、主营品类、质保规则原文、联系方式。审核：人工核对公开页面一致才改。\n")
    write("docs/priceai-submission-checklist.md","# PriceAI.cc提交清单（2026-12-13核价后）\n\n自营现价（CardNav刷新2小时前+模真真昨日查过，2026-12-13复核）：Plus ¥122、Go ¥37、Gemini ¥117（Gemini Google AI Pro 20刀 月卡，库存67）、YouTube ¥85。¥146为2026-12-09旧价，已降价/换SKU。\n\n提交前：1)核Gemini iOS渠道对接成本（旧成本口径¥139-140对应旧SKU，若成本未换每单亏约¥23-27，须站长核后台成本再放大推广）2)查PriceAI.cc历史申请是否在审（2026-11-09/11-16两店申请记录），在审不重复提交，优先16688后台「聚合比价网→供货管理」关联 3)手续费全店商家承担 4)标题平台+档位+交付+时长+质保。\n")
    write("docs/weekly-500-tracker.md","# 月赚500追踪表（模板）\n\n目标：月净500=每天2-3单（单均净6-9元，54-83单/月）；今年目标10万不许开摆。\n\n|周|访客|询单|订单|净利|来源承接位|备注|\n|---|---|---|---|---|---|---|\n| | | | | | |每单记来源 |\n")
    write("examples/check_own_prices.py","#!/usr/bin/env python3\n\"\"\"自营价自查:对照prices.json中位价,标记异常低价(防亏本放大)。用法: python3 examples/check_own_prices.py\"\"\"\nimport json,statistics,os\nOWN={'Plus':122,'Go':37,'Gemini':117,'YouTube':85} # 2026-12-13 CardNav/模真真核实\np=os.path.join(os.path.dirname(__file__),'..','prices.json')\ndata=json.load(open(p,encoding='utf-8'))\nitems=data if isinstance(data,list) else data.get('items',data.get('quotes',[]))\nprices=[float(i['price']) for i in items if i.get('price')]\nprint('样本',len(prices),'中位',round(statistics.median(prices),2) if prices else None)\nfor k,v in OWN.items(): print(k,v,'低于中位' if prices and v<statistics.median(prices) else '')\nprint('提醒:Gemini117须核对接成本,旧成本139-140则亏本,勿放大推广')\n")
    write("examples/merchant_click_report.py","#!/usr/bin/env python3\n\"\"\"商家点击报告生成器(读CSV:date,merchant,clicks,输出月汇总,不虚称订单)。\"\"\"\nimport csv,sys,collections\nc=collections.Counter()\nfor row in csv.DictReader(open(sys.argv[1],encoding='utf-8')) if len(sys.argv)>1 else []:\n c[row['merchant']]+=int(row['clicks'])\nfor k,v in c.most_common(): print(k,v)\nif not c: print('用法: merchant_click_report.py clicks.csv')\n")
