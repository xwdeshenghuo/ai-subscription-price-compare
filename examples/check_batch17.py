#!/usr/bin/env python3
"""本地自查第十七批9页。用法: python3 examples/check_batch17.py"""
import os
BASE=os.path.join(os.path.dirname(__file__),"..")
PAGES=["tools/cost-per-use","tools/idle-cost","tools/switch-savings","guide/krea-check","guide/freepik-check","guide/canva-check","guide/spotify-check","en/pika-check","en/luma-check"]
sm=open(os.path.join(BASE,"sitemap.xml"),encoding="utf-8").read()
for p in PAGES:
    print(p,"file",os.path.exists(os.path.join(BASE,p,"index.html")),"sitemap",p in sm)
