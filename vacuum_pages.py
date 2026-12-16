#!/usr/bin/env python3
"""真空机会页+交叉页+回本计算器(2026-12-16上线)。
数据口径:自营价 own_products.json 2026-12-15实核(Plus¥122/Go埃及¥42/YouTube¥85等);
Plus直充带质保中位¥117(12条,2026-12-15站内口径);官方价为公开来源检索,冲突处标未核实。
每日构建自动生成并幂等补首页内链与站内搜索索引,失败不拖垮构建。"""
import html
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://shukaplanet.com"
CHECKED = "2026-12-16"

CSS = ("body{font-family:system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;"
       "max-width:860px;margin:0 auto;padding:24px 16px 64px;line-height:1.75;color:#1a1a1a}"
       "table{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}"
       "th,td{border:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}"
       "h1{font-size:24px;line-height:1.4}h2{font-size:18px;margin-top:32px}h3{font-size:16px;margin-top:20px}"
       ".answer{background:#f4f8f4;border-left:4px solid #2e7d32;padding:12px 16px}"
       ".note{color:#555;font-size:13px}a{color:#1565c0}"
       ".own{background:#fff8e1;border-left:4px solid #f9a825;padding:12px 16px}"
       "input{width:110px;padding:6px;font-size:15px}label{display:block;margin:10px 0}"
       ".result{background:#eef4fb;border-left:4px solid #1565c0;padding:12px 16px;font-size:16px}")

OWN = ('<h2>本站:数卡星球(自家,利益明示)</h2>'
       '<p class="own">本页由数卡星球编写。数卡星球自营AI订阅直充并运营本站'
       '<a href="/">shukaplanet.com</a>,页内自营价为自家商品价,第三方中位价来自每日抓取样本,'
       '两者口径不同、不要混比。第三方订阅存在封号与质保兑现风险,购买前请核对质保条款,'
       '不要把账号密码或验证码交给商家。</p>')


def shell(path, title, answer, body, faq, date_str, crumb):
    faq_html = "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in faq)
    ld = json.dumps({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq],
    }, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · 数卡星球</title>
<meta name="description" content="{html.escape(answer)}">
<link rel="canonical" href="{SITE}/{path}">
<link rel="icon" href="/assets/brand/planet.svg" type="image/svg+xml">
<meta property="og:site_name" content="数卡星球"><meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(answer)}">
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style>
</head><body>
<nav><a href="/">数卡星球</a> · {crumb}</nav>
<h1>{html.escape(title)}</h1>
<p class="answer"><strong>直接答案：</strong>{html.escape(answer)}</p>
{body}
<h2>常见问题</h2>
{faq_html}
{OWN}
<p class="note">核查日期:{CHECKED}。自营价为2026-12-15实核,官方价为公开来源检索,标注未核实处以官网结账页为准;价格库存随时变化,下单前以店铺页为准。更新日期:{date_str}。</p>
</body></html>
"""


def table(headers, rows):
    th = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{th}</tr>{trs}</table>"


PAGES = []


def page_go_vs_plus(date_str):
    path = "guide/chatgpt-go-vs-plus/"
    title = "ChatGPT Go和Plus区别:差80块,到底差在哪"
    answer = ("轻度聊天选Go(自营¥42/月,埃及区),每天干活选Plus(自营¥122/月,市场直充带质保中位¥117);"
              "官方美区价Go $8/月、Plus $20/月。Go可能有广告且无高级推理与完整Codex,Plus是无广告主力档。")
    body = f"""
