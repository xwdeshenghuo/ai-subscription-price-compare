#!/usr/bin/env python3
"""列出站内长尾/工具页URL供IndexNow推送与内链检查。用法: python3 examples/seo_longtail_index.py"""
import os
base=os.path.join(os.path.dirname(__file__),"..")
urls=[]
for d in ("guide","tools","en","faq","handbook"):
 p=os.path.join(base,d)
 if os.path.isdir(p):
  for name in sorted(os.listdir(p)):
   if os.path.isfile(os.path.join(p,name,"index.html")):
    urls.append("https://shukaplanet.com/%s/%s/"%(d,name))
print("\n".join(urls)); print("total",len(urls))
