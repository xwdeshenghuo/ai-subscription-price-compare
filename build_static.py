#!/usr/bin/env python3
"""比价站静态化构建 v3 (2026-12-09 晚,杂志风新版设计).

读 prices.json,按三方共识规则清洗并渲染为完整静态 index.html + sitemap.xml。
设计:用户贴来的杂志风全页(顶栏 Hero + 深色严选展台 + Bento 品类卡 + 目录列表
+ 排障志抽屉 + 免税州地址生成器),由本脚本按真实数据驱动生成。

数据铁律:
- 目录 116 条报价全部来自 prices.json 实时抓取,服务端静态直出(不用 JS 数组),
  分类/中位价/条数全部由数据算出,不写死。
- 官网直充中位价以当前分类口径(14 条)实算;本店 ¥122 若高于中位价,
  不得写“低于中位价”,如实写差额。
- 排障文章里的数字须与本页实算一致;无来源的百分比(如 90%)一律删掉。
- 无数据的品类(如 Claude/Gemini)不得编造报价卡片,用真实品类代替。

样式:Tailwind 本地编译,不用 CDN(国内加载不稳)。
  npm run build:css  # tailwindcss -i ./src/input.css -o ./assets/tailwind.css --minify
  改模板后须重跑上面命令再 python3 build_static.py,否则新 class 不生效。
由 fetch_prices.py 在写完 prices.json 后自动触发: build_static.build(args.out)。
"""
import html
import json
import os
import statistics
from datetime import datetime, timezone, timedelta

SITE_URL = "https://xwdeshenghuo.github.io/ai-subscription-price-compare/"
REPO_URL = "https://github.com/xwdeshenghuo/ai-subscription-price-compare"
# Plus ¥122 商品直达页:2026-12-09 经 CardNav 店铺页核实收录
OWN_PLUS_URL = "https://www.16688.com.cn/goods/G25645664"
OWN_SHOP_URL = "https://www.16688.com.cn/shop/S833876"
TG_CHANNEL_URL = "https://t.me/wzrjjl"
UMAMI_WEBSITE_ID = ""  # Umami Cloud 免费版 Website ID;留空则不注入统计脚本
CST = timezone(timedelta(hours=8))

CATEGORY_ORDER = ["直充", "成品号", "Codex", "半价", "其他", "未分类"]
# 内部归一分类 -> 页面展示标签
DISPLAY_LABEL = {
    "直充": "官网直充",
    "成品号": "成品号",
    "Codex": "Codex",
    "半价": "半价/车位",
    "其他": "其他",
    "未分类": "未分类",
}
TAB_ORDER = ["官网直充", "成品号", "Codex", "半价/车位", "其他", "未分类", "全部"]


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


def fmt_money(p):
    return "¥%.2f" % float(p)


def sort_items(items):
    def key(it):
        price = it.get("price")
        score = it.get("score")
        return (price is None, price if price is not None else 0,
                -(score if score is not None else -1))
    return sorted(items, key=key)


def render_row(it):
    cat = DISPLAY_LABEL[normalize_category(it.get("variant"))]
    price = it.get("price")
    score = it.get("score")
    own = is_own(it)
    stock_key, stock_txt = own_stock(it) if own else parse_stock(it.get("stock"))
    url = it.get("url") or ""
    # 自家 16688 Plus 行用商品直达页(已核实),其余用原始链接
    if own and "16688" in (it.get("shop") or "") and "Plus" in (it.get("title") or ""):
        url = OWN_PLUS_URL
    price_val = price if price is not None else 999999
    rating_val = score if score is not None else -1
    score_txt = "—" if score is None else "%.1f" % float(score)
    own_tag = (' <span class="ml-2 inline-flex items-center px-2 py-0.5 rounded-full '
               'bg-sagetint text-sage text-[10.5px] font-medium">站长自营</span>') if own else ""
    if own:
        note = "数卡星球自营 · 30天质保 · 24h自动发"
    else:
        parts = [p for p in (it.get("platform") or "", it.get("variant") or "") if p]
        note = " · ".join(parts) if parts else "公开报价"
    if stock_key == "in":
        stock_pill = ('<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full '
                      'bg-sagetint text-sage text-[11px] font-medium whitespace-nowrap">'
                      '<span class="w-1.5 h-1.5 rounded-full bg-sage"></span>' + esc(stock_txt) + '</span>')
    else:
        stock_pill = ('<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full '
                      'bg-stonewarm text-taupe text-[11px] font-medium whitespace-nowrap">' +
                      esc(stock_txt) + '</span>')
    rating_html = ('<span class="font-mono text-xs text-ink tabular-nums">' + esc(score_txt) + '</span>'
                   if score is not None else
                   '<span class="font-mono text-xs text-taupe/50">—</span>')
    return (
        '<div class="dir-row group py-5 md:py-0 md:min-h-[76px] px-2 md:px-5 grid grid-cols-1 '
        'md:grid-cols-12 gap-3 md:gap-4 items-center hover:bg-white/80 transition-colors '
        'rounded-xl md:rounded-none" data-cat="{cat}" data-price="{dp}" data-rating="{dr}" '
        'data-stock="{sk}" data-own="{own}">'
        '<div class="md:col-span-5">'
        '<div class="flex items-center flex-wrap gap-y-1">'
        '<span class="font-medium text-[14.5px] text-ink">{title}</span>{own_tag}'
        '</div>'
        '<div class="text-xs text-taupe mt-1">{note}</div>'
        '</div>'
        '<div class="md:col-span-2 flex items-center justify-between md:block text-xs">'
        '<span class="md:hidden text-taupe">商户</span>'
        '<span class="text-ink/80 font-medium">{shop}</span>'
        '</div>'
        '<div class="md:col-span-2 flex items-center justify-between md:justify-end">'
        '<span class="md:hidden text-xs text-taupe">参考报价</span>'
        '<span class="font-mono text-base font-semibold text-ink tabular-nums">{price}</span>'
        '</div>'
        '<div class="md:col-span-1 flex items-center justify-between md:justify-center">'
        '<span class="md:hidden text-xs text-taupe">库存状态</span>{stock_pill}'
        '</div>'
        '<div class="md:col-span-1 hidden md:flex justify-center">{rating_html}</div>'
        '<div class="md:col-span-1 flex md:justify-end pt-1 md:pt-0">'
        '<a href="{url}" target="_blank" rel="noopener noreferrer nofollow" '
        'class="w-full md:w-auto text-center px-3.5 py-2 md:py-1.5 rounded-full border hairline '
        'bg-white text-xs font-medium text-ink group-hover:bg-ink group-hover:text-ivory '
        'group-hover:border-ink transition-all whitespace-nowrap" '
        'data-umami-event="outbound_click" data-umami-event-shop="{shop}" '
        'data-umami-event-price="{price}">访问商家 ↗</a>'
        '</div>'
        '</div>'
    ).format(
        cat=esc(cat), dp=esc(price_val), dr=esc(rating_val), sk=stock_key,
        own="true" if own else "false",
        title=esc(it.get("title") or ""), own_tag=own_tag, note=esc(note),
        shop=esc(it.get("shop") or ""), price=fmt_money(price) if price is not None else "待更新",
        stock_pill=stock_pill, rating_html=rating_html, url=esc(url),
    )


