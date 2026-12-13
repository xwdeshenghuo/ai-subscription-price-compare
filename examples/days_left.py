#!/usr/bin/env python3
"""订阅剩余天数: python3 examples/days_left.py 2027-01-12"""
import sys
from datetime import date
e=date.fromisoformat(sys.argv[1])
print("days_left",(e-date.today()).days,"expiry",e)
