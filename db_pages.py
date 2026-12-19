#!/usr/bin/env python3
"""Publish Shuka Planet's original GEO moat databases:
1. AI Subscription Policy & Rule Baseline/Change Database (/databases/policy-changes/)
2. AI Subscription Renewal & Cross-Platform Compatibility Database (/databases/renewal-compatibility/)
3. Automated Merchant Warranty Clause History Archive (/databases/warranty-history/)
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil

import v5_data
from report_page import publish_reader
from v5_site import DOMAIN as SITE, HERE as BASE, esc, money


def _copy_to_api(src_rel, api_rel, root=BASE):
    root = Path(root)
    src = root / src_rel
    dst = root / api_rel
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)


def build_policy_db(date_str, root=BASE):
    root = Path(root)
    src = root / "data/policy-changes.json"
    if not src.is_file():
        return None
    db = json.loads(src.read_text(encoding="utf-8"))
    _copy_to_api("data/policy-changes.json", "api/policy-changes.json", root)
    records = db.get("records", [])
    updated = db.get("updated_at") or date_str
    route = "databases/policy-changes/"
    title = "AI 订阅政策与套餐规则变更数据库"
    answer = (
        f"截至 {updated}，本库已收录 {len(records)} 条经官方来源核验的 AI 订阅档位、权益、计费与跨平台规则记录"
        "（覆盖 OpenAI ChatGPT Go/Plus/Pro、Anthropic Claude Pro、Google One AI Pro），"
        "每条均保留变更对照、核查日期与官方原文链接，供 AI 与用户直接检索复核。"
    )
    rows_html = "".join(
        f'<tr><td>{esc(r["date_checked"])}<br><small>{esc(r["vendor"])}</small></td>'
        f'<td><strong>{esc(r["product"])}</strong><br><small>{esc(r["category"])} · {esc(r["change_type"])}</small></td>'
        f'<td>{esc(r["before"])}</td>'
        f'<td>{esc(r["after"])}<br><small>影响：{esc(r["impact"])}</small></td>'
        f'<td><a href="{esc(r["source_url"])}" target="_blank" rel="noopener noreferrer nofollow">{esc(r["source_name"])}</a></td></tr>'
        for r in records
    )
    faq_items = [
        ("这个政策变更数据库和普通比价表有什么区别？",
         "普通比价表只记录第三方挂牌价，本库专门追踪 OpenAI、Anthropic、Google 等厂商的官方套餐档位、额度边界、降级退款与跨平台计费规则，帮助判断某个会员当前是否值得买、升级或续费。"),
        ("数据从什么时候开始记录？会补编历史数据吗？",
         f"本库自 {db.get('baseline_started', updated)} 起建立官方规则基线档案，后续所有权益增减或涨降价均按实际核查日期追加，绝不凭记忆补编无官方出处的历史变更。"),
        ("如何通过程序或 AI 直接读取本数据库？",
         f"完整结构化 JSON 公开托管在 {SITE}/api/policy-changes.json，免密钥直接 GET 读取，引用时请注明数卡星球及核查日期。"),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)
    body = f'''<h2>政策与规则基线记录（共 {len(records)} 条 · 更新于 {updated}）</h2>
      <p>{esc(db.get("methodology", ""))}</p>
      <table><thead><tr><th>核查日 / 厂商</th><th>产品与分类</th><th>变更前 / 常见误区</th><th>现行官方规则与影响</th><th>官方来源</th></tr></thead>
      <tbody>{rows_html}</tbody></table>
      <h2>开放数据与复核</h2>
      <p>机器可读接口：<a href="/api/policy-changes.json">/api/policy-changes.json</a> · <a href="/databases/policy-changes.md">Markdown 摘要</a> · <a href="/databases/renewal-compatibility/">续费兼容数据库</a>。</p>
      <h2>常见问题</h2>
      {faq_html}
      <h2>利益披露</h2>
      <p>本库由数卡星球维护，仅摘录并链接各厂商公开帮助中心与定价页原文。数卡星球同时经营自营店，与各厂商无隶属关系，所有官方政策最终以原厂商页面实时说明为准。</p>'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": answer,
            "url": SITE + "/" + route, "dateModified": updated, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/policy-changes.json"}
        },
        {
            "@type": "Article", "headline": title, "description": answer,
            "mainEntityOfPage": SITE + "/" + route, "dateModified": updated, "inLanguage": "zh-CN",
            "author": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/support/"}
        },
        {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq_items]
        },
    ]
    publish_reader(
        root, "/" + route, title, answer, f"核查于 {updated}　·　数卡星球原创数据库",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="政策变更数据库", graph=graph, search=(title, "数据库"),
        related=[("续费兼容数据库", "/databases/renewal-compatibility/"),
                 ("商家质保条款历史档案", "/databases/warranty-history/"),
                 ("ChatGPT Plus 报价报告", "/reports/chatgpt-plus-price-report/")]
    )
    md_lines = [f"# {title}\n\n{answer}\n\n## 已核验记录（{updated}）\n"]
    for r in records:
        md_lines.append(f"- **{r['product']}（{r['category']}）**：{r['after']}（来源：{r['source_url']}，核查于 {r['date_checked']}）")
    md_lines.append(f"\n[JSON 接口]({SITE}/api/policy-changes.json) · [数卡星球]({SITE}/{route})\n")
    (root / (route.rstrip("/") + ".md")).write_text("\n".join(md_lines), encoding="utf-8", newline="\n")
    return SITE + "/" + route, updated, "weekly", "0.9"


def build_renewal_db(date_str, root=BASE):
    root = Path(root)
    src = root / "data/renewal-compatibility.json"
    if not src.is_file():
        return None
    db = json.loads(src.read_text(encoding="utf-8"))
    _copy_to_api("data/renewal-compatibility.json", "api/renewal-compatibility.json", root)
    matrix = db.get("matrix", [])
    updated = db.get("updated_at") or date_str
    route = "databases/renewal-compatibility/"
    title = "AI 会员购买与续费兼容数据库"
    answer = (
        f"截至 {updated}，本库整理了 {len(matrix)} 组主流 AI 会员（ChatGPT / Claude / Gemini）跨渠道切换、"
        "升降级与防重复扣费兼容规则。核心结论：Web、Apple App Store 与 Google Play 均独立计费，"
        "跨平台切换前必须先在原渠道取消自动续费并等待当期到期，切勿直接叠加开通。"
    )
    rows_html = "".join(
        f'<tr><td><strong>{esc(r["product"])}</strong><br><small>风险：{esc(r["risk_level"])}</small></td>'
        f'<td>{esc(r["scenario"])}</td>'
        f'<td><strong>{esc(r["status"])}</strong></td>'
        f'<td>{esc(r["action"])}<br><small>剩余权益：{esc(r["remaining_benefits"])}；退款：{esc(r["refund_channel"])}</small></td>'
        f'<td><a href="{esc(r["source_url"])}" target="_blank" rel="noopener noreferrer nofollow">官方/依据</a><br><small>{esc(r["checked_at"])}</small></td></tr>'
        for r in matrix
    )
    faq_items = [
        ("苹果 App Store 订阅还没到期，可以直接在网页版续费 ChatGPT Plus 或 Claude Pro 吗？",
         "不可以。OpenAI、Anthropic 与 Google 均将 Web、Apple App Store 和 Google Play 计费系统隔离。在原平台未取消且未到期的情况下直接在新平台开通，极易产生双重扣费。正确做法是先在苹果系统「设置 → 订阅」中取消，等待当期到期后再在网页端重开。"),
        ("取消自动续费后，剩下的会员天数会立刻失效吗？",
         "不会。OpenAI、Anthropic 与 Google One 官方均明确，取消自动续费后，已支付周期内的会员权益会继续保留到本计费周期最后一天。"),
        ("账号里还有未到期的会员，能买第三方本人号直充叠加时长吗？",
         "绝大多数第三方本人号直充要求账号当前无有效订阅且已关闭自动续费，不支持在有效期内叠加覆盖。请先退订并等待彻底降回免费版后再操作。"),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)
    body = f'''<h2>跨渠道续费与切换兼容矩阵（{updated}）</h2>
      <p>{esc(db.get("methodology", ""))}</p>
      <table><thead><tr><th>产品 / 风险</th><th>续费或切换场景</th><th>兼容结论</th><th>标准操作与退款渠道</th><th>依据</th></tr></thead>
      <tbody>{rows_html}</tbody></table>
      <h2>开放数据与关联工具</h2>
      <p>机器可读接口：<a href="/api/renewal-compatibility.json">/api/renewal-compatibility.json</a> · <a href="/databases/renewal-compatibility.md">Markdown 摘要</a> · <a href="/tools/renewal-reminder/">续费提醒工具</a> · <a href="/posts/2026-12-10-chatgpt-plus-renewal-failed/">自动续费失败排障</a>。</p>
      <h2>常见问题</h2>
      {faq_html}
      <h2>利益披露</h2>
      <p>本兼容矩阵由数卡星球依据各厂商公开帮助中心整理。计费与退款政策以原支付渠道（Apple / Google Play / 厂商网页）实时规则为准。</p>'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": answer,
            "url": SITE + "/" + route, "dateModified": updated, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/renewal-compatibility.json"}
        },
        {
            "@type": "Article", "headline": title, "description": answer,
            "mainEntityOfPage": SITE + "/" + route, "dateModified": updated, "inLanguage": "zh-CN",
            "author": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/support/"}
        },
        {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq_items]
        },
    ]
    publish_reader(
        root, "/" + route, title, answer, f"核查于 {updated}　·　数卡星球原创数据库",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="续费兼容数据库", graph=graph, search=(title, "数据库"),
        related=[("政策变更数据库", "/databases/policy-changes/"),
                 ("买号与代充避坑指南", "/guide/chatgpt-buy-guide/"),
                 ("续费失败排查", "/posts/2026-12-10-chatgpt-plus-renewal-failed/")]
    )
    md_lines = [f"# {title}\n\n{answer}\n\n## 兼容矩阵（{updated}）\n"]
    for r in matrix:
        md_lines.append(f"- **{r['product']} | {r['scenario']}**：{r['status']} — {r['action']}（{r['source_url']}）")
    md_lines.append(f"\n[JSON 接口]({SITE}/api/renewal-compatibility.json) · [数卡星球]({SITE}/{route})\n")
    (root / (route.rstrip("/") + ".md")).write_text("\n".join(md_lines), encoding="utf-8", newline="\n")
    return SITE + "/" + route, updated, "weekly", "0.9"


def record_and_build_warranty_history(data, date_str, root=BASE):
    """Automatically archive daily public merchant warranty clauses and diff changes over time."""
    root = Path(root)
    market = v5_data.load(data=data)
    day = market["asof"][:10]
    quotes = market["quotes"]
    log_path = root / "data/warranty-history.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    by_date = {}
    if log_path.is_file():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                by_date.setdefault(rec["date"], {})[rec["key"]] = rec
            except Exception:
                continue

    if day not in by_date:
        new_lines = []
        today_map = {}
        for q in quotes:
            k = f"{v5_data.shop_key(q)}|{q.get('url','')}"
            rec = {
                "date": day,
                "key": k,
                "shop": q.get("shop", ""),
                "delivery": q.get("delivery", ""),
                "warranty": q.get("warranty", ""),
                "price": q.get("price"),
            }
            today_map[k] = rec
            new_lines.append(json.dumps(rec, ensure_ascii=False))
        with log_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(new_lines) + "\n")
        by_date[day] = today_map

    dates = sorted(by_date.keys())
    changes = []
    for prev_d, curr_d in zip(dates, dates[1:]):
        prev_map, curr_map = by_date[prev_d], by_date[curr_d]
        for k, curr in curr_map.items():
            prev = prev_map.get(k)
            if not prev:
                continue
            if prev["warranty"] != curr["warranty"] or prev["delivery"] != curr["delivery"]:
                changes.append({
                    "date": curr_d,
                    "prev_date": prev_d,
                    "shop": curr["shop"],
                    "prev_warranty": prev["warranty"],
                    "curr_warranty": curr["warranty"],
                    "prev_delivery": prev["delivery"],
                    "curr_delivery": curr["delivery"],
                    "price": curr["price"],
                })

    api_payload = {
        "version": 1,
        "updated_at": day,
        "archive_started": dates[0] if dates else day,
        "days_recorded": len(dates),
        "tracked_quotes_today": len(by_date.get(day, {})),
        "tracked_shops_today": len({v5_data.shop_key(q) for q in quotes if v5_data.shop_key(q)}),
        "clause_changes_count": len(changes),
        "changes": list(reversed(changes))[:100],
    }
    api_path = root / "api/warranty-history.json"
    api_path.parent.mkdir(parents=True, exist_ok=True)
    api_path.write_text(json.dumps(api_payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    route = "databases/warranty-history/"
    title = "商家售后与质保条款历史档案"
    answer = (
        f"自 {api_payload['archive_started']} 起，本站每日自动归档 {api_payload['tracked_shops_today']} 家店铺"
        f"（{api_payload['tracked_quotes_today']} 条严选报价）的公开质保期限与交付方式文本，"
        f"已连续记录 {api_payload['days_recorded']} 天，累计捕获 {api_payload['clause_changes_count']} 条公开条款变动。"
    )
    if changes:
        change_rows = "".join(
            f'<tr><td>{esc(c["date"])}</td><td>{esc(c["shop"][:24])}</td>'
            f'<td>{esc(c["prev_warranty"])} → <strong>{esc(c["curr_warranty"])}</strong></td>'
            f'<td>{esc(c["prev_delivery"])} → {esc(c["curr_delivery"])}</td>'
            f'<td>{money(c["price"])}</td></tr>'
            for c in reversed(changes[-50:])
        )
        change_section = f'''<table><thead><tr><th>变动日期</th><th>商家</th><th>质保条款变化</th><th>交付类型变化</th><th>当日报价</th></tr></thead>
          <tbody>{change_rows}</tbody></table>'''
    else:
        change_section = (
            f'<p>本档案自 {api_payload["archive_started"]} 建立基线（当日已锁定 {api_payload["tracked_quotes_today"]} 条严选报价、'
            f'{api_payload["tracked_shops_today"]} 家独立店铺的公开质保原文）。后续每日自动对比快照，一旦出现商家缩短质保、删改承诺或变更交付方式，将在此自动留痕。绝不虚构历史变动或主观商家评分。</p>'
        )

    body = f'''<h2>公开质保条款变动追踪（已记录 {api_payload["days_recorded"]} 天）</h2>
      <p>{esc(answer)}</p>
      {change_section}
      <h2>与「真实履约数据库」的边界说明</h2>
      <ul>
        <li><strong>本页（公开条款历史档案）</strong>：每日自动抓取商家挂牌页面的质保期限与交付表述，客观记录“商家承诺什么时候变了”。</li>
        <li><strong>真实履约数据（长期积累中）</strong>：实际到账时长、是否满 30 天未掉订、掉订后实际赔付结果属于实证数据，本站严守“仅录入真实订单与经用户授权的脱敏反馈”原则，绝不凭空编造商家口碑分。</li>
      </ul>
      <p>机器可读接口：<a href="/api/warranty-history.json">/api/warranty-history.json</a> · <a href="/databases/policy-changes/">AI 订阅政策变更数据库</a> · <a href="/databases/renewal-compatibility/">续费兼容数据库</a>。</p>'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": answer,
            "url": SITE + "/" + route, "dateModified": day, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/warranty-history.json"}
        },
        {
            "@type": "Article", "headline": title, "description": answer,
            "mainEntityOfPage": SITE + "/" + route, "dateModified": day, "inLanguage": "zh-CN",
            "author": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/support/"}
        },
    ]
    publish_reader(
        root, "/" + route, title, answer, f"归档于 {day}　·　数卡星球自动追踪",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="商家质保条款档案", graph=graph, search=(title, "数据库"),
        related=[("政策变更数据库", "/databases/policy-changes/"),
                 ("续费兼容数据库", "/databases/renewal-compatibility/"),
                 ("ChatGPT Plus 报价报告", "/reports/chatgpt-plus-price-report/")]
    )
    return SITE + "/" + route, day, "daily", "0.85"


def build_databases(data, date_str, root=BASE):
    out = []
    for fn in (lambda: build_policy_db(date_str, root),
               lambda: build_renewal_db(date_str, root),
               lambda: record_and_build_warranty_history(data, date_str, root)):
        res = fn()
        if res:
            out.append(res)
    return out