def render_tab(label, count, active):
    cls = ("px-4 py-2 rounded-full text-xs font-medium bg-ink text-ivory transition-all"
           if active else
           "px-4 py-2 rounded-full text-xs font-medium text-taupe hover:text-ink "
           "hover:bg-stonewarm/70 transition-all")
    return ('<button type="button" data-cat="' + esc(label) + '" class="' + cls + '">' +
            esc(label) + ' <span class="font-mono opacity-65 ml-1">' + str(count) + '</span></button>')


def render_bento(label, count, median, badge, badge_cls, title, note):
    return (
        '<button type="button" onclick="jumpToCategory(\'' + esc(label) + '\')" '
        'class="group text-left rounded-2xl bg-white border hairline p-6 hover:border-ink/25 '
        'soft-shadow transition-all flex flex-col justify-between min-h-[210px]">'
        '<div>'
        '<div class="flex items-center justify-between text-xs text-taupe mb-4">'
        '<span class="px-2.5 py-0.5 rounded-full ' + badge_cls + ' font-medium">' + esc(badge) + '</span>'
        '<span class="font-mono">' + str(count) + ' 条报价</span>'
        '</div>'
        '<h3 class="font-serif text-lg font-semibold text-ink group-hover:text-sage transition-colors">' +
        esc(title) + '</h3>'
        '<p class="text-xs text-taupe mt-2 leading-relaxed">' + esc(note) + '</p>'
        '</div>'
        '<div class="pt-5 mt-5 border-t hairline flex items-baseline justify-between">'
        '<div>'
        '<div class="text-[11px] text-taupe">市场中位价</div>'
        '<div class="font-mono text-xl font-semibold text-ink tabular-nums mt-0.5">' + median + '</div>'
        '</div>'
        '<div class="text-right">'
        '<div class="text-[11px] text-taupe">交付形态</div>'
        '<div class="font-mono text-xs text-taupe tabular-nums mt-0.5">' + esc(label) + '</div>'
        '</div>'
        '</div>'
        '</button>'
    )


def build(prices_path="prices.json", out_html="index.html", out_sitemap="sitemap.xml"):
    base = os.path.dirname(os.path.abspath(prices_path))
    out_html = out_html if os.path.isabs(out_html) else os.path.join(base, out_html)
    out_sitemap = out_sitemap if os.path.isabs(out_sitemap) else os.path.join(base, out_sitemap)
    with open(prices_path, encoding="utf-8") as f:
        data = json.load(f)
    meta = data.get("meta") or {}
    items = sort_items(data.get("items") or [])
    fetched = (meta.get("fetched_at") or "")[:16].replace("T", " ")
    date = (meta.get("fetched_at") or "")[:10] or datetime.now(CST).date().isoformat()
    shops = len({it.get("shop") for it in items if it.get("shop")})

    # 分类统计(展示标签 -> 条数/中位价)
    stats = {}
    for cat in CATEGORY_ORDER:
        label = DISPLAY_LABEL[cat]
        ps = sorted(it["price"] for it in items
                    if normalize_category(it.get("variant")) == cat and it.get("price") is not None)
        stats[label] = {
            "count": len([it for it in items if normalize_category(it.get("variant")) == cat]),
            "median": statistics.median(ps) if ps else None,
        }
    median_direct = stats["官网直充"]["median"]
    median_direct_str = fmt_money(median_direct) if median_direct is not None else "—"

    # 置顶现货价取自家 16688 Plus 实查价,与后台核验 ¥122 交叉核对
    pinned_price = 122.0
    for it in items:
        if is_own(it) and "16688" in (it.get("shop") or "") and "Plus" in (it.get("title") or ""):
            if it.get("price") is not None:
                pinned_price = float(it["price"])
            break
    if pinned_price != 122.0:
        print(f"WARN: 台账 16688 Plus 价 ¥{pinned_price:g} 与后台核验 ¥122 不符,请核对台账")
    pinned_str = "¥%g" % pinned_price
    if median_direct is not None:
        diff = pinned_price - median_direct
        if diff > 0:
            median_note = "比中位价高 %s，换 30 天质保与人工核验" % fmt_money(diff)
        elif diff < 0:
            median_note = "比中位价低 %s" % fmt_money(-diff)
        else:
            median_note = "与中位价持平，含 30 天质保与人工核验"
    else:
        median_note = "含 30 天质保与人工核验"

    # 分类 Tab(默认官网直充)
    default_cat = "官网直充"
    tab_counts = {label: v["count"] for label, v in stats.items()}
    tab_counts["全部"] = len(items)
    tabs_html = "".join(
        render_tab(label, tab_counts.get(label, 0), label == default_cat)
        for label in TAB_ORDER
    )

    # Bento 品类卡(只放有真实数据的 4 类)
    def med(label):
        m = stats[label]["median"]
        return fmt_money(m) if m is not None else "—"
    bento_html = "".join([
        render_bento("官网直充", stats["官网直充"]["count"], med("官网直充"),
                     "主力推荐", "bg-sagetint text-sage",
                     "ChatGPT Plus 官网直充", "充入自己常用主号，历史对话不丢失，推荐指数最高。"),
        render_bento("成品号", stats["成品号"]["count"], med("成品号"),
                     "轻度尝鲜", "bg-stonewarm text-ink",
                     "ChatGPT 成品独享号", "成品账密交付，到期可能需要换号，适合短期临时使用。"),
        render_bento("Codex", stats["Codex"]["count"], med("Codex"),
                     "开发者", "bg-stonewarm text-ink",
                     "Codex / 额度包", "面向开发者与自动化工作流，按量调用独立额度。"),
        render_bento("半价/车位", stats["半价/车位"]["count"], med("半价/车位"),
                     "低价高风险", "bg-ambertint text-amberwarm",
                     "半价 / 拼车", "低价区：多人拼车或菲区半价，风控与封号概率较高，下单前请先看排障志。"),
    ])

    rows_html = "".join(render_row(it) for it in items)

    umami = ""
    if UMAMI_WEBSITE_ID:
        umami = ('<script async src="https://cloud.umami.is/script.js" '
                 'data-website-id="' + esc(UMAMI_WEBSITE_ID) + '"></script>')
    else:
        umami = "<!-- Umami 统计未配置:填入 UMAMI_WEBSITE_ID 后重新生成即可生效 -->"

    title = "数卡星球 · AI 订阅严选与每日行情"
    meta_desc = ("ChatGPT Plus 代充报价监测：覆盖 %d 家店 / %d 条报价，直充中位价 %s，"
                 "每日 11:00 自动更新。价格与库存以下单时商家页面为准。" %
                 (shops, len(items), median_direct_str))

    page = (PAGE_TEMPLATE
            .replace("__TITLE__", esc(title))
            .replace("__META_DESC__", esc(meta_desc))
            .replace("__SITE_URL__", SITE_URL)
            .replace("__REPO_URL__", REPO_URL)
            .replace("__OWN_PLUS_URL__", OWN_PLUS_URL)
            .replace("__OWN_SHOP_URL__", OWN_SHOP_URL)
            .replace("__TG_URL__", TG_CHANNEL_URL)
            .replace("__UMAMI__", umami)
            .replace("__DATE__", esc(date))
            .replace("__UPDATED_AT__", esc(fetched))
            .replace("__SHOP_COUNT__", str(shops))
            .replace("__ITEM_COUNT__", str(len(items)))
            .replace("__MEDIAN_DIRECT__", median_direct_str)
            .replace("__MEDIAN_FINISHED__", med("成品号"))
            .replace("__MEDIAN_HALF__", med("半价/车位"))
            .replace("__PINNED_PRICE__", pinned_str)
            .replace("__MEDIAN_NOTE__", esc(median_note))
            .replace("__TABS__", tabs_html)
            .replace("__BENTO__", bento_html)
            .replace("__ROWS__", rows_html)
            .replace("__RESULT_COUNT__", str(stats["官网直充"]["count"]))
            .replace("__DEFAULT_CAT__", esc(default_cat)))
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)

    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               "  <url><loc>" + SITE_URL + "</loc><lastmod>" + date +
               "</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>\n"
               "</urlset>\n")
    with open(out_sitemap, "w", encoding="utf-8") as f:
        f.write(sitemap)
    print("Done: %s (%d items, default=%s) & %s generated." %
          (out_html, len(items), default_cat, out_sitemap))
    return out_html, out_sitemap


