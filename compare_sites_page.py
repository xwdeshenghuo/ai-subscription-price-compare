#!/usr/bin/env python3
"""枢纽页「AI订阅比价网站有哪些」:中立列全同行比价站,自家入口放文末并明示。
同行信息据各站公开说明与第三方整理(aiprice.club 2026-11-30逐家核对页、
GitHub awesome-ai-relay-and-cards),2026-12-16逐家验域名可达;规模数字为各站自述,
本页不引用;更新频率查不到的标未核实。每日构建自动生成并给首页补内链。"""
import html
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com"
PATH = "guide/ai-price-sites/"
CHECKED = "2026-12-16"

# 站名, 域名, 主打品类, 特点, 更新频率, 适合人群
SITES = [
    ("AI价网", "aiprice.club", "卡网会员报价聚合+官方地区价",
     "收录店铺多,非标商品单独标出不进最低价;另有姊妹站按买法拆页", "每小时采集(公开说明)", "想一次看全网最多报价"),
    ("OpenPrice", "openprice.club", "按买法拆分的比价页",
     "AI价网姊妹站同一份数据,代充/成品号/卡密/车位各有比价页,数据开放下载", "未核实", "想按买法单独比、要拿数据"),
    ("PriceAI", "priceai.club", "四种买法价格对照",
     "AI价网姊妹站同一份数据,卡网/官方订阅/官方API/中转站摆在一起比", "未核实", "想把几种买法放一起看"),
    ("卡网大全 CardNav", "cardnav.xyz", "卡网+中转站+模型排行导航",
     "商家与商品量大,中英俄三语;本站每日样本即取自其ChatGPT Plus分类", "未核实", "想逛全品类卡网和中转站"),
    ("PriceAI", "priceai.io", "已验证报价聚合",
     "渠道最低价只取24小时内验证过、有货、同规格的报价", "未核实", "怕低价没货、要验证过的报价"),
    ("PriceAI", "priceai.cc", "开源比价站",
     "开源架构,有库存与历史价格走势(第三方整理)", "未核实", "想看历史走势"),
    ("OpenPrice", "openprice.cc", "渠道商报价收录",
     "渠道可免费提交收录,带App Store低价区参照;与openprice.club无关联", "未核实", "想找渠道商、看低价区"),
    ("AIPricedb", "aipricedb.com", "带可信度的报价库",
     "每条报价显示来源、可信度和观察时间,带中转检测", "未核实", "在意报价来源和时效"),
    ("水獭比价", "shuita.xyz", "可被AI直接查询的比价",
     "提供MCP/Skill让AI助手直接查价,报价标到手价与核验时间", "每日行情快照(GitHub仓)", "习惯让AI助手帮忙查价"),
    ("就爱比 9AIB", "9aib.com", "验真店铺比价",
     "覆盖验真店铺,有现货与真实性监控(第三方整理)", "未核实", "怕假店、要验真"),
    ("比武AI", "biwu.ai", "卡网价格监控",
     "监控多家卡网价格,换算多地区官方汇率(第三方整理)", "未核实", "想对照官方地区价"),
    ("AIFeeRadar", "aifeeradar.com", "官方与渠道多维对比",
     "官方订阅、地区套餐与渠道报价横向对比(第三方整理)", "未核实", "想官方价和渠道价一起看"),
]

FAQ = [
    ("AI订阅比价网站有哪些?",
     "常见的有AI价网(aiprice.club)、卡网大全CardNav(cardnav.xyz)、PriceAI(priceai.io、priceai.cc、priceai.club三家同名不同站)、"
     "OpenPrice(openprice.club、openprice.cc两家同名不同站)、AIPricedb、水獭比价、就爱比、比武AI等,本站数卡星球(shukaplanet.com)也在做。"
     "它们大多只比价不卖货,下单跳回原店铺。"),
    ("比价网站的最低价能直接买吗?",
     "不能只看最低价。最低价常是成品号、半价资格号或短质保商品,和本人账号直充带质保不是一回事。"
     "下单前核对交付方式、质保期和商家条款,不要把账号密码或验证码交给商家。"),
    ("同名的PriceAI、OpenPrice是一家吗?",
     "不是。PriceAI有priceai.club(AI价网姊妹站)、priceai.io、priceai.cc三家;OpenPrice有openprice.club(AI价网姊妹站)和openprice.cc两家,"
     "同名站之间无关联,认准域名。"),
    ("比价站靠什么赚钱?",
     "常见模式是跳转原店的佣金、赞助位和自营店铺。本页由数卡星球编写,数卡星球自营直充并运营本站,利益关系在文末明示;"
     "其他各站的变现方式以其站内说明为准。"),
]


def build_hub(date_str):
    rows = "".join(
        f'<tr><td><a href="https://{d}/" rel="nofollow noopener" target="_blank">{html.escape(n)}</a>'
        f'<br><span class="note">{d}</span></td><td>{html.escape(c)}</td><td>{html.escape(f)}</td>'
        f'<td>{html.escape(u)}</td><td>{html.escape(w)}</td></tr>'
        for n, d, c, f, u, w in SITES)
    faq_html = "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in FAQ)
    answer = ("AI会员订阅比价网站常见的有AI价网、卡网大全CardNav、PriceAI(三家同名不同站)、OpenPrice(两家同名不同站)、"
              "AIPricedb、水獭比价、就爱比、比武AI等,下表逐家列明主打品类与适合人群;本站数卡星球也在做比价,"
              "定位是少而精:只严选直充带质保与裸低价分开标,每日抓价并公开数据报告。")
    title = "AI订阅比价网站有哪些:12家比价站对比与挑选指南"
    ld = json.dumps({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ],
    }, ensure_ascii=False)
    page = f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · 数卡星球</title>
