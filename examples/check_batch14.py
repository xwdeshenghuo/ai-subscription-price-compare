#!/usr/bin/env python3
"""本地自查第十四批9页文件存在且进sitemap。用法: python3 examples/check_batch14.py"""
import os
BASE=os.path.join(os.path.dirname(__file__),"..")
PAGES=["tools/budget-months","tools/usage-breakeven","tools/price-change","guide/descript-check","guide/heygen-check","guide/leonardo-check","guide/firefly-check","en/midjourney-check","en/windsurf-check"]
sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()
for p in PAGES:
    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)
