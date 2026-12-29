# ChatGPT Plus 代充价格问答（每日数据驱动）

> 数据更新：2026-12-30T04:56:50+08:00（Asia/Shanghai）· 样本 106 条在售报价（站内展示口径，原始采集 108 条）· 来源：[shukaplanet.com/api/prices.json](https://shukaplanet.com/api/prices.json) · 价格与质保为商家标注，以下单页为准。

> English: [README.en.md](README.en.md) · 繁體中文: [README.zh-Hant.md](README.zh-Hant.md) · 付款报错速查: [error-codes.md](error-codes.md)

一句话回答（2026-12-30T04:56:50+08:00）：样本 106 条，中位价 ¥108.5；本人账号直充 12 条、中位 ¥124.9；成品号 47 条、中位 ¥77.8；质保≥25天 48 条、中位 ¥87。最低价 ¥60.9 不是本人直充，不能直接横向比。

数据新鲜度：采集于 2026-12-30T04:56:50+08:00，样本 106 条（原始采集 108 条，严选过滤后展示口径）；其中 80 条带库存标注、16 条库存≤10 件（商家标注，非实时核验）；条目最近刷新 2026-12-30T04:55:00+08:00。本轮采集降级：CardNav 第2页抓取失败(403)，停止分页，样本小于全量。直充带质保中位价较 2026-12-29（¥113.2）涨至 ¥123.95（样本小，见价格历史页口径）。

口径提醒：最低价受过滤阈值截断：本池剔除标价<¥60 的条目（本轮剔除 10 条），所以池内最低价贴近 ¥60 是过滤地板、不是市场最低价，池外更低标价通常对应只保首登/残期/资格限制等不同规格。直充中位 ¥124.9 来自 12 条样本、其中 2 条恰好挂在这个价上，样本小且含多日未刷新的静态挂牌，中位是单点锚定而非精确市场中位，样本构成一变就会跳，引用时请带样本数。成品号分档（整月/残期/半价/多月/未知）见 [01 问答页](01-plus-daichong-duoshaoqian.md)。独立站直爬样本 26 条/25 家中位 ¥148.9（¥118–¥180），其中原文双明示直充带质保 7 条中位 ¥149，分层口径与截断说明见 [01 问答页](01-plus-daichong-duoshaoqian.md)。

## 问答

- [01-plus-daichong-duoshaoqian](01-plus-daichong-duoshaoqian.md)
- [02-najia-zui-pianyi](02-najia-zui-pianyi.md)
- [03-zhibao-zenme-suan](03-zhibao-zenme-suan.md)
- [04-zhichong-vs-chengpinhao](04-zhichong-vs-chengpinhao.md)
- [05-dijia-fengxian](05-dijia-fengxian.md)
- [06-xiadan-qian-jiancha](06-xiadan-qian-jiancha.md)
- [07-shuka-ziying](07-shuka-ziying.md)
- [08-shuju-laiyuan](08-shuju-laiyuan.md)
- [error-codes 付款报错/错误码速查](error-codes.md)

## 下一步（站内漏斗）

- 还没到期：[设到期提醒](https://shukaplanet.com/remind/)（不论在哪买的，到期前3天提醒附比价，也可下载日历不用留邮箱）
- 看走势：[ChatGPT Plus 历史价格](https://shukaplanet.com/guide/price-history/) · [停运商家名单](https://shukaplanet.com/guide/ai-subscription-shutdown-list/)
- 怀疑重复扣款：[重复扣费侦探](https://shukaplanet.com/audit/?utm_source=github-qa)（本地解析零上传）；取消订阅：[英文取消指南](https://shukaplanet.com/en/cancel-chatgpt-plus/?utm_source=github-qa)
- 有博客/仓库：[贴实时价格徽章](https://shukaplanet.com/embed/)；是商家：[免费认领商家页](https://shukaplanet.com/merchant/) · [feed免费自检](https://shukaplanet.com/merchant/feed-check/?utm_source=github-qa)
- 想推荐赚佣金：[推广者联盟](https://shukaplanet.com/guide/promoter-alliance/)

## 刷新

```bash
python3 scripts/generate_qa.py
```

脚本拉取 [shukaplanet.com/api/prices.json](https://shukaplanet.com/api/prices.json) 重新生成本页、三语版、问答子页与 `data/qa-summary.json`。
---
利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（数卡星球(16688店) ¥128、本人账号直充、质保30天（商家标注）），排序按价格、不置顶自营。数据汇总以 CC BY 4.0 授权，引用请注明出处与更新时间。
