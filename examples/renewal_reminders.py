#!/usr/bin/env python3
"""老客到期提醒(#102/#186):读本地 renewals.csv(code,expiry),打印7天内到期。
只打印不自动发消息;发送由站长/客服人工确认。示例数据见同目录 renewals.example.csv。
用法: python3 renewal_reminders.py [renewals.csv] [天数]
"""
import csv, os, sys
from datetime import date, timedelta

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "renewals.csv")
days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
if not os.path.exists(path):
    print("没有 %s,先按 renewals.example.csv 建本地台账(不入库含个人信息)" % path); raise SystemExit(0)
today = date.today()
with open(path, encoding="utf-8") as f:
    for row in csv.DictReader(f):
        exp = date.fromisoformat(row["expiry"].strip())
        left = (exp - today).days
        if 0 <= left <= days:
            print("%s 到期 %s,还剩 %d 天 -> 人工发续费提醒" % (row["code"], exp, left))
print("检查完成(只打印,未发送任何消息)")
