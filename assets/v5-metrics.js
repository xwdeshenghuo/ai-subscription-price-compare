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
    ['own_product_click', ['16688', 'own']],
    ['own_listing_click', ['16688', 'own']],
    ['own_shop_click', ['16688', 'shop']],
    ['own_product_view', ['own', 'own']],
    ['merchant_click', ['merchant', 'unknown']],
    ['official_click', ['official', 'product']],
    ['support_click', ['site', 'guide']],
    ['compare_filter', ['compare', 'all']],
    ['article_to_product', ['guide', 'article']],
    ['channel_click', ['telegram', 'unknown']],
    ['renewal_reminder', ['reminder', 'renewal']],
    ['price_alert_create', ['alert', 'alert']],
    ['search_query', ['search', 'all']],
    ['landing_view', ['site', 'guide']],
    ['price_card_generate', ['tool', 'tool']],
    ['price_card_download', ['tool', 'tool']],
    ['price_card_share_click', ['tool', 'tool']]
  ]);

  // Only a public static canonical path can identify a source page. From the
  // query string we read ONLY allowlisted utm_source/utm_campaign values
  // (fixed enums below, never free text); form values, button text, email,
  // user IDs and order data are never read.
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
  // Source tracking: which of our own placements brought this visit.
  // Allowlist only; anything else is dropped. Persisted for the session so
  // a later product click still carries the entry source.
  const utmSources = new Set([
    'telegram', 'zhihu', 'bilibili', 'xiaohongshu', 'toutiao', 'github',
    'ruanyf', 'content', 'dataset', 'tool', 'guide', 'search', 'direct',
    'share', 'share-card', 'wechat', 'juejin', 'csdn', 'x', 'skill', 'pair', 'embed', 'devto', 'v2ex', 'ai',
    'compare'
  ]);
  // Placements we do not control (e.g. a weekly's link to us) carry no UTM.
  // Derive the entry source from the referrer host, allowlist only, so a
  // later product click still says which placement brought the visit.
  const referrerSources = new Map([
    ['github.com', 'github'],
    ['www.ruanyifeng.com', 'ruanyf'],
    ['ruanyifeng.com', 'ruanyf'],
    ['juejin.cn', 'juejin'],
    ['blog.csdn.net', 'csdn'],
    ['www.zhihu.com', 'zhihu'],
    ['zhihu.com', 'zhihu'],
    ['x.com', 'x'],
    ['twitter.com', 'x'],
    ['t.me', 'telegram'],
    ['chatgpt.com', 'ai'],
    ['www.perplexity.ai', 'ai'],
    ['perplexity.ai', 'ai'],
    // Chinese price-compare pools that verifiably list our shop/site
    // (channel ledger, 2026-12-29). Their referrers were previously dropped.
    ['dingyuejia.com', 'compare'],
    ['airate.vip', 'compare'],
    ['aizz123.vip', 'compare'],
    ['aitest123.com', 'compare'],
    ['priceai.io', 'compare'], ['priceai.cc', 'compare'],
    ['aicheap.pro', 'compare'],
    ['aibj1.cc', 'compare'],
    ['emilyxy.com', 'compare'],
    ['mozhenzhen.com', 'compare'],
    ['hmd.ngo', 'compare'],
    ['wisdomstar.site', 'compare'],
    ['parity.sirhao.top', 'compare'],
    ['lowb.cc', 'compare'],
    ['cardnav.xyz', 'compare'],
    ['taofai.com', 'compare'],
    ['chaaijia.com', 'compare'],
    ['price.yufu.pub', 'compare'],
    ['jxsite.github.io', 'compare']
  ]);
  function referrerSource(host) {
    host = host.toLowerCase();
    const bare = host.replace(/^www\./, '');
    if (referrerSources.has(host) || referrerSources.has(bare)) return referrerSources.get(host) || referrerSources.get(bare);
    host = bare;
    if (/^(www\.)?google\./.test(host) || /^(www\.)?bing\./.test(host) || host === 'cn.bing.com' || /^(www\.)?baidu\.com$/.test(host)) return 'search';
    return '';
  }
  const utmCampaigns = new Set([
    'daily_price', 'brand_search', 'price_report', 'error_dict',
    'renewal', 'asset_sample', 'checklist', 'weekly', 'referral', 'creator', 'plus_readme',
    'pair_share', 'shuka_price', 'shuka-price', 'payfail-20261228', 'e3-price-card'
  ]);
  function referralSite(host) {
    const raw = host.toLowerCase();
    const bare = raw.replace(/^www\./, '');
    return referrerSources.has(bare) ? bare : referrerSources.has(raw) ? raw : '';
  }
  function entrySource() {
    try {
      const q = new URLSearchParams(location.search);
      const src = q.get('utm_source');
      const camp = q.get('utm_campaign');
      const found = {};
      if (utmSources.has(src)) found.src = src;
      if (utmCampaigns.has(camp)) found.campaign = camp;
      // Explicit campaign first, then a new external referrer, then same-session attribution.
      // Never carry yesterday's referrer into a new session or record arbitrary input.
      let ref;
      try { if(document.referrer) ref=new URL(document.referrer); } catch (_) {}
      if (ref && !hosts.has(ref.hostname)) {
        const fromReferrer=referrerSource(ref.hostname);
        if (!found.src && fromReferrer) found.src=fromReferrer;
        const site=referralSite(ref.hostname);
        if (site && (!found.src || found.src===fromReferrer)) found.ref_site=site;
      }
      if (!found.src && (!ref || hosts.has(ref.hostname))) {
        try {
          const saved=JSON.parse(sessionStorage.getItem('shuka_src_v2')||'{}');
          if(utmSources.has(saved.src)) {
            found.src=saved.src;
            if(!found.campaign && utmCampaigns.has(saved.campaign)) found.campaign=saved.campaign;
            if(referrerSources.has(saved.ref_site)) found.ref_site=saved.ref_site;
          }
        } catch (_) {}
      }
      if (found.src || found.campaign) {
        try { sessionStorage.setItem('shuka_src_v2', JSON.stringify(found)); } catch (_) {}
        return found;
      }
      return {};
    } catch (_) { return {}; }
  }
  const entry = entrySource();
  function productFrom(path) {
    const match = /^\/products\/([a-z0-9-]+)\/?$/.exec(path);
    return match && products.has(match[1]) ? match[1] : '';
  }
  const pageProduct = productFrom(page);

  let variant = '';
  function mountCheck() {
    const panel = document.getElementById('plus-check-v1');
    if (!panel || pageProduct !== 'chatgpt-plus') return;
    try {
      const key = 'shuka_plus_check_v1';
      let arm = localStorage.getItem(key);
      if (!['control','check'].includes(arm)) {
        arm = Math.random() < 0.5 ? 'control' : 'check';
        localStorage.setItem(key, arm);
      }
      variant = arm;
    } catch (_) { return; }
    if (variant !== 'check') return;
    const inputs = Array.from(panel.querySelectorAll('select'));
    const status = panel.querySelector('[role=status]');
    if (!status || inputs.length !== 3) { variant = ''; return; }
    function refresh() {
      const [free, active, prior] = inputs.map(x => x.value);
      status.textContent = free === 'n' ? '这款仅适用于个人免费账号，请先核对套餐。'
        : active === 'y' ? '暂不建议购买，请先核对订阅到期时间和自动续费。'
        : prior === 'y' ? '这款不适用于有上述开通记录的账号。'
        : [free, active, prior].includes('?') ? '请先在官方账号页面核对套餐和账单记录，确认前暂缓付款。'
        : free === 'y' && active === 'n' && prior === 'n' ? '初步符合页面条件。请再核对下单页限制和退款条款。'
        : '请逐项确认，答案不会上传。';
    }
    panel.addEventListener('change', refresh);
    refresh();
    panel.hidden = false;
  }
  function fields(name, props = {}) {
    const [channel, category] = defaults.get(name);
    const product = products.has(props.product) ? props.product : pageProduct;
    const record = {
      page,
      channel: channels.has(props.channel) ? props.channel : channel,
      category: categories.has(props.category) ? props.category : category
    };
    if (product) record.product = product;
    if (entry.src) record.src = entry.src;
    if (entry.campaign) record.campaign = entry.campaign;
    if (entry.ref_site) record.ref_site = entry.ref_site;
    if (variant && product === 'chatgpt-plus' && ['product_view','own_product_click'].includes(name)) record.plus_check_v1 = variant;
    return record;
  }

  // Also protect automatic SDK pageviews. Keep only the referrer's origin
  // and use the public path even for documents opened with private URL data.
  try{const q=new URLSearchParams(location.search);if(q.get('internal')==='1')localStorage.setItem('shuka_internal','1');if(q.get('internal')==='0')localStorage.removeItem('shuka_internal');}catch(_){}
  window.shukaBeforeSend = (type, payload) => {
    try{if(localStorage.getItem('shuka_internal')==='1')return false;}catch(_){}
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
      window.shukaTrack('own_shop_click', {category: 'shop', channel: '16688'});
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
    if (el.dataset.event) {
      let name=el.dataset.event;
      if(name==='own_product_click' && el.matches('a[href]')) {
        try {
          const url=new URL(el.href);
          if(/^\/shop\/S833876\/?$/.test(url.pathname)) name='own_shop_click';
        } catch (_) {}
      }
      window.shukaTrack(name, el.dataset);
    }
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
    mountCheck();
    // Umami is a deferred script and may land after DOMContentLoaded; flushing
    // into a missing SDK used to drop early buy clicks silently. Retry briefly.
    if (!window.umami?.track && pending.length && (start.tries = (start.tries || 0) + 1) <= 20) { setTimeout(start, 250); return; }
    ready = true;
    pending.splice(0).forEach(([name, record]) => send(name, record));
    if (pageProduct) window.shukaTrack('product_view');
    try {
      if (entry.src && !sessionStorage.getItem('shuka_landing_view')) {
        sessionStorage.setItem('shuka_landing_view', '1');
        window.shukaTrack('landing_view');
      }
    } catch (_) {}
  }
  if (document.readyState === 'complete') start();
  else document.addEventListener('DOMContentLoaded', start, {once: true});
})();
