#!/usr/bin/env python3
"""比价站静态化构建 v4 (2026-12-09 晚)。

模板:用户贴来的 Gemini Canvas 定稿 template_v2.html
(全季/亚朵暖白 + 小米黑金 + 6 大厂矩阵 + 成本计算器 + 5 州地址生成器 + 3 篇排障速查)。
本脚本只做数据接线,绝不动样式:
- 读 prices.json,按 v3 同款分类归一,套用严选过滤(5 条红线)后注入 PRICES_DATA;
- 动态数字(扫描数/展示数/直充中位价/最后更新/成品号最低有货价)全部由数据算出,不写死;
- 链接:自营 Plus 用商品直达页、TG 频道;未接入的联盟槽位显示"即将接入",不放死链;
- Tailwind 本地编译(assets/tailwind-v4.css),不用 CDN 与 Google 字体。
  改模板后须重跑: npx tailwindcss -c ./tailwind-v4.config.js -i ./src/input-v4.css -o ./assets/tailwind-v4.css --minify
  再 python3 build_static.py,否则新 class 不生效。
  (backdrop-blur-xs 不是 Tailwind v3.4 的类,构建时往模板 <style> 里补 3 行,效果与原设计一致。)

数据铁律(与 v3 一致,新增):
- 评分:当前抓取 116 条 score 全为空,红线 3(无评分/低于 4.5 隐藏)无法执行——
  照做会把全站清空,因此本版暂不执行红线 3,待抓到评分数再启用;绝不编造评分。
- 库存:红线 2(连续 3 天"库存未知"踢出)须 3 天历史;历史从本版开始记录
  (stock_history.jsonl),未满 3 天不执行、不瞎踢。
- 6 大厂矩阵里 Cursor/Gemini/Perplexity 无抓取报价,不得编造"参考价":
  Cursor 标"暂无自营现货",Gemini 标店内在售价(2026-12-09 晚后台实查 ¥146)。
- 排障卡片里无来源的百分比(如 90%)一律删掉/软化。
- TG 老客续费 ¥119 沿用用户贴来的设计(¥122 立减 ¥3),金额本身尚未经用户确认,
  改价只改 PINNED_RENEWAL 一处。

由 fetch_prices.py 在写完 prices.json 后自动触发: build_static.build(args.out)。
"""
import html
import json
import os
import re
import statistics
from datetime import datetime, timezone, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
SITE_URL = "https://xwdeshenghuo.github.io/ai-subscription-price-compare/"
REPO_URL = "https://github.com/xwdeshenghuo/ai-subscription-price-compare"
# Plus ¥122 商品直达页:2026-12-09 经 CardNav 店铺页核实收录
OWN_PLUS_URL = "https://www.16688.com.cn/goods/G25645664"
OWN_SHOP_URL = "https://www.16688.com.cn/shop/S833876"
TG_CHANNEL_URL = "https://t.me/wzrjjl"
UMAMI_WEBSITE_ID = ""  # Umami Cloud 免费版 Website ID;留空则不注入统计脚本
PINNED_RENEWAL = 119  # TG 老客续费价,沿用用户贴来的设计(¥122-¥3);金额未确认,改这里
CST = timezone(timedelta(hours=8))

CATEGORY_ORDER = ["直充", "成品号", "Codex", "半价", "其他", "未分类"]
DISPLAY_LABEL = {
    "直充": "官网直充",
    "成品号": "成品号",
    "Codex": "Codex",
    "半价": "半价/车位",
    "其他": "其他",
    "未分类": "未分类",
}
# v4 模板只有 4 个比价 Tab:直充/成品号/Cursor-其他/全部
TEMPLATE_TABS = ["直充", "成品号", "Cursor/其他", "全部"]
# 红线 4 禁入直充的标题词
DIRTY_WORDS = ("拼车", "共享", "质保1天", "不退不换")
# 君子风文案(2026-12-09 第 66 轮,用户否了"拒绝上千家杂牌站"火药味版,改体面话;三版中取高段位体面派)
GENTLEMAN_LINE = "精选优质渠道与实时行情对照 · 以稳定可用与清晰透明为基准，助你少走弯路、稳妥决策"


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def normalize_category(variant):
    """CardNav 原始分类极碎(约 90 种),归一为 6 类(与 v3 同款)。"""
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


