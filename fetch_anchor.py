"""Fetch PriceAI open-data anchor (CC BY 4.0, attribution: PriceAI priceai.club)."""
import json,urllib.request,pathlib
req=urllib.request.Request('https://priceai.club/open-data/plans.json',headers={'User-Agent':'Mozilla/5.0 shukaplanet-anchor'})
data=urllib.request.urlopen(req,timeout=30).read()
json.loads(data)
pathlib.Path('api/anchor-priceai.json').write_bytes(data)
print('ok',len(data))