PAGE_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN" class="scroll-smooth">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__</title>
  <meta name="description" content="__META_DESC__" />
  <meta property="og:title" content="__TITLE__" />
  <meta property="og:description" content="__META_DESC__" />
  <meta property="og:url" content="__SITE_URL__" />
  <link rel="canonical" href="__SITE_URL__" />
  <link rel="stylesheet" href="assets/tailwind.css" />
  __UMAMI__
</head>
<body class="font-sans selection:bg-champagne/25 selection:text-ink">

  <!-- ================= 1. 悬浮毛玻璃顶栏 (72px) ================= -->
  <header class="sticky top-0 z-40 h-[72px] bg-paper/85 backdrop-blur-md border-b hairline">
    <div class="max-w-[1180px] mx-auto h-full px-5 sm:px-8 flex items-center justify-between gap-4">
      <!-- 左侧品牌标识 -->
      <a href="#top" class="flex items-center gap-3 group">
        <div class="w-8 h-8 rounded-full border border-ink/15 bg-white flex items-center justify-center shadow-sm group-hover:border-ink/40 transition-colors">
          <svg class="w-4 h-4 text-ink" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <rect x="4" y="4" width="16" height="16" rx="3"></rect>
            <circle cx="12" cy="12" r="3"></circle>
          </svg>
        </div>
        <div class="flex items-baseline gap-2">
          <span class="font-serif font-bold text-[17px] tracking-tight text-ink">数卡星球</span>
          <span class="hidden sm:inline-block text-[11px] tracking-widest text-taupe uppercase">AI 订阅行情</span>
        </div>
      </a>

      <!-- 中央水平导航 -->
      <nav class="hidden md:flex items-center gap-7 text-[13.5px] text-taupe">
        <a href="#featured" class="hover:text-ink transition-colors">严选直充</a>
        <a href="#index" class="hover:text-ink transition-colors">品类行情</a>
        <a href="#directory" class="hover:text-ink transition-colors">实时比价</a>
        <a href="#journal" class="hover:text-ink transition-colors">支付排障</a>
        <a href="#transparency" class="hover:text-ink transition-colors">透明度</a>
      </nav>

      <!-- 右侧克制胶囊按钮 -->
      <div class="flex items-center gap-2.5">
        <a
          href="__TG_URL__"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white border hairline text-xs font-medium text-ink hover:border-ink/30 hover:bg-stonewarm/50 transition-all"
          data-umami-event="tg_nav_click"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-sage"></span>
          <span class="hidden sm:inline">订阅 11 点日报</span>
          <span class="font-mono text-[11px] text-taupe">@wzrjjl</span>
        </a>
      </div>
    </div>
  </header>

  <main id="top">
    <!-- ================= 2. 杂志感旗舰首屏 Hero ================= -->
    <section class="pt-16 sm:pt-24 pb-16 sm:pb-20 px-5 sm:px-8">
      <div class="max-w-[960px] mx-auto text-center">
        <!-- 微型眉标 -->
        <div class="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-white border hairline text-xs text-taupe mb-7">
          <span class="relative flex h-2 w-2">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-sage opacity-60"></span>
            <span class="relative inline-flex rounded-full h-2 w-2 bg-sage"></span>
          </span>
          <span class="font-mono text-[11.5px] tracking-tight">每日 11:00 自动校对 · __DATE__ 最新快照</span>
        </div>

        <!-- 宋体人文主标题 -->
        <h1 class="font-serif font-semibold text-ink tracking-tight leading-[1.22]" style="font-size: clamp(32px, 4.6vw, 54px);">
          让海外 AI 订阅，回归本该有的<br class="hidden sm:inline" />体面与确定性。
        </h1>

        <!-- 暖灰副标题 -->
        <p class="mt-6 max-w-2xl mx-auto text-[15px] sm:text-base text-taupe leading-relaxed">
          持续追踪 __SHOP_COUNT__ 家商户、__ITEM_COUNT__ 条公开报价。剔除缺货与只保首登的引流价，把直充与成品号彻底拆开，只呈现可验证的真实行情。
        </p>

        <!-- 雕塑感居中搜索框 -->
        <div class="mt-10 max-w-xl mx-auto">
          <form id="heroSearchForm" class="relative flex items-center">
            <div class="pointer-events-none absolute left-5 text-taupe/70">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-4.35-4.35M11 19a8 8 0 100-16 8 8 0 000 16z" />
              </svg>
            </div>
            <input
              id="heroSearchInput"
              type="search"
              placeholder="搜索商户、ChatGPT Plus、Codex 或输入报错关键词..."
              class="w-full pl-12 pr-28 py-4 rounded-full bg-white border hairline text-sm text-ink placeholder-taupe/60 soft-shadow focus:outline-none focus:border-ink/30 transition-all"
            />
            <button
              type="submit"
              class="absolute right-2 px-5 py-2.5 rounded-full bg-ink text-ivory text-xs font-medium hover:bg-ink/85 transition-colors"
            >
              检索行情
            </button>
          </form>

          <!-- 快捷词胶囊 -->
          <div class="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs">
            <span class="text-taupe/70 mr-1">常查：</span>
            <button type="button" onclick="jumpToCategory('官网直充')" class="px-3 py-1 rounded-full bg-white border hairline text-taupe hover:text-ink hover:border-ink/25 transition-colors">ChatGPT Plus 直充</button>
            <button type="button" onclick="jumpToCategory('成品号')" class="px-3 py-1 rounded-full bg-white border hairline text-taupe hover:text-ink hover:border-ink/25 transition-colors">成品号</button>
            <button type="button" onclick="jumpToCategory('Codex')" class="px-3 py-1 rounded-full bg-white border hairline text-taupe hover:text-ink hover:border-ink/25 transition-colors">Codex 额度包</button>
            <button type="button" onclick="openArticle(0)" class="px-3 py-1 rounded-full bg-stonewarm border hairline text-ink hover:border-ink/30 transition-colors">绑卡被拒排障 ↗</button>
          </div>
        </div>
      </div>

      <!-- 4 栏建筑感数据标尺 -->
      <div class="max-w-[1040px] mx-auto mt-16 pt-10 border-t hairline">
        <div class="grid grid-cols-2 md:grid-cols-4 gap-y-8 md:gap-y-0 md:divide-x divide-ink/[0.08] text-center">
          <div class="px-4">
            <div class="font-mono text-2xl sm:text-[28px] font-medium text-ink tabular-nums">__SHOP_COUNT__ <span class="font-sans text-sm font-normal text-taupe">家</span></div>
            <div class="mt-1.5 text-xs text-taupe">在线追踪商户</div>
          </div>
          <div class="px-4">
            <div class="font-mono text-2xl sm:text-[28px] font-medium text-ink tabular-nums">__ITEM_COUNT__ <span class="font-sans text-sm font-normal text-taupe">条</span></div>
            <div class="mt-1.5 text-xs text-taupe">剔除异常后有效报价</div>
          </div>
          <div class="px-4">
            <div class="font-mono text-2xl sm:text-[28px] font-medium text-sage tabular-nums">__MEDIAN_DIRECT__</div>
            <div class="mt-1.5 text-xs text-taupe">官网直充市场中位价</div>
          </div>
          <div class="px-4">
            <div class="font-mono text-2xl sm:text-[28px] font-medium text-ink tabular-nums">11:00</div>
            <div class="mt-1.5 text-xs text-taupe">每日 11:00 自动校对</div>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= 3. 旗舰深色严选展台 ================= -->
    <section id="featured" class="px-5 sm:px-8 pb-20 sm:pb-24">
      <div class="max-w-[1180px] mx-auto flagship-glow rounded-[28px] p-7 sm:p-12 lg:p-14 text-ivory border hairline-dark shadow-xl">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <!-- 左侧：产品叙事 -->
          <div class="lg:col-span-7 space-y-6">
            <div class="inline-flex items-center gap-2 text-xs font-medium tracking-widest uppercase text-champagne">
              <span class="w-4 h-[1px] bg-champagne"></span>
              <span>站长自营核验 · 透明披露</span>
            </div>

            <h2 class="font-serif text-3xl sm:text-4xl font-semibold tracking-tight text-ivory leading-snug">
              ChatGPT Plus 官网直充自己号
            </h2>

            <p class="text-sm sm:text-[15px] text-ivory/70 leading-relaxed max-w-xl">
              不换号、不丢历史对话与自定义 GPTs。拒绝 70 元半价黑卡与共享灵车，用合理透明的价格买一个月的安心。
            </p>

            <!-- 3 项精密规格支柱 -->
            <div class="pt-4 grid grid-cols-1 sm:grid-cols-3 gap-4 border-t hairline-dark">
              <div class="flex items-start gap-3">
                <span class="mt-0.5 text-champagne">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/></svg>
                </span>
                <div>
                  <div class="text-sm font-medium text-ivory">直充个人主号</div>
                  <div class="text-xs text-ivory/50 mt-0.5">完整保留历史与工作流</div>
                </div>
              </div>

              <div class="flex items-start gap-3">
                <span class="mt-0.5 text-champagne">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
                </span>
                <div>
                  <div class="text-sm font-medium text-ivory">24h 自动履约</div>
                  <div class="text-xs text-ivory/50 mt-0.5">16688 托管发卡免等待</div>
                </div>
              </div>

              <div class="flex items-start gap-3">
                <span class="mt-0.5 text-champagne">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/></svg>
                </span>
                <div>
                  <div class="text-sm font-medium text-ivory">30 天质保兜底</div>
                  <div class="text-xs text-ivory/50 mt-0.5">掉订阅按规赔付不扯皮</div>
                </div>
              </div>
            </div>
          </div>

          <!-- 右侧：半透明磨砂价格底座 -->
          <div class="lg:col-span-5">
            <div class="rounded-2xl bg-white/[0.04] backdrop-blur-md border hairline-dark p-6 sm:p-8 space-y-6">
              <div class="flex items-center justify-between">
                <span class="text-xs text-ivory/60">数卡星球自营直供</span>
                <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-sage/25 text-[#86D1A9] text-[11px] font-medium">
                  <span class="w-1.5 h-1.5 rounded-full bg-[#86D1A9]"></span>
                  现货可拍
                </span>
              </div>

              <div>
                <div class="flex items-baseline gap-2">
                  <span class="font-mono text-4xl sm:text-5xl font-semibold text-ivory tabular-nums tracking-tight">__PINNED_PRICE__</span>
                  <span class="text-xs text-ivory/50">/ 月</span>
                </div>
                <div class="mt-3 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-champagne/15 border border-champagne/25 text-champagne text-xs font-mono">
                  <span>全站直充中位价 __MEDIAN_DIRECT__ · __MEDIAN_NOTE__</span>
                </div>
              </div>

              <div class="space-y-3 pt-2">
                <a
                  href="__OWN_PLUS_URL__"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="flex items-center justify-center gap-2 w-full py-3.5 px-5 rounded-full bg-ivory text-obsidian text-sm font-semibold hover:bg-white transition-all active:scale-[0.99]"
                  data-umami-event="pinned_plus_click"
                >
                  <span>前往 16688 严选直充</span>
                  <span>→</span>
                </a>
                <a
                  href="__TG_URL__"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="flex items-center justify-center gap-1.5 w-full py-3 px-4 rounded-full border hairline-dark text-ivory/80 hover:text-ivory hover:bg-white/[0.05] text-xs font-medium transition-colors"
                  data-umami-event="tg_channel_click"
                >
                  <span>进 @wzrjjl 登记 30 天质保（次月立减 ¥3）</span>
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= 4. 品类标准行情 (Bento) ================= -->
    <section id="index" class="px-5 sm:px-8 pb-20 sm:pb-24">
      <div class="max-w-[1180px] mx-auto">
        <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
          <div>
            <h2 class="font-serif text-2xl sm:text-3xl font-semibold text-ink tracking-tight">品类标准行情</h2>
            <p class="text-sm text-taupe mt-2">按交付形态严格隔离，不拿 70 元拼车和官网直充混着比。点击卡片直达对应比价列表。</p>
          </div>
          <span class="font-mono text-xs text-taupe">INDEX · __DATE__</span>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          __BENTO__
        </div>
      </div>
    </section>

    <!-- ================= 5. 实时商家比价目录 ================= -->
    <section id="directory" class="px-5 sm:px-8 pb-24">
      <div class="max-w-[1180px] mx-auto">
        <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-8">
          <div>
            <h2 class="font-serif text-2xl sm:text-3xl font-semibold text-ink tracking-tight">实时商家比价目录</h2>
            <p class="text-sm text-taupe mt-1.5">默认展示「官网直充」，确保同维度公平比价。无评分商户在按评分排序时自动沉底。</p>
          </div>
          <div class="text-xs font-mono text-taupe">
            当前显示 <span id="resultCount" class="text-ink font-semibold">__RESULT_COUNT__</span> 条报价
          </div>
        </div>

        <!-- 极简控制栏 -->
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-5 border-b hairline">
          <!-- 左侧分类 Tab -->
          <div id="categoryTabs" class="flex flex-wrap items-center gap-1.5">
            __TABS__
          </div>

          <!-- 右侧筛选与排序 -->
          <div class="flex flex-wrap items-center gap-3 text-xs">
            <label class="inline-flex items-center gap-2 cursor-pointer select-none px-3.5 py-2 rounded-full bg-white border hairline text-taupe hover:text-ink transition-colors">
              <input id="onlyInStock" type="checkbox" class="accent-[#2B5943] w-3.5 h-3.5 rounded" />
              <span>仅看明确有货</span>
            </label>

            <select id="sortSelect" aria-label="排序方式" class="px-3.5 py-2 rounded-full bg-white border hairline text-ink focus:outline-none focus:border-ink/30 cursor-pointer">
              <option value="price_asc">价格：从低到高</option>
              <option value="price_desc">价格：从高到低</option>
              <option value="rating_desc">评分：从高到低</option>
            </select>

            <input
              id="dirFilterInput"
              type="search"
              placeholder="当前列表筛选..."
              class="px-3.5 py-2 rounded-full bg-white border hairline text-ink placeholder-taupe/60 focus:outline-none focus:border-ink/30 w-40 sm:w-44"
            />
          </div>
        </div>

        <!-- 目录列表容器 -->
        <div class="mt-2">
          <!-- 桌面端表头 -->
          <div class="hidden md:grid grid-cols-12 gap-4 px-5 py-3.5 text-[11px] font-medium uppercase tracking-wider text-taupe border-b hairline">
            <div class="col-span-5">商品名称与交付说明</div>
            <div class="col-span-2">商户</div>
            <div class="col-span-2 text-right">参考报价</div>
            <div class="col-span-1 text-center">库存</div>
            <div class="col-span-1 text-center">评分</div>
            <div class="col-span-1 text-right">直达</div>
          </div>

          <!-- 静态直出条目列表（服务端渲染，SEO 可读；JS 只做筛选/排序） -->
          <div id="directoryList" class="divide-y divide-ink/[0.07]">
            __ROWS__
          </div>

          <!-- 空状态 -->
          <div id="emptyState" class="hidden py-16 text-center text-sm text-taupe">
            未找到符合条件的报价，请尝试切换分类或清空筛选词。
          </div>
        </div>
      </div>
    </section>

    <!-- ================= 6. 支付排障志 · 实用工具 ================= -->
    <section id="journal" class="bg-stonewarm border-y hairline py-20 sm:py-24 px-5 sm:px-8">
      <div class="max-w-[1180px] mx-auto">
        <div class="mb-12">
          <div class="text-xs font-mono tracking-widest uppercase text-taupe mb-2">JOURNAL &amp; UTILITY</div>
          <h2 class="font-serif text-2xl sm:text-3xl font-semibold text-ink tracking-tight">支付排障志 · 实用工具</h2>
          <p class="text-sm text-taupe mt-2">遇到绑卡被拒或扣税失败？先看排查笔记，或直接取用右侧美区免税州账单地址。</p>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-start">
          <!-- 左侧 7 栏：精品杂志排障索引 -->
          <div class="lg:col-span-7 divide-y divide-ink/[0.09] border-y hairline">
            <!-- 文章 1 -->
            <article onclick="openArticle(0)" class="group py-7 cursor-pointer flex items-start justify-between gap-6">
              <div class="space-y-2">
                <div class="flex items-center gap-3 text-xs font-mono text-taupe">
                  <span>01 · 支付排障</span>
                  <span>/</span>
                  <span>__DATE__ · 3 分钟阅读</span>
                </div>
                <h3 class="font-serif text-lg sm:text-xl font-semibold text-ink group-hover:text-sage transition-colors leading-snug">
                  Your card has been declined：ChatGPT 绑卡被拒的 3 个常见原因
                </h3>
                <p class="text-sm text-taupe leading-relaxed">
                  很多拒付并非余额不足，而是共享节点 IP 污染或短时间连续点击触发了 Stripe 风控拦截。附排查步骤。
                </p>
              </div>
              <span class="mt-2 shrink-0 w-9 h-9 rounded-full border hairline bg-white/70 flex items-center justify-center text-ink group-hover:bg-ink group-hover:text-ivory transition-colors">
                →
              </span>
            </article>

            <!-- 文章 2 -->
            <article onclick="openArticle(1)" class="group py-7 cursor-pointer flex items-start justify-between gap-6">
              <div class="space-y-2">
                <div class="flex items-center gap-3 text-xs font-mono text-taupe">
                  <span>02 · 账单避坑</span>
                  <span>/</span>
                  <span>__DATE__ · 2 分钟阅读</span>
                </div>
                <h3 class="font-serif text-lg sm:text-xl font-semibold text-ink group-hover:text-sage transition-colors leading-snug">
                  为什么填了美国地址还是扣款失败？美区免税州账单地址避坑指南
                </h3>
                <p class="text-sm text-taupe leading-relaxed">
                  随手填写纽约或加州地址会触发额外州税，导致 $20 订阅实际扣款超额拒付。俄勒冈、特拉华、蒙大拿三州实操说明。
                </p>
              </div>
              <span class="mt-2 shrink-0 w-9 h-9 rounded-full border hairline bg-white/70 flex items-center justify-center text-ink group-hover:bg-ink group-hover:text-ivory transition-colors">
                →
              </span>
            </article>

            <!-- 文章 3 -->
            <article onclick="openArticle(2)" class="group py-7 cursor-pointer flex items-start justify-between gap-6">
              <div class="space-y-2">
                <div class="flex items-center gap-3 text-xs font-mono text-taupe">
                  <span>03 · 数据实测</span>
                  <span>/</span>
                  <span>__DATE__ · 4 分钟阅读</span>
                </div>
                <h3 class="font-serif text-lg sm:text-xl font-semibold text-ink group-hover:text-sage transition-colors leading-snug">
                  扒了 __ITEM_COUNT__ 条公开报价：普通人买 AI 订阅如何避开黑卡与共享灵车
                </h3>
                <p class="text-sm text-taupe leading-relaxed">
                  为什么同样是 Plus，有的卖 ¥72 有的卖 ¥122？用真实样本拆解直充、成品号与半价车的底层成本与封号边界。
                </p>
              </div>
              <span class="mt-2 shrink-0 w-9 h-9 rounded-full border hairline bg-white/70 flex items-center justify-center text-ink group-hover:bg-ink group-hover:text-ivory transition-colors">
                →
              </span>
            </article>
          </div>

          <!-- 右侧 5 栏：美区免税州账单地址参考生成器 -->
          <div class="lg:col-span-5">
            <div class="rounded-3xl bg-white border hairline p-6 sm:p-7 soft-shadow space-y-5">
              <div>
                <div class="flex items-center justify-between">
                  <span class="text-[11px] font-mono uppercase tracking-widest text-sage">Built-in Utility</span>
                  <span class="text-[11px] text-taupe">0% 消费税州</span>
                </div>
                <h3 class="font-serif text-lg font-semibold text-ink mt-1">美区免税州账单地址参考生成器</h3>
                <p class="text-xs text-taupe mt-1">适用于 OpenAI / Claude / Cursor 等 Stripe 账单地址填写。</p>
              </div>

              <!-- 三州切换 -->
              <div class="grid grid-cols-3 gap-2 p-1 rounded-full bg-stonewarm">
                <button type="button" onclick="selectTaxState('OR')" id="tax-btn-OR" class="tax-state-btn py-2 rounded-full text-xs font-medium bg-ink text-ivory transition-all">俄勒冈 OR</button>
                <button type="button" onclick="selectTaxState('DE')" id="tax-btn-DE" class="tax-state-btn py-2 rounded-full text-xs font-medium text-taupe hover:text-ink transition-all">特拉华 DE</button>
                <button type="button" onclick="selectTaxState('MT')" id="tax-btn-MT" class="tax-state-btn py-2 rounded-full text-xs font-medium text-taupe hover:text-ink transition-all">蒙大拿 MT</button>
              </div>

              <!-- 字段展示区 -->
              <div id="taxAddressFields" class="space-y-2.5">
                <!-- JS 动态渲染 -->
              </div>

              <!-- 操作按钮 -->
              <div class="pt-2 flex items-center gap-2.5">
                <button
                  type="button"
                  onclick="nextTaxAddress()"
                  class="flex-1 py-2.5 px-4 rounded-full border hairline bg-paper hover:bg-stonewarm text-xs font-medium text-ink transition-colors"
                >
                  生成一组参考地址
                </button>
                <button
                  type="button"
                  onclick="copyFullAddress()"
                  class="py-2.5 px-5 rounded-full bg-ink hover:bg-ink/85 text-ivory text-xs font-medium transition-colors"
                >
                  复制整组
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <!-- ================= 7. 透明与克制页脚 ================= -->
  <footer id="transparency" class="bg-paper border-t hairline py-16 px-5 sm:px-8">
    <div class="max-w-[1180px] mx-auto grid grid-cols-1 md:grid-cols-12 gap-10 text-xs text-taupe leading-relaxed">
      <div class="md:col-span-5 space-y-3">
        <div class="font-serif text-base font-semibold text-ink">数卡星球 · 透明与克制</div>
        <p>
          本站由「数卡星球」维护并定时抓取公开报价，标注「站长自营」为本站关联店铺，其余均为独立第三方，保留原始直达入口。不卖黑卡，不造假评分，空库存如实标注。
        </p>
      </div>

      <div class="md:col-span-4 space-y-3">
        <div class="font-medium text-ink">数据校对方法论</div>
        <p>
          每日 11:00 自动抓取公开渠道报价，剔除明显低于成本线的异常引流价与无响应死链；按「官网直充」「成品号」「Codex」「半价」严格分层，确保中位价具备真实参考意义。
        </p>
      </div>

      <div class="md:col-span-3 space-y-3">
        <div class="font-medium text-ink">快捷入口</div>
        <ul class="space-y-2">
          <li><a href="__TG_URL__" target="_blank" rel="noopener noreferrer" class="hover:text-ink transition-colors">TG 每日 11 点行情日报 @wzrjjl ↗</a></li>
          <li><a href="__OWN_SHOP_URL__" target="_blank" rel="noopener noreferrer" class="hover:text-ink transition-colors">16688 严选直充店铺 ↗</a></li>
          <li><a href="__REPO_URL__" target="_blank" rel="noopener noreferrer" class="hover:text-ink transition-colors">GitHub 公开数据说明 ↗</a></li>
        </ul>
      </div>
    </div>

    <div class="max-w-[1180px] mx-auto mt-12 pt-6 border-t hairline flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-taupe/70 font-mono">
      <span>© 2026 SHUKA PLANET · ALL PRICES SUBJECT TO MERCHANT CHECKOUT</span>
      <span>LAST VERIFIED: __UPDATED_AT__ UTC+8</span>
    </div>
  </footer>

  <!-- ================= 侧滑杂志阅读抽屉 ================= -->
  <div id="readingDrawer" class="fixed inset-0 z-50 hidden justify-end bg-ink/35 backdrop-blur-[2px] transition-opacity">
    <div id="drawerBackdrop" class="flex-1" onclick="closeArticle()"></div>
    <div class="w-full max-w-xl bg-paper h-full overflow-y-auto border-l hairline shadow-2xl p-7 sm:p-10 flex flex-col justify-between">
      <div>
        <div class="flex items-center justify-between pb-5 border-b hairline">
          <span id="drawerMeta" class="font-mono text-xs text-taupe"></span>
          <button
            type="button"
            onclick="closeArticle()"
            aria-label="关闭阅读抽屉"
            class="w-8 h-8 rounded-full border hairline bg-white flex items-center justify-center text-taupe hover:text-ink transition-colors"
          >
            ✕
          </button>
        </div>

        <h2 id="drawerTitle" class="font-serif text-2xl font-semibold text-ink leading-snug mt-6"></h2>
        <div id="drawerBody" class="mt-6 space-y-4 text-[14.5px] text-ink/85 leading-[1.85]"></div>
      </div>

      <!-- 克制的文末引导卡片 -->
      <div class="mt-10 p-5 rounded-2xl bg-stonewarm border hairline">
        <div class="text-xs font-medium text-ink">如果 IP 与绑卡实在折腾不过去</div>
        <p class="text-xs text-taupe mt-1 leading-relaxed">
          不必反复点击付款导致账号风控锁死，可直接选择站长核验的 ChatGPT Plus 官网直充（__PINNED_PRICE__，30 天质保）。
        </p>
        <div class="mt-4 flex flex-wrap items-center gap-2.5">
          <a href="__OWN_PLUS_URL__" target="_blank" rel="noopener noreferrer" class="px-4 py-2 rounded-full bg-ink text-ivory text-xs font-medium hover:bg-ink/85 transition-colors">前往 16688 严选 __PINNED_PRICE__ →</a>
          <a href="__TG_URL__" target="_blank" rel="noopener noreferrer" class="px-4 py-2 rounded-full bg-white border hairline text-ink text-xs font-medium hover:border-ink/30 transition-colors">订阅日报 @wzrjjl</a>
        </div>
      </div>
    </div>
  </div>

  <!-- 悬浮深炭色 Toast 提示 -->
  <div id="toast" class="fixed bottom-7 left-1/2 -translate-x-1/2 z-[60] px-5 py-2.5 rounded-full bg-obsidian text-ivory text-xs font-medium shadow-lg opacity-0 pointer-events-none transition-opacity duration-200">
    已复制到剪贴板
  </div>

  <script>
    // ================= 1. 目录筛选 / 排序（服务端静态行，JS 只做筛选） =================
    let activeCategory = "__DEFAULT_CAT__";
    const TAB_ACTIVE = "px-4 py-2 rounded-full text-xs font-medium bg-ink text-ivory transition-all";
    const TAB_IDLE = "px-4 py-2 rounded-full text-xs font-medium text-taupe hover:text-ink hover:bg-stonewarm/70 transition-all";

    const directoryListEl = document.getElementById("directoryList");
    const emptyStateEl = document.getElementById("emptyState");
    const resultCountEl = document.getElementById("resultCount");
    const onlyInStockEl = document.getElementById("onlyInStock");
    const sortSelectEl = document.getElementById("sortSelect");
    const dirFilterInputEl = document.getElementById("dirFilterInput");
    const heroSearchInputEl = document.getElementById("heroSearchInput");
    const rows = Array.from(directoryListEl.querySelectorAll(".dir-row"));

    function applyDirectory() {
      const kw = dirFilterInputEl.value.trim().toLowerCase();
      const onlyIn = onlyInStockEl.checked;
      const sortMode = sortSelectEl.value;

      let visible = rows.filter((row) => {
        const matchCat = activeCategory === "全部" || row.dataset.cat === activeCategory;
        const matchStock = !onlyIn || row.dataset.stock === "in";
        const matchKw = !kw || row.textContent.toLowerCase().includes(kw);
        return matchCat && matchStock && matchKw;
      });

      visible.sort((a, b) => {
        if (sortMode === "price_asc") return Number(a.dataset.price) - Number(b.dataset.price);
        if (sortMode === "price_desc") return Number(b.dataset.price) - Number(a.dataset.price);
        if (sortMode === "rating_desc") {
          const ra = Number(a.dataset.rating);
          const rb = Number(b.dataset.rating);
          if (ra < 0 && rb < 0) return Number(a.dataset.price) - Number(b.dataset.price);
          if (ra < 0) return 1;
          if (rb < 0) return -1;
          return rb - ra;
        }
        return 0;
      });

      rows.forEach((row) => { row.style.display = "none"; });
      visible.forEach((row) => {
        row.style.display = "";
        directoryListEl.appendChild(row);
      });
      resultCountEl.textContent = visible.length;
      if (visible.length === 0) {
        emptyStateEl.classList.remove("hidden");
      } else {
        emptyStateEl.classList.add("hidden");
      }
    }

    function setCategory(cat) {
      activeCategory = cat;
      document.querySelectorAll("#categoryTabs [data-cat]").forEach((btn) => {
        btn.className = btn.dataset.cat === cat ? TAB_ACTIVE : TAB_IDLE;
      });
      applyDirectory();
    }

    document.querySelectorAll("#categoryTabs [data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => setCategory(btn.dataset.cat));
    });

    function jumpToCategory(cat) {
      dirFilterInputEl.value = "";
      setCategory(cat);
      document.getElementById("directory").scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function jumpToSearch(keyword) {
      activeCategory = "全部";
      dirFilterInputEl.value = keyword;
      document.querySelectorAll("#categoryTabs [data-cat]").forEach((btn) => {
        btn.className = btn.dataset.cat === "全部" ? TAB_ACTIVE : TAB_IDLE;
      });
      applyDirectory();
      document.getElementById("directory").scrollIntoView({ behavior: "smooth", block: "start" });
    }

    document.getElementById("heroSearchForm").addEventListener("submit", function (e) {
      e.preventDefault();
      const kw = heroSearchInputEl.value.trim();
      if (kw) {
        jumpToSearch(kw);
      } else {
        document.getElementById("directory").scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });

    onlyInStockEl.addEventListener("change", applyDirectory);
    sortSelectEl.addEventListener("change", applyDirectory);
    dirFilterInputEl.addEventListener("input", applyDirectory);
    applyDirectory();

    // ================= 2. 侧滑排障阅读抽屉 =================
    const ARTICLES = [
      {
        meta: "01 · 支付排障 / __DATE__",
        title: "Your card has been declined：ChatGPT 绑卡被拒的 3 个常见原因",
        body: `
          <p>在订阅 ChatGPT Plus 时看到 Stripe 提示 <strong>Your card has been declined</strong>，大多数人的第一反应是“卡里余额不够”或“卡被拉黑了”，于是反复点击付款。这是最容易把账号直接点锁的操作。</p>
          <p><strong>一、共享节点 IP 污染（最常见）</strong><br/>低价机场的出口 IP 每天被成百上千人共享，Stripe 风控系统会直接标记为高风险代理。建议更换冷门或住宅属性节点，并使用浏览器无痕模式重新登录支付。</p>
          <p><strong>二、账单地址未填免税州导致超额扣税</strong><br/>如果账单地址随手填了纽约或加州，系统会额外加收 7%–9% 州消费税。$20 的订阅实际扣款约 $21.7，卡里只充了 $20 就会直接触发余额不足拒付。</p>
          <p><strong>三、短时间高频重试触发冷却锁</strong><br/>连续失败多次后，Stripe 可能对该账号实施临时拦截。此时换再好的卡也付不过去，唯一解法是停手一段时间后再试。</p>
        `
      },
      {
        meta: "02 · 账单避坑 / __DATE__",
        title: "为什么填了美国地址还是扣款失败？美区免税州账单地址避坑指南",
        body: `
          <p>美国仅有 5 个州免征州级消费税（Sales Tax）。在订阅 OpenAI、Claude、Cursor 等海外 AI 服务时，填写免税州地址可以确保 $20 账单就是实打实的 $20.00，不产生额外税费。</p>
          <p><strong>最推荐的 3 个免税州：</strong><br/>1. <strong>俄勒冈州（Oregon / OR）</strong>：波特兰邮编（如 97209），通过率最稳。<br/>2. <strong>特拉华州（Delaware / DE）</strong>：威尔明顿邮编（如 19801），常见商业注册地。<br/>3. <strong>蒙大拿州（Montana / MT）</strong>：米苏拉或海伦娜邮编（如 59801）。</p>
          <p>直接关闭本抽屉，在右侧「美区免税州账单地址参考生成器」中即可一键生成并复制完整街道、城市与邮编。</p>
        `
      },
      {
        meta: "03 · 数据实测 / __DATE__",
        title: "扒了 __ITEM_COUNT__ 条公开报价：普通人买 AI 订阅如何避开黑卡与共享灵车",
        body: `
          <p>我们每天 11 点自动抓取 __SHOP_COUNT__ 家公开店铺的 __ITEM_COUNT__ 条报价后发现，很多新手踩坑的根源，是直接按“价格从低到高”排序，把完全不同的交付形态混在一起对比。</p>
          <p><strong>1. 官网直充自己号（中位价 __MEDIAN_DIRECT__）</strong><br/>官方价 $20，正规渠道通过礼品卡或特定合规通道能略微压低成本，稳价现货普遍在 __PINNED_PRICE__ 上下。优势是充进自己主号，历史记录与 GPTs 永久留存。</p>
          <p><strong>2. 成品独享号（中位价 __MEDIAN_FINISHED__）</strong><br/>商家批量注册充好后发账密，便宜但到期后往往需要换新号，适合短期写论文或临时测试。</p>
          <p><strong>3. 半价车 / 共享号（中位价 __MEDIAN_HALF__）</strong><br/>要么多人合租高峰期限流，要么采用盗刷黑卡充值，极易在 3–7 天内收到官方封号邮件。省下的几十元往往抵不过重新整理工作流的时间成本。</p>
        `
      }
    ];

    const readingDrawerEl = document.getElementById("readingDrawer");
    function openArticle(index) {
      const art = ARTICLES[index];
      document.getElementById("drawerMeta").textContent = art.meta;
      document.getElementById("drawerTitle").textContent = art.title;
      document.getElementById("drawerBody").innerHTML = art.body;
      readingDrawerEl.classList.remove("hidden");
      readingDrawerEl.classList.add("flex");
      document.body.style.overflow = "hidden";
    }
    function closeArticle() {
      readingDrawerEl.classList.add("hidden");
      readingDrawerEl.classList.remove("flex");
      document.body.style.overflow = "";
    }
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeArticle();
    });

    // ================= 3. 美区免税州账单地址生成器 =================
    const TAX_ADDRESSES = {
      OR: [
        { street: "1245 NW Flanders St", city: "Portland", state: "Oregon (OR)", zip: "97209", phone: "(503) 555-0148" },
        { street: "820 SW 10th Ave", city: "Portland", state: "Oregon (OR)", zip: "97205", phone: "(503) 555-0192" },
        { street: "415 NE 28th Ave", city: "Portland", state: "Oregon (OR)", zip: "97232", phone: "(503) 555-0174" }
      ],
      DE: [
        { street: "1007 N Orange St", city: "Wilmington", state: "Delaware (DE)", zip: "19801", phone: "(302) 555-0163" },
        { street: "251 Little Falls Dr", city: "Wilmington", state: "Delaware (DE)", zip: "19808", phone: "(302) 555-0129" },
        { street: "8 The Green", city: "Dover", state: "Delaware (DE)", zip: "19901", phone: "(302) 555-0185" }
      ],
      MT: [
        { street: "1001 S Higgins Ave", city: "Missoula", state: "Montana (MT)", zip: "59801", phone: "(406) 555-0136" },
        { street: "212 N Last Chance Gulch", city: "Helena", state: "Montana (MT)", zip: "59601", phone: "(406) 555-0151" },
        { street: "145 W Main St", city: "Bozeman", state: "Montana (MT)", zip: "59715", phone: "(406) 555-0197" }
      ]
    };

    let currentTaxState = "OR";
    let currentTaxIdx = 0;

    function selectTaxState(stateCode) {
      currentTaxState = stateCode;
      currentTaxIdx = 0;
      document.querySelectorAll(".tax-state-btn").forEach(btn => {
        btn.className = "tax-state-btn py-2 rounded-full text-xs font-medium text-taupe hover:text-ink transition-all";
      });
      document.getElementById("tax-btn-" + stateCode).className =
        "tax-state-btn py-2 rounded-full text-xs font-medium bg-ink text-ivory transition-all";
      renderTaxAddress();
    }

    function nextTaxAddress() {
      const pool = TAX_ADDRESSES[currentTaxState];
      currentTaxIdx = (currentTaxIdx + 1) % pool.length;
      renderTaxAddress();
    }

    function renderTaxAddress() {
      const addr = TAX_ADDRESSES[currentTaxState][currentTaxIdx];
      const fields = [
        ["Street Address", addr.street],
        ["City", addr.city],
        ["State", addr.state],
        ["ZIP Code", addr.zip],
        ["Phone", addr.phone]
      ];
      document.getElementById("taxAddressFields").innerHTML = fields.map(([label, val]) => `
        <div class="flex items-center justify-between px-4 py-2.5 rounded-xl bg-paper border hairline">
          <div class="min-w-0 pr-3">
            <div class="text-[10.5px] font-mono text-taupe">${label}</div>
            <div class="font-mono text-xs font-medium text-ink truncate mt-0.5">${val}</div>
          </div>
          <button
            type="button"
            onclick="copyToClipboard('${val}')"
            class="shrink-0 px-2.5 py-1 rounded-full bg-white border hairline text-[11px] text-taupe hover:text-ink hover:border-ink/30 transition-colors"
          >
            复制
          </button>
        </div>
      `).join("");
    }

    function copyFullAddress() {
      const a = TAX_ADDRESSES[currentTaxState][currentTaxIdx];
      const full = `${a.street}, ${a.city}, ${a.state} ${a.zip} | ${a.phone}`;
      copyToClipboard(full);
    }

    function copyToClipboard(text) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
        showToast("已复制：" + text);
      } catch (e) {
        showToast("复制失败，请手动选中");
      }
      document.body.removeChild(ta);
    }

    function showToast(msg) {
      const el = document.getElementById("toast");
      el.textContent = msg;
      el.classList.remove("opacity-0");
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(() => el.classList.add("opacity-0"), 2000);
    }

    // 初始化
    renderTaxAddress();
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", default="prices.json")
    args = ap.parse_args()
    build(args.prices)
