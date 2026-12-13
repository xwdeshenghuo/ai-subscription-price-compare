#!/usr/bin/env python3
"""生成IndexNow待推URL清单(读sitemap.xml,只打印不发送)。"""
import os,re
p=os.path.join(os.path.dirname(__file__),"..","sitemap.xml")
urls=re.findall(r"<loc>([^<]+)</loc>",open(p,encoding="utf-8").read())
print("\n".join(urls)); print("total",len(urls))
