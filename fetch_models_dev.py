"""Fetch models.dev API pricing (MIT license, attribution: models.dev / anomalyco).
Normalizes to api/api-model-prices.json: provider, model, input/output USD per 1M tokens,
unit, source, updated_at; dedupe by provider+model; drop abnormal prices; flag first-party."""
import json, urllib.request, pathlib, datetime
FIRST_PARTY={'openai','anthropic','google','xai','deepseek','mistral','meta','cohere','alibaba','moonshotai','zhipuai','minimax','perplexity'}
req=urllib.request.Request('https://models.dev/api.json',headers={'User-Agent':'shukaplanet-models-dev'})
raw=json.loads(urllib.request.urlopen(req,timeout=60).read())
seen=set(); rows=[]; dropped=0
for pid,p in raw.items():
    for mid,m in (p.get('models') or {}).items():
        cost=m.get('cost') or {}
        inp,out=cost.get('input'),cost.get('output')
        if inp is None and out is None: continue
        if (inp is not None and not (0<=inp<=1000)) or (out is not None and not (0<=out<=1000)):
            dropped+=1; continue
        key=(pid,mid)
        if key in seen: continue
        seen.add(key)
        rows.append({'provider_id':pid,'provider':p.get('name',pid),'model_id':mid,'model':m.get('name',mid),
          'input_usd_per_1m_tokens':inp,'output_usd_per_1m_tokens':out,
          'cache_read_usd_per_1m_tokens':cost.get('cache_read'),'unit':'USD per 1M tokens',
          'first_party':pid in FIRST_PARTY,'source':'models.dev (MIT)'})
out={'source':'https://models.dev/api.json','license':'MIT','attribution':'Data: models.dev (anomalyco/models.dev), MIT License',
 'updated_at':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
 'provider_count':len({r['provider_id'] for r in rows}),'model_count':len(rows),'dropped_abnormal':dropped,'models':rows}
pathlib.Path('api/api-model-prices.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf-8')
print(out['provider_count'],out['model_count'],'dropped',dropped)
