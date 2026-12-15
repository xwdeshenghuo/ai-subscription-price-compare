#!/usr/bin/env python3
"""推广矩阵第五批(2026-12-13):可做36条中不需站长登录项。
站内页:#50续费提醒 #85友链 #106长尾枢纽 #150报错图库(示意非截图)
脚本/文档:#99 #101/#185 #102/#186 #160 #176 #177/#182/#187 #179 #181 #183 #188 #189
创作类不自写;数字来自当日真实报价。由 extras_pages.build_extras 调用。
"""
import json

SITE = "https://shukaplanet.com/"


def build_batch5(page, write, st, kept, date_str, esc, errors, tool_css):
    med = st["warr_med"]

    # ---- #50 续费提醒订阅(本地生成,不收集邮箱) ----
    page("tools/renewal-reminder/", "ChatGPT Plus 续费提醒：到期前提醒自己",
         "填订阅到期日，本地生成日历提醒文件并给出 TG 频道入口，不收集邮箱不上传。数卡星球整理。",
         tool_css + """
<p>本站不收集你的邮箱。填到期日，生成提前 3 天的日历提醒（.ics）导入手机日历；也可以关注 TG 频道看每日行情，续费前对照中位价。</p>
<label>订阅到期日</label><input id="d" type="date">
<label>提前几天提醒</label><input id="n" type="number" value="3" min="0" max="30">
<div class="out" id="out">选日期后点下面按钮。</div>
<button id="dl">下载日历提醒 .ics</button>
<p>今日直充带质保中位价 ¥__MED__（__DATE__），站长自营 Plus ¥122、质保 30 天。行情日报：<a href="https://t.me/wzrjjl">TG @wzrjjl</a>；报价见<a href="../../#quotes">严选报价</a>。整理：数卡星球。</p>
<script>
dl.onclick=function(){if(!d.value){out.textContent='先选到期日';return;}
var end=new Date(d.value+'T09:00:00');var rem=new Date(end-(+n.value||0)*864e5);
function f(x){return x.toISOString().replace(/[-:]/g,'').split('.')[0]+'Z';}
var ics=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//shukaplanet//renewal//CN','BEGIN:VEVENT',
'UID:renew-'+d.value+'@shukaplanet.com','DTSTAMP:'+f(new Date()),'DTSTART:'+f(rem),
'SUMMARY:AI订阅快到期（到期日 '+d.value+'）续费前对照数卡星球中位价',
'DESCRIPTION:行情 https://shukaplanet.com/ TG @wzrjjl','END:VEVENT','END:VCALENDAR'].join('\\r\\n');
var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([ics],{type:'text/calendar'}));
a.download='renewal-reminder.ics';a.click();out.textContent='已生成，导入手机日历即可。';};
</script>""".replace("__MED__", str(med)).replace("__DATE__", date_str), "../../")

    # ---- #85 友情链接/互链申请页(只列自有资产,不编造合作方) ----
    page("links/", "友情链接与互链申请｜数卡星球",
         "数卡星球自有入口与同类站长互链申请说明：只互链真实运营的 AI 工具/订阅相关站点，不刷链不买链。",
         tool_css + """
<h2>本站自有入口</h2>
<ul>
<li><a href="../">数卡星球官网</a>：AI 订阅比价与排障，数据每日更新</li>
<li><a href="https://t.me/wzrjjl">TG 频道 @wzrjjl</a>：每日行情日报</li>
<li><a href="https://xwdeshenghuo.github.io/ai-subscription-buying-guide/">旧指南站</a>（已收录，导流新站）</li>
<li><a href="../api/prices.json">公开查价 API</a> / <a href="../prices.csv">价格 CSV</a> / <a href="../feed.xml">RSS</a>：引用请署名「数卡星球」</li>
</ul>
<h2>互链申请</h2>
<p>同类 AI 工具导航、订阅排障、开发者工具站可申请互链：站点须真实运营、内容与 AI 工具相关、无违规导流。把你的站名、网址、一句话简介发到 TG 频道置顶帖下或店内客服，核实后上链；本站不买链、不刷链、不互链采集站。整理：数卡星球。</p>
""", "../")

    # ---- #106 SEO 长尾枢纽页(内链矩阵) ----
    links = [
        ("guide/error-codes/", "付款报错词典"), ("guide/error-gallery/", "报错对照图库"),
        ("guide/error-payment-not-approved/", "付款未获批准排障"),
        ("guide/plus-pro-go/", "Plus/Pro/Go 区别"), ("guide/claude-risk/", "Claude 风控排查"),
        ("guide/gemini-region/", "Gemini 地区规则"), ("guide/billing-address/", "账单地址格式"),
        ("guide/price-history/", "价格历史与中位价指数"), ("guide/other-ai-subscriptions/", "Cursor 等订阅注意"),
        ("faq/", "常见问答"), ("handbook/", "避坑手册"),
        ("tools/region-price/", "地区价计算器"), ("tools/cost-calculator/", "汇率税费计算器"),
        ("tools/direct-vs-account/", "直充 vs 成品号"), ("tools/annual-cost/", "年化成本计算器"),
        ("tools/renewal-calendar/", "续费日历"), ("tools/renewal-reminder/", "续费提醒"),
        ("tools/split-calculator/", "分摊计算器"), ("tools/payment-matcher/", "支付方式匹配器"),
        ("tools/region-selector/", "地区选择器"), ("tools/stock-monitor/", "库存监控"),
        ("tools/poster/", "行情海报生成器"), ("tools/currency-converter/", "多币种换算"),
        ("tools/subscription-list/", "订阅清单 CSV"), ("tools/expiry-reminder/", "到期提醒"),
        ("tools/eligibility-checklist/", "充值前自查清单"),
    ]
    items = "".join('<li><a href="../%s">%s</a></li>' % (u, t) for u, t in links)
    page("guide/", "AI 订阅排障与工具全索引｜数卡星球",
         "ChatGPT Plus 绑卡报错、地区价、直充与成品号、续费提醒等排障指南与免费工具全索引，数据每日更新。",
         tool_css + "<p>今日直充带质保中位价 ¥%s（%s，%d 条样本）。下面是本站全部排障指南与工具，点开即用，不用注册。</p><ul>%s</ul>"
         "<p>完整报价见<a href=\"../#quotes\">严选报价</a>。整理：数卡星球。</p>"
         % (med, date_str, st["warr_n"], items), "../")

    # ---- #150 报错对照图库(文字示意卡,明示非真实截图) ----
    cards = "".join(
        '<div class="out"><b>%s</b><br>%s</div>' % (esc(e), esc(x)) for e, x in errors)
    page("guide/error-gallery/", "ChatGPT 付款报错对照图库：看到这句先查什么",
         "常见付款报错原文与排查要点对照卡。文字示意、非真实截图，避免误导。数卡星球整理。",
         tool_css + "<p>下面是报错原文的<b>文字示意卡</b>（不是真实截图）：你在付款页看到哪句，就按卡片要点查。逐条详解见<a href=\"../error-codes/\">报错词典</a>。</p>"
         + cards +
         "<p>付不了可选直充到自己账号，今日直充带质保中位价 ¥%s（%s），见<a href=\"../../#quotes\">严选报价</a>。整理：数卡星球。</p>"
         % (med, date_str), "../../")


