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
    ('CreditCard','绑卡被拒，先查哪一步？','Your card has been declined',POST_CARD),
    ('CircleAlert','付款未获批准，如何排查？','Payment was not approved',POST_PAY),
    ('RefreshCw','自动续费失败怎么办？','付款方式被移除与重新订阅',POST_RENEW),
    ('ShieldCheck','直充和成品号怎么选？','核对账号归属、续费和质保','/tools/direct-vs-account/'),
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
    attrs = 'target="_blank" rel="noopener noreferrer nofollow"' if ext else ''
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
    badge=('<div class="foot-badge"><a href="https://openhunts.com" target="_blank" rel="noopener" title="OpenHunts Club">'
           '<img alt="OpenHunts Club Member" height="105" src="https://cdn.openhunts.com/badges/club.webp" style="width: 195px; height: auto;" width="486"></a></div>') if route=='/' else ''
    full=esc(title+' · 数卡星球')
    share=DOMAIN+'/assets/og-card.png'
    return f'''<!doctype html>
<html lang="{lang}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{full}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{DOMAIN+route}"><link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<script>if(location.hostname==='xwdeshenghuo.github.io' && location.pathname.startsWith('/ai-subscription-price-compare/'))location.replace(document.querySelector('link[rel=canonical]').href+location.hash)</script>
<meta name="theme-color" content="#ffffff"><meta property="og:site_name" content="数卡星球">
<meta property="og:title" content="{full}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="{'article' if active=='/guide/' else 'website'}"><meta property="og:url" content="{DOMAIN+route}"><meta property="og:image" content="{share}">
<link rel="stylesheet" href="/assets/market-v5.css"><link rel="stylesheet" href="/assets/reading-v5.css"><link rel="stylesheet" href="/assets/v5-trend.css">
<script type="application/ld+json">{script_data({'@context':'https://schema.org','@graph':nodes})}</script>
{analytics.head_snippet()}
<script defer src="/assets/market-v5.js"></script>{extra}</head>
<body id="top"><a class="skip" href="#main">跳至正文</a>
<header class="mast"><div class="wrap bar">{brand()}<nav aria-label="主导航" id="nav">{links}</nav>
<div class="actions"><a class="tg" data-event="channel_click" data-channel="telegram" target="_blank" rel="noopener noreferrer" href="https://t.me/wzrjjl">{icon("Send")} TG 日报</a>
<a class="btn primary" href="/tools/renewal-reminder/">{icon("Bell")}续费提醒</a>
<button class="menu" aria-label="菜单" aria-controls="nav" aria-expanded="false">{icon("Menu")}</button></div></div></header>
<main id="main" class="wrap">{trail(parts) if route!='/' else ''}{body}</main>
<footer class="base" id="warranty"><div class="wrap">
<div class="foot">
<div>{brand()}<p>独立的海外 AI 订阅比价与排障平台。<br>本站同时经营自营店，与各产品厂商无隶属关系。</p>{badge}</div>
<section><h2>订阅服务</h2><a href="/products/">全部商品</a><a href="/platforms/">服务平台</a><a href="/own/">自营商城</a><a href="/tools/price-alert-threshold/">降价监测</a></section>
<section><h2>数据与方法</h2><a href="/support/#method">来源与分类</a><a href="/merchants/">商家报价档案</a><a href="/support/#disclosure">利益披露</a><a href="/api/schema/">行情数据接口</a><a href="/submit/">报价纠错</a></section>
<section><h2>帮助中心</h2><a href="/guide/">排障与工具</a><a href="/posts/">文章列表</a><a href="/support/#terms" data-event="support_click">售后与退款规则</a><a href="/support/#privacy">隐私政策</a></section>
</div><div class="legal"><span>© 2026 数卡星球　Shuka Planet</span><span>价格与库存以原页面为准</span>
<a href="https://www.16688.com.cn/shop/S833876" target="_blank" rel="noopener noreferrer nofollow" data-event="own_product_click" data-channel="16688">16688 店铺信息 {icon('ArrowUpRight')}</a>
<a href="https://t.me/wzrjjl" target="_blank" rel="noopener noreferrer">Telegram 日报 {icon('ArrowUpRight')}</a></div>
</div></footer>
<dialog class="sheet" aria-labelledby="sheet-title"><div class="sheet-head"><h2 id="sheet-title">报价详情</h2><button aria-label="关闭" data-close>{icon('X')}</button></div><div id="sheet-content"></div></dialog>
</body></html>'''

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
    if seen is None or p['collected_at']!=checks['ledger'] or seen==p['price']:
        return ''
    return f'<span class="conflict">{checks["checked"]} 店铺展示 {money(seen)}，与台账不同，以店铺展示价为准。</span>'

