"""Shared, dependency-free templates for the V5 storefront and market pages."""
from pathlib import Path
import html
import json
import re

import analytics
from extras_priceai import PRODUCTS

HERE = Path(__file__).resolve().parent
DOMAIN = "https://shukaplanet.com"
ICONS = json.loads((HERE/'assets/brand/ui.json').read_text(encoding='utf8'))
INFO = {row[0]: row for row in PRODUCTS}
NAV = [('/', '首页'), ('/#quotes','订阅比价'), ('/own/','自营商城'),
       ('/#trends','价格走势'),('/guide/','排障指南'),('/support/','售后服务')]
PLUS = "chatgpt-plus"
POST_PAY = '/guide/error-payment-not-approved/'
POST_RENEW = '/posts/2026-12-10-chatgpt-plus-renewal-failed/'
POST_CARD = '/posts/2026-12-10-chatgpt-card-declined/'
LOGOS = {'chatgpt':'openai','claude':'claude-color','youtube':'youtube','gemini':'gemini-color',
         'grok':'grok','codex':'openai','cursor':'cursor','perplexity':'perplexity-color',
         'midjourney':'midjourney','bundle':'grok'}
TYPES = {'本人账号直充':'direct','成品账号':'account','共享账号':'shared',
         '资格型商品':'eligible','额度包':'credits','待核实商品':'unknown'}
ITEMS = [
    ('CircleDollarSign','ChatGPT Plus多少钱一个月？','官方$20与国内直充带质保¥107-155样本','/guide/chatgpt-plus-price/'),
    ('RefreshCw','ChatGPT Plus掉订阅了怎么办？','先查状态，掉订后才能重新买','/guide/chatgpt-plus-subscription-lost/'),
    ('CircleDollarSign','Claude Pro怎么开通？','官方$20与国内三条路径、KYC核对','/guide/claude-pro-how-to-buy/'),
    ('CircleDollarSign','Gemini Pro怎么开通？','Google AI Pro官方$19.99与国内三条路径','/guide/gemini-pro-how-to-buy/'),
    ('CircleDollarSign','Plus/Claude/Gemini国内各多少钱？','人民币直充对照总表：自营价/交付/质保','/guide/ai-subscription-price-table/'),
    ('CircleDollarSign','ChatGPT Plus能用支付宝/微信买吗？','官方不支持直付；代充价格、凭证、质保与开票','/guide/ai-subscription-alipay-wechat/'),
    ('CreditCard','绑卡被拒，先查哪一步？','Your card has been declined',POST_CARD),
    ('CircleAlert','付款未获批准，如何排查？','Payment was not approved',POST_PAY),
    ('RefreshCw','自动续费失败怎么办？','付款方式被移除与重新订阅',POST_RENEW),
    ('ShieldCheck','直充和成品号怎么选？','核对账号归属、续费和质保','/tools/direct-vs-account/'),
    ('ShieldCheck','ChatGPT Plus共享拼车靠谱吗？','隐私、额度、翻车与替代方案','/guide/chatgpt-plus-shared-account/'),
    ('ShieldCheck','成品号和直充有什么区别？','账号归属、续费、申诉对照','/guide/chatgpt-ready-account-vs-topup/'),
    ('RefreshCw','ChatGPT Plus自动续费怎么取消？','网页/苹果/安卓三条路，代充无自动续费','/guide/chatgpt-plus-cancel-renewal/'),
    ('CircleAlert','Plus开通后没到账怎么办？','五步自查账号/套餐页/开通状态','/guide/chatgpt-plus-not-activated/'),
    ('CircleDollarSign','ChatGPT Plus退款怎么申请？','网页/苹果/安卓/代充四条路，取消不等于退款','/guide/chatgpt-plus-refund/'),
    ('CircleAlert','付款与订阅故障报错词典','您无法购买所选的订阅内容、掉订阅、card declined 对照排查','/guide/error-codes/'),
]
def esc(s):
    return html.escape(str(s), quote=True)

def number(n):
    return f'{float(n):,.2f}'.rstrip('0').rstrip('.') if n is not None else '—'

def money(n):
    return f'¥{number(n)}' if n is not None else '暂无报价'

def icon(name):
    return f'<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">{ICONS[name]}</svg>'

def brand():
    return '<a href="/" class="brand"><img src="/assets/brand/planet.svg" alt="" width="42" height="37">数卡星球</a>'

def logo(pid):
    if pid=='bundle-premium':
        return '<span class="bundle">'+icon('Boxes')+'</span>'
    name = LOGOS[pid.split('-')[0]]
    return f'<img class="symbol" src="/assets/brand/{name}.svg" width="34" height="34" alt="">'

def path(p):
    return '/products/'+p['id']+'/' if p['id'] != 'bundle-premium' else '/own/#bundle-premium'

def btn(label,url,kind='text-link',i='ArrowRight',event='',pid='',channel='site'):
    ext = url.startswith('https://')
    if not (ext or url.startswith(('/', '#'))) or url.startswith('//'):
        return '<span>链接待核实</span>'
    # The own shop sees where the buyer came from; every other external link stays private.
    attrs = ''
    if ext:
        own_shop=bool(re.fullmatch(r'https://www\.16688\.com\.cn/(goods/G[0-9]+|shop/S833876)/?',url))
        attrs='target="_blank" rel="'+('noopener' if own_shop else 'noopener noreferrer nofollow')+'"'
    if event:
        attrs += f' data-event="{event}" data-product="{esc(pid)}" data-channel="{channel}"'
    return f'<a class="{kind}" href="{esc(url)}" {attrs}>{esc(label)}{icon(i) if i else ""}</a>'

