#!/usr/bin/env python3
"""比价站静态化构建 v1 (D2, 2026-12-09).

读 prices.json,按三方共识规则清洗并渲染为完整静态 index.html + sitemap.xml。
规则(2026-12-09 三方复盘共识):
- 报价与商品分类生成静态 HTML,不执行 JS 也能读到主要内容。
- 库存为空绝不默认当有货,标“库存未知”;空评分不参与评分排序,显示“—”。
- 自家商品 verified_live 为 False 时强制“待实时核实”,不强行标有货。
- 每条报价保留明显的“查看商家”入口,公平展示其他店铺。
- 不写“全网最低”,只承诺明确的覆盖范围和更新日期。
- 披露本站由数卡星球维护、标注“站长自营”的条目为关联店铺。
- 页面内嵌 JS 仅用于前端交互筛选/排序,不影响静态内容收录。

用法: python3 build_static.py [--prices prices.json]
由 fetch_prices.py 在写完 prices.json 后自动触发。
"""
import argparse
import html
import json
import os
from datetime import datetime, timezone, timedelta

SITE_URL = "https://xwdeshenghuo.github.io/ai-subscription-price-compare/"
# Plus ¥122 商品直达页:2026-12-09 经 CardNav 店铺页核实收录
# https://www.16688.com.cn/goods/G25645664 (16688 商品页本身为 JS 渲染,curl 直访被拦截,故以 CardNav 收录链接为准)
OWN_PLUS_URL = "https://www.16688.com.cn/goods/G25645664"
TG_CHANNEL_URL = "https://t.me/wzrjjl"
UMAMI_WEBSITE_ID = ""  # Umami Cloud 免费版 Website ID;留空则不注入统计脚本
CST = timezone(timedelta(hours=8))

CATEGORY_ORDER = ["直充", "成品号", "Codex", "半价", "其他", "未分类"]


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def normalize_category(variant):
    """CardNav 原始分类极碎(约 90 种),归一为 6 类。"""
    v = (variant or "").strip()
    if not v or v == "未分类":
        return "未分类"
    if "半价" in v:
        return "半价"
    if "codex" in v.lower():
        return "Codex"
    if any(k in v for k in ("成品", "账号", "共享", "资格号", "车位")):
        return "成品号"
    if any(k in v for k in ("直充", "代充", "充值", "官充", "正价", "订阅", "直冲")):
        return "直充"
    return "其他"


def parse_stock(stock):
    """返回 (key, 显示文案)。空库存绝不默认当有货。"""
    s = (stock or "").strip()
    if not s:
        return ("unknown", "库存未知")
    if "缺货" in s or "售罄" in s or "无货" in s:
        return ("out", "缺货")
    if "有货" in s or "现货" in s or "充足" in s:
        return ("in", "有货")
    try:
        n = float(s)
        return ("in", "余 %d" % int(n)) if n > 0 else ("out", "缺货")
    except ValueError:
        pass
    return ("unknown", "待确认")


def is_own(item):
    return item.get("source") == "tracker" or "数卡星球" in (item.get("shop") or "")


def own_stock(item):
    """自家商品库存:verified_live 缺失时仅 16688 Plus 视为当日已核验。"""
    v = item.get("verified_live")
    if v is True:
        return parse_stock(item.get("stock"))
    if v is False:
        return ("unknown", "待实时核实")
    if "16688" in (item.get("shop") or ""):
        return parse_stock(item.get("stock"))
    return ("unknown", "待实时核实")


def fmt_price(p):
    if p is None:
        return "待更新"
    try:
        return "¥%g" % float(p)
    except (TypeError, ValueError):
        return "待更新"


def sort_items(items):
    def key(it):
        price = it.get("price")
        score = it.get("score")
        return (price is None, price if price is not None else 0,
                -(score if score is not None else -1))
    return sorted(items, key=key)


