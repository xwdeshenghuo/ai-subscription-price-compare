#!/usr/bin/env python3
"""推广矩阵第四批(2026-12-13):报错码逐页/工具页/MCP/导航提交包/数据集文档。
由 extras_pages.build_extras 调用,数字来自当日真实报价,不编造。
对应 promotion-methods.md:#18 #38 #76-#81 #108 #124 #141 #144 #147 #148 #149 #151 #184 #195-#198 #203
"""
import collections
import json
import os
import statistics

SITE = "https://shukaplanet.com/"


def build_batch4(page, write, st, kept, date_str, esc, errors, tool_css):
    urls_before = None  # page() 自行收集 url
    med = st["warr_med"]

    # ---- #124 报错码逐个一页(长尾搜索) ----
    slugs = ["card-declined", "insufficient-funds", "authentication-required",
             "billing-address-mismatch", "region-not-supported",
             "subscription-already-active", "too-many-attempts",
             "payment-method-not-supported"]
    for (err, expl), slug in zip(errors, slugs):
        body = ("<p>报错原文：<code>%s</code></p><h2>是什么意思 / 先查什么</h2><p>%s</p>"
                "<h2>排查顺序</h2><ol><li>先停下，不要短时间反复重试，避免触发风控。</li>"
                "<li>按上面要点逐项核对：发卡行境外线上支付、3DS 验证、账单地址、账号与支付地区。</li>"
                "<li>改完一项再试一次；连续失败就换路径，不要换着卡连刷。</li></ol>"
                "<p>其他报错见<a href=\"../error-codes/\">付款报错词典</a>。</p>"
                % (esc(err), esc(expl)))
        page("guide/error-%s/" % slug,
             "ChatGPT 报错「%s」是什么意思，怎么解决" % err,
             "ChatGPT 付款出现 %s 时的原因与排查顺序。数卡星球整理。" % err,
             tool_css + body, "../../")

    # ---- #141 订阅地区选择器(用今日真实地区样本) ----
    regions_json = json.dumps(
        [{"name": k, "n": v[0], "med": v[1], "lo": v[2], "hi": v[3]}
         for k, v in st["regions"].items()], ensure_ascii=False)
    body = tool_css + """
<p>地区是商家标题的说法，本站不逐单核实交付地区。下面按今日公开报价的地区样本（__DATE__）帮你缩小范围，样本少的地区结论要打折。</p>
<label>你的预算上限（元/月）</label><input id="budget" type="number" value="125">
<label>你更看重</label><select id="pref">
<option value="stable">稳定优先（样本多、中位价附近）</option>
<option value="cheap">便宜优先（中位价低）</option></select>
<div class="out" id="out"></div>
<p>直充带质保今日中位价 ¥__MED__。完整报价见<a href="../../#quotes">严选报价</a>。</p>
<script>
var R=__REGIONS__;
function calc(){var b=+budget.value||0,p=pref.value;
var list=R.filter(function(r){return r.med<=b;});
list.sort(function(a,c){return p==='cheap'?a.med-c.med:c.n-a.n;});
out.innerHTML=list.length?('预算内可选地区样本：<br>'+list.map(function(r){
return '<b>'+r.name+'</b> 中位价 ¥'+r.med+'（'+r.n+' 条，区间 ¥'+r.lo+'–'+r.hi+'）';}).join('<br>')
+'<br>下单前逐字看详情页的质保与地区说明。')
:'今日样本里没有中位价在预算内的地区，放宽预算或看<a href="../../#quotes">严选报价</a>。';}
budget.addEventListener('input',calc);pref.addEventListener('change',calc);calc();
</script>""".replace("__DATE__", date_str).replace("__MED__", str(med)).replace("__REGIONS__", regions_json)
    page("tools/region-selector/", "ChatGPT Plus 订阅地区选择器：按预算选地区档",
         "按预算与稳定性偏好，用今日公开报价的地区样本中位价选订阅地区。数卡星球整理，数据每日更新。",
         body, "../../")

    # ---- #144 库存/缺货监控页(每日快照口径,非实时) ----
    plat = collections.Counter()
    plat_stock = collections.Counter()
    plat_prices = collections.defaultdict(list)
    for it in kept:
        p = it.get("platform") or "未知平台"
        plat[p] += 1
        if (it.get("stock") or "") == "有货":
            plat_stock[p] += 1
        if it.get("price") is not None:
            plat_prices[p].append(float(it["price"]))
    rows = "".join(
        "<tr><td>%s</td><td>%d 条</td><td>%d 条标注有货</td><td>¥%s</td></tr>"
        % (esc(p), n, plat_stock[p],
           round(statistics.median(plat_prices[p]), 2) if plat_prices[p] else "-")
        for p, n in plat.most_common())
    page("tools/stock-monitor/", "ChatGPT Plus 各平台库存与报价",
         "按平台统计今日公开报价总数和标注有货的数量，每日更新。库存以下单页为准。数卡星球整理。",
         tool_css + ("<p>以下为 %s 采集的公开报价，库存可能随时变化。"
                     "“标注有货”仅表示采集时商家这样标注。未标注时库存未知，购买前请在商家页面确认。</p>"
                     "<table><tr><th>平台</th><th>报价总数</th><th>标注有货</th><th>样本中位价</th></tr>%s</table>"
                     "<p>直充带质保今日中位价 ¥%s，完整报价见<a href=\"../../#quotes\">严选报价</a>。"
                     "缺货时可等待补货，或查看交付方式和质保条件相同的其他报价。整理：数卡星球。</p>"
                     % (date_str, rows, med)), "../../")

    # ---- #147 订阅对比海报生成器(canvas 本地生成,带水印) ----
    body = tool_css + """
<p>生成一张今日行情海报（PNG），图上带数卡星球水印，可转发到群里。全部在你的浏览器本地生成，不上传。</p>
<button id="dl">下载海报 PNG</button>
<div class="out">今日（__DATE__）直充带质保中位价 ¥__MED__。</div>
<canvas id="cv" width="1200" height="630" style="max-width:100%;border:1px solid #ddd"></canvas>
<script>
var cv=document.getElementById('cv'),x=cv.getContext('2d');
x.fillStyle='#f7f5ef';x.fillRect(0,0,1200,630);
x.fillStyle='#1c2b21';x.font='54px sans-serif';x.fillText('数卡星球 · 今日行情',70,130);
x.fillStyle='#333';x.font='40px sans-serif';x.fillText('__DATE__ ChatGPT Plus 直充带质保',70,230);
x.fillStyle='#1c2b21';x.font='96px sans-serif';x.fillText('中位价 ¥__MED__',70,360);
x.fillStyle='#555';x.font='36px sans-serif';x.fillText('样本来自公开报价，质保按商家标注统计',70,450);
x.fillStyle='#888';x.font='32px sans-serif';x.fillText('shukaplanet.com',70,560);
document.getElementById('dl').onclick=function(){var a=document.createElement('a');
a.download='shukaplanet-__DATE__.png';a.href=cv.toDataURL('image/png');a.click();};
</script>""".replace("__DATE__", date_str).replace("__MED__", str(med))
    page("tools/poster/", "AI 订阅行情海报生成器：今日中位价一键出图",
         "一键生成带水印的今日 ChatGPT Plus 行情海报 PNG，本地生成不上传。数卡星球整理。",
         body, "../../")

    # ---- #149 多币种订阅价换算(汇率用户按银行填,不冒充实时) ----
    body = tool_css + """
<p>把海外订阅的当地货币价换算成人民币，再和今日直充带质保中位价 ¥__MED__ 对照。汇率请按你银行的实际扣款汇率填，预填值只是示例、不是实时汇率。</p>
<label>订阅价格（当地货币）</label><input id="amt" type="number" value="20" step="0.01">
<label>币种</label><select id="cur">
<option value="7.20">美元 USD（示例汇率 7.20）</option>
<option value="7.80">欧元 EUR（示例汇率 7.80）</option>
<option value="9.10">英镑 GBP（示例汇率 9.10）</option>
<option value="0.048">日元 JPY（示例汇率 0.048）</option>
<option value="0.92">港币 HKD（示例汇率 0.92）</option></select>
<label>汇率（人民币 / 当地货币，按银行实际填）</label><input id="fx" type="number" value="7.20" step="0.0001">
<label>税率（百分比，不确定填 0）</label><input id="tax" type="number" value="0" step="0.1">
<div class="out" id="out"></div>
<script>
var MED=__MED__;
function calc(){var a=+amt.value||0,f=+fx.value||0,t=+tax.value||0;
var cny=a*f*(1+t/100),diff=cny-MED;
if(MED===null){out.textContent='换算约 ¥'+cny.toFixed(2)+' / 月，暂无可比样本。';return;}
out.innerHTML='换算约 <b>¥'+cny.toFixed(2)+' / 月</b>，比今日直充带质保中位价 ¥'+MED+
(diff>=0?' 贵 ¥'+diff.toFixed(2):' 便宜 ¥'+(-diff).toFixed(2))+'。完整报价见<a href="../../#quotes">严选报价</a>。';}
cur.addEventListener('change',function(){fx.value=cur.value;calc();});
document.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc)});calc();
</script>""".replace("__MED__", str(med))
    page("tools/currency-converter/", "多币种订阅价换算：海外 AI 订阅人民币实际成本",
         "美元、欧元、英镑、日元、港币订阅价换算人民币，与今日直充中位价对照。数卡星球整理。",
         body, "../../")

    # ---- #151 订阅清单导出 CSV(本地) ----
    body = tool_css + """
<p>把你的订阅一行一个填进来（名称,月价,到期日），算月总花费并导出 CSV。数据只在浏览器本地，不上传。</p>
<label>订阅清单（每行：名称,月价,到期日）</label>
<textarea id="list" rows="6" style="width:100%;max-width:520px;padding:10px;font-size:15px;box-sizing:border-box;border:1px solid #d8d8d2;border-radius:8px">ChatGPT Plus,,
YouTube Premium,,</textarea>
<div class="out" id="out"></div>
<button id="dl">导出 CSV</button>
<script>
function rows(){return list.value.split('\\n').map(function(s){return s.trim();})
.filter(Boolean).map(function(s){var p=s.split(',');return{name:p[0]||'',price:+p[1]||0,expiry:p[2]||''};});}
function calc(){var r=rows(),t=r.reduce(function(s,i){return s+i.price;},0);
out.innerHTML='共 '+r.length+' 个订阅，月总花费 <b>¥'+t.toFixed(2)+'</b>，年化约 ¥'+(t*12).toFixed(2)+'。';}
list.addEventListener('input',calc);calc();
document.getElementById('dl').onclick=function(){
var csv='名称,月价,到期日\\n'+rows().map(function(i){return i.name+','+i.price+','+i.expiry;}).join('\\n');
var a=document.createElement('a');a.download='subscriptions.csv';
a.href=URL.createObjectURL(new Blob(['\\ufeff'+csv],{type:'text/csv'}));a.click();};
</script>"""
    page("tools/subscription-list/", "订阅清单管理：月总花费计算与 CSV 导出",
         "列出你的 AI 与流媒体订阅，算月/年总花费，导出 CSV。本地处理不上传。数卡星球整理。",
         body, "../../")

    # ---- #148 到期提醒(本地存储) ----
    body = tool_css + """
<p>填订阅到期日，页面算还剩几天并存在你浏览器本地，下次打开还在。到期前对照当日中位价再续，别按旧价下单。</p>
<label>订阅名称</label><input id="name" type="text" value="ChatGPT Plus">
<label>到期日</label><input id="expiry" type="date">
<div class="out" id="out"></div>
<button id="save">保存到本机</button>
<script>
(function(){
const name=document.getElementById('name'), expiry=document.getElementById('expiry'), out=document.getElementById('out');
try{const s=JSON.parse(localStorage.getItem('shuka-expiry'));if(s){name.value=s.name;expiry.value=s.expiry;}}catch(e){}
function calc(){
 if(!expiry.value){out.textContent='选到期日后显示剩余天数。';return;}
 const now=new Date(),today=Date.UTC(now.getFullYear(),now.getMonth(),now.getDate());
 const d=(expiry.valueAsNumber-today)/86400000;
 out.textContent=name.value+' '+(d>0?'还剩 '+d+' 天到期':d===0?'今天到期':'已过期 '+(-d)+' 天')+'。当前 Plus 直充带质保中位价 ¥__MED__。';
}
[name,expiry].forEach(i=>i.addEventListener('input',calc));calc();
document.getElementById('save').onclick=function(){
 if(!expiry.value||!name.value.trim()){out.textContent='请填写名称和到期日。';return;}
 try{localStorage.setItem('shuka-expiry',JSON.stringify({name:name.value,expiry:expiry.value}));
 calc();out.textContent+='已保存到本机浏览器。';
 window.shukaTrack?.('renewal_reminder');}catch(e){out.textContent='本机存储不可用，请检查浏览器设置。';}
};
})();
</script>""".replace("__MED__", str(med))
    page("tools/expiry-reminder/", "AI 订阅到期提醒：还剩几天、续费前对照中位价",
         "填到期日算剩余天数，本地保存；续费前对照今日直充中位价。数卡星球整理。",
         body, "../../")
    return True


