#!/usr/bin/env python3
"""流量与点击统计接入(2026-12-13)。

配置在 analytics.json:
- cloudflare_beacon_token: Cloudflare Web Analytics 的 beacon token,
  站长在 Cloudflare 后台开通后填入;留空不加载外部脚本。
- umami_website_id: Umami Cloud Website ID;留空不加载。
两者可任填其一或都填。Cloudflare Web Analytics 只统计页面访问/来源,
不支持自定义点击事件;下单/TG 点击事件经 Umami track 上报(未接入 Umami 时
只进 window.dataLayer,不发任何外部请求,不拖慢、不报错)。
点击事件代码位全站常挂:原生 JS 事件委托,识别 16688 下单/店铺链接
(order_click)与 t.me/wzrjjl 频道链接(tg_click),带页面路径与目标链接。
"""
import html
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
MARKER = "<!-- shuka-analytics -->"

CLICK_JS = MARKER + """
<script>
(function(){
  document.addEventListener("click", function(e){
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if(!a) return;
    var href = a.href || "";
    var type = null;
    if(href.indexOf("16688.com.cn/goods/") > -1 || href.indexOf("16688.com.cn/shop/") > -1) type = "order_click";
    else if(href.indexOf("t.me/wzrjjl") > -1) type = "tg_click";
    if(!type) return;
    var payload = {page: location.pathname, href: href,
                   text: (a.textContent || "").trim().slice(0, 60)};
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({event: type, page: payload.page, href: payload.href});
    if(window.umami && typeof window.umami.track === "function"){
      try { window.umami.track(type, payload); } catch(err) {}
    }
    try { document.dispatchEvent(new CustomEvent("shuka:" + type, {detail: payload})); } catch(err) {}
  }, true);
})();
</script>"""


def load_config():
    cfg = {"cloudflare_beacon_token": "", "umami_website_id": ""}
    p = os.path.join(BASE, "analytics.json")
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            for k in cfg:
                cfg[k] = str(data.get(k) or "").strip()
        except (ValueError, OSError):
            pass
    return cfg


def head_snippet(cfg=None):
    """外部统计脚本(无 token/id 时为空,不加载、不报错)。"""
    cfg = cfg if cfg is not None else load_config()
    out = []
    if cfg.get("cloudflare_beacon_token"):
        out.append(
            '<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
            'data-cf-beacon=\'{"token": "%s"}\'></script>'
            % html.escape(cfg["cloudflare_beacon_token"], quote=True))
    if cfg.get("umami_website_id"):
        out.append(
            '<script defer src="https://cloud.umami.is/script.js" '
            'data-website-id="%s"></script>'
            % html.escape(cfg["umami_website_id"], quote=True))
    return ("\n  " + "\n  ".join(out)) if out else ""


def inject(page, cfg=None):
    """把统计脚本位注入完整 HTML 页(幂等:脚本/点击标记各自不重复注入)。

    旧页可能已有点击标记但当时未填 token/id,此时仍须补 head 统计脚本。
    """
    head = head_snippet(cfg)
    if head and "cloud.umami.is/script.js" not in page \
            and "static.cloudflareinsights.com/beacon.min.js" not in page \
            and "</head>" in page:
        page = page.replace("</head>", head + "\n</head>", 1)
    if MARKER not in page and "</body>" in page:
        page = page.replace("</body>", CLICK_JS + "\n</body>", 1)
    return page
