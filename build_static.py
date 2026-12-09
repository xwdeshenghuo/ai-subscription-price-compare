#!/usr/bin/env python3
"""比价站静态化构建 v2 (2026-12-09 晚,新版设计).

读 prices.json,按三方共识规则清洗并渲染为完整静态 index.html + sitemap.xml。
相对 v1 的改动:极简顶栏导航、站长核验现货卡片(浅绿质感)、分类 Tab 默认直充、
手机端自动卡片流、Umami 事件埋点(data-umami-event)。

数据适配(针对本仓库 prices.json 的真实结构):
- prices.json 没有 category 字段,只有 CardNav 原始 variant(约 90 种碎分类),
  用 normalize_category() 归一为 直充/成品号/Codex/半价/其他/未分类 6 类。
- 更新时间取 meta.fetched_at(ISO),格式化为 %Y-%m-%d %H:%M。
- 置顶卡价格取自家 16688 Plus 台账实查价(默认 ¥122,与后台核验交叉核对)。
- 自家 16688 Plus 行的链接改写为商品直达页(已核实)。

用法: python3 build_static.py [--prices prices.json]
由 fetch_prices.py 在写完 prices.json 后自动触发: build_static.build(args.out)。
"""
import argparse
import html
import json
import statistics
from datetime import datetime
from pathlib import Path

# ================= 配置区 =================
SITE_URL = "https://xwdeshenghuo.github.io/ai-subscription-price-compare/"
# Plus ¥122 商品直达页(2026-12-09 经 CardNav 店铺页核实收录)
OWN_PLUS_URL = "https://www.16688.com.cn/goods/G25645664"
TG_CHANNEL_URL = "https://t.me/wzrjjl"

# 免费统计配置（填入 Umami Cloud 的 Website ID 即可自动生效）
UMAMI_WEBSITE_ID = ""
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

CATEGORY_ORDER = ["直充", "成品号", "Codex", "半价", "其他", "未分类"]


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


def parse_float(val):
    if val is None or val == "":
        return None
    try:
        return float(str(val).replace("¥", "").replace("￥", "").strip())
    except ValueError:
        return None


def parse_stock(val):
    if val is None or str(val).strip() == "":
        return ("unknown", "库存未知")
    s = str(val).strip().lower()
    if s in ("0", "false", "out", "无货", "缺货", "售罄", "none"):
        return ("out", "缺货")
    if s.isdigit():
        n = int(s)
        return ("in", f"余 {n}") if n > 0 else ("out", "缺货")
    if any(k in s for k in ("有货", "现货", "充足", "true", "in")):
        return ("in", "有货")
    return ("unknown", f"待确认")


def normalize_item(raw):
    title = str(raw.get("title") or raw.get("name") or raw.get("product") or "未命名商品").strip()
    shop = str(raw.get("shop") or raw.get("store") or raw.get("merchant") or "未知商家").strip()
    category = str(raw.get("category") or normalize_category(raw.get("variant")) or "其他").strip()
    url = str(raw.get("url") or raw.get("link") or "#").strip()
    price = parse_float(raw.get("price"))
    rating = parse_float(raw.get("rating") or raw.get("score"))
    is_own = bool(raw.get("is_own") or ("数卡星球" in shop))
    # 自家 16688 Plus 行用商品直达页(已核实),其余用原始链接
    if is_own and "16688" in shop and "Plus" in title:
        url = OWN_PLUS_URL

    if is_own and raw.get("verified_live") is False:
        stock_code, stock_text = ("unknown", "待实时核实")
    else:
        stock_code, stock_text = parse_stock(raw.get("stock"))

    return {
        "title": title,
        "shop": shop,
        "category": category,
        "url": url,
        "price": price,
        "rating": rating,
        "stock_code": stock_code,
        "stock_text": stock_text,
        "is_own": is_own,
    }


