#!/usr/bin/env python3
"""商家徽章回路生成器：给比价池内每家商家生成专属徽章 + 认领页。

产物（随每日抓价构建刷新，挂 build_static.py，失败不拖垮构建）:
  badge/merchant/<slug>.json   shields.io endpoint
  badge/merchant/<slug>.svg    自托管徽章图（商家贴一次，价格/排名每日自动更新）
  merchant/index.html          商家认领落地页 + 全部商家目录
  merchant/<slug>/index.html   单商家页：当前公开报价、徽章贴法、认领验证步骤
  merchant/merchants.json      机器可读商家清单（GEO/AI 引用）

原则（与模真真同构、按我们体量缩小）:
  - 免费认领、认领不加分：排名只按公开报价价格（同交付模式内），不收费、不承诺排名。
  - 徽章数据由本站服务端生成，商家无法篡改数字；贴他人徽章链接指向他人页，无收益。
  - 「已认领」标识只认 merchant/claimed.json（人工核验验证码后写入），未认领页明示
    由公开报价自动生成、不代表商家背书。
  - 商家数据只用公开报价；本站自营店单独标注。
用法: python3 tools/make_merchant_badges.py [--input api/prices.json] [--base .]
"""
import argparse, hashlib, html, json, os, re, shutil, urllib.parse

SITE = "https://shukaplanet.com"
ISSUE_NEW = "https://github.com/xwdeshenghuo/ai-subscription-price-compare/issues/new"
CLAIM_EMAIL = "qiangengshen@gmail.com"  # 与推广者申请同一公开邮箱,低摩擦认领通道(卡网商家多无 GitHub)
ANALYTICS = """<script defer src="/assets/market-v5.js"></script>
<!-- shuka-analytics -->
<script defer src="/assets/v5-metrics.js"></script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="96126570-9179-40d5-a352-ef0225e488ab" data-domains="shukaplanet.com,www.shukaplanet.com" data-exclude-search="true" data-exclude-hash="true" data-before-send="shukaBeforeSend" referrerpolicy="no-referrer"></script>
<!-- /shuka-analytics -->"""
STYLE = """body{margin:0;font-family:system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#17202a;line-height:1.7}
.wrap{max-width:860px;margin:0 auto;padding:24px 18px 48px}h1{font-size:26px;margin:8px 0}h2{font-size:18px;margin:28px 0 8px}
a{color:#0b5cad}code,pre{background:#f0f4f8;border-radius:6px}code{padding:1px 5px}pre{padding:14px;overflow-x:auto;font-size:13px}
.note{background:#f7fafc;border:1px solid #d9e2ec;border-radius:10px;padding:12px 16px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid #e5e7eb;padding:8px 6px;text-align:left;vertical-align:top}
.tag{display:inline-block;padding:0 8px;border-radius:999px;border:1px solid #d9e2ec;background:#f7fafc;font-size:12px}
.own{border-color:#a7f3d0;background:#ecfdf5}.claimed{border-color:#bfdbfe;background:#eff6ff}
input[type=search]{width:100%;padding:10px 12px;border:1px solid #d9e2ec;border-radius:8px;font-size:15px}
button{padding:8px 16px;border:0;border-radius:8px;background:#2563eb;color:#fff;font-size:15px;cursor:pointer}"""


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def slugify(shop, shop_url):
    tail = (shop_url or "").rstrip("/").rsplit("/", 1)[-1].lower()
    slug = re.sub(r"[^a-z0-9]+", "-", tail).strip("-")
    if len(slug) < 3:
        slug = "m-" + hashlib.sha1((shop or "").encode("utf-8")).hexdigest()[:10]
    return slug[:64]


