#!/usr/bin/env python3
"""ChatGPT Plus 报价数据报告页:由每日构建自动生成,数字全部来自 prices.json 与历史快照。
口径:样本=CardNav gpt-plus 分类默认排序前2页抓取后,剔除缺货/标题含'首登'/标价<60元的在售报价
(与 fetch_prices.py 一致);直充带质保/裸低价按 v5_data.classify 标题判定,与站内一致。"""
import glob
import html
import json
import os
import statistics

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com"
PATH = "reports/chatgpt-plus-price-report/"


def _med(v):
    return round(statistics.median(v), 2) if v else None


def _stats(items):
    from v5_data import classify
    rows = [{**i, **classify(i)} for i in items]
    dw = sorted(r["price"] for r in rows if r["mode"] == "直充带质保")
    bare = sorted(r["price"] for r in rows if r["mode"] != "直充带质保")
    allp = sorted(r["price"] for r in rows)
    q = lambda ps: [round(x, 2) for x in statistics.quantiles(ps, n=4, method="inclusive")] if len(ps) >= 2 else [ps[0]] * 3
    return {
        "n": len(rows), "shops": len({r.get("shop") for r in rows}),
        "all_med": _med(allp), "all_q": q(allp), "min": allp[0], "max": allp[-1],
        "dw_n": len(dw), "dw_med": _med(dw), "dw_q": q(dw) if dw else None,
        "dw_min": dw[0] if dw else None, "dw_max": dw[-1] if dw else None,
        "bare_n": len(bare), "bare_med": _med(bare), "bare_q": q(bare),
        "lt80": round(sum(p < 80 for p in allp) / len(allp) * 100, 1),
        "lt100": round(sum(p < 100 for p in allp) / len(allp) * 100, 1),
        "delivery": {k: sum(1 for r in rows if r["delivery"] == k)
                     for k in ["本人账号直充", "成品账号", "共享账号", "资格型商品", "额度包", "待核实商品"]},
        "platform": {k: sum(1 for r in rows if r.get("platform") == k)
                     for k in sorted({r.get("platform") for r in rows})},
    }


def _history():
    out = {}
    for f in sorted(glob.glob(os.path.join(BASE, "data/historical-sources/*.json"))) + \
             sorted(glob.glob(os.path.join(BASE, "data/snapshots/*.json"))):
        day = os.path.basename(f)[:-5]
        with open(f, encoding="utf-8") as fh:
            out[day] = _stats(json.load(fh)["items"])
    return out


def build_report(data, date_str):
    s = _stats(data["items"])
    hist = _history()
    hist[date_str] = s
    days = sorted(hist)
    fetched = (data.get("meta") or {}).get("fetched_at", date_str)
    own = [i for i in data["items"] if i.get("source") == "tracker"]
    own_price = own[0]["price"] if own else None

    def fmt(v):
        return ("¥%g" % v) if v is not None else "—"

    answer = (f"截至{date_str}，本站样本中 ChatGPT Plus 在售报价共{s['n']}条（{s['shops']}家店），"
              f"全部报价中位价{fmt(s['all_med'])}；其中直充带质保{s['dw_n']}条，中位价{fmt(s['dw_med'])}"
              f"（{fmt(s['dw_min'])}–{fmt(s['dw_max'])}）；裸低价{s['bare_n']}条，中位价{fmt(s['bare_med'])}。"
              f"低于¥80的报价占{s['lt80']}%，低于¥100的占{s['lt100']}%。")
    hist_rows = "".join(
        f"<tr><td>{d}</td><td>{hist[d]['n']}</td><td>{hist[d]['shops']}</td>"
        f"<td>{fmt(hist[d]['all_med'])}</td><td>{hist[d]['dw_n']}</td><td>{fmt(hist[d]['dw_med'])}</td>"
        f"<td>{hist[d]['bare_n']}</td><td>{fmt(hist[d]['bare_med'])}</td><td>{hist[d]['lt100']}%</td></tr>"
        for d in days)
    delivery_rows = "".join(f"<tr><td>{k}</td><td>{v}</td><td>{round(v/s['n']*100,1)}%</td></tr>"
                            for k, v in s["delivery"].items() if v)
    platform_rows = "".join(f"<tr><td>{html.escape(str(k))}</td><td>{v}</td></tr>"
                            for k, v in s["platform"].items())
    own_line = (f"<p>利益披露：本站运营方数卡星球自营 ChatGPT Plus 直充，今日自营价{fmt(own_price)}，"
                f"已包含在上述样本中（样本内自营报价{len(own)}条）。统计口径对自营与第三方一致，未做剔除或加权。</p>"
                if own_price else "<p>利益披露：本站运营方数卡星球自营 ChatGPT Plus 直充，统计口径对自营与第三方一致。</p>")
    title = f"ChatGPT Plus 报价数据报告：直充带质保中位价{fmt(s['dw_med'])}（{date_str}）"
    desc = answer
    ld = json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": "ChatGPT Plus 中文市场报价采样数据",
        "description": desc, "url": SITE + "/" + PATH,
        "dateModified": date_str, "inLanguage": "zh-CN",
        "creator": {"@type": "Organization", "name": "数卡星球", "url": SITE + "/"},
        "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                         "contentUrl": SITE + "/api/prices.json"},
    }, ensure_ascii=False)
    page = f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · 数卡星球</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE}/{PATH}">
