#!/usr/bin/env python3
"""周报数据自动汇总(#188):读data/snapshots每日快照,汇总样本数与价格区间。
用法: python3 weekly_report.py
"""
import glob, json, os, statistics
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(glob.glob(os.path.join(root, "data", "snapshots", "*.json")))[-7:]
if not files:
    print("暂无快照"); raise SystemExit(0)
for p in files:
    d = json.load(open(p, encoding="utf-8"))
    prices = [float(i["price"]) for i in d["items"] if i.get("price")]
    print(os.path.basename(p), len(prices), "条,中位价 ¥%.2f,区间 ¥%s-%s"
          % (statistics.median(prices), min(prices), max(prices)))
print("周报口径:只报真实抓取数;订单/询单以 inquiry-registry 台账为准。")
