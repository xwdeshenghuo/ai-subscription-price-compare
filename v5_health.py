"""Offline collection guardrails. Reports contain no exception strings or source rows."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent
CST = timezone(timedelta(hours=8))


class Alert(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def report_dir(directory=None):
    path = Path(directory or os.environ.get("SHUKA_HEALTH_DIR") or
                BASE.parent / ".shuka-health").resolve()
    if path == BASE or BASE in path.parents:
        raise Alert("REPORT_INSIDE_SITE")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
        try:
            temp.write(data)
        except Exception:
            temp.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        if os.name != "nt" and BASE in path.parents:
            tmp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def report(folder, stats, status, code):
    now = datetime.now(CST)
    record = dict(stats, time=now.isoformat(timespec="seconds"), status=status, code=code)
    data = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False).encode()
    atomic(folder / (now.strftime("%Y%m%d-%H%M%S-%f") + ".json"), data)
    atomic(folder / "latest.json", data)


def freshness(path, now=None):
    data = json.loads(path.read_text(encoding="utf-8"))
    age = (now or datetime.now(CST)) - datetime.fromisoformat(data["meta"]["fetched_at"])
    if age > timedelta(hours=36) or age < -timedelta(minutes=15) or not data["items"]:
        raise Alert("STALE_OR_INVALID_TIMESTAMP")


def check(data, target, pages, stats):
    from v5_data import load, read
    stats.update(stage="validation", unique=data["meta"]["crawled"], listed=len(data["items"]))
    if stats["unique"] < 70 * pages:
        raise Alert("PARTIAL_OR_REPEATED_PAGES")
    # 源站改版会让字段解析大面积落空(如2026-12-23库存徽标改数字):
    # 库存未知占比过高必须告警,不能静默靠严选规则把样本踢小。
    cardnav = [q for q in data["items"] if q.get("source") == "cardnav"]
    if cardnav and sum(1 for q in cardnav if not str(q.get("stock") or "").strip()) > len(cardnav) * 0.3:
        stats["warnings"].append("STOCK_FIELD_MOSTLY_EMPTY")
    market = load(data=data)
    current = market["summary"]
    stats.update(displayed=len(market["quotes"]), comparable=current["count"])
    if not current["count"]:
        raise Alert("NO_COMPARABLE_QUOTES")
    if not target.is_file():
        return
    previous = read(target)
    if datetime.fromisoformat(previous["meta"]["fetched_at"]) > datetime.fromisoformat(data["meta"]["fetched_at"]):
        raise Alert("OLDER_THAN_LAST_SNAPSHOT")
    # A prior price can legitimately differ from today's own catalog. Apply
    # that day's public comparison criteria, not today's manual SKU prices.
    from build_static import whitelist_filter
    from v5_data import classify, summarize
    prior, _ = whitelist_filter(previous["items"], previous["meta"]["fetched_at"][:10])
    old = summarize(q for q in prior if classify(q)["direct"])
    if previous["meta"].get("crawled", 0) == pages * 100:
        if len(market["quotes"]) < len(prior) * 0.35:
            raise Alert("DISPLAYED_SAMPLE_COLLAPSE")
        if old["count"] >= 5 and current["count"] < old["count"] * 0.35:
            raise Alert("COMPARABLE_SAMPLE_COLLAPSE")
    # 主源整轮故障时 pages=0,上面的守卫不触发,会把 76 条样本塌到十几条
    # 还照常发布。上一轮样本够大时,新样本塌到 35% 以下一律保留旧文件。
    if len(previous["items"]) >= 50 and len(data["items"]) < len(previous["items"]) * 0.35:
        raise Alert("DISPLAYED_SAMPLE_COLLAPSE")
    if old["count"] >= 5 and current["count"] >= 5:
        drift = abs(current["median"] / old["median"] - 1)
        stats["median_change_pct"] = round(drift * 100, 2)
        if drift >= 0.4:
            raise Alert("MEDIAN_SHOCK")
        if drift >= 0.2:
            stats["warnings"].append("MEDIAN_SHIFT")
    def sku(q):
        return (q["shop_url"], q["url"], q["variant"], q["title"])
    prices = {sku(q): q["price"] for q in previous["items"] if q["source"] == "cardnav"}
    changed = []
    for q in data["items"]:
        prev = prices.get(sku(q))
        if q["source"] != "cardnav" or not prev:
            continue
        ratio = q["price"] / prev
        if ratio >= 5 or ratio <= 0.2:
            raise Alert("EXTREME_SKU_CHANGE")
        if abs(ratio - 1) >= 0.35:
            changed.append(q["rank"])
    if changed:
        stats["warnings"].append("SKU_PRICE_SHIFT")
        stats["changed_public_ranks"] = changed


def commit_snapshot(data, target, folder, build, stats):
    """Render in a private copy. Commit prices last, roll back on write errors."""
    payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).encode()
    if not build:
        stats["stage"] = "write"
        atomic(target, payload)
        return
    stats["stage"] = "build"
    with tempfile.TemporaryDirectory(prefix="staging-", dir=folder) as tmp:
        stage = Path(tmp) / "site"
        def ignore(directory, names):
            return [name for name in names if (name.startswith(".") and name != ".well-known")
                    or name in ("node_modules", "tests", "__pycache__", "site-screenshots-2026-12-09")
                    or (Path(directory) / name).is_symlink()]
        shutil.copytree(BASE, stage, ignore=ignore)
        (stage / "prices.json").write_bytes(payload)
        before = {p: sha256(p.read_bytes()).digest() for p in stage.rglob("*") if p.is_file()}
        command = ("import build_static, v5_data; build_static.build(); "
                   "v5_data.validate(v5_data.load())")
        job = subprocess.run([sys.executable, "-B", "-c", command], cwd=stage,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        if job.returncode:
            raise Alert("STATIC_BUILD_FAILED")
        stats["stage"] = "write"
        originals = {}
        try:
            for src in stage.rglob("*"):
                if not src.is_file() or src == stage / "prices.json":
                    continue
                new = src.read_bytes()
                if before.get(src) == sha256(new).digest():
                    continue
                dest = BASE / src.relative_to(stage)
                if dest.resolve() != dest:
                    raise Alert("UNSAFE_OUTPUT_PATH")
                old = dest.read_bytes() if dest.exists() else None
                if old != new:
                    if (sha256(old).digest() if old is not None else None) != before.get(src):
                        raise Alert("OUTPUT_CHANGED_DURING_BUILD")
                    originals[dest] = old
                    atomic(dest, new)
            atomic(target, payload)
        except Exception:
            for path, old in reversed(originals.items()):
                if old is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic(path, old)
            raise
