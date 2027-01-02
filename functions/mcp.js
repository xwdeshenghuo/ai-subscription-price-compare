// Remote MCP endpoint (Streamable HTTP, stateless) for shukaplanet.com/mcp
// Tools mirror the local shuka-price package: get_price / compare_prices / list_products.
// Data: site's own public JSON (/api/latest.json + /api/categories.json), cached
// in-isolate + Cache API for 10 minutes to stay well under Workers Free CPU limits.
// Own-shop price (数卡星球, disclosed) and market samples are labelled separately
// with source + checked date; own price is never pinned or weighted.

const SERVER_INFO = { name: 'shuka-price', version: '0.1.0' };
const PROTOCOL_VERSIONS = ['2025-03-26', '2024-11-05'];
const CACHE_MS = 10 * 60 * 1000;
const DISCLAIMER =
  '价格为来源页标注价，库存/质保/交付以下单页为准；本工具与各厂商无隶属关系，不承诺账号绝对安全或永不封号。';

const ALIASES = {
  plus: 'chatgpt-plus', chatgpt: 'chatgpt-plus', gpt: 'chatgpt-plus', 'chatgpt-plus': 'chatgpt-plus',
  go: 'chatgpt-go', 'chatgpt-go': 'chatgpt-go',
  gemini: 'gemini-pro', 'gemini-pro': 'gemini-pro', google: 'gemini-pro',
  claude: 'claude-pro', 'claude-pro': 'claude-pro',
  grok: 'grok-plus', 'grok-plus': 'grok-plus', supergrok: 'grok-premium', 'grok-premium': 'grok-premium',
  youtube: 'youtube-premium', yt: 'youtube-premium', 'youtube-premium': 'youtube-premium',
  cursor: 'cursor-pro', 'cursor-pro': 'cursor-pro',
  perplexity: 'perplexity-pro', pplx: 'perplexity-pro', 'perplexity-pro': 'perplexity-pro',
  midjourney: 'midjourney', mj: 'midjourney',
  codex: 'codex-credits', 'codex-credits': 'codex-credits',
};
const CAT_SLUGS = { 'claude-pro': 1, 'gemini-pro': 1, 'grok-plus': 1, 'grok-premium': 1, 'cursor-pro': 1 };

const TOOLS = [
  {
    name: 'get_price',
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: true },
    description:
      '查单个 AI 订阅的当前报价：自营价（数卡星球 16688 店，含披露）与市场样本分开标注来源和核价日期；自营带交付标签/赔付分级/实付口径三字段，Plus 市场样本带三标签分布（只从标题明文派生，无据标未知）。支持别名：plus/gemini/claude/grok/youtube/cursor/perplexity/midjourney/codex。',
    inputSchema: {
      type: 'object',
      properties: { product: { type: 'string', description: '产品名或别名，如 plus、claude-pro、Gemini' } },
      required: ['product'],
    },
  },
  {
    name: 'compare_prices',
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: true },
    description:
      '中立对比：自营价 vs 市场直充带质保样本中位/区间（自营不置顶不加权），标注样本量、来源与核价日期，自营三字段（交付/赔付/实付口径）与 Plus 市场三标签分布一并给出，并说明不同质保/交付条件不可直接等同。',
    inputSchema: {
      type: 'object',
      properties: { product: { type: 'string', description: '产品名或别名，如 plus' } },
      required: ['product'],
    },
  },
  {
    name: 'list_products',
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: true },
    description: '列出全部可查产品：官方锚点价、自营价（无自营为 null）、市场摘要、核价日期与详情页。相关免费工具（本站自营站点）：重复扣费自查 https://shukaplanet.com/audit/ 、取消Plus英文指南 https://shukaplanet.com/en/cancel-chatgpt-plus/ 、到期提醒 https://shukaplanet.com/remind/ 。',
    inputSchema: { type: 'object', properties: {} },
  },
];

// ---- data layer (cached) ----
let memo = null; // {at, data}

async function fetchJson(context, path) {
  const url = new URL(path, context.request.url);
  // Prefer the Pages ASSETS binding (no network hop); fall back to plain fetch.
  let res = null;
  if (context.env && context.env.ASSETS) {
    res = await context.env.ASSETS.fetch(new Request(url.toString()));
  }
  if (!res || !res.ok) {
    res = await fetch(url.toString(), { cf: { cacheTtl: 600, cacheEverything: true } });
  }
  if (!res.ok) throw new Error('HTTP ' + res.status + ' ' + path);
  return res.json();
}

async function loadData(context) {
  if (memo && Date.now() - memo.at < CACHE_MS) return memo.data;

  // Cache API layer (survives isolate recycling): store normalized payload.
  const cacheKey = new Request('https://shukaplanet.com/mcp-cache/v2');
  let cache = null;
  try {
    cache = caches.default;
    const hit = await cache.match(cacheKey);
    if (hit) {
      const data = await hit.json();
      memo = { at: Date.now(), data };
      return data;
    }
  } catch (_) { /* cache unavailable (local dev) — fall through */ }

  const [latest, categories, prices] = await Promise.all([
    fetchJson(context, '/api/latest.json'),
    fetchJson(context, '/api/categories.json'),
    fetchJson(context, '/api/prices.json').catch(() => null), // 三标签分布可选，失败不拖垮查价
  ]);
  const data = normalize(latest, categories, prices);
  memo = { at: Date.now(), data };
  if (cache) {
    const stored = new Response(JSON.stringify(data), {
      headers: { 'content-type': 'application/json', 'cache-control': 'public, max-age=600' },
    });
    context.waitUntil(cache.put(cacheKey, stored));
  }
  return data;
}

