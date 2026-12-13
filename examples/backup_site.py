#!/usr/bin/env python3
"""站点自动备份(#189):打包站内源文件到 backup/site-YYYYMMDD.zip(排除node_modules/.git)。
用法: python3 backup_site.py
"""
import os, zipfile
from datetime import date
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, "backup", "site-%s.zip" % date.today().strftime("%Y%m%d"))
os.makedirs(os.path.dirname(out), exist_ok=True)
skip = {"node_modules", ".git", "backup", "site-screenshots-2026-12-09"}
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in skip]
        for fn in fns:
            p = os.path.join(dp, fn); z.write(p, os.path.relpath(p, root)); n += 1
print("备份完成", out, n, "个文件", os.path.getsize(out), "bytes")