def template_category(cat):
    if cat == "直充":
        return "直充"
    if cat == "成品号":
        return "成品号"
    return "Cursor/其他"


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


def load_blacklist():
    p = os.path.join(BASE, "blacklist.json")
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return [s.lower() for s in d.get("shops", [])], [s.lower() for s in d.get("titles", [])]
    except (OSError, ValueError):
        return [], []


def record_stock_history(items, date_str):
    """把今日库存快照追加进 stock_history.jsonl,供红线 2(连续 3 天库存未知)以后执行。"""
    p = os.path.join(BASE, "stock_history.jsonl")
    lines = []
    for it in items:
        key = "%s|%s" % (it.get("shop") or "", it.get("title") or "")
        sk, _ = own_stock(it) if is_own(it) else parse_stock(it.get("stock"))
        lines.append(json.dumps({"date": date_str, "key": key, "stock": sk}, ensure_ascii=False))
    with open(p, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(lines)


def load_stock_history():
    """返回 {key: {date: stock}}。"""
    p = os.path.join(BASE, "stock_history.jsonl")
    hist = {}
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                hist.setdefault(r.get("key", ""), {})[r.get("date", "")] = r.get("stock")
    except OSError:
        pass
    return hist


def whitelist_filter(items, date_str):
    """严选过滤(5 条红线)。返回 (kept, log_lines)。
    红线 2、3 因数据不足本版暂不执行,见文件头数据铁律,日志里如实写明。"""
    log = []
    bl_shops, bl_titles = load_blacklist()
    hist = load_stock_history()
    hist_dates = sorted({d for m in hist.values() for d in m})
    kept = []
    n_rule1 = n_rule4 = n_rule5 = n_out = n_noprice = 0
    for it in items:
        shop = (it.get("shop") or "").lower()
        title = (it.get("title") or "")
        price = it.get("price")
        if price is None:
            n_noprice += 1
            continue
        # 红线 5:黑名单一票否决
        if any(b and b in shop for b in bl_shops) or any(b and b in title.lower() for b in bl_titles):
            n_rule5 += 1
            log.append("  [红线5-拉黑] %s | %s" % (it.get("shop"), title[:40]))
            continue
        cat = normalize_category(it.get("variant"))
        # 红线 1:标称直充但报价低于 ¥100,一律踢出(黑卡/低价区代充/拼车号)
        if cat == "直充" and float(price) < 100:
            n_rule1 += 1
            log.append("  [红线1-低价直充] ¥%g | %s | %s" % (price, it.get("shop"), title[:40]))
            continue
        # 红线 4:标题带拼车/共享/质保1天/不退不换,严禁混入直充
        if cat == "直充" and any(w in title for w in DIRTY_WORDS):
            n_rule4 += 1
            it = dict(it)
            it["_reclass"] = "成品号" if any(w in title for w in ("拼车", "共享")) else "其他"
            log.append("  [红线4-改类] %s -> %s | %s" % (cat, it["_reclass"], title[:40]))
        # 缺货直接踢出(抓数层已剔,这里是双保险)
        sk, _ = own_stock(it) if is_own(it) else parse_stock(it.get("stock"))
        if sk == "out":
            n_out += 1
            continue
        kept.append(it)
    # 红线 2:连续 3 天库存未知才踢出——历史未满 3 天不执行
    if len(hist_dates) >= 3:
        last3 = hist_dates[-3:]
        before = len(kept)
        kept2 = []
        for it in kept:
            key = "%s|%s" % (it.get("shop") or "", it.get("title") or "")
            m = hist.get(key, {})
            if all(m.get(d) == "unknown" for d in last3):
                log.append("  [红线2-3天未知] %s | %s" % (it.get("shop"), (it.get("title") or "")[:40]))
                continue
            kept2.append(it)
        kept = kept2
        log.append("红线2:已执行,3 天(%s)库存未知踢出 %d 条" % ("~".join([last3[0], last3[-1]]), before - len(kept)))
    else:
        log.append("红线2:未执行——库存历史仅 %d 天(%s),满 3 天后自动执行" % (len(hist_dates), hist_dates[-1] if hist_dates else "无"))
    # 红线 3:全站 score 全空,执行即清空,暂不执行
    n_scored = sum(1 for it in items if it.get("score") is not None)
    log.append("红线3:未执行——%d 条里有评分的仅 %d 条,执行会清空全站;待抓到评分数再启用" % (len(items), n_scored))
    log.append("过滤汇总:原始 %d 条 → 展示 %d 条(红线1踢 %d,红线4改类 %d,红线5踢 %d,缺货踢 %d,无价踢 %d)"
               % (len(items), len(kept), n_rule1, n_rule4, n_rule5, n_out, n_noprice))
    return kept, log


def must_replace(page, old, new, what):
    if old not in page:
        raise ValueError("模板里找不到待替换内容[%s]: %r" % (what, old[:60]))
    return page.replace(old, new, 1)


def build(prices_path="prices.json", out_html="index.html", out_sitemap="sitemap.xml"):
    prices_path = os.path.join(BASE, prices_path) if not os.path.isabs(prices_path) else prices_path
    out_html = os.path.join(BASE, out_html) if not os.path.isabs(out_html) else out_html
    out_sitemap = os.path.join(BASE, out_sitemap) if not os.path.isabs(out_sitemap) else out_sitemap
    tpl_path = os.path.join(BASE, "template_v2.html")
    with open(prices_path, encoding="utf-8") as f:
        data = json.load(f)
    items = data["items"]
    meta = data.get("meta", {})
    fetched_at = meta.get("fetched_at") or ""
    try:
        date_str = datetime.fromisoformat(fetched_at).strftime("%Y-%m-%d")
    except ValueError:
        date_str = datetime.now(CST).strftime("%Y-%m-%d")
    crawled = meta.get("crawled")
    scanned_shops = len({it.get("shop") for it in items})

    # 1) 先记今日库存历史,再过滤(红线 2 用的是今天之前的历史 + 今天刚记的)
    record_stock_history(items, date_str)
    kept, flog = whitelist_filter(items, date_str)

    # 2) 分类统计(过滤后)与中位价
    def median_of(cat):
        ps = [float(it["price"]) for it in kept
              if normalize_category(it.get("variant")) == cat and it.get("price") is not None]
        return statistics.median(ps) if ps else None

    med_direct = median_of("直充")
    med_direct_str = "¥%.2f" % med_direct if med_direct is not None else "—"
    # 成品号最低有货价(旗舰卡"¥68 独立成品号"按钮动态价)
    fin_in = [float(it["price"]) for it in kept
              if normalize_category(it.get("variant")) == "成品号"
              and it.get("price") is not None
              and (own_stock(it) if is_own(it) else parse_stock(it.get("stock")))[0] == "in"]
    fin_min = min(fin_in) if fin_in else None

    # 3) 生成 PRICES_DATA(模板分类:直充/成品号/Cursor-其他)
    rows = []
    for it in sorted(kept, key=lambda x: (x.get("price") is None, x.get("price") or 0)):
        cat = it.get("_reclass") or normalize_category(it.get("variant"))
        own = is_own(it)
        sk, sk_txt = own_stock(it) if own else parse_stock(it.get("stock"))
        url = it.get("url") or ""
        if own and "16688" in (it.get("shop") or "") and "Plus" in (it.get("title") or ""):
            url = OWN_PLUS_URL
        score = it.get("score")
        rows.append({
            "category": template_category(cat),
            "title": it.get("title") or "",
            "shop": it.get("shop") or "",
            "isOwn": bool(own),
            "price": float(it["price"]),
            "stock": sk,
            "stockText": sk_txt,
            "rating": (float(score) if score is not None else None),
            "url": url,
        })
    js_lines = []
    for r in rows:
        js_lines.append("      " + json.dumps(r, ensure_ascii=False).replace("</", "<\\/"))
    prices_js = "[\n" + ",\n".join(js_lines) + "\n    ]"

    # 4) 读模板,做替换(只接数据,不动样式)
    with open(tpl_path, encoding="utf-8") as f:
        page = f.read()

    # 4a) Tailwind CDN + Google 字体 -> 本地编译 CSS(保留 <style> 原样)
    cdn_start = page.index('<script src="https://cdn.tailwindcss.com"></script>')
    style_idx = page.index("  <style>", cdn_start)
    page = page[:cdn_start] + '<link rel="stylesheet" href="assets/tailwind-v4.css" />\n' + page[style_idx:]
    # backdrop-blur-xs 不是 Tailwind v3.4 的类,补 3 行进 <style>,效果与原设计一致
    page = must_replace(
        page,
        "    .tabular-nums {\n      font-variant-numeric: tabular-nums;\n    }",
        "    .tabular-nums {\n      font-variant-numeric: tabular-nums;\n    }\n"
        "    .backdrop-blur-xs { backdrop-filter: blur(2px); -webkit-backdrop-filter: blur(2px); }",
        "补 backdrop-blur-xs")

    # 4b) PRICES_DATA(按标记切片替换,不用正则,避免标题里的 ] 干扰)
    ds = page.index("const PRICES_DATA = [")
    arr_start = page.index("[", ds)
    de = page.index("// === MUSE_PRICES_DATA_END ===", arr_start)
    arr_end = page.rindex("];", ds, de) + 1  # 数组结尾的 ]
    page = page[:arr_start] + prices_js + page[arr_end:]

    # 4c) 自营 Plus 链接:店铺页 -> 商品直达页(先做,后做的 Gemini 卡片会重新引入店铺页链接)
    page = page.replace("https://16688.com/shop/S833876", OWN_PLUS_URL)

    # 4d) 最后更新日期
    page = must_replace(page, "2026-12-09 实时在线", "%s 实时在线" % date_str, "更新日期")

    # 4e) 比价区副标题:君子风文案 + 真实扫描/展示数 + 直充中位价
    old_sub = "默认展示「直充」分类，拒绝拿 60 元低价车混淆视听。每日 11:00 自动抓取，空评分按评分排序时自动沉底。"
    new_sub = ("%s。今日扫描全网 %s 条公开报价，严选展示 %d 条（直充中位价 %s）· 每日 11:00 自动校对。"
               % (GENTLEMAN_LINE, crawled if crawled else len(items), len(rows), med_direct_str))
    page = must_replace(page, old_sub, new_sub, "比价副标题")

    # 4f) 旗舰卡成品号按钮:动态最低有货价
    if fin_min is not None:
        page = must_replace(page, "¥68 独立成品号", "¥%g 独立成品号" % fin_min, "成品号按钮价")
    else:
        page = must_replace(page, "¥68 独立成品号", "看成品号 →", "成品号按钮价(无有货)")

    # 4g) Cursor 卡:未核实的"比价参考 ¥128起" -> 暂无自营现货
    page = must_replace(page, "比价参考 ¥128起", "暂无自营现货", "Cursor 参考价")

    # 4h) Gemini 卡:未核实的"直充参考 ¥139起" -> 店内在售 ¥146(12-09 晚后台实查),按钮改去店内查看
    g_start = page.index("Gemini AI Pro")
    g_end = page.index("Perplexity Pro", g_start)
    g_slice = page[g_start:g_end]
    g_slice = must_replace(g_slice, "直充参考 ¥139起", "店内在售 ¥146", "Gemini 参考价")
    old_btn = ('            <button\n              type="button"\n'
               '              onclick="jumpToCompareTab(\'Cursor/其他\')"\n'
               '              class="py-2 px-3.5 rounded-xl bg-paper border border-line text-ink text-xs font-semibold hover:bg-obsidian hover:text-white hover:border-obsidian transition-colors"\n'
               '            >\n              查看方案 →\n            </button>')
    new_btn = ('            <a\n              href="%s"\n'
               '              target="_blank"\n              rel="noopener noreferrer"\n'
               '              class="py-2 px-3.5 rounded-xl bg-paper border border-line text-ink text-xs font-semibold hover:bg-obsidian hover:text-white hover:border-obsidian transition-colors"\n'
               '            >\n              去店内查看 →\n            </a>' % OWN_SHOP_URL)
    g_slice = must_replace(g_slice, old_btn, new_btn, "Gemini 按钮")
    page = page[:g_start] + g_slice + page[g_end:]

    # 4i) 排障卡片:删无来源的 90%
    page = must_replace(
        page,
        "90% 并非余额不足，而是共享节点 IP 污染或高频重试触发冷却锁。点击看 3 步解法 →",
        "不一定是余额不足，共享节点 IP 污染或高频重试也常触发拒付。点击看 3 步解法 →",
        "排障 90%")

    # 4j) 出海基建:未接入的联盟槽位(#affiliate-*) -> 即将接入,不放死链
    for ph in ("#affiliate-card-1", "#affiliate-card-2", "#affiliate-ip-1", "#affiliate-sms-1"):
        page = must_replace(page, 'url: "%s"' % ph, "url: null", "基建占位链接 %s" % ph)
    old_link = ('          <div class="mt-4 pt-3 border-t border-line flex justify-end">\n'
                '            <a href="${item.url}" target="_blank" rel="noopener noreferrer" class="text-xs font-semibold text-ink hover:text-emeraldbrand transition-colors">\n'
                '              前往配置 ↗\n'
                '            </a>\n'
                '          </div>')
    new_link = ('          <div class="mt-4 pt-3 border-t border-line flex justify-end">\n'
                '            ${item.url ? `<a href="${item.url}" target="_blank" rel="noopener noreferrer" class="text-xs font-semibold text-ink hover:text-emeraldbrand transition-colors">前往配置 ↗</a>` : `<span class="text-xs font-medium text-muted">即将接入</span>`}\n'
                '          </div>')
    page = must_replace(page, old_link, new_link, "基建渲染")

    # 4k) Umami(有 ID 才注入)
    if UMAMI_WEBSITE_ID:
        page = must_replace(
            page, "</head>",
            '  <script defer src="https://cloud.umami.is/script.js" '
            'data-website-id="%s"></script>\n</head>' % UMAMI_WEBSITE_ID, "Umami")

    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)

    # 5) sitemap
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               '  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>daily</changefreq>'
               '<priority>1.0</priority></url>\n</urlset>\n' % (SITE_URL, date_str))
    with open(out_sitemap, "w", encoding="utf-8") as f:
        f.write(sitemap)

    print("=== v4 build 完成 ===")
    print("抓取: %s 条 / %d 家店(fetched_at %s)" % (crawled if crawled else len(items), scanned_shops, fetched_at))
    for line in flog:
        print(line)
    print("展示: %d 条(直充 %d / 成品号 %d / Cursor-其他 %d)"
          % (len(rows),
             sum(1 for r in rows if r["category"] == "直充"),
             sum(1 for r in rows if r["category"] == "成品号"),
             sum(1 for r in rows if r["category"] == "Cursor/其他")))
    print("直充中位价(过滤后): %s | 成品号最低有货价: %s"
          % (med_direct_str, ("¥%g" % fin_min) if fin_min is not None else "无"))
    print("自营行: %s" % [("%s ¥%g" % (r["shop"], r["price"])) for r in rows if r["isOwn"]])
    print("写出: %s (%d 字节) / %s" % (out_html, os.path.getsize(out_html), out_sitemap))
    return {"displayed": len(rows), "median_direct": med_direct, "fin_min": fin_min}


if __name__ == "__main__":
    build()
