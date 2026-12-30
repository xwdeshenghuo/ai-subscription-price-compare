#!/usr/bin/env python3
"""Publish a daily, reproducible report using the storefront's curated quotes."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import statistics

import independent_layers
import v5_data
from v5_history import _sources
from v5_pages import contents
from v5_site import DOMAIN as SITE, HERE as BASE, btn, buyable, esc, icon, money, put, shell, store_link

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
    title = "ChatGPT Plus多少钱一个月2026:国内直充价格报告"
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
    # 独立站样本分层（AD 线，与问答页同口径）：池内标题归一化丢了交付模式，
    # 凭直爬原文片段明示词分层，样本量与截断随数字披露。
    _snap_path = Path(BASE) / "data/independent-merchants.json"
    _snapshot = (json.loads(_snap_path.read_text(encoding="utf-8"))
                 if _snap_path.is_file() else None)
    ind = independent_layers.layered_stats(
        [i for i in data["items"] if i.get("included", True)], _snapshot)
    ind_dw = ind["layers"].get(independent_layers.LAYER_DIRECT_WARRANTY)
    ind_band = (f'{money(ind["all"]["min"])}–{money(ind["all"]["max"])}'
                if ind["total"] else "暂无样本")
    ind_dw_txt = (f'原文双明示直充带质保 {ind_dw["count"]} 条、中位 {money(ind_dw["median"])}'
                  f'（{money(ind_dw["min"])}–{money(ind_dw["max"])}）'
                  if ind_dw else "原文双明示直充带质保 0 条")
    def _ind_row(k):
        v = ind["layers"].get(k)
        if not v:
            return f'<tr><td>{k}</td><td>0</td><td>—</td><td>—</td></tr>'
        return (f'<tr><td>{k}</td><td>{v["count"]}</td>'
                f'<td><strong>{money(v["median"])}</strong></td>'
                f'<td>{_range(v["min"], v["max"])}</td></tr>')
    ind_table = "".join(_ind_row(k) for k in independent_layers.LAYER_ORDER)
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
    posted_price = (f'数卡星球自营台账于 {own["collected_at"][:10]} 记录为 {money(own["price"])}，实付以订单页为准。'
                    if own and own.get("collected_at") and own.get("price") is not None else "本期未取得带日期的自营台账价。")
    quoted = (f'{date_str}，{current["count"]} 条标注本人号直充且带质保的挂牌中位价为 {money(current["median"])}；'
              f'按 {direct_shop["shops"]} 个商家去重为 {money(direct_shop["median"])}。'
              if current["count"] and direct_shop["shops"] else ("本期没有符合此标注口径的挂牌。" if n else "本期暂无符合此标注口径的挂牌。"))
    opening = ("给自己的账号充 ChatGPT Plus 一个月，这个价贵吗？仅凭挂牌价还不能判断。"
               + posted_price + quoted + "这些挂牌未经逐笔核验，不等于可购买的同规格 30 天价格或成交价。")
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
            f"ChatGPT Plus代充¥128靠谱吗？和独立代充站{ind_band}比差在哪？",
            f"先看规格是否同款:本人账号直充、质保天数、要交什么凭证、能不能开票,四项不同价差就不同。数卡星球自营¥128/月(自营披露)为本人账号直充、30天订阅保障不掉订阅、封号不保,付款后卡密自助充值、需提交Session JSON、不用密码或验证码,开不了增值税发票;独立代充站直爬样本{ind['total']}条/{ind['shops']}家价带{ind_band}、中位{money(ind['all']['median']) if ind['total'] else '—'}({date_str}采集,{ind_dw_txt}),其质保与开票口径以下单页为准。任何商家承诺永不封号都不可信,先买一个月验证交付与售后。"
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
    own_cta = ''
    if own and own.get("price") is not None:
        own_cta = (f'<p class="method">{icon("ShieldCheck")}<span>数卡星球自营 ChatGPT Plus {money(own["price"])}/月'
                   f'（{own["collected_at"][:10]} 核价，本人账号直充，{esc(own["warranty"] if own["warranty"].endswith("保障") else own["warranty"]+"保障")}；下单前核对账号资格与退款规则）。</span>'
                   + store_link(own, True, with_price=True)
                   + btn("查看购买条件", "/products/chatgpt-plus/", i="ChevronRight",
                         event="article_to_product", pid="chatgpt-plus", channel="site") + '</p>')
    dock = (f'<div class="phone-dock">{store_link(own, True, with_price=True)}'
            + btn("购买条件", "/products/chatgpt-plus/", i="ChevronRight",
                  event="article_to_product", pid="chatgpt-plus", channel="site") + '</div>'
            if own and buyable(own) else '')
    body = f'''<h2>核心结论速览（{date_str}）</h2>
      <p>面向“国内怎么买最便宜”“本人号直充带质保多少钱”“月付还是年付划算”三类高频问题，以下是基于 {date_str} 公开采样（{s["shops"]} 家店铺、{n} 条严选报价）的直接对照：</p>
      {own_cta}
      <table><thead><tr><th>购买路线</th><th>参考价 / 中位价</th><th>账号归属</th><th>核心边界与提醒</th></tr></thead>
      <tbody>{channel_rows}</tbody></table>
      <p>点名对照({date_str}采集,以下单页为准):独立代充站直爬样本{ind['total']}条/{ind['shops']}家价带{ind_band}、中位{money(ind['all']['median']) if ind['total'] else '—'}({ind_dw_txt});数卡星球自营¥128/月为本站商品,利益关系明示,30天订阅保障不掉订阅(封号不保),直充本人账号付款后卡密自助充值、需提交Session JSON、不用密码或验证码,个人卖家开不了增值税发票,不承诺永不封号。价差含质保、凭证与开票口径差异,同规格再比。</p>
      <h2>自营 ¥128 与独立代充站对照（{date_str} 采集）</h2>
      <table><thead><tr><th>渠道</th><th>Plus 月价</th><th>交付形态</th><th>质保边界</th></tr></thead><tbody>
      <tr><td>数卡星球自营（本站商品，利益关系明示）</td><td>¥128/月</td><td>本人账号直充，付款后卡密自助充值，需提交Session JSON，不用密码或验证码，自动发货自助充值</td><td>30 天订阅保障不掉订阅；封号、违规不在保障内；个人卖家开不了增值税发票</td></tr>
      <tr><td>独立代充站（直爬公开页样本 {ind['total']} 条/{ind['shops']} 家）</td><td>{ind_band}/月，中位 {money(ind['all']['median']) if ind['total'] else '—'}</td><td>{ind_dw_txt}；其余规格未知，具体凭证要求各站不同</td><td>质保天数、退款与开票口径各站不同，以下单页为准</td></tr>
      </tbody></table>
      <p>独立站价格来源为各站公开页面直爬（快照 {esc(ind['snapshot_at'] or '未标注')}），下单前请再核当日售价。自营价在上方比价表中按纯价格排序、不置顶，排序规则对自营与第三方一致。</p>
      <h2>独立站样本分层中位</h2>
      <p>聚合比价池不收独立自建站，这批样本由本站直爬公开页取得。池内标题归一化不含交付模式，以下按原文片段明示词分层：{esc(ind['method'])}。规格未知中 {ind['unknown_direct_only']} 条原文只明示直充、未明示质保；成品号层为 0 是抓取排除成品号语境的截断，不代表独立站不卖成品号。</p>
      <table><thead><tr><th>独立站分层</th><th>条数</th><th>中位价</th><th>范围</th></tr></thead>
      <tbody>{ind_table}</tbody></table>
      <h2>到期提醒（复购入口）</h2>
      <p>Plus 不能提前叠加：会员没到期时买了也接不上，要等到期掉回免费版后再买才生效。怕忘续费的，可<a href="/remind/">免费设到期提醒</a>（不论在哪买的，到期前3天提醒附比价，也可下载日历不用留邮箱），到期后先对照<a href="/guide/price-history/">历史走势</a>再决定续不续。</p>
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
      <p>买Plus先看这几页:<a href="/guide/chatgpt-plus-how-to-buy/">ChatGPT Plus怎么买</a> · <a href="/guide/ai-subscription-alipay-wechat/">ChatGPT Plus支付宝怎么买2026</a> · <a href="/guide/chatgpt-payment-failed/">ChatGPT付款失败怎么办</a> · <a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus多少钱一个月</a> · <a href="/guide/plus-renew-early/">Plus没到期能提前续费吗</a> · <a href="/guide/ai-subscription-price-table/">Plus/Claude/Gemini国内各多少钱</a></p>
      <h2>常见问题</h2>
      {faq_html}
      {own_cta}
      <h2>采样方法与口径</h2>
      <p>{esc(methods)}</p>
      <p>交付和质保依据商品标题、规格与自营台账判断，无法确认的商品标为待核实。本站未逐一验证第三方履约情况，实际支付金额、库存和保障范围以下单时的商家条款为准。</p>
      <p>查看<a href="/api/prices.json">初筛数据 JSON</a> 时，选择 <code>included=true</code> 可复算本报告的严选范围，再选 <code>direct=true</code> 可复算直充带质保组。也可下载<a href="/prices.csv">初筛数据 CSV</a>、<a href="/api/history.json">逐日历史与快照来源</a>或<a href="/reports/chatgpt-plus-price-report.md">报告摘要</a>。引用时请注明数卡星球及采集日期。</p>
      <h2>利益披露</h2><p>{esc(disclosure)}</p>
      <p>第三方订阅有账号受限或售后承诺无法兑现的风险。核对<a href="/products/chatgpt-plus/" data-event="article_to_product" data-product="chatgpt-plus" data-channel="site" data-category="trend">具体报价与质保条款</a>时，请勿向商家提供密码和验证码。</p>{dock}'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": opening,
            "url": SITE + "/" + PATH, "dateModified": date_str, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/prices.json"}
        },
        {
            "@type": "Article", "headline": title, "description": opening,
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
    publish_reader(BASE, "/" + PATH, title, opening, f"采集于 {collected}　·　数卡星球",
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



def _cat_distribution_rows(cm):
    """Plus-report style distribution table from stored category aggregates."""
    dist = cm.get("distribution") or {}
    groups = [
        ("直充带质保（全部 SKU）", dist.get("direct") or cm["direct"]),
        ("直充带质保（按商家去重）", dist.get("direct_by_shop") or cm["direct_by_shop"]),
        ("成品账号", dist.get("finished") or cm["finished"]),
        ("其余公开样本（裸低价）", dist.get("bare") or cm["bare"]),
        ("全部公开样本", dist.get("all") or cm["all"]),
    ]
    rows = ""
    for label, s in groups:
        count = s.get("count", s.get("shops", 0))
        if s.get("q1") is not None and s.get("q3") is not None:
            quart = _range(s["q1"], s["q3"])
        else:
            quart = "本期快照未记录"
        rows += (f'<tr><td>{label}<br><small>{count} 条</small></td>'
                 f'<td><strong>{money(s["median"]) if count else "—"}</strong></td>'
                 f'<td>{quart}<br><small>范围 {_range(s.get("min"), s.get("max"))}</small></td></tr>')
    return rows


def _cat_count_rows(counts, total, order=None):
    if not counts:
        return ""
    keys = [k for k in (order or []) if k in counts] + [k for k in counts if k not in (order or [])]
    return "".join(
        f"<tr><td>{esc(k)}</td><td>{counts[k]}</td><td>{_percent(counts[k], total)}</td></tr>"
        for k in keys)


def _cat_history(pid, cm):
    """Recorded daily summaries only; fall back to the current snapshot day."""
    path = Path(BASE) / "data/category-history.json"
    entries = []
    if path.is_file():
        try:
            entries = json.loads(path.read_text(encoding="utf-8")).get("categories", {}).get(pid, [])
        except Exception:
            entries = []
    if not entries and cm.get("count"):
        entries = [{"date": (cm.get("fetched_at") or "")[:10], "count": cm["count"],
                    "shops": cm["shops"], "all_median": cm["all"]["median"],
                    "direct_count": cm["direct"]["count"], "direct_median": cm["direct"]["median"],
                    "bare_count": cm["bare"]["count"], "bare_median": cm["bare"]["median"]}]
    return entries

def build_category_reports(data, date_str):
    """Generate GEO-ready decision report pages for each live non-Plus AI category."""
    market = v5_data.load(data=data)
    cats = v5_data.load_categories(BASE)
    if not cats:
        return []
    products = {p["id"]: p for p in market["products"]}
    urls = []
    for pid, cm in cats.items():
        if not cm.get("count"):
            continue
        p = products.get(pid)
        if not p:
            continue
        name = cm.get("name") or p["name"]
        cm_day = (cm.get("fetched_at") or date_str)[:10]
        collected = (cm.get("fetched_at") or date_str)[:16].replace("T", " ")
        route = f"reports/{pid}-price-report/"
        title = f"{name} 报价数据报告"
        usd = p.get("official_price")
        official_label = f"${usd:g}/月" if usd is not None else "见官方定价页"
        d = cm["direct"]
        ds = cm["direct_by_shop"]
        f_stat = cm["finished"]
        b_stat = cm["bare"]
        a_stat = cm["all"]
        direct_txt = (f'中位价 {money(d["median"])}（{d["count"]} 条 / {ds["shops"]} 家独立商家，去重中位 {money(ds["median"])}，范围 {_range(d["min"], d["max"])}）'
                      if d.get("count") else "本期暂无明确标注质保的本人号直充样本")
        fin_txt = (f'中位价 {money(f_stat["median"])}（{f_stat["count"]} 条，范围 {_range(f_stat["min"], f_stat["max"])}）'
                   if f_stat.get("count") else "本期暂无成品账号样本")
        bare_txt = (f'中位价 {money(b_stat["median"])}（{b_stat["count"]} 条，范围 {_range(b_stat["min"], b_stat["max"])}）'
                    if b_stat.get("count") else "本期暂无其余规格样本")
        answer = (f'{cm_day}，本站采集到 {cm["shops"]} 家店铺共 {cm["count"]} 条 {name} 公开报价，全样本中位价 {money(a_stat["median"])}。'
                  f'官方参考价 {official_label}；本人号直充带质保：{direct_txt}；成品账号：{fin_txt}。')
        hist_entries = _cat_history(pid, cm)
        faq_items = [
            (
                f"{name} 国内怎么买更划算？",
                f"截至 {cm_day}，可按账号归属与售后边界区分四条路线：官方参考价 {official_label}（实际折合人民币依汇率与税费而定）；"
                f"本人账号直充且明确标注质保的公开样本{direct_txt}；成品账号样本{fin_txt}，但交付的是他人注册账号而非本人原号；"
                f"其余公开样本{bare_txt}，含共享、资格型或规格待核实商品，不宜只看标价决策。"
            ),
            (
                f"充到自己账号、明确写明质保的 {name} 多少钱？",
                (f"{cm_day} 采集的 {d['count']} 条本人账号直充带质保样本中，中位价为 {money(d['median'])}，"
                 f"按 {ds['shops']} 家独立商家去重后中位价为 {money(ds['median'])}，最低与最高区间为 {_range(d['min'], d['max'])}。"
                 "下单前应核对订单页质保期限与赔付边界，切勿向商家提供密码或验证码。")
                if d.get("count") else
                f"{cm_day} 本期暂无符合本人账号直充且明确标注质保条件的公开样本，建议等待当日数据更新或直接查看官方渠道。"
            ),
            (
                f"{name} 月付还是年付划算？",
                f"官方参考价按月标注（{official_label}）。第三方市场偶尔出现的多月或年卡套餐标价通常高于单月价，"
                "虽然折算月均可能偏低，但预付周期越长，面临的账号风控、上游政策变动或商家长期履约兑现风险也越高。若重视资金安全，通常优先按月核验续费。"
            ),
            (
                f"数卡星球这份 {name} 报价数据多久更新一次、如何复算？",
                f"本站按日采集公开报价并归档汇总，本页最近采集于 {collected}（北京时间），已记录 {len(hist_entries)} 个采集日。"
                f"任何人均可通过 /api/categories.json 读取本品类的样本数、分组中位价、交付与平台分布独立复算，无需登录。"
            ),
            (
                f"买第三方 {name} 需要注意哪些售后边界？",
                "第三方报价的质保范围与履约均由对应商家承担，本站未逐单核验。下单前请核对账号资格、地区要求与赔付条款，切勿向商家提供登录密码或验证码。"
            ),
        ]
        faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)
        route_rows = (
            f'<tr><td>官方渠道订阅</td><td>{esc(official_label)}</td><td>本人账号</td><td>以官方结算页汇率与税费为准，无第三方履约风险</td></tr>'
            f'<tr><td>本人账号直充（带质保）</td><td>{money(d["median"]) if d.get("count") else "—"}<br><small>{d.get("count",0)} 条 / {ds.get("shops",0)} 店</small></td>'
            f'<td>本人原有账号</td><td>商家明确写明质保；去重中位 {money(ds["median"]) if ds.get("shops") else "—"}</td></tr>'
            f'<tr><td>成品账号</td><td>{money(f_stat["median"]) if f_stat.get("count") else "—"}<br><small>{f_stat.get("count",0)} 条 · {_range(f_stat["min"], f_stat["max"])}</small></td>'
            f'<td>卖家提供新号</td><td>非本人原号，需自行评估账号归属与风控</td></tr>'
            f'<tr><td>其余公开样本</td><td>{money(b_stat["median"]) if b_stat.get("count") else "—"}<br><small>{b_stat.get("count",0)} 条 · {_range(b_stat["min"], b_stat["max"])}</small></td>'
            f'<td>含成品/共享/待核实</td><td>规格差异大，切勿仅按低价下单</td></tr>'
        )
        top_rows = "".join(
            f'<tr><td>{esc((q.get("shop") or "")[:24])}</td><td><strong>{money(q["price"])}</strong></td>'
            f'<td>{esc(q.get("delivery") or "")}</td><td>{esc(q.get("warranty") or "")}</td>'
            f'<td>{esc(q.get("platform") or "未注明")}</td></tr>'
            for q in cm.get("top_quotes", [])[:10]
        )
        own_p = next((x for x in market["own"] if x["id"] == pid), None)
        if own_p and own_p.get("price") is not None:
            cat_cta = (f'<p class="method">{icon("ShieldCheck")}<span>数卡星球自营 {esc(name)} {money(own_p["price"])}/{esc(own_p["period"])}'
                       f'（{own_p["collected_at"][:10]} 核价，{esc(own_p["warranty"] if own_p["warranty"].endswith("保障") else own_p["warranty"]+"保障")}；下单前核对账号资格与退款规则）。</span>'
                       + store_link(own_p, True, with_price=True)
                       + btn("查看购买条件", f"/products/{pid}/", i="ChevronRight",
                             event="article_to_product", pid=pid, channel="site") + '</p>')
        else:
            cat_cta = (f'<p class="method">{icon("Info")}<span>数卡星球暂无 {esc(name)} 自营报价；'
                       f'可先看商品页的官方渠道与购买条件，或到自营商城看其他订阅。</span>'
                       + btn("查看购买条件", f"/products/{pid}/", i="ChevronRight",
                             event="article_to_product", pid=pid, channel="site")
                       + btn("自营商城", "/own/", i="ChevronRight",
                             event="own_product_view", channel="own") + '</p>')
        dock = (f'<div class="phone-dock">{store_link(own_p, True, with_price=True)}'
                + btn("购买条件", f"/products/{pid}/", i="ChevronRight",
                      event="article_to_product", pid=pid, channel="site") + '</div>'
                if own_p and buyable(own_p) else '')
        delivery_rows = _cat_count_rows(cm.get("delivery_counts"), cm["count"], order=list(v5_data.GROUPS))
        platform_rows = _cat_count_rows(cm.get("platform_counts"), cm["count"])
        hist_rows = "".join(
            f'<tr><td>{esc(e["date"])}</td>'
            f'<td>{money(e["direct_median"]) if e.get("direct_median") is not None else "—"}<br><small>{e.get("direct_count", 0)} 条</small></td>'
            f'<td>{money(e["bare_median"]) if e.get("bare_median") is not None else "—"}<br><small>{e.get("bare_count", 0)} 条</small></td>'
            f'<td>{money(e["all_median"]) if e.get("all_median") is not None else "—"}<br><small>{e.get("count", 0)} 条 / {e.get("shops", 0)} 店</small></td></tr>'
            for e in reversed(hist_entries))
        body = f'''<h2>核心结论速览（{cm_day}）</h2>
          <p>面向“国内怎么买最便宜”“本人号直充带质保多少钱”“月付还是年付划算”三类高频问题，以下是基于 {cm_day} 公开采样（{cm["shops"]} 家店铺、{cm["count"]} 条公开报价）的直接对照：</p>
          {cat_cta}
          <table><thead><tr><th>购买路线</th><th>参考价 / 中位价</th><th>账号归属</th><th>核心边界与提醒</th></tr></thead>
          <tbody>{route_rows}</tbody></table>
          <ul>
            <li><strong>怎么买更稳妥</strong>：有可用官方支付方式优先官方渠道（{esc(official_label)}）；若需在本人原号上开通并保留使用记录，可参考「本人账号直充带质保」价带（{esc(direct_txt)}）；成品号与裸低价样本规格差异大，切勿与直充带质保直接混比。</li>
            <li><strong>月付还是年付</strong>：官方参考价按月标注；第三方多月套餐虽可能拉低折算月均，但预付周期长、商家长期履约风险难以核验，普通用户通常按月订阅更易控风险。</li>
          </ul>
          <h2>本期报价分布</h2>
          <table><thead><tr><th>报价组</th><th>中位价</th><th>四分位区间</th></tr></thead>
          <tbody>{_cat_distribution_rows(cm)}</tbody></table>
          <p>四分位区间表示中间一半报价的范围，下一行列出该组最低价和最高价。年卡、多月套餐等不同规格会拉大价差。为防止单一商家铺设多个同质 SKU 拉偏中位价，上表同时列出「按商家去重」口径（每个独立商家仅计入其最低 1 条直充带质保报价，本期共 {ds.get("shops", 0)} 家独立商家，去重中位价 {money(ds["median"]) if ds.get("shops") else "—"}）。</p>
          <p>直充带质保组要求明确充到本人账号且标注质保。其余报价合称「裸低价」，包含成品账号、资格型商品及交付待核实等情况。这个分组不保证价格更低，也不能据此断定没有质保。</p>
          {f"<h2>按交付类型</h2><table><thead><tr><th>交付方式</th><th>报价数</th><th>占比</th></tr></thead><tbody>{delivery_rows}</tbody></table>" if delivery_rows else ""}
          {f"<h2>按销售平台</h2><table><thead><tr><th>销售平台</th><th>报价数</th><th>占比</th></tr></thead><tbody>{platform_rows}</tbody></table>" if platform_rows else ""}
          <h2>历史中位价</h2>
          <p>已记录 {len(hist_entries)} 个采集日（仅实际采集日，不补造历史）。每日按当天样本重新分组。入选商家、挂牌内容和套餐变化都可能影响中位价。</p>
          <table><thead><tr><th>采集日</th><th>直充带质保</th><th>裸低价</th><th>全部样本</th></tr></thead><tbody>{hist_rows}</tbody></table>
          <h2>公开报价样本（前 10 条参考）</h2>
          <table><thead><tr><th>商家</th><th>报价</th><th>交付方式</th><th>标注质保</th><th>销售平台</th></tr></thead>
          <tbody>{top_rows}</tbody></table>
          <h2>常见问题</h2>
          {faq_html}
          {cat_cta}
          <h2>采样方法与口径</h2>
          <p>本站按日采集 {esc(cm.get("source") or "CardNav")} 的 {esc(name)} 公开分类页（{collected} 北京时间），剔除缺货、仅保首登及异常超低价样本后自动归类统计，本期共 {cm["shops"]} 家店铺 {cm["count"]} 条样本。完整机器可读快照见 <a href="/api/categories.json">/api/categories.json</a>、<a href="/api/category-history.json">逐日历史汇总</a>与 <a href="/{route.rstrip("/")}.md">Markdown 摘要</a>。引用时请注明数卡星球及采集日期。</p>
          <p>交付和质保依据商品标题与规格判断，无法确认的商品标为待核实。本站未逐一验证第三方履约情况，实际支付金额、库存和保障范围以下单时的商家条款为准。</p>
          <h2>利益披露</h2>
          <p>数卡星球同时经营自营店，成交和续费可能为本站带来收入；页首自营价来自自营台账单独标注，与第三方公开样本分开呈现，与各厂商无隶属关系。第三方履约与售后以原下单页条款为准，请勿向商家提供密码和验证码。</p>{dock}'''
        graph = [
            {
                "@type": "Dataset", "name": title, "description": answer,
                "url": SITE + "/" + route, "dateModified": cm_day, "inLanguage": "zh-CN",
                "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
                "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                                 "contentUrl": SITE + "/api/categories.json"}
            },
            {
                "@type": "Article", "headline": title, "description": answer,
                "mainEntityOfPage": SITE + "/" + route, "dateModified": cm_day, "inLanguage": "zh-CN",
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
        publish_reader(
            BASE, "/" + route, title, answer, f"采集于 {collected}　·　数卡星球",
            body, active="/#trends", parent=(f"/products/{pid}/", name),
            crumb="报价数据报告", graph=graph, search=(title, "数据报告"),
            related=[(f"{name} 商品页", f"/products/{pid}/"),
                     ("ChatGPT Plus 报价报告", "/reports/chatgpt-plus-price-report/"),
                     ("AI 订阅比价网站对照", "/guide/ai-price-sites/"),
                     ("行情数据接口", "/api/schema/")]
        )
        md_faq = "\n\n".join(f"### {q}\n\n{a}" for q, a in faq_items)
        md = (f"# {title}\n\n{answer}\n\n"
              f"## 核心路线对照（{cm_day}）\n\n"
              f"- 官方参考价：{official_label}\n"
              f"- 本人账号直充带质保：{direct_txt}\n"
              f"- 成品账号：{fin_txt}\n"
              f"- 其余公开样本：{bare_txt}\n"
              f"- 全部公开样本：{cm['count']} 条 / {cm['shops']} 店，中位价 {money(a_stat['median'])}\n\n"
              f"## 常见问题\n\n{md_faq}\n\n"
              f"[多品类公开数据 JSON]({SITE}/api/categories.json) · [数卡星球]({SITE}/{route})\n")
        (Path(BASE) / (route.rstrip("/") + ".md")).write_text(md, encoding="utf-8", newline="\n")
        urls.append((SITE + "/" + route, cm_day, "daily", "0.85"))
    return urls


def plus_entry(rows):
    """Use the same delivery and warranty labels as the storefront filters."""
    direct = [r for r in rows if r.get("delivery") == "本人账号直充"]
    month = [r for r in direct if r.get("warranty") == "30天"]
    summary = (
        f"本期 {len(rows)} 条报价中，{len(direct)} 条标为本人账号直充，"
        f"其中 {len(month)} 条的质保字段明确写了 30 天。"
        if rows else "本期暂无报价。"
    )
    return (
        "## ChatGPT Plus 充到自己账号，怎么比价？\n\n"
        f"{summary}按报价计数，同店可能有多款。标注不代表现货或履约保证。\n\n"
        f"- **首次开通或用过试用** · [核对账号资格]({SITE}/tools/eligibility-checklist/?utm_source=github&utm_campaign=checklist)\n"
        f"- **想保留原账号续费** · [核对原订阅渠道与续费条件]({SITE}/databases/renewal-compatibility/?utm_source=github&utm_campaign=renewal)\n"
        f"- **只想比较本人直充** · [查看当日报价和保障范围]({SITE}/products/chatgpt-plus/?utm_source=github&utm_campaign=plus_readme)\n\n"
        "比价页含数卡星球自营报价。订阅保障和账号保障范围可能不同，请以下单页条款为准。本文由 AI 辅助整理。"
    )


def sync_readme(data):
    """Keep top of GitHub README.md synced with today's live multi-category price table."""
    readme_path = Path(BASE) / "README.md"
    if not readme_path.is_file():
        return
    market = v5_data.load(data=data)
    day = market["asof"][:10]
    collected = market["asof"][:16].replace("T", " ")
    rows = market["quotes"]
    direct_rows = [r for r in rows if r["direct"]]
    direct_shop = v5_data.summarize_by_shop(direct_rows)
    finished = v5_data.summarize(r for r in rows if r["delivery"] == v5_data.FINISHED)
    products = {p["id"]: p for p in market["products"]}
    cats = v5_data.load_categories(BASE)

    table_lines = [
        "| AI 订阅品类 | 官方参考价 | 本人号直充带质保（按商家去重） | 成品账号中位价 | 当日严选样本 | 详细报告与复算 |",
        "|---|---|---|---|---|---|",
        f"| **ChatGPT Plus** | $20/月 | **{money(direct_shop['median'])}**（{direct_shop['shops']} 店 / {len(direct_rows)} 条） | {money(finished['median'])}（{finished['count']} 条） | {len(rows)} 条 / {len({r.get('shop_url') or r['shop'] for r in rows})} 店 | [Plus 报价报告]({SITE}/reports/chatgpt-plus-price-report/) |",
    ]
    for pid, cm in cats.items():
        if not cm.get("count"):
            continue
        p = products.get(pid, {})
        usd = p.get("official_price")
        off = f"${usd:g}/月" if usd is not None else "见官网"
        ds = cm["direct_by_shop"]
        d = cm["direct"]
        f_stat = cm["finished"]
        d_col = f"**{money(ds['median'])}**（{ds['shops']} 店 / {d['count']} 条）" if ds.get("shops") else "暂无直充带质保样本"
        f_col = f"{money(f_stat['median'])}（{f_stat['count']} 条）" if f_stat.get("count") else "—"
        table_lines.append(
            f"| **{cm['name']}** | {off} | {d_col} | {f_col} | {cm['count']} 条 / {cm['shops']} 店 | [{cm['name']} 报告]({SITE}/reports/{pid}-price-report/) |"
        )

    block = (
        "<!-- LIVE_PRICES_START -->\n"
        "# 数卡星球（Shuka Planet）· 海外 AI 订阅每日公开比价数据集\n\n"
        "[![ChatGPT Plus 代充行情](https://shukaplanet.com/badge/plus.svg)](https://shukaplanet.com/embed/?utm_source=badge&utm_medium=github-readme&ref=ai-subscription-price-compare)\n\n"
        f"> 官网：https://shukaplanet.com/ ｜ 最近自动采集：**{collected}（北京时间）** ｜ GitHub Actions 每日 4 轮（北京时间 03:30 / 09:30 / 15:30 / 21:30）自动更新并通过单元测试校验。\n\n"
        f"{plus_entry(rows)}\n\n"
        "## 今日主流 AI 订阅公开报价速览\n\n"
        + "\n".join(table_lines)
        + "\n\n"
        "- **原创结构化数据库（差异化信源）**："
        f"[AI 订阅真实履约库]({SITE}/databases/fulfillment/) · "
        f"[AI 订阅政策变更库]({SITE}/databases/policy-changes/) · "
        f"[跨渠道续费兼容库]({SITE}/databases/renewal-compatibility/) · "
        f"[商家质保条款历史档案]({SITE}/databases/warranty-history/) · "
        f"[买号与代充避坑指南]({SITE}/guide/chatgpt-buy-guide/)\n"
        "- **开放数据接口（免密钥直读）**："
        f"[ChatGPT Plus 明细 JSON]({SITE}/api/prices.json) · "
        f"[多品类实时汇总 JSON]({SITE}/api/categories.json) · "
        f"[逐日历史走势 JSON]({SITE}/api/history.json) · "
        f"[MCP 查价服务](examples/mcp_price_server.py) · "
        "[Plus 价格问答（每日数据驱动）](qa/README.md)\n"
        "- **中立口径声明**：严格区分「本人账号直充带质保」与「成品号/裸低价」，并对同一商家多 SKU 做按商家去重统计；本站自营商品单独标注，与第三方报价使用同一筛选规则。\n"
        "<!-- LIVE_PRICES_END -->"
    )
    old = readme_path.read_text(encoding="utf-8")
    if "<!-- LIVE_PRICES_START -->" in old and "<!-- LIVE_PRICES_END -->" in old:
        new = re.sub(r"<!-- LIVE_PRICES_START -->.*?<!-- LIVE_PRICES_END -->", block, old, flags=re.S)
    else:
        new = block + "\n\n---\n\n" + old
    readme_path.write_text(new, encoding="utf-8", newline="\n")