def script_data(val):
    return json.dumps(val,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')

def tags(p):
    return f'<span class="type">{esc(p["delivery"])}</span>'

def search():
    return f'''<form class="search" role="search" autocomplete="off">
      {icon("Search")}<input type="search" placeholder="搜索订阅、工具或报错" aria-label="搜索订阅、工具或报错" maxlength="72" aria-controls="matches">
      <kbd>/</kbd><div id="matches" hidden aria-live="polite"></div></form>'''

def trail(parts):
    return '<nav aria-label="面包屑" class="trail">'+icon('ChevronRight').join(
        f'<a href="{u}">{esc(t)}</a>' if i<len(parts)-1 else f'<span aria-current="page">{esc(t)}</span>'
        for i,(u,t) in enumerate(parts))+'</nav>'

def shell(route,title,desc,body,active='/',parents=(),crumb=None,graph=None,extra='',lang='zh-CN'):
    parts=[('/','首页'),*parents,(route,crumb or title)]
    nodes = list(graph or [])
    if route!='/':
        nodes.append({'@type':'BreadcrumbList','itemListElement':[
          {'@type':'ListItem','position':i,'name':name,'item':DOMAIN+url} for i,(url,name) in enumerate(parts,1)]})
    else:
        nodes.append({'@type':'WebSite','name':'数卡星球','url':DOMAIN+'/'})
    links=''.join(f'<a href="{u}"'+(' aria-current="page"' if u==active else '')+f'>{label}</a>' for u,label in NAV)
    # Below 390 px the header bar drops the reminder button to fit; the menu lists the tools there.
    links+='<a class="narrow-only" href="/tools/renewal-reminder/">续费提醒</a><a class="narrow-only" href="/tools/price-alert-threshold/">降价监测</a>'
    badge=('<div class="foot-badge"><a href="https://openhunts.com" target="_blank" rel="noopener" title="OpenHunts Club">'
           '<img alt="OpenHunts Club Member" height="105" src="https://cdn.openhunts.com/badges/club.webp" style="width: 195px; height: auto;" width="486"></a></div>') if route=='/' else ''
    alt=({'/':('/en/','en'),'/en/':('/','zh-CN')}.get(route))
    hreflang=(f'<link rel="alternate" hreflang="{alt[1]}" href="{DOMAIN+alt[0]}">'
              f'<link rel="alternate" hreflang="{lang}" href="{DOMAIN+route}">'
              f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}/">') if alt else ''
    opensearch=('<link rel="search" type="application/opensearchdescription+xml" title="数卡星球查价" '
                'href="https://shukaplanet.com/opensearch.xml">') if route=='/' else ''
    full=esc(title+' · 数卡星球')
    share=DOMAIN+'/assets/og-card.png'
    return f'''<!doctype html>
<html lang="{lang}"><head>
<meta charset="utf-8">
<meta name="baidu-site-verification" content="codeva-xv6vTY4aB7" />

<meta name="sogou_site_verification" content="fAqfYla3PD" />

<meta name="bytedance-verification-code" content="2/hLPpy/4Rf7ZGbPVciI" />
<meta name="shenma-site-verification" content="2af3b3260e53c1144153e2deb862b612_1798772405">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{full}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{DOMAIN+route}">{hreflang}<link rel="alternate" type="application/rss+xml" title="数卡星球 · ChatGPT Plus 中国挂牌价指数" href="https://shukaplanet.com/price-index.xml"><link rel="alternate" type="application/rss+xml" title="数卡星球 · AI 订阅行情与排障" href="https://shukaplanet.com/feed.xml"><link rel="alternate" type="application/rss+xml" title="数卡星球 · AI 订阅价格变更提醒" href="https://shukaplanet.com/price-changes.xml">{opensearch}<link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<script>if(location.hostname==='xwdeshenghuo.github.io' && location.pathname.startsWith('/ai-subscription-price-compare/'))location.replace(document.querySelector('link[rel=canonical]').href+location.hash)</script>
<meta name="theme-color" content="#ffffff"><meta property="og:site_name" content="数卡星球">
<meta property="og:title" content="{full}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="{'article' if active=='/guide/' else 'website'}"><meta property="og:url" content="{DOMAIN+route}"><meta property="og:image" content="{share}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{full}"><meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="{share}">
<link rel="stylesheet" href="/assets/market-v5.css"><link rel="stylesheet" href="/assets/reading-v5.css"><link rel="stylesheet" href="/assets/v5-trend.css">
<script type="application/ld+json">{script_data({'@context':'https://schema.org','@graph':nodes})}</script>
{analytics.head_snippet()}
<script defer src="/assets/market-v5.js"></script>{extra}</head>
<body id="top"><a class="skip" href="#main">跳至正文</a>
<header class="mast"><div class="wrap bar">{brand()}<nav aria-label="主导航" id="nav">{links}</nav>
<div class="actions"><a class="btn primary shop-cta" href="/own/" data-event="own_product_view" data-channel="own">{icon("Store")}自营商城</a>
<a class="tg" data-event="channel_click" data-channel="telegram" target="_blank" rel="noopener noreferrer" href="https://t.me/wzrjjl">{icon("Send")} 免费额度雷达</a>
<a class="btn remind" href="/tools/renewal-reminder/"><span class="bell">{icon("Bell")}</span>续费提醒</a>
<button class="menu" aria-label="菜单" aria-controls="nav" aria-expanded="false">{icon("Menu")}</button></div></div></header>
<main id="main" class="wrap">{trail(parts) if route!='/' else ''}{body}</main>
<footer class="base" id="warranty"><div class="wrap">
<div class="foot">
<div>{brand()}<p>独立的海外 AI 订阅比价与排障平台。<br>本站同时经营自营店，与各产品厂商无隶属关系。</p>{badge}</div>
<section><h2>订阅服务</h2><a href="/products/">全部商品</a><a href="/platforms/">服务平台</a><a href="/own/">自营商城</a>{own_quick_links()}<a href="/tools/price-alert-threshold/">降价监测</a><a href="/tools/renewal-reminder/">续费提醒</a><a href="/remind/">到期提醒</a><a href="/audit/">重复扣费自查</a><a href="/guide/redeem-precheck/">兑换前预检</a><a href="/guide/claim-check/">扣款索赔自查</a><a href="/guide/gift-plus/">赠礼意向</a><a href="/bid/">出价墙实验</a></section>
<section><h2>数据与方法</h2><a href="/support/#method">来源与分类</a><a href="/merchants/">商家报价档案</a><a href="/merchants/independent/">独立站直爬报价</a><a href="/support/#disclosure">利益披露</a><a href="/api/schema/">行情数据接口</a><a href="/submit/">报价纠错</a><a href="/merchant/feed-check/">商家feed自检</a></section>
<section><h2>帮助中心</h2><a href="/guide/">排障与工具</a><a href="/posts/">文章列表</a><a href="/accounts/">防骗核验</a><a href="/support/#terms" data-event="support_click">售后与退款规则</a><a href="/support/#privacy">隐私政策</a><a href="/guide/promoter-alliance/">免费自助使用</a><a href="/developers/mcp/">MCP查价接口</a><a href="/partners/">合作伙伴</a><a href="/privacy/">隐私说明</a><a href="/en/cancel-chatgpt-plus/">Cancel ChatGPT Plus (EN)</a></section>
</div><div class="legal"><span>© 2026 数卡星球　Shuka Planet</span><span>价格与库存以原页面为准</span>
<a href="https://www.16688.com.cn/shop/S833876" target="_blank" rel="noopener" data-event="own_shop_click" data-channel="16688" data-category="shop">进入 16688 自营店 {icon('ArrowUpRight')}</a>
<a href="https://t.me/wzrjjl" target="_blank" rel="noopener noreferrer">Telegram 免费额度雷达 @wzrjjl {icon('ArrowUpRight')}</a></div>
<div class="foot-badges" style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:14px;font-size:12px;opacity:.85"><span>Featured on</span><a href="https://aitoolcenter.com/">AI Tool Center</a><a href="https://allinai.tools">All in AI Tools</a><a href="https://dododirectory.com"><img src="https://dododirectory.com/badge/dododirectory-badge-light.svg" alt="Featured on DodoDirectory" height="28" loading="lazy"></a><a href="https://hx-std.com/">Product Tower</a><a href="https://saascubes.com/">SaaS Cubes</a><a href="https://uno.directory">Listed on uno directory</a><a href="https://twelve.tools/"><img src="https://twelve.tools/badge1-light.svg" alt="Featured on Twelve Tools" height="28" loading="lazy"></a><a href="https://easylaunch.dev/">EasyLaunch</a><a href="https://kittylaunch.com/">KittyLaunch</a><a href="https://skylaun.ch/ai/shukaplanet"><img src="https://skylaun.ch/badge/skylaunch-badge-light.svg" alt="Featured on Sky Launch" height="28" loading="lazy"></a></div>
</div></footer>
<dialog class="sheet" aria-labelledby="sheet-title"><div class="sheet-head"><h2 id="sheet-title">报价详情</h2><button aria-label="关闭" data-close>{icon('X')}</button></div><div id="sheet-content"></div></dialog>
</body></html>'''

def own_quick_links():
    """Footer shortcuts to the shop's own listings for the plans it always stocks."""
    if not _QUICK:
        import v5_data
        items={p['id']:p for p in v5_data.load()['own']}
        _QUICK.extend(btn(f'{p["name"]} {money(p["price"])}',p['url'],'','', 'own_product_click',k,'16688')
                      for k in ('chatgpt-plus','claude-pro','gemini-pro') if (p:=items.get(k)) and buyable(p))
    return ''.join(_QUICK)
_QUICK=[]

def section(title,link='',url='',sub=''):
    return f'<div class="sec-head"><h2>{title}</h2><span>{esc(sub)}</span>{btn(link,url,i="ChevronRight") if url else ""}</div>'

def reads():
    return '<div class="paper reading-list">'+''.join(
        f'<a href="{url}"><i>{icon(glyph)}</i><div><strong>{title}</strong><small>{desc}</small></div>{icon("ChevronRight")}</a>'
        for glyph,title,desc,url in ITEMS)+'</div>'

CHECKS=json.loads((HERE/'data/shop-checks.json').read_text(encoding='utf8'))

def conflict(p):
    checks=CHECKS
    seen=checks['observations'].get(p['id'])
    if seen is None or p['collected_at'][:10]>checks['checked'] or seen==p['price']:
        return ''
    return f'<span class="conflict">{checks["checked"]} 店铺展示 {money(seen)}，与本站报价不同，以店铺展示价为准。</span>'

def product_tile(p):
    return f'''<a {entry_attrs(p)} class="product-tile">
       <div class="named">{logo(p['id'])}<h3>{esc(p["name"])}</h3>{icon("ChevronRight")}</div>
       <div class="tile-price">{money(p["price"])} <small>/ {esc(p["period"])}</small></div>
       <p>{esc(p["conditions"]).replace(",","，")} · {esc(p["stock"])} · 核价 {esc(p["collected_at"][:10])}{conflict(p)}</p></a>'''

def hot_list(m):
    items={p['id']:p for p in m['own']}
    # Homepage picks: listings that do not ask for the buyer's password (see buyable).
    picks=[p for pid in ('claude-pro','gemini-pro','grok-plus','chatgpt-go','grok-premium','codex-credits')
           if (p:=items.get(pid)) and goods_url(p) and not p['credentials_required']][:4]
    rows=''.join(f'''<a {entry_attrs(p)} class="hot-row">
       {logo(p['id'])}<strong>{esc(p['name'])}</strong>
       <b>{money(p['price'])}<span class="hot-unit"> / {esc(p['period'])}</span></b>
       <small><span class="hot-state" data-state="{esc(p['stock_state'])}">{esc(p['stock'])}</span><span>核价 {esc(p['collected_at'][:10])}</span></small>{icon('ChevronRight')}</a>'''
       for p in picks)
    return f'''<section class="paper hot">{section("热门订阅","全部商品","/products/")}
      {rows}<p class="source-line">自营售价 · 各商品标注核价日期　{"部分价格有差异，见详情" if any(conflict(p) for p in m["own"]) else "以商品页为准"}</p></section>'''

def price_header(own):
    return f'''<a {entry_attrs(own)} class="named">{logo(PLUS)}<h2>ChatGPT Plus</h2>{icon('ArrowUpRight')}</a>'''

def median_note(m):
    prices=sorted(q['price'] for q in m['quotes'] if q['direct'])
    n=len(prices)
    if n and n%2==0:
        a,b=prices[n//2-1:n//2+1]
        middle=f'第 {n//2} 和第 {n//2+1} 条报价'
        middle+=(f'均为 {money(a)}。' if a==b else f'分别为 {money(a)} 和 {money(b)}。')
        result=f'{middle}取两者平均值，中位价为 {money(m["summary"]["median"])}。'
    elif n:
        result=f'排在正中间的第 {n//2+1} 条报价为 {money(prices[n//2])}，即本次中位价。'
    else:
        result='本次没有符合条件的报价。'
    return f'''<button class="quiet formula" type="button" aria-haspopup="dialog" data-formula>{icon('CircleHelp')}中位价怎么算</button>
      <template id="formula-body"><h3>ChatGPT Plus · 直充带质保</h3>
      <p>将 {m['asof'][:10]} 采集的 {n} 条本人账号直充、明确标注质保的同类报价从低到高排列。{result}</p>
      <p>报价来自 CardNav 和数卡星球自营店。裸低价单独展示。具体质保范围以各商家订单为准。</p>
      {btn('查看价格报告','/reports/chatgpt-plus-price-report/')}</template>'''

def delivery_brief(item):
    # Evan 2027-01-02 成交链路要简单:一屏一价一按钮,交付/售后只留一到两行人话,
    # 适用条件/履约/退款降为小字次级链接,不与主按钮抢眼,质保边界保留不藏。
    pay='、'.join(item.get('payment_methods') or [])
    pay_txt=f' · {pay}付款' if pay else ''
    return f'''<div class="delivery-brief">
    <p>充自己账号 · 自动发货，拍下后按提示自助完成约1分钟 · 质保{esc(item["warranty"])}，封号不保{esc(pay_txt)}</p>
    <nav aria-label="交付与售后"><a href="#how-to-buy">适用条件</a><a href="/databases/fulfillment/">查看履约记录</a><a href="/support/#terms">退款与售后</a></nav>
    </div>'''

def lead(m):
    from v5_chart import spark,change
    s=m['summary']
    own=next(p for p in m['products'] if p['id']==PLUS)
    price=money(own['price'])
    warranty=own['warranty']
    label=(f"本人号 · 质保 {warranty} · {own['collected_at'][:10]} 核价" if re.fullmatch(r'\d+天',warranty) else '查看服务说明')
    buy=store_link(own,True,with_price=True)
    # Same page also shows the by-shop deduped median in the category table;
    # naming both calibers here stops the own price looking cheap against one and
    # expensive against the other with no explanation.
    import v5_data as _vd
    _ds=_vd.summarize_by_shop([q for q in m['quotes'] if q['direct']])
    dedup=(f"<span>按商家去重中位 {money(_ds['median'])}（{_ds['shops']} 店）</span>"
           if _ds.get('shops') and _ds.get('median') is not None else '')
    return f'''<section class="paper main-price">
       <div class="sec-head">{price_header(own)}{median_note(m)}</div>
       <div class="focus-data dual-price">
         <a class="my-price" {entry_attrs(own)}>
           <p>自营售价 / 月</p><div class="hero-value">{price}</div>
           <span>{icon("ShieldCheck")}{esc(label)}</span><small class="hero-stock" data-state="{esc(own['stock_state'])}">{esc(('、'.join(own.get('payment_methods') or [])+'付款 · 自动发货') if buyable(own) else own_status_note(own))}</small></a>
         <div class="market-price"><p>直充带质保中位价</p><div class="hero-value">{money(s["median"])}</div>
           {change(m["history"])}{dedup}</div>
         {spark(m["history"])}</div>
       <div class="hero-cta">{buy}<span class="hero-cta-sub">{btn("对比报价","#quotes",i="")}{btn("自营详情",path(own),i="ArrowRight",event="own_product_view",pid=PLUS,channel="own")}</span></div>
       {delivery_brief(own)}
       <div class="mini-stats"><span>{s["count"]} 条同类报价<b>{money(s["min"])} – {money(s["max"])}</b></span></div>
       </section>'''


def seller_name(text):
    clean=re.sub(r'[\U0001F000-\U0001FFFF\u2600-\u27bf\ufe0f\u200d]+', '',text).strip()
    return re.split(r'【|[,，|｜]|对接[马码]|---|  ',clean)[0].strip()[:20] or '查看商家名称'

def comp(m,all_products=True):
    rows=[]
    own=next((p for p in m['own'] if p['id']==PLUS),None)
    visible=0
    # Evan 2027-01-02: own row pinned first, labelled 本站自营·置顶;
    # third-party quotes keep honest price order, no paid ranking.
    for position,q in sorted(enumerate(m['quotes']),key=lambda item:(not item[1]['own'],item[1]['price'])):
        visible+=int(q['direct'] and not q['own'])
        hidden='' if q['own'] or (q['direct'] and visible<=8) else ' hidden' 
        label=seller_name(q['shop'])
        extra='<span class="own-flag">本站自营·置顶</span>' if q['own'] else ''
        # A more recent shop check can supplement the live table, never past days.
        if (q['own'] and own and q['platform']=='16688' and q['price']==own['price']
            and own['collected_at'] >= m['asof'][:10] and own['url']==q['url']):
            q={**q, 'collected_at':own['collected_at'], 'stock_text':own['stock'],
               'title':own['name']+' · '+own['conditions'], 'risk':own['terms'].rstrip('。')}
        day=(q.get('collected_at') or '')[5:10]
        # verified 仅表示本站逐项核验履约；采集到商家标注不等于已核验。
        if q['verified']:
            status='已核验'
        elif q['own']:
            status=f'自营报价 · {day}'
        elif q.get('verification')=='商家标注':
            status=f'商家标注 · {day}'
        else:
            status=f'规格不明 · {day}'
        stock=q['stock_text']
        # In-stock labels include numeric remainders (余 N) and the own 库存很多;
        # matching only the literal 有货 hid 66/78 rows (incl. the own row) behind 仅看有货.
        from build_static import parse_stock
        in_stock=parse_stock(stock)[0]=="in"
        source='数卡星球' if q['own'] else {'cardnav':'CardNav','priceai':'PriceAI','independent':'独立站','shop_listing':'店铺清单'}.get(q.get('source'),'来源未明')
        details={k:q.get(k,'') for k in ('shop','title','warranty','stock_text','url','platform','collected_at','delivery','delivery_label','compensation','fee_note','risk','authorization','own','merchant_id','price','product_id','mode','verification','source')}
        details["position"]=position
        # The dialog offers the shop link as a purchase only while the listing may be bought.
        details["offer"]=bool(q['own'] and own and buyable(own))
        if q['own'] and own and not details["offer"]:
            details["offer_notice"]=own_status_note(own)
        cover_class=' class="explicit-cover"' if '质保' in q['warranty'] else ''
        attrs=esc(script_data(details))
        row_class=' class="is-own"' if q['own'] else ''
        # 成交链路要简单:自营行一击直达商品页,不经详情弹窗;第三方仍走详情。
        action=(f'<a class="btn primary own-buy" href="{esc(q["url"])}" target="_blank" rel="noopener" '
                f'data-event="own_product_click" data-channel="16688" data-product="{esc(q.get("product_id") or PLUS)}">立即购买{icon("ArrowUpRight")}</a>'
                if q['own'] and details["offer"] else
                f'<button class="details" aria-label="查看{esc(label)}报价详情">详情{icon("ChevronRight")}</button>')
        rows.append(f'''<tr{hidden}{row_class} data-mode="{'direct' if q['direct'] else 'bare'}" data-kind="{TYPES[q['delivery']]}" data-price="{q['price']}" data-stock="{int(in_stock)}" data-quote="{attrs}">
        <td><div class="seller">{esc(label)}{extra}</div><span class="stock {'yes' if in_stock else ''}">{esc(stock)}</span></td>
        <td class="quote-price">{money(q['price'])}</td><td>{esc(q['delivery'])}</td><td{cover_class}>{esc(q['warranty'])}</td>
        <td>{esc(source)}<span class="source-extra"> / {esc(q['platform'])}</span></td>
        <td><span class="verification">{icon('CircleCheck' if q['verified'] else 'Clock3')}{status}</span></td>
        <td>{action}</td></tr>''')
    options=''.join(f'<option value="{path(p)}">{esc(p["name"])}</option>' for p in m['products'])
    switch=f'<select class="plan-switch" aria-label="查看其他订阅报价">{options}</select>' if all_products else ''
    d=m['summary']['count']
    filters=''.join(f'<button data-group="{key}" aria-pressed="{str(key=="direct").lower()}">{label} <span>{n}</span></button>'
               for key,label,n in [('direct','直充带质保',d),('bare','裸低价',len(rows)-d),('all','全部',len(rows))])
    types=''.join(f'<option value="{kind}">{text}</option>' for text,kind in TYPES.items())
    return f'''<section class="block comparison" id="quotes">
      <div class="sec-head"><h2>{"订阅比价" if all_products else "商家报价"}</h2>{switch}
      <a class="quiet end" href="/support/#method">{icon('CircleHelp')}比价规则</a></div>
      <div class="paper grid-box" id="qWrap">
      <div class="filter"><div role="group" class="seg" aria-label="报价分组">{filters}</div>
        <label><input type="checkbox" class="available">仅看有货</label>
        <select aria-label="交付类型" class="delivery"><option value="all">全部交付方式</option>{types}</select>
        <select aria-label="排序" class="sorting"><option value="asc">自营置顶 · 价格从低到高</option><option value="desc">自营置顶 · 价格从高到低</option></select>
      </div>
      <div class="context-note">{icon('Info')}<span>本站自营行置顶并标注「本站自营·置顶」，其余第三方报价按真实价格排序，无第三方付费排名。充值到本人账号，商家明确写有质保。报价为 {m['asof'][:10]} 采集的商家标注，第三方售后承诺未经本站逐项核验。<a href="/api/source-health.json">查看数据源状态</a></span></div>
      <table class="quotes"><thead><tr><th>商家 / 库存</th><th>报价（元）</th><th>交付方式</th><th>标注质保</th><th>数据来源</th><th>来源状态</th><th>操作</th></tr></thead>
      <tbody id="qBody">{''.join(rows)}</tbody></table>
      <div class="empty state" hidden>没有符合条件的报价。<button class="text-link" data-reset>清除筛选</button></div>
      <div class="pagination"><span aria-live="polite"></span><button aria-label="上一页">{icon("ChevronLeft")}</button><b></b><button aria-label="下一页">{icon("ChevronRight")}</button></div>
      </div></section>'''

def trust_section(m):
    p=next(x for x in m['products'] if x['id']==PLUS)
    return f'''<section class="block" id="how-to-buy">
    {section('Plus 下单前须知','售后与退款规则','/support/#terms')}
    <div class="paper buyer-guide">
      <div><h3>{icon('CircleHelp')}账号条件</h3><p>仅适用于个人免费账号。当前有订阅、自动续费，或曾有零元、试用及异常低价开通记录，请先核对资格。</p><a href="/remind/">设置到期提醒 →</a></div>
      <div><h3>{icon('Info')}交付与账号安全</h3><p>店铺标注为卡密自助兑换，拍下后按提示自助完成。会话信息可能授予账号访问权限，请勿向第三方提供。</p><a href="{esc(p['official_url'])}" rel="noopener noreferrer nofollow">查看官方订阅渠道 →</a></div>
      <div><h3>{icon('ShieldCheck')}保障范围</h3><p>{esc(p['terms'])} 未到账请保留订单号，通过原订单联系店铺客服，避免重复付款。</p><a href="/databases/fulfillment/">查看履约记录 →</a></div>
    </div></section>'''

def shop_section(m):
    indexed={p['id']:p for p in m['own']}
    tiles=''.join(product_tile(indexed[k]) for k in (PLUS,'claude-pro','gemini-pro','chatgpt-go') if k in indexed and goods_url(indexed[k]) and not indexed[k]['credentials_required'])
    return f'''<section class="block" id="direct-express">
    {section('自营商城','查看全部','/own/', '数卡星球独立提供服务')}
    <div class="paper tiles" id="vendors">{tiles}</div><a class="after-link" href="/support/#terms">{icon("ShieldCheck")}查看自营售后范围与退款说明{icon("ChevronRight")}</a>
    </section>'''

def trends(m):
    from v5_chart import render
    return render(m)

def intel_section(m):
    """High-bookmark-value homepage spotlight: 4 original GEO databases + 6-category live overview."""
    import v5_data as _v5d
    day = m['asof'][:10]
    rows = m['quotes']
    direct_rows = [r for r in rows if r['direct']]
    direct_shop = _v5d.summarize_by_shop(direct_rows)
    finished = _v5d.summarize(r for r in rows if r['delivery'] == _v5d.FINISHED)
    products = {p['id']: p for p in m['products']}
    cats = _v5d.load_categories()

    db_cards = [
        ('ShieldCheck', 'AI 订阅真实履约数据库', '记录实际到账耗时、是否满 30 天与真实售后赔付，支持脱敏提交', '/databases/fulfillment/'),
        ('FileText', 'AI 订阅政策变更数据库', '追踪 OpenAI / Claude / Gemini 官方档位、权益与退款规则变动', '/databases/policy-changes/'),
        ('RefreshCw', '跨渠道续费兼容数据库', 'iOS / Google Play / Web 切换防重复扣费矩阵（附官方依据）', '/databases/renewal-compatibility/'),
        ('Clock3', '商家质保条款历史档案', f'每日自动比对 {len({ _v5d.shop_key(r) for r in rows if _v5d.shop_key(r) })} 家店公开质保原文，暗改条款自动留痕', '/databases/warranty-history/'),
    ]
    cards_html = '<div class="paper reading-list">' + ''.join(
        f'<a href="{url}"><i>{icon(g)}</i><div><strong>{t}</strong><small>{d}</small></div>{icon("ChevronRight")}</a>'
        for g, t, d, url in db_cards
    ) + '</div>'

    cat_trs = [
        f'<tr><td><a href="/reports/chatgpt-plus-price-report/"><strong>ChatGPT Plus</strong></a></td>'
        f'<td>$20/月</td><td class="quote-price">{money(direct_shop["median"]) if direct_shop["shops"] else "—"} <small>({direct_shop["shops"]}店)</small></td>'
        f'<td>{money(finished["median"]) if finished["count"] else "—"}</td>'
        f'<td>{len(rows)} 条</td><td><a class="text-link" href="/reports/chatgpt-plus-price-report/">报价报告{icon("ChevronRight")}</a></td></tr>'
    ]
    for pid, cm in cats.items():
        if not cm.get('count') or cm.get('freshness') != 'recent':
            continue
        p = products.get(pid, {})
        usd = p.get('official_price')
        off = f'${usd:g}/月' if usd is not None else '见官网'
        ds = cm['direct_by_shop']
        f_stat = cm['finished']
        d_txt = f'{money(ds["median"])} <small>({ds["shops"]}店)</small>' if ds.get('shops') else '暂无直充样本'
        cat_trs.append(
            f'<tr><td><a href="/reports/{pid}-price-report/"><strong>{esc(cm["name"])}</strong></a></td>'
            f'<td>{off}</td><td class="quote-price">{d_txt}</td>'
            f'<td>{money(f_stat["median"]) if f_stat.get("count") else "—"}</td>'
            f'<td>{cm["count"]} 条</td><td><a class="text-link" href="/reports/{pid}-price-report/">报价报告{icon("ChevronRight")}</a></td></tr>'
        )
    matrix_html = f'''<div class="paper grid-box">
      <div class="context-note">{icon('Info')}<span>每日 4 轮（北京时间 03:30 / 09:30 / 15:30 / 21:30）自动采集并按商家去重统计（更新于 {day}），点击品类查看完整分布、常见问题与开放 JSON 接口。</span></div>
      <table class="quotes"><thead><tr><th>AI 订阅品类</th><th>官方参考价</th><th>直充带质保（去重中位）</th><th>成品号中位价</th><th>样本数</th><th>详细报告</th></tr></thead>
      <tbody>{''.join(cat_trs)}</tbody></table></div>'''
    total_samples = len(rows) + sum(c.get('count', 0) for c in cats.values() if c.get('freshness') == 'recent')
    return (
        f'<section class="block" id="databases">{section("原创数据与避坑数据库", "买号与代充避坑指南", "/guide/chatgpt-buy-guide/", "不卷口头承诺，只留可核验事实")}{cards_html}</section>'
        f'<section class="block" id="all-categories">{section(f"{len(cat_trs)} 类 AI 订阅近期行情总览", "多品类 JSON 接口", "/api/categories.json", f"覆盖 {total_samples} 条公开严选样本")}{matrix_html}</section>'
    )


def wizard_section(m):
    """Interactive 30-second AI subscription decision & anti-scam advisor embedded on homepage."""
    import v5_data as _v5d
    rows = m['quotes']
    direct_shop = _v5d.summarize_by_shop([r for r in rows if r['direct']])
    finished = _v5d.summarize(r for r in rows if r['delivery'] == _v5d.FINISHED)
    cats = _v5d.load_categories()
    own_map = {p['id']: p for p in m['own']}
    payload = {
        'chatgpt-plus': {
            'name': 'ChatGPT Plus', 'official': '$20/月（约 ¥145）',
            'direct': money(direct_shop['median']) if direct_shop['shops'] else '参考报告',
            'direct_shops': direct_shop['shops'],
            'finished': money(finished['median']) if finished['count'] else '—',
            'own': money(own_map['chatgpt-plus']['price']) if 'chatgpt-plus' in own_map else '',
            'pitfall': '低于 ¥100 的“标称直充”多为成品号或只保首登；已有有效订阅未到期时无法叠加覆盖，切勿把账号密码或验证码交给商家。',
            'report': '/reports/chatgpt-plus-price-report/', 'product': '/products/chatgpt-plus/'
        }
    }
    pitfalls = {
        'claude-pro': 'Anthropic 风控极严：充值后建议先在 Claude 网页版正常使用几天再用 Claude Code，且 Web 与 iOS 计费隔离不可直接迁移。',
        'gemini-pro': '购买 iOS 月卡或切换渠道前，必须确认 Google 账号当前无有效订阅，否则无法叠加且常在售后免责范围内。',
        'grok-plus': 'Grok Plus 存在半价资格限制，下单前务必先在账号内确认是否具备优惠资格。',
        'grok-premium': '核对兑换码适用地区（如美区）与接收账号状态，保留完整兑换录屏。',
        'cursor-pro': '注意区分 Cursor Pro 包月订阅与按量 API 额度，避免被低价共享号导致代码隐私泄露。'
    }
    products = {p['id']: p for p in m['products']}
    for pid, cm in cats.items():
        if not cm.get('count') or cm.get('freshness') != 'recent':
            continue
        p = products.get(pid, {})
        usd = p.get('official_price')
        ds = cm['direct_by_shop']
        f_stat = cm['finished']
        payload[pid] = {
            'name': cm['name'],
            'official': f'${usd:g}/月' if usd is not None else '见官方定价页',
            'direct': money(ds['median']) if ds.get('shops') else '暂无直充带质保样本',
            'direct_shops': ds.get('shops', 0),
            'finished': money(f_stat['median']) if f_stat.get('count') else '—',
            'own': money(own_map[pid]['price']) if pid in own_map else '',
            'pitfall': pitfalls.get(pid, '下单前请核对账号归属、质保天数与赔付边界，切勿交出密码或验证码。'),
            'report': f'/reports/{pid}-price-report/', 'product': f'/products/{pid}/'
        }
    total_samples=len(rows)+sum(c.get('count',0) for c in cats.values())
    opts = ''.join(f'<option value="{k}">{esc(v["name"])}</option>' for k, v in payload.items())
    return f'''<section class="block" id="advisor">
      {section("30 秒选型与避坑诊断", "完整避坑指南", "/guide/chatgpt-buy-guide/", f"点 3 下，结合今日 {total_samples} 条公开严选样本直接出方案")}
      <div class="paper grid-box" style="padding:20px 22px">
        <div class="filter" style="padding:0 0 14px;border-bottom:1px solid var(--line);display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px">
          <label style="display:flex;flex-direction:column;gap:6px;font-size:13px;color:var(--muted)">1. 想买哪个订阅？
            <select id="adv-plan" aria-label="选择AI订阅">{opts}</select></label>
          <label style="display:flex;flex-direction:column;gap:6px;font-size:13px;color:var(--muted)">2. 有无外币卡 / 美区苹果内购？
            <select id="adv-card" aria-label="支付条件"><option value="no">没有，需要国内方式开通</option><option value="yes">有可用外币卡或官方内购</option></select></label>
          <label style="display:flex;flex-direction:column;gap:6px;font-size:13px;color:var(--muted)">3. 你最看重什么？
            <select id="adv-goal" aria-label="核心诉求"><option value="safe">保留自己原号 + 30天稳妥质保</option><option value="cheap">短期测试 / 预算越低越好</option><option value="switch">老会员到期换渠道续费</option></select></label>
        </div>
        <div id="adv-out" style="margin-top:14px;line-height:1.7;font-size:14px"></div>
      </div>
      <script>
      (function(){{
        var DATA={script_data(payload)};
        var pEl=document.getElementById('adv-plan'),cEl=document.getElementById('adv-card'),gEl=document.getElementById('adv-goal'),out=document.getElementById('adv-out');
        if(!pEl||!out) return;
        function render(){{
          var d=DATA[pEl.value]||DATA['chatgpt-plus'],card=cEl.value,goal=gEl.value;
          var rec='',priceNote='';
          if(goal==='switch'){{
            rec='先在原计费平台（iOS 设置 / Google Play / 官网 Billing）取消自动续费，等当前周期完全到期降回免费版后再开通，防止重复扣费或无法叠加。';
            priceNote='官方参考价 '+d.official+' ｜ 本人号直充去重中位 '+d.direct;
          }}else if(card==='yes'&&goal!=='cheap'){{
            rec='优先直接走官方渠道直购（'+d.official+'），账号最安全、零第三方履约风险；若遇到绑卡被拒或 3DS 失败，先查本站故障案例库再决定是否换渠道。';
            priceNote='官方参考价 '+d.official+' ｜ 第三方直充去重中位 '+d.direct;
          }}else if(goal==='cheap'){{
            rec='若仅短期体验且不存重要记录，成品号今日中位价约 '+d.finished+'；但成品号非本人原号，存在找回与连坐风险，主力工作仍建议本人号直充（去重中位 '+d.direct+'）。';
            priceNote='成品号中位 '+d.finished+' ｜ 直充带质保去重中位 '+d.direct;
          }}else{{
            rec='推荐走「本人账号直充带质保」路线：今日独立商家去重中位价 '+d.direct+(d.direct_shops?'（'+d.direct_shops+' 家店样本）':'')+(d.own?'，数卡星球自营参考价 '+d.own:'')+'。下单前核对 30 天质保条款，切勿交出密码。';
            priceNote='直充带质保去重中位 '+d.direct+' ｜ 官方参考价 '+d.official;
          }}
          out.innerHTML='<p style="margin:0 0 8px"><strong>推荐方案（'+d.name+'）：</strong>'+rec+'</p>'
            +'<p style="margin:0 0 8px;color:var(--muted)"><strong>今日价带参考：</strong>'+priceNote+'</p>'
            +'<p style="margin:0 0 12px;color:#b45309"><strong>必看避坑提醒：</strong>'+d.pitfall+'</p>'
            +'<div style="display:flex;flex-wrap:wrap;gap:12px">'
            +'<a class="text-link" href="'+d.report+'">看 '+d.name+' 完整报价报告 →</a>'
            +'<a class="text-link" href="'+d.product+'">查看购买条件与条款 →</a>'
            +'<a class="text-link" href="/databases/renewal-compatibility/">查跨渠道续费兼容 →</a>'
            +'<a class="text-link" href="/databases/error-cases/">查报错排障案例库 →</a></div>';
        }}
        pEl.addEventListener('change',render);cEl.addEventListener('change',render);gEl.addEventListener('change',render);
        render();
      }})();
      </script>
    </section>'''


def home(m):
    asof=m['asof'][:16].replace('T',' ')
    body=f'''<div class="intro"><div class="planet-title"><i class="orbit-art" aria-hidden="true"></i><h1>海外 AI 订阅行情</h1>
    <p class="dateline"><i class="dot"></i>行情更新于 {asof} <span>北京时间</span></p></div>{search()}</div>
    <div class="overview" id="market">{lead(m)}{hot_list(m)}</div>
    {trust_section(m)}
    {comp(m)}{shop_section(m)}
    {wizard_section(m)}{trends(m)}{intel_section(m)}
    <section class="block" id="diag">{section('排障与选购指南','全部指南','/guide/')}{reads()}</section>
    <section class="method" id="method">{icon('Info')}<span>行情来自 CardNav 公开报价与本站自营报价，按交付方式和质保分别归类。商家标注不等于本站核验。</span>{btn("了解数据来源","/support/#method",i="ChevronRight")}</section>
    <section class="method" id="alerts">{icon('Send')}<span><strong>免费额度到期与降价补货提醒</strong>：Telegram 频道「AI免费额度雷达」每天核免费额度与限免到期，写清截止、门槛、绑卡冻结，也发行情异动与补货提醒，无群聊刷屏；不想装 Telegram 可订阅 RSS 每日行情。</span><a href="https://t.me/wzrjjl" target="_blank" rel="noopener noreferrer" data-event="channel_click" data-channel="telegram">关注免费额度雷达 @wzrjjl</a><a href="/feed.xml">RSS 每日行情</a><a href="/price-alerts/">价格变更提醒</a></section>
    <div id="faq" class="help-line"><a href="/faq/">常见问题</a>
    <a href="/guide/chatgpt-buy-guide/">买号与代充避坑</a>
    <a href="/databases/policy-changes/">政策变更库</a><a href="/databases/renewal-compatibility/">续费兼容库</a>
    <a href="/databases/warranty-history/">质保条款档案</a><a href="/databases/fulfillment/">真实履约库</a>
    <a href="/guide/ai-price-sites/">比价平台指南</a><a href="/reports/chatgpt-plus-price-report/">Plus 价格报告</a>
    <a href="/support/#terms">售后与退款</a><a href="/tools/expiry-reminder/">到期倒计时</a><a href="/tools/warranty-checker/">检查质保条款</a></div>'''
    day=m['asof'][:10]
    s=m['summary']
    direct_line=(f"{day} 采集的 {s['count']} 条本人账号直充带质保样本中，中位价为 {money(s['median'])}，"
                 f"区间 {money(s['min'])}–{money(s['max'])}。" if s['count']
                 else f"{day} 本期暂无符合直充带质保条件的样本。")
    home_graph=[
        {'@type':'Organization','name':'数卡星球','alternateName':'Shuka Planet',
         'url':DOMAIN+'/','logo':DOMAIN+'/assets/brand/planet.svg',
         'description':'AI订阅比价与价格数据：每日采集ChatGPT Plus、Claude、Gemini等公开报价，区分本人账号直充带质保与裸低价；自营ChatGPT Plus ¥128/月，拍下后按提示自助完成，质保30天、封号不保。',
         'sameAs':['https://github.com/xwdeshenghuo/ai-subscription-price-compare']},
        {'@type':'Dataset','name':'海外 AI 订阅每日行情数据集','url':DOMAIN+'/reports/chatgpt-plus-price-report/',
         'description':f'每日采集并分类统计 ChatGPT Plus 等海外 AI 订阅的公开报价，区分本人账号直充带质保与裸低价。{direct_line}',
         'dateModified':day,'inLanguage':'zh-CN',
         'creator':{'@type':'Organization','name':'数卡星球','url':DOMAIN+'/'},
         'distribution':{'@type':'DataDownload','encodingFormat':'application/json','contentUrl':DOMAIN+'/api/prices.json'}},
        {'@type':'FAQPage','mainEntity':[
            {'@type':'Question','name':'ChatGPT Plus 本人账号直充带质保现在大概多少钱？',
             'acceptedAnswer':{'@type':'Answer','text':direct_line+'完整分布与复算方式见 /reports/chatgpt-plus-price-report/。'}},
            {'@type':'Question','name':'数卡星球的比价数据如何区分直充带质保与裸低价？',
             'acceptedAnswer':{'@type':'Answer','text':'仅将明确充值到本人账号且商家标注质保的样本计入直充带质保组，其余成品号、共享号、资格型及未写明质保的报价在裸低价组单独展示，不混算中位价。'}},
            {'@type':'Question','name':'数卡星球的数据接口可以免费读取和复算吗？',
             'acceptedAnswer':{'@type':'Answer','text':'可以。本站公开 /api/prices.json、/api/history.json 与 /api/catalog.json，无需密钥即可按日核对和复算。'}}
        ]}
    ]
    own_plus=next((p for p in m['products'] if p['id']==PLUS),None)
    # Mobile sticky buy bar, same as the Plus/report pages: the home page is long and
    # its only priced buy CTA sits in the hero, so scrolled readers had no buy path.
    if own_plus:
        body+=(f'<div class="phone-dock"><small>自营 {money(own_plus["price"])} · 本人号直充 · 质保{esc(own_plus["warranty"])} · 需无有效订阅</small>{store_link(own_plus,True,with_price=True)}'
               +btn("购买条件",path(own_plus),i="ChevronRight",
                    event="article_to_product",pid=PLUS,channel="site")+'</div>')
    own_txt=f"自营 ChatGPT Plus {money(own_plus['price'])}/月（{own_plus['collected_at'][:10]} 核价）；" if own_plus and own_plus['price'] is not None else ''
    if s['count']:
        home_desc=(f"{day} 行情：ChatGPT Plus 本人账号直充带质保中位价 {money(s['median'])}（{s['count']} 条样本）。{own_txt}"
                   '对比 Claude、Gemini、Grok 等订阅价格、账号要求、质保范围与支付排障。')
    else:
        home_desc='对比 ChatGPT Plus、Claude、Gemini 等订阅的价格，查看账号要求、质保范围和支付排障指南。'
    return shell('/','ChatGPT Plus 代充价格与 AI 订阅比价',home_desc,body,graph=home_graph)

def intro(title,desc,side=''):
    return f'<div class="intro sub"><div><h1>{esc(title)}</h1><p>{esc(desc)}</p></div>{side}</div>'

def listed_link(p):
    """The own goods URL while the listing is on sale; '' otherwise."""
    from build_static import parse_stock
    if p.get('stock_state') == 'out' or parse_stock(p.get('stock'))[0] == 'out':
        return ''
    url=p.get('url') or ''
    if (p['price'] is None or p.get('stock_count')==0 or p.get('stock')=='缺货'
        or not re.fullmatch(r'https://www\.16688\.com\.cn/goods/G[0-9]+',url)):
        return ''
    return url

def own_status_note(p):
    """Explain the actual reason a public offer cannot be verified."""
    from build_static import parse_stock
    if p.get('stock_count') == 0 or parse_stock(p.get('stock'))[0]=='out' or p.get('stock_state')=='out':
        return '本款暂时缺货，可到商品页查看补货情况。'
    if conflict(p):
        return '店铺展示价与本站记录不一致，价格待核实。'
    if not goods_url(p):
        return '商品链接待核实，可进店查看其他商品。'
    if p.get('stock_state') != 'in':
        return '库存待核实，库存和付款方式以店铺页面为准。'
    if p.get('public_purchase_ready') is False or not p.get('payment_methods'):
        return '付款入口或支付方式待核实。'
    return '当前商品状态待核实，请查看说明。'


def payment_label(p):
    methods = p.get("payment_methods") or []
    return ("商品页显示：" + "、".join(methods) + "；实际以下单页为准") if methods else "支付方式待核实，以下单页为准"


def buyable(p):
    """The listing may be offered for purchase: the last check saw it in stock, it does not ask
    for the buyer's password and the latest shop price agrees with the ledger. A listing never
    proves seller authorization, which every page states next to the link."""
    stock=p.get('stock') or ''
    from build_static import parse_stock
    in_stock=parse_stock(stock)[0]=="in"
    return in_stock and p.get("stock_state","in")=="in" and bool(p.get('payment_methods')) and p.get('public_purchase_ready') is not False and bool(listed_link(p)) and not p.get('credentials_required') and not conflict(p)

def own_checked(m):
    """Latest per-item own price check date; items are checked on different days."""
    return max((p['collected_at'][:10] for p in m['own'] if p.get('collected_at')), default=m['own_data']['updated'])

SHOP_URL='https://www.16688.com.cn/shop/S833876'

def goods_url(p):
    url=p.get('url') or ''
    return url if re.fullmatch(r'https://www[.]16688[.]com[.]cn/goods/G[0-9]+',url) else ''

def entry_attrs(p):
    url=goods_url(p)
    event='own_listing_click' if url else 'own_shop_click'
    return f'href="{url or SHOP_URL}" target="_blank" rel="noopener" data-event="{event}" data-channel="16688" data-product="{esc(p["id"])}"'

def shop_entry(p):
    return btn('进入自营店',SHOP_URL,'btn primary','ArrowUpRight','own_shop_click',p['id'],'16688')

def store_link(p, compact=False, with_price=False):
    url=goods_url(p)
    if not url:
        return shop_entry(p)
    if buyable(p):
        label='立即购买'
        if with_price:
            label=f"{money(p['price'])} 立即购买"
        event='own_product_click'
    else:
        label='去店铺查看 Plus' if p['id']==PLUS else '去店铺查看商品'
        event='own_listing_click'
    return btn(label,url,'btn primary','ArrowUpRight',event,p['id'],'16688')

def selling_points(p):
    """What the shop states about its own listing. Only ledger text, never invented claims,
    and nothing for a listing that asks for the buyer's password."""
    if p['price'] is None or p.get('credentials_required'):
        return []
    return [h for h in p.get('highlights') or [] if h]+[p['conditions']]

def usage_note(p):
    """How the shop says its listing should be used; shown next to the offer, in the shop's words."""
    note=p.get('usage_note') or ''
    return f'<p class="usage-note">{icon("Info")}<span>{esc(note)}</span></p>' if note else ''

def listing_rows(pid):
    """店铺报价清单(data/chain_store_listings.json)中该品类的普通商家报价行。"""
    import json as _json
    try:
        data=_json.loads((HERE/'data/chain_store_listings.json').read_text(encoding='utf8'))
    except Exception:
        return ''
    rows=[r for r in data['items'] if r['category']==pid and str(r.get('stock') or '')!='缺货']
    if not rows:
        return ''
    trs=''.join(f'<tr><td><a href="{esc(r["url"])}" target="_blank" rel="nofollow sponsored noopener">{esc(data["shop"])}</a></td>'
                f'<td class="quote-price">{money(r["price"])}</td><td>{esc(r["title"])}'
                f'<span class="stock">交付：{esc(r.get("delivery_label") or "未知")} · 赔付：{esc(r.get("compensation") or "未知")} · {esc(r.get("fee_note") or "实付口径未明，以下单页为准")}</span></td>'
                f'<td>{esc(str(r.get("stock") or ""))}</td><td>{esc(data["platform"])}</td></tr>'
                for r in sorted(rows,key=lambda x:x['price']))
    return (f'<section class="block" id="market-snapshot"><div class="sec-head"><h2>公开报价</h2>'
            f'<span>{esc(data["updated"])} 核对，价格库存以下单页为准</span></div>'
            f'<div class="paper grid-box"><table class="quotes"><thead><tr><th>商家</th><th>报价（元）</th><th>商品</th><th>库存</th><th>平台</th></tr></thead>'
            f'<tbody>{trs}</tbody></table></div></section>')


# OpenPrice自建商城JSON-LD(2027-01-02):name须含品名+类型+时长要素,
# availability只按真实库存状态标,未知不标(不造假)。
SCHEMA_NAMES={
 'chatgpt-plus':'ChatGPT Plus 月付直充 本人账号 30天',
 'claude-pro':'Claude Pro 官方充值 CDK 本人账号 月付',
 'gemini-pro':'Gemini Google AI Pro iOS渠道月卡 本人账号 30天',
 'youtube-premium':'YouTube Premium 人工充值 本人账号 月付',
 'bundle-premium':'三合一Premium半价 自助兑换 月付',
 'codex-credits':'Codex 250额度 额度包 个人账号',
 'grok-plus':'Grok Plus CDK 美区半价资格 月付',
 'grok-premium':'Grok Premium CDK 美区兑换码 月付',
}
def schema_name(p):
    return SCHEMA_NAMES.get(p['id']) or f"{p['name']} {p.get('delivery') or ''} {p.get('period') or ''}".strip()
def schema_availability(p):
    state=p.get('stock_state')
    if state=='in': return 'https://schema.org/InStock'
    if state=='out': return 'https://schema.org/OutOfStock'
    return None
def own_product_schema(p):
    offer={'@type':'Offer','price':p['price'],'priceCurrency':'CNY',
           'url':listed_link(p) or DOMAIN+path(p),
           'seller':{'@type':'Organization','name':'数卡星球'}}
    av=schema_availability(p)
    if av: offer['availability']=av
    return {'@type':'Product','name':schema_name(p),
            'brand':{'@type':'Brand','name':p['brand']},
            'url':DOMAIN+path(p),'image':DOMAIN+'/assets/og-card.png',
            'offers':offer}
def own_itemlist(m):
    items=[own_product_schema(p) for p in m['own'] if p['price'] is not None]
    return {'@type':'ItemList','name':'数卡星球自营商品',
            'numberOfItems':len(items),
            'itemListElement':[{'@type':'ListItem','position':i,'item':it}
                               for i,it in enumerate(items,1)]}

def own(m):
    cards=[]
    for p in m['own']:
        pid=p['id']
        if pid=='bundle-premium':
            more=f'''<details class="conditions"><summary>权益与售后</summary><p>{esc(p['requirement'])}{esc(p['terms'])}{esc(p['limits'])}</p></details>'''
            detail=''
        else:
            more=''
            detail=btn('服务详情',path(p),i='ChevronRight')
        desc=p['requirement'] if pid in (PLUS,'chatgpt-go','gemini-pro','youtube-premium') else p['conditions']
        if pid in (PLUS,'chatgpt-go'):
            desc=('埃及区' if pid=='chatgpt-go' else '')+'个人免费账号，无有效订阅或自动续费'+('；拍下后按提示自助完成，约1分钟到账' if pid==PLUS else '')
        usage=usage_note(p)
        cards.append(f'''<article class="paper listing" id="{pid}">
        <div class="named">{logo(pid)}<h2>{esc(p["name"])}</h2></div>
        <div class="listing-value">{money(p["price"])} <small>/ {esc(p['period'])}</small></div>
        <p>{esc(desc)}{conflict(p)}</p>
        <dl><div><dt>交付方式</dt><dd>{esc(p['fulfillment'])}</dd></div><div><dt>交付标签</dt><dd>{esc(p.get('delivery_label') or '未知')}</dd></div><div><dt>赔付分级</dt><dd>{esc(p.get('compensation') or '未知')}</dd></div><div><dt>实付口径</dt><dd>{esc(p.get('fee_note') or '实付口径未明，以下单页为准')}</dd></div><div><dt>售后保障</dt><dd>{esc(p['warranty'])}</dd></div>
        <div><dt>库存状态</dt><dd>{esc(p['stock'])}（记录日期 {esc(p['stock_checked_at'] or '未知')}）</dd></div><div><dt>支付方式</dt><dd>{esc(payment_label(p))}</dd></div>
        <div><dt>核价日期</dt><dd>{esc(p['collected_at'][:10])}</dd></div></dl>{usage}{more}
        <div class="spread">{detail}{store_link(p,True,with_price=True)}</div></article>''')
    after=shop_entry({'id':''})+btn('售后与退款','/support/#terms','btn','ArrowRight','support_click')
    body=intro('自营商城',f'由数卡星球独立提供服务 · 逐件核价至 {own_checked(m)}（每件日期见商品卡）· 价格与库存以 16688 商品页为准',after)
    body+=f'''<div class="shop-filter"><div class="seg">
     <button aria-pressed="true" data-show="all">全部 {len(cards)}</button>
     <button aria-pressed="false" data-show="plans">订阅服务</button><button aria-pressed="false" data-show="credits">额度包</button></div>
     {btn("利益披露","/support/#disclosure",i="ChevronRight")}</div>
     <div class="listings">{''.join(cards)}</div>
     <section class="paper"><h2>购买前确认</h2><dl><div><dt>账号资格</dt><dd>先看每件商品适用账号；已有有效订阅、自动续费或资格不符时不要下单</dd></div><div><dt>交付与库存</dt><dd>交付方式见商品卡，价格与库存以16688商品页为准</dd></div><div><dt>保障分档</dt><dd>保障范围见商品卡；封号、额度、登录与网络问题通常不在保障内</dd></div><div><dt>续费确认</dt><dd>到期前3天确认是否续费，可用<a href="/tools/renewal-reminder/">续费提醒</a>；Plus不能提前叠加，掉会员后再买</dd></div></dl></section>
     <section class="paper"><h2>能不能拼车共享？先分流再买</h2><dl><div><dt>ChatGPT Plus / Claude Pro</dt><dd>个人订阅，无独立席位。共享登录会共用对话、设置与额度，不要把账号密码给他人；要独享选下方直充到自己账号。</dd></div><div><dt>Gemini / Google AI Pro</dt><dd>家庭组权益以 Google 官方资格与地区为准，成员用各自账号；下单前核对家庭组状态，已有订阅不要叠加。</dd></div><div><dt>多人办公</dt><dd>选官方 Team/Business，每人独立账号；个人拼车省的钱抵不过封号与隐私风险。</dd></div></dl></section>
     <section class="paper"><h2>2人同行，各自独立开通</h2><p>不是合租拼车：两人各自用自己的账号独立下单、独立交付。把下面这段发给朋友或群里，对方从链接进来选品，你不用垫付、不用共享账号。拼单优惠以16688商品页当时活动为准，无活动时按商品页价格下单。</p><button class="btn primary" type="button" onclick="copyPair(this)">复制同行邀请文案</button> <span id="pairMsg" aria-live="polite"></span><script>function copyPair(b){{var t='我准备开AI订阅，数卡星球自营Plus ¥128/月、Gemini ¥117/月、Claude Pro ¥153.36/月，各自独立账号开通不是合租，价格质保以商品页为准，一起看看：https://shukaplanet.com/own/?utm_source=pair&utm_campaign=pair_share';navigator.clipboard.writeText(t).then(function(){{document.getElementById('pairMsg').textContent='已复制，发给朋友即可。'}}).catch(function(){{document.getElementById('pairMsg').textContent=t}})}}</script></section>
     <p class="method">{icon('Info')}自营订单由数卡星球提供售后。下单前请在商品页核对账号资格、保障范围和退款规则。</p>'''
    return shell('/own/','自营商城','查看数卡星球自营订阅与额度商品的价格、适用账号、交付方式和售后范围。',body,'/own/',graph=[own_itemlist(m)])

GUIDANCE={
    'chatgpt-plus':('使用个人免费账号自助兑换。在订阅设置中核对套餐名称与到期日。','已扣款但会员未生效怎么办？','保留订单号和脱敏后的账单截图，在原订单页联系客服核查，避免重复付款。'),
    'chatgpt-go':('核对账号所在地区和可选套餐，兑换后检查档位名称和有效期。','如何确认地区是否适用？','这款商品仅限埃及区。以账号内显示的可选套餐为准。'),
    'gemini-pro':('核对接收权益的 Google 账号，在订阅设置中查看有效期。','已有订阅能直接叠加吗？','这款 iOS 月卡要求无有效订阅。原订阅导致未到账不在保障范围内。'),
    'youtube-premium':('请使用本人账号在 YouTube 内查看可选方案，保护登录凭据。','在哪里确认到账？','登录原账号，在购买记录或会员管理页核对套餐与到期日。'),
    'claude-pro':('核对本人账号的身份验证状态，兑换后查看权益和有效期。','未完成身份验证时能否使用？','店铺要求已通过身份验证。未完成时请先与店铺确认适用条件。'),
    'claude-max':('开通前检查账号订阅、账单和组织状态，开通后查看套餐与到期日。','资格不符可以退款吗？','店铺说明因账号不符合开通条件导致未到账，不予退款。'),
    'grok-plus':('确认账号具备半价资格，再按商品说明核对兑换结果。','如何判断半价资格？','以账号内的实际优惠提示为准。无法确认时请联系平台支持。'),
    'grok-premium':('核对美区兑换码、接收账号与到期日期。','必须具有半价资格吗？','这款 Premium 的商品说明未写明半价资格要求，请与店铺核对账号适用性。'),
    'codex-credits':('先检查会员状态与地区，兑换后核对可用额度的变化。','兑换后会开通 Plus 吗？','该商品仅增加个人使用额度，不含 Plus 订阅。')
}
REFERENCES={
    'cursor-pro':'请确认套餐在个人 Cursor 账号上开通。API 用量另行计费，不能直接与 Pro 月费比较。',
    'perplexity-pro':'确认 Pro 权益是否包含所需的积分，并核对积分重置时间和订阅周期。',
    'midjourney':'比较 Basic 与 Standard 时，请一并核对快速生成时长和续费周期。',
    'chatgpt-pro-100':'Pro 100 与 Pro 200 是不同档位，标题里的 5x/10x 写法各商家不一，下单前按官方档位与到期日核对。',
    'chatgpt-pro-200':'Pro 200 与 Pro 100 是不同档位，临期续费专用商品只适用于已有 Pro 账号，先核账号状态。',
    'claude-max-5x':'Max 5x 与 Max 20x 是不同档位，成品号交付的是他人注册账号，与本人账号代充不是一回事。',
    'gemini-ultra-5x':'Ultra 5x 与 Ultra 20x 是不同档位，家庭组席位不是自己账号开通，先核形态。',
    'gemini-ultra-20x':'Ultra 20x 与 Ultra 5x 是不同档位，家庭组席位不是自己账号开通，先核形态。',
    'gemini-plus':'Google AI Plus 是地区定价档，激活链接类商品与直充月卡形态不同，先核账号地区与交付方式。'
}

def product(m,p):
    pid=p['id']
    plus=pid==PLUS
    route=path(p)
    name=esc(p['name'])
    listed=p['price'] is not None
    if pid in GUIDANCE:
        steps,question,answer=GUIDANCE[pid]
        faq=[(question,answer)]
    else:
        steps='在官方页面核对套餐权限、计费周期和续费设置，付款后请保留订单凭据。'
        faq=[('有自营商品吗？','目前没有这款商品的自营报价，可通过官方渠道查看可选套餐。')]
    pro100_own = pid=='chatgpt-pro-100'
    if pro100_own:
        faq=[('有自营商品吗？','有。数卡星球自营 Pro100 ¥612/月，充自己账号、自动发货，购买链接见本页自营购买按钮；价格与库存以商品页为准。')]
    if plus:
        faq.append(('为什么有些报价更低？','成品号交付另一个账号，共享账号由多人使用，部分低价商品只保首次登录。请按账号归属和售后范围比较。'))
    risk=p['requirement'] if listed else REFERENCES.get(pid,steps)
    summary='个人额度包' if p['delivery']=='额度包' else ('月度订阅 · '+p['delivery'] if listed else '月度订阅 · 自营直充' if pro100_own else '套餐与价格参考')
    if pid=='claude-max': summary='月度订阅 · 20x'
    direct=store_link(p,with_price=True)
    official=btn('官方渠道',p['official_url'],'btn' if direct and not p['credentials_required'] else 'btn primary','ArrowUpRight','official_click',pid,'official')
    actions=(official+direct if p['credentials_required'] else direct+official)
    service=btn('售后说明','/support/#terms','text-link','ChevronRight','support_click',pid)
    price_cells=''
    if listed:
        unit='每月' if p['period']=='月' else '每 '+p['period']
        price_cells+=f'''<div class="our-value"><span>自营售价</span><strong>{money(p['price'])}</strong><small>{esc(unit)}</small></div>'''
    if plus:
        import v5_data as _vd2
        _ds2=_vd2.summarize_by_shop([q for q in m['quotes'] if q['direct']])
        _dedup2=(f" · 去重中位 {money(_ds2['median'])}（{_ds2['shops']} 店）"
                 if _ds2.get('shops') and _ds2.get('median') is not None else '')
        price_cells+=f'''<div><span>直充带质保中位价</span><strong>{money(m['summary']['median'])}</strong><small>{m['summary']['count']} 条同类报价{_dedup2}</small></div>'''
    if pro100_own:
        price_cells='<div class="our-value"><span>自营售价</span><strong>¥612</strong><small>每月</small></div>'+price_cells
    usd=p['official_price']
    hint='美元 / 月 · 美区' if pid=='youtube-premium' else '美元 / 月'
    price_cells+=f'''<div><span>官方参考价</span><strong>{'$'+number(usd) if usd is not None else '按档位'}</strong><small>{hint if usd is not None else '见官方定价页'}</small></div>'''
    note=f'自营核价 {p["collected_at"]}' if listed else ('数卡星球自营 Pro100 ¥612/月，充自己账号、自动发货；官方价格以当地结算页为准' if pro100_own else '官方价格以当地结算页为准')
    if plus: note+=' · 行情 '+m['asof'][5:16].replace('T',' ')
    protection='售后保障' if p['warranty']!='未注明' else '服务范围'
    tip=esc(p['terms']) if listed else esc(risk)
    if pid in (PLUS,'chatgpt-go') and p['warranty']=='30天':
        protection='30 天订阅保障'
        tip=tip.replace('开通后 30 天内，','保障从开通当天算起。')
    limits=f'''<details class="conditions"><summary>{'原有订阅、退款与开票' if plus else '更多适用条件与售后规则'}</summary><p>{esc(p["limits"])}</p></details>''' if p['limits'] else ''
    detail=f'''<dl><div><dt>服务商</dt><dd><a href="/support/#disclosure">数卡星球自营{icon('CircleHelp')}</a></dd></div>
        <div><dt>交付方式</dt><dd>{esc(p['fulfillment'])}</dd></div>
        <div><dt>库存状态</dt><dd>{esc(p['stock'])}（记录日期 {esc(p['stock_checked_at'] or '未知')}）</dd></div><div><dt>支付方式</dt><dd>{esc(payment_label(p))}</dd></div></dl>''' if listed else ''
    caution='<small>商品说明涉及账号密码，请勿分享登录凭据</small>' if p['credentials_required'] else ''
    if listed and not buyable(p):
        actions='<p class="offer-status" role="status">'+esc(own_status_note(p))+'</p>'+actions
    if pro100_own:
        actions=btn('自营购买 ¥612','https://www.16688.com.cn/goods/G33889672','btn primary','ArrowUpRight','own_product_click',pid,'16688')+official+btn('自营商城','/own/','btn','ChevronRight','own_product_view','','own')
    elif not listed:
        actions+=btn('自营商城','/own/','btn','ChevronRight','own_product_view','','own')
    points=selling_points(p)
    eligibility=''
    if (plus and listed and listed_link(p) and p['stock_count'] != 0 and not p['credentials_required']
        and p['url']=='https://www.16688.com.cn/goods/G36650209'
        and risk=='需使用个人免费账号，无有效订阅或自动续费，且没有零元、试用或异常低价开通记录。'):
        eligibility='''<div id="plus-check-v1" hidden><details class="conditions">
        <summary>这款 Plus 适合我的账号吗？</summary>
        <p>只在本页判断，不用提供账号、密码或验证码。</p>
        <label>现在是个人免费账号吗？<select><option value="">请选择</option><option value="y">是</option><option value="n">否</option><option value="?">不确定</option></select></label>
        <label>还有有效订阅或自动续费吗？<select><option value="">请选择</option><option value="y">有</option><option value="n">没有</option><option value="?">不确定</option></select></label>
        <label>曾有零元、试用或异常低价开通记录吗？<select><option value="">请选择</option><option value="y">有</option><option value="n">没有</option><option value="?">不确定</option></select></label>
        <p role="status" aria-live="polite">请逐项确认，答案不会上传。</p></details></div>'''
    # The offer comes before the exclusions; the exclusions still sit right below it.
    gain=('<div class="gain"><h3>自营提供</h3><ul>'+''.join(f'<li>{icon("Check")}{esc(h)}</li>' for h in points)+'</ul></div>') if points else ''
    body=f'''<div class="product-head named">{logo(pid)}<div><h1>{name}</h1><p>{esc(p["brand"])} · {esc(summary)}</p></div></div>
    <div class="product-grid">
    <section class="paper summary"><div class="spread"><h2>价格概览</h2>{median_note(m) if plus else ''}</div>
    <div class="values">{price_cells}</div>
    <p class="dateline">{icon("Clock3")} {esc(note)}</p>
    {gain}{usage_note(p)}{eligibility}
    {delivery_brief(p) if plus and listed else ''}<div class="cta">{caution}{actions}</div>
    <div class="tip">{icon("ShieldCheck")}<div><b>{protection if listed else '套餐选择'}</b><p>{tip}</p>{limits}</div></div>
    </section>
    <aside class="paper purchase"><div class="spread"><h2>{'适用条件' if listed else '自营购买' if pro100_own else '官方订阅'}</h2>{service if listed else ''}</div>
    <p>{esc(risk) if listed else '数卡星球自营 Pro100 ¥612/月，充自己账号、自动发货。下单前确认账号状态与套餐档位，价格与库存以商品页为准。' if pro100_own else '暂无自营报价。请在官方页面确认当前套餐、账号资格和付款方式。'}{conflict(p)}</p>
    {detail}</aside>
    </div>'''

    cat_market=None
    if plus:
        body+=trust_section(m)+comp(m,False)+trends(m)
    else:
        import v5_data as _v5d
        cat_market=_v5d.load_categories().get(pid)
        if cat_market and cat_market.get('count'):
            cm_day=cat_market['fetched_at'][:10]
            cm_d=cat_market['direct']
            cm_ds=cat_market['direct_by_shop']
            cm_f=cat_market['finished']
            _qs=list({(x.get('url'),x.get('title'),x.get('price')):x for x in cat_market.get('top_quotes',[])[:8]+[x for x in cat_market.get('top_quotes',[]) if x.get('own') or x.get('source')=='shop_listing']}.values())
            if (listed or pro100_own) and not any(x.get('own') for x in _qs):
                # Own product exists but is absent from collected quotes: inject its
                # row so the pin rule holds on every category comparison table.
                _qs.append({'shop':'数卡星球(16688店)','price':612 if pro100_own else p['price'],
                            'delivery':'本人账号直充','warranty':p['warranty'] if listed else '30天',
                            'url':listed_link(p) if listed else 'https://www.16688.com.cn/goods/G33889672',
                            'own':True,'source':'own','platform':'16688','title':p['name']})
            cm_rows=''.join(
                f'<tr><td>' + (f'<a href="{esc(q.get("url") or "#")}" target="_blank" rel="nofollow sponsored noopener">{esc(seller_name(q["shop"]))}</a>' + (' <b>本站自营·置顶</b>' if q.get('own') else '') if q.get('own') or q.get('source')=='shop_listing' else esc(seller_name(q["shop"])))
                + f'</td><td class="quote-price">{money(q["price"])}</td>'
                f'<td>{esc(q["delivery"])}</td><td>{esc(q["warranty"])}</td>'
                f'<td>{"自营清单" if q.get("own") else "店铺清单" if q.get("source")=="shop_listing" else {"cardnav":"CardNav","priceai":"PriceAI","independent":"独立站"}.get(q.get("source"),"来源未明")} / {esc(q.get("platform") or "未注明")}</td></tr>'
                for q in sorted(_qs,key=lambda x:(not x.get('own'),x['price']))
            )
            direct_txt=(f'中位价 {money(cm_d["median"])}（{cm_d["count"]} 条 / {cm_ds["shops"]} 家独立商家，去重中位 {money(cm_ds["median"])}，区间 {money(cm_d["min"])}–{money(cm_d["max"])}）'
                        if cm_d.get('count') else '本期暂无明确标注质保的本人号直充样本')
            fin_txt=(f'中位价 {money(cm_f["median"])}（{cm_f["count"]} 条，区间 {money(cm_f["min"])}–{money(cm_f["max"])}）'
                     if cm_f.get('count') else '本期暂无成品账号样本')
            body+=f'''<section class="block" id="market-snapshot">
              <div class="sec-head"><h2>公开市场报价快照（{cm_day}）</h2><span>{esc("历史参考 · 已过期" if cat_market.get("freshness") != "recent" else cat_market.get("source", "公开来源"))} · {cat_market["count"]} 条严选 / {cat_market["shops"]} 家店铺</span>{btn("查看完整报价报告",f"/reports/{pid}-price-report/",i="ChevronRight")}</div>
              <div class="paper grid-box">
              <div class="context-note">{icon('Info')}<span>本站自营行置顶并标注，其余第三方报价按真实价格排序，无第三方付费排名。{name} 公开样本统计（{cm_day}）：本人账号直充带质保 {direct_txt}；成品账号 {fin_txt}。第三方售后承诺未经本站逐项核验，实际以下单页为准。</span></div>
              <table class="quotes"><thead><tr><th>商家</th><th>报价（元）</th><th>交付方式</th><th>标注质保</th><th>数据来源</th></tr></thead>
              <tbody>{cm_rows}</tbody></table>
              </div></section>'''
            faq.append((f'{p["name"]} 国内市场报价大概多少钱？',
                        f'截至 {cm_day}，本站采集到 {cat_market["shops"]} 家店铺共 {cat_market["count"]} 条 {p["name"]} 公开报价。本人账号直充带质保：{direct_txt}；成品账号：{fin_txt}。完整公开数据见 /api/categories.json。'))
        else:
            body+=listing_rows(pid) or ('<p class="method">'+icon('Info')+'还没有足够的同类第三方报价，暂不展示价格走势。'+btn('查看其他商品','/products/')+'</p>')
    related=''.join(f'<a href="{path(r)}">{logo(r["id"])}{esc(r["name"])}{icon("ChevronRight")}</a>' for r in [a for a in m['products'] if a['id']!=pid and a["id"] in (PLUS,"claude-pro","gemini-pro","youtube-premium")][:3])
    faq_block=''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q,a in faq)
    body+=f'''<div class="block product-grid"><section class="paper info"><h2>交付与售后</h2><p>{esc(steps)} 异常时请保留订单与到账记录，联系原交易渠道核查。</p>
    {faq_block}<details><summary>谁负责处理售后？</summary><p>对应商家按订单处理。本站仅受理自营订单，具体范围见 <a href="/support/#terms">售后说明</a>。</p></details></section>
    <aside class="paper alternatives"><h2>相关订阅</h2>{related}</aside></div>
    <section class="block">{section('相关指南','全部指南','/guide/')}{reads()}</section>
    <div class="phone-dock">{caution}{actions}</div>'''
    schema={'@type':'Product','name':schema_name(p) if listed else p['name'],'brand':{'@type':'Brand','name':p['brand']},
            'description':steps,'url':DOMAIN+route,'image':DOMAIN+'/assets/og-card.png'}
    if p['price'] is not None:
        schema['offers']={'@type':'Offer','price':p['price'],'priceCurrency':'CNY',
                          'url':listed_link(p) or DOMAIN+route,
                          'seller':{'@type':'Organization','name':'数卡星球'}}
        _av=schema_availability(p)
        if _av: schema['offers']['availability']=_av
    elif pro100_own:
        # GSC Product snippets invalid without offers; own Pro100 ¥612 listing.
        schema['offers']={'@type':'Offer','price':612,'priceCurrency':'CNY',
                          'url':'https://www.16688.com.cn/goods/G33889672',
                          'availability':'https://schema.org/InStock',
                          'seller':{'@type':'Organization','name':'数卡星球'}}
    schemas=[schema]
    if faq:
        schemas.append({'@type':'FAQPage','mainEntity':[
            {'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in faq
        ]})
    warranty_label=p['warranty'] if p['warranty'].endswith('保障') else p['warranty']+'保障'
    desc=('ChatGPT Plus代充自营 ¥128/月，充到自己账号，付款后自助充值约一分钟，30天订阅保障。页内并列多家商家当日报价、质保与退款条件，下单前先比规格再比价。'
          if plus and listed else (f"数卡星球自营 {p['name']} {money(p['price'])}/{p['period']}（{p['collected_at'][:10]} 核价，{warranty_label}）。"
          if listed else '数卡星球自营 ChatGPT Pro 100 ¥612/月，充自己账号、自动发货。' if pro100_own else '')+steps+' '+risk)
    title=('ChatGPT Plus代充 ¥128/月｜充自己账号·30天质保·支付宝付款' if p['name']=='ChatGPT Plus' else p['name']+' 价格与购买条件')
    return shell(route,title,desc,body,'/#quotes',[('/products/','订阅比价')],p['name'],schemas)

def put(route,content,root=HERE):
    file=root/route.strip('/')/'index.html'
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_text(content,encoding='utf8',newline='\n')

def samples(m):
    put('/',home(m))
    put('/own/',own(m))
    p=next(p for p in m['products'] if p['id']==PLUS)
    put(path(p),product(m,p))

if __name__=='__main__':
    import v5_data
    from v5_history import enrich
    samples(enrich(v5_data.load()))
