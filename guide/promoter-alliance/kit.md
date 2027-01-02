# 免费嵌入与自助使用材料包：价格徽章、组件与数据集

数卡星球的价格资产免费自助使用，不用申请、不用谈合作：贴上徽章或组件，数字随每日抓价自动更新。免费使用、保留署名、ref 仅统计来源、不承诺佣金。

本页由数卡星球发布。我们自己售卖 ChatGPT Plus 直充服务（¥128/月，充到买家自己的账号，质保30天、封号不保），与第三方报价分开标注。数卡星球**不是 OpenAI 官方，与其无任何官方授权或隶属关系**。个人卖家开不出增值税发票。

---

## 一、动态价格徽章（canonical）

一行 Markdown 把 ChatGPT Plus 直充带质保样本中位价贴进文章或 README：

`[![ChatGPT Plus 直充中位价](https://shukaplanet.com/badge/chatgpt-plus.svg)](https://shukaplanet.com/?utm_source=badge&utm_medium=image&utm_campaign=price-badge&ref=你的标识)`

- shields.io 动态版 endpoint：`https://shukaplanet.com/badge/chatgpt-plus-endpoint.json`
- 原始数据：`https://shukaplanet.com/badge/badge-data.json`（中位价、样本量、日期）
- 旧版徽章 plus.svg / plus.json 仍可用、不下线，新贴请用 canonical 版。
- 徽章显示的是第三方样本中位价，不带自营售价；数据超过 36 小时未更新会自动改显「价格核实中」。

## 二、价格嵌入组件

- canonical 组件：`https://shukaplanet.com/embed/widget.html`（4 品价格表）
- 数据：`https://shukaplanet.com/embed/prices.json`
- 组件为中立统计面：自营行不置顶、与第三方同表按价格序，购买链接含来源统计参数并带 sponsored 标记。

## 三、数据集与 API

- 价格指数数据集：[Hugging Face](https://huggingface.co/datasets/shukaplanet/chatgpt-plus-china-price-panel) / [魔搭 ModelScope](https://modelscope.cn/datasets/aamakelady/chatgpt-plus-china-price-panel)，CC BY 4.0
- 免密钥只读 API：`https://shukaplanet.com/openapi.json`；MCP 查价接口：`https://shukaplanet.com/mcp`
- 可分享价格图：`https://shukaplanet.com/tools/price-card/`

## 四、归因参数统一口径

- `ref=你的标识`：仅统计来源，任意字符串即可。
- 徽章链接固定带 `utm_source=badge&utm_medium=image&utm_campaign=price-badge`。
- 免费使用、保留署名「数卡星球 shukaplanet.com」与数据日期；ref 仅统计来源、不承诺佣金。

## 五、口径与边界

- 中位价只统计「本人账号直充且标注质保」的公开挂牌样本，成品号与裸低价不混算；挂牌价非成交价。
- 样本量小时中位价波动大，引用请带样本量与日期。
- 价格与库存以下单页为准。
