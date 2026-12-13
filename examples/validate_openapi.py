#!/usr/bin/env python3
"""OpenAPI校验备包(APIs.guru/RapidAPI提交前自检):只读本地openapi.json。"""
import json, os, sys
p = os.path.join(os.path.dirname(__file__), "..", "openapi.json")
d = json.load(open(p, encoding="utf-8"))
paths = d.get("paths", {})
print("openapi", d.get("openapi"), "paths", len(paths), list(paths)[:10])
assert paths, "no paths"
print("OK 可提交目录(提交需站长登录)")