def render_row(it, idx):
    cat = normalize_category(it.get("variant"))
    price = it.get("price")
    score = it.get("score")
    own = is_own(it)
    stock_key, stock_txt = own_stock(it) if own else parse_stock(it.get("stock"))
    url = it.get("url") or ""
    # 自家 16688 Plus 行用商品直达页(已核实),其余用原始链接
    if own and "16688" in (it.get("shop") or "") and "Plus" in (it.get("title") or ""):
        url = OWN_PLUS_URL
    shop_url = it.get("shop_url") or url
    score_txt = "—" if score is None else ("%g" % float(score) +
                                           ("(店)" if it.get("score_type") == "shop" else ""))
    own_tag = ' <span class="own-tag">站长自营</span>' if own else ""
    variant = it.get("variant") or ""
    variant_html = ('<br><span class="variant">' + esc(variant) + "</span>") if variant else ""
    return (
        '<tr data-cat="{cat}" data-price="{dp}" data-rating="{dr}" '
        'data-stock="{sk}" data-own="{own}">'
        "<td>{cat}</td>"
        '<td><a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a>'
        "{variant}{own_tag}</td>"
        '<td><a class="shop" href="{shop_url}" target="_blank" rel="noopener noreferrer">{shop}</a></td>'
        '<td class="price">{price}</td>'
        '<td><span class="badge {sk}">{stock}</span></td>'
        '<td class="score">{score}</td>'
        '<td><a class="cta" href="{url}" target="_blank" rel="noopener noreferrer nofollow" '
        'data-umami-event="outbound_click" data-shop="{shop}" data-price="{dp}">查看商家 ↗</a></td>'
        "</tr>"
    ).format(
        cat=esc(cat),
        dp="999999" if price is None else esc(price),
        dr="-1" if score is None else esc(score),
        sk=stock_key, own="1" if own else "0",
        url=esc(url), title=esc(it.get("title") or ""),
        variant=variant_html, own_tag=own_tag,
        shop_url=esc(shop_url), shop=esc(it.get("shop") or ""),
        price=fmt_price(price), stock=esc(stock_txt), score=esc(score_txt),
    )


