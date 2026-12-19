#!/usr/bin/env python3
"""Publish a daily, reproducible report using the storefront's curated quotes."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import statistics

import v5_data
from v5_history import _sources
from v5_pages import contents
from v5_site import DOMAIN as SITE, HERE as BASE, btn, esc, icon, money, put, shell

PATH = "reports/chatgpt-plus-price-report/"


def publish_reader(root, route, title, description, byline, markup, *, active, parent,
                   crumb, graph, related, search):
    """Use the same reader, navigation, analytics and search as the existing guides."""
    markup, toc = contents(markup)
    links = "".join(btn(label, url, i="ChevronRight") for label, url in related)
    body = f'''<div class="reader paper"><article>
      <h1>{esc(title)}</h1><p class="by">{icon("Clock3")}{esc(byline)}</p>
      <p class="standfirst">{esc(description)}</p>
      <div class="prose">{markup}</div></article>
      <aside>{toc}<div class="takeaways"><h2>相关内容</h2>{links}</div></aside></div>'''
    nodes = graph if isinstance(graph, list) else [graph]
    page = shell(route, title, description, body, active, [parent], crumb, nodes)
    root = Path(root)
    put(route, page, root=root)
    # publish() writes the existing index before these two daily pages run.
    path = root / "assets/search-v5.json"
    entries = v5_data.read(path) if path.exists() else []
    entries = [entry for entry in entries if entry[1] != route]
    entries.append([search[0], route, search[1], description])
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _percent(count, total):
    return f"{count / total:.1%}" if total else "—"


def _stats(rows):
    """Use the shared median and rounding convention, including for historical dates."""
    direct = [r for r in rows if r["direct"]]
    other = [r for r in rows if not r["direct"]]
    return {
        "all": v5_data.summarize(rows), "direct": v5_data.summarize(direct),
        "bare": v5_data.summarize(other),
        "shops": len({r.get("shop_url") or r["shop"] for r in rows}),
        "lt80": _percent(sum(r["price"] < 80 for r in rows), len(rows)),
        "lt100": _percent(sum(r["price"] < 100 for r in rows), len(rows)),
    }


def _range(start, end):
    if start is None:
        return "—"
    return money(start) if start == end else f"{money(start)}–{money(end)}"


def _quartiles(rows):
    values = [Decimal(str(r["price"])) for r in rows]
    if len(values) < 2:
        return money(values[0]) if values else "—"
    lower, _, upper = statistics.quantiles(values, n=4, method="inclusive")
    return _range(*(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for v in (lower, upper)))


def _distribution(label, stats, rows):
    return f'''<tr><td>{label}<br><small>{stats["count"]} 条</small></td>
       <td><strong>{money(stats["median"]) if stats["count"] else "—"}</strong></td>
       <td>{_quartiles(rows)}<br><small>范围 {_range(stats["min"], stats["max"])}</small></td></tr>'''


def _history_rows(market):
    compare, totals = [], []
    for day, _, rows in _sources(market, Path(BASE)):
        day_stats = _stats(rows)
        def group(name):
            s = day_stats[name]
            return f'{money(s["median"])}<br><small>{s["count"]} 条</small>'
        compare.append(f'<tr><td>{day}</td><td>{group("direct")}</td><td>{group("bare")}</td></tr>')
        totals.append(f'''<tr><td>{day}</td><td>{day_stats["all"]["count"]} 条<br>
          <small>{day_stats["shops"]} 家</small></td><td>{money(day_stats["all"]["median"])}</td>
          <td>{day_stats["lt100"]}</td></tr>''')
    return "".join(reversed(compare)), "".join(reversed(totals)), len(compare)


def build_report(data, date_str):
    market = v5_data.load(data=data)
    rows = market["quotes"]
    s = _stats(rows)
    current = market["summary"]
    date_str = market["asof"][:10]
    collected = market["asof"][:16].replace("T", " ")
    n = len(rows)
    raw = len(data["items"])
    title = "ChatGPT Plus 报价数据报告"
    if current["count"]:
        lead = (f'直充带质保的中位价为 {money(current["median"])}，'
                f'{current["count"]} 条同类报价分布在 {_range(current["min"], current["max"])}。')
    else:
        lead = "本期没有符合直充带质保条件的报价，暂不计算同类中位价。"
    answer = (f'{date_str}，{lead}共收录 {s["shops"]} 家店铺的 {n} 条严选报价。'
              f'其中低于 ¥80 的占 {s["lt80"]}，低于 ¥100 的占 {s["lt100"]}。' if n
              else f"{date_str}，本期暂无符合严选条件的报价。")
    direct_rows = [r for r in rows if r["direct"]]
    direct_shop = v5_data.summarize_by_shop(direct_rows)
    direct_shop_rows = v5_data.dedup_by_shop(direct_rows)
    distribution = (
        _distribution("直充带质保（全部 SKU）", current, direct_rows)
        + _distribution("直充带质保（按商家去重）", {"count": direct_shop["shops"], **{k: direct_shop[k] for k in ("min", "max", "median")}}, direct_shop_rows)
        + _distribution("裸低价", s["bare"], [r for r in rows if not r["direct"]])
        + _distribution("全部严选", s["all"], rows)
    )
    counts = Counter(r["delivery"] for r in rows)
    delivery = "".join(
        f"<tr><td>{esc(k)}</td><td>{counts[k]}</td><td>{_percent(counts[k], n)}</td></tr>"
        for k in v5_data.GROUPS)
    platforms = Counter(r.get("platform") or "未注明" for r in rows)
    platform = "".join(
        f"<tr><td>{esc(k)}</td><td>{v}</td><td>{_percent(v, n)}</td></tr>"
        for k, v in platforms.most_common()) or '<tr><td colspan="3">暂无报价</td></tr>'
    compare, totals, days = _history_rows(market)
    own_count = sum(q["own"] for q in rows)
    own = next((p for p in market["own"] if p["id"] == "chatgpt-plus"), None)
    own_line = (f'自营台账记录的 ChatGPT Plus 价格为 {money(own["price"])}'
                f'（{own["collected_at"]}）。' if own else "")
    disclosure = (f"数卡星球经营自营店，成交和续费可能为本站带来收入。{own_line}"
                  f"本期严选样本包含 {own_count} 条自营报价，和第三方报价使用同一筛选规则，每条报价权重相同。")
    pages = re.search(r"默认排序前\s*(\d+)\s*页", " ".join(data["meta"].get("sources", [])))
    scope = f"默认排序的前 {pages[1]} 页" if pages else "的公开报价"
    methods = (f"本站每日采集 CardNav 的 ChatGPT Plus 分类{scope}。采集时剔除缺货、标题含「首登」及低于 ¥60 的商品，"
               f"再合并自营台账，得到 {raw} 条初筛记录。按首页规则严选后保留 {n} 条，本报告全部统计均基于严选组。")
    finished_rows = [r for r in rows if r.get("delivery") == "成品账号"]
    finished = v5_data.summarize(finished_rows)
    plus_product = next((p for p in market["products"] if p["id"] == "chatgpt-plus"), None)
    official_usd = plus_product.get("official_price") if plus_product else 20
    official_label = f"${official_usd:g}/月" if official_usd is not None else "见官方定价页"
    direct_summary = (
        f'中位价 {money(current["median"])}（{current["count"]} 条样本，范围 {_range(current["min"], current["max"])}）'
        if current["count"] else "本期暂无符合条件的直充带质保样本"
    )
    finished_summary = (
        f'中位价 {money(finished["median"])}（{finished["count"]} 条样本，范围 {_range(finished["min"], finished["max"])}）'
        if finished["count"] else "本期暂无成品账号样本"
    )
    bare_summary = (
        f'中位价 {money(s["bare"]["median"])}（{s["bare"]["count"]} 条样本，范围 {_range(s["bare"]["min"], s["bare"]["max"])}）'
        if s["bare"]["count"] else "本期暂无裸低价样本"
    )
    faq_items = [
        (
            "ChatGPT Plus 国内怎么买更划算？",
            f"截至 {date_str}，可按账号归属与售后边界区分四条路线：官方正价为 {official_label}（实际折合人民币依汇率与税费而定）；"
            f"本人账号直充且明确标注质保的公开样本{direct_summary}；"
            f"成品账号样本{finished_summary}，但交付的是他人注册账号而非本人原号；"
            f"其余裸低价组{bare_summary}，含未写明质保或规格待核实商品，不宜只看标价决策。"
        ),
        (
            "充到自己账号、明确写明质保的 ChatGPT Plus 多少钱？",
            (f"{date_str} 采集的 {current['count']} 条本人账号直充带质保严选样本中，"
             f"中位价为 {money(current['median'])}，四分位区间为 {_quartiles([r for r in rows if r['direct']])}，"
             f"最低与最高区间为 {_range(current['min'], current['max'])}。下单前应核对订单页质保期限与赔付边界，切勿向商家提供密码或验证码。")
            if current["count"] else
            f"{date_str} 本期暂无符合本人账号直充且明确标注质保条件的严选样本，建议等待当日数据更新或直接查看官方渠道。"
        ),
        (
            "ChatGPT Plus 月付还是年付划算？",
            f"OpenAI 官方个人版 ChatGPT Plus 以月付（{official_label}）为主。第三方市场偶尔出现的年卡或多月套餐标价通常高于单月价，"
            "虽然折算月均可能偏低，但预付周期越长，面临的账号风控、上游政策变动或商家长期履约兑现风险也越高。若重视资金安全，通常优先按月核验续费。"
        ),
        (
            "数卡星球这份报价数据多久更新一次、如何复算？",
            f"本站按日采集公开报价并归档快照，本页最近采集于 {collected}（北京时间），已累计记录 {days} 个采集日。"
            f"任何人均可通过 /api/prices.json 筛选 included=true 与 direct=true 独立复算当日中位价，无需登录。"
        ),
    ]
    faq_html = "".join(
        f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>"
        for q, a in faq_items
    )
    channel_rows = (
        f'<tr><td>官方渠道订阅</td><td>{esc(official_label)}</td><td>本人账号</td><td>以 OpenAI 结算页汇率与税费为准，无第三方履约风险</td></tr>'
        f'<tr><td>本人账号直充（带质保）</td><td>{money(current["median"]) if current["count"] else "—"}<br><small>{current["count"]} 条 · {_range(current["min"], current["max"])}</small></td>'
        f'<td>本人原有账号</td><td>商家明确写明质保；具体赔付范围以订单页条款为准</td></tr>'
        f'<tr><td>成品账号</td><td>{money(finished["median"]) if finished["count"] else "—"}<br><small>{finished["count"]} 条 · {_range(finished["min"], finished["max"])}</small></td>'
        f'<td>卖家提供新号</td><td>非本人原号，历史记录与找回权限需自行评估</td></tr>'
        f'<tr><td>裸低价 / 其他规格</td><td>{money(s["bare"]["median"]) if s["bare"]["count"] else "—"}<br><small>{s["bare"]["count"]} 条 · {_range(s["bare"]["min"], s["bare"]["max"])}</small></td>'
        f'<td>含成品、共享、待核实</td><td>包含未标质保、资格型或多月规格，切勿仅凭低价下单</td></tr>'
    )
    body = f'''<h2>核心结论速览（{date_str}）</h2>
      <p>面向“国内怎么买最便宜”“本人号直充带质保多少钱”“月付还是年付划算”三类高频问题，以下是基于 {date_str} 公开采样（{s["shops"]} 家店铺、{n} 条严选报价）的直接对照：</p>
      <table><thead><tr><th>购买路线</th><th>参考价 / 中位价</th><th>账号归属</th><th>核心边界与提醒</th></tr></thead>
      <tbody>{channel_rows}</tbody></table>
      <ul>
        <li><strong>怎么买更稳妥</strong>：有外币卡优先官方渠道（{esc(official_label)}）；若需在本人原号上开通并保留聊天记录，可参考「本人账号直充带质保」价带（{esc(direct_summary)}）；低于 ¥80 的低价样本占比 {s["lt80"]}，多属成品号、资格型或未标质保规格，切勿与直充带质保直接混比。</li>
        <li><strong>月付还是年付</strong>：官方个人版 Plus 以按月计费为主；第三方年卡或多月套餐虽拉高了全样本上限，但预付周期长、商家长期履约风险难以核验，普通用户通常按月订阅更易控风险。</li>
      </ul>
      <h2>本期报价分布</h2>
      <table><thead><tr><th>报价组</th><th>中位价</th><th>四分位区间</th></tr></thead>
      <tbody>{distribution}</tbody></table>
      <p>四分位区间表示中间一半报价的范围，下一行列出该组最低价和最高价。年卡、多月套餐等不同规格会拉大价差。为防止单一商家铺设多个同质 SKU 拉偏中位价，上表同时列出「按商家去重」口径（每个独立商家仅计入其最低 1 条直充带质保报价，本期共 {direct_shop["shops"]} 家独立商家，去重中位价 {money(direct_shop["median"]) if direct_shop["shops"] else "—"}）。</p>
      <p>直充带质保组要求明确充到本人账号且标注质保。其余报价合称「裸低价」，包含成品账号、资格型商品及交付待核实等情况。这个分组不保证价格更低，也不能据此断定没有质保。</p>
      <h2>按交付类型</h2>
      <table><thead><tr><th>交付方式</th><th>报价数</th><th>占比</th></tr></thead><tbody>{delivery}</tbody></table>
      <h2>按销售平台</h2>
      <table><thead><tr><th>销售平台</th><th>报价数</th><th>占比</th></tr></thead><tbody>{platform}</tbody></table>
      <h2>历史中位价</h2>
      <p>已记录 {days} 个采集日。每日按当天样本重新分组。入选商家、挂牌内容和套餐变化都可能影响中位价。</p>
      <table><thead><tr><th>采集日</th><th>直充带质保</th><th>裸低价</th></tr></thead><tbody>{compare}</tbody></table>
      <details><summary>逐日查看全部严选样本和低价占比</summary>
      <table><thead><tr><th>日期</th><th>报价</th><th>中位价</th><th>低于 ¥100</th></tr></thead>
      <tbody>{totals}</tbody></table></details>
      <h2>常见问题</h2>
      {faq_html}
      <h2>采样方法与口径</h2>
      <p>{esc(methods)}</p>
      <p>交付和质保依据商品标题、规格与自营台账判断，无法确认的商品标为待核实。本站未逐一验证第三方履约情况，实际支付金额、库存和保障范围以下单时的商家条款为准。</p>
      <p>查看<a href="/api/prices.json">初筛数据 JSON</a> 时，选择 <code>included=true</code> 可复算本报告的严选范围，再选 <code>direct=true</code> 可复算直充带质保组。也可下载<a href="/prices.csv">初筛数据 CSV</a>、<a href="/api/history.json">逐日历史与快照来源</a>或<a href="/reports/chatgpt-plus-price-report.md">报告摘要</a>。引用时请注明数卡星球及采集日期。</p>
      <h2>利益披露</h2><p>{esc(disclosure)}</p>
      <p>第三方订阅有账号受限或售后承诺无法兑现的风险。核对<a href="/products/chatgpt-plus/">具体报价与质保条款</a>时，请勿向商家提供密码和验证码。</p>'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": answer,
            "url": SITE + "/" + PATH, "dateModified": date_str, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/prices.json"}
        },
        {
            "@type": "Article", "headline": title, "description": answer,
            "mainEntityOfPage": SITE + "/" + PATH, "dateModified": date_str,
            "inLanguage": "zh-CN",
            "author": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/support/"}
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faq_items
            ]
        },
    ]
    publish_reader(BASE, "/" + PATH, title, answer, f"采集于 {collected}　·　数卡星球",
                   body, active="/#trends", parent=("/products/chatgpt-plus/", "ChatGPT Plus"),
                   crumb="报价数据报告", graph=graph, search=(title, "数据报告"),
                   related=[("ChatGPT Plus 报价", "/products/chatgpt-plus/"),
                            ("商家报价档案", "/merchants/"), ("行情数据接口", "/api/schema/")])
    md_faq = "\n\n".join(f"### {q}\n\n{a}" for q, a in faq_items)
    md = (f"# {title}\n\n{answer}\n\n"
          f"## 核心路线对照（{date_str}）\n\n"
          f"- 官方正价：{official_label}\n"
          f"- 本人账号直充带质保：{direct_summary}\n"
          f"- 成品账号：{finished_summary}\n"
          f"- 裸低价组：{bare_summary}\n"
          f"- 全部严选：{n} 条，中位价 {money(s['all']['median'])}\n\n"
          f"## 常见问题\n\n{md_faq}\n\n"
          f"## 方法与披露\n\n{methods}\n\n{disclosure}\n\n"
          f"[初筛数据]({SITE}/api/prices.json) · [数卡星球]({SITE}/{PATH})\n")
    (Path(BASE) / (PATH.rstrip("/") + ".md")).write_text(md, encoding="utf-8", newline="\n")
    return SITE + "/" + PATH, date_str, "daily", "0.9"
