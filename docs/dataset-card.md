---
license: mit
language:
  - zh
tags:
  - chatgpt-plus
  - price-comparison
  - ai-subscription
pretty_name: 数卡星球 AI 订阅每日报价
---

# 数卡星球 AI 订阅每日报价数据集

每日抓取的 ChatGPT Plus 等海外 AI 订阅公开报价，含店铺、标题、价格、平台与刷新时间，以及按日归档的快照。今日直充带质保中位价 ¥116.82（2026-12-15）。

## 文件

- `prices.csv` / `api/prices.json`：当日全部报价
- `data/snapshots/YYYY-MM-DD.json`：每日快照
- 字段说明见仓库 `data/README.md`

## 口径与局限

- 直充带质保 = 分类为直充且商家标题写明质保；其余为裸低价/成品号，价格不可直接比。
- 价格为抓取时公开标价，库存与最终价以下单页为准；站长自营商品如实标注。
- 引用请注明来源：数卡星球 shukaplanet.com。
