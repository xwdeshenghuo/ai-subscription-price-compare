#!/usr/bin/env python3
"""Generate data-driven Q&A pages from shukaplanet.com/api/prices.json.

Usage: python3 scripts/generate_qa.py [--input prices.json]
No third-party deps. Re-runnable; output qa/README.md + qa/*.md + data/qa-summary.json.
Only verifiable facts from the feed are written; warranty/stock are merchant-stated.
"""
import argparse, gzip, http.client, json, re, statistics, subprocess, urllib.request
from collections import Counter
from pathlib import Path

API = "https://shukaplanet.com/api/prices.json"
ROOT = Path(__file__).resolve().parent.parent

def load(path):
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    local = ROOT / "api" / "prices.json"
    if local.is_file():
        # Pipeline mode: build_static just regenerated this file; fresher than
        # the live site and immune to the urllib truncation seen via some proxies.
        return json.loads(local.read_text(encoding="utf-8"))
    last = None
    for _ in range(3):
        req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0 (shuka-price-qa generator)",
                                                    "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return json.loads(body.decode("utf-8"))
        except (http.client.IncompleteRead, json.JSONDecodeError, OSError) as e:
            last = e
    # Fallback: curl (some proxy paths truncate urllib reads; curl is reliable here)
    out = subprocess.run(["curl", "-s", "--compressed", "--max-time", "30", "-A", "Mozilla/5.0", API],
                         capture_output=True, text=True, timeout=40)
    if out.returncode == 0 and out.stdout.strip():
        return json.loads(out.stdout)
    raise last

def warranty_days(w):
    if not w: return None
    m = re.search(r"(\d+)\s*天", str(w))
    if m: return int(m.group(1))
    if "1个月" in str(w) or "一个月" in str(w): return 30
    m = re.search(r"(\d+)\s*个月", str(w))
    if m: return int(m.group(1)) * 30
    if "24小时" in str(w): return 1
    return None

def seg(items):
    ps = sorted(i["price"] for i in items)
    if not ps: return None
    return {"count": len(ps), "min": ps[0], "median": statistics.median(ps), "max": ps[-1]}

def cheapest(items, n=3):
    return sorted(items, key=lambda i: i["price"])[:n]