def aggregate(data):
    """按商家聚合：主报价=直充带质保内最低价（无则全模式最低价），排名在同模式内按价。"""
    items = [i for i in data.get("items", []) if i.get("shop") and (i.get("price") or 0) > 0]
    by_mode = {}
    for i in items:
        by_mode.setdefault(i.get("mode") or "裸低价", []).append(i)
    rank_of = {}
    for mode, lst in by_mode.items():
        for n, i in enumerate(sorted(lst, key=lambda x: x["price"]), 1):
            rank_of[id(i)] = (n, len(lst))
    shops = {}
    for i in items:
        shops.setdefault(i["shop"], []).append(i)
    merchants, used = [], set()
    for shop, lst in shops.items():
        direct = [i for i in lst if i.get("mode") == "直充带质保"]
        primary = min(direct or lst, key=lambda x: x["price"])
        slug = slugify(shop, primary.get("shop_url") or (lst[0].get("shop_url") or ""))
        if slug in used:
            slug = slug + "-" + hashlib.sha1(shop.encode("utf-8")).hexdigest()[:6]
        used.add(slug)
        rank, total = rank_of[id(primary)]
        merchants.append({
            "slug": slug, "shop": shop,
            "platforms": sorted({i.get("platform") or "" for i in lst if i.get("platform")}),
            "items": sorted(lst, key=lambda x: x["price"]),
            "primary": primary, "rank": rank, "mode_total": total,
            "own": "数卡星球" in shop,
        })
    merchants.sort(key=lambda m: (m["primary"].get("mode") != "直充带质保", m["primary"]["price"]))
    return merchants


def badge_label(m):
    return "%s · 数卡比价收录" % m["shop"]


def badge_message(m):
    p = m["primary"]
    return "Plus ¥%g %s 第%d/%d" % (p["price"], p.get("mode") or "", m["rank"], m["mode_total"])


def badge_json(m):
    return {"schemaVersion": 1, "label": badge_label(m), "message": badge_message(m),
            "color": "059669" if m["primary"].get("mode") == "直充带质保" else "2563eb",
            "cacheSeconds": 3600}


def _text_w(s):
    return sum(11 if ord(c) > 0x2E7F else 6.5 for c in s) + 16


def badge_svg(m):
    label, msg = badge_label(m), badge_message(m)
    lw, mw = int(_text_w(label)), int(_text_w(msg))
    color = badge_json(m)["color"]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="20" role="img" '
            'aria-label="%s: %s"><rect width="%d" height="20" fill="#374151"/>'
            '<rect x="%d" width="%d" height="20" fill="#%s"/>'
            '<text x="%g" y="14" fill="#fff" font-family="Verdana,sans-serif" font-size="11" '
            'text-anchor="middle">%s</text>'
            '<text x="%g" y="14" fill="#fff" font-family="Verdana,sans-serif" font-size="11" '
            'text-anchor="middle">%s</text></svg>\n'
            % (lw + mw, esc(label), esc(msg), lw, lw, mw, color, lw / 2, esc(label),
               lw + mw / 2, esc(msg)))


def page_shell(title, desc, route, body, jsonld_name):
    return """<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>%s · 数卡星球</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s%s"><link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<meta property="og:site_name" content="数卡星球"><meta property="og:title" content="%s">
<meta property="og:description" content="%s"><meta property="og:type" content="website">
<meta property="og:url" content="%s%s"><meta property="og:image" content="%s/assets/og-card.png">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebPage","name":"%s","url":"%s%s","isPartOf":{"@type":"WebSite","name":"数卡星球","url":"%s/"}}</script>
<style>%s</style>
%s
</head>
<body><div class="wrap">
%s
<p>© 2026 数卡星球 Shuka Planet · 价格与库存以商家原页面为准 · 本站与各产品厂商无隶属关系</p>
</div></body></html>
""" % (esc(title), esc(desc), SITE, route, esc(title), esc(desc), SITE, route, SITE,
       esc(jsonld_name), SITE, route, SITE, STYLE, ANALYTICS, body)


