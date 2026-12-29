/* 数卡星球 AI 订阅查价小组件 v1.0
 * 用法（博客/文档站，粘贴即用）:
 *   <div data-shuka-widget data-ref="你的分发标识"></div>
 *   <script async src="https://shukaplanet.com/widget.js"></script>
 * 数据: https://shukaplanet.com/api/prices.json （公开接口，CORS:*，每日抓价更新）
 * 设计原则: 中立比价（自营不置顶、明确标注自营）、无 cookie、无追踪脚本、
 *           失败时静默降级为静态链接，绝不拖垮宿主页面。
 */
(function (global) {
  "use strict";
  var API = "https://shukaplanet.com/api/prices.json";
  var SITE = "https://shukaplanet.com/";

  function median(nums) {
    if (!nums.length) return null;
    var s = nums.slice().sort(function (a, b) { return a - b; });
    var m = Math.floor(s.length / 2);
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }

  // 纯函数：从 prices.json 提取可展示摘要（node 测试直接调用）
  function summarize(data) {
    var items = (data && data.items) || [];
    var direct = items.filter(function (i) { return i.mode === "直充带质保" && i.price > 0; });
    var own = items.filter(function (i) { return /数卡星球/.test(i.shop || ""); })[0] || null;
    var prices = direct.map(function (i) { return i.price; });
    return {
      fetchedAt: (data && data.meta && data.meta.fetched_at) || null,
      sample: direct.length,
      median: median(prices),
      min: prices.length ? Math.min.apply(null, prices) : null,
      max: prices.length ? Math.max.apply(null, prices) : null,
      ownPrice: own ? own.price : null,
      ownTitle: own ? own.title : null,
    };
  }

  function siteUrl(ref) {
    var u = SITE + "?utm_source=widget&utm_medium=embed";
    if (ref) u += "&ref=" + encodeURIComponent(String(ref).slice(0, 32));
    return u;
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function renderHTML(sum, ref) {
    var date = sum.fetchedAt ? esc(sum.fetchedAt.slice(0, 10)) : "—";
    var med = sum.median != null ? "¥" + sum.median : "暂无样本";
    var range = sum.min != null ? "¥" + sum.min + "–¥" + sum.max : "—";
    var own = sum.ownPrice != null ? "¥" + sum.ownPrice + "/月" : "见站内";
    return (
      '<div style="font:14px/1.6 -apple-system,Segoe UI,Roboto,sans-serif;border:1px solid #e5e7eb;border-radius:12px;padding:14px 16px;max-width:360px;background:#fff;color:#111">' +
      '<div style="font-weight:600">ChatGPT Plus 代充行情 · ' + date + "</div>" +
      '<div>本人账号直充带质保中位价 <b>' + med + "</b>（" + sum.sample + " 条样本，区间 " + range + "）</div>" +
      '<div>数卡星球自营（披露）：' + own + "，质保30天</div>" +
      '<div style="color:#6b7280;font-size:12px">裸低价多为成品号/资格型，与直充不可直接等同。价格以下单页为准。</div>' +
      '<a href="' + esc(siteUrl(ref)) + '" target="_blank" rel="noopener" style="color:#2563eb;text-decoration:none">查全部 AI 订阅比价 → shukaplanet.com</a>' +
      "</div>"
    );
  }

  function mount(el) {
    var ref = el.getAttribute("data-ref") || "";
    el.innerHTML = renderHTML({ sample: 0, median: null, min: null, max: null, ownPrice: null, fetchedAt: null }, ref);
    fetch(API)
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (data) { el.innerHTML = renderHTML(summarize(data), ref); })
      .catch(function () { /* 降级：保留静态链接卡，不报错、不阻塞宿主 */ });
  }

  if (typeof document !== "undefined") {
    var boot = function () {
      document.querySelectorAll("[data-shuka-widget]").forEach(mount);
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
    else boot();
  }

  // node 测试导出（浏览器忽略）
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { summarize: summarize, median: median, renderHTML: renderHTML, siteUrl: siteUrl };
  }
  global.ShukaWidget = { summarize: summarize, renderHTML: renderHTML };
})(typeof window !== "undefined" ? window : globalThis);
