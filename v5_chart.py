"""Lightweight, date-aware market charts for the static site."""
from datetime import date
from v5_data import GROUPS
import v5_site as ui

def ordinal(point):
    return date.fromisoformat(point['date']).toordinal()

def latest(series,days=7):
    last=ordinal(series[-1]) if series else 0
    return [q for q in series if last-ordinal(q)<days and q.get('median') is not None]

def change(series):
    points=latest(series,2)
    if len(points)!=2 or not points[0]['median']:
        return ''
    pct=(points[-1]['median']/points[0]['median']-1)*100
    return f'<span class="move {"fall" if pct<0 else "rise"}">较昨日 {pct:+.2f}%</span>' if pct else '<span class="move">与昨日持平</span>'

def spark(series):
    points=latest(series)
    if not points:
        return '<p class="state">暂无近期样本</p>'
    values=[p['median'] for p in points]
    low,high=min(values),max(values)
    begin,end=ordinal(points[0]),ordinal(points[-1])
    x=lambda p: 10+380*(ordinal(p)-begin)/(end-begin) if end>begin else 200
    y=lambda p: 16+100*(high-p['median'])/(high-low) if low!=high else 66
    shape='<defs><linearGradient id="spark-fill" x2="0" y2="1"><stop stop-color="#2968ff" stop-opacity=".18"/><stop offset="1" stop-color="#2968ff" stop-opacity="0"/></linearGradient></defs>'
    shape+='<path d="M8 18H392M8 70H392M8 122H392" stroke="#d6e1f1" stroke-width="1" stroke-dasharray="4 5" fill="none"/>'
    runs=[]
    for p in points:
        if not runs or ordinal(p)-ordinal(runs[-1][-1])>1:
            runs.append([])
        runs[-1].append(p)
    for i,run in enumerate(runs):
        line='M'+' L'.join(f'{x(p):.2f} {y(p):.2f}' for p in run)
        if len(run)>1:
            shape+=f'<path d="{line} V135 H{x(run[0]):.2f} Z" fill="url(#spark-fill)"/>'
        shape+=f'<path d="{line}" stroke="#2063ee" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke" stroke-width="2.6" fill="none"/>'
        if i:
            prev=runs[i-1][-1]
            shape+=f'<path d="M{x(prev):.2f} {y(prev):.2f} L{x(run[0]):.2f} {y(run[0]):.2f}" stroke="#2063ee" stroke-dasharray="3 4" vector-effect="non-scaling-stroke" stroke-width="2" fill="none" opacity=".55"><title>中间日期无采集样本</title></path>'
        for p in run:
            shape+=f'<circle cx="{x(p):.2f}" cy="{y(p):.2f}" r="4.5" stroke="white" stroke-width="2" fill="#2063ee"><title>{p["date"]} · {ui.money(p["median"])}</title></circle>'
    tip=points[-1]
    shape+=f'<circle cx="{x(tip):.2f}" cy="{y(tip):.2f}" r="10" fill="#2063ee" opacity=".16"/>'
    return f'''<a href="#trends" class="spark" aria-label="{points[0]["date"][5:].replace("-","/")}近 7 日{tip["date"][5:].replace("-","/")}中位价走势，查看历史报价">
    <svg aria-hidden="true" viewBox="0 0 400 136" preserveAspectRatio="none">{shape}</svg>
    <span><time>{points[0]["date"][5:].replace("-","/")}</time>近 7 日<time>{tip["date"][5:].replace("-","/")}</time></span></a>'''

def render(m):
    series=m['history']
    filters=''.join(f'<option>{k}</option>' for k in ['直充带质保',*GROUPS])
    windows=''.join(f'<button type="button" data-days="{n}" aria-pressed="{str(n==7).lower()}">{n} 天</button>' for n in (7,30,90))
    return f'''<section class="block" id="trends">
    {ui.section("历史价格走势","商家档案","/merchants/","ChatGPT Plus")}
    <div class="paper full-chart">
      <div class="history-head"><select aria-label="走势图报价类型" id="trend-group">{filters}</select>
        <div class="seg" role="group" aria-label="时间范围">{windows}</div></div>
      <div class="point-data" aria-live="polite"></div>
      <div id="trend-plot" tabindex="0" role="group" aria-label="中位价历史曲线，左右方向键切换日期">
        <noscript>请打开下方历史明细查看逐日价格。</noscript></div>
      <div class="history-foot"><p id="history-caption">仅显示实际采集日</p>
      {ui.btn("设置降价关注","/tools/price-alert-threshold/",i="Bell")}</div>
    </div>
    <div class="chart-links">{ui.btn("查看历史明细","/guide/price-history/",i="ChevronRight")}</div>
    <script type="application/json" id="market-series">{ui.script_data(series)}</script>
    <script src="/assets/v5-trend.js" defer></script>
    </section>'''

def history_page(m):
    rows=''.join(f'<tr><td>{p["date"]}</td><td>{p["count"]}</td><td>{ui.money(p["median"])}</td><td>{ui.money(p.get("p25"))} – {ui.money(p.get("p75"))}</td><td>{ui.money(p["min"])} – {ui.money(p["max"])}</td></tr>' for p in reversed(m['history']))
    heading='ChatGPT Plus 历史报价'
    desc='直充带质保的每日样本按同一规则重新统计。不同交付方式分开展示，缺少样本时保留空缺。'
    body=ui.intro(heading,desc)+render(m)+f'''
    <section class="paper full-chart prose"><h2>直充带质保 · 每日明细</h2>
    <table><thead><tr><th>日期</th><th>条数</th><th>中位价</th><th>四分位区间（P25–P75）</th><th>最低至最高</th></tr></thead><tbody>{rows}</tbody></table>
    <p>数据来自每日公开采集快照与版本库中的历史报价。历史筛选规则统一为现行规则，数值可能与当时公布的结果有差异。四分位区间为中间一半报价的分布带，比最低价更能代表同规格行情。</p>
    <p><a href="/support/#method">分类规则</a>　<a href="/prices.csv">今日 CSV</a>　<a href="/api/history.json">历史 JSON</a>　<a href="/archive/price-timeseries/">价格时间序列档案</a>　<a href="/#quotes">比较当前报价</a></p></section>'''
    return ui.shell('/guide/price-history/',heading,desc,body,'/#trends',[('/guide/','排障与工具')])
