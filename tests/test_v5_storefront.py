"""Published prices and public page invariants. Run after build_static.py."""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import v5_data
from v5_site import money,path,store_link,median_note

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
                        self.assertEqual(text.count(store_link(p)),2)
                else:
                    self.assertNotIn('/goods/',text)
                    self.assertNotIn('自营售价',text)
                self.assertEqual(product.get('offers',{}).get('price'),p['price'])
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
                       {'url':'https://other.example/goods/G123'},{'stock_count':0},{'price':None}):
            self.assertFalse(store_link({**p,**values}))
        for x in self.m['own']:
            if not x['authorized'] or not x['verified']:
                self.assertNotIn('购买',store_link(x))
        self.assertNotIn('购买',store_link(dict(p,stock_count=None,authorized=True,verified=True)))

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
        urls=[node.text for node in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
        index=json.loads((ROOT/'assets/search-v5.json').read_text(encoding='utf8'))
        self.assertEqual(set(urlsplit(u).path for u in urls),set(item[1] for item in index))
        for u in urls:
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
