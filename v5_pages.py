"""Shared publication pass. Keep the existing Markdown and calculator generators."""
import html
from pathlib import Path
import re
from urllib.parse import urlparse
import v5_site as ui
from v5_site import shell, esc, icon, put, path, btn, HERE, intro, section, DOMAIN
import v5_copy

def contents(markup):
    found=[]
    def add(match):
        attrs,name=match.groups()
        node=re.search(r'\bid="([^"]+)"', attrs)
        key=node[1] if node else 'section-'+str(len(found)+1)
        found.append((key,re.sub(r'<.*?>','',name)))
        return '<h2'+(attrs if node else attrs+' id="'+key+'"')+'>'+name+'</h2>'
    markup=re.sub(r'<h2([^>]*)>(.*?)</h2>',add,markup,flags=re.S)
    toc=''.join(f'<a href="#{k}">{label}</a>' for k,label in found)
    return markup,('<nav class="toc" aria-label="本页目录"><h2>本页目录</h2>'+toc+'</nav>' if len(found)>1 else '')

def _own_strip(p,english):
    """One line under the standfirst: the own listing for this topic and a direct link."""
    if not p or not ui.buyable(p):
        return ''
    name=f'<a href="{path(p)}" data-event="own_product_view" data-channel="own" data-product="{p["id"]}">{esc(p["name"])}</a>'
    if english:
        text=f'<b>Shuka Planet store</b>{name}<span class="own-price">{ui.money(p["price"])}</span><span>/ month · terms in Chinese</span>'
    else:
        text=f'<b>自营</b>{name}<span class="own-price">{ui.money(p["price"])}</span><span>{esc(p["conditions"])}</span>'
    return f'<p class="own-strip">{text}{ui.store_link(p,True)}</p>'

def _own_card(p,english):
    """Sidebar block for content pages: the buyable own listing, or the reason it is not offered."""
    if p and ui.buyable(p):
        name=f'<b><a href="{path(p)}" data-event="own_product_view" data-channel="own" data-product="{p["id"]}">{esc(p["name"])}</a></b>'
        return (f'<div class="own-offer">{name}<span class="own-price">{ui.money(p["price"])} <small>/ '
                f'{"month" if english else "月"}</small></span>'
                +('' if english else f'<small>{esc(p["conditions"])}</small>')
                +f'{ui.store_link(p,True)}{btn("Terms" if english else "服务详情",path(p),i="ChevronRight")}</div>')
    if p:
        if p.get('credentials_required'):
            note=('The seller asks for your password. Never share your password or verification codes. '
                  'Use the official channel instead.' if english else
                  '店铺要求提供账号密码。请勿分享密码或验证码，建议使用官方渠道。')
        else:
            note=('The price, stock or payment status is not currently confirmed. Read the listing notice before paying.' if english
                  else ui.own_status_note(p))
        name=f'<b><a href="{path(p)}">{esc(p["name"])}</a></b>'
        return f'<div class="own-offer">{name}<small>{note}</small>{ui.shop_entry(p)}{btn("Read the notice" if english else "查看说明",path(p))}</div>'
    note='This plan has no own listing yet.' if english else '这款商品暂无自营报价。'
    label='Own store' if english else '逛自营商城'
    return f'<div class="own-offer"><small>{note}</small>{btn(label,"/own/","btn primary",i="ArrowRight",event="own_product_view",channel="own")}</div>'