def render_rows(items, default_cat):
    rows_html = []
    for it in items:
        price_str = f"¥{it['price']:.2f}" if it["price"] is not None else "待更新"
        price_val = it["price"] if it["price"] is not None else 999999
        rating_str = f"{it['rating']:.1f}" if it["rating"] is not None else "—"
        rating_val = it["rating"] if it["rating"] is not None else -1

        badge_cls = {
            "in": "badge-in",
            "out": "badge-out",
            "unknown": "badge-unknown",
        }[it["stock_code"]]

        own_tag = '<span class="tag-own">自营</span>' if it["is_own"] else ""
        safe_shop = html.escape(it["shop"])
        safe_title = html.escape(it["title"])
        safe_cat = html.escape(it["category"])
        safe_url = html.escape(it["url"])

        # 默认仅显示 default_cat，静态直出但隐藏非默认项（SEO仍可完整读取所有DOM）
        style_attr = "" if (default_cat == "ALL" or it["category"] == default_cat) else ' style="display:none;"'

        rows_html.append(
            f"""      <tr data-cat="{safe_cat}" data-price="{price_val}" data-rating="{rating_val}" data-stock="{it['stock_code']}" data-own="{str(it['is_own']).lower()}"{style_attr}>
        <td class="col-cat" data-label="分类"><span class="cat-pill">{safe_cat}</span></td>
        <td class="col-title" data-label="商品"><div class="title-text">{safe_title}</div></td>
        <td class="col-shop" data-label="商家"><span class="shop-name">{safe_shop}</span>{own_tag}</td>
        <td class="col-price" data-label="报价">{price_str}</td>
        <td class="col-stock" data-label="库存"><span class="badge {badge_cls}">{html.escape(it['stock_text'])}</span></td>
        <td class="col-rating" data-label="评分">{rating_str}</td>
        <td class="col-action"><a class="btn-go" href="{safe_url}" target="_blank" rel="noopener noreferrer nofollow" data-umami-event="outbound_click" data-umami-event-shop="{safe_shop}" data-umami-event-price="{price_str}">查看商家 ↗</a></td>
      </tr>"""
        )
    return "\n".join(rows_html)


