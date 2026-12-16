(() => {
  'use strict';
  const el = id => document.getElementById('vw-' + id);
  const renew = document.getElementById('vw').dataset.kind === 'renew';
  const key = 'shuka.v5.' + (renew ? 'renewals' : 'prices');
  const choices = JSON.parse(el('data').textContent);
  const form = el('form'), product = el('product');
  const chosen = () => choices[product.value];
  const money = n => '¥' + n.toFixed(2);
  const day = d => Date.parse(d + 'T00:00:00Z') / 86400000;
  const iso = n => new Date(n * 86400000).toISOString().slice(0, 10);
  const localToday = () => {
    const d = new Date();
    return iso(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000);
  };
  const remind = r => iso(day(r.end) - r.lead);
  const say = (s, error = false) => {
    el('status').textContent = s;
    el('status').toggleAttribute('data-error', error);
  };
  const validDate = d => typeof d === 'string' && /^\d{4}-\d\d-\d\d$/.test(d)
    && d >= '1900-01-01' && Number.isFinite(day(d)) && d === iso(day(d));
  const validPrice = n => Number.isFinite(n) && n >= 0 && n <= 9999999.99;
  const valid = r => r && typeof r.code === 'string' && /^[\w-]+$/.test(r.code)
    && typeof r.name === 'string' && r.name.length <= 100
    && (renew ? /^[\da-f]{32}$/.test(r.id) && validDate(r.start) && validDate(r.end)
      && r.end >= r.start && validPrice(r.paid) && Number.isInteger(r.lead)
      && r.lead >= 0 && r.lead <= 365 : validPrice(r.target) && r.target > 0);
  let editing = '', rows = [], readable = true;
  function load() {
    try {
      const data = JSON.parse(localStorage.getItem(key) ?? '[]');
      if (!Array.isArray(data) || !data.every(valid)) throw Error();
      rows = data;
      readable = true;
    } catch {
      readable = false;
      say('无法读取本地数据。请检查网站存储权限或换用其他浏览器。', true);
    }
  }
  function store(next) {
    if (!readable) return false;
    try {
      localStorage.setItem(key, JSON.stringify(next));
      rows = next;
      render();
      return true;
    } catch {
      say('未能保存，请检查浏览器的存储权限和可用空间。', true);
      return false;
    }
  }
  function compare(code, target) {
    const q = Object.hasOwn(choices, code) && choices[code];
    if (!q || q.price == null) return '暂无可比报价';
    if (q.disputed) return '自营报价与店铺标价不一致，暂停比对';
    const diff = Math.round(target * 100) - Math.round(q.price * 100);
    return !diff ? '等于目标价' : (diff > 0 ? '低于目标价 ' : '高于目标价 ') + money(Math.abs(diff) / 100);
  }
  function quote(q) {
    return !q || q.price == null ? '暂无报价' : money(q.price) + ' / ' + q.unit + ' · ' + q.date;
  }
  function calendar(r) {
    // Floating local time. Put the event itself on the reminder day so clients
    // ignoring VALARM still show it on the intended date.
    const date = remind(r).replaceAll('-', '');
    const stamp = new Date().toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
    const text = r.name.replace(/[\r\n]/g, ' ').replace(/([\\,;])/g, '\\$1');
    const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Shuka Planet//Renewal//ZH',
      'BEGIN:VEVENT', 'UID:' + r.id + '@shukaplanet.com', 'DTSTAMP:' + stamp,
      'DTSTART:' + date + 'T090000', 'DTEND:' + date + 'T091500',
      'SUMMARY:' + text + ' 续费提醒', 'DESCRIPTION:订阅到期日 ' + r.end,
      'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + text + ' 到期日 ' + r.end,
      'TRIGGER:PT0S', 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR', ''];
    const utf8 = new TextEncoder();
    const ics = lines.map(line => {
      let n = 0, out = '';
      for (const char of line) {
        const width = utf8.encode(char).length;
        if (n + width > 75) { out += '\r\n '; n = 1; }
        out += char;
        n += width;
      }
      return out;
    }).join('\r\n');
    const url = URL.createObjectURL(new Blob([ics], {type: 'text/calendar;charset=utf-8'}));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'renewal-' + date + '.ics';
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    say('请将 .ics 导入系统日历并核对提醒时间。');
  }
  function preview() {
    if (!renew) {
      const target = el('target').valueAsNumber;
      el('preview').textContent = target > 0 ? compare(product.value, target) : '请填写目标价格。';
      return;
    }
    const end = el('end').value, lead = el('lead').valueAsNumber;
    el('end').min = el('start').value || '1900-01-01';
    let message = '提前 0 至 365 天，当地 09:00 提醒。';
    if (validDate(end) && el('lead').validity.valid) {
      const date = remind({end, lead});
      message = end < el('end').min ? '到期日期不能早于购买日期。'
        : '日历提醒时间为 ' + date + ' 09:00（当地时间）'
          + (new Date(date + 'T09:00') <= new Date() ? '。该时刻已过，请调整日期或提前天数。' : '。');
    }
    el('preview').textContent = message;
  }
  function select() {
    if (renew) {
      el('name').required = product.value === 'other';
      el('custom').hidden = !el('name').required;
    } else {
      el('current').textContent = '最近报价　' + quote(chosen());
      el('ref').value = chosen().price ?? '';
      calculate();
    }
    preview();
  }
  function calculate() {
    const ref = el('ref'), pct = el('pct');
    if (!ref.reportValidity() || !pct.reportValidity()) return;
    const target = ref.valueAsNumber * (100 - pct.valueAsNumber) / 100;
    el('target').value = ref.validity.valid && pct.validity.valid && target >= .005
      ? target.toFixed(2) : '';
    preview();
  }
  function reset() {
    editing = '';
    form.reset();
    el('cancel').hidden = true;
    if (renew) el('start').value = localToday();
    select();
  }
  function edit(r) {
    product.value = Object.hasOwn(choices, r.code) ? r.code : 'other';
    select();
    if (renew) {
      editing = r.id;
      el('name').value = r.name;
      for (const field of ['start', 'end', 'paid', 'lead']) el(field).value = r[field];
    } else el('target').value = r.target;
    el('cancel').hidden = false;
    preview();
    say('修改后请重新保存。');
    (renew ? product : el('target')).focus();
  }
  function node(parent, tag, text) {
    const item = document.createElement(tag);
    if (text) item.textContent = text;
    parent.append(item);
    return item;
  }
  function render() {
    el('list').replaceChildren();
    el('empty').hidden = !!rows.length;
    if (renew) rows.sort((a, b) => a.end.localeCompare(b.end));
    for (const r of rows) {
      const item = node(el('list'), 'div');
      item.className = 'vw-row';
      const q = Object.hasOwn(choices, r.code) && choices[r.code];
      node(item, 'h3', renew ? r.name : q?.label || r.name.replace(/ · 自营台账$/, ' · 自营报价'));
      const days = renew ? day(r.end) - day(localToday()) : null;
      const status = renew ? (days > 0 ? '还有 ' + days + ' 天到期' : days ? '已到期 ' + (-days) + ' 天' : '今天到期')
        : compare(r.code, r.target);
      const line = node(item, 'b', status);
      if (!renew && q?.disputed) line.className = 'vw-rise';
      node(item, 'p', renew ? r.start + ' 至 ' + r.end + ' · 实付 ' + money(r.paid)
        : '目标 ' + money(r.target) + ' · 报价 ' + quote(q));
      const past = renew && new Date(remind(r) + 'T09:00') <= new Date();
      if (renew) node(item, 'p', '日历提醒 ' + remind(r) + ' 09:00' + (past ? '（已过）' : ''));
      const actions = node(item, 'div');
      function action(label, click) {
        const button = node(actions, 'button', label);
        button.type = 'button';
        button.addEventListener('click', click);
      }
      if (renew) action('下载日历 .ics', () => calendar(r));
      if (renew || q) action('修改', () => edit(r));
      action('移除', () => {
        if (store(rows.filter(t => t !== r))) {
          if (renew && editing === r.id) reset();
          say('已移除。');
        }
      });
    }
  }
  form.addEventListener('submit', e => {
    e.preventDefault();
    const code = product.value;
    const name = code === 'other' ? el('name').value.trim() : chosen().label;
    if (!name) { say('请填写商品名称。', true); el('name').focus(); return; }
    const id = editing || Array.from(crypto.getRandomValues(new Uint8Array(16)),
      n => n.toString(16).padStart(2, '0')).join('');
    const next = renew ? {code, name, id, start: el('start').value, end: el('end').value,
      paid: el('paid').valueAsNumber, lead: el('lead').valueAsNumber}
      : {code, name, target: el('target').valueAsNumber};
    if (!valid(next)) { say('请检查日期和金额。', true); return; }
    if (!store([next, ...rows.filter(r => renew ? r.id !== id : r.code !== code)])) return;
    window.shukaTrack?.(renew ? 'renewal_reminder' : 'price_alert_create', {product: chosen().pid});
    say(renew ? '已保存，请在「我的订阅」中下载日历提醒。' : '已更新「我的关注」。');
    if (renew) reset();
    el('cancel').hidden = true;
  });
  if (!renew) {
    const details = form.querySelector('details');
    const toggle = () => {
      for (const field of [el('ref'), el('pct')]) {
        field.disabled = !details.open;
        field.required = details.open;
      }
    };
    toggle();
    details.addEventListener('toggle', toggle);
    details.addEventListener('keydown', e => {
      if (e.key === 'Enter' && e.target.matches('input')) {
        e.preventDefault();
        calculate();
      }
    });
    el('calc').addEventListener('click', calculate);
  }
  product.addEventListener('change', select);
  form.addEventListener('input', preview);
  el('cancel').addEventListener('click', () => { reset(); say(''); });
  window.addEventListener('storage', e => {
    if (e.key === key || e.key === null) { load(); render(); }
  });
  if (renew) {
    let today = localToday();
    setInterval(() => {
      if (today !== localToday()) { today = localToday(); render(); preview(); }
    }, 30000);
  }
  form.querySelector('fieldset').disabled = false;
  load();
  reset();
  render();
})();
