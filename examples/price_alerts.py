#!/usr/bin/env python3
"""异常低价/竞品偏离/库存低位报警(#177/#182/#187):读本站公开API,只打印不自动改价。
用法: python3 price_alerts.py
"""
import json, statistics, urllib.request
UA = {"User-Agent": "shukaplanet-price-alerts/1.0"}
def get(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)
report = get("https://shukaplanet.com/api/stats.json")
stats = report["direct_warranty"]
med, n = stats["median_cny"], stats["count"]
print("直充带质保 %d 条中位价 ¥%s" % (n, med))
if not n or not med:
    raise SystemExit("本日没有可比样本")
if n < 5:
    print("报警:带质保样本<5条,中位价不可靠,先查抓取")
items = get("https://shukaplanet.com/api/prices.json")["items"]
low = [i for i in items if i.get("price") and float(i["price"]) < med * 0.75]
print("低于中位价75%%的报价 %d 条(疑裸低价/高风险,展示时已标注模式,不跟价)" % len(low))
for i in low[:5]:
    print(" -", i.get("shop"), i.get("price"), (i.get("title") or "")[:40])
own = report.get("own_plus_cny")
if med and own:
    print("自营¥%s 与中位价偏离 %.1f%%" % (own, (own-med)/med*100))