def build_batch4_docs(write, st, date_str):
    """#18/#195-198 MCP 服务与清单、#76-81/#203 导航提交包、#38 数据集卡、#108 签名模板。"""
    med = st["warr_med"]
    # 自营口径同源 own_products.json 生成,防构建回滚成旧的只写Plus口径(2026-12-13隐患修复)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "own_products.json"), encoding="utf-8") as f:
        own_data = json.load(f)
    own_line = "、".join("%s ¥%s" % (p["name"], p["price"])
                         for p in own_data["products"])

    # ---- MCP Server(标准库 JSON-RPC over stdio,零依赖) ----
    write("examples/mcp_price_server.py", '''#!/usr/bin/env python3
"""数卡星球 MCP 查价服务:让 AI 客户端(MCP)直接查今日 AI 订阅行情。
零依赖,JSON-RPC over stdio。工具:get_price_stats / search_prices。
数据来源 https://shukaplanet.com/api/stats.json 与 /api/prices.json,引用注明来源:数卡星球。
本地运行: python3 mcp_price_server.py
客户端配置示例见 docs/mcp.md。提交各 MCP 目录前先按目录规则核对。"""
import json
import sys
import urllib.request

STATS = "https://shukaplanet.com/api/stats.json"
PRICES = "https://shukaplanet.com/api/prices.json"
TOOLS = [
    {"name": "get_price_stats",
     "description": "今日 ChatGPT Plus 直充带质保报价统计:样本数、中位价、区间(人民币)。来源:数卡星球 shukaplanet.com",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "search_prices",
     "description": "按关键词搜今日严选公开报价(仅返回与网站口径一致的 included=true 样本;可选 direct_only=true 仅查直充带质保)。来源:数卡星球",
     "inputSchema": {"type": "object", "properties": {
         "keyword": {"type": "string"},
         "limit": {"type": "integer", "default": 5},
         "direct_only": {"type": "boolean", "default": False}},
         "required": ["keyword"]}},
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-mcp/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def call_tool(name, args):
    if name == "get_price_stats":
        d = fetch(STATS)
        dw = d["direct_warranty"]
        return ("今日(%s)直充带质保 %d 条,中位价 ¥%s,区间 ¥%s-%s。"
                "完整报告与复算:https://shukaplanet.com/reports/chatgpt-plus-price-report/ (来源:数卡星球)" % (
                d["date"], dw["count"], dw["median_cny"], dw["min_cny"], dw["max_cny"]))
    if name == "search_prices":
        kw = str(args.get("keyword", "")).strip()
        limit = max(1, min(20, int(args.get("limit", 5))))
        direct_only = bool(args.get("direct_only", False))
        items = [i for i in fetch(PRICES)["items"]
                 if i.get("included") is True
                 and i.get("price") is not None
                 and (not direct_only or i.get("direct") is True)
                 and (not kw or kw.lower() in (i.get("title") or "").lower()
                      or kw.lower() in (i.get("delivery") or "").lower())]
        items.sort(key=lambda i: i["price"])
        lines = ["¥%s [%s|%s] %s %s" % (
                 i["price"], i.get("mode", ""), i.get("warranty", ""),
                 i.get("shop", ""), (i.get("title") or "")[:55])
                 for i in items[:limit]]
        scope = "直充带质保严选" if direct_only else "全站严选"
        return ("%s含「%s」的报价 %d 条,最低 %d 条:\\n%s\\n来源:数卡星球 https://shukaplanet.com/reports/chatgpt-plus-price-report/ (价格库存以下单页为准)"
                % (scope, kw, len(items), len(lines), "\\n".join(lines) or "无"))
    raise ValueError("unknown tool: " + name)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        method, rid = req.get("method", ""), req.get("id")
        if rid is None:
            continue  # notification,不回复
        try:
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05",
                          "capabilities": {"tools": {}},
                          "serverInfo": {"name": "shukaplanet-price", "version": "1.0.0"}}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                p = req.get("params") or {}
                result = {"content": [{"type": "text",
                          "text": call_tool(p.get("name", ""), p.get("arguments") or {})}]}
            elif method == "ping":
                result = {}
            else:
                raise ValueError("unknown method: " + method)
            out = {"jsonrpc": "2.0", "id": rid, "result": result}
        except Exception as e:
            out = {"jsonrpc": "2.0", "id": rid,
                   "error": {"code": -32603, "message": str(e)}}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
''')

    # ---- MCP 目录提交清单(server.json 草稿,提交前按各目录现行格式核对) ----
    write("server.json", json.dumps({
        "name": "shukaplanet-price",
        "description": "ChatGPT Plus 等 AI 订阅每日公开报价查询:直充带质保中位价与关键词搜价。来源:数卡星球 shukaplanet.com",
        "version": "1.0.0",
        "homepage": SITE,
        "repository": "https://github.com/xwdeshenghuo/ai-subscription-price-compare",
        "license": "MIT",
        "tools": ["get_price_stats", "search_prices"],
        "note": "草稿:提交 MCP 官方 Registry/Glama/MCP.so/Smithery/PulseMCP 前,按各目录现行 schema 与规则核对后再交;不刷量、不重复提交。",
    }, ensure_ascii=False, indent=2) + "\n")

    write("docs/mcp.md",
          "# 数卡星球 MCP 查价服务\n\n"
          "让支持 MCP 的 AI 客户端直接查今日行情：直充带质保中位价（今日 ¥%s，%s）、按关键词搜报价。\n\n"
          "## 本地运行\n\n```bash\npython3 examples/mcp_price_server.py\n```\n\n"
          "零依赖（Python 标准库），JSON-RPC over stdio。工具：`get_price_stats`、`search_prices`。\n\n"
          "## 客户端配置示例\n\n```json\n{\n  \"mcpServers\": {\n    \"shukaplanet-price\": {\n"
          "      \"command\": \"python3\",\n"
          "      \"args\": [\"/path/to/mcp_price_server.py\"]\n    }\n  }\n}\n```\n\n"
          "## 数据与引用\n\n- 统计：https://shukaplanet.com/api/stats.json\n"
          "- 全部报价：https://shukaplanet.com/api/prices.json\n"
          "- OpenAPI：https://shukaplanet.com/openapi.json\n"
          "- 引用请注明来源：数卡星球 shukaplanet.com。价格库存以下单页为准。\n\n"
          "## 目录提交（待站长登录，逐个核规则）\n\n"
          "MCP 官方 Registry、Glama、MCP.so、Smithery、PulseMCP、魔搭 MCP 广场："
          "提交材料用仓库根 `server.json` 草稿，提交前按各目录现行格式核对；如实披露站长自营关系，不刷量。\n"
          % (med, date_str))

    # ---- 导航/比价站提交包(准备好,提交时逐站核规则;保账号:如实披露,不刷评) ----
    write("docs/submission-pack.md",
          "# 导航与比价站提交包（数卡星球）\n\n"
          "用途：CardNav、AIPricedb、PriceAI.io、全渠搜、智多星、模真真、棱镜比价、AI 工具导航站、"
          "SaaSHub、Product Hunt 等逐站提交时直接复制。提交前逐站核规则；如实披露站长自营；"
          "不刷评论、不重复提交同一站；需要登录/验证码的等站长本人。\n\n"
          "## 通用字段\n\n"
          "- 站名：数卡星球（Shuka Planet）\n"
          "- 官网：https://shukaplanet.com/\n"
          "- 一句话：海外 AI 订阅每日比价与付款排障站，按直充带质保/裸低价分口径标注报价。\n"
          "- 分类：AI 工具 / 价格比较 / 订阅服务\n"
          "- 标签：ChatGPT Plus 比价, AI 订阅, 代充行情, 绑卡排障, 价格中位数\n"
          "- TG：https://t.me/wzrjjl （每日行情日报）\n"
          "- 数据：https://shukaplanet.com/api/prices.json · https://shukaplanet.com/prices.csv\n\n"
          "## 中文简介（约 150 字）\n\n"
          "数卡星球每日整理 ChatGPT Plus 等海外 AI 订阅的公开报价，按「直充带质保」与「裸低价/成品号」"
          "分口径标注，给出中位价与区间（今日直充带质保中位价 ¥%s，%s）。站内有绑卡报错词典、"
          "地区价/成本计算器、避坑手册与公开数据 API。站长自营 16688 店「数卡星球」S833876 "
          "共 %d 件（%s，%s 实查），自营商品单独标注，"
          "导航/比价站只提交该 16688 店。本站与 OpenAI 等厂商无隶属关系，"
          "价格库存以下单页为准。\n\n"
          "## English (for SaaSHub / Product Hunt)\n\n"
          "- Name: Shuka Planet\n"
          "- Tagline: Daily AI subscription price comparison with warranty labelling\n"
          "- Description: Shuka Planet tracks public ChatGPT Plus listings daily and labels each by "
          "delivery type (direct top-up with warranty vs bare low-price), publishing the median price, "
          "payment troubleshooting guides, calculators and an open price API. "
          "The operator's own listing is labelled as such and priced at the market median. "
          "Independent site, not affiliated with OpenAI.\n\n"
          "## 提交清单（逐站打勾，记日期与结果）\n\n"
          "| 站 | 状态 | 日期 | 结果/链接 |\n|---|---|---|---|\n"
          "| CardNav | 待提交/维护 | | |\n| AIPricedb | 待提交/维护 | | |\n"
          "| PriceAI.io | 待提交/维护 | | |\n| 全渠搜 | 待提交/维护 | | |\n"
          "| 智多星卡券资源网 | 已收录待维护 | | |\n| 模真真/棱镜比价 | 已有收录页待维护 | | |\n"
          "| AI 工具导航站（逐个） | 待提交 | | |\n| SaaSHub | 待提交（需登录） | | |\n"
          "| Product Hunt | 待提交（需登录） | | |\n"
          % (med, date_str, len(own_data["products"]), own_line,
             own_data["updated"]))

    # ---- 数据集卡(Hugging Face 等,登录后上传;先备好) ----
    write("docs/dataset-card.md",
          "---\nlicense: mit\nlanguage:\n  - zh\ntags:\n  - chatgpt-plus\n  - price-comparison\n"
          "  - ai-subscription\npretty_name: 数卡星球 AI 订阅每日报价\n---\n\n"
          "# 数卡星球 AI 订阅每日报价数据集\n\n"
          "每日抓取的 ChatGPT Plus 等海外 AI 订阅公开报价，含店铺、标题、价格、平台与刷新时间，"
          "以及按日归档的快照。今日直充带质保中位价 ¥%s（%s）。\n\n"
          "## 文件\n\n- `prices.csv` / `api/prices.json`：当日全部报价\n"
          "- `data/snapshots/YYYY-MM-DD.json`：每日快照\n"
          "- 字段说明见仓库 `data/README.md`\n\n"
          "## 口径与局限\n\n- 直充带质保 = 分类为直充且商家标题写明质保；其余为裸低价/成品号，价格不可直接比。\n"
          "- 价格为抓取时公开标价，库存与最终价以下单页为准；站长自营商品如实标注。\n"
          "- 引用请注明来源：数卡星球 shukaplanet.com。\n"
          % (med, date_str))

    write("data/README.md",
          "# 数据字典\n\n来源：数卡星球 https://shukaplanet.com/ ，每日 11:02（北京时间）更新。\n\n"
          "| 字段 | 含义 |\n|---|---|\n"
          "| rank | 抓取源默认排序名次 |\n| shop | 店铺名 |\n| shop_url | 店铺链接（抓取源） |\n"
          "| title | 商品标题原文（质保/地区等口径以标题为准） |\n"
          "| variant | 抓取源分类（如 chatgpt/Codex/成品号） |\n"
          "| price | 标价（CNY） |\n| currency | 币种 |\n"
          "| stock | 抓取时库存标注（空=未标注，不等于缺货） |\n"
          "| score / score_type | 抓取源评分（口径未公开，仅参考） |\n"
          "| platform | 所在平台（16688/链动小铺/自建站等） |\n"
          "| source | 数据来源（cardnav/tracker） |\n| url | 商品链接 |\n"
          "| refreshed | 抓取刷新时间 |\n\n"
          "口径：直充带质保 = 分类直充且标题写明质保。引用注明来源与日期；价格库存以下单页为准。\n")

    write("CITATION.cff",
          "cff-version: 1.2.0\ntitle: \"数卡星球 AI 订阅每日报价数据\"\n"
          "message: \"引用本数据请注明来源：数卡星球 shukaplanet.com\"\n"
          "authors:\n  - name: \"数卡星球\"\nurl: \"https://shukaplanet.com/\"\n"
          "license: MIT\n")

    # ---- #108 邮件签名/名片模板 ----
    write("docs/brand-signature.md",
          "# 品牌签名模板（数卡星球）\n\n"
          "邮件签名：\n\n```\n数卡星球 · 海外 AI 订阅比价与排障\n"
          "官网 https://shukaplanet.com/ ｜ TG 每日行情 @wzrjjl\n```\n\n"
          "一句话介绍（各平台简介通用）：整理 AI 订阅每日行情与绑卡排障，署名数卡星球；"
          "不留联系方式的平台只写站名，让读者搜「数卡星球」。\n")
    return True
