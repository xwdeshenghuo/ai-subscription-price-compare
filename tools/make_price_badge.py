#!/usr/bin/env python3
"""动态价格徽章生成器（生座 E7，2027-01-02）。

机制：Shields.io 式图片即数据——一行 Markdown 贴进 GitHub README / 论坛 /
博客，服务端随每日抓价再生，贴的人不用回头改文章。与既有
badge/plus.svg（代充行情，含自营价披露）并存、互不覆盖：本徽章只显示
全市场聚合口径，不写自家售价、不写裸低价。

口径：ChatGPT Plus「本人账号直充 + 商家写明质保」样本中位价
（api/prices.json 中 included 且 mode=直充带质保、price>0，与
tools/make_badge.py summarize 同一取数），样本量与抓取时间写入
badge-data.json 可核。成品号报价与直充不可比，不进样本。

新鲜度护栏（生成器侧）：抓取时间距生成时刻超过 36 小时、或样本为空，
徽章只显示「价格核实中 · 数卡星球」，不显示旧价。注意护栏在生成时
判定——每日构建同轮调用 generate() 才能让陈旧徽章及时翻面，
集成改法见 shengzuo-push/patch-B.md。

产物（out_dir 默认 badge/）：
  chatgpt-plus.svg            自托管 SVG 徽章
  chatgpt-plus-endpoint.json  Shields.io endpoint 兼容 JSON
  badge-data.json             口径 / 样本量 / 中位价 / 抓取时间（CC BY 4.0）

用法:
  python3 tools/make_price_badge.py                 # 读 api/prices.json 写 badge/
  python3 tools/make_price_badge.py --file api/prices.json --out badge
构建集成: from make_price_badge import generate; generate(prices_data, badge_dir)
"""
import argparse
import json
import os
import statistics
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

STALE_HOURS = 36
TZ = timezone(timedelta(hours=8))
LABEL = "ChatGPT Plus 直充中位价"
CALIBER = "本人账号直充+商家写明质保样本中位价（剔除缺货/只保首登/标价<60）"


def summarize(data):
    """从 api/prices.json 富集版取直充带质保样本中位价与抓取时间。"""
    items = data.get("items", [])
    direct = [i["price"] for i in items
              if i.get("included", True) and i.get("mode") == "直充带质保"
              and i.get("price", 0) > 0]
    return {
        "median": statistics.median(direct) if direct else None,
        "sample": len(direct),
        "updated_at": (data.get("meta") or {}).get("fetched_at", ""),
    }


def badge_text(summary, now):
    """返回 (左段, 右段, 右段颜色)。超 36 小时或无样本只显示核实中。"""
    try:
        updated = datetime.fromisoformat(summary["updated_at"])
    except (ValueError, TypeError):
        updated = None
    if (updated is None or summary["median"] is None
            or now - updated > timedelta(hours=STALE_HOURS)):
        return ("ChatGPT Plus 直充价", "价格核实中 · 数卡星球", "#9f9f9f")
    return (LABEL,
            "¥%.1f · %s · 数卡星球" % (summary["median"],
                                       updated.strftime("%m-%d")),
            "#2ea44f")


def render_svg(left, right, color):
    # 粗估文字宽度：中文 13px/字，ASCII 7px/字，左右各留 10px padding
    def w(s):
        return int(sum(13 if ord(c) > 127 else 7 for c in s)) + 20

    lw, rw = w(left), w(right)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="24" '
        'role="img" aria-label="%s: %s">\n'
        "  <title>%s: %s</title>\n"
        '  <rect width="%d" height="24" fill="#555"/>\n'
        '  <rect x="%d" width="%d" height="24" fill="%s"/>\n'
        '  <g fill="#fff" font-family="Verdana,Geneva,\'PingFang SC\','
        '\'Microsoft YaHei\',sans-serif" font-size="12">\n'
        '    <text x="%d" y="16" text-anchor="middle">%s</text>\n'
        '    <text x="%d" y="16" text-anchor="middle">%s</text>\n'
        "  </g>\n</svg>\n"
        % (lw + rw, escape(left), escape(right), escape(left), escape(right),
           lw, lw, rw, color, lw // 2, escape(left),
           lw + rw // 2, escape(right)))


def shields_endpoint(summary, now):
    left, right, color = badge_text(summary, now)
    return {"schemaVersion": 1, "label": left, "message": right,
            "color": color.lstrip("#"), "cacheSeconds": 3600}


def badge_data(summary):
    return {
        "attribution": "数卡星球 shukaplanet.com",
        "caliber": CALIBER,
        "currency": "CNY",
        "license": "CC-BY-4.0",
        "median_price": summary["median"],
        "product": "ChatGPT Plus",
        "sample_size": summary["sample"],
        "source": "数卡星球 shukaplanet.com 每日抓价聚合（api/prices.json）",
        "stale_after_hours": STALE_HOURS,
        "updated_at": summary["updated_at"],
    }


def generate(data, out_dir, now=None):
    """构建集成入口：传入 api/prices.json 解析后的 dict，写三件产物。"""
    now = now or datetime.now(TZ)
    summary = summarize(data)
    left, right, color = badge_text(summary, now)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "chatgpt-plus.svg"), "w",
              encoding="utf-8") as f:
        f.write(render_svg(left, right, color))
    with open(os.path.join(out_dir, "chatgpt-plus-endpoint.json"), "w",
              encoding="utf-8") as f:
        json.dump(shields_endpoint(summary, now), f,
                  ensure_ascii=False, indent=2)
        f.write("\n")
    with open(os.path.join(out_dir, "badge-data.json"), "w",
              encoding="utf-8") as f:
        json.dump(badge_data(summary), f, ensure_ascii=False, indent=2,
                  sort_keys=True)
        f.write("\n")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "api",
        "prices.json"))
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "badge"))
    a = ap.parse_args()
    with open(a.file, encoding="utf-8") as f:
        s = generate(json.load(f), a.out)
    print("OK", s)
