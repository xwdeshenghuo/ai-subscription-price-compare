#!/usr/bin/env python3
"""预算能订几个月: python3 examples/budget_months.py 500 100"""
import sys
b=float(sys.argv[1]); m=float(sys.argv[2])
n=int(b//m); print("months",n,"left_cny",round(b-n*m,2))
