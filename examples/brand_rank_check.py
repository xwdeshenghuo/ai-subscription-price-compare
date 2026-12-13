#!/usr/bin/env python3
"""品牌词排名巡检(#183):查Bing搜「数卡星球」前几条是否含自有店/站,只读不刷量。
用法: python3 brand_rank_check.py
"""
import re, urllib.parse, urllib.request
q = urllib.parse.quote("数卡星球")
req = urllib.request.Request("https://www.bing.com/search?q=" + q,
                             headers={"User-Agent": "Mozilla/5.0 shukaplanet-brand-check"})
html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
for kw in ["16688.com.cn/shop/S833876", "shukaplanet.com", "ai-subscription-buying-guide"]:
    print(kw, "命中" if kw in html else "未出现在首屏HTML")
print("注:搜索引擎HTML结构会变,未命中先人工复核,不据此改站。")
