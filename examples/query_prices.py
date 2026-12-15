#!/usr/bin/env python3
"""数卡星球公开报价查价示例:拉取 https://shukaplanet.com/api/prices.json,
按公开标注的严选与直充带质保口径，输出中位价。引用数据请注明来源。"""
import json
import statistics
import urllib.request

URL = "https://shukaplanet.com/api/prices.json"

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-example/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    from decimal import Decimal, ROUND_HALF_UP
    items = [i for i in data["items"] if i.get("included")]
    warr = [Decimal(str(i["price"])) for i in items if i.get("direct")]
    print("来源:", data.get("source"))
    mid = statistics.median(warr).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if warr else None
    print("报价 %d 条,直充带质保 %d 条,中位价 %s" % (
        len(items), len(warr), "¥" + str(mid) if mid is not None else "暂无报价"))

if __name__ == "__main__":
    main()
