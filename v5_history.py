"""Recompute daily market groups and meaningful merchant records from public snapshots."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
import hashlib
from pathlib import Path
import re
from urllib.parse import urlsplit

from v5_data import BASE, GROUPS, _quote, _valid_price, _write_json, read, summarize


def _sources(market, base):
    """Use at most one record per day. The current build takes precedence.

    data/historical-sources/ contains the public fields of git prices.json for
    7–12 December. On 9 December use the last of the two captures that day.
    Original commit ID and blob SHA-256 are included for independent comparison.
    Never mix a later snapshot's stock observations into a previous day.
    """
    current = market["asof"][:10]
    files = {}
    for folder in ("historical-sources", "snapshots"):
        for path in (base / "data" / folder).glob("????-??-??.json"):
            if date.fromisoformat(path.stem) < date.fromisoformat(current):
                files[path.stem] = path
    from build_static import whitelist_filter
    for day, path in sorted(files.items()):
        src = read(path)
        meta = src["meta"]
        stamp = meta["fetched_at"]
        if (datetime.fromisoformat(stamp).date().isoformat() != day
                or meta.get("listed", len(src["items"])) != len(src["items"])):
            raise ValueError(f"快照的日期或样本量不一致 {path.name}")
        if any(not _valid_price(r["price"]) or r["currency"] != "CNY" for r in src["items"]):
            raise ValueError(f"快照的价格或币种不一致 {path.name}")
        kept, _ = whitelist_filter(src["items"], day)
        origin = {"source": "/" + path.relative_to(base).as_posix(), "asof": stamp}
        if "commit" in meta:
            origin["commit"] = meta["commit"]
        yield day, origin, [_quote(r, stamp) for r in kept]
    yield current, {"source": "/prices.json", "asof": market["asof"]}, market["quotes"]


def _identity(q):
    # The merchant page identifies the shop even when its display name changes.
    # Never attribute two unrelated shops to the same name.
    u = urlsplit(q.get("shop_url", ""))
    if (u.scheme != "https" or u.netloc != "cardnav.xyz"
            or not re.fullmatch(r"/market/shop/[^/]+/?", u.path)):
        return None
    key = u.path.rstrip("/")
    return "merchant-" + hashlib.sha256(key.encode()).hexdigest()[:12]


def _record(day, q):
    return {
        "date": day, "title": q["title"], "price": q["price"], "delivery": q["delivery"],
        "warranty": q["warranty"], "direct": q["direct"], "shop": q["shop"],
        "stock_text": "当时未记录" if q["own"] else q["stock_text"],
        "collected_at": q["collected_at"], "source": "自营台账" if q["own"] else "CardNav"
    }


def _daily(day, origin, rows):
    direct_rows = [r for r in rows if r["direct"]]
    direct = summarize(direct_rows)
    # 四分位给价格指数页用:中位之外看分布带宽,样本<2 时退化为中位本身。
    import statistics
    prices = sorted(r["price"] for r in direct_rows)
    if len(prices) >= 2:
        q1, _, q3 = statistics.quantiles(prices, n=4, method="inclusive")
        direct = {**direct, "p25": round(q1, 2), "p75": round(q3, 2)}
    elif prices:
        direct = {**direct, "p25": prices[0], "p75": prices[0]}
    else:
        direct = {**direct, "p25": None, "p75": None}
    groups = {name: summarize(r for r in rows if r["delivery"] == name) for name in GROUPS}
    return {"date": day, **origin, **direct, "displayed": len(rows), "groups": groups,
            "bare": summarize(r for r in rows if not r["direct"])}


def enrich(market, *, base=BASE, root=BASE):
    """Attach daily groups and repeat observations. Only write the public summary."""
    history, merchants = [], []
    observations = defaultdict(list)
    for day, origin, rows in _sources(market, Path(base)):
        history.append(_daily(day, origin, rows))
        for q in rows:
            shop_id = _identity(q)
            if shop_id:
                observations[shop_id].append(_record(day, q))
    if any(history[-1][k] != value for k, value in market["summary"].items()):
        raise ValueError("当日报价与历史汇总不一致")
    linked = set()
    for q in market["quotes"]:
        q.pop("merchant_id", None)
        shop_id = _identity(q)
        observed = observations.get(shop_id, [])
        dates = {r["date"] for r in observed}
        if len(dates) < 2:
            continue
        q["merchant_id"] = shop_id
        if shop_id not in linked:
            merchants.append({
                "id": shop_id, "shop": q["shop"], "shop_url": q["shop_url"],
                "source": "自营台账" if q["own"] else "CardNav", "platform": q.get("platform", ""),
                "verification": q["verification"], "latest": history[-1]["date"],
                "days": len(dates), "history": observed,
            })
            linked.add(shop_id)
    merchants.sort(key=lambda merchant: (-merchant["days"], merchant["shop"].casefold()))
    market.update(history=history, merchants=merchants)
    # 缺失日期明确标注(采集失败日),不插值不编造。
    from datetime import timedelta
    have = {h["date"] for h in history}
    missing, day = [], date.fromisoformat(history[0]["date"])
    while day <= date.fromisoformat(history[-1]["date"]):
        if day.isoformat() not in have:
            missing.append(day.isoformat())
        day += timedelta(days=1)
    _write_json(Path(root) / "api/history.json", {
        "product_id": "chatgpt-plus", "asof": market["asof"], "currency": "CNY",
        "method": "按采集日和同日严选规则重算。主统计仅含直充且标注质保的报价。"
                  "groups 按交付类型分组，未核实的商品单列。空组价格为 null，缺失日期不插值。"
                  "注意过滤截断：严选剔除标价<60元的条目，各组 min 贴近60是过滤地板、不是市场最低价；"
                  "成品账号组混含整月/残期/半价资格/多月规格，中位不可与直充横比（分档见 qa 问答页）；"
                  "直充样本小且含静态挂牌，中位可能多日锚定同一挂牌价，引用须带 count。",
        "missing_dates": missing,
        "missing_note": "以下日期采集失败、无快照,数据缺失未补造:" + "、".join(missing) if missing else "",
        "history": history
    })
    return market


def _profile(merchant, dates):
    from v5_site import esc, icon, money, seller_name
    records = merchant["history"]
    latest = [r for r in records if r["date"] == merchant["latest"]]
    current = latest[0]
    stamp = (current["collected_at"] or current["date"])[:16].replace("T", " ")
    typ = current["delivery"] if len(latest) == 1 else f"{len(latest)} 条在列"
    cover = current["warranty"] if len(latest) == 1 else "分项查看"
    prices = sorted({r["price"] for r in latest})
    price = " – ".join(money(p) for p in [prices[0], prices[-1]]) if len(prices) > 1 else money(prices[0])
    observed = {r["date"] for r in records}
    marks = "".join('<i class="seen"></i>' if d in observed else '<i></i>' for d in dates)
    name = seller_name(merchant["shop"])
    source = "数卡星球自营" if merchant["source"] == "自营台账" else merchant["source"]
    rows = []
    for r in sorted(records, key=lambda row:row["date"], reverse=True):
        title = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27bf\ufe0f\u200d\u200b]+", "", r["title"])
        rows.append(f'''<tr><td><time>{esc(r["date"])}</time></td>
            <td>{esc(title)}</td><td>{esc(r["delivery"])}</td>
            <td>{esc(r["warranty"])}</td><td>{esc(r["stock_text"])}</td>
            <td>{money(r["price"])}</td></tr>''')
    return f'''<details class="ma-shop" id="{esc(merchant["id"])}" data-name="{esc(merchant["shop"])}"
      data-groups="{esc(' '.join(sorted({r["delivery"] for r in latest})))}">
      <summary class="ma-grid">
        <span class="ma-name">{esc(name)}<small>{esc(source)} · {esc(merchant["platform"])}</small></span>
        <span class="ma-type">{esc(typ)}</span>
        <span class="ma-cover">{esc(cover)}</span>
        <span class="ma-days"><span aria-hidden="true">{marks}</span>{merchant["days"]} 天</span>
        <strong>{price}</strong>{icon("ChevronDown")}
      </summary>
      <div class="ma-detail"><p>来源 {esc(source)} · 最近记录 {esc(stamp)} · 质保信息来自商品标题或自营商品说明，具体保障范围请向商家确认。</p>
      <table><thead><tr><th>记录日期</th><th>商品标题</th><th>交付类型</th><th>质保标注</th><th>库存标注</th><th>当日报价</th></tr></thead>
      <tbody>{"".join(rows)}</tbody></table></div></details>'''


def archive(market):
    """One indexable archive with deep links. No thin merchant landing pages."""
    from v5_site import shell, intro, btn, icon, esc
    shops = market["merchants"]
    dates = [d["date"] for d in market["history"]]
    cards = "".join(_profile(shop, dates[-9:]) for shop in shops)
    available = {r["delivery"] for s in shops for r in s["history"] if r["date"] == dates[-1]}
    options = "".join(f"<option>{esc(group)}</option>" for group in GROUPS if group in available)
    title = "商家报价档案"
    desc = "查看 ChatGPT Plus 商家历次报价、交付方式及质保标注。仅收录本期仍有报价且至少两天有记录的商家。"
    body = intro(title, f'ChatGPT Plus · {dates[0]} 至 {dates[-1]}，收录至少两个日期有记录且本期仍有报价的商家。',
                 btn("返回订阅比价", "/#quotes"))
    body += f'''<section class="paper ma-index" aria-label="商家记录">
    <div class="ma-controls">
      <label>{icon("Search")}<input id="ma-query" type="search" aria-label="搜索商家" placeholder="搜索商家名称" maxlength="72"></label>
      <select id="ma-type" aria-label="筛选交付方式"><option value="">全部交付方式</option>{options}</select>
      <span id="ma-count" aria-live="polite">{len(shops)} 家商家</span>
    </div>
    <div class="ma-grid ma-labels" aria-hidden="true"><span>商家与来源</span><span>交付方式</span>
      <span>质保标注</span><span>采集记录</span><span>最新报价</span></div>
    {cards}
    <div id="ma-empty" {'hidden' if shops else ''}>{"没有匹配的商家。请更换关键词或交付方式。" if shops else "暂时没有满足收录条件的商家。"}</div>
    </section>
    <div class="ma-note"><p>按记录天数排列。蓝色短线表示最近 {min(9,len(dates))} 个采集日中有报价的日期，灰色表示没有记录。缺少记录不代表商品下架。质保信息来自商家标注或自营商品说明。本站未核验第三方履约情况。</p>
    {btn("报价来源与分类", "/support/#method")}{btn("查看历史数据", "/api/history.json")}</div>
    <script>
    (() => {{
      const root = document.querySelector('.ma-index');
      const boxes = [...root.querySelectorAll('details')];
      const search = root.querySelector('#ma-query'), group = root.querySelector('#ma-type');
      function filter() {{
        let count = 0;
        for(const box of boxes) {{
          box.hidden = !box.dataset.name.toLowerCase().includes(search.value.trim().toLowerCase())
            || (group.value !== '' && !box.dataset.groups.split(' ').includes(group.value));
          if (!box.hidden) count++;
        }}
        root.querySelector('#ma-count').textContent = count + ' 家商家';
        root.querySelector('#ma-empty').hidden = !!count;
      }}
      function locate() {{
        const box = boxes.find(x => x.id === location.hash.slice(1));
        if (!box) return;
        if (box.hidden) {{ search.value=''; group.value=''; filter(); }}
        box.open = true;
        box.scrollIntoView({{block:'start',behavior:'instant'}});
      }}
      search.addEventListener('input',filter);
      group.addEventListener('change',filter);
      window.addEventListener('hashchange',locate);
      locate();
    }})();
    </script>'''
    return shell("/merchants/", title, desc, body, "/#quotes", [("/products/", "订阅比价")],
                 extra='<link rel="stylesheet" href="/assets/v5-archive.css">')