CSS = """
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
         color: #222; background: #f7f7f5; line-height: 1.5; }
  header { background: #111; color: #fff; padding: 28px 16px 20px; }
  header h1 { margin: 0 0 6px; font-size: 24px; }
  header p { margin: 4px 0; color: #ccc; font-size: 14px; }
  main { max-width: 980px; margin: 0 auto; padding: 16px; }
  .disclosure { background: #e8f1ff; border: 1px solid #bcd6ff; border-radius: 8px;
                padding: 12px 16px; font-size: 14px; margin-bottom: 14px; color: #1a3a5c; }
  .strip { background: linear-gradient(135deg, #111, #2b3a55); color: #fff; border-radius: 10px;
           padding: 16px 18px; margin-bottom: 14px; }
  .strip h2 { margin: 0 0 4px; font-size: 19px; }
  .strip p { margin: 4px 0 12px; color: #cdd8ea; font-size: 14px; }
  .strip .btns { display: flex; flex-wrap: wrap; gap: 10px; }
  .strip a.btn { display: inline-block; padding: 10px 16px; border-radius: 6px; font-size: 15px;
                 font-weight: 700; text-decoration: none; }
  .strip a.buy { background: #ffb020; color: #231600; }
  .strip a.tg { background: transparent; color: #fff; border: 1px solid #8fa8c8; font-weight: 400; }
  .meta { background: #fff; border: 1px solid #e3e3e0; border-radius: 8px;
          padding: 12px 16px; font-size: 14px; margin-bottom: 14px; }
  .meta b { color: #111; }
  .controls { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; align-items: center; }
  .controls input[type="search"] { flex: 1; min-width: 180px; padding: 9px 12px; font-size: 15px;
                    border: 1px solid #ccc; border-radius: 6px; }
  .controls select { padding: 9px 10px; font-size: 14px; border: 1px solid #ccc; border-radius: 6px; background: #fff; }
  .controls label { font-size: 14px; }
  .tabs { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
  .tab { padding: 7px 12px; font-size: 14px; border: 1px solid #ccc; border-radius: 20px;
         background: #fff; cursor: pointer; }
  .tab.active { background: #111; color: #fff; border-color: #111; }
  table { width: 100%; border-collapse: collapse; background: #fff; font-size: 14px; }
  th, td { padding: 9px 10px; border-bottom: 1px solid #eee; text-align: left; vertical-align: top; }
  th { background: #f0f0ee; position: sticky; top: 0; }
  td.price { font-weight: 700; white-space: nowrap; }
  td.score { white-space: nowrap; }
  a { color: #0b5fff; text-decoration: none; }
  a:hover { text-decoration: underline; }
  .shop { font-weight: 600; }
  .variant { color: #888; font-size: 12px; }
  .own-tag { background: #111; color: #ffb020; font-size: 11px; border-radius: 4px; padding: 1px 5px; }
  .badge { display: inline-block; font-size: 12px; border-radius: 4px; padding: 2px 7px; white-space: nowrap; }
  .badge.in { background: #e2f5e5; color: #1c6b2e; }
  .badge.out { background: #fde8e8; color: #a11; }
  .badge.unknown { background: #eee; color: #666; }
  a.cta { display: inline-block; background: #111; color: #fff; font-size: 13px; border-radius: 6px;
          padding: 6px 10px; white-space: nowrap; }
  a.cta:hover { text-decoration: none; background: #333; }
  .count { color: #666; font-size: 13px; margin: 8px 0; }
  footer { max-width: 980px; margin: 0 auto; padding: 8px 16px 32px; color: #666; font-size: 13px; }
  footer h2 { font-size: 15px; color: #333; margin: 18px 0 6px; }
  footer ul { margin: 4px 0; padding-left: 20px; }
"""

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__META_DESC__">
<meta property="og:title" content="__OG_TITLE__">
<meta property="og:description" content="__META_DESC__">
<meta property="og:url" content="__SITE_URL__">
<link rel="canonical" href="__SITE_URL__">
__UMAMI__
<style>__CSS__</style>
</head>
<body>
<header>
  <h1>AI 订阅每日比价监控</h1>
  <p>ChatGPT Plus 代充商家报价 · 每日约 11:00 自动抓取 · 价格与库存以下单时商家页面为准</p>
</header>
<main>
  <div class="disclosure">本站由「数卡星球」维护并定时抓取公开报价，列表中所有商家均保留原始直达入口。标注「站长自营」的条目为本站关联店铺，其余均为独立第三方商家，请结合库存与评分自行判断。</div>
  <div class="strip">
    <h2>✅ 站长核验现货：ChatGPT Plus __STRIP_PRICE__（24h 自动发）</h2>
    <p>数卡星球自营直供 · 人工核验稳价现货，拒绝低价黑卡掉订阅</p>
    <div class="btns">
      <a class="btn buy" href="__OWN_PLUS_URL__" target="_blank" rel="noopener noreferrer" data-umami-event="pinned_plus_click" data-price="__STRIP_PRICE_NUM__">立即下单 Plus __STRIP_PRICE__ →</a>
      <a class="btn tg" href="__TG_URL__" target="_blank" rel="noopener noreferrer" data-umami-event="tg_channel_click">订阅每日 11 点日报 @wzrjjl</a>
    </div>
  </div>
  <div class="meta">__HERO_META__</div>
  <div class="tabs">__TABS__</div>
  <div class="controls">
    <input id="q" type="search" placeholder="按店名或商品名搜索，例如：数卡星球" aria-label="搜索">
    <label><input id="onlyIn" type="checkbox"> 仅看明确有货</label>
    <select id="sort" aria-label="排序">
      <option value="price-asc">价格从低到高</option>
      <option value="price-desc">价格从高到低</option>
      <option value="score-desc">评分从高到低</option>
    </select>
  </div>
  <div class="count" id="count">__COUNT_LINE__</div>
  <table>
    <thead>
      <tr><th>分类</th><th>商品</th><th>商家</th><th>报价</th><th>库存状态</th><th>评分</th><th>直达</th></tr>
    </thead>
    <tbody id="rows">__ROWS__</tbody>
  </table>
