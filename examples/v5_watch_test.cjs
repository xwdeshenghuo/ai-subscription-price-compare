// node examples/v5_watch_test.cjs [built-site-dir] [optional-screenshot-dir]
// Requires Playwright and Chrome. No real network requests or persistent profile.
const {chromium} = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(process.argv[2] || '.');
const shots = process.argv[3];
if (shots) fs.mkdirSync(shots, {recursive: true});
const base = 'https://shuka.invalid';
const renew = '/tools/renewal-reminder/', watch = '/tools/price-alert-threshold/';
const sizes = [360, 390, 768, 1280, 1440, 1920];
(async () => {
  const browser = await chromium.launch({channel: 'chrome'});
  try {
    const context = await browser.newContext({locale:'zh-CN', timezoneId:'Asia/Shanghai'});
    await context.route('**/*', route => {
      const u = new URL(route.request().url());
      if (u.origin !== base) return route.abort();
      const file = path.resolve(root, '.' + u.pathname + (u.pathname.endsWith('/') ? 'index.html' : ''));
      if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return route.fulfill({status:404});
      return route.fulfill({path:file});
    });
    const page = await context.newPage();
    page.setDefaultTimeout(4500);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.addInitScript(() => {
      window.events = [];
      window.umami = {track: (name,data) => window.events.push({name,data})};
    });
    await page.clock.setFixedTime(new Date('2028-02-27T23:50:00+08:00'));
    const id = k => page.locator('#vw-' + k);
    const submit = () => id('form').locator('[type="submit"]').click();
    const rows = page.locator('.vw-row');
    const events = () => page.evaluate(() => window.events);
    const checkWidth = async route => {
      for (const width of sizes) {
        await page.setViewportSize({width, height: width < 500 ? 844 : 980});
        const overflow = await page.evaluate(() => {
          const items = [document.documentElement, ...document.querySelectorAll('.vw, .vw-panel, .vw label, .vw-row, .vw table')];
          return items.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.className || e.tagName);
        });
        assert.deepEqual(overflow, [], route + ' @' + width + ' overflow ' + overflow);
        if (shots && [360,390,768,1440].includes(width)) {
          await page.evaluate(() => window.scrollTo({top:0, behavior:'instant'}));
          await page.screenshot({path:path.join(shots, route.split('/')[2] + '-' + width + '.png'), fullPage:true});
        }
      }
    };
    await page.goto(base + renew);
    await page.setViewportSize({width:360,height:844});
    assert.equal(await id('start').inputValue(),'2028-02-27');
    await id('end').fill('2028-02-26');
    await id('paid').fill('112.34');
    await submit();
    assert.equal((await events()).length, 0);
    await id('end').fill('2028-03-03');
    await submit();
    assert.deepEqual(await events(), [{name:'renewal_reminder',data:{
      page:renew,channel:'reminder',category:'renewal',product:'chatgpt-plus'}}]);
    await page.reload();
    assert.match(await rows.innerText(), /还有 5 天到期/);
    const readICS = async () => {
      const [file] = await Promise.all([page.waitForEvent('download'), rows.first().getByText('下载日历 .ics').click()]);
      const ics = fs.readFileSync(await file.path(),'utf8');
      assert.match(ics,/BEGIN:VCALENDAR\r\nVERSION:2\.0/);
      assert.match(ics,/DTSTART:20280229T090000\r\n/);
      assert.match(ics,/BEGIN:VALARM[\s\S]*TRIGGER:PT0S\r\n/);
      assert(!ics.includes('112.34'));
      assert(ics.split('\r\n').every(s => Buffer.byteLength(s) <= 75));
      return ics.match(/UID:(.+)\r\n/)[1];
    };
    const uid = await readICS();
    await rows.getByText('修改').click();
    await id('product').selectOption('other');
    await id('name').fill('我的私人课程订阅名称比较长，,;\\<img src=x>');
    await submit();
    assert.equal(await rows.count(),1);
    assert.equal(await rows.locator('img').count(),0);
    assert(!(JSON.stringify(await events())).includes('我的私人'));
    assert.equal(await readICS(),uid);
    await rows.getByText('移除').click();
    await id('end').fill('2028-04-27');
    await id('paid').fill('120.00');
    await submit();
    await id('product').selectOption('gemini-pro');
    await id('end').fill('2028-03-27');
    await id('paid').fill('117.00');
    await submit();
    assert.equal(await rows.count(),2);
    await checkWidth(renew);
    await rows.first().getByText('移除').click();
    await page.reload();
    assert.equal(await rows.count(),1);
    await page.goto(base + watch);
    const data = await elData();
    async function elData() { return JSON.parse(await id('data').textContent()); }
    const {price} = data.market;
    assert.equal(await id('target').inputValue(),(price*90/100).toFixed(2));
    await page.locator('.vw summary').click();
    await id('ref').fill('100');
    await id('pct').fill('12');
    await id('calc').click();
    assert.equal(await id('target').inputValue(),'88.00');
    await page.locator('.vw summary').click();
    await id('target').fill(String(price+1));
    await submit();
    assert.deepEqual(await events(),[{name:'price_alert_create',data:{
      page:watch,channel:'alert',category:'alert',product:'chatgpt-plus'}}]);
    assert.match(await rows.innerText(),/低于目标价 ¥1.00/);
    await id('target').fill(String(price));
    await submit();
    assert.equal(await rows.count(),1);
    assert.match(await rows.innerText(),/等于目标价/);
    await id('target').fill(String(price-1));
    await id('target').press('Enter');
    await page.reload();
    assert.match(await rows.innerText(),/高于目标价 ¥1.00/);
    const disputed = Object.keys(data).find(k => data[k].disputed);
    if (disputed) {
      await id('product').selectOption(disputed);
      await submit();
      assert.match(await rows.first().innerText(),/待核实/);
    }
    assert((await page.locator('.vw tbody tr').count()) > 0);
    await checkWidth(watch);
    await rows.first().getByText('移除').click();
    await page.evaluate(() => localStorage.setItem('shuka.v5.prices','bad-json'));
    await page.reload();
    assert.match(await id('status').innerText(),/无法读取/);
    await submit();
    assert.equal((await events()).length,0);
    await page.addInitScript(() => { Storage.prototype.setItem = () => { throw Error('blocked'); }; });
    await page.goto(base + renew);
    await id('paid').fill('100');
    await id('end').fill('2028-04-27');
    await submit();
    assert.match(await id('status').innerText(),/未能保存/);
    assert.equal((await events()).length,0);
    assert.deepEqual(errors,[]);
    console.log('PASS Chrome ' + browser.version() + ' | ' + sizes.join('/') +
      ' | 2 pages, validation, leap day, ICS, local storage, private events, pricing, bulletin, edit/delete, storage errors');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });

