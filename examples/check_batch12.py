#!/usr/bin/env python3
"""本地自查第十二批9页文件存在且进sitemap。用法: python3 examples/check_batch12.py"""
import os
BASE=os.path.join(os.path.dirname(__file__),"..")
PAGES=["tools/trial-end-date","tools/billing-cycle","tools/warranty-end-date","guide/codex-check","guide/suno-check","guide/runway-check","guide/notion-ai-check","en/youtube-premium-check","en/grok-check"]
sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()
for p in PAGES:
    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)
