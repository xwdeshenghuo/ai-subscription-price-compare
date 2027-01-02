#!/usr/bin/env python3
"""比价站静态化构建 v4 (2026-12-09 晚)。

模板:用户贴来的 Gemini Canvas 定稿 template_v2.html
(全季/亚朵暖白 + 小米黑金 + 6 大厂矩阵 + 成本计算器 + 账单地址核对清单 + 3 篇排障速查)。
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
  Cursor 标"暂无自营现货",Gemini 标店内在售价(2026-12-14 PriceAI供货关联实查 ¥117)。
- 排障卡片里无来源的百分比(如 90%)一律删掉/软化。
- TG 老客续费 ¥119 沿用用户贴来的设计(¥122 立减 ¥3),金额本身尚未经用户确认,
  改价只改 PINNED_RENEWAL 一处。

2026-12-11 收尾(双审计终裁):
- 比价行静态化:构建把全部展示行直接写进 index.html 的 <tbody>(价格升序),
  Tab 按钮与计数同步静态输出;JS 按默认(直充)重渲染。静态行与 JS 行同款式,
  构建守卫校验行数一致。
- 模式标注:每行一个 mode(直充带质保/裸低价),只按标题是否写明质保判定,
  不编造、不核实第三方质保;静态行与 PRICES_DATA 共用同一规则。
- 六大厂矩阵顺序(模板内重排):Plus(有货有内容)→Gemini(店内在售 ¥117)→
  Claude(有防封自检内容、无货)→Cursor→Perplexity→SuperGrok(均无货无内容)。
- 质保口径:只写流程、不编处理时限(2026-12-11 commit 63ce3be 已定),本站不改动。

由 fetch_prices.py 在写完 prices.json 后自动触发: build_static.build(args.out)。

博客模块(Gemini 第 65 轮指令,2026-12-10 上线):
- posts/*.md(顶部 frontmatter:title/date/category/excerpt)为源,构建生成
  posts/<slug>/index.html 文章页 + posts/index.html 列表页,URL 写进 sitemap.xml。
- 构建与比价构建互相独立:build() 里顺带调 build_blog(),每日抓数重建 index.html 时
  博客页一起重建,不丢失;也可单独跑 python3 -c "import build_static; build_static.build_blog()"。
- 转换器为轻量手写(md_to_html),只支持标题/段落/列表/加粗/行内代码/代码块/链接/分割线,
  不装重型依赖;文章页套用 v4 视觉(暖白底/宋体标题/墨色/翡翠绿,本地 tailwind-v4.css)。
- tailwind-v4.config.js 的 content 须同时扫 template_v2.html 与本文件,否则博客页用的
  class 编译不进 assets/tailwind-v4.css。
"""
import html
import json
import os
import pathlib
import re
import statistics
from datetime import datetime, timezone, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
SITE_URL = "https://shukaplanet.com/"
REPO_URL = "https://github.com/xwdeshenghuo/ai-subscription-price-compare"
# Plus ¥122 商品直达页:2026-12-09 经 CardNav 店铺页核实收录
OWN_PLUS_URL = "https://www.16688.com.cn/goods/G36650209"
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


def mode_of(cat, title):
    """模式标注(2026-12-11 终裁):只分两种,依据全部来自报价标题本身,不编造。
    直充带质保 = 分类是直充且商家标题写明质保(自营 Plus 标题含"质保30天",同规则命中);
    裸低价 = 其余全部(成品号/半价/Codex/其他,以及标题未写质保的直充)。
    "带质保"只是商家标题的说法,以商家下单页为准,本站不核实第三方质保。"""
    if cat == "直充" and "质保" in (title or ""):
        return "直充带质保"
    return "裸低价"


def mode_badge_html(mode):
    """模式徽章:与模板 JS modeBadge() 同款式,静态行与 JS 渲染共用。"""
    if mode == "直充带质保":
        return ('<span class="ml-1 px-2 py-0.5 rounded-md bg-emerald-50 text-emeraldbrand '
                'border border-emerald-200/70 text-[11px] font-medium whitespace-nowrap">直充带质保</span>')
    return ('<span class="ml-1 px-2 py-0.5 rounded-md bg-paper border border-line '
            'text-[11px] text-muted font-medium whitespace-nowrap">裸低价</span>')


def row_html_table(r):
    """一条静态报价行:与模板 JS renderCompareList 表格视图逐字一致(同 class、同徽章、同顺序),
    保证 JS 接管重渲染时无视觉跳变。标题/商家做 HTML 转义(JS 侧直接插值,DOM 结果一致)。"""
    own_badge = ('<span class="ml-1.5 px-1.5 py-0.5 rounded bg-emerald-50 text-emeraldbrand '
                 'border border-emerald-200 text-[10px] font-semibold">自营</span>') if r["isOwn"] else ""
    if r["stock"] == "in":
        stock_badge = ('<span class="inline-block px-2 py-0.5 rounded-full bg-emerald-50 text-emeraldbrand '
                       'text-[11px] font-medium whitespace-nowrap">%s</span>' % esc(r["stockText"]))
    else:
        stock_badge = ('<span class="inline-block px-2 py-0.5 rounded-full bg-paper text-muted '
                       'text-[11px] font-medium whitespace-nowrap">%s</span>' % esc(r["stockText"]))
    rating = r["rating"]
    rating_str = ('<span class="font-medium text-ink tabular-nums">%.1f</span>' % rating) if rating is not None else '<span class="text-muted/60">—</span>'
    return (
        '\n            <tr class="hover:bg-paper/70 transition-colors">\n'
        '              <td class="py-3.5 px-4 whitespace-nowrap"><span class="px-2 py-0.5 rounded-md bg-paper border border-line text-[11px] text-muted">%s</span>%s</td>\n'
        '              <td class="py-3.5 px-4 font-medium text-ink">%s</td>\n'
        '              <td class="py-3.5 px-4 whitespace-nowrap text-muted text-xs">%s%s</td>\n'
        '              <td class="py-3.5 px-4 whitespace-nowrap text-right font-bold text-ink tabular-nums">¥%.2f</td>\n'
        '              <td class="py-3.5 px-4 whitespace-nowrap text-center">%s</td>\n'
        '              <td class="py-3.5 px-4 whitespace-nowrap text-center">%s</td>\n'
        '              <td class="py-3.5 px-4 whitespace-nowrap text-right">\n'
        '                <a href="%s" target="_blank" rel="noopener noreferrer nofollow" class="inline-block px-3 py-1.5 rounded-lg border border-line bg-white text-xs font-medium text-ink hover:bg-obsidian hover:text-white hover:border-obsidian transition-colors">查看商家 ↗</a>\n'
        '              </td>\n'
        '            </tr>'
        % (esc(r["category"]), mode_badge_html(r["mode"]), esc(r["title"]), esc(r["shop"]), own_badge,
           r["price"], stock_badge, rating_str, esc(r["url"]))
    )


def tabs_html_static(counts):
    """静态 Tab 按钮:与模板 JS renderCompareTabs 同款式同计数。
    静态页直接展示全部行,故默认激活"全部";JS 在 body 末尾同步执行、首屏绘制前
    按默认(直充)重渲染,无可见跳变。"""
    out = []
    for tab in TEMPLATE_TABS:
        cls = ("px-3.5 py-1.5 rounded-full text-xs font-medium bg-obsidian text-white transition-colors"
               if tab == "全部" else
               "px-3.5 py-1.5 rounded-full text-xs font-medium bg-white border border-line text-muted hover:text-ink transition-colors")
        out.append('<button type="button" onclick="setCompareTab(\'%s\')" class="%s">%s <span class="opacity-70 ml-0.5 tabular-nums">%d</span></button>'
                   % (tab, cls, tab, counts[tab]))
    return "\n          ".join(out)


def parse_stock(stock):
    """返回 (key, 显示文案)。空库存绝不默认当有货。"""
    s = str(stock if stock is not None else "").strip()
    if not s:
        return ("unknown", "库存未知")
    if "缺货" in s or "售罄" in s or "无货" in s:
        return ("out", "缺货")
    if s in ("库存很多", "库存一般", "库存低", "库存充足"):
        return ("in", s)
    if re.fullmatch(r"余\s*\d+(?:\s*件)?", s):
        n = int(re.search(r"\d+", s)[0])
        return ("in", f"余 {n}") if n else ("out", "缺货")
    if s in ("有货", "现货", "充足"):
        return ("in", "有货")
    try:
        n = float(s)
        if n >= 0 and n.is_integer():
            return ("in", "余 %d" % int(n)) if n > 0 else ("out", "缺货")
    except ValueError:
        pass
    return ("unknown", "待确认")


def is_own(item):
    return item.get("source") == "tracker" or "数卡星球" in (item.get("shop") or "")


def own_stock(item, date_str=None):
    """Dated public listing observations are not live checkout verification."""
    if item.get("stock_checked_at"):
        if date_str and item["stock_checked_at"][:10] == date_str[:10]:
            return parse_stock(item.get("stock"))
        return ("unknown", "库存待核实")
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
    """把今日库存快照追加进 stock_history.jsonl,供红线 2(连续 3 天库存未知)以后执行。
    同日重跑以最新采集为准替换当日记录(修复解析故障后旧未知记录不得残留)。"""
    p = os.path.join(BASE, "stock_history.jsonl")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            kept_lines = [ln for ln in f if ln.strip()
                          and json.loads(ln).get("date") != date_str]
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(kept_lines)
    lines = []
    for it in items:
        key = "%s|%s" % (it.get("shop") or "", it.get("title") or "")
        sk, _ = own_stock(it, date_str) if is_own(it) else parse_stock(it.get("stock"))
        lines.append(json.dumps({"date": date_str, "key": key, "stock": sk}, ensure_ascii=False))
    with open(p, "a", encoding="utf-8", newline="\n") as f:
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


