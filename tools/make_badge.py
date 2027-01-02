#!/usr/bin/env python3
"""生成价格徽章：shields.io endpoint JSON + 自托管 SVG。
用法:
  python3 make_badge.py                 # 拉线上 https://shukaplanet.com/api/prices.json
  python3 make_badge.py --file api/prices.json --out badge   # 流水线本地模式
产物: <out>/plus.json、<out>/plus.svg（分发者贴一次、随抓价自动更新）
只含公开行情与自营披露价，不含成本/利润/货源信息。
"""
import argparse, json, statistics, html, os, subprocess

def summarize(data):
    items = data.get("items", [])
    direct = [i["price"] for i in items if i.get("included", True) and i.get("mode") == "直充带质保" and i.get("price", 0) > 0]
    own = next((i for i in items if "数卡星球" in (i.get("shop") or "")), None)
    return {"date": (data.get("meta") or {}).get("fetched_at", "")[:10],
            "sample": len(direct),
            "median": statistics.median(direct) if direct else None,
            "own": own["price"] if own else None}

def badge_json(s):
    msg = f"中位¥{s['median']:g}" if s["median"] else "查价"
    if s["own"] and s["median"]:
        pass  # 2027-01-02 canonical 化:徽章不带自营价(E7 设计)
    return {"schemaVersion": 1, "label": "ChatGPT Plus 代充行情", "message": msg,
            "color": "2563eb", "cacheSeconds": 3600}

def badge_svg(s):
    label, msg = "ChatGPT Plus 代充行情", badge_json(s)["message"]
    lw, mw = 150, 150
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{lw+mw}" height="20" role="img" aria-label="{html.escape(label)}: {html.escape(msg)}">
<rect width="{lw}" height="20" fill="#374151"/><rect x="{lw}" width="{mw}" height="20" fill="#2563eb"/>
<text x="{lw/2}" y="14" fill="#fff" font-family="Verdana,sans-serif" font-size="11" text-anchor="middle">{html.escape(label)}</text>
<text x="{lw+mw/2}" y="14" fill="#fff" font-family="Verdana,sans-serif" font-size="11" text-anchor="middle">{html.escape(msg)}</text>
</svg>
'''

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://shukaplanet.com/api/prices.json")
    ap.add_argument("--file", default="")
    ap.add_argument("--out", default="badge")
    a = ap.parse_args()
    raw = open(a.file, "rb").read() if a.file else subprocess.check_output(
        ["curl", "-s", "-m", "20", "-A", "shuka-badge/1.0", a.url])
    s = summarize(json.loads(raw))
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "plus.json"), "w").write(json.dumps(badge_json(s), ensure_ascii=False, indent=1))
    open(os.path.join(a.out, "plus.svg"), "w").write(badge_svg(s))
    print("OK", s)
