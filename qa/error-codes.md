# AI 订阅付款报错/错误码速查（ChatGPT / Claude / Google）

> 整理：数卡星球 · 更新：2026-12-31T04:25:41+08:00 · 每条附官方来源；官方口径变化时以官方页为准。本页不提供绕风控、翻墙、接码教程。
> English: [error-codes.en.md](error-codes.en.md) · 站内详解：[付款失败怎么办](https://shukaplanet.com/guide/chatgpt-payment-failed/) · [报错代码总表](https://shukaplanet.com/guide/error-codes/)

先记住三条：①别连着重试，试卡次数多了可能触发限制；②报错原文先截图（遮住卡号等个人信息）；③银行有没有这笔记录，是区分「银行拒」还是「平台拒」的第一证据。

| 报错原文 | 常见原因（官方口径） | 怎么办 | 何时该换渠道 |
|---|---|---|---|
| `Your card was declined` / `Your card has been declined` | 发卡行拦截线上/境外交易、余额不足、卡信息或账单地址错误。OpenAI 与 Anthropic 都说明：他们通常拿不到银行的具体拒付原因 | 核对卡号/有效期/CVC/账单地址；确认余额；联系发卡行放行线上与境外交易；或换一张卡 | 发卡行明确不放行、或手里没有支持境外线上支付的卡时，再考虑本人账号直充 |
| `Authentication required` / `3D Secure attempt failed` / 无法完成验证 | 银行 3DS/SCA 验证没完成：弹窗被拦、OTP/App 确认超时、发卡行未开通 3DS | 允许弹窗与跳转、关广告拦截后重试一次并完成银行验证；仍失败联系发卡行开通 3DS | 发卡行不支持 3DS 且无其他卡时 |
| `Billing address mismatch` / zip code failed validation | 账单地址与发卡行记录不一致（Claude 官方：拼写、重音符号等小差异也可能触发） | 按银行预留地址逐字填写，真实地址优先，不要编造地址 | 地址无误仍反复失败且银行确认无拦截记录时 |
| `Insufficient funds` | 余额不足，或税费让实扣高于标价 | 补足余额（留税费余量）再试 | — |
| `Region / country not supported`、卡发行地不支持 | OpenAI 要求用户与发卡行都在支持地区；Claude 要求账单地址与卡发行国一致且在支持名单内 | 先查官方支持地区名单，核对账号地区、账单地址、卡发行国三者 | 三者无法合规对齐时，不要用他人卡或伪造地址绕过 |
| `Too many subscriptions associated with this card or device` / `Device limit reached` | ChatGPT 自己的卡/设备限制，不是银行拒付：同一张卡或设备关联太多付费订阅 | 用已有合规账号的选项；认为误判走官方申诉（附报错截图、账号邮箱、购买平台与是否已扣款）。不要为腾名额先取消原订阅，取消后可能买不回来 | 申诉无果且急用时，考虑本人账号直充；不要换着账号连刷 |
| 续费失败 / `Automatic renewal failed` | 卡过期、余额不足、银行拦截自动扣款；或订阅在 Apple/Google Play 扣款却去网页改卡 | 先确认订阅在哪个平台开通（网页/App Store/Google Play），就在哪个平台更新付款方式；加新卡不等于失败续费已付清，要看账单状态 | 原平台付款方式无法恢复时，等到期降回免费版再换渠道开通，避免双重订阅 |
| 扣款了还是 Free / `Charged but subscription not activated` | 登录的不是订阅账号（Apple 隐藏邮箱常见）、App 未同步购买记录 | 核对订阅账号邮箱与登录方式；App 内恢复购买；仍不行联系官方并附收据或卡号后四位。不要重复付款 | 官方确认无法定位订阅时 |
| `Subscription already active` / 您无法购买所选的订阅内容 | 账号已有有效订阅，Plus 不能提前叠加 | 等到期降回免费版后再续；或先取消自动续订等周期结束 | —（提前买只会造成未到账争议） |
| Claude 网页付款被拒（无具体报错） | Claude 网页只收信用卡/借记卡，不收 PayPal/Venmo 等第三方支付；账单地与卡发行国不一致也会被拒 | 换信用卡/借记卡，核对账单地址与发行国；在 iOS/Android 订阅的，付款方式由 App Store/Google Play 决定 | 没有合规卡时考虑直充渠道，先核质保与凭证要求 |
| Google Play 付款被拒 / 订阅付款失败 | 付款方式被拒或余额不足可能导致订阅被取消；部分付款方式不能用于订阅 | 在 Google Play 订阅页更新主付款方式并加备用方式；去 payments.google.com 查账户提醒、完成身份/付款方式验证；银行拒付就联系银行或换方式 | 付款方式验证过不了、且订阅已被取消时，重新订阅或换渠道 |

## 官方来源（2026-12-30 实查）

- OpenAI：[Why was my credit card declined?](https://help.openai.com/en/articles/7232916-why-was-my-credit-card-declined) · [Troubleshooting Plus/Pro renewal payments](https://help.openai.com/en/articles/7242622-troubleshooting-chatgpt-plus-or-pro-renewal-payments) · [Understanding card and device limits](https://help.openai.com/en/articles/20001559-understanding-card-and-device-limits-in-chatgpt)
- Anthropic：[Why was my card declined?](https://support.claude.com/en/articles/9402418-why-was-my-card-declined) · [Paid plan billing FAQs](https://support.claude.com/en/articles/8325618-paid-plan-billing-faqs)
- Google：[Fix problems with subscriptions](https://support.google.com/googleplay/answer/9818348) · [Manage recurring payments and subscriptions](https://support.google.com/googlepay/answer/7644008)

---
利益披露：本仓由数卡星球维护，数卡星球在比价池中有自营条目（数卡星球(16688店) ¥128、本人账号直充、质保30天（商家标注））。官方渠道能付通时优先官方；实在付不了再比较直充渠道的交付类型与质保口径，不要把账号密码、验证码或 Session 交给任何商家。
