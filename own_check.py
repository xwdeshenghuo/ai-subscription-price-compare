"""Daily own-shop anomaly check: direct links, price/warranty fields. No scraping login."""
import json, pathlib
base=pathlib.Path(__file__).parent
d=json.loads((base/'own_products.json').read_text())
issues=[]
for r in d['products']:
    if '/goods/' not in r.get('url',''): issues.append(f"{r['name']}: 无直达链接（店铺首页），暂停购买推广")
    if not r.get('price'): issues.append(f"{r['name']}: 价格缺失")
    if r.get('warranty_label') in (None,'','未注明'): issues.append(f"{r['name']}: 质保未注明，需人工核对")
out={'date':d.get('updated'),'count':len(d['products']),'issues':issues}
(base/'data').mkdir(exist_ok=True)
(base/'data'/'own-check-report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
