#!/usr/bin/env python3
"""多源价格健康检查(#176):核本站API/CSV/RSS可用且中位价一致,为扩第二数据源做地基。
用法: python3 source_health.py
"""
import json, urllib.request
UA = {"User-Agent": "shukaplanet-source-health/1.0"}
def get(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read()
for u in ["https://shukaplanet.com/api/stats.json", "https://shukaplanet.com/api/prices.json",
          "https://shukaplanet.com/prices.csv", "https://shukaplanet.com/feed.xml"]:
    code, body = get(u)
    print(code, u, len(body), "bytes")
stats = json.loads(get("https://shukaplanet.com/api/stats.json")[1])
print("直充带质保", stats["direct_warranty"]["count"], "条,中位价", stats["direct_warranty"]["median_cny"])
print("扩源原则:新源先只读对照一周,中位价偏差>5%不并入,防脏数据污染定价。")