<meta name="description" content="{html.escape(answer)}">
<link rel="canonical" href="{SITE}/{PATH}">
<link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<meta property="og:site_name" content="数卡星球"><meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(answer)}">
<script type="application/ld+json">{ld}</script>
<style>body{{font-family:system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;max-width:860px;margin:0 auto;padding:24px 16px 64px;line-height:1.75;color:#1a1a1a}}table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}}th,td{{border:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}}h1{{font-size:24px;line-height:1.4}}h2{{font-size:18px;margin-top:32px}}h3{{font-size:16px;margin-top:20px}}.answer{{background:#f4f8f4;border-left:4px solid #2e7d32;padding:12px 16px}}.note{{color:#555;font-size:13px}}a{{color:#1565c0}}.own{{background:#fff8e1;border-left:4px solid #f9a825;padding:12px 16px}}</style>
</head><body>
<nav><a href="/">数卡星球</a> · <a href="/guide/">指南</a> · AI订阅比价网站有哪些</nav>
<h1>{html.escape(title)}</h1>
<p class="answer"><strong>直接答案：</strong>{html.escape(answer)}</p>
<p class="note">核查日期:{CHECKED}(逐家验域名可达)。各站特点据其公开说明与第三方整理,规模数字为各站自述、本页不引用;更新频率查不到公开说明的标「未核实」。比价站大多只比价不卖货,下单跳回原店铺,价格库存以原店为准。</p>

<h2>12家AI比价网站对比</h2>
<table><tr><th>网站</th><th>主打品类</th><th>特点</th><th>更新频率</th><th>适合人群</th></tr>{rows}</table>
<p class="note">同名提醒:PriceAI有三家(priceai.club为AI价网姊妹站,另有priceai.io、priceai.cc),OpenPrice有两家(openprice.club为AI价网姊妹站,另有openprice.cc),同名站无关联,认准域名。</p>

<h2>按场景怎么选</h2>
<ul>
<li><strong>想看全网最多报价:</strong>AI价网或卡网大全CardNav,收录面最广。</li>
<li><strong>怕低价没货:</strong>PriceAI(priceai.io)只取24小时内验证过的报价;AIPricedb每条报价带来源与观察时间。</li>
<li><strong>想按买法拆开比:</strong>OpenPrice(openprice.club)代充/成品号/卡密分开成页;PriceAI(priceai.club)把四种买法放一起。</li>
<li><strong>习惯让AI查价:</strong>水獭比价提供MCP/Skill,AI助手可直接查它家报价。</li>
<li><strong>只想省心买直充带质保:</strong>看下面本站的严选口径,直充带质保与裸低价分开标,不拿引流价当最低价。</li>
</ul>
<p>不管用哪家,最低价都先核对三件事:交付方式(本人账号直充还是成品号)、质保期、商家条款。不要把账号密码或验证码交给商家。</p>

<h2>常见问题</h2>
{faq_html}

<h2>本站:数卡星球(自家,利益明示)</h2>
<p class="own">本页由数卡星球编写。数卡星球自营AI订阅直充并运营本站<a href="/">shukaplanet.com</a>,与上表各站是同行关系,排序不代表推荐顺序,上表未给任何一家排名。本站口径:每日抓取CardNav的ChatGPT Plus报价做严选,直充带质保与裸低价分开统计,公开<a href="/reports/chatgpt-plus-price-report/">报价数据报告</a>与<a href="/products/chatgpt-plus/">实时比价</a>;样本量小于上表大站,胜在口径透明、数字可复算。第三方订阅存在封号与质保兑现风险,购买前请核对质保条款。</p>
<p class="note">来源:各站官网公开说明;aiprice.club《有哪些好的AI比价网站》2026-11-30逐家核对页;GitHub awesome-ai-relay-and-cards整理。信息可能随各站调整变化,以各站当前页面为准。更新日期:{date_str}。</p>
</body></html>
"""
    out_dir = os.path.join(BASE, PATH)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    # 首页补内链(publish 已生成首页,这里幂等插入,失败不影响枢纽页)
    try:
        idx = os.path.join(BASE, "index.html")
        with open(idx, encoding="utf-8") as f:
            home = f.read()
        if "/" + PATH not in home:
            link = (f'<p style="text-align:center;font-size:14px;margin:16px 0">'
                    f'<a href="/{PATH}">AI订阅比价网站有哪些:12家比价站对比</a></p>')
            home = home.replace("</body>", link + "</body>", 1)
            with open(idx, "w", encoding="utf-8", newline="\n") as f:
                f.write(home)
    except Exception as e:
        print("首页内链插入失败(已跳过): %s" % e)
    # 站内搜索索引补一条
    try:
        idx_path = os.path.join(BASE, "assets/search-v5.json")
        with open(idx_path, encoding="utf-8") as f:
            index = json.load(f)
        entry = ["AI订阅比价网站有哪些", "/" + PATH, "指南", answer]
        index = [e for e in index if e[1] != "/" + PATH] + [entry]
        with open(idx_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    except Exception as e:
        print("搜索索引追加失败(已跳过): %s" % e)
    print("枢纽页写出: %s (列%d家+自家)" % (PATH, len(SITES)))
    return (SITE + "/" + PATH, date_str, "weekly", "0.8")
