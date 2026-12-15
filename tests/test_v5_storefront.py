"""Published prices and public page invariants. Run after build_static.py."""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import v5_data
from v5_site import money,path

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
                self.assertIn('<span>自营台账价</span><strong>'+money(p['price'])+'</strong>',text)
                self.assertEqual(product.get('offers',{}).get('price'),p['price'])
                self.assertNotIn('availability',product.get('offers',{}))
                if not p['authorized']:
                    self.assertNotIn('前往自营店',text)
                self.assertIn(p['official_url'],text)
        for p in self.m['own']:
            tile=doc('/own/').split('id="'+p['id']+'"',1)[1].split('</article>')[0]
            self.assertIn(money(p['price']),tile)
            self.assertIn(p['warranty'],tile)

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