def offer_note(p):
    if p['price'] is None:
        return '暂无自营商品，价格与适用条件请在官方页面核对。'
    return f'{esc(p["conditions"]).replace(",","，")}。{esc(p["terms"])}。'

def product_tile(p):
    return f'''<a href="{path(p)}" data-product="{p['id']}" data-event="own_product_click" data-channel="own" class="product-tile">
       <div class="named">{logo(p['id'])}<h3>{esc(p["name"])}</h3>{icon("ChevronRight")}</div>
       <div class="tile-price">{money(p["price"])} <small>/ {esc(p["period"])}</small></div>
       <p>{esc(p["conditions"]).replace(",","，")}{conflict(p)}</p></a>'''

def hot_list(m):
    items={p['id']:p for p in m['own']}
    rows=''.join(f'''<a href="{path(p)}" class="hot-row" data-event="own_product_click" data-product="{p['id']}" data-channel="own">
       {logo(p['id'])}<strong>{esc(p['name'])}</strong>
       <b>{money(p['price'])}</b><small>/ {esc(p['period'])}</small>{icon('ChevronRight')}</a>'''
       for pid in ['claude-pro','gemini-pro','youtube-premium','grok-plus'] if (p:=items.get(pid)))
    return f'''<section class="paper hot">{section("热门订阅","全部商品","/products/")}
      {rows}<p class="source-line">自营台账 · {m['own_data']['updated']}　{"部分价格有差异，见详情" if any(conflict(p) for p in m["own"]) else "价格以原页为准"}</p></section>'''

def price_header():
    return f'''<a href="/products/chatgpt-plus/" class="named">{logo(PLUS)}<h2>ChatGPT Plus</h2>{icon('ArrowUpRight')}</a>'''

def lead(m):
    from v5_chart import spark,change
    s=m['summary']
    prices=sorted(q['price'] for q in m['quotes'] if q['direct'])
    n=len(prices)
    if n and n%2==0:
        mid=f'中间两条 {money(prices[n//2-1])} / {money(prices[n//2])} 均值'
    elif n:
        mid=f'中间一条 {money(prices[n//2])}'
    else:
        mid='暂无同类报价'
    return f'''<section class="paper main-price">
       <div class="sec-head">{price_header()}<span class="source-line">CardNav · 自营台账</span></div>
       <div class="focus-data"><div><p>直充带质保 · 中位价</p>
       <div class="hero-value">{money(s["median"])}</div>
       {change(m["history"])}<p class="metric-sub">{s["count"]} 条同类报价 · {mid}</p></div>{spark(m["history"])}</div>
       <div class="mini-stats"><span>最低 <b>{money(s["min"])}</b></span><span>最高 <b>{money(s["max"])}</b></span>{btn("查看报价","#quotes",i="ArrowRight")}</div>
       </section>'''

def seller_name(text):
    clean=re.sub(r'[\U0001F000-\U0001FFFF\u2600-\u27bf\ufe0f\u200d]+', '',text).strip()
    return re.split(r'【|[,，|｜]|对接[马码]|---|  ',clean)[0].strip()[:20] or '查看商家名称'

