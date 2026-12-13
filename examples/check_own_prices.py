#!/usr/bin/env python3
"""自营价自查:对照prices.json中位价,标记异常低价(防亏本放大)。用法: python3 examples/check_own_prices.py"""
import json,statistics,os
OWN={'Plus':122,'Go':37,'Gemini':117,'YouTube':85} # 2026-12-13 CardNav/模真真核实
p=os.path.join(os.path.dirname(__file__),'..','prices.json')
data=json.load(open(p,encoding='utf-8'))
items=data if isinstance(data,list) else data.get('items',data.get('quotes',[]))
prices=[float(i['price']) for i in items if i.get('price')]
print('样本',len(prices),'中位',round(statistics.median(prices),2) if prices else None)
for k,v in OWN.items(): print(k,v,'低于中位' if prices and v<statistics.median(prices) else '')
print('提醒:Gemini117须核对接成本,旧成本139-140则亏本,勿放大推广')