def claim_block(m):
    slug = m["slug"]
    return """
<h2>认领这家店（免费，认领不加分）</h2>
<div class="note">
<p>认领后本页加「已认领」标识，你可以贴下方徽章到店铺/官网/README，价格与排名随每日抓价自动更新。
认领<strong>不改变排名、不收费、不承诺曝光</strong>；排名只按公开报价价格（同交付模式内）。</p>
<ol>
<li>点按钮生成一次性验证码：<button type="button" id="gen">生成验证码</button> <code id="code">（尚未生成）</code></li>
<li>把验证码放到能证明你控制这家店的位置（任选其一，核验后即可删除）：
  <ul>
  <li>自建站：DNS TXT 记录 <code>_shuka-verify.你的域名</code>，或 <code>/.well-known/shuka-verify.txt</code> 文件；</li>
  <li>平台店（16688/链动小铺/云猫等）：店铺公告或简介临时放验证码，遵守平台规则，核验完立刻删；</li>
  <li>GitHub：你的仓库里放一个含验证码的文件。</li>
  </ul></li>
<li>提交认领（二选一）：<a id="mailclaim" href="mailto:%s?subject=%s">发邮件认领（不用注册，推荐）</a> 或 <a id="issue" href="%s" target="_blank" rel="noopener">GitHub Issue 认领</a>，写明商家标识 <code>%s</code>、验证码与证明链接。我们核对无误后加「已认领」标识，一般 1-3 天内邮件回复。</li>
</ol>
<p>报价有误？走<a href="/submit/">商家与报价纠错</a>，附公开证据链接。</p>
</div>
<script>
document.getElementById('gen').onclick=function(){
  var c='SHUKA-'+Math.random().toString(36).slice(2,10).toUpperCase();
  document.getElementById('code').textContent=c;
  var t=encodeURIComponent('商家认领 %s');
  var b=encodeURIComponent('商家标识: %s\\n验证码: '+c+'\\n证明链接(公告/DNS/文件): \\n店铺链接: ');
  document.getElementById('issue').href='%s?title='+t+'&body='+b;
  document.getElementById('mailclaim').href='mailto:%s?subject='+t+'&body='+b;
};
</script>""" % (CLAIM_EMAIL, "商家认领 " + slug, ISSUE_NEW, esc(slug), esc(slug), esc(slug), ISSUE_NEW, CLAIM_EMAIL)


def render_merchant_page(m, fetched_at, claimed):
    p, slug = m["primary"], m["slug"]
    route = "/merchant/%s/" % slug
    tags = ""
    if m["own"]:
        tags += ' <span class="tag own">本站自营（披露）</span>'
    if slug in claimed:
        tags += ' <span class="tag claimed">已认领</span>'
    rows = "".join(
        "<tr><td>¥%g</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
        '<td><a href="%s" target="_blank" rel="noopener noreferrer nofollow">商家页 ↗</a></td></tr>'
        % (i["price"], esc(i.get("mode")), esc(i.get("delivery_label") or i.get("delivery")),
           esc(i.get("warranty")), esc((i.get("refreshed") or "")[:16].replace("T", " ")),
           esc(i.get("url") or "#")) for i in m["items"])
    badge_url = "%s/badge/merchant/%s.svg" % (SITE, slug)
    page_url = "%s%s?utm_source=merchant-badge&ref=%s" % (SITE, route, slug)
    body = """<p><a href="/">数卡星球</a> / <a href="/merchant/">商家认领</a> / %s</p>
<h1>%s%s</h1>
<p>%s 在售 ChatGPT Plus 公开报价 <strong>%d 条</strong>（平台：%s）。主报价 <strong>¥%g</strong>（%s），
在本站同模式 %d 条样本中按价格排 <strong>第 %d</strong>。数据抓取于 %s，价格与库存以商家原页面为准；
排名只比价格、不代表质量背书，样本为公开渠道采集、非全市场。</p>
<p><a href="%s"><img src="/badge/merchant/%s.svg" alt="%s 数卡比价收录徽章"></a></p>
<h2>当前公开报价</h2>
<table><tr><th>价格</th><th>模式</th><th>交付</th><th>质保（商家标注）</th><th>报价刷新</th><th></th></tr>%s</table>
<h2>贴徽章（商家自取，贴一次自动更新）</h2>
<p>Markdown（GitHub README / 文档）：</p>
<pre>[![%s 数卡比价收录](%s)](%s)</pre>
<p>HTML（官网 / 店铺页）：</p>
<pre>&lt;a href="%s"&gt;&lt;img src="%s" alt="%s 数卡比价收录"&gt;&lt;/a&gt;</pre>
<p>shields.io 动态版：<code>https://img.shields.io/endpoint?url=%s/badge/merchant/%s.json</code></p>
<p class="note">徽章数字由数卡星球每日抓价生成，商家无法修改；请勿截图冒充实时徽章。
%s</p>
%s
<p><a href="/merchant/">← 全部商家目录</a> · <a href="/">今日比价</a> · <a href="/embed/">查价组件与行情徽章</a></p>
""" % (esc(m["shop"]), esc(m["shop"]), tags, esc(m["shop"]), len(m["items"]),
       esc("、".join(m["platforms"]) or "—"), p["price"], esc(p.get("mode")),
       m["mode_total"], m["rank"], esc(fetched_at), esc(page_url), slug, esc(m["shop"]),
       rows, esc(m["shop"]), badge_url, page_url, page_url, badge_url, esc(m["shop"]),
       SITE, slug,
       "本站自营店，利益关系在此披露；站内比价表自营行置顶并标注，商家徽章排名按公开报价价格计算、不加分。" if m["own"]
       else "本页由公开报价自动生成，未认领前不代表商家背书。",
       "" if m["own"] else claim_block(m))
    desc = "%s ChatGPT Plus 公开报价 ¥%g（%s），数卡星球比价收录第%d/%d，商家可免费认领贴实时价格徽章。" % (
        m["shop"], p["price"], p.get("mode"), m["rank"], m["mode_total"])
    return page_shell("%s · 商家页" % m["shop"], desc, route, body, "%s 商家页" % m["shop"])