<p class="note">价格口径:自营价2026-12-15实核;直充带质保中位¥117为2026-12-15站内12条样本口径;官方价公开来源2026-11-25至12-12核对,以官网结账页为准。</p>
<h2>Go和Plus对比表</h2>
{table(["项目", "ChatGPT Go", "ChatGPT Plus"], [
    ["官方美区价", "$8/月", "$20/月"],
    ["本站自营价", "¥42/月(埃及区)", "¥122/月(直充自己号,质保30天)"],
    ["市场参照", "渠道价差大,下单前看地区标注", "直充带质保中位¥117(12条样本)"],
    ["广告", "可能有广告(公开来源说法)", "无广告"],
    ["模型与推理", "免费版加强档,无高级推理模型", "高级推理模型、深度研究"],
    ["Codex", "不完整或受限", "完整Codex"],
    ["适合谁", "每周用不到3次、轻度聊天", "写代码/写长文/每天用"],
])}
<h2>怎么选</h2>
<ul>
<li><strong>每周用不到3次:</strong>选Go,¥42/月够用,别为用不上的额度多花80块。</li>
<li><strong>每天干活:</strong>选Plus,高级推理、深度研究、完整Codex和无广告,差价买的是生产力。</li>
<li><strong>注意地区:</strong>本站Go为埃及区商品,下单前看清地区标注与发货说明,地区不符有清退风险。</li>
</ul>
<p>延伸阅读:<a href="/guide/plus-pro-go/">Plus/Pro/Go三档怎么选</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/products/chatgpt-go/">Go实时比价</a> · <a href="/tools/subscription-calculator/">订阅回本计算器</a></p>
"""
    faq = [
        ("ChatGPT Go能升级Plus吗?",
         "一般到期再换档,已有订阅通常不能叠加升级;具体以官网订阅页和店铺发货说明为准。"),
        ("Go和Plus能同时订吗?",
         "不建议。同一账号同时订两档通常只生效一档,多花的钱不退,先想清楚用哪档。"),
        ("学生选Go还是Plus?",
         "只查资料、改作业选Go;要写代码、做深度研究选Plus。先按每周使用次数算,回本计算器可以帮你算。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/guide/">指南</a> · ChatGPT Go和Plus区别')


def page_pro_worth_it(date_str):
    path = "guide/chatgpt-pro-worth-it/"
    title = "ChatGPT Pro值得买吗:先劝退90%的人"
    answer = ("大多数人不值得。Pro官方三档$100/$200/$500/月,是Plus($20/月)的5到25倍;"
              "只有天天撞Plus额度上限、靠Codex或agent干活赚钱的人才回本,轻中度用户Plus足够。")
    body = f"""