</main>
<footer>
  <h2>数据说明</h2>
  <ul>
    <li>数据来源：CardNav GPT Plus 品类页（<a href="https://cardnav.xyz/market/category/gpt-plus">cardnav.xyz/market/category/gpt-plus</a>，默认排序前 200 名）+ 本站台账（数卡星球两家店最新价，每天人工核对）。</li>
    <li>更新频率：每天约 11:00 自动抓取；价格与库存以商家实际下单页为准。</li>
    <li>已剔除：只保首登的商品、标价低于 60 元的商品（本站过滤规则）、缺货商品。剔除数见页头统计。</li>
    <li>库存：CardNav 未标注库存的条目标注为“库存未知”，购买前请以商家下单页为准。</li>
    __SCORE_NOTE__
    <li>标注“（店）”的评分是商家评分（台账并入的自家店商品无单品评分，用店评分代替，已注明）。</li>
  </ul>
  <h2>已知局限</h2>
  <ul>
    <li>只覆盖 CardNav 默认排序前 200 名，长尾未覆盖。</li>
    <li>16688 全站价暂未接入自动抓取（店页为 JS 渲染），自家店价格来自人工台账，每天更新。</li>
    <li>CardNav 评分口径未公开；库存减少量不等于实际销量，本站不展示销量。</li>
  </ul>