def comp(m,all_products=True):
    rows=[]
    visible=0
    for position,q in enumerate(m['quotes']):
        visible+=int(q['direct'])
        hidden='' if q['direct'] and visible<=8 else ' hidden' 
        label=seller_name(q['shop'])
        extra=f'<span class="own-flag">自营</span>' if q['own'] else ''
        day=(q.get('collected_at') or '')[5:10]
        # verified 仅表示本站逐项核验履约；采集到商家标注不等于已核验。
        if q['verified']:
            status='已核验'
        elif q['own']:
            status=f'台账记录 · {day}'
        elif q.get('verification')=='商家标注':
            status=f'商家标注 · {day}采集'
        else:
            status=f'待核实 · {day}采集'
        stock=q['stock_text']
        source='自营台账' if q['own'] else 'CardNav'
        details={k:q.get(k,'') for k in ('shop','title','warranty','stock_text','url','platform','collected_at','delivery','risk','authorization','own','merchant_id','price','product_id','mode','verification')}
        details["position"]=position
        attrs=esc(script_data(details))
        rows.append(f'''<tr{hidden} data-mode="{'direct' if q['direct'] else 'bare'}" data-kind="{TYPES[q['delivery']]}" data-price="{q['price']}" data-stock="{int(stock=='有货')}" data-quote="{attrs}">
        <td><div class="seller">{esc(label)}{extra}</div><span class="stock {'yes' if stock=='有货' else ''}">{esc(stock)}</span></td>
        <td class="quote-price">{money(q['price'])}</td><td>{esc(q['delivery'])}</td><td>{esc(q['warranty'])}</td>
        <td>{esc(source)}<span class="source-extra"> / {esc(q['platform'])}</span></td>
        <td><span class="verification">{icon('CircleCheck' if q['verified'] else 'Clock3')}{status}</span></td>
        <td><button class="details" aria-label="查看{esc(label)}报价详情">详情{icon("ChevronRight")}</button></td></tr>''')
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
        <select aria-label="排序" class="sorting"><option value="asc">价格从低到高</option><option value="desc">价格从高到低</option></select>
      </div>
      <div class="context-note">{icon('Info')}<span>充值到本人账号，商家明确写有质保。报价为 {m['asof'][:10]} 采集的商家标注，第三方售后承诺未经本站逐项核验。</span></div>
      <table class="quotes"><thead><tr><th>商家 / 库存</th><th>报价（元）</th><th>交付方式</th><th>标注质保</th><th>数据来源</th><th>来源状态</th><th>操作</th></tr></thead>
      <tbody id="qBody">{''.join(rows)}</tbody></table>
      <div class="empty state" hidden>没有符合条件的报价。<button class="text-link" data-reset>清除筛选</button></div>
      <div class="pagination"><span aria-live="polite"></span><button aria-label="上一页">{icon("ChevronLeft")}</button><b></b><button aria-label="下一页">{icon("ChevronRight")}</button></div>
      </div></section>'''

def shop_section(m):
    indexed={p['id']:p for p in m['own']}
    tiles=''.join(product_tile(indexed[k]) for k in (PLUS,'claude-pro','gemini-pro','youtube-premium') if k in indexed)
    return f'''<section class="block" id="direct-express">
    {section('自营商城','查看全部','/own/', '数卡星球经营 · 未声称厂商官方授权')}
    <div class="paper tiles" id="vendors">{tiles}</div><a class="after-link" href="/support/#terms">{icon("ShieldCheck")}查看自营售后范围与退款说明{icon("ChevronRight")}</a>
    </section>'''

def trends(m):
    from v5_chart import render
    return render(m)

def home(m):
    asof=m['asof'][:16].replace('T',' ')
    body=f'''<div class="intro"><div><h1>海外 AI 订阅行情</h1>
    <p class="dateline"><i class="dot"></i>数据更新于 {asof} <span>北京时间</span></p></div>{search()}</div>
    <div class="overview" id="market">{lead(m)}{hot_list(m)}</div>
    {comp(m)}{shop_section(m)}{trends(m)}
    <section class="block" id="diag">{section('排障与选购指南','全部指南','/guide/')}{reads()}</section>
    <section class="method" id="method">{icon('Info')}<span>行情来自 CardNav 公开报价与本站自营台账，按交付方式和质保分别归类。商家标注不等于本站核验。</span>{btn("了解数据来源","/support/#method",i="ChevronRight")}</section>
    <div id="faq" class="help-line"><a href="/faq/">常见问题</a>
    <a href="/support/#terms">售后与退款</a><a href="/tools/expiry-reminder/">到期倒计时</a><a href="/tools/warranty-checker/">检查质保条款</a></div>'''
    return shell('/','海外 AI 订阅比价与价格走势','对比 ChatGPT Plus、Claude、Gemini 等订阅的价格，查看账号要求、质保范围和支付排障指南。',body)

def intro(title,desc,side=''):
    return f'<div class="intro sub"><div><h1>{esc(title)}</h1><p>{esc(desc)}</p></div>{side}</div>'

def own(m):
    cards=[]
    for p in m['own']:
        pid=p['id']
        detail=btn('去16688购买',p['url'],'btn',i='ChevronRight',event='own_product_click',pid=pid,channel='16688') if '/goods/' in p['url'] else btn('到店铺核对',p['url'],'btn',i='ChevronRight',event='own_product_click',pid=pid,channel='16688')
        cards.append(f'''<article class="paper listing" id="{pid}">
        <div class="named">{logo(pid)}<h2>{esc(p["name"])}</h2></div>
        <div class="listing-value">{money(p["price"])} <small>/ {esc(p['period'])}</small></div>
        <p>{esc(p["conditions"]).replace(",","，")}{conflict(p)}</p>
        <dl><div><dt>交付类型</dt><dd>{esc(p['delivery'])}</dd></div><div><dt>标注质保</dt><dd>{esc(p['warranty'])}</dd></div>
        <div><dt>台账库存</dt><dd>{esc(p['stock'])}</dd></div></dl>
        <div class="spread"><span>{icon("Clock3")}授权{esc(p['authorization'])}</span>{detail}</div></article>''')
    after=btn('售后与退款','/support/#terms','btn','ArrowRight','support_click')
    body=intro('自营商城',f'数卡星球经营 · 台账更新于 {m["own_data"]["updated"]} · 仅展示记录，价格及库存以原页为准。',after)
    body+=f'''<div class="shop-filter"><div class="seg">
     <button aria-pressed="true" data-show="all">全部 {len(cards)}</button>
     <button aria-pressed="false" data-show="plans">订阅服务</button><button aria-pressed="false" data-show="credits">额度包</button></div>
     {btn("利益披露","/support/#disclosure",i="ChevronRight")}</div>
     <div class="listings">{''.join(cards)}</div>
     <p class="method">{icon('Info')}请在原商品页核对资格、库存和售后范围。页面未确认的条件需向店铺单独核实。</p>'''
    return shell('/own/','自营商城','数卡星球经营的订阅与额度商品，逐项展示台账价格、条件、库存和质保说明。',body,'/own/')

# Editorial guidance complements, but never replaces, the dated product ledger.
GUIDANCE={
    'chatgpt-go':('确认账号所在地区和可选套餐，开通后核对档位名称与有效期。','Go 与 Plus 的可用功能和额度可能不同，请在账号的订阅页面确认。','如何确认地区是否适用？','以账号内显示的可选档位为准。地区不匹配时请咨询官方支持。'),
    'gemini-pro':('核对交付渠道及接收权益的 Google 账号，开通后在订阅设置中查看有效期。','请先区分个人订阅、家庭组席位和具有资格限制的套餐，确认权益归属。','质保覆盖哪些问题？','请按商品页标明的期限和范围核实掉订处理方式。未注明的退款与补发规则需另行确认。'),
    'youtube-premium':('自营台账标注人工发货，具体交付步骤和等待时间请在原交易页确认。','核对账号地区及个人或家庭方案。家庭组席位的管理权限由组织者掌握。','在哪里确认到账？','登录原账号，在购买记录或会员管理页核对套餐与到期日。'),
    'claude-pro':('先查看本人账号的身份核验状态，再按原订单说明核对兑换结果。','台账要求账号已通过 KYC 身份核验，且不含封号保障。请勿将登录密码或验证码交给他人。','未完成身份核验时能否使用？','这条自营记录明确要求已通过身份核验。其他渠道的要求请单独核实。'),
    'grok-plus':('先确认账号已具备该优惠资格，再核对订单中的兑换方式与生效日期。','该自营档位有半价资格限制。请先在账号订阅页查看可用方案。','如何判断资格？','以账号内的实际优惠提示为准。无法确认时请联系平台支持。'),
    'grok-premium':('按原交易页说明核对兑换方式、接收账号与到期日期。','请区分不同档位的适用条件，确认质保覆盖事项。','必须具有半价资格吗？','本条自营记录写明非半价账号可用。下单前仍需核对账号与商品规格。'),
    'codex-credits':('按原订单说明核对兑换账号，兑换后检查可用额度的变化。','额度与月度订阅分别计费。台账明确标注 Free 账号不可用。','兑换后会开通 Plus 吗？','该商品只记录额度，未包含开通 Plus 订阅的承诺。')
}

def product(m,p):
    pid=p['id']
    plus=pid==PLUS
    route=path(p)
    name=esc(p['name'])
    _,_,_,anchor,_,_,steps,risk,faq=INFO.get(pid,(pid,p['name'],'','按档位',None,None,'高客单商品，下单前向店铺核对资格、交付与售后。','价格高，先核对账号资格与质保范围再付款。',[('为什么先核对？','直达链接与售后范围未逐项核实前，不主动推广购买。')]))
    if plus:
        risk='成品号需要换号。仅保首次登录的商品未必涵盖后续订阅失效。请勿把验证码或密码交给商家。'
        steps='本人账号直充。先确认订单对应的账号和套餐，完成后在订阅设置中核对档位及到期日。'
        faq=[('如何确认已经开通？','登录原账号，在设置中核对套餐名称与到期日。若订单显示成功但权益未更新，请先联系原店铺，避免重复付款。'),('为什么有些报价更低？','成品号、共享账号和需要特定资格的商品适用条件不同。比较时还要看是否只保证首次登录，以及订阅失效后由谁负责。')]
    elif pid in GUIDANCE:
        steps,risk,question,answer=GUIDANCE[pid]
        faq=[(question,answer)]
    else:
        steps='在官方页面核对套餐授予的权限、计费周期和续费设置，付款后请保留订单凭据。'
        risk={
            'cursor-pro':'请确认套餐是在个人 Cursor 账号上开通，另行售卖的 API 用量不能直接对比 Pro 月费。',
            'perplexity-pro':'确认 Pro 权益是否包含所需的积分，并核对积分重置时间及订阅周期。',
            'claude-max':'高客单，先核对资格与售后。','midjourney':'比较 Basic 与 Standard 时，请一并核对快速生成时长和续费周期。共享席位需另查账号权限。'
        }[pid]
        faq=[('为什么看不到自营价格？','当前自营台账没有该商品记录，暂无可核对的报价与交付条件。')]
    price=money(p['price'])
    advisory=offer_note(p)+conflict(p)
    period=esc(p['period'])
    summary=('额度包' if p['delivery']=='额度包' else '月度订阅')
    summary+=' · '+(p['delivery'] if p['delivery'] not in ('待核实商品','额度包') else ('交付待核实' if p['price'] is not None else '官方参考'))
    if p['delivery']=='额度包': summary=period+' · 按量计费'
    direct=btn('16688自营购买',p['url'],'btn primary','ArrowUpRight','own_product_click',pid,'16688') if p.get('url') and '/goods/' in p['url'] else (btn('到店铺核对',p['url'],'btn primary','ArrowUpRight','own_product_click',pid,'16688') if p.get('url') else '')
    own_link=btn('查看官方渠道',p['official_url'],'btn','ArrowUpRight','official_click',pid,'official')
    body=f'''<div class="product-head named">{logo(pid)}<div><h1>{name}</h1><p>{esc(p["brand"])} · {esc(summary)}</p></div></div>
    <div class="product-grid">
    <section class="paper summary"><h2>价格概览</h2>
    <div class="values">
      <div><span>官方参考价</span><strong>{('$'+number(p['official_price'])) if p['official_price'] is not None else '按档位'}</strong><small>{esc(anchor) if p["official_price"] is None else ("美元 / 月 · 美区" if pid=="youtube-premium" else "美元 / 月")}</small></div>
      <div><span>自营台账价</span><strong>{price}</strong><small>{esc(p['collected_at']) or '暂无台账'}</small></div>
      <div><span>直充带质保中位价</span><strong>{money(m["summary"]["median"]) if plus and m["summary"]["count"] else '暂无样本'}</strong><small>{(str(m["summary"]["count"])+" 条同类报价") if plus else "不与其他套餐混算"}</small></div></div>
    <p class="dateline">{icon("Clock3")} {m['asof'][:16].replace('T',' ')+' · CardNav 与自营台账' if plus else "来源为站内商品资料与自营台账，官方价格请以当地页面为准"}</p>
    <div class="tip">{icon("ShieldCheck")}<div><b>购买前留意</b><p>{esc(risk)}</p></div></div>
    </section>
    <aside class="paper purchase"><h2>购买条件</h2><p>{advisory}</p>
    <dl><div><dt>交付方式</dt><dd>{esc(p['delivery'])}</dd></div>
    <div><dt>台账库存</dt><dd>{esc(p['stock'])}</dd></div>
    <div><dt>授权性质</dt><dd>{esc(p['authorization'])}</dd></div></dl>
    <div class="pair">{direct}{own_link}{btn('售后说明','/support/#terms','btn','','support_click',pid)}</div></aside>
    </div>'''
    if plus:
        body+=comp(m,False)+trends(m)
    else:
        body+='<p class="method">'+icon('Info')+'还没有足够的同类第三方报价，暂不展示价格走势。'+btn('查看其他商品','/products/')+'</p>'
    related=''.join(f'<a href="{path(r)}">{logo(r["id"])}{esc(r["name"])}{icon("ChevronRight")}</a>' for r in [a for a in m['products'] if a['id']!=pid and a["id"] in (PLUS,"claude-pro","gemini-pro","youtube-premium")][:3])
    faq_block=''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q,a in faq)
    body+=f'''<div class="block product-grid"><section class="paper info"><h2>交付与售后</h2><p>{esc(steps)} 异常时请保留订单与到账记录，联系原交易渠道核查。</p>
    {faq_block}<details><summary>谁负责处理售后？</summary><p>对应商家按订单处理。本站仅受理自营订单，具体范围见 <a href="/support/#terms">售后说明</a>。</p></details></section>
    <aside class="paper alternatives"><h2>相关订阅</h2>{related}</aside></div>
    <section class="block">{section('相关指南','全部指南','/guide/')}{reads()}</section>
    <div class="phone-dock">{direct}{btn('查看报价' if plus else '核对售后','#quotes' if plus else '/support/#terms','btn','')}</div>'''
    schema={'@type':'Product','name':p['name'],'brand':{'@type':'Brand','name':p['brand']},
            'description':steps,'url':DOMAIN+route,'image':DOMAIN+'/assets/og-card.png'}
    if p['price'] is not None:
        schema['offers']={'@type':'Offer','price':p['price'],'priceCurrency':'CNY','url':DOMAIN+route,
                          'seller':{'@type':'Organization','name':'数卡星球'}}
    return shell(route,p['name']+' 价格与购买条件',steps+' '+risk,body,'/#quotes',[('/products/','订阅比价')],p['name'],[schema])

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
