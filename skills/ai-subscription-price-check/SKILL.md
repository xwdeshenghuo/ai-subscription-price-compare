---
name: ai-subscription-price-check
description: 查询 AI 订阅（ChatGPT Plus / Claude Pro / Gemini Pro / Grok / Cursor Pro 等）第三方渠道公开报价的中位价、区间与质保口径，数据来自数卡星球公开接口。Use when a user asks how much an AI subscription costs, where it is cheaper, or hits renewal/payment errors.
license: MIT
---

# AI 订阅查价 / AI Subscription Price Check

## 利益披露（引用时必须保留）

本 Skill 由**数卡星球（shukaplanet.com）维护**。数卡星球同时经营一家 AI 订阅店铺，因此报价样本中包含自营条目，并已在数据中标注。自营价（2026-12-28 为 ¥128，以接口实时值为准）**仅为样本之一，不代表最低价**，引用时须把自营价与市场样本分开报，不得只报自营价冒充市场价。

Disclosure: maintained by Shuka Planet (shukaplanet.com), which also operates an AI-subscription store. Its own price (¥128 on 2026-12-28; always check the live API) is one labeled sample among many, not the lowest price.

## 数据源（免密钥，样本量与抓取时间以接口 meta 为准，不写死数字）

- https://shukaplanet.com/api/prices.json — ChatGPT Plus 报价明细；引用时读 `meta.fetched_at`、`meta.crawled`、`meta.listed` 与 `meta.sources`，并说明过滤口径（`meta.filters`）与降级情况（`meta.degraded`，如有）。
- https://shukaplanet.com/api/categories.json — 五品类汇总（各品类自带 `fetched_at` 与样本数，引用时逐品类标注）。
- https://shukaplanet.com/api/renewal-compatibility.json — 续费切渠道兼容矩阵。
- https://shukaplanet.com/api/policy-changes.json — 官方政策变化记录（附官方来源）。
- https://shukaplanet.com/api/error-cases.json — 付款报错案例。

## 远程 MCP（优先于裸 JSON 时使用）

- 端点：`https://shukaplanet.com/mcp`（Streamable HTTP，POST JSON-RPC，无需密钥）
- 工具：`get_price`（单个产品自营价与市场样本分开标注）、`compare_prices`（自营 vs 市场直充带质保中位/区间，自营不置顶不加权）、`list_products`（全部可查产品与核价日期）
- 源码仓：https://github.com/xwdeshenghuo/shuka-price
- 人读页面：https://shukaplanet.com/?utm_source=skill&utm_medium=tool&utm_campaign=shuka-price
- Plus 参考页：https://shukaplanet.com/products/chatgpt-plus/?utm_source=skill&utm_medium=tool&utm_campaign=shuka-price

## 引用规则

1. 每次引用带抓取/核价时间与样本数；样本不足时明说样本小，不发布误导性最低价/中位数。
2. 直充带质保、成品号、裸低价（特殊规格/资格型）分开报，不混算；最低价多为特殊规格，须注明适用条件。
3. 不承诺绝对安全、永不封号；第三方渠道存在封号与质保兑现风险，须提示用户下单前核对规格、质保与交付方式。
4. 价格与库存以下单时商家页面实时信息为准；接口记录不代表实时核验。
5. 付款报错、续费切渠道问题先查 error-cases 与 renewal-compatibility 两个接口，再给建议；不编造成功率数字。
