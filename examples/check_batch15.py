#!/usr/bin/env python3
"""本地自查第十五批9页文件存在且进sitemap。用法: python3 examples/check_batch15.py"""
import os
BASE=os.path.join(os.path.dirname(__file__),"..")
PAGES=["tools/daily-cost","tools/yearly-total","tools/savings-vs-median","guide/pika-check","guide/luma-check","guide/ideogram-check","guide/recraft-check","en/descript-check","en/heygen-check"]
sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()
for p in PAGES:
    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)
