/* 数卡星球价格对比嵌入组件 v1.0.0（2026-12-31 上线）
 * 一行引入（把 your-site 换成你的专属 ref，YOUR5 换成专属券码）：
 * <div id="shuka-price-widget"></div>
 * <script src="https://shukaplanet.com/embed/embed.js" data-ref="your-site" data-coupon="YOUR5" data-target="#shuka-price-widget" defer></script>
 * 数据获取：先 fetch prices.json（本站已配 CORS Access-Control-Allow-Origin: *），
 * 失败时自动改用 script 引入 prices.js 兜底，跨站可用。
 * 说明：购买链接含合作归因参数，须披露分佣；ChatGPT Plus 充值需提交 Session JSON。
 */
(function (global) {
  "use strict";
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fillUrl(tpl, opts) {
    return String(tpl || "#")
      .replace(/\{ref\}/g, encodeURIComponent(opts.ref || "unknown"))
      .replace(/\{coupon\}/g, encodeURIComponent(opts.coupon || ""));
  }
  function renderHTML(data, opts) {
    opts = opts || {};
    var ref = opts.ref || "unknown";
    var coupon = opts.coupon || "";
    var rows = (data.items || []).map(function (it) {
      var isExample = it.status !== "verified" || it.price == null;
      var price = isExample ? "示例数据（未核实）" : "¥" + esc(it.price) + " / " + esc(it.period_days) + "天";
      var buy = isExample
        ? "<span>核实后开放</span>"
        : '<a href="' + esc(fillUrl(it.buy_url_template, opts)) + '" target="_blank" rel="sponsored nofollow noopener">查看购买</a>';
      return "<tr><td>" + esc(it.product) + "</td><td>" + esc(it.plan) + "</td><td>" + price +
        "</td><td>" + esc(it.requirements || "") + "</td><td>" + buy + "</td></tr>";
    }).join("");
    return '<div class="shuka-widget" style="font-family:system-ui,sans-serif;max-width:760px;border:1px solid #ddd;border-radius:12px;padding:16px">' +
      "<h3 style=\"margin:0 0 8px\">AI 订阅价格对比（数卡星球提供数据）</h3>" +
      '<p style="margin:0 0 8px;color:#555">数据更新时间：' + esc(data.updated_at || "未知") +
      (coupon ? "｜专属券码：" + esc(coupon) + "（下单时填写，以购买页可用规则为准）" : "") + "</p>" +
      '<table style="width:100%;border-collapse:collapse" border="1" cellpadding="8" cellspacing="0">' +
      "<thead><tr><th>产品</th><th>套餐</th><th>价格</th><th>充值要求</th><th>购买</th></tr></thead><tbody>" +
      rows + "</tbody></table>" +
      '<p style="color:#b00;margin:10px 0 4px">重要：ChatGPT Plus 充值需在自助充值中心提交 Session JSON，不是只需邮箱；介意提交 Session 的请勿下单。</p>' +
      '<p style="color:#666;font-size:13px;margin:4px 0">' + esc(data.disclaimer || "") + "</p>" +
      '<p style="color:#666;font-size:13px;margin:4px 0">披露：购买链接含合作归因参数（ref=' + esc(ref) +
      "），本站可能获得分佣，不影响你的购买价格（券码优惠以购买页为准）。</p></div>";
  }
  function loadViaScript(jsUrl) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = jsUrl;
      s.onload = function () {
        if (global.ShukaPlanetPrices) resolve(global.ShukaPlanetPrices);
        else reject(new Error("prices.js loaded but no data"));
      };
      s.onerror = function () { reject(new Error("prices.js load failed")); };
      document.head.appendChild(s);
    });
  }
  function loadData(jsonUrl) {
    return fetch(jsonUrl).then(function (r) {
      if (!r.ok) throw new Error("prices fetch " + r.status);
      return r.json();
    }).catch(function () {
      return loadViaScript(jsonUrl.replace(/prices\.json(\?.*)?$/, "prices.js"));
    });
  }
  function init(opts) {
    opts = opts || {};
    var el = typeof opts.target === "string" ? document.querySelector(opts.target) : opts.target;
    if (!el) return Promise.reject(new Error("target not found"));
    var url = opts.dataUrl || "https://shukaplanet.com/embed/prices.json";
    return loadData(url).then(function (data) { el.innerHTML = renderHTML(data, opts); return data; });
  }
  var api = { renderHTML: renderHTML, init: init, _esc: esc, _fillUrl: fillUrl };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.ShukaPlanetEmbed = api;
  if (typeof document !== "undefined" && document.currentScript && document.currentScript.dataset.ref) {
    var s = document.currentScript;
    var base = s.src.replace(/embed\.js(\?.*)?$/, "");
    var start = function () {
      init({ ref: s.dataset.ref, coupon: s.dataset.coupon || "", target: s.dataset.target || "#shuka-price-widget",
             dataUrl: s.dataset.url || (base + "prices.json") })
        .catch(function (e) { console.error("[shuka-embed]", e); });
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
    else start();
  }
})(typeof window !== "undefined" ? window : globalThis);
