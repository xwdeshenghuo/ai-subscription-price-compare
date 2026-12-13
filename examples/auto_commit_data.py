#!/usr/bin/env python3
"""GitHub数据仓自动更新(#179):默认dry-run只看状态,--apply才commit+push数据文件。
GitHub Actions workflow因授权无workflow scope暂不可用,本地/cron跑本脚本替代。
用法: python3 auto_commit_data.py [--apply]
"""
import subprocess, sys, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def run(*a):
    print("+", " ".join(a)); return subprocess.run(a, cwd=root, text=True, capture_output=True)
print(run("git", "status", "--short").stdout)
if "--apply" not in sys.argv:
    print("dry-run:未提交。加 --apply 才提交 prices.json/prices.csv/data/snapshots/api")
    raise SystemExit(0)
run("git", "add", "prices.json", "prices.csv", "data/snapshots", "api", "feed.xml", "sitemap.xml")
print(run("git", "commit", "-m", "data: daily price snapshot").stdout)
print(run("git", "push").stdout)
