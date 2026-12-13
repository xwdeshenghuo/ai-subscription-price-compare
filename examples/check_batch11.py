#!/usr/bin/env python3
"""本地自查第十一批9页文件存在且进sitemap。用法: python3 examples/check_batch11.py"""
import os
BASE=os.path.join(os.path.dirname(__file__),"..")
PAGES=["tools/renewal-cost-forecast","tools/price-position","tools/shop-checklist","guide/chatgpt-go-check","guide/claude-pro-check","guide/midjourney-check","guide/ai-bundle-check","en/chatgpt-go-price","en/claude-pro-check"]
sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()
for p in PAGES:
    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)
