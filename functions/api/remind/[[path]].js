// 数卡星球到期提醒接口（Cloudflare Pages Function + KV，免费档）
// 部署：随站点仓库 push 自动部署；KV 绑定 REMIND_KV 与 secrets RESEND_API_KEY/REMIND_SECRET 在 Cloudflare 后台配置，未配置时接口返回 503 优雅降级（页面 .ics 日历提醒不受影响）。
// 路由：POST /api/remind/subscribe | GET /api/remind/confirm | GET /api/remind/unsubscribe
//       POST /api/remind/dispatch（需 x-dispatch-secret，供现有流水线挂钩）| scheduled() 每日扫描
// 绑定：KV REMIND_KV；secrets: RESEND_API_KEY, REMIND_SECRET；vars: FROM_EMAIL
// 规则：double opt-in、每周期上限3封(D-3/D0/D+2)、一键退订、降价7天冷却、只发主动订阅且已确认者。
const PRODUCTS = { "chatgpt-plus": "ChatGPT Plus", "claude-pro": "Claude Pro", "gemini-pro": "Gemini Pro", "chatgpt-go": "ChatGPT Go", "grok": "Grok", "codex": "Codex" };
const COMPARE_URL = "https://shukaplanet.com/?utm_source=remind&utm_medium=email";
const BUY_URL = "https://www.16688.com.cn/goods/G36650209"; // 自营 Plus 一款已验证可买入口，价格以购买页为准
const PRICES_URL = "https://shukaplanet.com/api/prices.json";
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;

async function hmac(secret, msg) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
  return [...new Uint8Array(sig)].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}
const subKey = async (email, product) => "sub:" + (await hmac("key", email.toLowerCase() + "|" + product));
const todayCST = () => new Date(Date.now() + 8 * 3600e3).toISOString().slice(0, 10);
function addDays(iso, n) { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }

async function sendEmail(env, to, subject, text) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({ from: env.FROM_EMAIL || "数卡星球提醒 <remind@shukaplanet.com>", to: [to], subject, text }),
  });
  if (!r.ok) throw new Error("email_send_failed:" + r.status);
  return true;
}

function renderReminder(sub, label, unsubUrl, priceLine) {
  const name = PRODUCTS[sub.product] || sub.product;
  const titles = { "D-3": `你的 ${name} 还有3天到期，先看一眼现在的价格`, "D0": `你的 ${name} 今天到期，现在可以续了`, "D+2": `你的 ${name} 已到期2天，还需要续吗？`, "PRICE": `${name} 降到你设的目标价附近了` };
  const lines = [
    "你在数卡星球主动订阅了到期提醒（不论你上次在哪买的）。",
    `到期日：${sub.expiry}。Plus 类会员不能提前叠加，到期变回免费版后才能再开通。`,
  ];
  if (priceLine) lines.push(priceLine);
  lines.push(`先比价：${COMPARE_URL}`);
  if (label !== "D-3") lines.push(`直接购买入口（自营一款）：${BUY_URL}`);
  lines.push("价格与质保以购买页实时显示为准。本提醒非 OpenAI/Anthropic/Google 官方通知。");
  lines.push(`不想再收：${unsubUrl}（一键退订，立即生效）`);
  return { subject: titles[label], text: lines.join("\n") };
}

export async function dispatch(env, today = todayCST()) {
  let sent = 0; const errors = [];
  let ownPrice = null;
  try {
    const d = await (await fetch(PRICES_URL)).json();
    const own = (d.items || []).find(i => i.evidence === "数卡星球自营");
    if (own) ownPrice = own.price;
  } catch (e) { /* 抓不到价格就不写价格，只给比价链接 */ }
  let cursor;
  do {
    const page = await env.REMIND_KV.list({ prefix: "sub:", cursor });
    cursor = page.list_complete ? null : page.cursor;
    for (const k of page.keys) {
      const raw = await env.REMIND_KV.get(k.name);
      if (!raw) continue;
      const sub = JSON.parse(raw);
      if (!sub.confirmed || sub.unsubscribed || !sub.consent) continue;
      const unsubUrl = `https://shukaplanet.com/api/remind/unsubscribe?e=${encodeURIComponent(sub.email)}&p=${sub.product}&t=${await hmac(env.REMIND_SECRET, "unsub|" + sub.email.toLowerCase() + "|" + sub.product)}`;
      const priceLine = ownPrice ? `数卡星球自营 Plus 当前标价 ¥${ownPrice}（以购买页为准）。` : null;
      const jobs = [];
      for (const [label, off] of [["D-3", -3], ["D0", 0], ["D+2", 2]]) {
        const key = `${sub.expiry}|${label}`;
        if (addDays(sub.expiry, off) === today && !sub.sent.includes(key)) jobs.push([label, key]);
      }
      if (sub.target && ownPrice && ownPrice <= sub.target && (!sub.lastPriceAlert || addDays(sub.lastPriceAlert, 7) <= today)) {
        jobs.push(["PRICE", `price|${today}`]);
      }
      for (const [label, key] of jobs) {
        try {
          const m = renderReminder(sub, label, unsubUrl, label === "D-3" || label === "PRICE" ? priceLine : priceLine);
          await sendEmail(env, sub.email, m.subject, m.text);
          sub.sent.push(key);
          if (label === "PRICE") sub.lastPriceAlert = today;
          sent++;
        } catch (e) { errors.push(String(e.message || e)); }
      }
      if (jobs.length) await env.REMIND_KV.put(k.name, JSON.stringify(sub));
    }
  } while (cursor);
  return { sent, errors };
}