def render_index(merchants, fetched_at, claimed):
    rows = "".join(
        '<tr data-name="%s"><td><a href="/merchant/%s/">%s</a>%s%s</td><td>%s</td>'
        "<td>¥%g</td><td>%s</td><td>第%d/%d</td>"
        '<td><img src="/badge/merchant/%s.svg" alt="" loading="lazy" height="20"></td></tr>'
        % (esc(m["shop"].lower()), m["slug"], esc(m["shop"]),
           ' <span class="tag own">自营</span>' if m["own"] else "",
           ' <span class="tag claimed">已认领</span>' if m["slug"] in claimed else "",
           esc("、".join(m["platforms"]) or "—"), m["primary"]["price"],
           esc(m["primary"].get("mode")), m["rank"], m["mode_total"], m["slug"])
        for m in merchants)
    body = """<p><a href="/">数卡星球</a> / 商家认领</p>
<h1>商家认领与价格徽章</h1>
<p>数卡星球每日采集 AI 订阅公开报价做比价。被收录的商家可以<strong>免费认领</strong>自己的商家页，
领取一块实时价格徽章贴到店铺、官网或 GitHub README：显示你的 Plus 价格、交付模式与同模式排名，
随每日抓价自动更新，贴一次不用维护。</p>
<div class="note"><ul>
<li><strong>免费、不收费</strong>；<strong>认领不加分</strong>，排名只按公开报价价格（同交付模式内），不承诺排名与曝光。</li>
<li>徽章数字由本站生成、商家改不了；买家点徽章回到你的商家页核对报价与刷新时间。</li>
<li>报价错了走<a href="/submit/">纠错通道</a>附公开证据，我们核对后修正采集口径。</li>
<li>本站同时经营自营店（目录中标注「自营」）；站内比价表自营行置顶并标注，商家徽章排名按公开报价价格计算、不加分。</li>
</ul></div>
<h2>免费 feed 自检（不用认领也能用）</h2>
<p>把你的报价 feed（JSON 或 CSV）粘贴到<a href="/merchant/feed-check/">feed 自检页</a>，立刻得到逐行 errors/warnings：
商品级购买链接、价格、交付模式、质保口径是否齐全。纯浏览器本地运行、不上传；
自检不承诺排名与流量，认领不加分口径不变；本站自营店同标准自检，结果照实公示在自检页。</p>
<h2>提供 catalog feed 入驻（商家主动被聚合）</h2>
<p>已有商家在 robots.txt 里明示放行只读目录接口、主动要被比价站聚合。
你也可以这样入驻：给一个公开只读的 JSON feed，我们每日 4 轮拉取，
报价进比价池并标注来源「商家 feed」。免费、入驻不加分、排名只按价格，
不承诺排名与曝光；自营店同口径。</p>
<h3>feed 规格</h3>
<table><tr><th>字段</th><th>要求</th></tr>
<tr><td><code>product</code></td><td>商品名，写清产品与规格（如「ChatGPT Plus 月卡 直充带质保」）</td></tr>
<tr><td><code>price</code></td><td>人民币售价数字；占位价/0.1 元款会被过滤，不入池</td></tr>
<tr><td><code>currency</code></td><td>只收 <code>CNY</code>，外币不换算（换算即假精度）</td></tr>
<tr><td><code>url</code></td><td>商品级购买链接（https、与 feed 同域）；平台店铺镜像 feed 不收，避免与平台条重复</td></tr>
<tr><td><code>mode</code></td><td>交付模式口径：直充带质保 / 直充无质保 / 成品号 / 共享/合租 / 资格型 / 规格未知</td></tr>
<tr><td><code>warranty</code></td><td>质保口径原文（如「质保30天」「只保首登」）；未注明会标注未注明</td></tr>
<tr><td><code>stock</code></td><td>库存数或有货/缺货；缺货条目按池口径剔除</td></tr>
<tr><td><code>updated_at</code></td><td>最后更新时间（ISO 8601）；超 72 小时未更新自动下线，恢复更新后重新入池</td></tr>
</table>
<p>形状：<code>{"shop":"你的店名","items":[{...},{...}]}</code>。
已有目录 API（如 products+plans 形状）也可直接提交，说明商品级 URL 即可。
提交前先用<a href="/merchant/feed-check/">feed 自检页</a>粘贴检查，逐行 errors 清零再交。</p>
<h3>robots 放行写法（示例）</h3>
<pre>User-agent: *
Disallow: /api/
Allow: /api/catalog$</pre>
<p>只放行 feed 这一条路径即可，其余接口照常禁止。robots 未明示放行的 feed 我们不拉取。</p>
<h3>提交与核验</h3>
<ol>
<li>把 feed URL、店名、商品级 URL 示例发邮件或提 Issue（链接见下）；</li>
<li>我们拉取干跑校验：字段/占位价/同域链接/新鲜度/与池内商品去重，
并抽查 feed 价格与你的公开商品页是否一致；</li>
<li>核验通过后入池展示：价格只用 feed 原文、标注「商家 feed」来源与拉取时间，
排名与采集条目同一口径；</li>
<li>异常下线：价格与公开页不一致、占位价、超 72 小时未更新、链接失效或冒充他人商品页，
先下线再通知，修正后可重新提交。</li>
</ol>
<p>提交：<a href="mailto:%s?subject=%s&amp;body=%s">发邮件提交 feed</a>（不用注册账号）
或 <a href="%s?title=%s&amp;body=%s">GitHub Issue 提交</a>。</p>
<h2>怎么认领（三步）</h2>
<ol>
<li>在下方目录找到你的店，打开商家页；</li>
<li>生成一次性验证码，放到店铺公告（临时，核验后删）/ 域名 DNS TXT / GitHub 仓文件，证明你控制这家店；</li>
<li>在商家页点「发邮件认领」（不用注册任何账号）或提交 GitHub Issue，我们核对后加「已认领」标识，你贴徽章即可。</li>
</ol>
<h2>已收录商家目录（%d 家，数据 %s）</h2>
<p><input type="search" id="q" placeholder="搜商家名…" aria-label="搜商家名"></p>
<table id="dir"><tr><th>商家</th><th>平台</th><th>主报价</th><th>模式</th><th>同模式排名</th><th>徽章预览</th></tr>%s</table>
<script>
document.getElementById('q').oninput=function(){var q=this.value.toLowerCase();
document.querySelectorAll('#dir tr[data-name]').forEach(function(r){
r.style.display=r.dataset.name.indexOf(q)>-1?'':'none';});};
</script>
<p>机器可读清单：<a href="/merchant/merchants.json">/merchant/merchants.json</a> ·
通用行情组件：<a href="/embed/">/embed/</a> · 到期提醒：<a href="/remind/">/remind/</a> · 推广者联盟：<a href="/guide/promoter-alliance/">每单佣金</a> · 价格问答：<a href="https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/README.md">GitHub 问答仓</a></p>
""" % (CLAIM_EMAIL,
           urllib.parse.quote("商家 catalog feed 入驻提交"),
           urllib.parse.quote("店名：\nfeed URL：\n商品级 URL 示例：\nrobots 是否已明示放行 feed 路径："),
           ISSUE_NEW,
           urllib.parse.quote("商家 catalog feed 入驻提交"),
           urllib.parse.quote("店名：\nfeed URL：\n商品级 URL 示例：\nrobots 是否已明示放行 feed 路径："),
           len(merchants), esc(fetched_at), rows)
    desc = "AI订阅比价商家免费认领：领取实时价格徽章贴到店铺/官网/README，认领不加分、排名只按公开报价。已收录%d家商家。" % len(merchants)
    return page_shell("商家认领与价格徽章", desc, "/merchant/", body, "商家认领与价格徽章")