def whitelist_filter(items, date_str, return_stats=False):
    """严选过滤(5 条红线)。返回 (kept, log_lines); return_stats=True 时返回 (kept, log_lines, stats)。
    红线 2、3 因数据不足本版暂不执行,见文件头数据铁律,日志里如实写明。"""
    log = []
    bl_shops, bl_titles = load_blacklist()
    hist = load_stock_history()
    hist_dates = sorted({d for m in hist.values() for d in m if d <= date_str})
    kept = []
    n_rule1 = n_rule2 = n_rule4 = n_rule5 = n_out = n_noprice = 0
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
        sk, _ = own_stock(it, date_str) if is_own(it) else parse_stock(it.get("stock"))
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
            # 今日库存已确知有货的不踢:历史未知可能源于解析故障,不是商家问题
            cur_sk, _ = parse_stock(it.get("stock"))
            # 独立站快照库存未知是常态且有 48 小时新鲜度门(见 fetch_prices),
            # 不按日更爬取的连续未知规则踢出,页面如实显示库存未知。
            if (not is_own(it) and it.get("source") != "independent"
                    and cur_sk == "unknown" and all(m.get(d) == "unknown" for d in last3)):
                log.append("  [红线2-3天未知] %s | %s" % (it.get("shop"), (it.get("title") or "")[:40]))
                continue
            kept2.append(it)
        kept = kept2
        n_rule2 = before - len(kept)
        log.append("红线2:已执行,3 天(%s)库存未知踢出 %d 条" % ("~".join([last3[0], last3[-1]]), n_rule2))
    else:
        log.append("红线2:未执行——库存历史仅 %d 天(%s),满 3 天后自动执行" % (len(hist_dates), hist_dates[-1] if hist_dates else "无"))
    # 红线 3:全站 score 全空,执行即清空,暂不执行
    n_scored = sum(1 for it in items if it.get("score") is not None)
    log.append("红线3:未执行——%d 条里有评分的仅 %d 条,执行会清空全站;待抓到评分数再启用" % (len(items), n_scored))
    log.append("过滤汇总:原始 %d 条 → 展示 %d 条(红线1踢 %d,红线4改类 %d,红线5踢 %d,缺货踢 %d,无价踢 %d)"
               % (len(items), len(kept), n_rule1, n_rule4, n_rule5, n_out, n_noprice))
    if return_stats:
        stats = {
            "raw": len(items), "displayed": len(kept),
            "rule1": n_rule1, "rule2": n_rule2, "rule4": n_rule4,
            "rule5": n_rule5, "out": n_out, "noprice": n_noprice,
            "hist_days": len(hist_dates),
        }
        return kept, log, stats
    return kept, log


def must_replace(page, old, new, what):
    if old not in page:
        raise ValueError("模板里找不到待替换内容[%s]: %r" % (what, old[:60]))
    return page.replace(old, new, 1)


# ================= 博客模块 =================
POSTS_DIR = os.path.join(BASE, "posts")


def _md_inline(text):
    """行内格式:先转义,再套加粗/行内代码/链接。"""
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\[([^\]]+?)\]\((https?://[^)\s]+?)\)",
                  r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', text)
    return text


def md_to_html(md):
    """轻量 Markdown 转 HTML:标题/段落/无序列表/有序列表/加粗/行内代码/代码块/链接/分割线。"""
    lines = md.split("\n")
    out = []
    buf = []  # 段落缓存
    list_tag = None  # 当前列表 'ul' / 'ol'
    in_code = False
    code_buf = []

    def flush_para():
        if buf:
            out.append("<p>%s</p>" % _md_inline(" ".join(buf)))
            buf.clear()

    def close_list():
        nonlocal list_tag
        if list_tag:
            out.append("</%s>" % list_tag)
            list_tag = None

    for raw in lines:
        line = raw.rstrip()
        if line.strip().startswith("```"):
            if in_code:
                out.append("<pre><code>%s</code></pre>"
                           % html.escape("\n".join(code_buf), quote=False))
                code_buf = []
                in_code = False
            else:
                flush_para()
                close_list()
                in_code = True
            continue
        if in_code:
            code_buf.append(raw)
            continue
        if not line.strip():
            flush_para()
            close_list()
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            flush_para()
            close_list()
            lv = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lv, _md_inline(m.group(2)), lv))
            continue
        if line.strip() == "---":
            flush_para()
            close_list()
            out.append("<hr />")
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            flush_para()
            if list_tag != "ul":
                close_list()
                out.append("<ul>")
                list_tag = "ul"
            out.append("<li>%s</li>" % _md_inline(m.group(1)))
            continue
        m = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        if m:
            flush_para()
            if list_tag != "ol":
                close_list()
                out.append("<ol>")
                list_tag = "ol"
            out.append("<li>%s</li>" % _md_inline(m.group(1)))
            continue
        close_list()
        buf.append(line.strip())
    if in_code:  # 未闭合的代码块,照原样输出
        out.append("<pre><code>%s</code></pre>"
                   % html.escape("\n".join(code_buf), quote=False))
    flush_para()
    close_list()
    return "\n".join(out)


def parse_post(path):
    """读一篇 md,frontmatter 必须含 title/date/category/excerpt,缺一不可。"""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise ValueError("%s: 缺少 frontmatter(--- 包裹的 title/date/category/excerpt)" % path)
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("title", "date", "category", "excerpt"):
        if not fm.get(k):
            raise ValueError("%s: frontmatter 缺 %s" % (path, k))
    slug = os.path.splitext(os.path.basename(path))[0]
    if not re.match(r"^[0-9a-z-]+$", slug):
        raise ValueError("%s: 文件名只能用小写字母/数字/连字符" % path)
    return {"slug": slug, "title": fm["title"], "date": fm["date"],
            "category": fm["category"], "excerpt": fm["excerpt"], "body": m.group(2)}


def _blog_shell(title, desc, body, root, url=""):
    """博客页外壳:与 v5 首页同款视觉、顶栏与页脚(assets/site-v5.css,零外部依赖)。
    root 为到站根的相对路径:文章页 ../../,列表页 ../。"""
    from analytics import load_config, head_snippet, CLICK_JS
    _cfg = load_config()
    if UMAMI_WEBSITE_ID and not _cfg["umami_website_id"]:
        _cfg["umami_website_id"] = UMAMI_WEBSITE_ID
    umami = head_snippet(_cfg)
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title} · 数卡星球</title>
  <meta name="description" content="{desc}" />
  <link rel="canonical" href="{url}" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="数卡星球" />
  <meta property="og:title" content="{title} · 数卡星球" />
  <meta property="og:description" content="{desc}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:locale" content="zh_CN" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title} · 数卡星球" />
  <meta name="twitter:description" content="{desc}" />
  <meta name="theme-color" content="#f6f6f4" />
  <link rel="stylesheet" href="{root}assets/site-v5.css" />{umami}
