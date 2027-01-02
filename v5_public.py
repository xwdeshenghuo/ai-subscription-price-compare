"""Small public read-only feeds and client-only correction workflow."""
from urllib.parse import urlsplit
from v5_data import _write_json, read
from v5_site import HERE, esc, DOMAIN, script_data, intro, btn, shell, path

ROUTES={
    'catalog':('商品清单','商品、参考价格、库存记录和适用限制。额度商品与订阅分开，未上架的自营价格为 null。'),
    'median':('当日行情','直充带质保、裸低价和成品号的样本量与中位价。成品号与裸低价存在交集，不应相加。'),
    'history':('历史走势','真实采集日和不同交付类型的样本数、低价、中位价与高价。无报价时不插值。'),
    'matched-panel':('同商品配对面板','同一商品链接相邻采集日挂牌价配对：配对次数、未变/涨/跌、区间中位变化与分交付类型统计，区分真实变价与样本构成变化。挂牌价非成交价，数据 CC BY 4.0，指数页 /guide/price-index/。'),
    'source-health':('采集健康状态','来源样本数、各品类数据时间和过期状态；不代表购买成功。'),
    'prices':('采集明细','items 包含初筛后的报价。复算直充带质保中位价时，仅取 included 和 direct 同为 true 的记录。'),
    'categories':('多品类实时行情','Claude Pro、Gemini Pro、Grok Plus、Grok Premium、Cursor Pro 每日公开报价汇总与按商家去重中位价。'),
    'policy-changes':('政策变更数据库','OpenAI、Anthropic、Google 等官方套餐档位、权益边界、降级与跨平台规则记录（含官方来源链接）。'),
    'renewal-compatibility':('续费兼容数据库','Web、Apple App Store、Google Play 与第三方直充之间的跨渠道切换与防重复扣费矩阵。'),
    'warranty-history':('商家质保条款历史档案','每日自动归档公开质保期限与交付表述并追踪条款变动。'),
    'fulfillment':('真实履约数据库','仅收录经核验的真实成交价、到账耗时、30 天存活与售后结果，绝不编造商家评分。'),
    'error-cases':('故障案例数据库','高频支付与订阅报错原文、触发条件、可能原因与验证解法。'),
    'latest':('兼容快照','保留既有商品索引与自营清单，对应 /.well-known/price-radar.json。'),
}

def fields(model):
    rows=[]
    seen=set()
    names=('id','brand','name','price','official_price','period','delivery','warranty','terms',
           'conditions','stock','stock_count','stock_state','stock_checked_at','payment_methods','payment_checked_at','shop','url','official_url','source','collected_at',
           'verification','verified','authorization','authorized')
    for item in model['products']+model['own']:
        if item['id'] in seen: continue
        seen.add(item['id'])
        rows.append({**{k:item[k] for k in names},'page':DOMAIN+path(item)})
    return rows

def export(model,root=HERE):
    from source_health import build_health
    build_health(root, model)
    catalog=dict(version=1,asof=model['asof'],currency='CNY',official_currency='USD',
                 source=DOMAIN,products=fields(model))
    _write_json(root/'api/catalog.json',catalog)
    spec=read(root/'openapi.json')
    for key,(short,description) in ROUTES.items():
        # E10:富集版端点(schema/example/operationId)不覆盖,只补缺失路由,
        # 否则每日构建把 openapi.json 冲回空 schema。
        if '/api/'+key+'.json' in spec.get('paths',{}):
            continue
        spec['paths']['/api/'+key+'.json']={'get':{
            'summary':short,'description':description,'responses':{'200':{'description':'JSON',
            'content':{'application/json':{'schema':{'type':'object'}}}}}}}
    _write_json(root/'openapi.json',spec)
    if read(root/'api/catalog.json')['products']!=fields(model):
        raise ValueError('公开商品目录与主数据不符')
    if read(root/'api/history.json')['history']!=model['history']:
        raise ValueError('历史接口和行情曲线不符')

