#!/usr/bin/env python3
"""数卡星球公开报价查价示例:拉取 https://shukaplanet.com/api/prices.json,
按标题是否写明质保分直充带质保/裸低价,输出中位价。引用数据请注明来源。"""
import json
import statistics
import urllib.request

URL = "https://shukaplanet.com/api/prices.json"

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-example/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    items = [i for i in data["items"] if i.get("price") is not None]
    warr = [i["price"] for i in items if "质保" in (i.get("title") or "")]
    print("来源:", data.get("source"))
    print("报价 %d 条,标题写明质保 %d 条,中位价 ¥%.2f" % (
        len(items), len(warr), statistics.median(warr) if warr else 0))

if __name__ == "__main__":
    main()