def generate(data, base="."):
    fetched_at = ((data.get("meta") or {}).get("fetched_at") or "")[:16].replace("T", " ")
    merchants = aggregate(data)
    claimed = set()
    claimed_path = os.path.join(base, "merchant", "claimed.json")
    if os.path.exists(claimed_path):
        try:
            claimed = set(json.load(open(claimed_path, encoding="utf-8")).get("claimed", []))
        except Exception:
            claimed = set()
    badge_dir = os.path.join(base, "badge", "merchant")
    page_dir = os.path.join(base, "merchant")
    os.makedirs(badge_dir, exist_ok=True)
    os.makedirs(page_dir, exist_ok=True)
    live = {m["slug"] for m in merchants}
    for name in os.listdir(badge_dir):  # 清掉已下架商家徽章，避免过期数字继续被贴
        if name.rsplit(".", 1)[0] not in live:
            os.remove(os.path.join(badge_dir, name))
    for name in os.listdir(page_dir):
        path = os.path.join(page_dir, name)
        if os.path.isdir(path) and name not in live and name not in ("feed-check",):  # feed-check为手工工具页,非商家目录,日更勿删
            shutil.rmtree(path)
    for m in merchants:
        with open(os.path.join(badge_dir, m["slug"] + ".json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(badge_json(m), ensure_ascii=False, indent=1))
        with open(os.path.join(badge_dir, m["slug"] + ".svg"), "w", encoding="utf-8") as f:
            f.write(badge_svg(m))
        d = os.path.join(page_dir, m["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(render_merchant_page(m, fetched_at, claimed))
    with open(os.path.join(page_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(merchants, fetched_at, claimed))
    manifest = {
        "source": "数卡星球 %s" % SITE, "fetched_at": fetched_at,
        "note": "商家主报价=直充带质保内最低价（无则全模式最低）；排名为同模式样本内按价排序，不代表质量背书；认领免费且不加分。",
        "merchants": [{
            "slug": m["slug"], "shop": m["shop"], "platforms": m["platforms"],
            "page": "%s/merchant/%s/" % (SITE, m["slug"]),
            "badge_svg": "%s/badge/merchant/%s.svg" % (SITE, m["slug"]),
            "badge_json": "%s/badge/merchant/%s.json" % (SITE, m["slug"]),
            "price": m["primary"]["price"], "mode": m["primary"].get("mode"),
            "rank_in_mode": m["rank"], "mode_sample": m["mode_total"],
            "listings": len(m["items"]), "own": m["own"],
            "claimed": m["slug"] in claimed,
        } for m in merchants],
    }
    with open(os.path.join(page_dir, "merchants.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(manifest, ensure_ascii=False, indent=1))
    if not os.path.exists(claimed_path):
        with open(claimed_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"claimed": []}, ensure_ascii=False, indent=1))
    return merchants


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="api/prices.json")
    ap.add_argument("--base", default=".")
    a = ap.parse_args()
    with open(a.input, encoding="utf-8") as f:
        data = json.load(f)
    ms = generate(data, a.base)
    print("OK merchants=%d" % len(ms))
