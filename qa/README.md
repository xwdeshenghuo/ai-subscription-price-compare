# ChatGPT Plus 代充价格问答（每日数据驱动）

> 数据更新：2026-12-30T00:49:00+08:00（Asia/Shanghai）· 样本 89 条在售报价（站内展示口径，原始采集 91 条）· 来源：[shukaplanet.com/api/prices.json](https://shukaplanet.com/api/prices.json) · 价格与质保为商家标注，以下单页为准。

> English: [README.en.md](README.en.md) · 繁體中文: [README.zh-Hant.md](README.zh-Hant.md) · 付款报错速查: [error-codes.md](error-codes.md)

一句话回答（2026-12-30T00:49:00+08:00）：样本 89 条，中位价 ¥106.78；本人账号直充 13 条、中位 ¥124.9；成品号 45 条、中位 ¥77.8；质保≥25天 47 条、中位 ¥85.8。最低价 ¥60.9 不是本人直充，不能直接横向比。

数据新鲜度：采集于 2026-12-30T00:49:00+08:00，样本 89 条（原始采集 91 条，严选过滤后展示口径）；其中 57 条带库存标注、13 条库存≤10 件（商家标注，非实时核验）；条目最近刷新 2026-12-30T00:48:00+08:00。本轮采集降级：CardNav 第2页抓取失败(403)，停止分页，样本小于全量。直充带质保中位价较 2026-12-29（¥113.2）涨至 ¥123.95（样本小，见价格历史页口径）。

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

## 刷新

```bash
python3 scripts/generate_qa.py
```

脚本拉取 [shukaplanet.com/api/prices.json](https://shukaplanet.com/api/prices.json) 重新生成本页、三语版、问答子页与 `data/qa-summary.json`。
---
利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（数卡星球(16688店) ¥128、本人账号直充、质保30天（商家标注）），排序按价格、不置顶自营。数据汇总以 CC BY 4.0 授权，引用请注明出处与更新时间。
