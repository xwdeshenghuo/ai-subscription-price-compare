# 流量与点击统计接入（#99，2026-12-13 代码侧就绪）

配置在仓库根目录 analytics.json，二选一或都填，填完重新构建部署即生效：
- cloudflare_beacon_token：Cloudflare 后台 -> Web Analytics -> 添加 shukaplanet.com -> 复制 beacon token 填入。只统计页面访问与来源，免费、不弹窗。
- umami_website_id：Umami Cloud 建站（shukaplanet.com）后复制 Website ID 填入。
- 两者都留空：不加载任何外部统计脚本，不报错、不拖慢。

点击事件：全站已挂原生 JS 代码位，识别 16688 下单/店铺链接（order_click）与
t.me/wzrjjl 频道链接（tg_click），带页面路径。Cloudflare Web Analytics 不支持
自定义事件，点击数据经 Umami track 上报；未接入 Umami 前只进 window.dataLayer，
不发外部请求。想看哪页带单，Umami 必须接；只想看访客来源，Cloudflare 就够。
填入后验证：打开首页看对应后台实时访客 +1，点一次下单按钮看 Umami 事件。
在拿到 token/ID 前不冒充已接入、无访客数据不编造。