</head>
<body>
{header}
<main class="wrap">
{body}
</main>
{footer}
{click_js}
</body>
</html>""".format(title=esc(title), desc=esc(desc), body=body, root=root, url=esc(url),
                  umami=umami, click_js=CLICK_JS,
                  header=_v5_header(root, is_home=False), footer=_v5_footer(root))


def _article_body(post, html_body, root):
    return """  <article class="article">
    <div class="article-meta">
      <span class="tag tag-warr">{cat}</span>
      <span class="num">{date}</span>
      <a class="link-arrow" href="{root}posts/">← 全部排障文章</a>
    </div>
    <h1>{title}</h1>
    <p class="excerpt">{excerpt}</p>
    <div class="prose">
{body}
    </div>
    <div class="panel related">
      <div>
        <div style="font-weight:600;font-size:14.5px">继续查看今日报价或联系核查</div>
        <div style="font-size:13px;color:var(--muted);margin-top:2px">报价每日自动更新，价格与库存以商家下单页为准。</div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a class="btn btn-primary" href="{root}#quotes">查看实时报价</a>
        <a class="btn btn-ghost" href="{tg}" target="_blank" rel="noopener noreferrer">TG 频道 @wzrjjl ↗</a>
      </div>
    </div>
  </article>""".format(cat=esc(post["category"]), date=esc(post["date"]), root=root,
                       title=esc(post["title"]), excerpt=esc(post["excerpt"]),
                       body=html_body, tg=TG_CHANNEL_URL)


def _list_body(posts):
    cats = sorted({p["category"] for p in posts})
    chips = ['<button type="button" data-cat="全部" aria-pressed="true">全部<span class="c">%d</span></button>' % len(posts)]
    for c in cats:
        n = sum(1 for p in posts if p["category"] == c)
        chips.append('<button type="button" data-cat="%s" aria-pressed="false">%s<span class="c">%d</span></button>'
                     % (esc(c), esc(c), n))
    items = []
    for p in posts:
        items.append("""      <a href="./{slug}/" data-cat="{cat}" class="panel post-item">
        <div class="article-meta">
          <span class="tag tag-warr">{cat}</span>
          <span class="num">{date}</span>
        </div>
        <h2>{title}</h2>
        <p>{excerpt}</p>
      </a>""".format(slug=esc(p["slug"]), cat=esc(p["category"]), date=esc(p["date"]),
                     title=esc(p["title"]), excerpt=esc(p["excerpt"])))
    return """  <section class="section" style="padding-top:40px">
    <div class="section-head">
      <div>
        <div class="eyebrow">Troubleshooting</div>
        <h1 class="section-title">排障文章</h1>
        <p class="section-desc">海外 AI 订阅绑卡被拒、续费失败与账号异常的实操排查记录，只写核实过的步骤。</p>
      </div>
    </div>
    <div class="controls" style="margin-bottom:16px">
      <div id="catChips" class="seg" role="group" aria-label="按分类筛选">
        {chips}
      </div>
    </div>
    <div id="postList" class="post-list">
{items}
    </div>
    <div id="postEmpty" class="panel empty">这个分类下暂无文章。</div>
  </section>
  <script>
  (function () {{
    var btns = document.querySelectorAll("#catChips button");
    var cards = document.querySelectorAll("#postList .post-item");
    var empty = document.getElementById("postEmpty");
    btns.forEach(function (btn) {{
      btn.addEventListener("click", function () {{
        var cat = btn.getAttribute("data-cat");
        btns.forEach(function (b) {{ b.setAttribute("aria-pressed", b === btn ? "true" : "false"); }});
        var shown = 0;
        cards.forEach(function (el) {{
          var ok = cat === "全部" || el.getAttribute("data-cat") === cat;
          el.style.display = ok ? "" : "none";
          if (ok) shown++;
        }});
        empty.style.display = shown ? "none" : "block";
      }});
    }});
  }})();
  </script>""".format(chips="\n        ".join(chips), items="\n".join(items))


def build_blog():
    """扫描 posts/*.md,生成文章页 + 列表页。返回 sitemap 用的 [{url, lastmod}]。"""
    import glob
    os.makedirs(POSTS_DIR, exist_ok=True)
    md_files = sorted(glob.glob(os.path.join(POSTS_DIR, "*.md")))
    posts = [parse_post(p) for p in md_files]
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    for post in posts:
        html_body = md_to_html(post["body"])
        page = _blog_shell(post["title"], post["excerpt"],
                           _article_body(post, html_body, "../../"), "../../",
                           url=SITE_URL + "posts/%s/" % post["slug"])
        out = os.path.join(POSTS_DIR, post["slug"], "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
    list_page = _blog_shell("排障与避坑文章", "海外 AI 订阅绑卡、付款、封号的实操排查文章。",
                            _list_body(posts), "../", url=SITE_URL + "posts/")
    with open(os.path.join(POSTS_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(list_page)
    urls = [{"url": SITE_URL + "posts/", "lastmod": posts[0]["date"] if posts else datetime.now(CST).strftime("%Y-%m-%d")}]
    for p in posts:
        urls.append({"url": SITE_URL + "posts/%s/" % p["slug"], "lastmod": p["date"]})
    print("博客: %d 篇(%s)" % (len(posts), "、".join("%s[%s]" % (p["slug"], p["date"]) for p in posts)))
    return urls


def export_data_files(data, date_str):
    """推广矩阵数据公开:#35/#152 CSV、#36 API JSON、#162 每日快照。引用请注明来源数卡星球 shukaplanet.com。"""
    import csv as _csv, shutil
    items = data.get("items", [])
    fields = ["rank","shop","title","variant","price","currency","stock","platform","source","url","refreshed"]
    with open(os.path.join(BASE,"prices.csv"),"w",encoding="utf-8",newline="") as f:
        w=_csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader()
        for it in items: w.writerow(it)
    os.makedirs(os.path.join(BASE,"api"),exist_ok=True)
    # 信任信号(只加字段,不改既有口径):逐条采集时间戳别名 collected_at(=refreshed,
    # 来源标注的刷新/采集时间,非逐卡实时核验)+ 库存覆盖率统计,供问答页/MCP 消费。
    items=[{**it,"collected_at":it.get("refreshed") or ""} for it in items]
    _known=[it for it in items if str(it.get("stock") or "").strip() not in ("","未知","unknown")]
    _by={}
    for it in items:
        _s=str(it.get("source") or "")
        _by.setdefault(_s,{"known":0,"total":0}); _by[_s]["total"]+=1
        if str(it.get("stock") or "").strip() not in ("","未知","unknown"): _by[_s]["known"]+=1
    _refs=sorted(str(it.get("refreshed")) for it in items if it.get("refreshed"))
    meta={**data.get("meta",{}),
          "stock_coverage":{"known":len(_known),
                            "numeric_known":sum(1 for it in items if str(it.get("stock") or "").strip().isdigit()),
                            "total":len(items),
                            "rate":round(len(_known)/len(items),4) if items else None,
                            "by_source":_by,
                            "note":"库存为商家/来源标注,非逐卡实时核验;未知不等于缺货"},
          "collected_oldest":_refs[0] if _refs else "",
          "collected_latest":_refs[-1] if _refs else ""}
    with open(os.path.join(BASE,"api","prices.json"),"w",encoding="utf-8") as f:
        json.dump({"source":"数卡星球 https://shukaplanet.com","meta":meta,"items":items},f,ensure_ascii=False)
    snap_dir=os.path.join(BASE,"data","snapshots"); os.makedirs(snap_dir,exist_ok=True)
    # 快照保留 delivery/warranty/mode 分类字段(与 api/prices.json 同口径),
    # 否则历史指数只能做全池统计、做不了分交付类型走势。
    try:
        from v5_data import classify as _classify
        snap_items=[{**it,**_classify(it)} for it in items]
    except Exception as _e:
        print("快照分类字段生成失败(保留原始字段): %s" % _e)
        snap_items=items
    with open(os.path.join(snap_dir,date_str+".json"),"w",encoding="utf-8",newline="\n") as snapshot:
        json.dump({**data,"items":snap_items},snapshot,ensure_ascii=False,indent=2)
    print("数据公开导出: prices.csv / api/prices.json / data/snapshots/%s.json"%date_str)

def regen_price_timeseries():
    """价格时间序列档案随构建再生(2026-12-30 Y线:原为手工页,数据停在
    2026-12-23 而 history.json 已更新到当日,属提交产物过期)。
    数据源 api/history.json(publish 内 v5_history.enrich 刚写好),
    同步再生 archive/price-timeseries/index.html 与 plus.csv。"""
    import statistics as _st
    hist = json.load(open(os.path.join(BASE, "api", "history.json"), encoding="utf-8"))
    rows = [r for r in hist.get("history", []) if r.get("count")]
    if not rows:
        print("价格时间序列档案: history 为空,跳过再生")
        return
    rows.sort(key=lambda r: r["date"])
    first, last = rows[0], rows[-1]
    medians = [r["median"] for r in rows]
    def _n(v):
        return ("%g" % v) if isinstance(v, (int, float)) else str(v)
    desc = ("ChatGPT Plus 本人号直充带质保报价逐日档案：%s 至 %s 共 %d 个采集日，"
            "中位价 ¥%s–¥%s，最新 %s 中位 ¥%s（n=%d，区间 ¥%s–¥%s）。含 CSV 下载与统计口径。"
            % (first["date"], last["date"], len(rows), _n(min(medians)), _n(max(medians)),
               last["date"], _n(last["median"]), last["count"], _n(last["min"]), _n(last["max"])))
    missing = hist.get("missing_dates") or []
    missing_note = ("、".join(missing) + " 无同口径采集快照，表中直接缺行，不插值、不估算。"
                    if missing else "采集日连续，无缺行。")
    trs = "\n".join(
        "<tr><td>%s</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>"
        % (r["date"], r["count"], _n(r["min"]), _n(r["median"]), _n(r["max"]))
        for r in reversed(rows))
    page = """<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>ChatGPT Plus 价格时间序列档案 · 数卡星球</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="https://shukaplanet.com/archive/price-timeseries/"><link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<meta property="og:site_name" content="数卡星球"><meta property="og:title" content="ChatGPT Plus 价格时间序列档案 · 数卡星球">
<meta property="og:description" content="逐日中位价、区间与样本数档案，缺失日期不插值，CSV 可下载。">
<meta property="og:type" content="website"><meta property="og:url" content="https://shukaplanet.com/archive/price-timeseries/">
<meta property="og:image" content="https://shukaplanet.com/assets/og-card.png">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Dataset","name":"ChatGPT Plus 本人号直充带质保报价时间序列","description":"数卡星球每日采集的 ChatGPT Plus 本人账号直充且标注质保报价，按采集日统计样本数、最低价、中位价与最高价。缺失日期不插值。","url":"https://shukaplanet.com/archive/price-timeseries/","creator":{"@type":"Organization","name":"数卡星球","url":"https://shukaplanet.com/"},"temporalCoverage":"%(first)s/%(last)s","distribution":[{"@type":"DataDownload","encodingFormat":"text/csv","contentUrl":"https://shukaplanet.com/archive/price-timeseries/plus.csv"},{"@type":"DataDownload","encodingFormat":"application/json","contentUrl":"https://shukaplanet.com/api/history.json"}]}</script>
<style>
body{margin:0;font-family:system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#17202a;line-height:1.7}
.wrap{max-width:820px;margin:0 auto;padding:24px 18px 48px}
h1{font-size:26px;margin:8px 0}h2{font-size:18px;margin:28px 0 8px}
a{color:#0b5cad}
table{border-collapse:collapse;width:100%%;font-size:14px}
th,td{border:1px solid #d9e2ec;padding:7px 10px;text-align:right}
th{background:#f0f4f8}td:first-child,th:first-child{text-align:left}
.note{background:#f7fafc;border:1px solid #d9e2ec;border-radius:10px;padding:12px 16px}
</style>
<script defer src="/assets/market-v5.js"></script>
</head>
<body><div class="wrap">
<p><a href="/">数卡星球</a> / 价格时间序列档案</p>
<h1>ChatGPT Plus 价格时间序列档案</h1>
<p><strong>结论句（带日期与样本）：%(last)s，ChatGPT Plus 本人号直充带质保报价中位价 ¥%(last_median)s，样本 n=%(last_count)d，区间 ¥%(last_min)s–¥%(last_max)s。</strong>%(first)s 至 %(last)s 共 %(days)d 个采集日，日中位价落在 ¥%(med_lo)s–¥%(med_hi)s，%(days)d 日中位价的中位数为 ¥%(med_med)s。样本量逐日不同（n=%(n_lo)d–%(n_hi)d），单日小样本只作参考。本页随每日抓价构建自动再生，数据源 history.json。</p>

<h2>逐日档案（直充带质保口径）</h2>
<table>
<thead><tr><th>采集日期</th><th>样本数 n</th><th>最低价 ¥</th><th>中位价 ¥</th><th>最高价 ¥</th></tr></thead>
<tbody>
%(trs)s
</tbody></table>
<p>下载：<a href="/archive/price-timeseries/plus.csv">plus.csv</a>（本表同口径）· <a href="/api/history.json">history.json</a>（含按交付类型分组的完整逐日数据，每日更新）</p>

<h2>统计口径与缺失说明</h2>
<div class="note"><ul>
<li>只统计「本人账号直充且标注质保」的公开报价；成品号、共享号、资格型商品、待核实商品不进入本表，分组数据见 <a href="/guide/price-history/">历史报价页</a> 与 history.json。</li>
<li>%(missing_note)s</li>
<li>历史数值按现行筛选规则对当日快照重算，可能与当时页面公布值有差异。</li>
<li>引用请注明来源「数卡星球 shukaplanet.com」、数据日期与样本数；本站同时经营自营店，与厂商无隶属关系。</li>
</ul></div>

<h2>相关页面</h2>
<ul>
<li><a href="/reports/chatgpt-plus-price-report/">ChatGPT Plus 今日报价报告</a></li>
<li><a href="/embed/">嵌入式价格组件</a>（把今日行情嵌到你的页面）</li>
<li><a href="/api/median.json">今日中位 JSON</a></li>
</ul>
<p>© 2026 数卡星球 Shuka Planet · 价格与库存以原页面为准</p>
</div></body></html>
""" % dict(desc=desc, first=first["date"], last=last["date"], days=len(rows),
           last_median=_n(last["median"]), last_count=last["count"],
           last_min=_n(last["min"]), last_max=_n(last["max"]),
           med_lo=_n(min(medians)), med_hi=_n(max(medians)),
           med_med=_n(_st.median(medians)),
           n_lo=min(r["count"] for r in rows), n_hi=max(r["count"] for r in rows),
           trs=trs, missing_note=missing_note)
    from analytics import inject as _inject
    out_dir = os.path.join(BASE, "archive", "price-timeseries")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(_inject(page))
    with open(os.path.join(out_dir, "plus.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("date,count,min,median,max\n")
        for r in rows:
            f.write("%s,%d,%s,%s,%s\n" % (r["date"], r["count"], r["min"], r["median"], r["max"]))
    print("价格时间序列档案再生: %s 至 %s 共 %d 日" % (first["date"], last["date"], len(rows)))



def regen_embed_prices(fetched_at, date_str):
    """embed 价格组件随每日构建刷新(2026-12-31 数据霸座:原为手工文件,
    比 llms.txt 旧 15.5 小时)。价格源 own_products.json 自营清单,
    只刷新时间戳与自营价,不改组件结构。"""
    own = json.load(open(os.path.join(BASE, "own_products.json"), encoding="utf-8"))
    plus = next(x for x in own["products"] if x["name"] == "ChatGPT Plus")
    path = os.path.join(BASE, "embed", "prices.json")
    doc = json.load(open(path, encoding="utf-8"))
    doc["updated_at"] = fetched_at or (date_str + "T00:00:00+08:00")
    doc["license"] = "CC-BY-4.0"
    doc["attribution"] = "数卡星球 shukaplanet.com"
    _name_map = {"ChatGPT": "ChatGPT Plus", "Claude": "Claude Pro",
                 "Gemini": "Gemini Google AI Pro", "Grok": "Grok Premium CDK"}
    _by_name = {x["name"]: x for x in own["products"]}
    for item in doc["items"]:
        _own = _by_name.get(_name_map.get(item.get("product"), ""))
        if _own is not None:
            item["price"] = int(_own["price"]) if float(_own["price"]).is_integer() else _own["price"]
            item["updated_at"] = date_str
            item["source"] = "数卡星球自营在售价（%s）" % date_str
        # 可见页口径强制:requirements 会被组件渲染给访客,不提凭证类字样
        item["requirements"] = "充自己账号，拍下后按提示自助完成，约1分钟到账。质保30天，前提以购买页说明为准。"
        assert "16688.com.cn/goods/G" in item.get("buy_url_template", ""), "embed 购买链接异常"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(os.path.join(BASE, "embed", "prices.js"), "w", encoding="utf-8") as f:
        f.write("/* 数卡星球价格数据 JSONP 兜底（跨站 script 引入，无需 CORS）更新于 %s */\n"
                "window.ShukaPlanetPrices = %s;\n"
                % (date_str, json.dumps(doc, ensure_ascii=False)))
    print("embed prices 刷新: %s 自营 ¥%s" % (doc["updated_at"], plus["price"]))
    # bigejia.json 同源刷新时间戳(供比价站核价,防无日期被判过期)
    _bp = os.path.join(BASE, "bigejia.json")
    if os.path.exists(_bp):
        _b = json.load(open(_bp, encoding="utf-8"))
        _b["updated_at"] = doc["updated_at"]
        for _it in _b.get("items", []):  # P10 购买链域名统一,防采集方判两店
            if isinstance(_it.get("url"), str):
                _it["url"] = _it["url"].replace("https://16688.store/",
                                                 "https://www.16688.com.cn/")
            # url保持16688购买直达(既有消费方口径);site_url为本站商品页,
            # 供要求自有网站链接的采集方(货名单规格)读取,增字段不改旧口径
            if _it.get("id"):
                _it["site_url"] = "https://shukaplanet.com/products/%s/" % _it["id"]
        # P10 一致性护栏:embed/bigejia/自营清单 Plus 价必须一致,不一致构建报警
        _embed_plus = next((i for i in doc["items"]
                            if i.get("product") == "ChatGPT"), None)
        _big_plus = next((i for i in _b.get("items", [])
                          if i.get("id") == "chatgpt-plus"), None)
        if _embed_plus and _big_plus and not (
                float(_embed_plus["price"]) == float(_big_plus["price"])
                == float(plus["price"])):
            raise RuntimeError(
                "分发面价格不一致 embed=%s bigejia=%s own=%s"
                % (_embed_plus["price"], _big_plus["price"], plus["price"]))
        with open(_bp, "w", encoding="utf-8") as f:
            json.dump(_b, f, ensure_ascii=False, indent=2)
            f.write("\n")