</footer>
<script>
const rows=[...document.querySelectorAll('#rows tr')];
let cat='全部', onlyIn=false, sort='price-asc', q='';
function apply(){
  let list=rows.filter(r=>{
    if(cat!=='全部'&&r.dataset.cat!==cat)return false;
    if(onlyIn&&r.dataset.stock!=='in')return false;
    if(q&&!r.textContent.toLowerCase().includes(q))return false;
    return true;
  });
  list.sort((a,b)=>{
    if(sort==='price-desc')return (+b.dataset.price)-(+a.dataset.price);
    if(sort==='score-desc')return (+b.dataset.rating)-(+a.dataset.rating)||(+a.dataset.price)-(+b.dataset.price);
    return (+a.dataset.price)-(+b.dataset.price)||(+b.dataset.rating)-(+a.dataset.rating);
  });
  const tb=document.getElementById('rows');
  list.forEach(r=>tb.appendChild(r));
  document.getElementById('count').textContent='共 '+list.length+' 条报价（全部 '+rows.length+' 条）';
}
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>{
  cat=b.dataset.cat;
  document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x===b));
  apply();
}));
document.getElementById('onlyIn').addEventListener('change',e=>{onlyIn=e.target.checked;apply();});
document.getElementById('sort').addEventListener('change',e=>{sort=e.target.value;apply();});
document.getElementById('q').addEventListener('input',e=>{q=e.target.value.trim().toLowerCase();apply();});
</script>
</body>
</html>
"""


def build(prices_path="prices.json", out_html="index.html", out_sitemap="sitemap.xml"):
    base = os.path.dirname(os.path.abspath(prices_path))
    out_html = out_html if os.path.isabs(out_html) else os.path.join(base, out_html)
    out_sitemap = out_sitemap if os.path.isabs(out_sitemap) else os.path.join(base, out_sitemap)
    with open(prices_path, encoding="utf-8") as f:
        data = json.load(f)
    meta = data.get("meta") or {}
    items = sort_items(data.get("items") or [])
    fetched = (meta.get("fetched_at") or "")[:16].replace("T", " ")
    date = (meta.get("fetched_at") or "")[:10]
    shops = len({it.get("shop") for it in items if it.get("shop")})
    dropped = meta.get("dropped") or {}
    dropped_total = sum(int(v or 0) for v in dropped.values())
    total_hint = meta.get("cardnav_total_items")

    # 置顶现货条价格取自家 16688 Plus 实查价,与 2026-12-09 后台核验 ¥122 交叉核对
    strip_price = 122.0
    for it in items:
        if is_own(it) and "16688" in (it.get("shop") or "") and "Plus" in (it.get("title") or ""):
            if it.get("price") is not None:
                strip_price = float(it["price"])
            break
    if strip_price != 122.0:
        print(f"WARN: 台账 16688 Plus 价 ¥{strip_price:g} 与后台核验 ¥122 不符,请核对台账")

    # 分类 Tab
    from collections import Counter
    counts = Counter(normalize_category(it.get("variant")) for it in items)
    tabs = ['<button class="tab active" data-cat="全部">全部 ' + str(len(items)) + "</button>"]
    for c in CATEGORY_ORDER:
        if counts.get(c):
            tabs.append('<button class="tab" data-cat="' + esc(c) + '">' +
                        esc(c) + " " + str(counts[c]) + "</button>")

    hero = ("数据日期：<b>" + esc(fetched) + "</b>"
            + (" · CardNav 该品类共约 " + esc(total_hint) + " 件，本站收录默认排序前 200 名"
               if total_hint else " · 本站收录 CardNav 默认排序前 200 名")
            + " · 共 <b>" + str(len(items)) + "</b> 条报价、<b>" + str(shops) + "</b> 家店"
            + " · 已剔除 " + str(dropped_total) + " 条（只保首登 " + str(dropped.get("first_login_only", 0))
            + " / 低于 60 元 " + str(dropped.get("price_below_60", 0))
            + " / 缺货 " + str(dropped.get("out_of_stock", 0)) + "）"
            + " · 价格每日更新、<b>以下单时店内价为准</b>")

    all_null_score = all(it.get("score") is None for it in items)
    score_note = ("<li>评分：本次抓取未获得评分数据，评分列暂为空，不参与排序。</li>"
                  if all_null_score else
                  "<li>评分是 CardNav 的综合参考指标，未公开计算口径，不代表商品可靠性。</li>")

    umami = ""
    if UMAMI_WEBSITE_ID:
        umami = ('<script async src="https://cloud.umami.is/script.js" '
                 'data-website-id="' + esc(UMAMI_WEBSITE_ID) + '"></script>')
    else:
        umami = "<!-- Umami 统计未配置:填入 UMAMI_WEBSITE_ID 后重新生成即可生效 -->"

    title = "AI 订阅每日比价（%s 更新）｜ChatGPT Plus 商家报价监测 - 数卡星球" % date
    meta_desc = ("ChatGPT Plus 代充报价监测：覆盖 CardNav 前两页收录商家 + 站长自营核验，共 %d 家店 / %d 条报价，"
                 "每日 11:00 自动更新。价格与库存以下单时商家页面为准。" % (shops, len(items)))

    page = (PAGE_TEMPLATE
            .replace("__TITLE__", esc(title))
            .replace("__META_DESC__", esc(meta_desc))
            .replace("__OG_TITLE__", esc(title))
            .replace("__SITE_URL__", SITE_URL)
            .replace("__UMAMI__", umami)
            .replace("__CSS__", CSS)
            .replace("__STRIP_PRICE__", fmt_price(strip_price))
            .replace("__STRIP_PRICE_NUM__", "%g" % strip_price)
            .replace("__OWN_PLUS_URL__", OWN_PLUS_URL)
            .replace("__TG_URL__", TG_CHANNEL_URL)
            .replace("__HERO_META__", hero)
            .replace("__TABS__", "".join(tabs))
            .replace("__COUNT_LINE__", "共 %d 条报价（全部 %d 条）" % (len(items), len(items)))
            .replace("__ROWS__", "".join(render_row(it, i) for i, it in enumerate(items)))
            .replace("__SCORE_NOTE__", score_note))
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)

    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               "  <url><loc>" + SITE_URL + "</loc><lastmod>" + (date or datetime.now(CST).date().isoformat()) +
               "</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>\n"
               "</urlset>\n")
    with open(out_sitemap, "w", encoding="utf-8") as f:
        f.write(sitemap)
    print("Done: %s (%d items) & %s generated." % (out_html, len(items), out_sitemap))
    return out_html, out_sitemap


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", default="prices.json")
    args = ap.parse_args()
    build(args.prices)
