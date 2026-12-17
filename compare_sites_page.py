#!/usr/bin/env python3
"""Publish the independent comparison guide without editing the homepage."""
from report_page import publish_reader
from v5_site import DOMAIN as SITE, HERE as BASE, esc

PATH = "guide/ai-price-sites/"
CHECKED = "2026-12-16"

# 站点资料来自既有公开说明和文末列出的整理材料。每日构建不改变核查日期。
# 站名、域名、主要品类、特点、更新频率、适用场景。
SITES = [
    ("AI价网", "aiprice.club", "卡网会员报价与官方地区价",
     "标出非标商品，计算最低价时将其剔除。另有按购买方式整理的姊妹站。", "每小时采集（站方说明）", "集中查看多家报价"),
    ("OpenPrice", "openprice.club", "按购买方式分类",
     "与 AI价网共用数据，代充、成品号、卡密、车位分别成页，支持数据下载。", "未核实", "按交付方式比价或下载数据"),
    ("PriceAI", "priceai.club", "四种购买方式对照",
     "与 AI价网共用数据，可对比卡网、官方订阅、官方 API 和中转站。", "未核实", "比较不同使用方式的成本"),
    ("卡网大全 CardNav", "cardnav.xyz", "卡网、中转站与模型排行",
     "支持中文、英文和俄文。数卡星球每日从它的 ChatGPT Plus 分类采样。", "未核实", "查找多品类卡网和中转站"),
    ("PriceAI", "priceai.io", "近期验证的报价",
     "据站方说明，渠道最低价仅纳入 24 小时内验证、有货且规格相同的报价。", "未核实", "关注库存和报价时效"),
    ("PriceAI", "priceai.cc", "开源比价站",
     "据第三方整理，提供库存信息与历史价格走势。", "未核实", "查看历史价格"),
    ("OpenPrice", "openprice.cc", "渠道报价",
     "渠道商可免费提交报价，提供 App Store 低价区参照。与 openprice.club 是不同站点。", "未核实", "对照渠道价与地区价"),
    ("AIPricedb", "aipricedb.com", "报价来源与可信度",
     "展示每条报价的来源、可信度和观察时间，支持中转检测。", "未核实", "核对来源与采集时间"),
    ("水獭比价", "shuita.xyz", "AI 助手查价",
     "提供 MCP 和 Skill，便于 AI 助手查询到手价与核验时间。", "每日快照（GitHub 仓库）", "通过 AI 助手查价"),
    ("就爱比 9AIB", "9aib.com", "验真店铺比价",
     "据第三方整理，收录验真店铺并监控现货与真实性。", "未核实", "关注商家核验记录"),
    ("比武AI", "biwu.ai", "卡网价格监控",
     "据第三方整理，监控多家卡网价格并按汇率换算多个地区的官方价格。", "未核实", "比较不同地区的官方价格"),
    ("AIFeeRadar", "aifeeradar.com", "官方与渠道报价",
     "据第三方整理，横向展示官方订阅、地区套餐和渠道报价。", "未核实", "同时查看官方与渠道价格"),
]

FAQ = [
    ("AI 订阅比价网站有哪些？",
     "常见的有 AI价网、卡网大全 CardNav、PriceAI、OpenPrice、AIPricedb、水獭比价、就爱比和比武AI等。数卡星球也提供比价，同时经营自营店。多数比价站会将订单交给原店铺处理。"),
    ("能直接按最低价下单吗？",
     "低价可能对应成品号、半价资格号或短期质保。先确认交付到哪个账号、质保时间和商家条款，再比较相同条件下的价格。请勿向商家提供密码和验证码。"),
    ("同名的 PriceAI、OpenPrice 是一家吗？",
     "请按域名区分。PriceAI 有 priceai.club、priceai.io、priceai.cc 三个站点，OpenPrice 有 openprice.club 和 openprice.cc 两个站点。其中 priceai.club 与 openprice.club 是 AI价网的姊妹站。"),
    ("比价站靠什么赚钱？",
     "常见收入来自跳转佣金、赞助位和自营店铺。数卡星球通过自营成交与续费获得收入。其他站点的商业模式以其公开说明为准。"),
]


