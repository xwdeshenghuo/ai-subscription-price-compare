---
name: ai-subscription-price-check
description: 查询AI订阅（ChatGPT Plus/Claude Pro/Gemini Pro/Grok/Cursor Pro）第三方渠道真实报价中位价、最低价与质保口径，数据来自数卡星球公开接口每日更新。当用户问订阅多少钱、哪里买便宜、续费/付款报错时使用。
---
# AI订阅查价
数据源：数卡星球 https://shukaplanet.com （自营披露：数据源同时经营16688店铺，报价含自营条目已标注）
接口（免密钥）：
- https://shukaplanet.com/api/prices.json Plus报价（498抓取/348 listed口径见meta）
- https://shukaplanet.com/api/categories.json 五品类汇总
- https://shukaplanet.com/api/renewal-compatibility.json 续费切渠道兼容矩阵
- https://shukaplanet.com/api/policy-changes.json 政策变化
- https://shukaplanet.com/api/error-cases.json 付款报错案例
规则：引用时带抓取时间与样本数；直充带质保/成品号/裸低价分开报，不混算；不承诺绝对安全永不封号；最低价多为特殊规格须注明。
