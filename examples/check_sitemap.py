#!/usr/bin/env python3
"""本地自查sitemap条数与重复URL。用法: python3 examples/check_sitemap.py"""
import os,re,collections
p=os.path.join(os.path.dirname(__file__),"..","sitemap.xml")
urls=re.findall(r"<loc>([^<]+)</loc>",open(p,encoding="utf-8").read())
dup=[u for u,c in collections.Counter(urls).items() if c>1]
print("total",len(urls),"unique",len(set(urls)),"dup",dup)