// 市场三标签分布：只统计 api/prices.json 明文派生字段，无据即「未知/未明」，不推断。
function labelDistribution(prices) {
  const items = (prices && prices.items) || [];
  if (!items.length) return null;
  const dist = (key) => {
    const out = {};
    for (const i of items) { const v = i[key] || '未知'; out[v] = (out[v] || 0) + 1; }
    return out;
  };
  return {
    sample_count: items.length,
    delivery_label: dist('delivery_label'),
    compensation: dist('compensation'),
    fee_note: dist('fee_note'),
    source_url: 'https://shukaplanet.com/api/prices.json',
    fetched_at: (prices.meta && prices.meta.fetched_at) || null,
    note: 'ChatGPT Plus 公开报价样本三标签分布，只从商品标题明文派生，无据标未知/未明；分布不代表各家真实履约。',
  };
}

function normalize(latest, categories, prices) {
  const ownByName = {};
  for (const p of (latest.own_shop && latest.own_shop.products) || []) ownByName[p.name] = p;

  const catBySlug = {};
  for (const [cid, c] of Object.entries(categories.categories || {})) {
    if (!CAT_SLUGS[cid]) continue;
    catBySlug[cid] = {
      source: c.source, source_url: c.source_url, fetched_at: c.fetched_at,
      sample_count: c.count, shops: c.shops,
      direct_warranty: c.direct, all: c.all,
    };
  }

  const products = (latest.products || []).map((p) => {
    const own = ownByName[p.name] || null;
    const item = {
      slug: p.slug,
      name: p.name,
      official_anchor: p.official_anchor,
      detail_url: p.url,
      own: p.own_price_cny == null ? null : {
        seller: '数卡星球（自营，16688 店）',
        disclosure: '本工具由数卡星球维护，自营价仅为样本之一，不代表最低价',
        price_cny: p.own_price_cny,
        note: own ? own.note : p.standard_answer,
        warranty: own ? own.warranty_label : null,
        fulfillment: own ? own.fulfillment : null,
        requirement: own ? (own.requirement || null) : null,
        delivery_label: (own && own.delivery_label) || '未知',
        compensation: (own && own.compensation) || '未知',
        fee_note: (own && own.fee_note) || '实付口径未明，以下单页为准',
        buy_url: own ? own.url : null,
        checked_at: own ? own.updated : latest.generated_at,
        authorization: p.authorization,
      },
      market: {
        summary: p.market,
        source: latest.source,
        source_url: 'https://shukaplanet.com/api/latest.json',
        checked_at: latest.generated_at,
      },
    };
    if (p.slug === 'chatgpt-plus' && latest.chatgpt_plus_market) {
      const m = latest.chatgpt_plus_market;
      item.market.direct_warranty = {
        count: m.direct_warranty_count,
        median_cny: m.direct_warranty_median_cny,
        range_cny: m.direct_warranty_range_cny,
        checked_at: m.date,
        note: '直充带质保样本（严选口径，非全网全部报价）',
      };
    }
    if (p.slug === 'chatgpt-plus') item.market.label_distribution = labelDistribution(prices);
    if (catBySlug[p.slug]) item.market.category_stats = catBySlug[p.slug];
    return item;
  });

  return {
    generated_at: latest.generated_at,
    categories_fetched_at: categories.fetched_at,
    source: latest.source,
    data_boundary: latest.data_boundary,
    products,
  };
}

function findProduct(data, query) {
  const q = String(query || '').trim().toLowerCase().replace(/\s+/g, '-');
  const slug = ALIASES[q];
  if (slug) return data.products.find((p) => p.slug === slug) || null;
  return data.products.find((p) => p.name.toLowerCase().includes(q) || p.slug.includes(q)) || null;
}