def regen_matched_panel():
    """配对面板随每日构建重算并同步指数页数字(2026-12-31 数据霸座:
    原靠手动跑脚本,指数页正文/JSON-LD 数字会过期)。
    快照已由 export_data_files 写入 data/snapshots/,此处重跑
    scripts/matched_panel.py 后把结论段、分组表、meta、Dataset
    JSON-LD 一并按 api/matched-panel.json 再生。"""
    import subprocess as _sp, sys as _sys
    _r = _sp.run([_sys.executable, os.path.join(BASE, "scripts", "matched_panel.py")],
                 capture_output=True, text=True, timeout=180)
    if _r.returncode != 0:
        raise RuntimeError("matched_panel.py 失败: %s" % _r.stderr.strip()[-300:])
    panel = json.load(open(os.path.join(BASE, "api", "matched-panel.json"), encoding="utf-8"))
    days, totals = panel["collection_days"], panel["totals"]
    first, last = days[0], days[-1]
    medians = [d["headline_median_cny"] for d in panel["daily"]]
    order = ["本人账号直充", "成品账号", "待核实商品", "共享账号", "资格型商品"]
    rows = []
    for name in order:
        g = panel["by_delivery_group"].get(name)
        if not g:
            continue
        label = name + ("（小样本）" if g["matched"] < 30 else "")
        rows.append("<tr><td>%s</td><td>%d</td><td>%d（%.1f%%）</td><td>%d</td><td>%d</td></tr>"
                    % (label, g["matched"], g["unchanged"], g["unchanged_share_pct"],
                       g.get("up", 0), g.get("down", 0)))
    _imed = [iv["median_change_cny"] for iv in panel["intervals"]]
    _allzero = all(abs(x) <= 0.01 for x in _imed)
    if totals["unchanged_share_pct"] >= 85 and _allzero:
        _concl = "没有证据显示普遍涨价。"
        _imed_txt = "全部为 0 元"
    else:
        _concl = "本期配对未变占比 %.1f%%，涨 %d 次、跌 %d 次，区间中位变化见下表。" % (
            totals["unchanged_share_pct"], totals["up"], totals["down"])
        _imed_txt = "在 ¥%g 至 ¥%g 之间" % (min(_imed), max(_imed))
    block = ("<!-- matched-panel:start -->\n"
             "<p><strong>结论（%s 至 %s，%d 个采集日）：%s</strong>"
             "把同一商品链接在相邻两个采集日的挂牌价配对，共 %s 次配对，其中 %s 次"
             "（%.1f%%）价格未变，涨价 %d 次、降价 %d 次；%d 个相邻区间的配对中位变化"
             "%s。同期不配对的全样本中位数在 ¥%.2f 至 ¥%.2f 之间跳动——"
             "那主要是每天采到的商品构成变了（采集页数、来源增减），不能读作市场涨跌。</p>\n"
             "<table><thead><tr><th>交付类型（按标题标注）</th><th>配对次数</th><th>未变</th>"
             "<th>涨</th><th>跌</th></tr></thead><tbody>\n%s\n</tbody></table>\n"
             "<!-- matched-panel:end -->"
             % (first, last[5:], len(days), _concl, format(totals["matched"], ","),
                format(totals["unchanged"], ","), totals["unchanged_share_pct"],
                totals["up"], totals["down"], len(panel["intervals"]), _imed_txt,
                min(medians), max(medians), "\n".join(rows)))
    page_path = os.path.join(BASE, "guide", "price-index", "index.html")
    page = open(page_path, encoding="utf-8").read()
    page = re.sub(r"<!-- matched-panel:start -->.*?<!-- matched-panel:end -->",
                  block.replace("\\", "\\\\"), page, flags=re.S)
    ld = {"@context": "https://schema.org", "@type": "Dataset",
          "name": "ChatGPT Plus月卡挂牌价同商品配对面板（%s至%s）" % (first, last),
          "description": ("%d个采集日、%d次同商品URL相邻配对，%.1f%%未变价，涨%d次跌%d次，"
                          "区间配对中位变化见intervals字段。全样本中位数跳动主要来自样本构成变化。"
                          "挂牌价非成交价。"
                          % (len(days), totals["matched"], totals["unchanged_share_pct"],
                             totals["up"], totals["down"])),
          "creator": {"@type": "Organization", "name": "数卡星球",
                      "url": "https://shukaplanet.com/"},
          "datePublished": panel["published"],
          "dateModified": panel["published"],
          "version": last,
          "spatialCoverage": "China",
          "isAccessibleForFree": True,
          "temporalCoverage": "%s/%s" % (first, last),
          "license": "https://creativecommons.org/licenses/by/4.0/",
          "keywords": ["ChatGPT Plus", "AI订阅价格", "代充价格", "价格指数",
                       "matched panel", "中国"],
          "distribution": [
              {"@type": "DataDownload", "encodingFormat": "application/json",
               "contentUrl": "https://shukaplanet.com/api/matched-panel.json"},
              {"@type": "DataDownload", "encodingFormat": "text/csv",
               "contentUrl": "https://shukaplanet.com/guide/price-index/matched-panel.csv"}]}
    page = re.sub(r'<script type="application/ld\+json" id="matched-panel-dataset">.*?</script>',
                  '<script type="application/ld+json" id="matched-panel-dataset">'
                  + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + "</script>",
                  page, flags=re.S)
    _desc = ("ChatGPT Plus代充最近涨了吗？%s至%s共%d个采集日同商品配对：%d次相邻观测%.1f%%未变价，"
             "全样本中位数%d-%d元的跳动主要是样本构成变化。口径、样本、局限全披露，"
             "可下载CSV/JSON。"
             % (first, last, len(days), totals["matched"],
                totals["unchanged_share_pct"], round(min(medians)), round(max(medians))))
    page = re.sub(r'(<meta name="description" content=")[^"]*(">)',
                  r"\g<1>" + _desc + r"\g<2>", page)
    page = re.sub(r'(<meta property="og:description" content=")[^"]*(">)',
                  r"\g<1>" + _desc + r"\g<2>", page)
    page = re.sub(r'(<meta name="twitter:description" content=")[^"]*(">)',
                  r"\g<1>" + _desc + r"\g<2>", page)
    _title = "中国AI订阅价格指数：ChatGPT Plus代充价格走势 · 数卡星球"
    page = re.sub(r"<title>[^<]*</title>", "<title>" + _title + "</title>", page)
    page = re.sub(r'(<meta property="og:title" content=")[^"]*(">)',
                  r"\g<1>" + _title + r"\g<2>", page)
    page = re.sub(r'(<meta name="twitter:title" content=")[^"]*(">)',
                  r"\g<1>" + _title + r"\g<2>", page)
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(page)
    print("配对面板刷新: %d 采集日 %d 配对 %.1f%% 未变,指数页数字已同步"
          % (len(days), totals["matched"], totals["unchanged_share_pct"]))