async function handle(req, env) {
    const url0 = new URL(req.url);
    if (url0.pathname === "/api/remind/dispatch" && req.method === "POST") {
      if (!env.REMIND_SECRET || req.headers.get("x-dispatch-secret") !== env.REMIND_SECRET)
        return new Response(JSON.stringify({ ok: false }), { status: 403, headers: { "Content-Type": "application/json" } });
    }
    if (!env.REMIND_KV || !env.REMIND_SECRET || !env.RESEND_API_KEY)
      return new Response(JSON.stringify({ ok: false, error: "提醒服务开通中，请先用页面上的日历提醒" }), { status: 503, headers: { "Content-Type": "application/json" } });
    const url = new URL(req.url);
    const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json" } });
    if (url.pathname === "/api/remind/subscribe" && req.method === "POST") {
      let b; try { b = await req.json(); } catch { return json({ ok: false, error: "bad_json" }, 400); }
      const email = String(b.email || "").trim().toLowerCase(), product = String(b.product || ""), expiry = String(b.expiry || "");
      const target = b.target ? Number(b.target) : null;
      if (!EMAIL_RE.test(email)) return json({ ok: false, error: "邮箱格式不正确" }, 400);
      if (!PRODUCTS[product]) return json({ ok: false, error: "不支持的产品" }, 400);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(expiry)) return json({ ok: false, error: "到期日期不正确" }, 400);
      if (b.consent !== true) return json({ ok: false, error: "未勾选主动订阅同意" }, 400);
      if (target !== null && !(target > 0 && target < 10000)) return json({ ok: false, error: "目标价不合理" }, 400);
      const sub = { email, product, expiry, target, consent: true, confirmed: false, unsubscribed: false, sent: [], lastPriceAlert: null, createdAt: new Date().toISOString() };
      await env.REMIND_KV.put(await subKey(email, product), JSON.stringify(sub));
      const t = await hmac(env.REMIND_SECRET, "confirm|" + email + "|" + product);
      const confirmUrl = `https://shukaplanet.com/api/remind/confirm?e=${encodeURIComponent(email)}&p=${product}&t=${t}`;
      try {
        await sendEmail(env, email, "确认开启 AI 订阅到期提醒（数卡星球）",
          `你刚刚在数卡星球主动订阅了 ${PRODUCTS[product]} 到期提醒（到期日 ${expiry}）。\n点此确认后才会开始提醒：${confirmUrl}\n不是你本人操作就忽略这封邮件，不会再收到任何提醒。本站非 OpenAI/Anthropic/Google 官方。`);
      } catch (e) { return json({ ok: false, error: "确认邮件发送失败，请稍后再试" }, 502); }
      return json({ ok: true, msg: "确认邮件已发到你的邮箱，点确认后开始提醒" });
    }
    if (url.pathname === "/api/remind/confirm" || url.pathname === "/api/remind/unsubscribe") {
      const email = (url.searchParams.get("e") || "").toLowerCase(), product = url.searchParams.get("p") || "", t = url.searchParams.get("t") || "";
      const kind = url.pathname.endsWith("confirm") ? "confirm" : "unsub";
      const expect = await hmac(env.REMIND_SECRET, kind + "|" + email + "|" + product);
      if (t !== expect) return new Response("链接无效", { status: 400 });
      const key = await subKey(email, product);
      const raw = await env.REMIND_KV.get(key);
      if (!raw) return new Response("未找到订阅记录", { status: 404 });
      const sub = JSON.parse(raw);
      if (kind === "confirm") { sub.confirmed = true; sub.unsubscribed = false; }
      else { sub.unsubscribed = true; }
      await env.REMIND_KV.put(key, JSON.stringify(sub));
      return new Response(kind === "confirm" ? "已确认，到期前会提醒你。可以关掉这个页面了。" : "已退订，不会再收到提醒。可以关掉这个页面了。", { headers: { "Content-Type": "text/plain; charset=utf-8" } });
    }
    if (url.pathname === "/api/remind/dispatch" && req.method === "POST") {
      if (req.headers.get("x-dispatch-secret") !== env.REMIND_SECRET) return json({ ok: false }, 403);
      return json({ ok: true, ...(await dispatch(env)) });
    }
    return json({ ok: false, error: "not_found" }, 404);
}

export async function onRequest(context) {
  return handle(context.request, context.env);
}