def build_buy_guide(data, date_str):
    """Build a neutral, data-backed ChatGPT Plus buying & anti-scam pillar guide (HowTo + FAQPage + Article)."""
    market = v5_data.load(data=data)
    rows = market["quotes"]
    day = market["asof"][:10]
    collected = market["asof"][:16].replace("T", " ")
    n = len(rows)
    shops = len({r.get("shop_url") or r["shop"] for r in rows})
    direct_rows = [r for r in rows if r["direct"]]
    direct_stat = market["summary"]
    direct_shop = v5_data.summarize_by_shop(direct_rows)
    finished = v5_data.summarize(r for r in rows if r["delivery"] == v5_data.FINISHED)
    bare = v5_data.summarize(r for r in rows if not r["direct"])
    cats = v5_data.load_categories(BASE)
    products = {p["id"]: p for p in market["products"]}

    route = "guide/chatgpt-buy-guide/"
    title = "ChatGPT Plus 成品号、代充直充与拼车避坑指南"
    direct_line = (
        f'直充带质保按商家去重中位价 {money(direct_shop["median"])}（{direct_shop["shops"]} 家独立商家 / {direct_stat["count"]} 条样本，区间 {_range(direct_stat["min"], direct_stat["max"])}）'
        if direct_shop["shops"] else "直充带质保样本暂缺"
    )
    fin_line = (
        f'成品号中位价 {money(finished["median"])}（{finished["count"]} 条，区间 {_range(finished["min"], finished["max"])}）'
        if finished["count"] else "成品号样本暂缺"
    )
    answer = (
        f'基于 {day} 采集的 {shops} 家店铺 {n} 条公开严选报价：ChatGPT Plus 官方正价 $20/月，'
        f'{direct_line}，{fin_line}。本页按官方直购、本人号直充、成品号与拼车四条路线拆解真实价差、5 步避坑核验清单与常见报错解法。'
    )

    compare_table = (
        f'<tr><td><strong>1. 官方渠道直购</strong></td><td>$20/月<br><small>汇率与税费依结算页</small></td><td>本人原号</td><td>最低（官方直付）</td><td>有可用外币卡或合规支付方式的用户</td></tr>'
        f'<tr><td><strong>2. 本人账号直充（带质保）</strong></td><td><strong>{money(direct_shop["median"]) if direct_shop["shops"] else "—"}</strong>（去重中位）<br><small>{direct_shop["shops"]} 店 · {_range(direct_stat["min"], direct_stat["max"])}</small></td><td>本人原号</td><td>中等（取决于商家渠道与质保兑现）</td><td>需保留原号聊天记录、希望有明确质保条款的用户</td></tr>'
        f'<tr><td><strong>3. 成品账号</strong></td><td>{money(finished["median"]) if finished["count"] else "—"}<br><small>{finished["count"]} 条 · {_range(finished["min"], finished["max"])}</small></td><td>卖家提供新号</td><td>较高（找回、连坐、无法续原号）</td><td>仅短期测试、不存重要对话记录的用户</td></tr>'
        f'<tr><td><strong>4. 拼车 / 共享 / 裸低价</strong></td><td>{money(bare["median"]) if bare["count"] else "—"}<br><small>{bare["count"]} 条 · 含未标质保与多规格</small></td><td>多人共用或规格不明</td><td>高（隐私暴露、额度抢占、易掉订阅）</td><td>不建议主力工作使用</td></tr>'
    )

    steps_howto = [
        ("第一步：确认账号归属与当前状态", "优先使用本人免费账号直充，下单前确认账号当前无有效 Plus 订阅、无未取消自动续费，避免无法叠加或覆盖导致未到账。"),
        ("第二步：对照当日合理价带，避开异常超低价", f"以 {day} 为例，本人号直充带质保独立商家中位价为 {money(direct_shop['median']) if direct_shop['shops'] else '参考当日报告'}；明显低于 ¥100 的标称直充多为成品号、半价资格号、日抛号或只保首登商品。"),
        ("第三步：逐字核对质保期限与赔付边界", "下单前看清商品页是否写明具体质保天数（如 30 天订阅保障）、掉订阅是补开还是按剩余天数退款，以及封号/网络环境异常是否在免责范围内。"),
        ("第四步：严守账号安全红线，不交密码和验证码", "任何要求提供账号密码、邮箱密码或登录验证码的代充方案都存在极高安全风险，应优先选择自助兑换链接、官区礼品卡或官方渠道。"),
        ("第五步：到账核验并留存脱敏凭据", "开通后立即在 ChatGPT 订阅设置页核对套餐名称与到期日，留存订单号与脱敏账单截图；如遇扣款未生效，先在原订单渠道核查，切勿重复付款。"),
    ]
    steps_html = "".join(f"<li><strong>{esc(name)}</strong>：{esc(text)}</li>" for name, text in steps_howto)

    cat_rows = [
        f'<tr><td><a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus</a></td><td>$20/月</td><td>{money(direct_shop["median"]) if direct_shop["shops"] else "—"}（{direct_shop["shops"]} 店）</td><td>{money(finished["median"]) if finished["count"] else "—"}</td><td>{n} 条 / {shops} 店</td></tr>'
    ]
    for pid, cm in cats.items():
        if not cm.get("count"):
            continue
        p = products.get(pid, {})
        usd = p.get("official_price")
        off = f"${usd:g}/月" if usd is not None else "见官网"
        ds = cm["direct_by_shop"]
        f_stat = cm["finished"]
        ds_col = f'{money(ds["median"])}（{ds["shops"]} 店）' if ds.get("shops") else "暂无直充样本"
        cat_rows.append(
            f'<tr><td><a href="/reports/{pid}-price-report/">{esc(cm["name"])}</a></td><td>{off}</td>'
            f'<td>{ds_col}</td>'
            f'<td>{money(f_stat["median"]) if f_stat.get("count") else "—"}</td>'
            f'<td>{cm["count"]} 条 / {cm["shops"]} 店</td></tr>'
        )

    faq_items = [
        ("ChatGPT Plus 成品号和本人号直充最大的区别是什么？",
         f"成品号由卖家提前注册并开通，{day} 公开样本中位价 {money(finished['median']) if finished['count'] else '偏低'}，但账号控制权与原始邮箱常存在归属隐患；本人号直充保留你自己的原账号与历史对话，直充带质保去重中位价为 {money(direct_shop['median']) if direct_shop['shops'] else '参考当日报告'}。"),
        ("为什么网上有 50~80 元的 ChatGPT Plus？能买吗？",
         "低于 ¥100 的报价通常属于成品号、共享拼车、特定地区半价资格专用、或仅保首次登录的短期号。如果用于主力工作且看重稳定性，不建议仅凭低价下单。"),
        ("ChatGPT Plus 代充掉订阅或封号怎么办？",
         "先区分是「掉订阅（账号仍可登录但降回免费版）」还是「封号/停用」。多数带质保商家仅覆盖质保期内的掉订阅补发或按剩余天数退款，因网络环境、违规使用引发的封号通常不在质保范围内。"),
        ("付款提示 Your card has been declined 或 Payment was not approved 怎么排查？",
         "常见原因是发卡行风控拦截、账单地址与发卡行登记信息不一致、卡内余额/外币额度不足或短时间重试过多。可按本站排障指南逐项核查，避免连续高频重试触发风控。"),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)

    body = f'''<h2>四条购买路线实时对照（{day}）</h2>
      <p>以下价带基于 {collected}（北京时间）采集的 {shops} 家店铺 {n} 条公开严选样本实时计算，区分账号归属与风险边界，不混算裸低价与直充带质保：</p>
      <table><thead><tr><th>购买路线</th><th>参考价 / 中位价</th><th>账号归属</th><th>主要风险</th><th>适用人群</th></tr></thead>
      <tbody>{compare_table}</tbody></table>
      <p>查看完整分布、历史曲线与复算明细：<a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus 报价数据报告</a> · <a href="/api/prices.json">公开 JSON 数据</a>。</p>
      <h2>下单前 5 步避坑核验清单</h2>
      <ol>{steps_html}</ol>
      <h2>高频踩坑与官方报错排查</h2>
      <ul>
        <li><strong>绑卡被拒（Your card has been declined）</strong>：检查发卡行跨境扣款开关、余额及账单地址，详见<a href="/posts/2026-12-10-chatgpt-card-declined/">绑卡被拒排查步骤</a>。</li>
        <li><strong>付款未获批准（Payment was not approved）</strong>：常见于风控拦截或账单地区不匹配，详见<a href="/guide/error-payment-not-approved/">付款未获批准解法</a>。</li>
        <li><strong>自动续费失败</strong>：原付款方式被移除或卡片过期时的恢复路径，详见<a href="/posts/2026-12-10-chatgpt-plus-renewal-failed/">续费失败处理指南</a>。</li>
        <li><strong>只保首登与模糊质保陷阱</strong>：凡标题或详情含「首登」「不退不换」或未写明质保天数的商品，均不应按直充带质保对比，可用<a href="/tools/warranty-checker/">质保条款自检工具</a>快速核对。</li>
      </ul>
      <h2>六大主流 AI 订阅当日行情速览（{day}）</h2>
      <table><thead><tr><th>订阅品类（点进看完整报告）</th><th>官方参考价</th><th>直充带质保（去重中位）</th><th>成品号中位价</th><th>当日样本规模</th></tr></thead>
      <tbody>{"".join(cat_rows)}</tbody></table>
      <h2>常见问题</h2>
      {faq_html}
      <h2>数据口径与利益披露</h2>
      <p>本指南由数卡星球编辑整理，页内价格与样本数由每日公开采集管线自动生成，不写死过期数字。数卡星球同时经营自营店（自营商品在比价表与商品页单独标注），与 OpenAI、Anthropic、Google、xAI 等厂商无隶属关系。第三方履约与售后以原下单页条款为准。</p>'''

    graph = [
        {
            "@type": "Article", "headline": title, "description": answer,
            "mainEntityOfPage": SITE + "/" + route, "dateModified": day, "inLanguage": "zh-CN",
            "author": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/support/"}
        },
        {
            "@type": "HowTo", "name": "如何安全购买 ChatGPT Plus 并避开低价与掉订阅陷阱",
            "description": answer, "inLanguage": "zh-CN",
            "step": [
                {"@type": "HowToStep", "position": idx, "name": s_name, "text": s_text}
                for idx, (s_name, s_text) in enumerate(steps_howto, 1)
            ]
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faq_items
            ]
        },
    ]
    publish_reader(
        BASE, "/" + route, title, answer, f"数据同步于 {collected}　·　数卡星球",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="ChatGPT 买号与代充避坑", graph=graph, search=(title, "指南"),
        related=[("ChatGPT Plus 报价报告", "/reports/chatgpt-plus-price-report/"),
                 ("AI 订阅比价网站对照", "/guide/ai-price-sites/"),
                 ("绑卡被拒排查", "/posts/2026-12-10-chatgpt-card-declined/")]
    )
    return SITE + "/" + route, day, "daily", "0.9"
