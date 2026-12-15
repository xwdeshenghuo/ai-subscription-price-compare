# V5 访问与事件统计

analytics.json 的 umami_website_id 用于现有 Umami 站点，cloudflare_beacon_token 可选。
未填写时不加载相应外部脚本。首次测试请用隔离浏览器和虚拟 ID，不向线上站点提交测试数据。

analytics.head_snippet() 先加载 assets/v5-metrics.js，再加载 Umami。
只有 shukaplanet.com 和 www.shukaplanet.com 启用统计提交。
自定义事件只含公开页面路径、预设商品 ID、渠道与分类，不上报搜索原文、支付信息或提醒内容。

商品浏览记录 product_view。自营、商家、官方、售后和频道入口分别记录
own_product_click、merchant_click、official_click、support_click、channel_click。
筛选记录 compare_filter，文章转商品记录 article_to_product，搜索记录 search_query。
提醒保存成功后才记录 renewal_reminder 或 price_alert_create。跳转次数不能当作实际订单。

脚本未加载时仅保留当前页的 window.dataLayer 记录。离线测试见 tests/v5-metrics.test.cjs。
