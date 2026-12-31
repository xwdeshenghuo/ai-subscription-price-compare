"""Public, read-only collection health summary; no secrets or raw exceptions."""
import json
from collections import Counter
from pathlib import Path
from offer_freshness import freshness

def build_health(root, market):
    root = Path(root)
    raw = market["raw"]
    meta = raw["meta"]
    groups = {}
    for r in raw["items"]:
        groups.setdefault(r.get("source", "unknown"), []).append(r)
    sources = {}
    for key, rows in groups.items():
        states = Counter(freshness(r.get("refreshed") or (meta["fetched_at"] if key == "cardnav" else None)) for r in rows)
        sources[key] = {"sample_count": len(rows), "freshness_counts": dict(states),
                        "collection_status": "partial" if key == "cardnav" and meta.get("degraded") else "recorded"}
    cats_path = root / "data/multi-category-prices.json"
    cats = json.loads(cats_path.read_text(encoding="utf8")).get("categories", {}) if cats_path.exists() else {}
    independent_path = root / "data/independent-merchants.json"
    ind = json.loads(independent_path.read_text(encoding="utf8")) if independent_path.exists() else {}
    sources.setdefault("independent", {}).update(
        snapshot_at=ind.get("generated_at"), snapshot_freshness=freshness(ind.get("generated_at")),
        registered_sites=len(ind.get("merchants", [])),
        successful_sites=sum(m.get("status") == 200 for m in ind.get("merchants", [])))
    sources.setdefault("cardnav", {}).update(pages_fetched=meta.get("pages_fetched"), planned_pages=5,
        collection_status="partial" if meta.get("degraded") else "recorded")
    for k in ("priceai", "tracker", "shop_listing"):
        sources.setdefault(k, {"sample_count": 0, "collection_status": "not_in_snapshot"})
    if meta.get("priceai_collection_status"):
        sources["priceai"].update(collection_status=meta["priceai_collection_status"],
                                  cache_at=meta.get("priceai_cache_at"))
    result = {"asof": meta["fetched_at"], "freshness_policy_hours": 48,
              "note": "来源标注与采集成功不等于商品可购买或支付成功；旧数据只作历史参考。",
              "sources": sources, "categories": {pid: {"snapshot_at": c.get("fetched_at"),
                 "freshness": freshness(c.get("fetched_at")), "sample_count": c.get("count", 0),
                 "collection_status": c.get("collection_status", "recorded"),
                 "source_counts": c.get("source_counts", {}),
                 "priceai_collection_status": c.get("priceai_collection_status", "unreported")} for pid,c in cats.items()}}
    probe = root / "data/own-probe.json"
    if probe.exists():
        report = json.loads(probe.read_text(encoding="utf8"))
        result["own_probe"] = report
        counts=Counter(x.get("status","unknown") for x in report.get("items",[]))
        total=len(report.get("items",[]))
        checked=counts["checked"]
        observed=checked+counts["price_change_review"]
        result["own_probe_summary"]={"total":total,"observed":observed,"verified_price":checked,
          "purchase_ready":sum(x.get("status")=="checked" and x.get("public_purchase_ready") is True for x in report.get("items",[])),
          "not_verified":total-observed,"price_review":counts["price_change_review"],
          "collection_status":"complete" if total and observed==total else "partial" if observed else "unavailable"}
    target = root / "api/source-health.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    return result
