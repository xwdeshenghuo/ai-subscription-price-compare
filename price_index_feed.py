#!/usr/bin/env python3
"""价格指数 RSS feed（方案B，2026-12-31 Evan 批准上线）。

独立 feed https://shukaplanet.com/price-index.xml，与现有
/feed.xml（今日行情+文章）和 /price-changes.xml（价格变更）并存，
互不覆盖。数据源为仓库内 data/price-index/ 三份 CSV
（与 hf-dataset 同源快照，新采集日追加 CSV 后随构建刷新）。

由 build_static.build() 在 price_feed 后调用，失败不拖垮构建；
也可单独运行 python3 price_index_feed.py 重新生成。

数据诚实规则：
- 每条 item 带采集日期、样本量与来源注；
- 全样本中位标注未配对、随样本构成变化，同商品变化单列配对条目；
- 自营价 ¥128 如实披露为发布方自营，含账号信息要求与质保口径；
- channel 描述标注数据更新至最新采集日，断更不冒充新数据。
"""
import argparse
import csv
import os
import sys
from datetime import datetime, timezone, timedelta
from datetime import date as _date
from email.utils import format_datetime
from xml.etree import ElementTree as ET

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com"
INDEX_PAGE = SITE + "/guide/price-index/"
FEED_URL = SITE + "/price-index.xml"
ITEM_LINK = INDEX_PAGE + "?utm_source=rss&utm_medium=price-index-feed"
DATASET_DIR = os.path.join(BASE, "data", "price-index")
OUT_PATH = os.path.join(BASE, "price-index.xml")

OWN_DISCLOSURE = (
    "商业关系披露：发布方数卡星球同时经营 ChatGPT Plus 自营代充，"
    "¥128/30天，充自己账号，付款后按提示自助完成，"
    "不用密码和验证码；质保30天，掉订按剩余天数退/补，封号不保。"
    "下单前以购买页实时价格与说明为准，本站不宣称全网最低价。"
)
CALIBER_NOTE = "口径说明：本站三个价格 feed 样本定义不同，数字不同不是矛盾——price-index.xml 为全样本公开挂牌中位（¥60–300、样本量大、含低价裸充）；feed.xml 与 price-changes.xml 为直充带质保子集中位（样本量小、中位通常更高）。引用时请连同采集日期与样本量一起注明。"
LIMITATIONS = (
    "挂牌价非成交价；样本以 CardNav 公开挂牌为中心、后期并入 PriceAI 与独立站快照，"
    "非全市场；当日全样本中位（未配对）随样本构成变化，不等于同商品涨跌，"
    "同商品变化见配对区间条目。数据不含任何买家个人信息。许可 CC BY 4.0，"
    "引用请注明：数卡星球 shukaplanet.com，ChatGPT Plus 中国挂牌价配对面板。"
)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rfc822(iso):
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return format_datetime(dt)


def money(v):
    return f"¥{float(v):.2f}".rstrip("0").rstrip(".")


def add_item(channel, title, link, guid, pubdate_iso, description):
    item = ET.SubElement(channel, "item")
    ET.SubElement(item, "title").text = title
    ET.SubElement(item, "link").text = link
    g = ET.SubElement(item, "guid", {"isPermaLink": "false"})
    g.text = guid
    ET.SubElement(item, "pubDate").text = rfc822(pubdate_iso)
    ET.SubElement(item, "description").text = description


