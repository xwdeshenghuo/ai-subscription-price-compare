#!/usr/bin/env python3
"""读api/median.json打印一行行情摘要(供TG日报核对)。"""
import json,os
p=os.path.join(os.path.dirname(__file__),"..","api","median.json")
d=json.load(open(p,encoding="utf-8"));w=d["direct_warranty"]
print(d["date"],"直充带质保",w["n"],"条 中位¥",w["median_cny"],"区间¥",w["lo"],"-",w["hi"])