async function callTool(context, name, args) {
  args = args || {};
  const data = await loadData(context);
  if (name === 'list_products') {
    return {
      products: data.products.map((p) => ({
        slug: p.slug, name: p.name, official_anchor: p.official_anchor,
        own_price_cny: p.own ? p.own.price_cny : null,
        own_checked_at: p.own ? p.own.checked_at : null,
        market_summary: p.market.summary, detail_url: p.detail_url,
      })),
      aliases: ALIASES,
      generated_at: data.generated_at,
      categories_fetched_at: data.categories_fetched_at,
      data_boundary: data.data_boundary, disclaimer: DISCLAIMER,
    };
  }
  if (name !== 'get_price' && name !== 'compare_prices') {
    throw Object.assign(new Error('Unknown tool: ' + name), { code: -32602 });
  }
  const p = findProduct(data, args.product);
  if (!p) return { error: `未找到产品「${args.product}」`, available: data.products.map((x) => x.slug) };
  if (name === 'get_price') {
    return {
      product: p.name, slug: p.slug, official_anchor: p.official_anchor, detail_url: p.detail_url,
      own: p.own, market: p.market,
      generated_at: data.generated_at, data_boundary: data.data_boundary, disclaimer: DISCLAIMER,
    };
  }
  // compare_prices
  const dw = p.market.direct_warranty ||
    (p.market.category_stats && p.market.category_stats.direct_warranty && p.market.category_stats.direct_warranty.count
      ? {
          count: p.market.category_stats.direct_warranty.count,
          median_cny: p.market.category_stats.direct_warranty.median,
          range_cny: [p.market.category_stats.direct_warranty.min, p.market.category_stats.direct_warranty.max],
          checked_at: p.market.category_stats.fetched_at,
          note: '直充档样本（' + p.market.category_stats.source + '）',
        }
      : null);
  let position = null;
  if (p.own && dw && dw.median_cny != null) {
    const diff = +(p.own.price_cny - dw.median_cny).toFixed(2);
    position = {
      own_price_cny: p.own.price_cny,
      market_direct_median_cny: dw.median_cny,
      diff_vs_median_cny: diff,
      reading: diff < 0 ? `自营价低于直充样本中位 ¥${Math.abs(diff)}`
        : diff > 0 ? `自营价高于直充样本中位 ¥${diff}（中位样本含不同质保/交付条件，不可直接等同）`
        : '自营价与直充样本中位相同',
    };
  }
  return {
    product: p.name, slug: p.slug, official_anchor: p.official_anchor, detail_url: p.detail_url,
    own: p.own,
    market: {
      summary: p.market.summary, direct_warranty: dw,
      label_distribution: p.market.label_distribution || null,
      category_stats: p.market.category_stats || null,
      source: p.market.source, source_url: p.market.source_url, checked_at: p.market.checked_at,
    },
    position,
    note: '中立对比：自营价不置顶、不加权；低价样本可能为成品号/共享/无质保，与直充带质保不可直接比。',
    generated_at: data.generated_at, data_boundary: data.data_boundary, disclaimer: DISCLAIMER,
  };
}

// ---- JSON-RPC layer ----
async function handleMessage(context, msg) {
  if (!msg || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') {
    return { jsonrpc: '2.0', id: (msg && msg.id) ?? null, error: { code: -32600, message: 'Invalid Request' } };
  }
  const isNotification = msg.id === undefined || msg.id === null;
  try {
    let result;
    switch (msg.method) {
      case 'initialize': {
        const wanted = msg.params && msg.params.protocolVersion;
        result = {
          protocolVersion: PROTOCOL_VERSIONS.includes(wanted) ? wanted : PROTOCOL_VERSIONS[0],
          capabilities: { tools: { listChanged: false } },
          serverInfo: SERVER_INFO,
          instructions:
            'AI 订阅查价（数卡星球 shukaplanet.com 数据）。自营价与市场价分开标注来源/核价日期；下单前以下单页为准。',
        };
        break;
      }
      case 'ping': result = {}; break;
      case 'tools/list': result = { tools: TOOLS }; break;
      case 'tools/call': {
        const out = await callTool(context, msg.params && msg.params.name, msg.params && msg.params.arguments);
        result = {
          content: [{ type: 'text', text: JSON.stringify(out, null, 2) }],
          structuredContent: out,
          isError: !!out.error,
        };
        break;
      }
      default:
        if (isNotification) return null;
        return { jsonrpc: '2.0', id: msg.id, error: { code: -32601, message: 'Method not found: ' + msg.method } };
    }
    if (isNotification) return null;
    return { jsonrpc: '2.0', id: msg.id, result };
  } catch (e) {
    if (isNotification) return null;
    return { jsonrpc: '2.0', id: msg.id, error: { code: e.code || -32603, message: String(e.message || e) } };
  }
}

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'POST, GET, OPTIONS',
  'access-control-allow-headers': 'content-type, mcp-session-id, mcp-protocol-version, last-event-id',
  'access-control-expose-headers': 'mcp-session-id',
};

function jsonResponse(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { 'content-type': 'application/json', ...CORS },
  });
}

export async function onRequestPost(context) {
  let msg;
  try {
    msg = await context.request.json();
  } catch (_) {
    return jsonResponse({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }, 400);
  }
  if (Array.isArray(msg)) {
    const outs = (await Promise.all(msg.map((m) => handleMessage(context, m)))).filter((o) => o !== null);
    if (!outs.length) return new Response(null, { status: 202, headers: CORS });
    return jsonResponse(outs);
  }
  const out = await handleMessage(context, msg);
  if (out === null) return new Response(null, { status: 202, headers: CORS });
  return jsonResponse(out);
}

export async function onRequestGet() {
  // Stateless server: no server-initiated SSE stream.
  return jsonResponse(
    { jsonrpc: '2.0', id: null, error: { code: -32000, message: 'Method Not Allowed: stateless server, use POST' } },
    405,
  );
}

export async function onRequestOptions() {
  return new Response(null, { status: 204, headers: CORS });
}
