"""Published prices and public page invariants. Run after build_static.py."""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import v5_data
from v5_site import money,path,store_link,median_note,conflict,esc,buyable

ROOT=Path(__file__).resolve().parents[1]
def doc(url):
    return (ROOT/url.strip('/')/'index.html').read_text(encoding='utf8')

class PublicPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=v5_data.load()

    def test_offers(self):
        for p in self.m['products']:
            u=path(p)
            with self.subTest(u=u):
                text=doc(u)
                graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',text)[1])['@graph']
                product=next(n for n in graph if n['@type']=='Product')
                if p['price'] is not None:
                    self.assertIn('<span>自营售价</span><strong>'+money(p['price'])+'</strong>',text)
                    self.assertIn(p['requirement'],text)
                    # Plus/Go 页面把条款开头的「开通后 30 天内，」改写为标题「30 天订阅保障」下的「保障从开通当天算起。」(v5_site.product)
                    shown=p['terms'].replace('开通后 30 天内，','保障从开通当天算起。') if p['id'] in ('chatgpt-plus','chatgpt-go') and p['warranty']=='30天' else p['terms']
                    self.assertIn(shown,text)
                    if store_link(p):
                        self.assertGreaterEqual(text.count(store_link(p,with_price=True)),2)
                        # The priced purchase CTA exists only after passing the public safety gate.
                        if not buyable(p):
                            self.assertNotIn('立即购买',text)
                elif p['id']=='chatgpt-pro-100':
                    # Own Pro100 ¥612 listing exists although the catalog price is unset.
                    self.assertIn('https://www.16688.com.cn/goods/G33889672',text)
                    self.assertIn('<span>自营售价</span><strong>¥612</strong>',text)
                else:
                    # Nothing in the page body points at a shop listing; the footer is site-wide.
                    self.assertNotIn('/goods/',text.split('<main',1)[1].split('</main>',1)[0])
                    self.assertNotIn('自营售价',text)
                self.assertEqual(product.get('offers',{}).get('price'),612 if p['id']=='chatgpt-pro-100' and p['price'] is None else p['price'])
                if p['id']!='chatgpt-pro-100':
                    self.assertNotIn('availability',product.get('offers',{}))
                if not p['authorized']:
                    self.assertNotIn('前往自营店',text)
                self.assertIn(p['official_url'],text)
        for p in self.m['own']:
            tile=doc('/own/').split('id="'+p['id']+'"',1)[1].split('</article>')[0]
            self.assertIn(money(p['price']),tile)
            self.assertIn(p['warranty'],tile)

    def test_store_link(self):
        p=next(x for x in self.m['own'] if x['id']=='chatgpt-plus')
        for values in ({'url':'https://www.16688.com.cn/shop/S833876'},
                       {'url':'https://other.example/goods/G123'}):
            link=store_link({**p,**values})
            self.assertIn('/shop/S833876',link)
            self.assertNotIn('/goods/',link)
        # A link may offer a purchase only while the listing was seen in stock, does not ask for
        # the buyer's password and agrees with the latest shop price.
        self.assertEqual('购买' in store_link(p),buyable(p))
        self.assertEqual('购买' in store_link(p,True),buyable(p))
        for values in ({'credentials_required':True},{'stock':'以商品页为准'}):
            link=store_link({**p,**values})
            self.assertIn('btn primary',link)
            self.assertNotIn('购买',link)
        for x in self.m['own']:
            from build_static import parse_stock
            unseen=parse_stock(x['stock'])[0]!='in'
            blocked=x['credentials_required'] or conflict(x) or unseen or x.get('public_purchase_ready') is False or not x.get('payment_methods')
            self.assertEqual('购买' in store_link(x),bool(store_link(x)) and not blocked)

    def test_purchase_vs_listing_event(self):
        for p in self.m['own']:
            link=store_link(p)
            if link:
                event='own_shop_click' if '/shop/S833876' in link else ('own_product_click' if buyable(p) else 'own_listing_click')
                self.assertIn('data-event="'+event+'"',link)
                if not buyable(p):
                    check=bool(re.fullmatch(r'https://www[.]16688[.]com[.]cn/goods/G[0-9]+',p.get('url') or ''))
                    self.assertIn('btn primary',link)
                    self.assertEqual('去店铺查看' in link,check)
                    self.assertNotIn('购买',link)
        self.assertIn('data-event="own_shop_click"',doc('/'))
        guide=doc('/guide/ai-subscription-alipay-wechat/')
        self.assertNotIn('ref=shuka-alipay-guide',guide)

    def test_stock_button(self):
        p=dict(next(x for x in self.m['own'] if x['id']=='chatgpt-plus'),stock_state='unknown',stock='库存待核实',stock_count=None,credentials_required=False,collected_at='2099-01-01')
        self.assertIn('去店铺查看',store_link(p))
        self.assertNotIn('购买',store_link(dict(p,credentials_required=True)))
        for change in (dict(stock_state='out'),dict(stock='售罄'),dict(stock_count=0)):
            self.assertIn('/goods/G36650209',store_link(dict(p,**change)))
            self.assertIn('own_listing_click',store_link(dict(p,**change)))
        for change in (dict(url=''),dict(url=None),dict(url='https://example.org')):
            self.assertIn('/shop/S833876',store_link(dict(p,**change)))
        available=dict(p,stock_state='in',stock='库存很多',payment_methods=['支付宝'],public_purchase_ready=True)
        self.assertIn('own_product_click',store_link(available))
        self.assertNotIn('购买',store_link(dict(available,payment_methods=[])))

    def test_own_routes(self):
        """Own row pinned first with label (Evan 2027-01-02); third parties keep price order."""
        plus=next(x for x in self.m['own'] if x['id']=='chatgpt-plus')
        for u in ('/','/products/chatgpt-plus/'):
            text=doc(u)
            # Independent own entry (hero / own shop) stays above the comparison table.
            self.assertLess(text.index(plus['url']),text.index('id="quotes"'))
            if u=='/':
                hero=text.split('class="paper main-price"',1)[1].split('</section>',1)[0]
                # 主按钮在价格正下方、交付说明之前;底部只留报价信息行
                self.assertLess(hero.index('class="hero-cta"'),hero.index('class="delivery-brief"'))
                self.assertLess(hero.index('class="delivery-brief"'),hero.index('class="mini-stats"'))
                self.assertNotIn('btn primary',hero.split('class="mini-stats"',1)[1])
                if buyable(plus):
                    self.assertIn('¥128 立即购买',hero)
                    self.assertIn('支付宝付款 · 自动发货',hero)
                    self.assertNotIn('付款入口或支付方式待核实',hero)
                for kind in ('named','my-price','btn primary'):
                    tag=next(t for t in re.findall('<a [^>]*>',hero) if 'class="'+kind+'"' in t)
                    self.assertIn('href="https://www.16688.com.cn/goods/G36650209"',tag)
            self.assertIn('href="/own/"',text)
            self.assertEqual(text.count('class="is-own"'),int(plus['stock_state']!='out'))  # 仅16688自营带标识,链动店按普通商家
            body=text.split('id="qBody"',1)[1].split('</tbody>',1)[0]
            rows=re.findall(r'<tr([^>]*)data-price="([0-9.]+)"',body)
            prices=[float(price) for _,price in rows]
            own_rows=[i for i,(attrs,_) in enumerate(rows) if 'is-own' in attrs]
            self.assertEqual(len(own_rows),int(plus['stock_state']!='out'))
            if not own_rows:
                self.assertEqual(prices,sorted(prices)); continue
            own_at=own_rows[0]
            # Own pinned first; remaining third-party quotes stay in price order.
            self.assertEqual(own_at,0)
            self.assertEqual(prices[1:],sorted(prices[1:]))
            own_row=body.split('<tr')[1:][own_at].split('</tr>',1)[0]
            self.assertIn('本站自营·置顶',own_row)
            if buyable(plus):
                # 一击直达商品页,不经详情弹窗
                self.assertIn('class="btn primary own-buy" href="https://www.16688.com.cn/goods/G36650209"',own_row)
                self.assertIn('立即购买',own_row)
            self.assertIn('&quot;offer&quot;:'+str(buyable(plus)).lower(),own_row)
        # Only the own shop sees this site as the referrer; other external links stay unlisted.
        official=next(x for x in self.m['products'] if x['id']=='chatgpt-plus')['official_url']
        page=doc('/products/chatgpt-plus/')
        vendor=re.findall(r'<a [^>]*href="'+re.escape(official)+r'"[^>]*>',page)
        self.assertTrue(vendor)
        for tag in vendor:
            self.assertIn('nofollow',tag)
        for u in ('/','/products/chatgpt-plus/','/own/'):
            text=doc(u)
            own=re.findall(r'<a [^>]*href="https://www\.16688\.com\.cn/(?:goods/G[0-9]+|shop/S833876)/?"[^>]*>',text)
            self.assertTrue(own)
            for tag in own:
                self.assertIn('rel="noopener"',tag)
                self.assertNotIn('nofollow',tag)
        # Every page offers the shop in the header bar and the always-stocked plans in the footer.
        footer=doc('/posts/').split('<footer',1)[1]
        self.assertIn('class="btn primary shop-cta"',doc('/posts/'))
        for key in ('chatgpt-plus','claude-pro','gemini-pro'):
            item=next(x for x in self.m['own'] if x['id']==key)
            self.assertEqual(item['url'] in footer,buyable(item))
        self.assertIn('/tools/renewal-reminder/',footer)
        # Bar, shop button, reminder button and menu do not fit below 390 px: the menu lists the tools.
        nav=doc('/posts/').split('<nav aria-label="主导航"',1)[1].split('</nav>',1)[0]
        self.assertIn('<a class="narrow-only" href="/tools/renewal-reminder/">',nav)
        self.assertIn('class="btn remind"',doc('/posts/'))
        # The home page recommends listings that do not ask for the buyer's password.
        home=doc('/')
        picks=home.split('<section class="paper hot">',1)[1].split('</section>',1)[0]+home.split('class="paper tiles"',1)[1].split('</div>',1)[0]
        self.assertNotIn('/products/youtube-premium/',picks)
        self.assertNotIn('G92610770',picks)
        # Hot picks are buyable own listings only; a delisted plan (e.g. Go
        # on 2026-12-18) drops out and the next buyable plan fills its slot.
        hot=home.split('<section class="paper hot">',1)[1].split('</section>',1)[0]
        self.assertLessEqual(hot.count('class="hot-row"'),4)
        for item in self.m['own']:
            if not item['price'] or item['credentials_required']:
                self.assertNotIn(f"/products/{item['id']}/",hot)

    def test_hot_card_and_hero_status(self):
        home=doc('/')
        hot=home.split('<section class="paper hot">',1)[1].split('</section>',1)[0]
        for row in re.findall(r'<a [^>]*class="hot-row".*?</a>',hot,re.S):
            pid=re.search(r'data-product="([^"]+)"',row)[1]
            item=next(p for p in self.m['own'] if p['id']==pid)
            self.assertIn(money(item['price']),row)
            self.assertIn('class="hot-state" data-state="'+item['stock_state']+'"',row)
            self.assertIn(esc(item['stock']),row)
            self.assertIn('核价 '+item['collected_at'][:10],row)
        plus=next(p for p in self.m['own'] if p['id']=='chatgpt-plus')
        self.assertIn('class="hero-stock" data-state="'+plus['stock_state']+'"',home)

    def test_own_selling_points(self):
        """A product page states only the selling points recorded for its own listing."""
        for p in self.m['products']:
            body=doc(path(p)).split('<main',1)[1].split('</main>',1)[0]
            text=body.split('id="quotes"',1)[0]
            with self.subTest(u=path(p)):
                offered=p['price'] is not None and not p['credentials_required']
                self.assertEqual('自营提供' in text,offered)
                for line in p.get('highlights',[]):
                    self.assertIn(line,text)
                if offered:
                    # The points come before the terms and the buy button follows them directly.
                    self.assertLess(text.index('自营提供'),text.index('class="cta"'))
                    self.assertLess(text.index('class="cta"'),text.index('class="tip"'))
                    self.assertIn(p['conditions'],text.split('class="gain"',1)[1].split('class="cta"',1)[0])

    def test_stock_filter_and_home_dock(self):
        """仅看有货 must keep numeric-remainder and own rows; home carries the mobile buy dock."""
        for u in ('/','/products/chatgpt-plus/'):
            text=doc(u)
            rows=re.findall(r'data-stock="(\d)"[^>]*data-quote="([^"]*)"',text)
            self.assertTrue(rows)
            for flag,quote in rows:
                stock=json.loads(quote.replace('&quot;','"'))['stock_text']
                from build_static import parse_stock
                expected=parse_stock(stock)[0]=='in'
                self.assertEqual(flag,'1' if expected else '0',(u,stock))
        home=doc('/')
        if not buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')):
            self.assertIn(store_link(next(x for x in self.m['own'] if x['id']=='chatgpt-plus'),True,True),home.split('class="phone-dock"',1)[1])
            return
        dock=home.split('class="phone-dock"',1)[1].split('</div>',1)[0]
        self.assertIn('/goods/G36650209',dock)
        self.assertIn(money(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')['price']),dock)
        self.assertIn('立即购买' if buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')) else '16688 自营详情',dock)

    def test_own_on_reading_pages(self):
        """Guide, tool and English pages carry the listing for their topic; service pages do not sell."""
        for u in ('/guide/error-payment-not-approved/','/en/card-declined/'):
            main=doc(u).split('<main',1)[1].split('</main>',1)[0]
            with self.subTest(u=u):
                if not buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')):
                    self.assertNotIn('class="own-strip"',main)
                    self.assertNotIn('/goods/G36650209',main)
                    self.assertIn('class="own-offer"',main)
                    continue
                self.assertIn('class="own-strip"',main)
                self.assertIn('class="own-offer"',main)
                self.assertIn('/goods/G36650209',main)
                self.assertIn('立即购买' if buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')) else '16688 自营详情',main)
        if buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')):
            self.assertIn('Shuka Planet store',doc('/en/card-declined/'))
        self.assertNotIn('class="own-offer"',doc('/api/schema/').split('<main',1)[1])
        for u in ('/support/','/api/schema/'):
            self.assertNotIn('class="own-strip"',doc(u))
        # The renewal tool is built separately and leads with the own listing as well.
        renew=doc('/tools/renewal-reminder/').split('<main',1)[1].split('</main>',1)[0]
        if not buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')):
            self.assertNotIn('立即购买',renew)
            self.assertNotIn('class="own-strip"',renew)
            return
        self.assertIn('/goods/G36650209',renew)
        self.assertIn('立即购买' if buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')) else '16688 自营详情',renew)
        # A plan without an own listing says so and sends the reader to the store.
        missing=[p for p in self.m['products'] if p['price'] is None and p['id']!='chatgpt-pro-100']  # Pro100自营¥612已上架
        self.assertTrue(missing)
        for p in missing:
            text=doc(path(p))
            with self.subTest(u=path(p)):
                self.assertIn('暂无自营报价',text)
                self.assertNotIn('/goods/',text.split('<main',1)[1].split('</main>',1)[0])
                self.assertIn('href="/own/"',text.split('class="phone-dock"',1)[1].split('</div>',1)[0])

    def test_usage_note(self):
        """The shop's usage reminder is stated next to its offer: before the buy button, and on the store page."""
        claude=next(x for x in self.m['own'] if x['id']=='claude-pro')
        self.assertTrue(claude['usage_note'])
        top=doc(path(claude)).split('<main',1)[1].split('id="quotes"',1)[0]
        self.assertIn(esc(claude['usage_note']),top)
        self.assertLess(top.index('class="usage-note"'),top.index('class="cta"'))
        tile=doc('/own/').split('id="claude-pro"',1)[1].split('</article>')[0]
        self.assertIn(esc(claude['usage_note']),tile)
        # A listing without a reminder in the ledger shows none.
        for p in self.m['own']:
            if p['id']=='bundle-premium':
                continue
            with self.subTest(u=path(p)):
                self.assertEqual('class="usage-note"' in doc(path(p)),bool(p['usage_note']))

    def test_vacuum_pages(self):
        """The topic pages from the daily build are site pages and lead to the own listing."""
        plus=next(x for x in self.m['own'] if x['id']=='chatgpt-plus')
        for u in ('/guide/chatgpt-go-vs-plus/','/guide/chatgpt-pro-worth-it/','/guide/chatgpt-payment-failed/',
                  '/guide/ai-subscription-alipay-wechat/','/tools/subscription-calculator/','/tools/annual-ai-bill/'):
            text=doc(u)
            main=text.split('<main',1)[1].split('</main>',1)[0]
            with self.subTest(u=u):
                if not buyable(plus):
                    self.assertNotIn('立即购买',main)
                    self.assertNotIn('class="own-strip"',main)
                    self.assertIn('class="own-offer"',main)
                else:
                    self.assertIn('class="own-strip"',main)
                    self.assertIn('立即购买' if buyable(next(x for x in self.m['own'] if x['id']=='chatgpt-plus')) else '16688 自营详情',main)
                self.assertIn('"@type":"FAQPage"',text)
                self.assertIn('常见问题</h2>',main)
        # The prices in the text are the ledger's, not numbers typed into the page.
        self.assertIn(money(plus['price'])+'/月,质保30天',doc('/guide/chatgpt-payment-failed/'))
        for u,mark in (('/tools/subscription-calculator/','__PLUS__'),('/tools/annual-ai-bill/','__PRESET__')):
            self.assertNotIn(mark,doc(u))
        # The YouTube listing asks for the buyer's password: the page says so and does not sell it.
        text=doc('/guide/youtube-premium-cheap/')
        main=text.split('<main',1)[1].split('</main>',1)[0]
        self.assertNotIn('class="own-strip"',main)
        self.assertNotIn('立即购买',main)
        self.assertIn('店铺要求提供账号密码',main)
        for gone in ('人工发货只需要账号邮箱','是省事选项'):
            self.assertNotIn(gone,text)
        # GEO: guide pages carry a same-source Markdown mirror for AI answer
        # engines, advertised via rel=alternate and llms.txt.
        hub_md=(ROOT/'guide/ai-subscription-alipay-wechat.md').read_text(encoding='utf8')
        self.assertIn(money(plus['price'])+'/月',hub_md)
        self.assertIn(plus['url'],hub_md)
        self.assertIn('## 常见问题',hub_md)
        self.assertIn('rel="alternate" type="text/markdown" '
                      'href="https://shukaplanet.com/guide/ai-subscription-alipay-wechat.md"',
                      doc('/guide/ai-subscription-alipay-wechat/'))
        llms=(ROOT/'llms.txt').read_text(encoding='utf8')
        self.assertIn('guide/ai-subscription-alipay-wechat.md',llms)
        # The home page lists them in its guide list, above the footer.
        home=doc('/')
        picks=home.split('class="paper reading-list"',1)[1].split('</section>',1)[0]
        for u in ('/guide/chatgpt-go-vs-plus/','/tools/annual-ai-bill/','/tools/subscription-calculator/'):
            self.assertIn('href="'+u+'"',picks)

    def test_median_note(self):
        for prices in ([],[100],[100,120],[100,110,120],[117,117]):
            quotes=[{'price':x,'direct':True} for x in prices]
            note=median_note(dict(quotes=quotes,asof='2026-12-15',summary=v5_data.summarize(quotes)))
            if prices:
                self.assertIn(money(v5_data.median(prices)),note)
            else:
                self.assertIn('没有符合条件',note)
        top=doc('/products/chatgpt-plus/').split('id="quotes"',1)[0]
        for phrase in ('成品号需要换号','仅保首次','购买前留意','站长','台账','质保30天。质保30天'):
            self.assertNotIn(phrase,top)
        for u in ('/','/products/chatgpt-plus/'):
            self.assertIn('data-formula',doc(u))
            self.assertIn('自营售价',doc(u))

    def test_market(self):
        for u in ['/','/products/chatgpt-plus/']:
            text=doc(u)
            self.assertIn(money(self.m['summary']['median']),text)
            self.assertEqual(text.count(' data-quote='),len(self.m['quotes']))
            self.assertEqual(text.count('data-mode="direct"'),self.m['summary']['count'])
            self.assertIn(self.m['asof'][:10],text)
        v5_data.validate(self.m)

    def test_all_routes(self):
        # sitemap.xml 已是分片索引(2027-01-01 批次6),页面 URL 在各分片里
        urls=[node.text for shard in sorted(ROOT.glob('sitemap-*.xml'))
              for node in ET.parse(shard).findall('.//{*}loc')]
        index=json.loads((ROOT/'assets/search-v5.json').read_text(encoding='utf8'))
        # The curated sitemap is a subset. Check the complete published tree separately.
        origin = "https://shukaplanet.com"
        featured = {
            "/",
            "/databases/error-cases/",
            "/databases/renewal-compatibility/",
            "/en/",
            "/faq/",
            "/guide/ai-price-sites/",
            "/guide/ai-subscription-alipay-wechat/",
            "/guide/chatgpt-buy-guide/",
            "/guide/chatgpt-payment-failed/",
            "/guide/error-card-declined/",
            "/guide/plus-pro-go/",
            "/guide/renewal-failed/",
            "/own/",
            "/posts/2026-12-10-chatgpt-card-declined/",
            "/posts/2026-12-10-chatgpt-plus-renewal-failed/",
            "/products/",
            "/products/chatgpt-go/",
            "/products/chatgpt-plus/",
            "/products/claude-pro/",
            "/products/cursor-pro/",
            "/products/gemini-pro/",
            "/products/youtube-premium/",
            "/reports/chatgpt-plus-price-report/",
            "/reports/claude-pro-price-report/",
            "/reports/gemini-pro-price-report/",
            "/tools/annual-ai-bill/",
            "/tools/cost-calculator/",
            "/tools/refund-dispute-helper/",
        }
        # 2026-12-23 sitemap 已恢复全量(168 条),featured 只是其中强页子集
        self.assertGreaterEqual(len(urls), len(featured))
        self.assertTrue({origin + route for route in featured} <= set(urls))
        # 2026-12-30 W线:商家子页必须逐家进 sitemap(曾过期只剩目录页)
        merchants = json.loads((ROOT/'merchant/merchants.json').read_text(encoding='utf8'))['merchants']
        missing = [m['slug'] for m in merchants
                   if origin + '/merchant/' + m['slug'] + '/' not in set(urls)]
        self.assertEqual(missing, [])
        # kit 渲染页与提醒页承接出口
        self.assertIn(origin + '/guide/promoter-alliance/kit/', set(urls))
        kit = doc('/guide/promoter-alliance/kit/')
        self.assertNotIn('**', kit)
        remind = doc('/remind/')
        self.assertIn('邮件订阅维护中', remind)
        self.assertIn('/products/chatgpt-plus/', remind)
        self.assertNotIn('/api/remind/subscribe', remind)
        routes = {item[1] for item in index}
        self.assertEqual(len(routes), len(index))
        published = {
            "/" + page.relative_to(ROOT).as_posix()[:-len("index.html")]
            for page in ROOT.rglob("index.html")
            if page.relative_to(ROOT).parts[0] not in {"examples", "node_modules", ".git", ".venv"}
        }
        self.assertEqual(routes, published)
        self.assertTrue(featured <= routes)
        for route in sorted(routes):
            u = origin + route
            text=doc(urlsplit(u).path)
            with self.subTest(u=u):
                self.assertEqual(text.count('<h1>'),1)
                self.assertIn('rel="canonical" href="'+u+'"',text)
                self.assertEqual(text.count('src="/assets/market-v5.js"'),1)
                self.assertEqual(text.count('src="/assets/v5-metrics.js"'),1)
                self.assertEqual(text.count('data-website-id='),1)
                self.assertNotIn('AggregateRating',text)
                self.assertNotIn('@@',text)
                self.assertNotIn('data-catalog=',text)
                self.assertNotIn('order_click',text)
