# 数卡星球价格对比嵌入组件（2026-12-31 上线）

## 1、文件
1、prices.json：公开价格数据（ChatGPT Plus ¥128/30天，2026-12-31 口径），已配 CORS `Access-Control-Allow-Origin: *`（见仓库根 `_headers`，仅作用于 /embed/）。
2、prices.js：同一数据的 script 引入兜底，fetch 失败时 embed.js 自动切换，跨站可用。
3、embed.js：嵌入组件，一行 script 引入。
4、widget.html：使用说明与在线演示页 https://shukaplanet.com/embed/widget.html

## 2、一行引入
```html
<div id="shuka-price-widget"></div>
<script src="https://shukaplanet.com/embed/embed.js" data-ref="your-site" data-coupon="YOUR5" data-target="#shuka-price-widget" defer></script>
```
ref/coupon 为合作方专属归因标识，一站一 ref，不共用、不冒用。

## 3、硬线
1、必须明说：ChatGPT Plus 充值需在自助充值中心提交 Session JSON，不是只需邮箱。
2、必须披露分佣；购买链接 rel="sponsored nofollow noopener"。
3、价格带更新时间与免责声明，下单前以购买页为准；不宣称全网最低价。
4、组件不收集、不传递任何登录凭据。
