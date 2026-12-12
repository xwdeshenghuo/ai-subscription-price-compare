import json, html, statistics, os

os.chdir(os.path.expanduser('~/workspace/money-system/card-auto-store/price-compare-repo'))
d = json.load(open('prices.json'))
items = d['items']; meta = d['meta']

from build_static import normalize_category, mode_of
def mode(i):
    return mode_of(normalize_category(i.get('variant')), i['title'])

rows = []
for i in items:
    if i['source'] == 'tracker' and '16688' not in i['shop']:
        continue
    i = dict(i); i['mode'] = mode(i)
    i['own'] = '数卡星球' in i['shop']
    rows.append(i)

direct = [r for r in rows if r['mode'] == '直充带质保']
med = statistics.median([r['price'] for r in direct]) if direct else 0
low = min(r['price'] for r in direct) if direct else 0
rows.sort(key=lambda r: (not r['own'], r['price']))
fetched = meta['fetched_at'][:16].replace('T', ' ')

def row_html(r):
    own = ' class="own"' if r['own'] else ''
    tag = '<span class="tag own-tag">站长自营</span>' if r['own'] else ''
    mt = 'g' if r['mode'] == '直充带质保' else 'b'
    stock = r.get('stock') or '库存未知'
    ref = (r.get('refreshed') or '')[:16].replace('T', ' ')
    return (f'<tr{own} data-mode="{r["mode"]}">'
            f'<td class="shop">{html.escape(r["shop"])}{tag}<div class="sub">{html.escape(r["platform"])} · {stock}</div></td>'
            f'<td class="title">{html.escape(r["title"])}</td>'
            f'<td><span class="tag {mt}">{r["mode"]}</span></td>'
            f'<td class="price">¥{r["price"]:.0f}</td>'
            f'<td class="time">{ref}</td>'
            f'<td><a class="buy" href="{html.escape(r["url"])}" target="_blank" rel="noopener noreferrer">去购买</a></td></tr>')

tbody = '\n'.join(row_html(r) for r in rows[:60])

page = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>数卡星球 · AI订阅严选比价</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#fafafa;color:#1a1a1a;font-size:14px}}
.wrap{{max-width:1080px;margin:0 auto;padding:0 20px}}
header{{background:#111;color:#fff}}header .wrap{{display:flex;align-items:center;gap:28px;height:56px}}
.logo{{font-size:19px;font-weight:800;letter-spacing:1px}}.logo span{{color:#f5b301}}
nav a{{color:#ccc;text-decoration:none;margin-right:20px;font-size:13px}}nav a:hover{{color:#fff}}
.tg{{margin-left:auto;background:#f5b301;color:#111!important;padding:7px 14px;border-radius:4px;font-weight:700}}
.stats{{background:#fff;border-bottom:1px solid #e5e5e5}}
.stats .wrap{{display:flex;gap:44px;padding:22px 20px;flex-wrap:wrap}}
.stat b{{display:block;font-size:26px;font-variant-numeric:tabular-nums}}
.stat span{{color:#888;font-size:12px}}
h1{{font-size:22px;margin:28px 0 4px}}.desc{{color:#666;margin:0 0 18px;font-size:13px}}
.filters{{display:flex;gap:8px;margin:14px 0}}
.filters button{{border:1px solid #ddd;background:#fff;padding:6px 14px;border-radius:20px;cursor:pointer;font-size:13px}}
.filters button.on{{background:#111;color:#fff;border-color:#111}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e5e5e5}}
th{{text-align:left;font-size:12px;color:#888;padding:10px 14px;border-bottom:1px solid #e5e5e5;background:#fcfcfc}}
td{{padding:11px 14px;border-bottom:1px solid #f0f0f0;vertical-align:middle}}
tr.own{{background:#fff8e1}}
.shop{{font-weight:700;white-space:nowrap}}.sub{{color:#999;font-size:11px;font-weight:400;margin-top:2px}}
.title{{color:#444;font-size:13px}}
.tag{{font-size:11px;padding:2px 8px;border-radius:3px;white-space:nowrap}}
.tag.g{{background:#e6f4ea;color:#137333}}.tag.b{{background:#f1f1f1;color:#777}}
.own-tag{{background:#111;color:#f5b301;margin-left:8px}}
.price{{font-size:17px;font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap}}
.time{{color:#999;font-size:12px;white-space:nowrap}}
.buy{{color:#b8860b;font-weight:700;text-decoration:none;white-space:nowrap}}
.note{{color:#888;font-size:12px;line-height:1.8;margin:16px 0 40px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:8px 0 40px}}
.card{{background:#fff;border:1px solid #e5e5e5;padding:20px}}
.card h2{{font-size:16px;margin:0 0 12px}}
.card p,.card li{{color:#555;font-size:13px;line-height:1.9}}
.diag button{{border:1px solid #ddd;background:#fff;padding:6px 12px;border-radius:4px;cursor:pointer;margin:0 6px 8px 0;font-size:13px}}
.diag button.on{{background:#111;color:#fff}}
footer{{border-top:1px solid #e5e5e5;color:#999;font-size:12px;padding:24px 0 40px;line-height:1.9}}
@media(max-width:720px){{.grid{{grid-template-columns:1fr}}.title,.time{{display:none}}nav{{display:none}}}}
</style></head><body>
<header><div class="wrap"><div class="logo">数卡<span>星球</span></div>
<nav><a href="#quotes">严选报价</a><a href="#diag">报错速查</a><a href="/posts/">排障文章</a></nav>
<a class="tg" href="https://t.me/wzrjjl" target="_blank" rel="noopener noreferrer">TG @wzrjjl</a></div></header>
<div class="stats"><div class="wrap">
<div class="stat"><b>¥{med:.0f}</b><span>今日直充带质保中位价</span></div>
<div class="stat"><b>¥{low:.0f}</b><span>直充带质保最低价</span></div>
<div class="stat"><b>{len(direct)} 家</b><span>直充带质保在售</span></div>
<div class="stat"><b>{fetched[5:]}</b><span>最近抓取（北京时间）</span></div>
</div></div>
<div class="wrap">
<h1 id="quotes">ChatGPT Plus 严选报价</h1>
<p class="desc">每日抓取全网在售报价，剔除只保首登和标价低于60元的条目。直充带质保与裸低价分开标，价格以下单时店内价为准。</p>
<div class="filters">
<button class="on" data-f="all">全部</button>
<button data-f="直充带质保">直充带质保</button>
<button data-f="裸低价">裸低价</button>
</div>
<table><thead><tr><th>商家</th><th>商品</th><th>类型</th><th>价格</th><th>更新</th><th></th></tr></thead>
<tbody>{tbody}</tbody></table>
<p class="note">类型按商家标题是否写明质保标注，本站未逐家验证第三方质保承诺。站长自营为数卡星球16688店，Plus ¥122、质保30天，售后带订单号和截图到 TG @wzrjjl。</p>
<div class="grid">
<div class="card diag" id="diag"><h2>报错速查</h2>
<button class="on" data-k="card">绑卡被拒</button><button data-k="region">地区不支持</button><button data-k="risk">账号风控</button><button data-k="renew">续费失败</button>
<div id="diag-out"></div></div>
<div class="card"><h2>订阅到期倒计时</h2>
<p>选到期日，保存在本机浏览器，到期前回来续费比价。</p>
<input type="date" id="exp"> <button id="save">保存</button>
<p id="exp-out" style="font-size:20px;font-weight:800;color:#111"></p></div>
</div>
<footer>数卡星球 · 独立第三方比价站，与 OpenAI 等厂商无隶属关系。报价每日更新，库存与价格以下单时为准。<br>TG 频道 @wzrjjl 每日发布行情日报。</footer>
</div>
<script>
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{{
document.querySelectorAll('.filters button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
document.querySelectorAll('tbody tr').forEach(tr=>tr.style.display=(b.dataset.f==='all'||tr.dataset.mode===b.dataset.f)?'':'none');}});
const D={{card:'<ol><li>确认卡支持国际线上支付和自动续费</li><li>查余额、限额、账单地址是否与卡一致</li><li>别反复重试，先问发卡行拒绝原因</li></ol>',
region:'<ol><li>查官方支持地区名单</li><li>核对账号地区与账单国家</li><li>地区确实不支持就别用虚假资料硬绕</li></ol>',
risk:'<ol><li>先看官方通知是登录限制还是付款限制</li><li>改密码、开双重验证</li><li>走官方支持申诉，别找第三方解风控</li></ol>',
renew:'<ol><li>确认订阅开通渠道：官网、App Store 还是 Google Play</li><li>在原渠道更新付款方式</li><li>先查有没有重复订阅再下单</li></ol>'}};
const out=document.getElementById('diag-out');out.innerHTML=D.card;
document.querySelectorAll('.diag button').forEach(b=>b.onclick=()=>{{
document.querySelectorAll('.diag button').forEach(x=>x.classList.remove('on'));b.classList.add('on');out.innerHTML=D[b.dataset.k];}});
const exp=document.getElementById('exp'),eo=document.getElementById('exp-out');
function show(){{const v=localStorage.getItem('sk_exp');if(!v){{eo.textContent='尚未设置';return;}}
exp.value=v;const days=Math.ceil((new Date(v+'T23:59:59')-Date.now())/864e5);
eo.textContent=days>=0?'还剩 '+days+' 天':'已到期 '+(-days)+' 天';}}
document.getElementById('save').onclick=()=>{{if(exp.value)localStorage.setItem('sk_exp',exp.value);show();}};show();
</script></body></html>'''

os.makedirs('preview-v4', exist_ok=True)
open('preview-v4/index.html', 'w').write(page)
print('rows', len(rows), 'direct', len(direct), 'median', med, 'low', low)
