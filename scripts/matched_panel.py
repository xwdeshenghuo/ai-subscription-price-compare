"""Matched-panel price-change stats from daily Plus snapshots.

Why: headline medians move when the sampled listings change (pages fetched,
sources added). Pairing the same product URL across consecutive collection
days separates actual listing-price changes from sample-composition changes.

Rules (disclosed on the published page):
- Source: data/snapshots/YYYY-MM-DD.json (already filtered at crawl time:
  out-of-stock removed, first-login-only removed, price < CNY 60 removed).
- Keep CNY 60-300 only; above 300 is annual/multi-month/hardware/placeholder.
- One record per product URL per day (first occurrence).
- A pair = same URL present on two consecutive *collection* days
  (missing calendar days are not interpolated).
- Delivery group from v5_data.classify (title/variant wording only).
Listing prices are not transaction prices.
"""
from __future__ import annotations

import csv
import glob
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
from v5_data import classify  # noqa: E402


def load_days():
    days, meta = {}, {}
    for path in sorted(glob.glob(str(BASE / "data/snapshots/*.json"))):
        date = Path(path).stem
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        meta[date] = doc["meta"]
        kept = {}
        for item in doc["items"]:
            price = item.get("price")
            url = (item.get("url") or "").strip()
            if not url or not isinstance(price, (int, float)):
                continue
            if not 60 <= price <= 300:
                continue
            kept.setdefault(url, {**item, **classify(item)})
        days[date] = kept
    return days, meta


def main():
    days, meta = load_days()
    dates = sorted(days)
    daily, intervals = [], []
    totals = Counter()
    by_group = {}
    for date in dates:
        prices = [i["price"] for i in days[date].values()]
        daily.append({
            "date": date,
            "fetched_at": meta[date].get("fetched_at"),
            "n_listings_60_300": len(prices),
            "headline_median_cny": round(statistics.median(prices), 2),
            "sources_note": meta[date].get("sources"),
        })
    for prev, cur in zip(dates, dates[1:]):
        common = set(days[prev]) & set(days[cur])
        diffs = [days[cur][u]["price"] - days[prev][u]["price"] for u in common]
        up = sum(d > 0.01 for d in diffs)
        down = sum(d < -0.01 for d in diffs)
        unchanged = len(common) - up - down
        intervals.append({
            "from": prev, "to": cur, "matched_urls": len(common),
            "unchanged": unchanged, "up": up, "down": down,
            "median_change_cny": round(statistics.median(diffs), 2) if diffs else None,
        })
        totals.update(matched=len(common), unchanged=unchanged, up=up, down=down)
        for url in common:
            group = days[prev][url]["delivery"]
            g = by_group.setdefault(group, Counter())
            diff = days[cur][url]["price"] - days[prev][url]["price"]
            g["matched"] += 1
            g["unchanged" if abs(diff) <= 0.01 else "up" if diff > 0 else "down"] += 1
    from datetime import date as _date, timedelta as _td
    _d0 = _date.fromisoformat(dates[0]); _d1 = _date.fromisoformat(dates[-1])
    _missing = [(_d0 + _td(days=i)).isoformat()
                for i in range((_d1 - _d0).days + 1)
                if (_d0 + _td(days=i)).isoformat() not in set(dates)]
    result = {
        "product": "ChatGPT Plus monthly listings (mixed delivery types, grouped separately)",
        "published": dates[-1],
        "license": "CC-BY-4.0",
        "collection_days": dates,
        "missing_calendar_days_in_range": _missing,
        "method": (
            "Same product URL paired across consecutive collection days; "
            "CNY 60-300; one record per URL per day; crawl-time filters already applied "
            "(out-of-stock, first-login-only, <CNY60 removed). Headline median is the "
            "unpaired daily median and moves with sample composition."
        ),
        "limitations": (
            "Listing prices, not transaction prices. Sample is CardNav-centred public "
            "listings plus later PriceAI/independent additions, not the whole market. "
            "A listing absent next collection day is not proof of delisting or stock-out. "
            "Delivery group is inferred from title/variant wording only."
        ),
        "daily": daily,
        "intervals": intervals,
        "totals": {
            **dict(totals),
            "unchanged_share_pct": round(totals["unchanged"] / totals["matched"] * 100, 1),
        },
        "by_delivery_group": {
            g: {**dict(c), "unchanged_share_pct": round(c["unchanged"] / c["matched"] * 100, 1)}
            for g, c in sorted(by_group.items()) if c["matched"]
        },
    }
    (BASE / "api/matched-panel.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    # 稳定文件名供指数页/JSON-LD 长期引用;带日期副本保留历史版本
    for csv_path in (BASE / "guide/price-index/matched-panel.csv",
                     BASE / ("guide/price-index/matched-panel-%s.csv" % dates[-1])):
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["from", "to", "matched_urls", "unchanged", "up", "down", "median_change_cny"])
            for row in intervals:
                w.writerow([row[k] for k in
                            ("from", "to", "matched_urls", "unchanged", "up", "down", "median_change_cny")])
    print(json.dumps(result["totals"], ensure_ascii=False))
    print(json.dumps(result["by_delivery_group"], ensure_ascii=False))


if __name__ == "__main__":
    main()
