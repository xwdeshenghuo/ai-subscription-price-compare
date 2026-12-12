# 数卡星球首页改版交接（给本地 Claude）

## 背景
- 站：https://shukaplanet.com ，AI 订阅严选比价 + 排障，首攻 ChatGPT Plus。
- 仓库：~/workspace/money-system/card-auto-store/price-compare-repo（GitHub xwdeshenghuo/ai-subscription-price-compare，main 分支，Cloudflare Pages 自动部署）。
- 用户验收判断（2026-12-12）：现站廉价感、低信任感。三版预览全被否：
  - preview-v2/ Gemini 版：米色底+绿按钮+圆角卡片，比现站还廉价。
  - preview-v3/ GPT 版：深蓝白金融站风，也被判垃圾。
  - preview-v4/ Muse 版：黑白黄数据表风，用户判"拉中之拉"。
- 结论：对话式 AI 一次性出整站（示例数据+口号文案）必然廉价。改版核心是去廉价感、建立信任，靠真实信息密度和设计完成度，不是换配色。

## 真实数据（必须用，不许示例数据）
- prices.json：每日 11:02 抓取，meta.fetched_at 为抓取时间，items 为报价行（shop/title/variant/price/stock/platform/url/refreshed）。
- 分类与标注逻辑在 build_static.py：normalize_category()、mode_of()（直充带质保=分类直充且标题含质保，其余裸低价）。统计口径必须与站内一致，不得自创。
- 自营：数卡星球 16688 店 Plus ¥122、质保30天，链接 https://www.16688.com.cn/goods/G25645664 ，置顶并标"站长自营"。
- TG：https://t.me/wzrjjl
- 博客：posts/*.md，/posts/ 列表页已上线。

## 页面必须包含
1. 严选报价表：真实行、类型筛选（全部/直充带质保/裸低价）、自营置顶、抓取时间标注。
2. 报错速查：绑卡被拒/地区不支持/账号风控/续费失败，点选出步骤。
3. 订阅到期倒计时：localStorage 保存。
4. 六大厂矩阵：ChatGPT Plus、Gemini、Claude、Cursor、Perplexity、SuperGrok。
5. 排障指南/博客入口、页脚（含独立第三方声明）。

## 红线
- 不编造数据、销量、评价、质保时限；第三方质保只按标题标注并声明未逐家验证。
- 不写"全网最低"类绝对化表述；披露自营关系。
- 不放 VPN 下载/教程、接码推广、住宅 IP 擦边内容。
- 链接一律真实可点，不放空按钮。
- 移动端可用；静态行须爬虫可见（SEO），不能全靠 JS 渲染报价。
- canonical/sitemap 保持 https://shukaplanet.com/ 。

## 交付方式
- 先做预览目录（如 preview-v5/）推 main，用户看过点头再替换首页。
- 替换首页须接每日抓价管线：fetch_prices.py → prices.json → build_static.build()，改模板须同步 build_static.py 的 must_replace 校验。
- 上线后 curl 实测首页 200 与关键文案，不要只看本地。
