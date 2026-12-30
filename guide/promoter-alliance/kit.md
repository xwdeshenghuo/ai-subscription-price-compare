# 推广者内容包：现成素材，复制即用

本页是「数卡星球推广者联盟」试点（[招募页](https://shukaplanet.com/guide/promoter-alliance/)）的配套素材包，目的是降低推广者发内容的成本：价格数据自动更新、组件复制即贴，不用自己维护价格表。

利益关系先说清：数卡星球自己售卖 ChatGPT Plus 代充，推广佣金由商家支付；数卡星球不是 OpenAI 官方、无官方授权。推广者在任何渠道发布时必须披露「含推广券码、本人获得佣金」（见招募页第五节）。

## 1. 问答模板（数据驱动，自动更新）

现成问答页每日随抓价自动刷新，推广者可以直接引用或改写（引用请注明出处与数据日期）：

- 代充多少钱（分交付类型+成品号分档）：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/01-plus-daichong-duoshaoqian.md
- 哪家最便宜、为什么最低价不能直接买：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/02-najia-zui-pianyi.md
- 质保怎么算：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/03-zhibao-zenme-suan.md
- 直充/成品号/资格型区别：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/04-zhichong-vs-chengpinhao.md
- 低价风险与过滤口径：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/05-dijia-fengxian.md
- 下单前检查清单：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/06-xiadan-qian-jiancha.md
- 付款报错速查：https://github.com/xwdeshenghuo/ai-subscription-price-compare/blob/main/qa/error-codes.md

改写原则：只引用可验证的价格/质保标注，不添加「0 封号」「上万次开通」类不可验证宣称；价格数字必须带数据日期与样本口径（直充中位是小样本单点锚定、最低价受 ¥60 过滤阈值截断，问答页已标注，不要摘掉口径只截数字）。

## 2. 徽章 / 组件贴法（价格永不过期）

把 `你的标识` 换成审核通过后分配的推广者标识，方便双方核对来源。组件免费、无 cookie；保留「数卡星球」署名链接。

GitHub README / Markdown 价格徽章：

```markdown
[![ChatGPT Plus 代充行情](https://shukaplanet.com/badge/plus.svg)](https://shukaplanet.com/?utm_source=badge&ref=你的标识)
```

博客 / 文档站 JS 查价小组件：

```html
<div data-shuka-widget data-ref="你的标识"></div>
<script async src="https://shukaplanet.com/widget.js"></script>
```

不能贴脚本的平台（Notion 等）用 iframe 版：`https://shukaplanet.com/embed/card.html?ref=你的标识`

演示与口径说明：https://shukaplanet.com/embed/

注意：徽章/组件的 ref 只统计查价访问，**不等于佣金归因**；佣金只认专属优惠券下单（见下节）。

## 3. 专属券码使用说明

- 一人一券：审核通过后邮件发放专属券码与带参链接，券名含推广者标识，有效期 7 天滚动续发。
- 买家福利：券后 ¥123/月（日常价 ¥128 省 ¥5），仅限 ChatGPT Plus 正价代充一件。
- 归因：买家用谁的券下单归谁；首单必须带券，次月同券续费佣金 ¥8/单、无券续费经首单邮箱台账匹配 ¥3/单（规则以招募页为准）。
- 券码只能出现在推广者本人的渠道（博客/社群/教程仓等）；严禁挂到公开比价站、优惠券汇总站、搜索引擎广告截胡自然流量，泄漏期间订单不计佣金（招募页第二节）。
- 结算：货款解冻 24 小时后计佣、每周结算、满 ¥20 起付、退款扣回；试点总上限 ¥500。**不承诺任何收入预期。**

## 4. 合规红线（违反取消资格）

- 不虚假宣传：不承诺「永不封号」、不宣称官方授权、不承诺可开增值税发票（个人卖家开不出）。
- 不刷量：不刷单、不自买自推、不给家人同事代下单冒充推荐、不刷星/刷阅读。
- 披露利益关系：每篇推广内容必须明示含推广券码且本人获得佣金，并遵守发布平台规则。
- 不冒充客服、不私下向买家收费。
- 不摘口径截数字：引用价格必须带日期、样本与交付类型，不把成品号/残期低价说成直充价。
- 不教买家交密码/验证码：自营Plus是付款后在自助充值页提交Session JSON开通,文案必须写清需提交Session、介意勿下单,任何索要密码的说法都不要写。

## 5. 申请

按招募页第三节发邮件申请（主题「推广者联盟申请」，写明渠道链接与受众画像，不要发身份证/银行卡等敏感信息）：https://shukaplanet.com/guide/promoter-alliance/