def article(m,url,title,desc,markup,day,kind='指南',footer='',active='/guide/',related=None,faq=(),extra=''):
    """`related` names the product a page is about when the title does not say it; `faq` is the
    visible question-and-answer list at the end of the page, repeated as structured data."""
    english=url.startswith('/en/')
    parent=('/en/','English') if english else ('/posts/','文章列表') if kind=='文章' else ('/guide/','排障与工具')
    parent_list=[] if active=='/support/' or url==parent[0] else [parent]
    tool=kind=='工具'
    # Existing calculators expect the original element IDs and their inline scripts.
    markup=re.sub(r'<style[^>]*>.*?</style>', '', markup,flags=re.S)
    markup=re.sub(r'<label>(.*?)</label>\s*<(input|select|textarea) id="([^"]+)"',r'<label for="\3">\1</label><\2 id="\3"',markup)
    markup,toc=contents(markup)
    related=related or next((p for p in m['products'] if p['name'].lower() in title.lower()),None)
    if not related:
        key=next((k for k in ('gemini','claude','youtube','grok','codex','perplexity','cursor','midjourney') if k in url+title.lower()),'chatgpt')
        related=next(p for p in m['products'] if p['id'].startswith(key))
    links=btn(related['name'],path(related),i='ArrowUpRight')+btn('订阅比价','/#quotes',i='ChevronRight')+btn('售后与退款','/support/#terms',i='ChevronRight')
    # Service and API pages explain the store; they do not sell in passing.
    selling=url not in ('/support/','/api/schema/')
    own={p['id']:p for p in m['own']}.get(related['id'])
    strip=_own_strip(own,english) if selling else ''
    card=_own_card(own,english) if selling else ''
    asides=f'<aside>{toc}<div class="takeaways"><h2>相关服务</h2>{card}{links}</div></aside>'
    if not footer and not english and url!='/support/':
        footer='<section class="block">'+section('更多指南','全部文章','/posts/')+ui.reads()+'</section>'
    source='数卡星球编辑整理' if not tool else '数卡星球工具'
    if url=='/support/': source='数卡星球服务说明'
    by=(f'Updated {day} · Shuka Planet' if english else
        f'{"发布" if kind=="文章" else "更新"}于 {day}　·　{source}')
    if 'CardNav' in markup or '中位' in markup:
        by+='　·　<a href="/support/#method">行情来源</a>'
    main=f'''<div class="reader paper"><article>
       <h1>{esc(title)}</h1><p class="by">{icon('Clock3')}{by}</p>
       <p class="standfirst">{esc(desc)}</p>{strip}
       <div class="prose tool">{markup}</div></article>{asides}</div>{footer}'''
    schema=[{'@type':'FAQPage','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in faq]}] if faq else []
    if url=='/support/':
        schema.append({'@type':'Organization','name':'数卡星球','url':DOMAIN+'/','email':'shukaplanet@muse.ai','contactPoint':{'@type':'ContactPoint','contactType':'customer support','email':'shukaplanet@muse.ai','url':DOMAIN+'/support/','hoursAvailable':'12:00-22:00'}})
    if not tool and url!='/support/':
        schema.append({'@type':'Article','headline':title,'description':desc,
           'mainEntityOfPage':DOMAIN+url,'dateModified':day,'author':{'@type':'Organization','name':'数卡星球','url':DOMAIN+'/support/'}})
    return shell(url,title,desc,main,active,parent_list,graph=schema,extra=extra,lang='en' if english else 'zh-CN')

def support(m):
    return article(m,'/support/','数卡星球客服与联系方式','数卡星球客服与联系方式：品牌邮箱 shukaplanet@muse.ai，官网 shukaplanet.com，16688 店铺 https://www.16688.com.cn/shop/S833876，店铺客服 12:00–22:00，自动发货 24 小时。先确认订单来自哪一家店，自营订单按原订单规则核查。',f'''<h2 id="contact-first">数卡星球客服与联系方式</h2>
    <p>买之前想确认、买之后要售后，都能找到人。品牌邮箱：<a href="mailto:shukaplanet@muse.ai">shukaplanet@muse.ai</a>；官网：<a href="https://shukaplanet.com/">shukaplanet.com</a>；16688 店铺：<a href="https://www.16688.com.cn/shop/S833876" target="_blank" rel="noopener">https://www.16688.com.cn/shop/S833876</a>（店内消息即店铺客服）。店铺客服服务时间 12:00–22:00；自动发货 24 小时，拍下按提示自助完成，约一分钟到账。</p>
    <p>自营 ChatGPT Plus ¥128/月，充到你自己的账号，简单直接充值，质保30天、封号不保；个人卖家开不出增值税发票，需要发票请先确认再下单。防骗提醒：只认本页公布的联系方式，任何自称客服向你要密码或验证码的，都是骗子。</p>
    
    <h2 id="terms">自营售后与退款</h2>
    <ol><li>在原交易平台找到订单，核对商品、付款时间和质保期限。保存订单号、报错截图和到账记录。</li>
    <li>优先联系原订单内的店铺客服，或发品牌邮箱 shukaplanet@muse.ai。仅向经确认的客服私下提交必要的脱敏材料。</li>
    <li>在订单标明的质保期内，如因充值未成功、代充操作失误或开通异常导致无法正常使用，可申请核查。确认符合范围后，按对应订单规则补发或处理。</li></ol>
    <blockquote>因账号自身使用环境、网络或 IP 变动、违规操作，或上游风控调整、政策变更、封号等非代充环节原因造成的异常，不在质保赔付范围内。</blockquote>
    <p>退款资格、金额、到账时间依订单约定及交易平台处理结果而定。未明示的条款以16688商品页及订单约定为准。不要在公共频道发布订单号、验证码、令牌、账号密码或支付资料。</p>
    <h3>ChatGPT Plus 和 Go 的订阅保障</h3>
    <p>自营订单自开通起 30 天内保障订阅，账号封号、违规等情形除外；具体处理方式以下单页商品说明为准。请在原订单页向客服提交订单号和脱敏后的账单截图。店铺标注服务时间为 12:00–22:00。</p>
    <p>开通后不支持无理由退款或换号。另行申请官方退款时，需待店铺实际收到退款，扣除 20% 手续费后转退。其他商品的保障范围和退款规则请查看对应商品详情。</p>
    <h2 id="method">报价来源与分类</h2>
    <p>市场报价采自 CardNav 公开列表与站内补充记录。按现有严选规则筛选来源及样本，再根据标题与规格识别商品。最近采集于 {m['asof'][:16].replace('T',' ')}（北京时间）。库存未知时不推定有货。</p>
    <p>自营报价来自 16688 数卡星球店铺，逐件核对，最新核价日期为 {ui.own_checked(m)}，每件日期见对应商品页。与原页有差异时，请以原交易页的商品规格、价格及库存为准。官方价格是对应档位的参考值，实际币种和税费依当地结算页而定。</p>
    <ul><li><b>本人账号直充</b>在已有账号上开通。成品账号交付另一个账号，共享账号由多人使用。</li>
    <li><b>资格型商品</b>有明确前置条件，额度包按使用量计费。信息不清或互相矛盾的记录列为待核实商品。</li>
    <li><b>直充带质保</b>仅计算交付给本人账号、明确写明质保且符合统计规则的样本。中位价取排序后的中间值，偶数条取中间两项的平均值。其余在裸低价组单独查看，部分也标有质保。</li></ul>
    <p>质保期限摘录自商品说明，核验状态另列。商家自述、在售记录与本站核验各有区别。本站不为第三方履约背书。</p>
    <h2 id="disclosure">关于数卡星球与利益披露</h2>
    <p>数卡星球提供海外订阅价格比较、排障指南与计算工具。本站独立运营，与各产品厂商无隶属关系。<a href="/own/">自营商城</a>由本站经营，自营成交及续费可能为本站带来收入。比价表自营行置顶并标注「本站自营·置顶」；其余第三方报价按真实价格升序，无第三方付费排名；自营独立入口在自营商城。自营商品由数卡星球独立提供，非厂商直营，厂商授权情况尚未核实。</p>
    <h2 id="privacy">隐私政策</h2>
    <p>搜索词在浏览器内匹配。本站用 Umami 统计访问、商品浏览、筛选和跳转，搜索事件只记录结果类别等必要信息。点击量与真实订单分开统计。浏览器中的提醒和工具数据可通过清除对应站点数据移除。</p>
    <p>外部平台按各自政策处理你提交的资料。本站不在比价页收取账号凭证或支付信息。</p>
    <h2 id="contact">联系我们与报价纠错</h2>
    <p>发现过期报价或商品分类错误，可从 <a href="/submit/">报价纠错</a> 提交公开来源、记录时间及差异。涉及订单的问题请走原订单售后渠道。</p>''',
    max(m['asof'][:10],m['own_data']['updated']),active='/support/')

def catalog(m):
    rows=[]
    for p in m['products']:
        buy=ui.store_link(p,True,with_price=True)
        attrs=ui.entry_attrs(p) if ui.goods_url(p) else f'href="{path(p)}"'
        rows.append(f'''<div class="catalog-row"><a class="catalog-main" {attrs}>{ui.logo(p['id'])}
        <strong>{esc(p['name'])}</strong><span>{esc(p['conditions']).replace(',', '，')}{ui.conflict(p)}</span>
        <b>{ui.money(p['price'])}</b>{icon('ChevronRight')}</a>{buy}</div>''')
    main=intro('全部订阅与额度','自营售价 · 逐件核价至 '+ui.own_checked(m)+'　可直接购买，或进入详情查看交付条件与官方渠道。',ui.search())
    return shell('/products/','订阅商品与价格目录','比较不同订阅的自营售价、适用条件、额度及官方渠道。',main+'<div class="paper catalog">'+''.join(rows)+'</div>','/#quotes',crumb='订阅比价',graph=[ui.own_itemlist(m)])

def directory(items,blog=False):
    if blog:
        title,desc='文章列表','从具体报错到订阅选择，按问题查找解决方法。'
        body=intro(title,desc,ui.search())
        def entry(u,d):
            return f'<a class="story" href="{u}"><small>{d[3]}　·　{d[4]}</small><h2>{esc(d[0])}</h2><p>{esc(d[1])}</p></a>'
        entries=sorted(((u,d) for u,d in items.items() if d[4] in ('指南','文章') and u.startswith(('/guide/','/posts/'))),key=lambda x:(x[1][4]=='文章',x[1][3]),reverse=True)
        body+='<div class="paper stories">'+''.join(entry(u,d) for u,d in entries)+'</div>'
    else:
        title,desc='排障指南与工具','输入报错原文或商品名，查找解决步骤、选购指南和订阅工具。'
        body=intro(title,desc,ui.search())+ui.reads()
        sets=[('支付与续费','payment'),('选购与订阅','plans'),('实用工具','tools'),('文章与资料','docs'),('English','en')]
        groups={k:[] for _,k in sets}
        for u,d in items.items():
            k='docs'
            if u.startswith('/guide/'):
                k='payment' if re.search('error|billing|renewal|payment|declined',u) else 'plans'
            elif u.startswith('/tools/'): k='tools'
            elif u.startswith('/en/'): k='en'
            groups[k].append(f'<a href="{u}">{esc(d[0])}{icon("ChevronRight")}</a>')
        body+='<nav class="topics" aria-label="页面分类">'+''.join(f'<a href="#{k}">{label}</a>' for label,k in sets)+'</nav>'
        for label,k in sets:
            body+=f'<section class="block" id="{k}">{section(label)}<div class="paper resource-grid">{"".join(groups[k])}</div></section>'
    return shell('/posts/' if blog else '/guide/',title,desc,body,'/guide/')

def legacy(url,m):
    if url=='/tools/cost-calculator/':
        usd=next(p['official_price'] for p in m['products'] if p['id']==ui.PLUS)
        return ('AI 订阅实际付款成本计算器','输入美元价格、汇率、税率与转换费，估算每月的人民币支出。',
        (HERE/'src/cost-calculator.html').read_text(encoding='utf8').replace('{USD}',str(usd)))
    raw=(HERE/url.strip('/')/'index.html').read_text(encoding='utf8')
    match=re.search(r'<h1[^>]*>(.*?)</h1>.*?<p class="excerpt">(.*?)</p>\s*<div class="prose tool">(.*?)</div>\s*</article>',raw,re.S)
    if not match:
        raise ValueError('正文模板变更，需核对 '+url)
    title,desc,body=match.groups()
    if url=='/en/card-declined/':
        desc='Check the billing details, available funds and issuer response when your subscription card is declined.'
    elif url=='/en/unable-to-process-payment/':
        desc='Find out what to check when a payment cannot be processed, from existing charges to a pending authentication step.'
    text=lambda s: v5_copy.summary(url,html.unescape(re.sub(r'<[^>]+>', '', s)),m)
    return text(title),text(desc),body

def publish(m,urls,posts,out):
    from build_static import md_to_html
    import v5_history, v5_watch, v5_chart
    import v5_public
    v5_history.enrich(m)
    v5_public.export(m)
    byurl={'/posts/'+p['slug']+'/':p for p in posts}
    fixed={'/':ui.home(m),'/own/':ui.own(m),'/products/':catalog(m),'/support/':support(m)}
    fixed.update({path(p):ui.product(m,p) for p in m['products']})
    fixed['/merchants/']=v5_history.archive(m)
    # 静态资产页(嵌入组件/价格档案):登记路由索引,内容原样保留不重渲染
    for _route in ('/embed/','/archive/price-timeseries/','/partners/','/accounts/','/verify/','/extension-privacy/'):
        _f=HERE/_route.strip('/')/'index.html'
        if _f.is_file():
            import analytics
            fixed[_route]=analytics.inject(_f.read_text(encoding='utf8'))
    fixed['/guide/price-history/']=v5_chart.history_page(m)
    fixed.update(v5_watch.pages(m))
    fixed["/submit/"]=v5_public.correction(m)
    fixed["/api/schema/"]=article(m,'/api/schema/','公开行情接口与数据字典',
        '按日读取价格、交付方式、适用条件与样本统计。所有接口只读，不含经营或订单数据。',
        v5_public.docs(m),m["asof"][:10],'工具')
    items={}
    for href,day,*_ in urls:
        u=urlparse(href).path
        if u in fixed or u in ('/guide/','/posts/'): continue
        if u in byurl:
            p=byurl[u]
            name=p['title']
            desc=v5_copy.summary(u,p['excerpt'],m)
            body,kind=md_to_html(p['body']),'文章'
        else:
            name,desc,body=legacy(u,m)
            kind='工具' if u.startswith('/tools/') else '指南'
        items[u]=(name,desc,v5_copy.clean(u,body,m),day,kind)
    directory_items=dict(items)
    for route in ('/guide/price-history/','/tools/renewal-reminder/','/tools/price-alert-threshold/','/merchants/'):
        label=html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>',fixed[route],re.S)[1])
        directory_items[route]=(label,'','',m['asof'][:10],'工具')
    directory_items['/tools/price-card/']=('AI订阅价格对比图生成器：我的年账单 vs 在售参考价','','',m['asof'][:10],'工具')
    directory_items['/guide/ai-subscription-price-table/']=('国内买ChatGPT Plus/Claude Pro/Gemini Pro各多少钱2026:人民币直充对照总表','','',m['asof'][:10],'指南')
    directory_items['/guide/plus-renew-early/']=('ChatGPT Plus到期怎么续费2026：不能提前叠加、掉会员当天再续','','',m['asof'][:10],'指南')
    directory_items['/guide/chatgpt-plus-price-difference/']=('ChatGPT Plus 为什么有的80多有的118？价差差在哪','','',m['asof'][:10],'指南')
    directory_items['/guide/gemini-pro-price-difference/']=('Gemini Pro 为什么有的20多有的117？价差差在哪','','',m['asof'][:10],'指南')
    directory_items['/guide/claude-pro-price-difference/']=('Claude Pro 为什么有的120有的153，还有324？价差差在哪','','',m['asof'][:10],'指南')
    directory_items['/guide/grok-price-difference/']=('Grok 为什么有的25有的64，还有219？价差差在哪','','',m['asof'][:10],'指南')
    directory_items['/guide/chatgpt-plus-invoice/']=('ChatGPT Plus 能开发票报销吗？可开票的多少钱','','',m['asof'][:10],'指南')
    # publish之后才生成的guide页(vacuum/report/hub等)不在urls里,靠手工逐条登记
    # 必然漏页(2026-12-26实测漏9页,其中支付宝微信/Pro值不值/YouTube便宜法
    # 全站仅首页1条入链)。改为自动扫描磁盘上已上线的guide页补进目录,
    # 标题取页面<title>,新增guide页下轮构建自动获得/guide/索引入链。
    for _page in sorted((HERE/'guide').glob('*/index.html')):
        _route='/guide/'+_page.parent.name+'/'
        if _route in directory_items:
            continue
        _match=re.search(r'<title>(.*?)</title>',_page.read_text(encoding='utf8',errors='ignore'),re.S)
        _label=html.unescape(_match[1]).split('·')[0].strip() if _match else _page.parent.name
        directory_items[_route]=(_label,'','',m['asof'][:10],'指南')
    fixed['/guide/']=directory(directory_items)
    fixed['/posts/']=directory(items,True)
    for u,fields in items.items():
        fixed[u]=article(m,u,*fields)
    index=[[p['name'],path(p),'订阅',p['brand']] for p in m['products']]
    for u,doc in fixed.items():
        if u=='/': Path(out).write_text(doc,encoding='utf8',newline='\n')
        else: put(u,doc)
        if u.startswith('/products/') and u!='/products/': continue
        label=html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>',doc,re.S)[1])
        index.append([label,u,items[u][4] if u in items else '站内',items[u][1] if u in items else ''])
    (HERE/'assets/search-v5.json').write_text(ui.script_data(index),encoding='utf8')
    missing=shell('/404.html','未找到页面','该地址不存在。',intro('找不到这个页面','请检查链接，或在首页搜索商品和指南。',btn('返回首页','/','btn primary')))
    (HERE/'404.html').write_text(missing.replace('<head>','<head><meta name="robots" content="noindex">'),encoding='utf8',newline='\n')