def build(dataset_dir=DATASET_DIR, out_path=OUT_PATH):
    daily = read_csv(os.path.join(dataset_dir, "daily-medians.csv"))
    intervals = read_csv(os.path.join(dataset_dir, "matched-panel-intervals.csv"))
    snapshot_files = sorted(
        f for f in os.listdir(dataset_dir)
        if f.startswith("price-index-snapshot-") and f.endswith(".csv")
    )
    if not daily:
        sys.exit("daily-medians.csv is empty; refusing to build an empty feed")
    latest = daily[-1]

    rss = ET.Element("rss", {"version": "2.0",
                             "xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "数卡星球 ChatGPT Plus 中国挂牌价指数"
    ET.SubElement(channel, "link").text = INDEX_PAGE
    _today = datetime.now(timezone(timedelta(hours=8))).date()
    _latest_d = _date.fromisoformat(latest["date"])
    _stale = ""
    if (_today - _latest_d).days > 1:
        _stale = (f"注意：最新采集日为 {latest['date']}，此后暂无新采集，"
                  "本 feed 不冒充当日行情；当日直充带质保行情见 "
                  "https://shukaplanet.com/feed.xml 。")
    ET.SubElement(channel, "description").text = (
        "ChatGPT Plus 月卡中国公开挂牌价逐日中位与同商品配对变化。"
        f"价格指数数据更新至 {latest['date']}（最新采集日）。"
        + _stale + CALIBER_NOTE + OWN_DISCLOSURE + LIMITATIONS
    )
    ET.SubElement(channel, "ttl").text = "1440"
    ET.SubElement(channel, "language").text = "zh-CN"
    ET.SubElement(channel, "lastBuildDate").text = rfc822(latest["fetched_at"])
    ET.SubElement(channel, "atom:link", {
        "href": FEED_URL, "rel": "self", "type": "application/rss+xml"})
    ET.SubElement(channel, "copyright").text = "CC BY 4.0 数卡星球 shukaplanet.com"

    items = []  # (sort_key, title, guid, pubdate, description)

    for row in daily:
        desc = (
            f"{row['date']} 采集：纳入样本 {row['n_listings_60_300']} 条"
            f"（¥60–300、每URL每天一条，抓取时已剔除缺货/首登限定/<¥60），"
            f"全样本挂牌价中位 {money(row['headline_median_cny'])}。"
            f"注意：该中位未配对，随样本构成变化，不代表同商品涨跌。"
            f"来源：{row['sources_note']}。{LIMITATIONS}"
        )
        items.append((
            row["fetched_at"],
            f"{row['date']} Plus挂牌中位 {money(row['headline_median_cny'])}"
            f"（样本{row['n_listings_60_300']}条）",
            f"shukaplanet:daily-median:{row['date']}",
            row["fetched_at"], desc))

    by_date = {r["date"]: r for r in daily}
    for row in intervals:
        end = by_date.get(row["to"])
        pub = end["fetched_at"] if end else row["to"] + "T00:00:00+08:00"
        desc = (
            f"配对区间 {row['from']} → {row['to']}：同商品URL配对 "
            f"{row['matched_urls']} 次，未变 {row['unchanged']}、涨 {row['up']}、"
            f"跌 {row['down']}，配对价格变化中位 "
            f"{money(row['median_change_cny'])}。{LIMITATIONS}"
        )
        items.append((
            pub,
            f"{row['from']}→{row['to']} 同商品配对：未变{row['unchanged']}/"
            f"涨{row['up']}/跌{row['down']}（共{row['matched_urls']}）",
            f"shukaplanet:matched:{row['from']}:{row['to']}",
            pub, desc))

    for fname in snapshot_files:
        rows = read_csv(os.path.join(dataset_dir, fname))
        if not rows:
            continue
        date = rows[0]["date"]
        lines = []
        for r in rows:
            n = f"，样本{r['sample_n']}" if r.get("sample_n") else ""
            lines.append(
                f"{r['product']} {r['plan']} {r['channel']}："
                f"{r['price']} {r['currency']}/{r['period_days']}天{n}（{r['note']}）")
        desc = (f"{date} 价格指数快照。" + "；".join(lines) + "。"
                + OWN_DISCLOSURE + LIMITATIONS)
        pub = by_date.get(date, {}).get("fetched_at", date + "T00:00:00+08:00")
        items.append((
            pub,
            f"{date} 价格指数快照：自营Plus ¥128，官方标价见正文",
            f"shukaplanet:snapshot:{date}", pub, desc))

    for _, title, guid, pub, desc in sorted(items, reverse=True):
        add_item(channel, title, ITEM_LINK, guid, pub, desc)

    ET.indent(rss, space="  ")
    tree = ET.ElementTree(rss)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    print(f"wrote {out_path}: {len(items)} items, latest collection "
          f"{latest['date']} median {money(latest['headline_median_cny'])} "
          f"n={latest['n_listings_60_300']}")
    return out_path


def build_price_index_feed():
    return build()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset", default=DATASET_DIR)
    ap.add_argument("--out", default=OUT_PATH)
    args = ap.parse_args()
    build(args.dataset, args.out)