def build(prices_path="prices.json", out_html="index.html", out_sitemap="sitemap.xml"):
    """主构建入口(由 fetch_prices.py 每日自动触发):用 v5 模板构建正式首页 + /posts/ + sitemap.xml。"""
    prices_path = os.path.join(BASE, prices_path) if not os.path.isabs(prices_path) else prices_path
    out_html = os.path.join(BASE, out_html) if not os.path.isabs(out_html) else out_html
    out_sitemap = os.path.join(BASE, out_sitemap) if not os.path.isabs(out_sitemap) else out_sitemap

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

    # 1) 幂等记录今日库存历史,再套用严选过滤
    record_stock_history(items, date_str)
    export_data_files(data, date_str)
    kept, flog, fstats = whitelist_filter(items, date_str, return_stats=True)

    print("抓取: %s 条 / %d 家店(fetched_at %s)" % (crawled if crawled else len(items), scanned_shops, fetched_at))
    for line in flog:
        print(line)

    from v5_data import load, export
    market = load(data, kept)
    summary = market["summary"]
    res = dict(displayed=len(kept), warr=summary["count"], bare=len(kept)-summary["count"],
               median_warr=summary["median"])

    # 3) 同步构建 v5 外观博客页 + 第二批承接页(工具/FAQ/RSS/OpenAPI/英文页) + sitemap.xml
    blog_urls = build_blog()
    import glob as _glob
    _posts = [parse_post(p) for p in sorted(_glob.glob(os.path.join(POSTS_DIR, "*.md")))]
    _posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    from extras_pages import build_extras
    extra_urls = build_extras(data, kept, date_str, _blog_shell, esc,
                              normalize_category, mode_of, _posts)
    all_urls = [(SITE_URL, date_str, "daily", "1.0"), (SITE_URL+"tools/cost-calculator/", date_str, "weekly", "0.8")]
    all_urls += [(u["url"], u["lastmod"], "weekly", "0.8") for u in blog_urls]
    all_urls += extra_urls
    all_urls.append((SITE_URL+"merchants/", date_str, "daily", "0.8"))
    all_urls.append((SITE_URL+"embed/", date_str, "weekly", "0.6"))
    all_urls.append((SITE_URL+"archive/price-timeseries/", date_str, "daily", "0.7"))
    all_urls.append((SITE_URL+"support/", date_str, "monthly", "0.7"))
    all_urls.append((SITE_URL+"extension-privacy/", date_str, "monthly", "0.3"))
    # Include every rendered product, even when it has no legacy landing page.
    # lastmod 用数据日期不用构建日期(2026-12-30 Y线:多品类采集失败时
    # 品类数据停在旧日,sitemap 却报今日更新,属虚增新鲜度)。
    from v5_site import path as product_route
    _cat_dates = {}
    try:
        _cats = json.load(open(os.path.join(BASE, "data", "multi-category-prices.json"),
                               encoding="utf-8")).get("categories", {})
        _cat_dates = {pid: (c.get("fetched_at") or "")[:10] for pid, c in _cats.items()}
    except Exception:
        pass
    for product in market["products"]:
        if product["id"] == "chatgpt-plus":
            updated = date_str
        else:
            updated = max(_cat_dates.get(product["id"], ""),
                          (product["collected_at"] or "")[:10]) or date_str
            updated = min(updated, date_str)
        all_urls.append((SITE_URL.rstrip("/") + product_route(product), updated, "daily", "0.8"))
    _seen={}
    for _u in all_urls: _seen[_u[0]]=_u  # sitemap去重:覆盖页只留一条
    for key in ("", "own/", "support/", "products/"):
        href=SITE_URL+key
        if href in _seen:
            item=_seen[href]
            _seen[href]=(href, max(item[1],market["own_data"]["updated"]), *item[2:])
    all_urls=list(_seen.values())
    from v5_pages import publish
    export(market)
    try:
        from price_feed import build_price_feed
        build_price_feed()
    except Exception as _e:  # 价格变更 feed 失败不拖垮每日构建
        print("价格变更 feed 生成失败(已跳过): %s" % _e)
    try:  # 价格指数 feed(方案B独立URL)随构建再生,失败不拖垮每日构建
        from price_index_feed import build_price_index_feed
        build_price_index_feed()
    except Exception as _e:
        print("价格指数 feed 生成失败(已跳过): %s" % _e)
    try:  # 价格徽章随抓价刷新(widget 分发),失败不拖垮每日构建
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("make_badge", os.path.join(BASE, "tools", "make_badge.py"))
        _mb = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mb)
        # 徽章要 mode 字段,原始 data 没有;读 export(market) 刚写好的富集版,
        # 否则 summarize 样本为 0、徽章退化成「查价」。
        with open(os.path.join(BASE,"api","prices.json"),encoding="utf-8") as _f:
            _pd = json.load(_f)
            _s = _mb.summarize(_pd)
        os.makedirs(os.path.join(BASE, "badge"), exist_ok=True)
        with open(os.path.join(BASE, "badge", "plus.json"), "w", encoding="utf-8") as _f:
            _f.write(json.dumps(_mb.badge_json(_s), ensure_ascii=False, indent=1))
        with open(os.path.join(BASE, "badge", "plus.svg"), "w", encoding="utf-8") as _f:
            _f.write(_mb.badge_svg(_s))
        # E7 直充中位价徽章同轮产出(36h 陈旧护栏在生成器侧,靠每轮构建翻面)
        _spec3 = _ilu.spec_from_file_location(
            "make_price_badge", os.path.join(BASE, "tools", "make_price_badge.py"))
        _mpb = _ilu.module_from_spec(_spec3); _spec3.loader.exec_module(_mpb)
        _mpb.generate(_pd, os.path.join(BASE, "badge"))
    except Exception as _e:
        print("价格徽章生成失败(已跳过): %s" % _e)
    try:  # 商家徽章回路随抓价刷新(认领页+专属徽章),失败不拖垮每日构建
        _spec2 = _ilu.spec_from_file_location("make_merchant_badges", os.path.join(BASE, "tools", "make_merchant_badges.py"))
        _mm = _ilu.module_from_spec(_spec2); _spec2.loader.exec_module(_mm)
        with open(os.path.join(BASE,"api","prices.json"),encoding="utf-8") as _f:
            _ms = _mm.generate(json.load(_f), BASE)
        print("商家徽章刷新: %d 家" % len(_ms))
    except Exception as _e:
        print("商家徽章生成失败(已跳过): %s" % _e)
    try:  # GitHub 问答页随每日抓价刷新(搭 auto-update 现有班车,不改 workflow),失败不拖垮构建
        import subprocess as _sp, sys as _sys
        _r = _sp.run([_sys.executable, os.path.join(BASE,"scripts","generate_qa.py"),
                      "--input", os.path.join(BASE,"api","prices.json")],
                     capture_output=True, text=True, timeout=120)
        print("问答页刷新: %s" % (_r.stdout.strip() or _r.stderr.strip()[-300:]))
    except Exception as _e:
        print("问答页刷新失败(已跳过): %s" % _e)
    try:  # embed 价格组件随构建刷新,失败不拖垮每日构建
        regen_embed_prices(fetched_at, date_str)
    except Exception as _e:
        print("embed prices 刷新失败(已跳过): %s" % _e)
    try:  # 配对面板+指数页数字随构建刷新,失败不拖垮每日构建
        regen_matched_panel()
    except Exception as _e:
        print("配对面板刷新失败(已跳过): %s" % _e)
    publish(market, all_urls, _posts, out_html)
    try:  # 价格时间序列档案随构建再生,失败不拖垮每日构建
        regen_price_timeseries()
    except Exception as _e:
        print("价格时间序列档案再生失败(已跳过): %s" % _e)
    try:
        from report_page import build_report, build_category_reports, sync_readme, build_buy_guide
        _report_url = build_report(data, date_str)
        _cat_report_urls = build_category_reports(data, date_str)
        _buy_guide_url = build_buy_guide(data, date_str)
        sync_readme(data)
    except Exception as _e:  # 报告页失败不拖垮每日构建
        print("报告页生成失败(已跳过): %s" % _e)
        _report_url = None
        _cat_report_urls = []
        _buy_guide_url = None
    if _report_url and _report_url[0] not in {u[0] for u in all_urls}:
        all_urls.append(_report_url)  # publish 不处理报告页路由,构建后并入 sitemap
    for _cu in _cat_report_urls:
        if _cu[0] not in {u[0] for u in all_urls}:
            all_urls.append(_cu)
    if _buy_guide_url and _buy_guide_url[0] not in {u[0] for u in all_urls}:
        all_urls.append(_buy_guide_url)
    try:
        from db_pages import build_databases
        for _du in build_databases(data, date_str):
            if _du[0] not in {u[0] for u in all_urls}:
                all_urls.append(_du)
    except Exception as _e:  # 原创数据库页失败不拖垮每日构建
        print("数据库页生成失败(已跳过): %s" % _e)
    try:
        from compare_sites_page import build_hub
        _hub_url = build_hub(date_str)
    except Exception as _e:  # 枢纽页失败不拖垮每日构建
        print("枢纽页生成失败(已跳过): %s" % _e)
        _hub_url = None
    if _hub_url and _hub_url[0] not in {u[0] for u in all_urls}:
        all_urls.append(_hub_url)
    try:
        from vacuum_pages import build_pages
        for _u in build_pages(date_str):
            if _u[0] not in {x[0] for x in all_urls}:
                all_urls.append(_u)
    except Exception as _e:  # 真空页失败不拖垮每日构建
        print("真空页生成失败(已跳过): %s" % _e)
    # 已上线但非 publish() 生成的页面(手工/专项页)也要进 sitemap 与站内搜索,
    # 否则每次构建都会把它们从 sitemap 抹掉(2026-12-26 实测 plus-renew-early 等)。
    import json as _json, re as _re
    _search_path = os.path.join(BASE, "assets/search-v5.json")
    _entries = _json.loads(open(_search_path, encoding="utf-8").read()) if os.path.exists(_search_path) else []
    _known = {e[1] for e in _entries}
    _prev_lastmod = {}
    try:
        # sitemap 已分片(2027-01-01 批次6):上一版 lastmod 在各分片里,
        # 索引 sitemap.xml 只有分片 URL;全扫 sitemap*.xml 兼容旧单文件。
        for _sm_path in sorted(_glob.glob(os.path.join(
                os.path.dirname(out_sitemap) or BASE, "sitemap*.xml"))):
            _prev_lastmod.update(dict(_re.findall(
                r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>",
                open(_sm_path, encoding="utf-8").read())))
    except Exception:
        pass
    for _page in sorted(pathlib.Path(BASE).rglob("index.html")):
        _rel = _page.relative_to(BASE)
        if _rel.parts[0] in {"examples", "node_modules", ".git", ".venv"}:
            continue
        _route = "/" + _rel.as_posix()[:-len("index.html")]
        if _route.startswith("/guide/promoter-alliance/"):
            continue  # 自助使用页不进 sitemap/站内搜索(2027-01-02 停分销)
        if _route not in _known:
            _html = _page.read_text(encoding="utf-8", errors="ignore")
            # 手工页补齐 canonical + 统计注入,否则无流量数据且测试门禁不过
            if 'rel="canonical"' not in _html and "</head>" in _html:
                _html = _html.replace("</head>", '<link rel="canonical" href="https://shukaplanet.com%s"></head>' % _route, 1)
            _html = _re.sub(r'<script defer src="/assets/(?:v5-metrics|market-v5)\.js"></script>', "", _html)
            from analytics import inject as _inject_analytics
            _html = _inject_analytics(_html)
            if 'src="/assets/market-v5.js"' not in _html and "</body>" in _html:
                _html = _html.replace("</body>", '<script defer src="/assets/market-v5.js"></script></body>', 1)
            _page.write_text(_html, encoding="utf-8")
            _title = _re.search(r"<title>(.*?)</title>", _html, _re.S)
            _desc = _re.search(r'name="description" content="([^"]*)"', _html)
            _entries.append([(_title.group(1).split("·")[0].strip() if _title else _route),
                             _route, "站内", _desc.group(1) if _desc else ""])
            _known.add(_route)
        _url = SITE_URL.rstrip("/") + _route
        if _url not in {u[0] for u in all_urls}:
            # 手工/专项页 lastmod 沿用上一版 sitemap,不随每日构建虚增
            # (2026-12-30 Y线:297/311 条 lastmod 被刷成构建日)。
            _daily = _route == "/guide/price-index/"
            all_urls.append((_url, date_str if _daily else _prev_lastmod.get(_url, date_str),
                             "daily" if _daily else "weekly", "0.7"))
    open(_search_path, "w", encoding="utf-8").write(
        _json.dumps(_entries, ensure_ascii=False, separators=(",", ":")))
    # 商家子页显式补进 sitemap(2026-12-30 W线:提交版 sitemap 曾过期只剩目录页,
    # 80 子页靠内链发现;以 merchants.json 为准逐家补,防再次漏掉)
    try:
        _merchants = _json.loads(open(os.path.join(BASE, "merchant/merchants.json"),
                                      encoding="utf-8").read())
        _have = {u[0] for u in all_urls}
        for _m in _merchants.get("merchants", []):
            _u = SITE_URL.rstrip("/") + "/merchant/%s/" % _m["slug"]
            if _u not in _have:
                all_urls.append((_u, date_str, "weekly", "0.6"))
    except Exception as _e:
        print("商家子页 sitemap 补入失败(已跳过): %s" % _e)
    # sitemap全量提交(2026-12-23恢复):收缩28页未带来收录,全量页面提交,靠真实数据页吃长尾
    # sitemap分片(2027-01-01批次6):sitemap.xml改为sitemapindex索引,
    # 按首段路径分6片(pages/guide/tools/merchants/products/posts),
    # 便于按类型看抓取/收录;URL集合与单文件版一致,一条不丢。
    _shard_of = {"guide": "guide", "tools": "tools", "calculator": "tools",
                 "merchant": "merchants", "merchants": "merchants",
                 "products": "products", "api-prices": "products",
                 "posts": "posts"}
    _shards = {name: [] for name in
               ("pages", "guide", "tools", "merchants", "products", "posts")}
    for _u in all_urls:
        _path = _u[0][len(SITE_URL):] if _u[0].startswith(SITE_URL) else _u[0]
        _seg = _path.strip("/").split("/")[0] if _path.strip("/") else ""
        _shards[_shard_of.get(_seg, "pages")].append(_u)
    _out_dir = os.path.dirname(out_sitemap) or BASE
    _index_entries = []
    for _name, _urls in _shards.items():
        _shard_path = os.path.join(_out_dir, "sitemap-%s.xml" % _name)
        if not _urls:  # 空片不进索引,旧文件一并清掉防孤儿分片被抓
            if os.path.exists(_shard_path):
                os.remove(_shard_path)
            continue
        _xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join('  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq>'
                          '<priority>%s</priority></url>\n' % u for u in _urls)
                + '</urlset>\n')
        with open(_shard_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(_xml)
        _index_entries.append((SITE_URL + "sitemap-%s.xml" % _name,
                               max(u[1] for u in _urls)))
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join('  <sitemap><loc>%s</loc><lastmod>%s</lastmod></sitemap>\n' % e
                         for e in _index_entries)
               + '</sitemapindex>\n')
    with open(out_sitemap, "w", encoding="utf-8", newline="\n") as f:
        f.write(sitemap)
    print("写出: %s (索引+%d分片,共%d条URL)"
          % (out_sitemap, len(_index_entries), len(all_urls)))
    return res


