#!/usr/bin/env python3
"""每日成本: python3 examples/daily_cost.py 100 30"""
import sys
m=float(sys.argv[1]); d=float(sys.argv[2]) if len(sys.argv)>2 else 30
print("daily_cny",round(m/d,2),"yearly_cny",round(m*12,2))
