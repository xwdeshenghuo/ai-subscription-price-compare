#!/usr/bin/env python3
"""单次成本: python3 examples/cost_per_use.py 100 20"""
import sys
m=float(sys.argv[1]); n=float(sys.argv[2]) if len(sys.argv)>2 else 20
print("per_use_cny",round(m/n,2))