# ================= v5 改版构建(数据研究站风) =================
TG_SVG = (
    '<svg class="tg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M21 5 2 12.5l7 2.2M21 5l-2.5 14-5.5-4.3M21 5 9 14.7v4.8l3.5-3.3"/></svg>'
)


def _fmt_price_short(v):
    if abs(v - round(v)) < 1e-6:
        return "%d" % int(round(v))
    s = "%.2f" % v
    return s.rstrip("0").rstrip(".")


def extract_warranty(title):
    """只摘录商家标题原文里写明的质保时长;未写明则返回 None。本站不核实第三方质保。"""
    t = title or ""
    if "质保" not in t:
        return None
    m = re.search(r"质保(?:订阅|封号|订阅和封号|订阅\+封号)?[\s：:]*(\d+)\s*天", t)
    if m:
        return "%s天" % m.group(1)
    m = re.search(r"(\d+)\s*天[\s·|｜]*(?:官方|全程)?质保", t)
    if m:
        return "%s天" % m.group(1)
    m = re.search(r"质保(?:订阅)?[\s：:]*(?:一|1)\s*个月", t)
    if m:
        return "1个月"
    m = re.search(r"(?:一|1)\s*个月[\s·|｜]*质保", t)
    if m:
        return "1个月"
    if "全程质保" in t or "质保全程" in t:
        return "全程(标题写)"
    if "长期质保" in t or "长质保" in t:
        return "长期(标题写)"
    return "有写质保"


def _v5_header(root, is_home=True):
    home_href = "#top" if is_home else root
    anchor_prefix = "" if is_home else root
    posts_attr = ' style="color:var(--ink);font-weight:600"' if not is_home else ""
    return (
        '<header class="site-head">\n'
        '  <div class="wrap">\n'
        '    <a class="brand" href="%s">\n'
        '      <span class="brand-name">数卡星球</span>\n'
        '      <span class="brand-sub">海外 AI 订阅严选与排障</span>\n'
        '    </a>\n'
        '    <nav class="nav" aria-label="主导航">\n'
        '      <a href="%s#quotes">严选报价</a>\n'
        '      <a href="%s#diag">报错速查</a>\n'
        '      <a href="%s#vendors">六大厂</a>\n'
        '      <a href="%s#method">数据与方法</a>\n'
        '      <a href="%sposts/"%s>排障文章</a>\n'
        '    </nav>\n'
        '    <a class="head-tg" href="%s" target="_blank" rel="noopener noreferrer">\n'
        '      %s<span>免费额度雷达</span><span class="handle">@wzrjjl</span>\n'
        '    </a>\n'
        '  </div>\n'
        '</header>' % (home_href, anchor_prefix, anchor_prefix, anchor_prefix, anchor_prefix,
                       root, posts_attr, TG_CHANNEL_URL, TG_SVG)
    )