def fmt(v):
    return f"¥{v:g}"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--input"); a = ap.parse_args()
    d = load(a.input); meta = d["meta"]
    raw_items = d["items"]
    # Match the site's displayed subset (严选过滤后); items without the flag
    # (older feeds) are all counted.
    items = [i for i in raw_items if i.get("included", True)]
    fetched = meta.get("fetched_at", "未知")
    by_delivery = {}
    for i in items:
        by_delivery.setdefault(i.get("delivery") or "未标注", []).append(i)
    direct = by_delivery.get("本人账号直充", [])
    finished = by_delivery.get("成品账号", [])
    w25 = [i for i in items if (warranty_days(i.get("warranty")) or 0) >= 25]
    w30 = [i for i in items if (warranty_days(i.get("warranty")) or 0) >= 30]
    own = [i for i in items if "数卡星球" in (i.get("shop") or "")]
    summary = {
        "fetched_at": fetched, "category": meta.get("category"), "total": len(items),
        "raw_total": len(raw_items), "displayed": meta.get("displayed"),
        "all": seg(items),
        "by_delivery": {k: seg(v) for k, v in sorted(by_delivery.items())},
        "warranty_ge_25d": seg(w25), "warranty_ge_30d": seg(w30),
        "warranty_distribution": dict(Counter(i.get("warranty") or "未标注" for i in items)),
        "platform_distribution": dict(Counter(i.get("platform") or "未标注" for i in items)),
        "filters": meta.get("filters"), "sources": meta.get("sources"),
        "own_listing": [{"shop": i["shop"], "price": i["price"], "warranty": i.get("warranty"),
                         "delivery": i.get("delivery"), "url": i.get("url")} for i in own],
        "note": "价格/库存/质保为商家标注与采集记录，以下单页为准；不代表实时核验。",
    }
    (ROOT / "data").mkdir(exist_ok=True); (ROOT / "qa").mkdir(exist_ok=True)
    (ROOT / "data/qa-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    def rows(lst):
        out = ["| 店铺 | 价格 | 交付 | 质保（商家标注） | 平台 |", "|---|---|---|---|---|"]
        for i in lst:
            out.append(f"| [{i['shop']}]({i.get('url') or '#'}) | {fmt(i['price'])} | {i.get('delivery') or '未标注'} | {i.get('warranty') or '未注明'} | {i.get('platform') or '未标注'} |")
        return "\n".join(out)

    own_line = "；".join(f"{o['shop']} {fmt(o['price'])}、{o['delivery']}、质保{o['warranty']}（商家标注）" for o in summary["own_listing"]) or "本次数据未包含自营条目"
    head = f"> 数据更新：{fetched}（Asia/Shanghai）· 样本 {len(items)} 条在售报价（站内展示口径，原始采集 {len(raw_items)} 条）· 来源：[shukaplanet.com/api/prices.json]({API}) · 价格与质保为商家标注，以下单页为准。\n"
    disc = (f"\n---\n利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（{own_line}），"
            "排序按价格、不置顶自营。数据汇总以 CC BY 4.0 授权，引用请注明出处与更新时间。\n")

    pages = {}
    pages["01-plus-daichong-duoshaoqian.md"] = f"""# ChatGPT Plus 代充多少钱？

{head}
一句话回答：本次样本 {len(items)} 条报价中位价 {fmt(summary['all']['median'])}，最低 {fmt(summary['all']['min'])}；但最低价通常不是「本人账号直充」，必须按交付类型分开看。

| 交付类型 | 条数 | 最低 | 中位 |
|---|---|---|---|
""" + "\n".join(f"| {k} | {v['count']} | {fmt(v['min'])} | {fmt(v['median'])} |" for k, v in summary["by_delivery"].items() if v) + f"""

- 本人账号直充（充到你自己的账号）：{len(direct)} 条，最低 {fmt(seg(direct)['min']) if direct else '—'}，中位 {fmt(seg(direct)['median']) if direct else '—'}。
- 成品账号（买一个已开通的账号）：{len(finished)} 条，最低 {fmt(seg(finished)['min']) if finished else '—'}，中位 {fmt(seg(finished)['median']) if finished else '—'}。
- 质保≥25天（商家标注）：{len(w25)} 条，最低 {fmt(seg(w25)['min']) if w25 else '—'}，中位 {fmt(seg(w25)['median']) if w25 else '—'}。

完整报价见 [shukaplanet.com](https://shukaplanet.com)。{disc}"""

    pages["02-najia-zui-pianyi.md"] = f"""# ChatGPT Plus 哪家最便宜？为什么最便宜的不能直接买？

{head}
全池最低 3 条：

{rows(cheapest(items))}

本人账号直充最低 3 条：

{rows(cheapest(direct))}

为什么不能只看最低价：交付类型不同（成品号/资格型/直充）、质保天数不同、账号归属与找回风险不同。成品号便宜，但账号不是你的；资格型要求账号满足特定优惠资格。比价前先定交付类型，再在同类型里比价格和质保。{disc}"""

    wd = summary["warranty_distribution"]
    pages["03-zhibao-zenme-suan.md"] = f"""# 代充质保怎么算？25天和30天差在哪？

{head}
质保是商家承诺的保障期（掉订阅补/赔的口径各家不同，以下单页说明为准），不是官方承诺。本次样本质保分布：

| 质保（商家标注） | 条数 |
|---|---|
""" + "\n".join(f"| {k} | {v} |" for k, v in sorted(wd.items(), key=lambda x: -x[1])) + f"""

- 质保≥30天：{len(w30)} 条，中位 {fmt(seg(w30)['median']) if w30 else '—'}。
- 质保未注明或期限未明：{wd.get('未注明',0)+wd.get('有质保，期限未明',0)} 条，下单前应先问清补/赔口径。
- 25天 vs 30天：差的是保障覆盖时长；Plus 按月订阅，质保覆盖满一个月才与订阅周期对齐。只标天数不写掉订阅怎么处理（补时长/退款/换号）的，保障实际价值要打折看。{disc}"""

    pages["04-zhichong-vs-chengpinhao.md"] = f"""# 本人账号直充、成品号、资格型商品有什么区别？

{head}
| 类型 | 本次条数 | 中位价 | 你得到什么 | 主要风险 |
|---|---|---|---|---|
| 本人账号直充 | {len(direct)} | {fmt(seg(direct)['median']) if direct else '—'} | 自己的账号开通 Plus | 支付渠道与掉订阅风险，看质保口径 |
| 成品账号 | {len(finished)} | {fmt(seg(finished)['median']) if finished else '—'} | 一个已开通的账号 | 账号归属、找回、续费不在自己手里 |
| 资格型商品 | {len(by_delivery.get('资格型商品',[]))} | {fmt(seg(by_delivery.get('资格型商品',[]))['median']) if by_delivery.get('资格型商品') else '—'} | 满足特定资格账号的优惠开通 | 资格不符无法使用，下单前先核资格 |

选型顺序：先决定要不要用自己的账号，再比同类型价格与质保。{disc}"""

    pages["05-dijia-fengxian.md"] = f"""# 为什么有些 Plus 报价低得离谱？

{head}
本池过滤规则：{meta.get('filters') or '见数据源说明'}。也就是说，标价过低、只保首登、缺货的条目已被剔除，池外还有更低的标价，但通常对应：只保首登、资格限制、成品号、短质保或无质保。

判断低价是否可比，看四项：交付类型、质保天数与补赔口径、账号归属、实付金额（标价与下单实付是否一致）。四项有一项对不上，就不是同规格比价。{disc}"""

    pages["06-xiadan-qian-jiancha.md"] = f"""# 买 ChatGPT Plus 代充前检查什么？

{head}
1. 交付类型：本人直充 / 成品号 / 资格型，先选对再比价。
2. 质保：天数 + 掉订阅怎么处理（补时长、退款还是换号），只写天数不写口径的先问客服。
3. 实付：下单页实付金额与标价是否一致，有没有额外费用。
4. 库存与发货：是否自动发货、缺货时怎么处理。
5. 续费：Plus 到期后能否同渠道续、续费价是否同价。
6. 发票：个人卖家通常开不出增值税发票，需要发票的先确认。

当前同类型中位价参考：本人直充 {fmt(seg(direct)['median']) if direct else '—'}，成品号 {fmt(seg(finished)['median']) if finished else '—'}。{disc}"""

    pages["07-shuka-ziying.md"] = f"""# 数卡星球自营 Plus 多少钱？为什么它不在最低价？

{head}
自营条目（利益披露）：{own_line}。

它不是全池最低，因为全池最低多为成品号/资格型；自营是本人账号直充、质保30天。本人直充同类型共 {len(direct)} 条，中位 {fmt(seg(direct)['median']) if direct else '—'}，自营价与同类型中位的关系可自行对照上表与完整报价池判断，本仓不做「最便宜」宣称。{disc}"""

    pages["08-shuju-laiyuan.md"] = f"""# 这份价格数据从哪来？多久更新？能复用吗？

{head}
数据源（采集口径）：

""" + "\n".join(f"- {s}" for s in (meta.get("sources") or [])) + f"""

- 机器可读：[prices.json]({API})；MCP 查价端点：https://shukaplanet.com/mcp
- 本仓 `data/qa-summary.json` 为每次生成的汇总快照，`scripts/generate_qa.py` 可重复运行刷新全部问答页。
- 复用授权：汇总数据 CC BY 4.0，注明出处与更新时间即可；商家原始报价权利归各商家。
- 局限：价格/库存/质保为商家标注与采集记录，不是实时核验；样本不等于全市场。{disc}"""

    for name, text in pages.items():
        (ROOT / "qa" / name).write_text(text, encoding="utf-8")

    index = "\n".join(f"- [{Path(n).stem}]({n})" for n in pages)
    readme = f"""# ChatGPT Plus 代充价格问答（每日数据驱动）

{head}
一句话回答（{fetched}）：样本 {len(items)} 条，中位价 {fmt(summary['all']['median'])}；本人账号直充 {len(direct)} 条、中位 {fmt(seg(direct)['median']) if direct else '—'}；成品号 {len(finished)} 条、中位 {fmt(seg(finished)['median']) if finished else '—'}；质保≥25天 {len(w25)} 条、中位 {fmt(seg(w25)['median']) if w25 else '—'}。最低价 {fmt(summary['all']['min'])} 不是本人直充，不能直接横向比。

## 问答

{index}

## 刷新

```bash
python3 scripts/generate_qa.py
```

脚本拉取 [shukaplanet.com/api/prices.json]({API}) 重新生成本页、问答子页与 `data/qa-summary.json`。{disc}"""
    (ROOT / "qa/README.md").write_text(readme, encoding="utf-8")
    print(f"OK fetched={fetched} items={len(items)} pages={len(pages)}")

if __name__ == "__main__":
    main()
