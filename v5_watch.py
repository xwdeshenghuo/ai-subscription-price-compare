"""Local-only subscription reminders and target prices."""
from v5_site import btn, conflict, esc, icon, intro, money, script_data, shell, store_link


RENEW = '/tools/renewal-reminder/'
WATCH = '/tools/price-alert-threshold/'
EXTRA = '''<link rel="stylesheet" href="/assets/v5-watch.css">
<script defer src="/assets/v5-watch.js"></script>'''


def bulletin(m):
    observations = m.get('history') or [{'date': m['asof'][:10], **m['summary']}]
    rows = []
    for i in reversed(range(max(0, len(observations) - 7), len(observations))):
        d = observations[i]
        prev = observations[i - 1]['median'] if i else None
        change = '—'
        if prev is not None and d['median'] is not None:
            delta = round(d['median'] - prev, 2)
            change = ('持平' if not delta else
                      f'<span class="{"vw-drop" if delta < 0 else "vw-rise"}">'
                      f'{"↓" if delta < 0 else "↑"} {money(abs(delta))}</span>')
        rows.append(f'''<tr><td>{esc(d["date"])}</td><td>{d["count"]}</td>
<td>{money(d["median"])}</td><td>{change}</td></tr>''')
    return f'''<section class="paper vw-panel"><h2>每日价格变动公告</h2>
<p>ChatGPT Plus 直充带质保。与上个采集日比较，缺少可比数据时显示“—”。</p>
<table><thead><tr><th>采集日期</th><th>报价数</th><th>中位价</th><th>变动</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table>{btn('查看行情与来源', '/#trends')}</section>'''


def render(renew, m):
    store = {p['id']: p for p in m['own']}
    products = {p['id']: p for p in [*m['products'], *m['own']]}
    choices = {}
    if renew:
        route, title = RENEW, '订阅到期提醒'
        desc = '记录购买日期、实付金额和到期日，查看剩余天数。下载日历文件，提前安排续费。'
        side = btn('降价监测', WATCH)
        for pid, p in products.items():
            choices[pid] = dict(pid=pid, label=p['name'])
        choices['other'] = dict(pid='', label='其他商品')
        form = '''<label id="vw-custom" hidden>商品名称<input id="vw-name" maxlength="40" placeholder="只填名称，请勿填写账号"></label>
<div class="vw-pair"><label>购买日期<input id="vw-start" type="date" min="1900-01-01" max="9999-12-31" required></label>
<label>到期日期<input id="vw-end" type="date" max="9999-12-31" required></label></div>
<div class="vw-pair"><label>实付金额（元）<input id="vw-paid" type="number" inputmode="decimal" min="0" max="9999999.99" step=".01" placeholder="如 120.00" required></label>
<label>提前天数<input id="vw-lead" type="number" inputmode="numeric" min="0" max="365" step="1" value="3" required></label></div>
<p id="vw-preview" aria-live="polite">提前 0 至 365 天，当地 09:00 提醒。</p>'''
        section, action, pict, list_title = '添加订阅', '保存提醒', 'CalendarClock', '我的订阅'
        hint = '保存后可查看到期倒计时，下载 .ics 文件并导入系统日历。'
        note = '网页关闭后不会主动通知。请下载 .ics 文件，导入系统日历并开启提醒。修改或移除记录后，已导入的日历事件需自行更新。'
        # A reader whose plan is expiring is one step from renewing: lead with the own listing.
        plus = products.get('chatgpt-plus')
        more = f'''<section class="paper vw-panel vw-buy"><h2>续费前先比价</h2>
<p>自营 ChatGPT Plus <b>{money(plus["price"])}</b>（{esc(plus["conditions"])}），直充带质保中位价 <b>{money(m["summary"]["median"])}</b>（{esc(m["asof"][:10])}）。续费前核对账号归属、到期时间和质保范围。</p>
{store_link(plus, True)}{btn('查看严选报价', '/#quotes')}</section>'''
    else:
        route, title = WATCH, '订阅降价监测'
        desc = '保存商品目标价，每次打开时对照最近一次公开报价。下方公告列出 ChatGPT Plus 每日中位价变化。'
        side = btn('订阅到期提醒', RENEW)
        choices['market'] = dict(pid='chatgpt-plus', label='ChatGPT Plus · 直充带质保中位价',
                                 price=m['summary']['median'], unit='月', date=m['asof'][:10])
        for pid, p in store.items():
            choices[pid] = dict(pid=pid, label=p['name'] + ' · 自营报价',
                                price=p['price'], unit=p['period'], date=p['collected_at'],
                                disputed=bool(conflict(p)))
        form = '''<p id="vw-current" class="vw-current"></p>
<label>目标价格（元）<input id="vw-target" type="number" inputmode="decimal" min=".01" max="9999999.99" step=".01" required></label>
<details><summary>按降幅计算目标价</summary><div class="vw-pair">
<label>参考价（元）<input id="vw-ref" type="number" inputmode="decimal" min=".01" max="9999999.99" step=".01"></label>
<label>降幅（%）<input id="vw-pct" type="number" inputmode="decimal" min="0" max="99.99" step=".01" value="10"></label></div>
<button class="text-link" id="vw-calc" type="button">计算并填入目标价</button></details>
<p id="vw-preview" aria-live="polite"></p>'''
        section, action, pict, list_title = '设置目标价', '保存关注', 'Bookmark', '我的关注'
        hint = '保存后可查看最新报价与目标价的差额。再次保存相同商品和来源会更新目标价。'
        note = '仅在打开或刷新页面时比对价格，不提供后台监测或实时推送。自营报价单独更新，如与店铺标价不一致，会暂停比对。下单前请在店铺确认价格、库存和质保范围。'
        more = bulletin(m)
    options = ''.join(f'<option value="{esc(k)}">{esc(v["label"])}</option>' for k, v in choices.items())
    body = intro(title, desc, side) + f'''
<div class="vw" id="vw" data-kind="{"renew" if renew else "watch"}">
<div><form class="paper vw-panel" id="vw-form" autocomplete="off">
<h2>{section}</h2>
<fieldset disabled>
<label>商品{"" if renew else "与报价来源"}<select id="vw-product">{options}</select></label>
{form}
<button type="submit" class="btn primary">{icon(pict)}{action}</button>
<button id="vw-cancel" type="button" class="text-link" hidden>取消修改</button>
</fieldset>
<noscript>请开启 JavaScript 后使用本地工具。</noscript>
<p id="vw-status" role="status"></p>
<div class="vw-local">{icon("LockKeyhole")}无需注册，仅保存到本浏览器。清除网站数据后记录会丢失。</div>
</form><p class="vw-tip">{note}</p></div>
<div><section class="paper vw-panel"><h2>{list_title}</h2>
<div id="vw-list"></div><p id="vw-empty">{hint}</p></section>{more}</div></div>
<script type="application/json" id="vw-data">{script_data(choices)}</script>'''
    return shell(route, title, desc, body, active='/guide/', parents=(('/guide/', '排障与工具'),), extra=EXTRA)


def pages(m):
    return {RENEW: render(True, m), WATCH: render(False, m)}