def docs(m):
    rows=''.join(f'<tr><td><a href="/api/{k}.json">{k}.json</a></td><td>{name}。{text}</td></tr>' for k,(name,text) in ROUTES.items())
    return f'''<h2>公开接口</h2><p>使用 HTTPS GET 直接读取，无需密钥。最近一次市场采集于 {esc(m["asof"])}。数据随网站更新，请按采集时间缓存，引用时标明数卡星球及采集日期。</p>
    <table><thead><tr><th>文件</th><th>内容和范围</th></tr></thead><tbody>{rows}</tbody></table>
    <h2>商品字段</h2>
    <p><code>catalog.json</code> 的 products 为数组，id 是稳定标识，page 指向介绍页。brand 和 name 为品牌和商品名。price 为数卡星球自营报价（人民币），official_price 为美元参考价，period 是计价周期或额度。未记录的数值为 null。官方参考价、不同周期与市场报价不能直接混算。</p>
    <p>delivery 为交付类型，conditions 记录购买条件。warranty 和 terms 分别是标注的质保期限及范围。stock 是库存描述，stock_count 为最近记录的库存数量，null 代表未知。shop 与 url 指向记录来源，official_url 是厂商页面。source 与 collected_at 说明来源和记录日期。</p>
    <p>verification 与 authorization 说明核验和授权状态。verified、authorized 为布尔值，false 表示没有确认，不应推断为已核验或获授权。</p>
    <h2>如何读取历史数据</h2>
    <pre><code>const res = await fetch('/api/history.json')
if (!res.ok) throw Error('行情读取失败')
const {{ history }} = await res.json()
console.table(history.map(({{date, count, median}}) =&gt;
  ({{date, count, median}})))</code></pre>
    <p>history 按 date 升序。asof 是带时区的采集时间，source 指向该期原始数据。count、min、median、max 默认指直充带质保组。groups 以交付类型为键，bare 记录其余样本。价格单位为人民币元，低于展示门槛或被规则排除的报价不参与统计。</p>
    <h2>引用格式与许可证</h2>
    <p>本站价格数据以 <a href="https://creativecommons.org/licenses/by/4.0/" rel="license">CC BY 4.0</a> 发布，署名即可自由使用（含商业用途）；站点代码以 MIT 许可证开源。引用纯文本示例：数卡星球（2026）。《ChatGPT Plus月卡挂牌价同商品配对面板》。https://shukaplanet.com/guide/price-index/（数据日期以接口 published 字段为准，引用请注明数据日期）。</p>
    <pre><code>@misc{{shukaplanet_price_panel,
  author = {{数卡星球}},
  title  = {{ChatGPT Plus月卡挂牌价同商品配对面板}},
  year   = {{2026}},
  url    = {{https://shukaplanet.com/guide/price-index/}},
  note   = {{数据 CC BY 4.0；挂牌价非成交价}}
}}</code></pre>
    <p>披露：发布方同时经营 ChatGPT Plus 自营代充（¥128/月，按提示自助完成）；自营报价在数据中单独标识，样本以第三方公开挂牌为主，挂牌价非成交价。接口无密钥、建议缓存≥1 小时、请勿高频轮询，数据每日 4 轮更新。</p>
    <h2>格式与来源</h2><p><a href="/openapi.json">OpenAPI</a>　<a href="/api/price-radar-schema.json">兼容快照定义</a>　<a href="/prices.csv">原始 CSV</a>　<a href="/embed/">嵌入式价格组件</a>　<a href="/archive/price-timeseries/">价格时间序列档案</a>　<a href="/support/#method">分类依据</a>　<a href="/submit/">反馈错误</a></p>'''

def correction(m):
    items=[]
    for q in m['quotes']:
        link=urlsplit(q['url'])
        src=link._replace(query='',fragment='').geturl() if link.scheme=='https' else ''
        items.append([q['shop'],q['title'],q['price'],src,q['collected_at']])
    introtext='发现价格、库存或交付条件有误，可以在这里整理公开资料，再通过频道公布的联系方式发给数卡星球核对。'
    fields=f'''<div class="reader paper"><article><h1>商家与报价纠错</h1>
    <p class="standfirst">{introtext}</p>
    <div class="prose"><form id="correction" autocomplete="off">
    <label for="issue">反馈类型</label><select id="issue"><option>价格或库存变动</option><option>商品分类或质保标注</option><option>链接失效</option><option>申请收录</option><option>申请下架</option></select>
    <label for="record">引用现有报价（可选）</label><select id="record"><option value="">不引用，手动填写</option></select>
    <label for="merchant">商家 / 商品名称</label><input id="merchant" required maxlength="160">
    <label for="public-url">公开证据链接</label><input id="public-url" type="url" required maxlength="420" placeholder="https://" inputmode="url">
    <label for="details">观察日期、现有记录及需要更正的内容</label>
    <textarea id="details" maxlength="600" required rows="5" placeholder="请写明规格、交付方式或质保原文及差异"></textarea>
    <p><small>不要填写订单号、账号、密码或支付信息。仅接受公开网页，自动移除链接参数。内容只在本机生成，请检查后再发送。</small></p>
    <button>生成反馈文本</button><div role="status" id="result"></div>
    <div hidden id="prepared"><label for="message">反馈预览</label><textarea readonly id="message" rows="9"></textarea>
    <div><button type="button" id="copy">复制文本</button><a href="https://t.me/wzrjjl" rel="noreferrer" target="_blank">查看频道联系方式</a></div></div>
    </form></div></article>
    <aside><div class="takeaways"><h2>提交须知</h2><p>收录申请请写明平台、商品规格、交付、手续费与售后条款。申请下架请说明原因及可核验的公开依据。</p><br>
    <p>根据公开页面人工核对后再更新，收录不保证排序。本站有自营业务，相关报价单独标明。</p><br>
    <p>如有未到账、掉订或退款问题，请联系原交易渠道。</p>
    {btn("售后与退款","/support/#terms")}{btn("查看报价规则","/support/#method")}</div></aside>
    </div><script type="application/json" id="correction-data">{script_data(items)}</script>'''
    return shell('/submit/','商家与报价纠错',introtext,fields,'/support/',[('/support/','售后服务')],extra='<script src="/assets/v5-correct.js" defer></script>')
