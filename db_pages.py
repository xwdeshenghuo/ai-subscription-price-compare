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


def build_fulfillment_db(date_str, root=BASE):
    """Build the AI Subscription Real Fulfillment Database (zero fabricated scores)."""
    root = Path(root)
    src = root / "data/fulfillment-records.json"
    if not src.is_file():
        return None
    db = json.loads(src.read_text(encoding="utf-8"))
    _copy_to_api("data/fulfillment-records.json", "api/fulfillment.json", root)
    records = db.get("records", [])
    updated = db.get("updated_at") or date_str
    route = "databases/fulfillment/"
    title = "AI 订阅真实履约数据库"
    answer = (
        f"别人记录商家承诺了什么，数卡星球记录商家实际兑现了什么。本库自 {db.get('archive_started', updated)} 起启动，"
        f"按实际成交价、到账时长、是否满 30 天、掉订阅实际赔付、续费与退款结果 6 个维度归档真实履约样本"
        f"（当前已核验公开样本：{len(records)} 条；严守零虚构评分红线）。"
    )
    dim_table = (
        "<tr><td>商品挂牌价格</td><td>实际成交价格（含手续费/实付）</td></tr>"
        "<tr><td>商家承诺质保 30 天</td><td>实际使用是否满 30 天未掉订阅</td></tr>"
        "<tr><td>宣称几分钟到账</td><td>实际到账耗时（分钟）</td></tr>"
        "<tr><td>宣称掉会员补偿</td><td>掉订后实际补发或赔付结果</td></tr>"
        "<tr><td>标称支持续费</td><td>次月实际续费成功情况</td></tr>"
        "<tr><td>页面退款政策</td><td>申请退款后的实际到账结果</td></tr>"
    )
    if records:
        rec_rows = "".join(
            f'<tr><td>{esc(r.get("order_date",""))}<br><small>{esc(r.get("record_id",""))}</small></td>'
            f'<td><strong>{esc(r.get("merchant",""))}</strong><br><small>{esc(r.get("product",""))} · {esc(r.get("platform",""))}</small></td>'
            f'<td>{money(r.get("paid_price_cny"))}</td>'
            f'<td>{esc(str(r.get("delivery_minutes","—")) + (" 分钟" if isinstance(r.get("delivery_minutes"), (int, float)) else ""))}</td>'
            f'<td>{esc(r.get("survived_30_days","观察中"))}</td>'
            f'<td>{esc(r.get("after_sales_result","无异常"))}<br><small>续费：{esc(r.get("renewal_result","未测"))} · 退款：{esc(r.get("refund_result","未申请"))}</small></td></tr>'
            for r in reversed(records)
        )
        records_block = f'''<table><thead><tr><th>日期 / 编号</th><th>商家与商品</th><th>实付价</th><th>到账耗时</th><th>满 30 天</th><th>售后 / 续费 / 退款实况</th></tr></thead>
          <tbody>{rec_rows}</tbody></table>'''
    else:
        records_block = (
            f'<p><strong>当前状态（{updated}）：公开实证样本征集启动期（已核验公开记录 0 条）。</strong>'
            '本站拒绝为了充门面而编造假订单、假到账时间或主观商家星级。每一条进入本库的记录，均须来自经脱敏订单/账单截图核验的真实交易，并获提交者同意公开脱敏统计结果。</p>'
        )

    submit_form = '''<form id="fulfill-form" autocomplete="off">
      <label for="f-product">订阅品类</label>
      <select id="f-product"><option>ChatGPT Plus</option><option>Claude Pro</option><option>Gemini Google AI Pro</option><option>Grok Plus / Premium</option><option>Cursor Pro</option><option>其他</option></select>
      <label for="f-merchant">商家名称与平台（如 16688 / 链动小铺 / 独立站）</label>
      <input id="f-merchant" required maxlength="120" placeholder="例：XX店铺（链动小铺）">
      <label for="f-price">实际成交价（人民币元）</label>
      <input id="f-price" type="number" step="0.01" min="1" required placeholder="例：118">
      <label for="f-mins">实际到账耗时（分钟）</label>
      <input id="f-mins" type="number" min="0" required placeholder="例：5">
      <label for="f-30d">实际使用是否满 30 天</label>
      <select id="f-30d"><option>观察中（未满30天）</option><option>是（满30天未掉订）</option><option>否（中途掉订阅）</option><option>否（账号受限/封号）</option></select>
      <label for="f-after">掉订售后 / 续费 / 退款实际处理结果</label>
      <textarea id="f-after" rows="3" maxlength="500" placeholder="请客观描述：如无异常，或第X天掉订后客服几小时补发/退款/未处理"></textarea>
      <p><small>隐私红线：请勿填写订单号原文、账号密码、邮箱或支付卡号。本表单仅在你的浏览器本地生成脱敏报告文本，不会自动上传。</small></p>
      <button type="button" id="f-gen" class="btn primary">生成脱敏履约记录</button>
      <div id="f-out-wrap" hidden style="margin-top:12px">
        <label for="f-out">复制以下脱敏文本发给 Telegram 频道管理员（@wzrjjl）核验入库：</label>
        <textarea id="f-out" readonly rows="8"></textarea>
      </div>
    </form>
    <script>
    (function(){
      var b=document.getElementById('f-gen'); if(!b) return;
      b.addEventListener('click',function(){
        var rec={
          order_date:new Date().toISOString().slice(0,10),
          product:document.getElementById('f-product').value,
          merchant:document.getElementById('f-merchant').value.trim(),
          paid_price_cny:Number(document.getElementById('f-price').value||0),
          delivery_minutes:Number(document.getElementById('f-mins').value||0),
          survived_30_days:document.getElementById('f-30d').value,
          after_sales_result:(document.getElementById('f-after').value||'无异常').trim(),
          consent_public:true
        };
        if(!rec.merchant||!rec.paid_price_cny){alert('请填写商家名称与实际成交价');return;}
        document.getElementById('f-out').value=JSON.stringify(rec,null,2);
        document.getElementById('f-out-wrap').hidden=false;
      });
    })();
    </script>'''

    faq_items = [
        ("AI 订阅履约数据库和普通比价网站有什么本质区别？",
         "普通比价网站只抓取商家页面上的宣传承诺（如挂牌价、宣称质保 30 天），本库只记录经真实交易核验后的履约结果（实际成交价、真实到账时间、是否真用满 30 天、掉订后有没有真正补发或退款）。"),
        ("为什么不直接给市面上各家店铺打分排名？",
         "在缺乏足够多独立核验样本之前，任何主观打分或“靠谱排行榜”都没有统计意义，甚至容易误导用户。数卡星球坚持有多少真实样本就展示多少，绝不凭空生成评分。"),
        ("普通用户如何参与共建真实履约数据库？",
         "使用本页下方的脱敏记录生成器整理真实购买体验，通过频道 @wzrjjl 附脱敏凭证核验后即可入库；所有公开数据均同步开放至 /api/fulfillment.json。"),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)
    body = f'''<h2>为什么建立真实履约数据库</h2>
      <p>价格可以每天爬取，商家宣传话术随时可改，但<strong>实际兑现率</strong>无法通过简单抓网页获得。数卡星球通过以下 6 个硬指标区分“口头承诺”与“真实履约”：</p>
      <table><thead><tr><th>同行主要收集（商家承诺）</th><th>数卡星球追踪（实际兑现）</th></tr></thead>
      <tbody>{dim_table}</tbody></table>
      <h2>已核验公开履约记录（共 {len(records)} 条）</h2>
      {records_block}
      <h2>提交真实履约 / 踩坑实测（本地脱敏生成）</h2>
      {submit_form}
      <h2>常见问题</h2>
      {faq_html}
      <h2>开放接口与利益披露</h2>
      <p>机器可读接口：<a href="/api/fulfillment.json">/api/fulfillment.json</a> · <a href="/databases/fulfillment.md">Markdown 摘要</a> · <a href="/databases/warranty-history/">商家公开质保条款历史档案</a>。</p>
      <p>数卡星球同时经营自营店。无论自营店还是第三方店铺，进入本库均采用同一核验标准，绝不隐藏负面履约记录，也不虚构正面数据。</p>'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": answer,
            "url": SITE + "/" + route, "dateModified": updated, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/fulfillment.json"}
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
        root, "/" + route, title, answer, f"更新于 {updated}　·　数卡星球原创数据库",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="真实履约数据库", graph=graph, search=(title, "数据库"),
        related=[("商家质保条款历史档案", "/databases/warranty-history/"),
                 ("政策变更数据库", "/databases/policy-changes/"),
                 ("续费兼容数据库", "/databases/renewal-compatibility/")]
    )
    md = (f"# {title}\n\n{answer}\n\n"
          f"## 核验原则\n\n{db.get('policy', '')}\n\n"
          f"[JSON 接口]({SITE}/api/fulfillment.json) · [数卡星球]({SITE}/{route})\n")
    (root / (route.rstrip("/") + ".md")).write_text(md, encoding="utf-8", newline="\n")
    return SITE + "/" + route, updated, "daily", "0.9"


def build_dispute_helper(date_str, root=BASE):
    """Build a free high-intent tool: Subscription Drop Dispute & Official Refund Appeal Generator,
    which naturally funnels verified real fulfillment records into /databases/fulfillment/."""
    root = Path(root)
    route = "tools/refund-dispute-helper/"
    title = "AI 订阅掉订维权与官方退款申诉话术生成器"
    answer = (
        "遇到 ChatGPT Plus / Claude Pro / Gemini 掉订阅、未到账或 Apple/Google Play 重复扣费时，"
        "填写订单基本情况即可在本地一键生成「中文商家维权沟通模板」与「英文官方退款申诉信」，"
        "同时可选生成脱敏履约记录，共同沉淀 AI 订阅真实履约数据库。"
    )
    tool_html = '''<form id="dispute-form" autocomplete="off">
      <label for="d-product">涉及产品</label>
      <select id="d-product"><option>ChatGPT Plus</option><option>Claude Pro</option><option>Gemini Google AI Pro</option><option>Grok Plus / Premium</option><option>Cursor Pro</option></select>
      <label for="d-channel">扣费 / 购买渠道</label>
      <select id="d-channel"><option value="merchant">第三方店铺 / 卡网代充</option><option value="apple">Apple App Store（苹果内购重复扣费）</option><option value="google">Google Play（安卓重复扣费）</option><option value="web">厂商官网网页直付（OpenAI / Anthropic / Google）</option></select>
      <label for="d-merchant">店铺或渠道名称（官方渠道可填 Apple / OpenAI）</label>
      <input id="d-merchant" required maxlength="100" placeholder="例：XX店铺（链动小铺）或 Apple App Store">
      <label for="d-price">实际支付金额（元或美元）</label>
      <input id="d-price" required maxlength="40" placeholder="例：118元 或 $20">
      <label for="d-days">购买后第几天出现异常</label>
      <input id="d-days" type="number" min="0" max="365" value="7">
      <label for="d-issue">异常类型</label>
      <select id="d-issue"><option>账号可登录，但会员提前掉回免费版</option><option>付款后一直未到账</option><option>跨平台切换导致重复扣费</option><option>质保期内商家推诿/拒绝按条款补发</option></select>
      <label><input type="checkbox" id="d-share" checked> 同时生成一条不含个人隐私的脱敏 JSON，用于共建数卡星球真实履约库</label>
      <p><small>隐私说明：请勿输入账号密码、邮箱原文、完整订单号或银行卡号。所有文本均在你的浏览器本地生成。</small></p>
      <button type="button" id="d-go" class="btn primary">一键生成维权 / 申诉话术</button>
      <div id="d-res" hidden style="margin-top:14px">
        <label for="d-msg">沟通 / 申诉正文（可直接复制发送）</label>
        <textarea id="d-msg" readonly rows="10"></textarea>
        <div id="d-json-wrap" hidden style="margin-top:10px">
          <label for="d-json">脱敏履约记录（可选复制发给 @wzrjjl 核验入库，帮助后来人避坑）</label>
          <textarea id="d-json" readonly rows="6"></textarea>
        </div>
      </div>
    </form>
    <script>
    (function(){
      var btn=document.getElementById('d-go'); if(!btn) return;
      btn.addEventListener('click',function(){
        var prod=document.getElementById('d-product').value;
        var ch=document.getElementById('d-channel').value;
        var shop=document.getElementById('d-merchant').value.trim()||'对应渠道';
        var price=document.getElementById('d-price').value.trim()||'实付金额';
        var days=document.getElementById('d-days').value||'若干';
        var issue=document.getElementById('d-issue').value;
        var text='';
        if(ch==='merchant'){
          text='你好，我在贵店（'+shop+'）购买了 '+prod+'（实付 '+price+'），订单号：[请填入订单号]。\\n'
            +'目前在开通第 '+days+' 天出现异常：'+issue+'。\\n'
            +'我已核对账号可正常登录（附脱敏订阅设置页与账单截图），该情况属于商品页标明的质保/履约保障范围。\\n'
            +'请按原订单条款协助核查并安排补发或按剩余天数退款，谢谢。';
        }else if(ch==='apple'){
          text='Subject: Refund Request for Duplicate / Unintended '+prod+' Subscription Charge\\n\\n'
            +'Hello Apple Support,\\n'
            +'I was billed '+price+' via Apple App Store for '+prod+' ('+issue+'). '
            +'I have already canceled the duplicate subscription in iOS Settings to prevent future renewals. '
            +'Could you please review my receipt [Order ID] and process a refund? Thank you.\\n\\n'
            +'（提交入口：https://reportaproblem.apple.com ）';
        }else{
          text='Subject: Billing & Refund Assistance for '+prod+' ('+shop+')\\n\\n'
            +'Hello Support Team,\\n'
            +'I am writing regarding a billing issue with my '+prod+' subscription (paid '+price+', day '+days+'): '+issue+'. '
            +'I have attached my masked receipt/invoice and confirmed my subscription status. '
            +'Please help check my account billing record and advise on refund or restoration. Thank you.';
        }
        document.getElementById('d-msg').value=text;
        var showShare=document.getElementById('d-share').checked;
        if(showShare){
          var rec={order_date:new Date().toISOString().slice(0,10),product:prod,merchant:shop,paid_price:price,day_of_issue:Number(days),issue:issue,consent_public:true};
          document.getElementById('d-json').value=JSON.stringify(rec,null,2);
          document.getElementById('d-json-wrap').hidden=false;
        }else{
          document.getElementById('d-json-wrap').hidden=true;
        }
        document.getElementById('d-res').hidden=false;
      });
    })();
    </script>'''
    faq_items = [
        ("ChatGPT Plus 掉订阅后，怎么沟通更容易拿到质保补发或退款？",
         "准备三份脱敏材料：① 原平台订单号；② ChatGPT 订阅设置页降回免费版的截图；③ 购买时商品页标注质保条款的截图。先礼貌按原订单条款沟通，避免情绪化争吵，若遇推诿可直接向原交易平台申请介入。"),
        ("苹果 App Store 重复扣费，找 OpenAI 还是找苹果退？",
         "必须找苹果退。Apple App Store 负责全部 iOS 内购计费与退款，OpenAI / Anthropic 无法直接退苹果内购款，请直接访问 reportaproblem.apple.com 提交退款申请。"),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)
    body = f'''<h2>在线生成维权与退款申诉话术</h2>
      <p>{esc(answer)}</p>
      {tool_html}
      <h2>常见问题</h2>
      {faq_html}
      <h2>关联资源</h2>
      <p><a href="/databases/renewal-compatibility/">跨渠道续费兼容数据库</a> · <a href="/databases/fulfillment/">AI 订阅真实履约数据库</a> · <a href="/guide/chatgpt-buy-guide/">买号与代充避坑指南</a></p>'''
    graph = [
        {
            "@type": "WebApplication", "name": title, "description": answer,
            "url": SITE + "/" + route, "applicationCategory": "UtilityApplication",
            "operatingSystem": "All", "inLanguage": "zh-CN",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CNY"}
        },
        {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq_items]
        },
    ]
    publish_reader(
        root, "/" + route, title, answer, f"更新于 {date_str}　·　数卡星球免费工具",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="掉订维权与退款话术", graph=graph, search=(title, "工具"),
        related=[("真实履约数据库", "/databases/fulfillment/"),
                 ("续费兼容数据库", "/databases/renewal-compatibility/"),
                 ("买号与代充避坑指南", "/guide/chatgpt-buy-guide/")]
    )
    return SITE + "/" + route, date_str, "monthly", "0.85"


def build_error_cases_db(date_str, root=BASE):
    """Build the AI Subscription Structured Error Cases Database (/databases/error-cases/)."""
    root = Path(root)
    src = root / "data/error-cases.json"
    if not src.is_file():
        return None
    db = json.loads(src.read_text(encoding="utf-8"))
    _copy_to_api("data/error-cases.json", "api/error-cases.json", root)
    cases = db.get("cases", [])
    updated = db.get("updated_at") or date_str
    route = "databases/error-cases/"
    title = "AI 订阅故障与支付报错结构化案例库"
    answer = (
        f"截至 {updated}，本库结构化收录 {len(cases)} 类海外 AI 订阅高频支付与续费报错原文"
        "（覆盖 Your card has been declined、Payment was not approved、3DS 验证失败、跨平台重复订阅冲突等），"
        "按「报错原文 → 触发条件 → 可能原因 → 验证解法 → 依据级别」整理，方便直接检索排障。"
    )
    rows_html = "".join(
        f'<tr><td><code>{esc(c["error_text"])}</code><br><small>{esc(c["platforms"])}</small></td>'
        f'<td>{esc(c["trigger"])}</td>'
        f'<td>{esc(c["causes"])}</td>'
        f'<td>{esc(c["resolution"])}<br><small>依据：{esc(c["verification_level"])}</small></td>'
        f'<td><a class="text-link" href="{esc(c["guide_url"])}">详版步骤</a></td></tr>'
        for c in cases
    )
    faq_items = [
        ("付款提示 Your card has been declined 和 Payment was not approved 区别是什么？",
         "Your card has been declined 多为发卡行直接拒付（余额/跨境开关/账单地址不符）；Payment was not approved 则常见于支付网关（Stripe）风控拦截（代理 IP 风险、卡段风控或短时间重试过多）。"),
        ("短时间试卡失败太多次提示 Too many attempts 怎么办？",
         "必须立即停止继续试卡，至少冷却 24–48 小时；在风控冷却期内连续更换多张卡片反而容易导致账号支付能力被长期限制。"),
        ("如何通过 JSON 接口读取这些报错排障数据？",
         f"完整结构化案例库开放于 {SITE}/api/error-cases.json，免密钥直接 GET 读取。"),
    ]
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq_items)
    body = f'''<h2>高频支付与订阅报错对照总表（共 {len(cases)} 类 · 更新于 {updated}）</h2>
      <p>{esc(db.get("methodology", ""))}</p>
      <table><thead><tr><th>报错原文 / 适用平台</th><th>触发条件</th><th>可能原因</th><th>验证解法与依据</th><th>详版</th></tr></thead>
      <tbody>{rows_html}</tbody></table>
      <h2>开放接口与维权工具</h2>
      <p>如果已发生扣款异常、重复扣费或掉订阅，可直接使用 <a href="/tools/refund-dispute-helper/">掉订维权与官方退款申诉话术生成器</a>。机器可读数据见 <a href="/api/error-cases.json">/api/error-cases.json</a> 与 <a href="/databases/error-cases.md">Markdown 摘要</a>。</p>
      <h2>常见问题</h2>
      {faq_html}'''
    graph = [
        {
            "@type": "Dataset", "name": title, "description": answer,
            "url": SITE + "/" + route, "dateModified": updated, "inLanguage": "zh-CN",
            "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": SITE + "/api/error-cases.json"}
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
        root, "/" + route, title, answer, f"更新于 {updated}　·　数卡星球原创数据库",
        body, active="/guide/", parent=("/guide/", "排障与工具"),
        crumb="故障案例数据库", graph=graph, search=(title, "数据库"),
        related=[("维权与退款申诉话术", "/tools/refund-dispute-helper/"),
                 ("续费兼容数据库", "/databases/renewal-compatibility/"),
                 ("买号与代充避坑指南", "/guide/chatgpt-buy-guide/")]
    )
    md_lines = [f"# {title}\n\n{answer}\n\n## 报错对照（{updated}）\n"]
    for c in cases:
        md_lines.append(f"- **`{c['error_text']}`**（{c['platforms']}）：{c['resolution']}")
    md_lines.append(f"\n[JSON 接口]({SITE}/api/error-cases.json) · [数卡星球]({SITE}/{route})\n")
    (root / (route.rstrip("/") + ".md")).write_text("\n".join(md_lines), encoding="utf-8", newline="\n")
    return SITE + "/" + route, updated, "weekly", "0.9"


def build_databases(data, date_str, root=BASE):
    out = []
    for fn in (lambda: build_policy_db(date_str, root),
               lambda: build_renewal_db(date_str, root),
               lambda: record_and_build_warranty_history(data, date_str, root),
               lambda: build_fulfillment_db(date_str, root),
               lambda: build_dispute_helper(date_str, root),
               lambda: build_error_cases_db(date_str, root)):
        res = fn()
        if res:
            out.append(res)
    return out
