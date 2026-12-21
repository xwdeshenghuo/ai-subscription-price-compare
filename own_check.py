"""Daily own-shop anomaly check: direct links, price/warranty fields. No scraping login."""
import json, pathlib
from v5_health import atomic
base=pathlib.Path(__file__).parent
d=json.loads((base/'own_products.json').read_text(encoding='utf-8'))
issues=[]
for r in d['products']:
    if '/goods/' not in r.get('url',''): issues.append(f"{r['name']}: 无直达链接（店铺首页），暂停购买推广")
    if not r.get('price'): issues.append(f"{r['name']}: 价格缺失")
    if r.get('warranty_label') in (None,'','未注明'): issues.append(f"{r['name']}: 质保未注明，需人工核对")
report = base / "data" / "own-check-report.json"
previous = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {}
# Only replace findings we generated. Preserve unmarked legacy notes and metadata.
old = previous.get("issues", [])
generated = previous.get("auto_issues", [])
if not all(isinstance(rows, list) and all(isinstance(x, str) for x in rows)
           for rows in (old, generated)):
    raise ValueError("Invalid own-check report; refusing to overwrite")
manual = [entry for entry in old if entry not in generated]
out = {**previous, "date": d.get("updated"), "count": len(d["products"]),
       "issues": issues + [entry for entry in manual if entry not in issues], "auto_issues": issues}
atomic(report, (json.dumps(out, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"date": out["date"], "count": out["count"], "issues": issues},
                 ensure_ascii=False))
