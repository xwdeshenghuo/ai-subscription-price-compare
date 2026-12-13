#!/usr/bin/env python3
"""本地自查第十三批9页文件存在且进sitemap。用法: python3 examples/check_batch13.py"""
import os
BASE=os.path.join(os.path.dirname(__file__),"..")
PAGES=["tools/days-left","tools/monthly-equivalent","tools/per-person-cost","guide/windsurf-check","guide/elevenlabs-check","guide/kling-check","guide/gamma-check","en/cursor-pro-check","en/perplexity-pro-check"]
sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()
for p in PAGES:
    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)
