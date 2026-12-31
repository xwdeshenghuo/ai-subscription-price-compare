// node --test tests/v5-metrics.test.cjs (Playwright + Chromium; no live site or SDK calls).
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');

const adapter = fs.readFileSync(path.join(__dirname, '../assets/v5-metrics.js'), 'utf8');
const origin = 'https://shukaplanet.com';
const expected = [
  'product_view', 'own_product_click', 'own_product_view', 'merchant_click', 'official_click', 'support_click',
  'compare_filter', 'article_to_product', 'channel_click', 'renewal_reminder',
  'price_alert_create', 'search_query'
];

let browser;
before(async () => {
  browser = await chromium.launch({executablePath: process.env.SHUKA_BROWSER});
});
after(async () => { await browser?.close(); });

async function fixture(t, source, content, sdk = true) {
  const page = await browser.newPage({offline: true, serviceWorkers: 'block'});
  const unexpected = [];
  t.after(async () => {
    await page.close();
    assert.deepEqual(unexpected, []);
  });
  const url = origin + source + '?email=PRIVATE#PRIVATE';
  const markup = '<!doctype html><meta charset="utf-8">' +
    '<link rel="canonical" href="' + origin + source + '"><title>PRIVATE</title>' +
    '<script defer src="/assets/v5-metrics.js"></script>'.repeat(2) +
    '<script>window.calls=[];document.addEventListener("click",e=>{if(e.target.closest("a"))e.preventDefault()});' +
    'document.addEventListener("submit",e=>e.preventDefault());' +
    (sdk ? 'window.umami={track:(name,data)=>calls.push({event:name,...data})};' : '') +
    '</script>' + content;
  await page.route('**/*', route => {
    const request = route.request();
    if (request.url() === url.split('#')[0]) return route.fulfill({contentType:'text/html', body:markup});
    if (request.url() === origin + '/assets/v5-metrics.js') {
      return route.fulfill({contentType:'application/javascript', body:adapter});
    }
    unexpected.push(request.url());
    return route.abort();
  });
  await page.goto(url);
  return page;
}

test('11 events, no duplicates, no order inference, no user-entered values', async t => {
  const page = await fixture(t, '/products/chatgpt-plus/', [
    '<a id="own" href="https://www.16688.com.cn/goods/G36650209?email=PRIVATE" data-event="own_product_click" data-channel="16688" data-category="direct" onclick="shukaTrack(this.dataset.event)"><span>PRIVATE</span></a>',
    '<a id="other" href="https://www.16688.com.cn/goods/PRIVATE" data-event="merchant_click">other</a>',
    '<a id="official" href="https://chatgpt.com/pricing" data-event="official_click">official</a>',
    '<a id="support" href="/support/">support</a>',
    '<select id="filter" data-event="compare_filter"><option>all</option><option data-category="eligible">PRIVATE</option></select>',
    '<a id="channel" href="https://t.me/wzrjjl">channel</a>',
    '<form data-event="search_query"><input name="q" value="PRIVATE"><button id="search">search</button></form>'
  ].join(''));
  await page.click('#own span');
  for (const id of ['other','official','support','channel']) await page.click('#' + id);
  await page.selectOption('#filter', {index:1});
  await page.click('#search');
  await page.evaluate(() => {
    const invalid = {channel:'PRIVATE', category:'PRIVATE', product:'PRIVATE', query:'PRIVATE', email:'PRIVATE'};
    for (const name of ['product_view','renewal_reminder','price_alert_create','order_click','purchase']) {
      shukaTrack(name, invalid);
      shukaTrack(name, invalid);
    }
  });
  const calls = await page.evaluate(() => calls);
  assert.deepEqual(calls, await page.evaluate(() => window.dataLayer));
  assert.equal(calls.find(e => e.event === 'compare_filter').category, 'eligible');
  assert.equal(calls.find(e => e.event === 'own_product_click').channel, '16688');
  assert.ok(calls.every(e => e.page === '/products/chatgpt-plus/' && e.product === 'chatgpt-plus'));
  assert.doesNotMatch(JSON.stringify(calls), /PRIVATE/);

  const article = await fixture(t, '/posts/test/', '<a href="/products/chatgpt-plus/">read</a>');
  await article.click('a');
  const jump = await article.evaluate(() => calls);
  assert.deepEqual(jump, [{
    event:'article_to_product', product:'chatgpt-plus', page:'/posts/test/', channel:'guide', category:'article'
  }]);
  assert.deepEqual([...calls, ...jump].map(e => e.event).sort(), [...expected].sort());
});

test('automatic pageviews and outbound payloads are sanitized before sending', async t => {
  const page = await fixture(t, '/', '');
  const [view, query, rejected] = await page.evaluate(() => {
    const base = {website:'test', screen:'390x844', language:'zh-CN', title:'PRIVATE', id:'PRIVATE', url:location.href,
      referrer:'https://PRIVATE:PRIVATE@search.example/PRIVATE?email=PRIVATE'};
    return [
      shukaBeforeSend('event', base),
      shukaBeforeSend('event', {...base, name:'search_query', data:{query:'PRIVATE', product:'PRIVATE'}}),
      shukaBeforeSend('event', {...base, name:'order_click'})
    ];
  });
  assert.deepEqual(view, {website:'test', screen:'390x844', language:'zh-CN', hostname:'shukaplanet.com', url:'/', referrer:'https://search.example'});
  assert.deepEqual(query.data, {page:'/', category:'all', channel:'search'});
  assert.doesNotMatch(JSON.stringify(query), /PRIVATE/);
  assert.equal(rejected, false);
});

test('provider absence or failure cannot break interaction; later clicks count separately', async t => {
  const page = await fixture(t, '/guide/test/', '<button data-event="support_click">Support</button>', false);
  const errors = [];
  page.on('pageerror', e => errors.push(e));
  await page.click('button');
  await page.evaluate(() => { window.umami = {track(){throw Error('blocked');}}; });
  await page.click('button');
  await page.evaluate(() => { window.umami.track = () => Promise.reject(Error('blocked')); });
  await page.click('button');
  assert.deepEqual(await page.evaluate(() => dataLayer.map(e => e.event)), Array(3).fill('support_click'));
  assert.deepEqual(errors, []);
});
