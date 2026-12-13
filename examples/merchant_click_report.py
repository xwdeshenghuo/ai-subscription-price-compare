#!/usr/bin/env python3
"""商家点击报告生成器(读CSV:date,merchant,clicks,输出月汇总,不虚称订单)。"""
import csv,sys,collections
c=collections.Counter()
for row in csv.DictReader(open(sys.argv[1],encoding='utf-8')) if len(sys.argv)>1 else []:
 c[row['merchant']]+=int(row['clicks'])
for k,v in c.most_common(): print(k,v)
if not c: print('用法: merchant_click_report.py clicks.csv')
