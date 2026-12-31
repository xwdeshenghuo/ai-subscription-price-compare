"""Shared evidence rules: timestamps never imply successful payment or live fulfillment."""
from datetime import datetime, timedelta, timezone
import math
import re

CST = timezone(timedelta(hours=8))
MAX_AGE = timedelta(hours=48)

def observation_time(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return t.replace(tzinfo=CST) if t.tzinfo is None else t.astimezone(CST)
    except ValueError:
        return None

def freshness(value, now=None):
    t = observation_time(value)
    clock = observation_time(now) if isinstance(now, str) else now
    clock = clock or datetime.now(CST)
    if t is None:
        return "unknown"
    age = clock - t
    if age < -timedelta(minutes=15):
        return "invalid"
    return "stale" if age > MAX_AGE else "recent"

def valid_price(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0

def explicit_stock(text):
    """Only one unambiguous stock phrase counts; negation wins, mixed claims unknown."""
    if not isinstance(text, str):
        return ""
    if re.search(r"库存(?:待核实|未知)|库存以.*?为准|不保证库存", text):
        return ""
    out = bool(re.search(r"缺货|售罄|无货|库存为?\s*0\s*(?:件|个|份|$)", text))
    matches = re.findall(r"(?:库存|剩余)\s*[:：]?\s*(\d+)\s*(?:件|个|份)?", text)
    labels = re.findall(r"库存\s*[:：]?\s*(很多|一般|充足|低|少量)|(?<!无)(?<!缺)(有货|现货)", text)
    positive = {("库存"+a if a else b) for a,b in labels}
    nums = {int(n) for n in matches}
    if out:
        return "" if positive or any(n > 0 for n in nums) else "缺货"
    if len(nums) == 1:
        return str(next(iter(nums))) if next(iter(nums)) else "缺货"
    if not nums and len(positive) == 1:
        return next(iter(positive))
    return ""
