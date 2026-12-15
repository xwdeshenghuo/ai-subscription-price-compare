#!/usr/bin/env python3
"""Compare disclosed ChatGPT Plus against the matching daily market sample."""
import json
from pathlib import Path
stats = json.loads((Path(__file__).resolve().parents[1] / "api/stats.json").read_text(encoding="utf-8"))
print("ChatGPT Plus", stats.get("own_plus_cny"), "同类样本中位价", stats["direct_warranty"]["median_cny"])