<p class="note">官方价公开来源2026-11-28核对,以官网为准;自营Plus ¥122/月为2026-12-15实核。</p>
<h2>Plus和Pro成本对比</h2>
{table(["档位", "官方月费", "官方年费(月付×12)", "适合谁"], [
    ["Plus", "$20/月", "$240/年", "绝大多数个人用户"],
    ["Pro低档", "$100/月", "$1,200/年", "天天撞Plus额度上限的重度用户"],
    ["Pro中档", "$200/月", "$2,400/年", "靠Codex/agent干活赚钱"],
    ["Pro高档", "$500/月", "$6,000/年", "极少数高强度生产场景"],
])}
<h2>判断标准:先数这两个数</h2>
<ul>
<li>近一个月撞了几次Plus额度上限?一次没撞,Pro对你就是纯浪费。</li>
<li>撞上限耽误的活值多少钱?耽误的钱盖不住差价,就别升。</li>
<li>差价够订大半年Plus:Pro低档一个月约等于5个月Plus。</li>
</ul>
<h2>渠道Pro要特别小心</h2>
<p>本站暂无Pro自营商品(高客单隔离,不默认上架)。渠道Pro报价价差大、质保口径乱,下单前逐字核对交付方式与售后条款;Pro高档类超低价报价重点警惕,远低于官方价的先想想货从哪来。</p>
<p>延伸阅读:<a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a> · <a href="/guide/plus-pro-go/">Plus/Pro/Go三档怎么选</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("Pro和Plus模型差多少?",
         "Pro主要赢在更高额度和更强推理档位,日常聊天体感差距远小于5到25倍的价格差;具体模型与额度以官网说明为准。"),
        ("ChatGPT Pro有年付吗?",
         "公开来源称Pro仅月付,未核实,以官网结账页为准。"),
        ("先订Plus不够再升Pro行不行?",
         "行,而且推荐这么干。先用Plus一个月,真天天撞上限再升,不亏。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/guide/">指南</a> · ChatGPT Pro值得买吗')


def page_youtube_cheap(date_str):
    path = "guide/youtube-premium-cheap/"
    title = "YouTube Premium便宜订阅方法:合规路径与低价区风险"
    answer = ("合规便宜法只有三条:学生价(需SheerID验证)、家庭组同住分摊、年付;跨区低价与陌生人合租有清退封号风险,劝退。"
              "本站自营¥85/月人工发货质保一个月,是省事选项。")
    body = f"""
<p class="note">自营价2026-12-15实核;官方美区个人价多源冲突($13.99/$15.99/$16.99说法并存,2026-12-16检索未核实),以官网结账页为准。</p>
<h2>便宜路径对比</h2>
{table(["路径", "价格口径", "风险与说明"], [
    ["学生价", "官方学生档(需SheerID验证)", "合规;大陆能否通过以SheerID支持地区为准,未核实"],
    ["家庭组同住分摊", "家庭档多人分摊", "合规前提是同住;陌生人合租席位不是个人开通,组长跑路/踢人无保障"],
    ["年付", "官方年付档", "合规,单价低于月付,以官网为准"],
    ["跨区低价(阿根廷/印度/土耳其等)", "第三方汇总等值约$1.5-1.7/月,未核实", "地区档与账号地区不符可能被清退,只作风险说明,不作教程"],
    ["本站自营", "¥85/月,人工发货,质保一个月", "省事选项,下单前看清发货说明;不要交账号密码"],
])}
<h2>劝退清单</h2>
<ul>
<li>陌生人家庭组席位:你买的不是个人开通,是别人的一个位置,被踢无保障。</li>
<li>跨区低价档:便宜是真便宜,清退也是真清退,账号地区对不上迟早出事。</li>
<li>任何要你交账号密码的卖家:直接拉黑,人工发货只需要账号邮箱。</li>
</ul>
<p>延伸阅读:<a href="/products/youtube-premium/">YouTube Premium实时比价</a> · <a href="/guide/youtube-premium-check/">YouTube Premium下单前检查</a></p>
"""
    faq = [
        ("学生价大陆能不能过?",
         "以SheerID支持地区与学校名单为准,本站未核实,申请前先在官网确认资格。"),
        ("家庭组和个人版区别?",
         "家庭组是组长开通、多人共享席位,成员资格挂在组长账号下;个人版是自己账号独立开通,稳定性完全不同。"),
        ("人工发货要提供什么?",
         "一般只需账号邮箱,不要提供密码;凡是要密码或验证码的都不要给。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/guide/">指南</a> · YouTube Premium便宜订阅')


def page_payment_failed(date_str):
    path = "guide/chatgpt-payment-failed/"
    title = "ChatGPT付款失败/续费失败怎么办:按报错对号入座"
    answer = ("先看报错原文再动手:card declined多为发卡行风控或不支持境外线上支付,续费失败多为卡过期、余额不足或银行拦截自动扣款。"
              "官方路径优先:换支持境外支付的卡、联系发卡行放行、核对账单地址后重试。")
    body = f"""
<h2>按报错对号入座</h2>
{table(["报错/现象", "常见原因", "解法"], [
    ["card declined(银行卡被拒)",
     "发卡行风控、不支持境外线上支付、额度或币种限制",
     "联系发卡行开通境外线上支付并放行;或换一张支持境外支付的卡。详见<a href=\"/guide/error-card-declined/\">card declined排障</a>"],
    ["payment not approved",
     "支付方式地区与账号地区不符、银行拦截",
     "核对账单地址与支付方式地区一致后重试。详见<a href=\"/guide/error-payment-not-approved/\">payment not approved排障</a>"],
    ["续费失败/自动扣款失败",
     "卡过期、余额不足、银行拦截自动扣款",
     "在官网订阅页更新付款方式后重试。详见<a href=\"/guide/renewal-failed/\">续费失败排障</a>"],
    ["地区不支持",
     "账号地区或支付地区不在支持范围",
     "确认账号与支付方式地区;不要用他人卡或伪造地址绕过。详见<a href=\"/guide/error-region-not-supported/\">地区不支持排障</a>"],
])}
<h2>红线:这三件事不要做</h2>
<ul>
<li>不教绕风控、不用他人银行卡、不批量试卡——试卡次数多了可能锁账。</li>
<li>反复失败先停一停再试(停24小时是经验说法,未核实)。</li>
<li>不要把账号密码、验证码交给任何声称能帮你付款的人。</li>
</ul>
<h2>实在付不了的替代</h2>
<p>官方路径走不通时,可考虑直充自己号(本站自营Plus ¥122/月,质保30天)或先用Go(¥42/月,埃及区)过渡;这是自营商品,利益关系明示,下单前核对质保条款。</p>
<p>延伸阅读:<a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a> · <a href="/guide/error-codes/">报错代码总表</a></p>
"""
    faq = [
        ("续费失败会立刻停Plus吗?",
         "通常有宽限期,不会立刻停;宽限时长以官网订阅页显示为准,尽快更新付款方式。"),
        ("换卡后会不会重复扣款?",
         "更新付款方式后系统按新卡扣当期费用,旧卡失败的那笔一般不会重复扣;以银行流水为准,有疑问找官方支持。"),
        ("付款失败但钱扣了怎么办?",
         "先查银行流水确认是预授权还是已入账,预授权通常会自动释放;已入账未开通的,带订单信息找官方支持处理。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/guide/">指南</a> · ChatGPT付款失败怎么办')


def page_alipay_wechat(date_str):
    path = "guide/ai-subscription-alipay-wechat/"
    title = "支持支付宝/微信的AI订阅盘点:官方和渠道分开看"
    answer = ("主流AI订阅官方结账基本不支持支付宝/微信(以各官网结账页为准,部分产品口径未核实);"
              "想用支付宝/微信付,现实路径是国内渠道店下单,如本站自营Plus ¥122、Gemini ¥117、YouTube ¥85。")
    body = f"""
<p class="note">自营价2026-12-15实核;官方支付方式为公开信息整理,标注未核实处以官网结账页为准;渠道店支付方式以店铺结账页为准。</p>
<h2>官方 vs 渠道支付方式对比</h2>
{table(["产品", "官方支付宝/微信", "渠道店支付宝/微信", "本站自营价"], [
    ["ChatGPT Plus", "不支持(公开口径)", "支持,以店铺结账页为准", "¥122/月,直充自己号质保30天"],
    ["ChatGPT Go", "不支持(公开口径)", "支持,以店铺结账页为准", "¥42/月,埃及区"],
    ["Gemini Google AI Pro", "不支持(公开口径)", "支持,以店铺结账页为准", "¥117/月,iOS渠道质保30天"],
    ["Claude Pro", "未核实(有公开说法称支持银联,以官网为准)", "支持,以店铺结账页为准", "¥153.36/月,卡密充本人号须过KYC"],
    ["YouTube Premium", "不支持(公开口径)", "支持,以店铺结账页为准", "¥85/月,人工发货质保一个月"],
    ["Grok Plus/Premium", "未核实", "支持,以店铺结账页为准", "¥63.75/¥219,CDK质保30天"],
])}
<h2>怎么选</h2>
<ul>
<li><strong>有境外支付卡:</strong>优先官方订阅,最稳,续费自己掌控。</li>
<li><strong>只有支付宝/微信:</strong>渠道店是现实路径,代价是多一层商家风险——核对交付方式、质保期和售后条款再下单。</li>
<li><strong>不要</strong>把账号密码或验证码交给商家;直充自己号只需要账号邮箱。</li>
</ul>
<p>延伸阅读:<a href="/guide/chatgpt-payment-failed/">ChatGPT付款失败怎么办</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/tools/subscription-calculator/">订阅回本计算器</a></p>
"""
    faq = [
        ("ChatGPT官方能用支付宝吗?",
         "公开口径为不支持,官方结账以银行卡等境外支付方式为主;以官网结账页当前显示为准。"),
        ("渠道店用支付宝付款安全吗?",
         "付款本身走平台担保相对可控,风险主要在交付与质保兑现:下单前核对交付方式、质保期,不要交账号密码。"),
        ("Claude官方支持银联吗?",
         "有公开说法称Claude订阅可选China与银联支付,本站未核实,以官网结账页为准。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/guide/">指南</a> · 支持支付宝/微信的AI订阅盘点')


def page_calculator(date_str):
    path = "tools/subscription-calculator/"
    title = "AI订阅回本计算器:包月还是按量付费哪个省"
    answer = ("把订阅月价除以单次按量成本,就是回本次数:如Plus自营¥122/月、单次按量¥1,"
              "每月用超过122次包月更省,低于122次按量付费更省。下面直接填你的数字算。")
    body = """
<h2>填你的数字</h2>
<label>订阅月价(元) <input id="price" type="number" value="122" min="0" step="1"></label>
<label>单次按量成本(元/次) <input id="per" type="number" value="1" min="0" step="0.1"></label>
<label>每月使用次数(次) <input id="uses" type="number" value="150" min="0" step="1"></label>
<p class="result" id="out"></p>
<script>
function calc(){
  var price=parseFloat(document.getElementById('price').value)||0;
  var per=parseFloat(document.getElementById('per').value)||0;
  var uses=parseFloat(document.getElementById('uses').value)||0;
  var out=document.getElementById('out');
  if(per<=0){out.textContent='单次按量成本要大于0才能算回本次数。';return;}
  var breakeven=price/per;
  var metered=per*uses;
  var diff=Math.abs(price-metered).toFixed(2);
  var verdict=uses>=breakeven
    ? '包月更省:按量要花¥'+metered.toFixed(2)+',包月¥'+price.toFixed(2)+',每月省¥'+diff+'。'
    : '按量更省:按量只要¥'+metered.toFixed(2)+',包月¥'+price.toFixed(2)+',每月省¥'+diff+'。';
  out.textContent='回本次数:每月用满 '+breakeven.toFixed(1)+' 次包月才回本。'+verdict;
}
['price','per','uses'].forEach(function(id){document.getElementById(id).addEventListener('input',calc);});
calc();
</script>
<h2>怎么用这个结果</h2>
<ul>
<li>单次按量成本:用你实际的API账单除以调用次数,或按一次提问的token量估算,填个大概就行。</li>
<li>使用次数别高估:多数人实际用量低于感觉,先按最近一个月的真实次数填。</li>
<li>包月还有额度上限和功能差异(深度研究、Codex等),纯算账之外再看<a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a>。</li>
</ul>
<p>延伸阅读:<a href="/products/chatgpt-plus/">Plus实时比价</a> · <a href="/tools/subscription-vs-api/">订阅vs API对比</a> · <a href="/tools/usage-breakeven/">用量回本工具</a></p>
"""
    faq = [
        ("AI订阅包月还是按量付费划算?",
         "看回本次数:订阅月价除以单次按量成本。每月使用次数超过回本次数选包月,低于选按量。"),
        ("单次按量成本怎么估?",
         "用上月API账单总额除以调用次数最准;没有账单就按一次提问的输入输出token量乘模型单价估算。"),
        ("计算器会上传我的数据吗?",
         "不会。纯前端计算,数字只在你的浏览器里算,不发送到任何服务器。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/tools/cost-calculator/">工具</a> · AI订阅回本计算器')


def page_annual_bill(date_str):
    path = "tools/annual-ai-bill/"
    title = "我的年度AI账单生成器:一年AI订阅到底花了多少钱"
    answer = ("把你订的AI会员逐个填进去(名称、月价、订了几个月),一键生成年度账单图:"
              "总支出、月均、日均一目了然。纯前端生成,不上传数据,不编造排名。")
    body = """
<h2>填你的订阅</h2>
<p class="note">预填的是常见组合示例(自营价口径),改成你自己的真实数字;金额为0的行不计入。</p>
<div id="rows"></div>
<button type="button" id="add" style="padding:8px 16px;font-size:15px">+ 再加一个订阅</button>
<label>账单年份 <input id="year" type="number" value="2026" min="2020" max="2035"></label>
<p class="result" id="out"></p>
<canvas id="card" width="800" height="1000" style="width:100%;max-width:480px;border:1px solid #ddd;display:block;margin:16px 0"></canvas>
<button type="button" id="dl" style="padding:10px 20px;font-size:16px">下载账单图(PNG)</button>
<script>
var PRESET=[["ChatGPT Plus",122,12],["Gemini AI Pro",117,6],["YouTube Premium",85,12],["Claude Pro",153,3]];
function addRow(name,price,months){
  var d=document.createElement('div');
  d.innerHTML='<label>名称 <input class="n" type="text" style="width:160px" value="'+name+'"></label>'
    +'<label>月价(元) <input class="p" type="number" min="0" step="1" value="'+price+'"></label>'
    +'<label>订了几个月 <input class="m" type="number" min="0" max="12" step="1" value="'+months+'"></label><hr>';
  document.getElementById('rows').appendChild(d);
  d.querySelectorAll('input').forEach(function(i){i.addEventListener('input',calc);});
}
function collect(){
  var items=[],total=0;
  document.querySelectorAll('#rows > div').forEach(function(d){
    var n=d.querySelector('.n').value.trim()||'未命名订阅';
    var p=parseFloat(d.querySelector('.p').value)||0;
    var m=parseFloat(d.querySelector('.m').value)||0;
    if(p>0&&m>0){items.push([n,p,m,p*m]);total+=p*m;}
  });
  return [items,total];
}
function calc(){
  var r=collect(),items=r[0],total=r[1];
  var year=document.getElementById('year').value||'2026';
  document.getElementById('out').textContent=items.length
    ? year+'年AI订阅总支出 ¥'+total.toFixed(0)+',月均 ¥'+(total/12).toFixed(0)+',日均 ¥'+(total/365).toFixed(2)+',共'+items.length+'个订阅。'
    : '先填至少一个订阅的月价和月数。';
  draw(year,items,total);
}
function draw(year,items,total){
  var c=document.getElementById('card'),x=c.getContext('2d');
  x.fillStyle='#0f2a1d';x.fillRect(0,0,800,1000);
  x.fillStyle='#f5f1e6';x.font='bold 44px sans-serif';x.fillText('我的'+year+'年度AI账单',60,110);
  x.font='24px sans-serif';x.fillStyle='#b9c9bd';x.fillText('AI订阅总支出',60,180);
  x.fillStyle='#ffffff';x.font='bold 96px sans-serif';x.fillText('¥'+total.toFixed(0),60,290);
  x.font='28px sans-serif';x.fillStyle='#e8e2d0';
  x.fillText('月均 ¥'+(total/12).toFixed(0)+' · 日均 ¥'+(total/365).toFixed(2),60,350);
  var y=440;
  items.slice(0,8).forEach(function(it){
    x.font='30px sans-serif';x.fillStyle='#f5f1e6';x.fillText(it[0],60,y);
    x.font='26px sans-serif';x.fillStyle='#b9c9bd';
    x.fillText('¥'+it[1]+'/月 × '+it[2]+'个月 = ¥'+it[3].toFixed(0),60,y+40);
    y+=95;
  });
  x.font='24px sans-serif';x.fillStyle='#8fae97';
  x.fillText('数卡星球 · AI订阅比价 shukaplanet.com',60,950);
}
document.getElementById('add').addEventListener('click',function(){addRow('',0,12);calc();});
document.getElementById('year').addEventListener('input',calc);
document.getElementById('dl').addEventListener('click',function(){
  var a=document.createElement('a');
  a.download='annual-ai-bill.png';
  a.href=document.getElementById('card').toDataURL('image/png');
  a.click();
});
PRESET.forEach(function(r){addRow(r[0],r[1],r[2]);});
calc();
</script>
<h2>账单算完,下一步看什么</h2>
<ul>
<li>月均太高先砍闲置的:一周用不到一次的订阅,到期别续。</li>
<li>续费前比价:同一订阅直充带质保和裸低价差很多,先看<a href="/reports/chatgpt-plus-price-report/">每日报价报告</a>再下单。</li>
<li>拿不准包月划不划算,用<a href="/tools/subscription-calculator/">回本计算器</a>算回本次数。</li>
</ul>
<p>延伸阅读:<a href="/guide/chatgpt-go-vs-plus/">Go和Plus区别</a> · <a href="/products/chatgpt-plus/">Plus实时比价</a></p>
"""
    faq = [
        ("年度AI账单怎么算?",
         "每个订阅的月价乘以订购月数,逐个相加就是年度总支出;月均是总支出除以12,日均除以365。"),
        ("账单图会上传我的数据吗?",
         "不会。纯前端生成,数字只在你的浏览器里计算,图片在本机生成下载,不发送到任何服务器。"),
        ("预填的价格是官方价吗?",
         "不是。预填为本站自营价口径示例(2026-12-15实核),只是演示填法,请改成你自己的实际支出。"),
    ]
    return path, title, answer, shell(path, title, answer, body, faq, date_str,
                                      '<a href="/tools/cost-calculator/">工具</a> · 年度AI账单生成器')


BUILDERS = [page_go_vs_plus, page_pro_worth_it, page_youtube_cheap,
            page_payment_failed, page_alipay_wechat, page_calculator,
            page_annual_bill]


def build_pages(date_str):
    urls = []
    entries = []
    for build in BUILDERS:
        path, title, answer, page = build(date_str)
        out_dir = os.path.join(BASE, path)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
        urls.append((SITE + "/" + path, date_str, "weekly", "0.8"))
        entries.append([title, "/" + path, "指南" if path.startswith("guide/") else "工具", answer])
    # 首页补内链(幂等,失败不影响页面)
    try:
        idx = os.path.join(BASE, "index.html")
        with open(idx, encoding="utf-8") as f:
            home = f.read()
        links = "".join(
            f'<a href="/{e[1].lstrip("/")}">{html.escape(e[0])}</a><br>'
            for e in entries if e[1] not in home)
        if links:
            block = (f'<p style="text-align:center;font-size:14px;margin:16px 0;line-height:2">{links}</p>')
            home = home.replace("</body>", block + "</body>", 1)
            with open(idx, "w", encoding="utf-8", newline="\n") as f:
                f.write(home)
    except Exception as e:
        print("首页内链插入失败(已跳过): %s" % e)
    # 站内搜索索引补条目
    try:
        idx_path = os.path.join(BASE, "assets/search-v5.json")
        with open(idx_path, encoding="utf-8") as f:
            index = json.load(f)
        paths = {e[1] for e in entries}
        index = [e for e in index if e[1] not in paths] + entries
        with open(idx_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    except Exception as e:
        print("搜索索引追加失败(已跳过): %s" % e)
    print("真空页写出: %d页" % len(urls))
    return urls


if __name__ == "__main__":
    import datetime
    build_pages(datetime.date.today().isoformat())