def _v5_footer(root, openhunts_badge=False):
    # OpenHunts 官方徽章:href/图片须原样、不得加 nofollow(官方验证要求),仅首页页脚展示
    badge = (
        '    <div class="foot-badge" style="margin-top:20px">\n'
        '      <a href="https://openhunts.com" target="_blank" title="OpenHunts Club">\n'
        '        <img alt="OpenHunts Club Member" height="105" src="https://cdn.openhunts.com/badges/club.webp" style="width: 195px; height: auto;" width="486">\n'
        '      </a>\n'
        '    </div>\n'
    ) if openhunts_badge else ""
    return (
        '<footer class="site-foot">\n'
        '  <div class="wrap">\n'
        '    <div class="foot-grid">\n'
        '      <div>\n'
        '        <div class="foot-brand">数卡星球 · 海外 AI 订阅严选与排障</div>\n'
        '        <p>独立第三方比价与排障站点，与 OpenAI、Google、Anthropic、Anysphere、Perplexity、xAI 等厂商无隶属关系。</p>\n'
        '        <p>透明披露：标注「站长自营」的商品由本站维护者经营，其余均为独立第三方公开报价，保留商家原始链接。报价每日自动抓取，价格、库存与第三方质保均以商家实际下单页为准。</p>\n'
        '      </div>\n'
        '      <div class="foot-links">\n'
        '        <a href="%s#quotes">ChatGPT Plus 严选报价</a>\n'
        '        <a href="%s#diag">常见付款与账号报错速查</a>\n'
        '        <a href="%sposts/">排障文章归档</a>\n'
        '        <a href="%s#method">数据来源与过滤方法</a>\n'
        '        <a href="%s#warranty">服务说明与售后边界</a>\n'
        '        <a href="%sremind/">AI 订阅到期提醒（免费）</a>\n'
        '        <a href="%sembed/">贴实时价格徽章 / 查价组件</a>\n'
        '        <a href="%smerchant/">商家免费认领与专属徽章</a>\n'
        '        <a href="%saudit/">AI 订阅重复扣费侦探（本地自查）</a>\n'
        '        <a href="%sbid/">出价墙 · 需求信号收集（实验）</a>\n'
        '        <a href="%smerchant/feed-check/">商家报价 feed 免费自检</a>\n'
        '        <a href="%sguide/promoter-alliance/">免费嵌入与自助使用</a>\n'
        '        <a href="%sguide/price-history/">ChatGPT Plus 历史价格走势</a>\n'
        '        <a href="%sguide/ai-subscription-shutdown-list/">AI 订阅商家停运/停售名单</a>\n'
        '        <a href="https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/README.md" target="_blank" rel="noopener noreferrer">GitHub 价格问答与报错速查 ↗</a>\n'
        '        <a href="%s" target="_blank" rel="noopener noreferrer">Telegram AI免费额度雷达｜限免到期提醒 @wzrjjl ↗</a>\n'
        '        <a href="https://www.16688.com.cn/shop/S833876" target="_blank" rel="nofollow sponsored noopener noreferrer">站长自营店 · 16688 搜「数卡星球」↗</a>\n'
        '      </div>\n'
        '    </div>\n'
        '<div class="foot-badges" style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:14px;font-size:12px;opacity:.85"><span>Featured on</span><a href="https://aitoolcenter.com/">AI Tool Center</a><a href="https://allinai.tools">All in AI Tools</a><a href="https://dododirectory.com"><img src="https://dododirectory.com/badge/dododirectory-badge-light.svg" alt="Featured on DodoDirectory" height="28" loading="lazy"></a><a href="https://hx-std.com/">Product Tower</a><a href="https://saascubes.com/">SaaS Cubes</a><a href="https://uno.directory">Listed on uno directory</a><a href="https://twelve.tools/"><img src="https://twelve.tools/badge1-light.svg" alt="Featured on Twelve Tools" height="28" loading="lazy"></a><a href="https://easylaunch.dev/">EasyLaunch</a><a href="https://kittylaunch.com/">KittyLaunch</a><a href="https://skylaun.ch/ai/shukaplanet"><img src="https://skylaun.ch/badge/skylaunch-badge-light.svg" alt="Featured on Sky Launch" height="28" loading="lazy"></a></div>\n'
        '<!--OPENHUNTS_BADGE-->'
        '    <div class="copy">\n'
        '      <span>© 2026 数卡星球 Shuka Planet</span>\n'
        '      <span>静态构建 · 数据公开可核验</span>\n'
        '    </div>\n'
        '  </div>\n'
        '</footer>' % (root, root, root, root, root, root, root, root, root, root, root, root, root, root, TG_CHANNEL_URL)
    ).replace("<!--OPENHUNTS_BADGE-->", badge)


def _render_chart_v5(warr_rows, med_warr):
    """用直充带质保的真实报价生成纯 HTML/CSS 分布点图,零外部图表库依赖。"""
    if not warr_rows:
        return '          <p class="chart-foot">今日暂无直充带质保样本。</p>'
    prices = [r["price"] for r in warr_rows]
    lo, hi = min(prices), max(prices)
    span = hi - lo

    def x_pct(p):
        if span <= 0:
            return 50.0
        return 4.0 + 92.0 * (p - lo) / span

    # 按价格升序排列,同价位时把自营放在最上层,避免被遮挡
    ordered = sorted(warr_rows, key=lambda r: r["price"])
    stacks = []  # [(last_x, count)]
    placed = []
    max_level = 0
    for r in ordered:
        x = x_pct(r["price"])
        lvl = 0
        matched = False
        for i, (sx, cnt) in enumerate(stacks):
            if abs(x - sx) < 2.2:
                lvl = cnt
                stacks[i] = (sx, cnt + 1)
                matched = True
                break
        if not matched:
            stacks.append((x, 1))
        if lvl > max_level:
            max_level = lvl
        placed.append((r, x, lvl))

    plot_h = max(124, 62 + (max_level + 1) * 14)
    med_x = x_pct(med_warr)
    med_cls = "plot-median flip" if med_x > 72 else "plot-median"

    parts = ['          <div class="plot" style="height:%dpx" role="img" aria-label="直充带质保价格分布图，区间 ¥%s 至 ¥%s，中位价 ¥%s">'
             % (plot_h, _fmt_price_short(lo), _fmt_price_short(hi), _fmt_price_short(med_warr))]
    parts.append('            <div class="plot-base"></div>')
    parts.append('            <div class="%s" style="left:%.2f%%"><span class="num">中位 ¥%s</span></div>'
                 % (med_cls, med_x, _fmt_price_short(med_warr)))

    own_info = None
    for r, x, lvl in placed:
        bottom = 32 + lvl * 14
        cls = "plot-dot own" if r["isOwn"] else "plot-dot"
        tip = "%s · ¥%s%s" % (r["shop"], _fmt_price_short(r["price"]), "（站长自营）" if r["isOwn"] else "")
        parts.append('            <span class="%s" style="left:%.2f%%;bottom:%dpx" title="%s"></span>'
                     % (cls, x, bottom, esc(tip)))
        if r["isOwn"]:
            own_info = (x, bottom, r["price"])

    if own_info:
        ox, obot, oprice = own_info
        lbl_bottom = obot + 18
        if abs(ox - med_x) < 15:
            # 靠近中位线时错开到另一侧,防止文字碰撞
            if med_x > 72:
                ox_lbl = ox + 1.5
                align_cls = "plot-own-label align-l num"
            else:
                ox_lbl = ox - 1.5
                align_cls = "plot-own-label align-r num"
        elif ox < 14:
            ox_lbl = ox
            align_cls = "plot-own-label align-l num"
        elif ox > 86:
            ox_lbl = ox
            align_cls = "plot-own-label align-r num"
        else:
            ox_lbl = ox
            align_cls = "plot-own-label num"
        parts.append('            <span class="%s" style="left:%.2f%%;bottom:%dpx">自营 ¥%s</span>'
                     % (align_cls, ox_lbl, lbl_bottom, _fmt_price_short(oprice)))

    # 底部刻度
    parts.append('            <span class="plot-tick l num" style="left:4%%">¥%s</span>' % _fmt_price_short(lo))
    if span > 0 and 20 < med_x < 80:
        parts.append('            <span class="plot-tick num" style="left:%.2f%%">¥%s</span>' % (med_x, _fmt_price_short(med_warr)))
    if span > 0:
        parts.append('            <span class="plot-tick r num" style="left:96%%">¥%s</span>' % _fmt_price_short(hi))
    parts.append('          </div>')
    return "\n".join(parts)


def _render_row_v5(r):
    cls = ' class="own"' if r["isOwn"] else ""
    pin = '<span class="pin">站长自营</span>' if r["isOwn"] else ""
    if r["mode"] == "直充带质保":
        mode_html = '<span class="tag tag-warr">直充带质保</span>'
    else:
        cat_txt = r["rawCategory"] if r["rawCategory"] not in ("未分类", "其他") else "其他"
        mode_html = '<span class="tag tag-bare">裸低价</span> <span class="tag-cat">%s</span>' % esc(cat_txt)
    if r["warranty"]:
        warr_html = '<span class="warr">%s</span>' % esc(r["warranty"])
    else:
        warr_html = '<span class="warr none">未写明</span>'
    stock_cls = "stock in" if r["stock"] == "in" else "stock"
    meta_parts = [p for p in (r["platform"], r["refreshedShort"]) if p]
    meta_html = '<div class="item-meta">%s</div>' % esc(" · ".join(meta_parts)) if meta_parts else ""
    q_key = (r["shop"] + " " + r["title"] + " " + r["platform"] + " " + r["rawCategory"]).lower()
    cta = "下单" if r["isOwn"] else "前往"
    rel = "noopener noreferrer" if r["isOwn"] else "noopener noreferrer nofollow"
    return (
        '\n            <tr%s data-mode="%s" data-stock="%s" data-price="%.2f" data-q="%s">\n'
        '              <td class="c-shop">\n'
        '                <div class="shop-name"><span class="n" title="%s">%s</span>%s</div>\n'
        '                <div class="item-title" title="%s">%s</div>\n'
        '                %s\n'
        '              </td>\n'
        '              <td class="c-mode">%s</td>\n'
        '              <td class="c-warr">%s</td>\n'
        '              <td class="c-stock"><span class="%s">%s</span></td>\n'
        '              <td class="c-price r"><span class="price num">¥%.2f</span></td>\n'
        '              <td class="c-go r"><a class="go" href="%s" target="_blank" rel="%s">%s ↗</a></td>\n'
        '            </tr>'
        % (cls, esc(r["mode"]), esc(r["stock"]), r["price"], esc(q_key),
           esc(r["shop"]), esc(r["shop"]), pin,
           esc(r["title"]), esc(r["title"]),
           meta_html,
           mode_html, warr_html,
           stock_cls, esc(r["stockText"]),
           r["price"], esc(r["url"]), rel, cta)
    )


