#!/usr/bin/env python3
"""试用到期日: python3 examples/trial_end.py 2026-12-13 7"""
import sys
from datetime import date,timedelta
s=date.fromisoformat(sys.argv[1]);n=int(sys.argv[2])
print("trial_end",s+timedelta(days=n),"remind",s+timedelta(days=max(n-1,0)))