def build_hub(date_str):
    rows = "".join(
        f'''<tr><td><a href="https://{esc(domain)}/" rel="nofollow noopener noreferrer" target="_blank">{esc(name)}</a>
          <br><small>{esc(domain)}</small><br><small>更新频率 · {esc(frequency)}</small></td>
          <td><strong>{esc(category)}</strong><br>{esc(features)}<br><small>适合{esc(audience)}</small></td></tr>'''
        for name, domain, category, features, frequency, audience in SITES)
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in FAQ)
    title = "AI 订阅比价网站有哪些？"
    answer = ("想查多家店铺的报价，可以从 AI价网或卡网大全 CardNav 开始。"
              "更在意交付方式、库存或历史价格时，先看下表的收录规则。"
              "PriceAI 和 OpenPrice 都有同名站点，请核对域名。")
    body = f'''<h2>{len(SITES)} 家比价网站对照</h2>
      <p>按站点列出主要品类、使用场景和更新频率。没有公开频率说明的标为「未核实」。表格顺序不代表排名。</p>
      <table><thead><tr><th>网站与更新</th><th>主要品类与适用场景</th></tr></thead><tbody>{rows}</tbody></table>
      <p>priceai.club 和 openprice.club 与 AI价网共用数据，同一条报价可能出现在多个页面。比较时请核对原店铺和商品规格。</p>
      <h2>按需求挑选比价站</h2>
      <ul>
      <li><strong>想多看几家报价</strong>，可先浏览 AI价网或卡网大全 CardNav。</li>
      <li><strong>担心低价没货</strong>，可查看 priceai.io 的验证范围或 AIPricedb 的来源和观察时间。</li>
      <li><strong>想按购买方式比价</strong>，可在 openprice.club 按代充、成品号和卡密查找，或到 priceai.club 比较四种购买方式。</li>
      <li><strong>习惯让 AI 查价</strong>，可查看水獭比价提供的 MCP 和 Skill。</li>
      <li><strong>关注本人账号直充和质保</strong>，可在数卡星球对照<a href="/products/chatgpt-plus/">ChatGPT Plus 同类报价</a>。</li>
      </ul>
      <p>下单前请核对账号归属、质保期限和售后条款。以原店铺的实时库存和结算金额为准。</p>
      <h2>相关工具</h2>
      <p>找 Telegram 中文频道/群组，可看本站姊妹站的<a href="https://telegram-jisou-guide.pages.dev/bot-ranking.html" rel="noopener" target="_blank">5 个中文搜索机器人实测排行榜</a>（2026-12-16 同账号 10 词实测，含速度与广告侵入对比）。搜索结果混杂，下单/加群前自行核实。</p>
      <h2>常见问题</h2>{faq}
      <h2>利益披露</h2>
      <p>数卡星球撰写本指南，同时经营 AI 订阅自营店，与表中各站有同行关系。我们从自营成交和续费中获得收入。本站每日从 CardNav 采集 ChatGPT Plus 报价，并入自营台账后再筛选。样本覆盖有限，直充带质保与裸低价分开统计，详见<a href="/reports/chatgpt-plus-price-report/">报价数据报告</a>。</p>
      <p>第三方订阅可能出现账号受限或质保无法兑现的情况。域名可访问和商家已经履约是两项独立的信息，本站未逐单核验第三方服务。</p>
      <h2>资料来源</h2><p>资料来自各站公开说明、AI价网 2026 年 11 月 30 日的《有哪些好的 AI 比价网站》和 GitHub 上的 awesome-ai-relay-and-cards。各站规模数据为自行披露，本页未作排名。域名核查日期为 {CHECKED}，后续以各站最新说明为准。</p>'''
    graph = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
        for q, a in FAQ]}
    publish_reader(BASE, "/" + PATH, title, answer, f"核查于 {CHECKED}　·　数卡星球编辑整理",
                   body, active="/guide/", parent=("/guide/", "排障与工具"),
                   crumb="AI 订阅比价网站", graph=graph, search=("AI订阅比价网站有哪些", "指南"),
                   related=[("报价数据报告", "/reports/chatgpt-plus-price-report/"),
                            ("商家报价档案", "/merchants/"), ("来源与分类", "/support/#method")])
    return SITE + "/" + PATH, date_str, "weekly", "0.8"
