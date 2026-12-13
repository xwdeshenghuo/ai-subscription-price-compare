#!/usr/bin/env python3
"""读api/bands.json打印可分享的一行行情文案(只打印,人工确认后发)。"""
import json,os
p=os.path.join(os.path.dirname(__file__),"..","api","bands.json")
d=json.load(open(p,encoding="utf-8"));w=d["direct_warranty"]
print("%s ChatGPT Plus直充带质保中位¥%s(%d条,区间¥%s-%s) 整理:数卡星球 shukaplanet.com"
      %(d["date"],w["median_cny"],w["n"],w["lo_cny"],w["hi_cny"]))