def build(prices_path=None):
    prices_file = Path(prices_path) if prices_path else BASE_DIR / "prices.json"
    output_html = BASE_DIR / "index.html"
    output_sitemap = BASE_DIR / "sitemap.xml"

    raw_data = json.loads(prices_file.read_text(encoding="utf-8"))
    if isinstance(raw_data, dict):
        raw_items = raw_data.get("items") or raw_data.get("data") or []
        meta = raw_data.get("meta") or {}
        fetched_at = meta.get("fetched_at") or raw_data.get("updated_at") or ""
    else:
        raw_items = raw_data
        fetched_at = ""
    try:
        updated_at = datetime.fromisoformat(fetched_at).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        updated_at = (fetched_at[:16].replace("T", " ")
                      or datetime.now().strftime("%Y-%m-%d %H:%M"))

    items = [normalize_item(x) for x in raw_items]
    items.sort(key=lambda x: (x["price"] is None, x["price"] or 999999))

    # 分类排序：优先把“直充”放第一位
    all_cats = sorted({x["category"] for x in items})
    preferred_order = ["直充", "成品号", "Codex", "半价", "其他", "未分类"]
    categories = [c for c in preferred_order if c in all_cats] + [c for c in all_cats if c not in preferred_order]

    default_cat = "直充" if "直充" in categories else "ALL"

    # 计算直充中位价用于信任背书
    direct_prices = [x["price"] for x in items if x["category"] == "直充" and x["price"] is not None]
    direct_median = f"¥{statistics.median(direct_prices):.2f}" if direct_prices else "¥124.99"

    # 置顶卡价格取自家 16688 Plus 台账实查价,与后台核验 ¥122 交叉核对
    pinned_price = 122.0
    for it in items:
        if it["is_own"] and "16688" in it["shop"] and "Plus" in it["title"]:
            if it["price"] is not None:
                pinned_price = float(it["price"])
            break
    if pinned_price != 122.0:
        print(f"WARN: 台账 16688 Plus 价 ¥{pinned_price:g} 与后台核验 ¥122 不符,请核对台账")
    pinned_str = f"¥{pinned_price:g}"

    shop_count = len({x["shop"] for x in items})
    item_count = len(items)
    today_iso = datetime.now().date().isoformat()

    # 构建分类 Tab（直充排最前且默认高亮）
    cat_buttons = []
    for c in categories:
        cnt = sum(1 for x in items if x["category"] == c)
        active_cls = " active" if c == default_cat else ""
        cat_buttons.append(
            f'<button class="tab{active_cls}" data-filter="{html.escape(c)}">{html.escape(c)} <span class="tab-cnt">{cnt}</span></button>'
        )
    all_active = " active" if default_cat == "ALL" else ""
    cat_buttons.append(
        f'<button class="tab{all_active}" data-filter="ALL">全部 <span class="tab-cnt">{item_count}</span></button>'
    )

    umami_tag = (
        f'<script defer src="https://cloud.umami.is/script.js" data-website-id="{UMAMI_WEBSITE_ID}"></script>'
        if UMAMI_WEBSITE_ID
        else ""
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI 订阅每日比价（{today_iso} 更新）｜ChatGPT Plus 直充防坑监控 - 数卡星球</title>
  <meta name="description" content="覆盖 {shop_count} 家店铺 {item_count} 条 AI 订阅报价，区分官网直充与成品号，每日 11:00 自动更新。直充中位价 {direct_median}，拒绝低价黑卡。" />
  <link rel="canonical" href="{SITE_URL}" />
  {umami_tag}
  <style>
    :root {{
      --bg: #f8fafc;
      --surface: #ffffff;
      --text: #0f172a;
      --text-secondary: #475569;
      --muted: #94a3b8;
      --border: #e2e8f0;
      --border-hover: #cbd5e1;
      --emerald: #059669;
      --emerald-bg: #ecfdf5;
      --emerald-border: #a7f3d0;
      --primary: #2563eb;
      --radius: 12px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }}

    /* 极简顶栏 */
    .navbar {{
      position: sticky;
      top: 0;
      z-index: 50;
      background: rgba(255, 255, 255, 0.88);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }}
    .nav-inner {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 0 20px;
      height: 56px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 700;
      font-size: 16px;
      color: var(--text);
      text-decoration: none;
    }}
    .brand-dot {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--emerald);
      box-shadow: 0 0 0 3px var(--emerald-bg);
    }}
    .nav-meta {{
      display: flex;
      align-items: center;
      gap: 14px;
      font-size: 13px;
      color: var(--text-secondary);
    }}
    .nav-tg {{
      color: var(--primary);
      text-decoration: none;
      font-weight: 500;
      padding: 5px 10px;
      border-radius: 6px;
      background: #eff6ff;
      transition: background 0.15s;
    }}
    .nav-tg:hover {{ background: #dbeafe; }}

    .wrap {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 20px 20px 56px;
    }}

    /* 极简透明披露小字 */
    .disclosure {{
      font-size: 12px;
      color: var(--text-secondary);
      margin-bottom: 14px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px;
    }}

    /* 站长核验现货卡片（现代浅绿质感） */
    .pinned {{
      background: linear-gradient(135deg, #ffffff 0%, #f0fdf4 100%);
      border: 1px solid var(--emerald-border);
      border-radius: var(--radius);
      padding: 16px 20px;
      margin-bottom: 20px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      box-shadow: 0 1px 3px rgba(16, 185, 129, 0.06);
    }}
    .pinned-left {{ display: flex; flex-direction: column; gap: 4px; }}
    .pinned-badge-row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .pill-verified {{
      background: var(--emerald);
      color: #fff;
      font-size: 11px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
    }}
    .pill-median {{
      background: #ffffff;
      border: 1px solid var(--border);
      color: var(--text-secondary);
      font-size: 12px;
      padding: 1px 8px;
      border-radius: 999px;
    }}
    .pinned-title {{
      font-size: 17px;
      font-weight: 700;
      color: var(--text);
      margin-top: 2px;
    }}
    .pinned-price {{ color: var(--emerald); margin-left: 4px; }}
    .pinned-sub {{ font-size: 13px; color: var(--text-secondary); }}
    .pinned-actions {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .btn-primary {{
      background: var(--emerald);
      color: #fff;
      text-decoration: none;
      padding: 9px 18px;
      border-radius: 8px;
      font-weight: 600;
      font-size: 14px;
      transition: opacity 0.15s, transform 0.1s;
    }}
    .btn-primary:hover {{ opacity: 0.92; }}
    .btn-outline {{
      background: #fff;
      color: var(--text);
      border: 1px solid var(--border);
      text-decoration: none;
      padding: 8px 14px;
      border-radius: 8px;
      font-weight: 500;
      font-size: 13px;
      transition: border-color 0.15s;
    }}
    .btn-outline:hover {{ border-color: var(--border-hover); background: #f8fafc; }}

    /* 控制栏 */
    .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 14px;
    }}
    .tabs {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .tab {{
      border: 1px solid var(--border);
      background: var(--surface);
      padding: 6px 12px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      color: var(--text-secondary);
      transition: all 0.15s;
    }}
    .tab:hover {{ border-color: var(--border-hover); color: var(--text); }}
    .tab.active {{
      background: var(--text);
      color: #fff;
      border-color: var(--text);
    }}
    .tab-cnt {{ opacity: 0.7; font-size: 12px; margin-left: 2px; }}

    .filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      font-size: 13px;
      color: var(--text-secondary);
    }}
    .filters label {{
      display: flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
      user-select: none;
    }}
    .filters select, .filters input {{
      padding: 7px 11px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 13px;
      background: var(--surface);
      color: var(--text);
      outline: none;
    }}
    .filters input:focus, .filters select:focus {{ border-color: var(--primary); }}

    /* 表格容器 */
    .table-box {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; table-layout: fixed; }}
    th, td {{
      padding: 13px 16px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: middle;
    }}
    th {{
      background: #f8fafc;
      font-weight: 600;
      font-size: 12px;
      color: var(--text-secondary);
      white-space: nowrap;
      letter-spacing: 0.02em;
    }}
    tbody tr:last-child td {{ border-bottom: none; }}
    tbody tr:hover {{ background: #f8fafc; }}

    .cat-pill {{
      display: inline-block;
      background: #f1f5f9;
      color: #334155;
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 500;
      white-space: nowrap;
    }}
    .title-text {{
      font-weight: 500;
      color: var(--text);
      overflow-wrap: break-word;
    }}
    .col-shop {{ color: var(--text-secondary); font-size: 13px; overflow-wrap: break-word; }}
    .tag-own {{
      background: var(--emerald-bg);
      color: var(--emerald);
      border: 1px solid var(--emerald-border);
      padding: 1px 6px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 600;
      margin-left: 6px;
    }}
    .col-price {{
      font-weight: 700;
      font-size: 15px;
      color: var(--text);
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }}
    .col-rating {{
      white-space: nowrap;
      color: var(--text-secondary);
      font-variant-numeric: tabular-nums;
    }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 500;
      white-space: nowrap;
    }}
    .badge-in {{ background: #dcfce7; color: #166534; }}
    .badge-out {{ background: #fee2e2; color: #991b1b; }}
    .badge-unknown {{ background: #f1f5f9; color: #64748b; }}

    .btn-go {{
      display: inline-block;
      padding: 6px 12px;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--text);
      border-radius: 7px;
      text-decoration: none;
      font-size: 13px;
      font-weight: 500;
      white-space: nowrap;
      transition: all 0.15s;
    }}
    .btn-go:hover {{
      border-color: var(--text);
      background: var(--text);
      color: #fff;
    }}

    .footer {{
      margin-top: 28px;
      font-size: 12px;
      color: var(--muted);
      text-align: center;
      line-height: 1.8;
    }}

    /* 手机端自动转为清爽卡片流 */
    @media (max-width: 768px) {{
      .nav-meta .hide-sm {{ display: none; }}
      .wrap {{ padding: 14px 12px 40px; }}
      .table-box {{ background: transparent; border: none; box-shadow: none; }}
      table, thead, tbody, tr, td {{ display: block; width: 100%; }}
      thead {{ display: none; }}
      tbody tr {{
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 14px;
        margin-bottom: 10px;
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 8px 12px;
        align-items: center;
      }}
      tbody td {{ padding: 0; border: none; }}
      .col-cat {{ grid-column: 1; }}
      .col-price {{ grid-column: 2; text-align: right; font-size: 17px; color: var(--emerald); }}
      .col-title {{ grid-column: 1 / -1; }}
      .title-text {{ max-width: none; font-size: 14px; }}
      .col-shop {{ grid-column: 1; font-size: 12px; }}
      .col-stock {{ grid-column: 2; text-align: right; }}
      .col-rating {{ display: none; }}
      .col-action {{ grid-column: 1 / -1; margin-top: 4px; }}
      .btn-go {{ width: 100%; text-align: center; padding: 8px; background: #f8fafc; }}
    }}
  </style>
</head>
<body>
  <nav class="navbar">
    <div class="nav-inner">
      <a class="brand" href="{SITE_URL}">
        <span class="brand-dot"></span>
        <span>AI 订阅每日比价</span>
      </a>
      <div class="nav-meta">
        <span class="hide-sm">更新于 {html.escape(updated_at)} · {shop_count} 家店 / {item_count} 条</span>
        <a class="nav-tg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener noreferrer" data-umami-event="tg_nav_click">TG 日报 @wzrjjl</a>
      </div>
    </div>
  </nav>

  <div class="wrap">
    <div class="disclosure">
      <span>透明披露：本站由「数卡星球」维护并定时抓取公开报价，标注「自营」为关联店铺，其余均为独立第三方，保留原始直达入口。</span>
      <span>当前显示：<strong id="visibleCount"></strong> 条</span>
    </div>

    <section class="pinned" aria-label="站长核验现货">
      <div class="pinned-left">
        <div class="pinned-badge-row">
          <span class="pill-verified">站长核验现货</span>
          <span class="pill-median">全站直充中位价 {direct_median}</span>
        </div>
        <div class="pinned-title">ChatGPT Plus 官网直充自己号 <span class="pinned-price">{pinned_str}</span></div>
        <div class="pinned-sub">数卡星球自营 · 24h 自动发 · 30 天质保，拒绝低价黑卡掉订阅</div>
      </div>
      <div class="pinned-actions">
        <a class="btn-primary" href="{OWN_PLUS_URL}" target="_blank" rel="noopener noreferrer" data-umami-event="pinned_plus_click">立即下单 {pinned_str} →</a>
        <a class="btn-outline" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener noreferrer" data-umami-event="tg_channel_click">订阅 11 点日报</a>
      </div>
    </section>

    <div class="controls">
      <div class="tabs" id="catTabs">
        {"".join(cat_buttons)}
      </div>
      <div class="filters">
        <label><input type="checkbox" id="onlyInStock" /> 仅看明确有货</label>
        <select id="sortSelect" aria-label="排序方式">
          <option value="price_asc">价格：从低到高</option>
          <option value="price_desc">价格：从高到低</option>
          <option value="rating_desc">评分：从高到低</option>
        </select>
        <input type="search" id="searchInput" placeholder="搜商家或商品..." />
      </div>
    </div>

    <main class="table-box">
      <table id="priceTable">
        <colgroup>
          <col style="width:64px" />
          <col />
          <col style="width:132px" />
          <col style="width:86px" />
          <col style="width:96px" />
          <col style="width:56px" />
          <col style="width:110px" />
        </colgroup>
        <thead>
          <tr>
            <th>分类</th>
            <th>商品名称</th>
            <th>商家</th>
            <th>报价</th>
            <th>库存</th>
            <th>评分</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody id="tableBody">
{render_rows(items, default_cat)}
        </tbody>
      </table>
    </main>

    <footer class="footer">
      <div>数据来源：CardNav 前两页公开报价定时抓取 + 数卡星球自营核验 · 价格与库存以商家实际下单页为准</div>
      <div>每日约 11:00 自动更新 · 最后更新：{html.escape(updated_at)}</div>
    </footer>
  </div>

  <script>
    (function () {{
      const tbody = document.getElementById("tableBody");
      const rows = Array.from(tbody.querySelectorAll("tr"));
      const tabs = document.querySelectorAll("#catTabs .tab");
      const onlyInStock = document.getElementById("onlyInStock");
      const sortSelect = document.getElementById("sortSelect");
      const searchInput = document.getElementById("searchInput");
      const visibleCount = document.getElementById("visibleCount");
      let activeCat = "{html.escape(default_cat)}";

      function applyAll() {{
        const kw = searchInput.value.trim().toLowerCase();
        const mode = sortSelect.value;

        rows.sort((a, b) => {{
          if (mode === "price_asc") return Number(a.dataset.price) - Number(b.dataset.price);
          if (mode === "price_desc") return Number(b.dataset.price) - Number(a.dataset.price);
          if (mode === "rating_desc") {{
            const ra = Number(a.dataset.rating);
            const rb = Number(b.dataset.rating);
            if (ra < 0 && rb < 0) return Number(a.dataset.price) - Number(b.dataset.price);
            if (ra < 0) return 1;
            if (rb < 0) return -1;
            return rb - ra;
          }}
          return 0;
        }});

        let shown = 0;
        rows.forEach((tr) => {{
          const matchCat = activeCat === "ALL" || tr.dataset.cat === activeCat;
          const matchStock = !onlyInStock.checked || tr.dataset.stock === "in";
          const matchKw = !kw || tr.textContent.toLowerCase().includes(kw);
          const show = matchCat && matchStock && matchKw;
          tr.style.display = show ? "" : "none";
          if (show) shown++;
          tbody.appendChild(tr);
        }});
        visibleCount.textContent = shown;
      }}

      tabs.forEach((btn) => {{
        btn.addEventListener("click", () => {{
          tabs.forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          activeCat = btn.dataset.filter;
          applyAll();
        }});
      }});
      onlyInStock.addEventListener("change", applyAll);
      sortSelect.addEventListener("change", applyAll);
      searchInput.addEventListener("input", applyAll);
      applyAll();
    }})();
  </script>
</body>
</html>
"""
    output_html.write_text(html_doc, encoding="utf-8")

    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}</loc>
    <lastmod>{today_iso}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
"""
    output_sitemap.write_text(sitemap_xml, encoding="utf-8")
    print(f"Done: {output_html} ({item_count} items, default={default_cat}) generated.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", default="prices.json")
    args = ap.parse_args()
    build(args.prices)
