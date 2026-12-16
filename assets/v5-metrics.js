/* Load once before Umami. Clicks describe navigation intent, never orders. */
(() => {
  'use strict';
  if (window.shukaTrack) return;

  const hosts = new Set(['shukaplanet.com', 'www.shukaplanet.com']);
  const products = new Set([
    'chatgpt-go', 'chatgpt-plus', 'claude-pro', 'claude-max', 'codex-credits', 'cursor-pro', 'gemini-pro',
    'grok-plus', 'grok-premium', 'midjourney', 'perplexity-pro', 'youtube-premium', 'bundle-premium'
  ]);
  const channels = new Set([
    'official', 'own', 'merchant', 'cardnav', 'search', 'telegram', 'compare',
    'guide', 'tool', 'reminder', 'alert', 'site', '16688'
  ]);
  const categories = new Set([
    'direct', 'bare', 'account', 'shared', 'eligible', 'credits', 'unknown', 'all', 'stock', 'sort',
    'guide', 'article', 'product', 'tool', 'own', 'alert', 'renewal', 'trend', 'shop'
  ]);
  const defaults = new Map([
    ['product_view', ['site', 'product']],
    ['own_product_click', ['own', 'own']],
    ['merchant_click', ['merchant', 'unknown']],
    ['official_click', ['official', 'product']],
    ['support_click', ['site', 'guide']],
    ['compare_filter', ['compare', 'all']],
    ['article_to_product', ['guide', 'article']],
    ['channel_click', ['telegram', 'unknown']],
    ['renewal_reminder', ['reminder', 'renewal']],
    ['price_alert_create', ['alert', 'alert']],
    ['search_query', ['search', 'all']]
  ]);

  // Only a public static canonical path can identify a source page. Never read
  // location.search, form values, button text, email, user IDs or order data.
  function sourcePage() {
    const link = document.querySelector('link[rel="canonical"]');
    if (!link) return '/';
    try {
      const url = new URL(link.href);
      const path = url.pathname;
      if (hosts.has(url.hostname) && /^\/[a-z0-9/-]{0,180}$/.test(path)) return path;
    } catch (_) { /* A bad canonical must not affect the UI. */ }
    return '/';
  }
  const page = sourcePage();
  function productFrom(path) {
    const match = /^\/products\/([a-z0-9-]+)\/?$/.exec(path);
    return match && products.has(match[1]) ? match[1] : '';
  }
  const pageProduct = productFrom(page);

  function fields(name, props = {}) {
    const [channel, category] = defaults.get(name);
    const product = products.has(props.product) ? props.product : pageProduct;
    const record = {
      page,
      channel: channels.has(props.channel) ? props.channel : channel,
      category: categories.has(props.category) ? props.category : category
    };
    if (product) record.product = product;
    return record;
  }

  // Also protect automatic SDK pageviews. Keep only the referrer's origin
  // and use the public path even for documents opened with private URL data.
  window.shukaBeforeSend = (type, payload) => {
    if (type !== 'event' || !hosts.has(location.hostname) || !payload) return false;
    const {website, screen, language, name} = payload;
    const clean = {website, screen, language, hostname: location.hostname, url: page};
    if (name) {
      if (!defaults.has(name)) return false;
      clean.name = name;
      clean.data = fields(name, payload.data || {});
    }
    if (payload.referrer) {
      try {
        const ref = new URL(payload.referrer, location.origin);
        if (/^https?:$/.test(ref.protocol) && ref.origin !== location.origin) clean.referrer = ref.origin;
      } catch (_) { /* Ignore malformed referrers. */ }
    }
    return clean;
  };

  const pending = [];
  function send(name, record) {
    if (!window.umami?.track) return;
    try {
      Promise.resolve(window.umami.track(name, record)).catch(() => {});
    } catch (_) { /* An unavailable provider must never interrupt navigation. */ }
  }

  let ready = false;
  let viewed = false;
  const thisAction = new Set();
  window.shukaTrack = (name, props = {}) => {
    if (!defaults.has(name) || thisAction.has(name)) return false;
    if (name === 'product_view') {
      if (viewed || !pageProduct) return false;
      viewed = true;
      props = {product: pageProduct};
    }
    // Ignore repeated callbacks from one click/submit, not later user actions.
    thisAction.add(name);
    setTimeout(() => thisAction.delete(name), 0);
    const record = fields(name, props || {});
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({event: name, ...record});
    if (ready || window.umami?.track) send(name, record);
    else pending.push([name, record]);
    return true;
  };

  function legacyLink(link) {
    let url;
    try { url = new URL(link.href); } catch (_) { return; }
    if (!/^https?:$/.test(url.protocol)) return;
    if (url.hostname === 't.me' && /^\/wzrjjl\/?$/.test(url.pathname)) {
      window.shukaTrack('channel_click');
    } else if (/^(www\.)?16688\.com\.cn$/.test(url.hostname) && /^\/shop\/S833876\/?$/.test(url.pathname)) {
      window.shukaTrack('own_product_click', {category: 'shop', channel: '16688'});
    } else if (url.origin === location.origin || hosts.has(url.hostname)) {
      const product = productFrom(url.pathname);
      if (product && /^\/(posts|guide|handbook)\/.+/.test(page)) {
        window.shukaTrack('article_to_product', {product});
      } else if (/^\/(support|after-sales)\/?$/.test(url.pathname)) {
        window.shukaTrack('support_click');
      }
    }
  }

  // Annotated controls take precedence over legacy URL inference. Attribute
  // values are allowlisted above and arbitrary dataset fields are discarded.
  document.addEventListener('click', e => {
    const el = e.target.closest?.('[data-event],a[href]');
    if (!el || el.matches('form,select,input,textarea,:disabled,[aria-disabled="true"]')) return;
    if (el.dataset.event) window.shukaTrack(el.dataset.event, el.dataset);
    else if (el.matches('a[href]')) legacyLink(el);
  }, true);
  document.addEventListener('change', e => {
    const el = e.target;
    if (el.matches('select[data-event],input[type=checkbox][data-event],input[type=radio][data-event]')) {
      const data = el.selectedOptions?.[0]?.dataset;
      window.shukaTrack(el.dataset.event, {
        product: data?.product || el.dataset.product,
        channel: data?.channel || el.dataset.channel,
        category: data?.category || el.dataset.category
      });
    }
  }, true);
  document.addEventListener('submit', e => {
    const el = e.target;
    if (el.matches('form[data-event]')) window.shukaTrack(el.dataset.event, el.dataset);
  }, true);

  function start() {
    ready = true;
    pending.splice(0).forEach(([name, record]) => send(name, record));
    if (pageProduct) window.shukaTrack('product_view');
  }
  if (document.readyState === 'complete') start();
  else document.addEventListener('DOMContentLoaded', start, {once: true});
})();
