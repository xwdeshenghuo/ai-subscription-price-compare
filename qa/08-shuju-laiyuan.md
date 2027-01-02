# 这份价格数据从哪来？多久更新？能复用吗？

> 数据更新：2027-01-02T20:31:04+08:00（Asia/Shanghai）· 样本 67 条在售报价（站内展示口径，原始采集 69 条）· 来源：[shukaplanet.com/api/prices.json](https://shukaplanet.com/api/prices.json) · 价格与质保为商家标注，以下单页为准。

数据源（采集口径）：

- CardNav https://cardnav.xyz/market/category/gpt-plus (默认排序前1页，CardNav 第2页抓取失败(403)，停止分页，样本小于全量)
- PriceAI 官方公开 feed chatgpt-plus-recharge Top报价 5 条
- 独立站商家直爬快照 2027-01-02 20:30 Plus报价 11 条
- 数卡星球自营清单 own_products.json + 店铺报价清单 data/chain_store_listings.json

- 机器可读：[prices.json](https://shukaplanet.com/api/prices.json)；MCP 查价端点：https://shukaplanet.com/mcp
- 本仓 `data/qa-summary.json` 为每次生成的汇总快照，`scripts/generate_qa.py` 可重复运行刷新全部问答页。
- 复用授权：汇总数据 CC BY 4.0，注明出处与更新时间即可；商家原始报价权利归各商家。
- 局限：价格/库存/质保为商家标注与采集记录，不是实时核验；样本不等于全市场。
---
利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（数卡星球(16688店) ¥128、本人账号直充、质保30天（商家标注）），自营行置顶并标注、其余第三方报价按价格排序。数据汇总以 CC BY 4.0 授权，引用请注明出处与更新时间。