<link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<meta property="og:site_name" content="数卡星球"><meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<script type="application/ld+json">{ld}</script>
<style>body{{font-family:system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;max-width:820px;margin:0 auto;padding:24px 16px 64px;line-height:1.75;color:#1a1a1a}}table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}}th,td{{border:1px solid #ddd;padding:6px 8px;text-align:right}}th:first-child,td:first-child{{text-align:left}}h1{{font-size:24px;line-height:1.4}}h2{{font-size:18px;margin-top:32px}}.answer{{background:#f4f8f4;border-left:4px solid #2e7d32;padding:12px 16px}}.note{{color:#555;font-size:14px}}a{{color:#1565c0}}</style>
</head><body>
<nav><a href="/">数卡星球</a> · <a href="/products/chatgpt-plus/">ChatGPT Plus 价格</a> · 报价数据报告</nav>
<h1>{html.escape(title)}</h1>
<p class="answer"><strong>直接答案：</strong>{html.escape(answer)}</p>
<p class="note">更新日期：{date_str}（数据抓取时间 {html.escape(str(fetched))}，每日自动更新）。引用本页数据请注明来源：数卡星球 shukaplanet.com。</p>

<h2>今日报价分布（{date_str}）</h2>
<table><tr><th>类别</th><th>条数</th><th>中位价</th><th>四分位区间</th><th>最低</th><th>最高</th></tr>
<tr><td>全部报价</td><td>{s['n']}</td><td>{fmt(s['all_med'])}</td><td>{fmt(s['all_q'][0])}–{fmt(s['all_q'][2])}</td><td>{fmt(s['min'])}</td><td>{fmt(s['max'])}</td></tr>
<tr><td>直充带质保</td><td>{s['dw_n']}</td><td>{fmt(s['dw_med'])}</td><td>{fmt(s['dw_q'][0])}–{fmt(s['dw_q'][2])}</td><td>{fmt(s['dw_min'])}</td><td>{fmt(s['dw_max'])}</td></tr>
<tr><td>裸低价</td><td>{s['bare_n']}</td><td>{fmt(s['bare_med'])}</td><td>{fmt(s['bare_q'][0])}–{fmt(s['bare_q'][2])}</td><td>{fmt(s['min'])}</td><td>{fmt(s['max'])}</td></tr></table>
<p>直充带质保与裸低价是互斥划分：直充带质保指标题写明本人账号直充且质保期超过1天的报价；其余（成品号、半价资格号、未写明质保的直充等）归入裸低价。最高价为个别年卡/多月套餐等离群报价，看中位价与四分位区间更能代表市场。</p>

<h2>按交付类型</h2>
<table><tr><th>交付类型（按标题判定）</th><th>条数</th><th>占比</th></tr>{delivery_rows}</table>
<h2>按销售平台</h2>
<table><tr><th>平台</th><th>条数</th></tr>{platform_rows}</table>

<h2>近{len(days)}天中位价变化</h2>
<table><tr><th>日期</th><th>样本</th><th>店铺</th><th>全部中位</th><th>直充带质保条数</th><th>直充带质保中位</th><th>裸低价条数</th><th>裸低价中位</th><th>低于¥100占比</th></tr>{hist_rows}</table>
<p class="note">注：{days[0]}样本店铺数明显少于其后日期（抓取范围较小），跨日比较以{days[1] if len(days)>1 else days[0]}之后为准。直充带质保条数逐日变化部分来自商家标题写法变化，不完全等于供给变化。</p>

<h2>采样方法与口径</h2>
<ul>
<li>样本来源：CardNav（cardnav.xyz）ChatGPT Plus 分类默认排序前2页，每日抓取一次；另含数卡星球自营报价1条。</li>
<li>过滤：剔除缺货、标题含「首登」（只保首登）、标价低于¥60的报价；过滤后计入样本。</li>
<li>分类：直充带质保/裸低价及交付类型均按商家标题与规格文字判定，未逐家核验商家承诺；标题没写清的归入「待核实商品」。</li>
<li>价格为商家标价（人民币），下单时价格、库存与质保以商家页面为准；本报告不代表任何商家的交付质量。</li>
<li>原始数据公开：<a href="/api/prices.json">api/prices.json</a>、<a href="/prices.csv">prices.csv</a>，每日快照存于仓库 data/snapshots/。</li>
</ul>
<h2>利益披露</h2>
{own_line}
<p>本站同时提供<a href="/products/chatgpt-plus/">ChatGPT Plus 实时比价</a>。第三方订阅存在封号与质保兑现风险，购买前请核对商家质保条款，不要把账号密码或验证码交给商家。</p>
</body></html>
"""
    out_dir = os.path.join(BASE, PATH)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    md = (f"# {title}\n\n{answer}\n\n更新日期：{date_str}。样本来源：CardNav ChatGPT Plus 分类默认排序前2页，"
          f"剔除缺货/首登/标价<¥60。直充带质保{s['dw_n']}条中位{fmt(s['dw_med'])}，裸低价{s['bare_n']}条中位{fmt(s['bare_med'])}。"
          f"原始数据：{SITE}/api/prices.json 。来源：数卡星球 {SITE}/{PATH}\n")
    with open(os.path.join(BASE, "reports/chatgpt-plus-price-report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    # 站内搜索索引补一条(publish 已写完索引,这里追加,失败不影响报告页)
    try:
        idx_path = os.path.join(BASE, "assets/search-v5.json")
        with open(idx_path, encoding="utf-8") as f:
            index = json.load(f)
        entry = ["ChatGPT Plus 报价数据报告", "/" + PATH, "数据报告", answer]
        index = [e for e in index if e[1] != "/" + PATH] + [entry]
        with open(idx_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    except Exception as e:
        print("搜索索引追加失败(已跳过): %s" % e)
    print("报告页写出: %s (样本%d 直充带质保中位%s)" % (PATH, s["n"], fmt(s["dw_med"])))
    return (SITE + "/" + PATH, date_str, "daily", "0.9")