def build_batch5_docs(write, st, date_str, kept):
    # ---- #101/#185 客服话术(问来源归因,店内不引流) + FAQ自动回复草稿 ----
    write("docs/customer-service-faq.md", """# 客服话术与 FAQ 回复草稿（#101/#185，2026-12-13）

红线：16688 店内禁止引流外站，话术里不放独立站/TG 链接；只问来源做归因。

## 问来源（成交后一句）
- 亲，方便问下你是从哪看到我们店的吗？比价站 / 搜索店名 / 朋友推荐 / 其他，回复一个就行，帮我们改进。

## 常见问答草稿（人工确认后发送，不自动群发）
- 质保：直充带质保 30 天，订阅中途掉了联系客服，按规则原号处理；先别自己反复登录重试。
- 交付：下单后按订单说明提供账号邮箱（不要发密码），充到你自己账号。
- 发票：个人卖家暂开不了增值税发票，如实说明，不承诺代开。
- 掉订阅排查：先确认登录的是下单账号、订阅页状态，再截图发客服。
- 续费：到期前 3 天可联系客服续同号，价格以下单时店内价为准。
""")
    write("examples/faq_replies.json", json.dumps({
        "source": "数卡星球客服草稿，人工确认后发送；店内不引流外站",
        "replies": {
            "问来源": "亲，方便问下你是从哪看到我们店的吗？比价站/搜索店名/朋友推荐/其他，回复一个就行。",
            "质保": "直充带质保30天，订阅中途掉了联系客服按规则原号处理，先别反复重试登录。",
            "交付": "按订单说明提供账号邮箱即可，不要发密码，充到你自己账号。",
            "发票": "个人卖家暂开不了增值税发票，抱歉；需要发票请下单前确认。",
            "续费": "到期前3天可联系客服续同号，价格以下单时店内价为准。",
        }}, ensure_ascii=False, indent=2) + "\n")

    # ---- #102/#186 老客到期提醒脚本 ----
    write("examples/renewal_reminders.py", '''#!/usr/bin/env python3
"""老客到期提醒(#102/#186):读本地 renewals.csv(code,expiry),打印7天内到期。
只打印不自动发消息;发送由站长/客服人工确认。示例数据见同目录 renewals.example.csv。
用法: python3 renewal_reminders.py [renewals.csv] [天数]
"""
import csv, os, sys
from datetime import date, timedelta

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "renewals.csv")
days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
if not os.path.exists(path):
    print("没有 %s,先按 renewals.example.csv 建本地台账(不入库含个人信息)" % path); raise SystemExit(0)
today = date.today()
with open(path, encoding="utf-8") as f:
    for row in csv.DictReader(f):
        exp = date.fromisoformat(row["expiry"].strip())
        left = (exp - today).days
        if 0 <= left <= days:
            print("%s 到期 %s,还剩 %d 天 -> 人工发续费提醒" % (row["code"], exp, left))
print("检查完成(只打印,未发送任何消息)")
''')
    write("examples/renewals.example.csv", "code,expiry\nC002,2026-12-25\nC003,2026-12-27\n")

    # ---- #160 Google Sheets 公开表导入包(发布待站长登录) ----
    rows = ["shop,title,price_cny,platform,url"]
    for it in kept:
        def q(v):
            return '"' + str(v or "").replace('"', '""') + '"'
        rows.append(",".join([q(it.get("shop")), q(it.get("title")),
                              str(it.get("price") or ""), q(it.get("platform")), q(it.get("url"))]))
    write("data/sheets_import.csv", "\n".join(rows) + "\n")
    write("docs/google-sheets-pack.md", """# Google Sheets 公开表导入包（#160，2026-12-13 已备）

- 数据：data/sheets_import.csv（每日构建随真实报价更新，%s 共 %d 条展示报价）
- 发布步骤（待站长登录 Google 后一次）：新建 Sheets -> 文件/导入 -> 上传该 CSV ->
  共享设为「知道链接的人可查看」-> 标题写「数卡星球 AI订阅报价（每日更新）」->
  首行上方注明来源 shukaplanet.com 与更新日期。
- 注意：公开表只放公开报价，不放成本/客户信息。
""" % (date_str, len(kept)))

    # ---- #176 多源健康检查 / #177/#182/#187 价格异常与库存报警 ----
    write("examples/source_health.py", '''#!/usr/bin/env python3
"""多源价格健康检查(#176):核本站API/CSV/RSS可用且中位价一致,为扩第二数据源做地基。
用法: python3 source_health.py
"""
import json, urllib.request
UA = {"User-Agent": "shukaplanet-source-health/1.0"}
def get(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read()
for u in ["https://shukaplanet.com/api/stats.json", "https://shukaplanet.com/api/prices.json",
          "https://shukaplanet.com/prices.csv", "https://shukaplanet.com/feed.xml"]:
    code, body = get(u)
    print(code, u, len(body), "bytes")
stats = json.loads(get("https://shukaplanet.com/api/stats.json")[1])
print("直充带质保", stats["direct_warranty"]["count"], "条,中位价", stats["direct_warranty"]["median_cny"])
print("扩源原则:新源先只读对照一周,中位价偏差>5%不并入,防脏数据污染定价。")
''')
    write("examples/price_alerts.py", '''#!/usr/bin/env python3
"""异常低价/竞品偏离/库存低位报警(#177/#182/#187):读本站公开API,只打印不自动改价。
用法: python3 price_alerts.py
"""
import json, statistics, urllib.request
UA = {"User-Agent": "shukaplanet-price-alerts/1.0"}
def get(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)
stats = get("https://shukaplanet.com/api/stats.json")["direct_warranty"]
med, n = stats["median_cny"], stats["count"]
print("直充带质保 %d 条中位价 ¥%s" % (n, med))
if n < 5:
    print("报警:带质保样本<5条,中位价不可靠,先查抓取")
items = get("https://shukaplanet.com/api/prices.json")["items"]
low = [i for i in items if i.get("price") and float(i["price"]) < med * 0.75]
print("低于中位价75%%的报价 %d 条(疑裸低价/高风险,展示时已标注模式,不跟价)" % len(low))
for i in low[:5]:
    print(" -", i.get("shop"), i.get("price"), (i.get("title") or "")[:40])
print("自营¥122与中位价偏离 %.1f%%(定价原则:行业中位数,偏离>5%%才议调价)" % ((122-med)/med*100))
''')

    # ---- #179 数据仓自动更新(默认dry-run) / #189 站点备份 ----
    write("examples/auto_commit_data.py", '''#!/usr/bin/env python3
"""GitHub数据仓自动更新(#179):默认dry-run只看状态,--apply才commit+push数据文件。
GitHub Actions workflow因授权无workflow scope暂不可用,本地/cron跑本脚本替代。
用法: python3 auto_commit_data.py [--apply]
"""
import subprocess, sys, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def run(*a):
    print("+", " ".join(a)); return subprocess.run(a, cwd=root, text=True, capture_output=True)
print(run("git", "status", "--short").stdout)
if "--apply" not in sys.argv:
    print("dry-run:未提交。加 --apply 才提交 prices.json/prices.csv/data/snapshots/api")
    raise SystemExit(0)
run("git", "add", "prices.json", "prices.csv", "data/snapshots", "api", "feed.xml", "sitemap.xml")
print(run("git", "commit", "-m", "data: daily price snapshot").stdout)
print(run("git", "push").stdout)
''')
    write("examples/backup_site.py", '''#!/usr/bin/env python3
"""站点自动备份(#189):打包站内源文件到 backup/site-YYYYMMDD.zip(排除node_modules/.git)。
用法: python3 backup_site.py
"""
import os, zipfile
from datetime import date
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, "backup", "site-%s.zip" % date.today().strftime("%Y%m%d"))
os.makedirs(os.path.dirname(out), exist_ok=True)
skip = {"node_modules", ".git", "backup", "site-screenshots-2026-12-09"}
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in skip]
        for fn in fns:
            p = os.path.join(dp, fn); z.write(p, os.path.relpath(p, root)); n += 1
print("备份完成", out, n, "个文件", os.path.getsize(out), "bytes")
''')

    # ---- #181 长尾草稿生成(人工审后才发) / #183 品牌词巡检 / #188 周报汇总 ----
    write("examples/draft_longtail.py", '''#!/usr/bin/env python3
"""长尾页草稿自动生成(#181):只生成草稿到 drafts/,人工/Gemini审过才发布,不灌水。
用法: python3 draft_longtail.py "报错原文" slug
"""
import os, sys
err = sys.argv[1] if len(sys.argv) > 1 else "Your card was declined."
slug = sys.argv[2] if len(sys.argv) > 2 else "card-declined"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(root, "drafts"), exist_ok=True)
p = os.path.join(root, "drafts", "error-%s.md" % slug)
with open(p, "w", encoding="utf-8") as f:
    f.write("# ChatGPT 报错「%s」是什么意思\\n\\n> 草稿:待人工/Gemini审,数字发布前用当日中位价核对。\\n\\n"
            "## 先查什么\\n- 发卡行境外线上支付与3DS\\n- 账单地址与账号地区\\n- 不要短时间反复重试\\n" % err)
print("草稿已生成(未发布):", p)
''')
    write("examples/brand_rank_check.py", '''#!/usr/bin/env python3
"""品牌词排名巡检(#183):查Bing搜「数卡星球」前几条是否含自有店/站,只读不刷量。
用法: python3 brand_rank_check.py
"""
import re, urllib.parse, urllib.request
q = urllib.parse.quote("数卡星球")
req = urllib.request.Request("https://www.bing.com/search?q=" + q,
                             headers={"User-Agent": "Mozilla/5.0 shukaplanet-brand-check"})
html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
for kw in ["16688.com.cn/shop/S833876", "shukaplanet.com", "ai-subscription-buying-guide"]:
    print(kw, "命中" if kw in html else "未出现在首屏HTML")
print("注:搜索引擎HTML结构会变,未命中先人工复核,不据此改站。")
''')
    write("examples/weekly_report.py", '''#!/usr/bin/env python3
"""周报数据自动汇总(#188):读data/snapshots每日快照,汇总样本数与价格区间。
用法: python3 weekly_report.py
"""
import glob, json, os, statistics
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(glob.glob(os.path.join(root, "data", "snapshots", "*.json")))[-7:]
if not files:
    print("暂无快照"); raise SystemExit(0)
for p in files:
    d = json.load(open(p, encoding="utf-8"))
    prices = [float(i["price"]) for i in d["items"] if i.get("price")]
    print(os.path.basename(p), len(prices), "条,中位价 ¥%.2f,区间 ¥%s-%s"
          % (statistics.median(prices), min(prices), max(prices)))
print("周报口径:只报真实抓取数;订单/询单以 inquiry-registry 台账为准。")
''')

    # ---- #99 Umami 接入说明(账号待站长注册,代码已留开关) ----
    write("docs/umami-setup.md", """# 流量与点击统计接入（#99，2026-12-13 代码侧就绪）

配置在仓库根目录 analytics.json，二选一或都填，填完重新构建部署即生效：
- cloudflare_beacon_token：Cloudflare 后台 -> Web Analytics -> 添加 shukaplanet.com -> 复制 beacon token 填入。只统计页面访问与来源，免费、不弹窗。
- umami_website_id：Umami Cloud 建站（shukaplanet.com）后复制 Website ID 填入。
- 两者都留空：不加载任何外部统计脚本，不报错、不拖慢。

点击事件：全站已挂原生 JS 代码位，识别 16688 下单/店铺链接（order_click）与
t.me/wzrjjl 频道链接（tg_click），带页面路径。Cloudflare Web Analytics 不支持
自定义事件，点击数据经 Umami track 上报；未接入 Umami 前只进 window.dataLayer，
不发外部请求。想看哪页带单，Umami 必须接；只想看访客来源，Cloudflare 就够。
填入后验证：打开首页看对应后台实时访客 +1，点一次下单按钮看 Umami 事件。
在拿到 token/ID 前不冒充已接入、无访客数据不编造。
""")
