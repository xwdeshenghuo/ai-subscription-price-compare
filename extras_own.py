#!/usr/bin/env python3
"""站长自营清单页(2026-12-13扩货后同步):数据唯一来源 own_products.json,
每日 build_extras 调用生成 own/ 页 + api/own.json,抓价重建不丢失。
改自营商品/价格只改 own_products.json。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))


def build_own(page, write, date_str, esc, tool_css):
    with open(os.path.join(BASE, "own_products.json"), encoding="utf-8") as f:
        data = json.load(f)
    rows = ""
    for p in data["products"]:
        stock = p["stock"] if p.get("stock") is not None else "人工/见下单页"
        rows += ('<tr><td>%s</td><td>¥%s</td><td>%s</td><td>%s</td>'
                 '<td><a href="%s" rel="nofollow sponsored">16688下单页</a></td></tr>'
                 % (esc(p["name"]), p["price"], stock, esc(p["note"]), esc(p["url"])))
    body = tool_css + """
<p>这是站长自营店「数卡星球」（16688）的在售清单，%s 后台实查，共 %d 件。售价对齐行业中位数附近，价格和库存以下单页为准。半价专用、过KYC这类限制都写在备注里，不符合的别拍，拍错处理起来麻烦。</p>
<table><tr><th>商品</th><th>售价</th><th>库存</th><th>限制/备注</th><th>链接</th></tr>%s</table>
<p>整店入口：<a href="%s" rel="nofollow sponsored">16688搜「数卡星球」</a>。能官方付款优先官方；验证码不要发给任何商家。整理：数卡星球。</p>
""" % (data["updated"], len(data["products"]), rows, data["shop_url"])
    page("own/", "数卡星球自营在售清单：Plus/Claude/Grok/Codex价格与限制",
         "站长自营16688店9件在售：ChatGPT Plus ¥122、Claude Pro ¥153.36、Grok Plus ¥63.75、Grok Premium ¥219、Codex 250额度 ¥85等，半价专用与KYC限制逐项标注。",
         body, "../")
    write("api/own.json", json.dumps(data, ensure_ascii=False, indent=1))