def _render_funnel_v5(meta, fstats):
    crawled = meta.get("crawled") or fstats["raw"]
    dropped = meta.get("dropped") or {}
    rows = [("CardNav 公开榜单抓取", "%d 条" % crawled)]
    if dropped.get("first_login_only"):
        rows.append(("抓数过滤：标题含「首登」", "− %d 条" % dropped["first_login_only"]))
    if dropped.get("price_below_60"):
        rows.append(("抓数过滤：标价低于 ¥60", "− %d 条" % dropped["price_below_60"]))
    if dropped.get("out_of_stock"):
        rows.append(("抓数过滤：缺货", "− %d 条" % dropped["out_of_stock"]))
    if meta.get("own_shops_merged"):
        rows.append(("并入站长自营台账", "+ %d 条" % meta["own_shops_merged"]))
    if fstats["rule1"]:
        rows.append(("构建过滤：标称直充低于 ¥100", "− %d 条" % fstats["rule1"]))
    if fstats["rule2"]:
        rows.append(("构建过滤：连续 3 天库存未知", "− %d 条" % fstats["rule2"]))
    if fstats["rule5"]:
        rows.append(("构建过滤：人工黑名单", "− %d 条" % fstats["rule5"]))
    if fstats["out"]:
        rows.append(("构建过滤：缺货", "− %d 条" % fstats["out"]))
    out = ['              <tr><td>%s</td><td class="n">%s</td></tr>' % (esc(k), esc(v)) for k, v in rows]
    out.append('              <tr class="total"><td>最终页面展示</td><td class="n">%d 条</td></tr>' % fstats["displayed"])
    return "\n".join(out)


def build_v5(prices_path="prices.json", out_html="preview-v5/index.html", is_preview=True, _ctx=None):
    """构建 v5 首页/预览页:完全复用 build_static 的真实数据与过滤口径。"""
    prices_path = os.path.join(BASE, prices_path) if not os.path.isabs(prices_path) else prices_path
    out_html = os.path.join(BASE, out_html) if not os.path.isabs(out_html) else out_html
    tpl_path = os.path.join(BASE, "template_v5.html")

    if _ctx is not None:
        data = _ctx["data"]
        kept = _ctx["kept"]
        fstats = _ctx["fstats"]
        date_str = _ctx["date_str"]
    else:
        with open(prices_path, encoding="utf-8") as f:
            data = json.load(f)
        meta0 = data.get("meta", {})
        fetched0 = meta0.get("fetched_at") or ""
        try:
            date_str = datetime.fromisoformat(fetched0).strftime("%Y-%m-%d")
        except ValueError:
            date_str = datetime.now(CST).strftime("%Y-%m-%d")
        record_stock_history(data["items"], date_str)
        kept, _, fstats = whitelist_filter(data["items"], date_str, return_stats=True)

    meta = data.get("meta", {})
    fetched_at = meta.get("fetched_at") or ""
    asof = fetched_at[:16].replace("T", " ") if len(fetched_at) >= 16 else date_str
    crawled = meta.get("crawled") or len(data["items"])
    tracker_date = meta.get("tracker_date") or date_str

    rows = []
    for it in kept:
        cat = it.get("_reclass") or normalize_category(it.get("variant"))
        own = is_own(it)
        sk, sk_txt = own_stock(it, date_str) if own else parse_stock(it.get("stock"))
        url = it.get("url") or ""
        if own and "16688" in (it.get("shop") or "") and "Plus" in (it.get("title") or ""):
            url = OWN_PLUS_URL
        ref = (it.get("refreshed") or "")
        ref_short = ref[5:16].replace("T", " ") if len(ref) >= 16 else ref
        title = it.get("title") or ""
        rows.append({
            "rawCategory": cat,
            "category": template_category(cat),
            "mode": mode_of(cat, title),
            "warranty": extract_warranty(title),
            "title": title,
            "shop": it.get("shop") or "",
            "platform": it.get("platform") or "",
            "refreshedShort": ref_short,
            "isOwn": bool(own),
            "price": float(it["price"]),
            "stock": sk,
            "stockText": sk_txt,
            "url": url,
        })
    # Evan 2027-01-02:自营行置顶标注,其余第三方按真实价格升序,无付费排名
    rows.sort(key=lambda r: (not r["isOwn"], r["price"]))

    warr_rows = [r for r in rows if r["mode"] == "直充带质保"]
    bare_rows = [r for r in rows if r["mode"] != "直充带质保"]
    warr_prices = [r["price"] for r in warr_rows]
    med_warr = statistics.median(warr_prices) if warr_prices else None
    lo_warr = min(warr_prices) if warr_prices else None
    hi_warr = max(warr_prices) if warr_prices else None
    warr_shops = len({r["shop"] for r in warr_rows})

    own_row = next((r for r in rows if r["isOwn"] and "16688" in (r.get("platform") or "")), None)  # 文案锚点只认16688主力
    own_price = own_row["price"] if own_row else 122.0
    own_warr = (own_row["warranty"] if own_row and own_row["warranty"] else "30天")

    if med_warr is not None and warr_prices:
        cheaper = sum(1 for p in warr_prices if p < own_price)
        rank_txt = "按价格排第 %d / %d 位" % (cheaper + 1, len(warr_prices))
        diff = own_price - med_warr
        if abs(diff) < 0.01:
            pos_txt = "与今日 %d 条直充带质保中位价（¥%s）持平" % (len(warr_prices), _fmt_price_short(med_warr))
        elif diff < 0:
            pos_txt = "低于今日 %d 条直充带质保中位价（¥%s）¥%s" % (len(warr_prices), _fmt_price_short(med_warr), _fmt_price_short(-diff))
        else:
            pos_txt = "高于今日 %d 条直充带质保中位价（¥%s）¥%s" % (len(warr_prices), _fmt_price_short(med_warr), _fmt_price_short(diff))
        own_context = "%s（%s）。" % (pos_txt, rank_txt)
    else:
        own_context = "今日直充带质保样本较少，价格与库存以 16688 店铺下单页为准。"

    root = "../" if is_preview else ""
    canonical = (SITE_URL + "preview-v5/") if is_preview else SITE_URL
    robots_meta = '  <meta name="robots" content="noindex, nofollow" />' if is_preview else ""
    preview_bar = (
        '<div class="preview-bar">当前为首页改版预览（<strong>preview-v5</strong>）· 接入真实每日抓价数据 · '
        '<a href="../" style="color:#fff;text-decoration:underline;margin-left:6px">查看现版首页</a></div>'
    ) if is_preview else ""

    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()

    # 文案红线守卫:检查模板本身不含低端营销词与未确认价格
    for bad in ("黑卡", "杂牌", "发卡", "秒到账", "全网最低", "掉线包赔", "立省 30%", "24h自动发", "老客续费"):
        if bad in tpl:
            raise SystemExit("构建中止:template_v5.html 出现禁词 %r" % bad)

    replacements = {
        "{{ROBOTS_META}}": robots_meta,
        "{{CANONICAL}}": canonical,
        "{{ROOT}}": root,
        "{{PREVIEW_BAR}}": preview_bar,
        "{{HEADER}}": _v5_header(root),
        "{{FOOTER}}": _v5_footer(root, openhunts_badge=True),
        "{{ASOF}}": esc(asof),
        "{{STAT_MEDIAN}}": ("¥%s" % _fmt_price_short(med_warr)) if med_warr is not None else "—",
        "{{STAT_RANGE}}": ("¥%s–%s" % (_fmt_price_short(lo_warr), _fmt_price_short(hi_warr))) if lo_warr is not None else "—",
        "{{STAT_WARR_COUNT}}": str(len(warr_rows)),
        "{{STAT_WARR_SHOPS}}": str(warr_shops),
        "{{STAT_SAMPLE}}": "%d → %d" % (crawled, len(rows)),
        "{{OWN_PRICE}}": _fmt_price_short(own_price),
        "{{OWN_WARR}}": esc(own_warr),
        "{{OWN_URL}}": OWN_PLUS_URL,
        "{{OWN_CONTEXT}}": esc(own_context),
        "{{YT_PRICE}}": "85",
        "{{SHOP_URL}}": OWN_SHOP_URL,
        "{{CHART}}": _render_chart_v5(warr_rows, med_warr),
        "{{SEG_WARR}}": str(len(warr_rows)),
        "{{SEG_ALL}}": str(len(rows)),
        "{{SEG_BARE}}": str(len(bare_rows)),
        "{{QUOTE_ROWS}}": "".join(_render_row_v5(r) for r in rows),
        "{{TG_URL}}": TG_CHANNEL_URL,
        "{{GEMINI_PRICE}}": "117",
        "{{GEMINI_DATE}}": "2026-12-14",
        "{{TRACKER_DATE}}": esc(tracker_date),
        "{{FUNNEL}}": _render_funnel_v5(meta, fstats),
    }
    page = tpl
    for k, v in replacements.items():
        if k not in page:
            raise ValueError("v5 模板缺少占位符: %s" % k)
        page = page.replace(k, v)

    from analytics import load_config as _load_cfg, inject as _inject_analytics
    _cfg = _load_cfg()
    if UMAMI_WEBSITE_ID and not _cfg["umami_website_id"]:
        _cfg["umami_website_id"] = UMAMI_WEBSITE_ID
    page = _inject_analytics(page, _cfg)

    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", page)
    if leftover:
        raise SystemExit("构建中止:v5 页面存在未替换占位符 %r" % leftover)
    for marker in ('id="direct-express"', "服务说明与售后边界", '<link rel="canonical" href="%s" />' % canonical):
        if marker not in page:
            raise SystemExit("构建中止:v5 页面缺少关键标记 %s" % marker)
    if not is_preview and "noindex" in page:
        raise SystemExit("构建中止:正式首页不应含 noindex")
    tb_s = page.index('<tbody id="qBody">')
    tb_e = page.index('</tbody>', tb_s)
    n_tr = page[tb_s:tb_e].count("<tr")
    if n_tr != len(rows):
        raise SystemExit("构建中止:v5 静态报价行 %d 条,与展示 %d 条不一致" % (n_tr, len(rows)))
    if "直充带质保" not in page or "裸低价" not in page:
        raise SystemExit("构建中止:v5 缺少模式标注")

    os.makedirs(os.path.dirname(out_html) or BASE, exist_ok=True)
    with open(out_html, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("=== v5 build 完成 ===")
    print("输出: %s (%d 字节) | 静态行 %d 条(直充带质保 %d / 裸低价 %d) | 中位 ¥%s | 区间 ¥%s–%s"
          % (out_html, os.path.getsize(out_html), n_tr, len(warr_rows), len(bare_rows),
             _fmt_price_short(med_warr) if med_warr is not None else "—",
             _fmt_price_short(lo_warr) if lo_warr is not None else "—",
             _fmt_price_short(hi_warr) if hi_warr is not None else "—"))
    return {"displayed": len(rows), "warr": len(warr_rows), "bare": len(bare_rows), "median_warr": med_warr}


if __name__ == "__main__":
    build()
