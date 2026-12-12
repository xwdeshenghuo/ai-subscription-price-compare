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

2026-12-11 收尾(双审计终裁):
- 比价行静态化:构建把全部展示行直接写进 index.html 的 <tbody>(价格升序),
  Tab 按钮与计数同步静态输出;JS 按默认(直充)重渲染。静态行与 JS 行同款式,
  构建守卫校验行数一致。
- 模式标注:每行一个 mode(直充带质保/裸低价),只按标题是否写明质保判定,
  不编造、不核实第三方质保;静态行与 PRICES_DATA 共用同一规则。
- 六大厂矩阵顺序(模板内重排):Plus(有货有内容)→Gemini(店内在售 ¥146)→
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
import re
import statistics
from datetime import datetime, timezone, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
SITE_URL = "https://shukaplanet.com/"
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
    """把今日库存快照追加进 stock_history.jsonl,供红线 2(连续 3 天库存未知)以后执行。
    按 date_str 幂等:同一天已有记录则不再重复追加。"""
    p = os.path.join(BASE, "stock_history.jsonl")
    existing = load_stock_history()
    if any(date_str in m for m in existing.values()):
        return 0
    lines = []
    for it in items:
        key = "%s|%s" % (it.get("shop") or "", it.get("title") or "")
        sk, _ = own_stock(it) if is_own(it) else parse_stock(it.get("stock"))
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
    hist_dates = sorted({d for m in hist.values() for d in m})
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
    text = re.sub(r"`([^`]+?)`", r'<code class="px-1 py-0.5 rounded bg-paper border border-line text-[13px]">\1</code>', text)
    text = re.sub(r"\[([^\]]+?)\]\((https?://[^)\s]+?)\)",
                  r'<a href="\2" target="_blank" rel="noopener noreferrer" class="text-emeraldbrand font-medium hover:underline">\1</a>', text)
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
            out.append('<p class="text-sm leading-relaxed text-ink/85 mt-3">%s</p>' % _md_inline(" ".join(buf)))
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
                out.append('<pre class="mt-4 p-4 rounded-xl bg-obsidian text-white text-xs overflow-x-auto"><code>%s</code></pre>'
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
            cls = {1: "font-serif text-2xl font-bold text-ink mt-8 mb-2",
                   2: "font-serif text-xl font-bold text-ink mt-8 mb-2",
                   3: "font-serif text-lg font-bold text-ink mt-6 mb-2"}[lv]
            out.append('<h%d class="%s">%s</h%d>' % (lv, cls, _md_inline(m.group(2)), lv))
            continue
        if line.strip() == "---":
            flush_para()
            close_list()
            out.append('<hr class="my-6 border-line" />')
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            flush_para()
            if list_tag != "ul":
                close_list()
                out.append('<ul class="list-disc pl-5 mt-3 space-y-1.5 text-sm leading-relaxed text-ink/85">')
                list_tag = "ul"
            out.append("<li>%s</li>" % _md_inline(m.group(1)))
            continue
        m = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        if m:
            flush_para()
            if list_tag != "ol":
                close_list()
                out.append('<ol class="list-decimal pl-5 mt-3 space-y-1.5 text-sm leading-relaxed text-ink/85">')
                list_tag = "ol"
            out.append("<li>%s</li>" % _md_inline(m.group(1)))
            continue
        close_list()
        buf.append(line.strip())
    if in_code:  # 未闭合的代码块,照原样输出
        out.append('<pre class="mt-4 p-4 rounded-xl bg-obsidian text-white text-xs overflow-x-auto"><code>%s</code></pre>'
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
    """博客页外壳:v4 视觉(暖白底/宋体标题/墨色/翡翠绿),与 index.html 同款顶栏与页脚。
    root 为到站根的相对路径:文章页 ../../,列表页 ../。"""
    return """<!DOCTYPE html>
<html lang="zh-CN" class="scroll-smooth">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} · 数卡星球</title>
  <meta name="description" content="{desc}" />
  <link rel="canonical" href="{url}" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="数卡星球" />
  <meta property="og:title" content="{title} · 数卡星球" />
  <meta property="og:description" content="{desc}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:locale" content="zh_CN" />
  <link rel="stylesheet" href="{root}assets/tailwind-v4.css" />
  <style>
    body {{ background-color: #FAF9F5; color: #1C1B19; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }}
    .tabular-nums {{ font-variant-numeric: tabular-nums; }}
    .soft-card {{ box-shadow: 0 6px 20px -10px rgba(28, 27, 25, 0.06); }}
  </style>
</head>
<body class="font-sans selection:bg-champagne/25 selection:text-ink">
  <header class="sticky top-0 z-40 h-14 bg-paper/90 backdrop-blur-md border-b border-line">
    <div class="max-w-[1200px] mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-3">
      <a href="{root}" class="flex items-center gap-2.5 shrink-0">
        <span class="relative flex h-2.5 w-2.5">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emeraldbrand opacity-50"></span>
          <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-emeraldbrand"></span>
        </span>
        <span class="font-serif font-bold text-base tracking-tight text-ink">数卡星球</span>
        <span class="hidden sm:inline-block text-[11px] px-2 py-0.5 rounded-md bg-white border border-line text-muted font-medium">AI 严选枢纽</span>
      </a>
      <nav class="hidden md:flex items-center gap-6 text-[13px] font-medium text-muted">
        <a href="{root}#flagship" class="hover:text-ink transition-colors">6大厂严选</a>
        <a href="{root}#compare" class="hover:text-ink transition-colors">全网比价</a>
        <a href="{root}#infra" class="hover:text-ink transition-colors">出海基建</a>
        <a href="{root}#tools" class="hover:text-ink transition-colors">排障工具</a>
      </nav>
      <div class="flex items-center gap-2.5 shrink-0">
        <a href="{tg}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-obsidian text-white text-xs font-medium hover:bg-obsidian/85 transition-colors">
          <span>TG 日报</span>
          <span class="text-champagne">@wzrjjl</span>
        </a>
      </div>
    </div>
  </header>
  <main class="max-w-[1200px] mx-auto px-4 sm:px-6 pb-20">
    <div class="mt-4 mb-4 px-3.5 py-2 rounded-xl bg-white border border-line text-[11.5px] text-muted flex flex-wrap items-center justify-between gap-2">
      <span><strong class="text-ink font-medium">透明披露：</strong>本站由「数卡星球」维护，自营严选与独立第三方比价完全分开标注，公开算账、不卖黑卡。</span>
    </div>
{body}
  </main>
  <footer class="border-t border-line bg-white py-10 px-4 sm:px-6">
    <div class="max-w-[1200px] mx-auto flex flex-col md:flex-row items-start md:items-center justify-between gap-4 text-xs text-muted">
      <div class="space-y-1 max-w-2xl">
        <div class="font-serif font-bold text-sm text-ink">数卡星球 · AI 订阅严选与出海枢纽</div>
        <p class="leading-relaxed">
          透明披露：本站由「数卡星球」维护，每日 11:00 自动抓取公开报价。标注「自营」为本站关联店铺，其余均为独立第三方，保留原始直达入口。价格与库存以商家实际下单页为准。
        </p>
      </div>
      <div class="flex flex-col sm:items-end gap-1.5 shrink-0">
        <a href="{tg}" target="_blank" rel="noopener noreferrer" class="font-medium text-ink hover:text-emeraldbrand transition-colors">
          Telegram 每日行情与售后频道 @wzrjjl ↗
        </a>
        <span class="text-[11px] text-muted/80">© 2026 数卡星球 Shuka Planet. All rights reserved.</span>
      </div>
    </div>
  </footer>
</body>
</html>""".format(title=esc(title), desc=esc(desc), body=body, root=root, tg=TG_CHANNEL_URL, url=url)


def _article_body(post, html_body, root):
    return """
    <article class="max-w-[720px] mx-auto pt-6">
      <div class="flex flex-wrap items-center gap-2 text-[11px] font-medium">
        <span class="px-2 py-0.5 rounded-md bg-emerald-50 text-emeraldbrand border border-emerald-200/70">{cat}</span>
        <span class="text-muted tabular-nums">{date}</span>
        <a href="{root}posts/" class="text-muted hover:text-ink">← 全部文章</a>
      </div>
      <h1 class="font-serif text-2xl sm:text-3xl font-bold text-ink tracking-tight leading-snug mt-4">{title}</h1>
      <p class="text-sm text-muted mt-3 leading-relaxed">{excerpt}</p>
      <div class="mt-6 pt-2 border-t border-line">{body}</div>
      <div class="mt-10 p-4 sm:p-5 rounded-2xl bg-white border border-line soft-card">
        <div class="text-xs font-bold text-ink">相关入口</div>
        <div class="mt-3 flex flex-wrap items-center gap-2">
          <a href="{site}" target="_blank" rel="noopener noreferrer" class="px-4 py-2 rounded-xl bg-obsidian text-white text-xs font-medium hover:bg-obsidian/85 transition-colors">查看实时比价 →</a>
          <a href="{tg}" target="_blank" rel="noopener noreferrer" class="px-4 py-2 rounded-xl bg-white border border-line text-ink text-xs font-medium hover:border-ink/30 transition-colors">TG 每日行情 @wzrjjl ↗</a>
        </div>
      </div>
    </article>""".format(cat=esc(post["category"]), date=esc(post["date"]), root=root,
                         title=esc(post["title"]), excerpt=esc(post["excerpt"]),
                         body=html_body, site=SITE_URL, tg=TG_CHANNEL_URL)


def _list_body(posts):
    cats = sorted({p["category"] for p in posts})
    chips = ['<button type="button" data-cat="全部" class="cat-chip px-3.5 py-1.5 rounded-full text-xs font-medium bg-obsidian text-white transition-colors">全部 <span class="opacity-70 ml-0.5 tabular-nums">%d</span></button>' % len(posts)]
    for c in cats:
        n = sum(1 for p in posts if p["category"] == c)
        chips.append('<button type="button" data-cat="%s" class="cat-chip px-3.5 py-1.5 rounded-full text-xs font-medium bg-white border border-line text-muted hover:text-ink transition-colors">%s <span class="opacity-70 ml-0.5 tabular-nums">%d</span></button>'
                     % (esc(c), esc(c), n))
    items = []
    for p in posts:
        items.append("""
      <a href="./{slug}/" data-cat="{cat}" class="post-item block bg-white rounded-2xl border border-line p-5 soft-card hover:border-ink/25 transition-colors">
        <div class="flex flex-wrap items-center gap-2 text-[11px] font-medium">
          <span class="px-2 py-0.5 rounded-md bg-emerald-50 text-emeraldbrand border border-emerald-200/70">{cat}</span>
          <span class="text-muted tabular-nums">{date}</span>
        </div>
        <h2 class="font-serif text-lg font-bold text-ink mt-2.5 leading-snug">{title}</h2>
        <p class="text-xs sm:text-sm text-muted mt-1.5 leading-relaxed">{excerpt}</p>
      </a>""".format(slug=esc(p["slug"]), cat=esc(p["category"]), date=esc(p["date"]),
                     title=esc(p["title"]), excerpt=esc(p["excerpt"])))
    return """
    <section class="pt-6">
      <h1 class="font-serif text-2xl sm:text-3xl font-bold text-ink tracking-tight">排障与避坑文章</h1>
      <p class="text-xs sm:text-sm text-muted mt-2">海外 AI 订阅绑卡、付款、封号的实操排查，只写核实过的做法，不卖课、不喊口号。</p>
      <div id="catChips" class="flex flex-wrap items-center gap-1.5 mt-5">
        {chips}
      </div>
      <div id="postList" class="mt-5 grid grid-cols-1 gap-4">
        {items}
      </div>
      <div id="postEmpty" class="hidden py-12 text-center bg-white rounded-2xl border border-line text-xs text-muted">这个分类下暂无文章。</div>
    </section>
    <script>
      document.querySelectorAll("#catChips .cat-chip").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var cat = btn.dataset.cat;
          document.querySelectorAll("#catChips .cat-chip").forEach(function (b) {{
            b.className = b === btn
              ? "cat-chip px-3.5 py-1.5 rounded-full text-xs font-medium bg-obsidian text-white transition-colors"
              : "cat-chip px-3.5 py-1.5 rounded-full text-xs font-medium bg-white border border-line text-muted hover:text-ink transition-colors";
          }});
          var shown = 0;
          document.querySelectorAll("#postList .post-item").forEach(function (el) {{
            var ok = cat === "全部" || el.dataset.cat === cat;
            el.classList.toggle("hidden", !ok);
            if (ok) shown++;
          }});
          document.getElementById("postEmpty").classList.toggle("hidden", shown > 0);
        }});
      }});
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
    kept, flog, fstats = whitelist_filter(items, date_str, return_stats=True)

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
            "mode": mode_of(cat, it.get("title") or ""),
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

    # 4i) 排障卡片:无来源的 90% 已在模板里删掉,此处只做回归守卫(模板再出现即报错)
    if "90% 并非余额不足" in page:
        raise ValueError("模板里出现无来源的排障 90% 表述,请先在模板里删掉再构建")

    # 4j) 出海基建:未接入的联盟槽位(#affiliate-*) -> 即将接入,不放死链
    for ph in ("#affiliate-card-2",):  # 野卡(已停卡)/接码/住宅IP槽位已撤,不再占位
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

    # 4l) V4.1 任务一:直通车与免责栏是模板里的静态段,必须随构建保留,丢了就报错不写出
    for marker in ("id=\"direct-express\"", "服务说明与售后边界", "rel=\"canonical\"", "先看清分类再比价"):
        if marker not in page:
            raise SystemExit("构建中止:模板缺少 %s,先修 template_v2.html" % marker)

    # 4m) 比价行静态化(2026-12-11 终裁根治项):报价行原是 JS 渲染,爬虫/无 JS 方看不到价格。
    # 本构建把全部展示行直接写进 <tbody>(价格升序,与 JS 默认排序一致),Tab 按钮与计数
    # 也同步静态输出;JS 在 body 末尾同步执行、首屏绘制前按默认(直充)重渲染,无可见跳变。
    tab_counts = {t: (len(rows) if t == "全部" else sum(1 for r in rows if r["category"] == t))
                  for t in TEMPLATE_TABS}
    page = must_replace(
        page,
        '        <div id="compareTabs" class="flex flex-wrap items-center gap-1.5">\n          <!-- JS 渲染 -->\n        </div>',
        '        <div id="compareTabs" class="flex flex-wrap items-center gap-1.5">\n          %s\n        </div>' % tabs_html_static(tab_counts),
        "静态 Tab 按钮")
    page = must_replace(
        page,
        '          <tbody id="compareTableBody" class="divide-y divide-line">\n            <!-- JS 渲染 -->\n          </tbody>',
        '          <tbody id="compareTableBody" class="divide-y divide-line">%s\n          </tbody>'
        % "".join(row_html_table(r) for r in rows),
        "静态报价行")
    page = must_replace(page, '<strong id="compareCount" class="text-ink">加载中…</strong>',
                        '<strong id="compareCount" class="text-ink">%d</strong>' % len(rows), "静态计数")
    # 静态化回归守卫:只数 <tbody> 里的行(JS 源码里有同款字符串,全页数会多 1 条);
    # 行数须与展示数一致,两种模式标注须都在
    tb_start = page.index('<tbody id="compareTableBody"')
    tb_end = page.index('</tbody>', tb_start)
    n_static = page[tb_start:tb_end].count('<tr class="hover:bg-paper/70 transition-colors">')
    if n_static != len(rows):
        raise SystemExit("构建中止:静态报价行 %d 条,与展示 %d 条不一致" % (n_static, len(rows)))
    if "直充带质保" not in page or "裸低价" not in page:
        raise SystemExit("构建中止:静态行缺少模式标注(直充带质保/裸低价)")

    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)

    # 5) 博客(独立构建,每日重建不丢页) + sitemap(含博客 URL)
    blog_urls = build_blog()
    all_urls = [(SITE_URL, date_str, "daily", "1.0")]
    all_urls += [(u["url"], u["lastmod"], "weekly", "0.8") for u in blog_urls]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join('  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq>'
                         '<priority>%s</priority></url>\n' % u for u in all_urls)
               + '</urlset>\n')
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
    print("模式: 直充带质保 %d 条 / 裸低价 %d 条(仅按标题判定,本站不核实第三方质保)"
          % (sum(1 for r in rows if r["mode"] == "直充带质保"),
             sum(1 for r in rows if r["mode"] == "裸低价")))
    print("静态行: index.html 内报价 <tr> %d 条(与展示数一致,爬虫可见)" % n_static)
    print("直充中位价(过滤后): %s | 成品号最低有货价: %s"
          % (med_direct_str, ("¥%g" % fin_min) if fin_min is not None else "无"))
    print("自营行: %s" % [("%s ¥%g" % (r["shop"], r["price"])) for r in rows if r["isOwn"]])
    print("写出: %s (%d 字节) / %s" % (out_html, os.path.getsize(out_html), out_sitemap))

    # 6) 同步构建 v5 预览页(使用同一份真实数据与过滤结果)
    build_v5(prices_path=prices_path, out_html="preview-v5/index.html", is_preview=True,
             _ctx={"data": data, "kept": kept, "fstats": fstats, "date_str": date_str})
    return {"displayed": len(rows), "median_direct": med_direct, "fin_min": fin_min}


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


def _v5_header(root):
    return (
        '<header class="site-head">\n'
        '  <div class="wrap">\n'
        '    <a class="brand" href="#top">\n'
        '      <span class="brand-name">数卡星球</span>\n'
        '      <span class="brand-sub">海外 AI 订阅严选与排障</span>\n'
        '    </a>\n'
        '    <nav class="nav" aria-label="主导航">\n'
        '      <a href="#quotes">严选报价</a>\n'
        '      <a href="#diag">报错速查</a>\n'
        '      <a href="#vendors">六大厂</a>\n'
        '      <a href="#method">数据与方法</a>\n'
        '      <a href="%sposts/">排障文章</a>\n'
        '    </nav>\n'
        '    <a class="head-tg" href="%s" target="_blank" rel="noopener noreferrer">\n'
        '      %s<span>TG 日报</span><span class="handle">@wzrjjl</span>\n'
        '    </a>\n'
        '  </div>\n'
        '</header>' % (root, TG_CHANNEL_URL, TG_SVG)
    )


def _v5_footer(root):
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
        '        <a href="#quotes">ChatGPT Plus 严选报价</a>\n'
        '        <a href="#diag">常见付款与账号报错速查</a>\n'
        '        <a href="%sposts/">排障文章归档</a>\n'
        '        <a href="#method">数据来源与过滤方法</a>\n'
        '        <a href="#warranty">服务说明与售后边界</a>\n'
        '        <a href="%s" target="_blank" rel="noopener noreferrer">Telegram 每日行情与售后 @wzrjjl ↗</a>\n'
        '      </div>\n'
        '    </div>\n'
        '    <div class="copy">\n'
        '      <span>© 2026 数卡星球 Shuka Planet</span>\n'
        '      <span>静态构建 · 数据公开可核验</span>\n'
        '    </div>\n'
        '  </div>\n'
        '</footer>' % (root, TG_CHANNEL_URL)
    )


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
    ordered = sorted(warr_rows, key=lambda r: (r["price"], r["isOwn"]))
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
        sk, sk_txt = own_stock(it) if own else parse_stock(it.get("stock"))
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
    # 自营置顶,其余价格升序
    rows.sort(key=lambda r: (not r["isOwn"], r["price"]))

    warr_rows = [r for r in rows if r["mode"] == "直充带质保"]
    bare_rows = [r for r in rows if r["mode"] != "直充带质保"]
    warr_prices = [r["price"] for r in warr_rows]
    med_warr = statistics.median(warr_prices) if warr_prices else None
    lo_warr = min(warr_prices) if warr_prices else None
    hi_warr = max(warr_prices) if warr_prices else None
    warr_shops = len({r["shop"] for r in warr_rows})

    own_row = next((r for r in rows if r["isOwn"]), None)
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
        "{{FOOTER}}": _v5_footer(root),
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
        "{{GEMINI_PRICE}}": "146",
        "{{GEMINI_DATE}}": "2026-12-09",
        "{{TRACKER_DATE}}": esc(tracker_date),
        "{{FUNNEL}}": _render_funnel_v5(meta, fstats),
    }
    page = tpl
    for k, v in replacements.items():
        if k not in page:
            raise ValueError("v5 模板缺少占位符: %s" % k)
        page = page.replace(k, v)

    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", page)
    if leftover:
        raise SystemExit("构建中止:v5 页面存在未替换占位符 %r" % leftover)
    if ('<link rel="canonical" href="%s" />' % canonical) not in page:
        raise SystemExit("构建中止:v5 页面 canonical 校验失败")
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
