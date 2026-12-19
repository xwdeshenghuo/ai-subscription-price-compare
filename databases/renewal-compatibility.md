# AI 会员购买与续费兼容数据库

截至 2026-12-19，本库整理了 6 组主流 AI 会员（ChatGPT / Claude / Gemini）跨渠道切换、升降级与防重复扣费兼容规则。核心结论：Web、Apple App Store 与 Google Play 均独立计费，跨平台切换前必须先在原渠道取消自动续费并等待当期到期，切勿直接叠加开通。

## 兼容矩阵（2026-12-19）

- **ChatGPT Plus / Pro | Apple App Store（iOS）订阅未到期，想切换为网页版（Web）订阅**：不可直接切换（易重复扣费） — 先在 iPhone「设置 → Apple 账户 → 订阅」取消 ChatGPT 自动续费，等待当前计费周期完全到期降回免费版后，再在 chatgpt.com 网页端重新订阅。（https://help.openai.com/en/articles/20001043-how-do-i-avoid-being-charged-twice-if-i-subscribe-to-chatgpt-on-ios-android-and-the-web）
- **ChatGPT Plus / Pro | Google Play（Android）订阅未到期，想切换为网页版或 iOS**：不可直接切换（易重复扣费） — 先在 Google Play「付款和订阅 → 订阅」取消 ChatGPT，待周期结束后再在新平台开通。仅卸载手机 App 不会停止扣费。（https://help.openai.com/en/articles/20001043-how-do-i-avoid-being-charged-twice-if-i-subscribe-to-chatgpt-on-ios-android-and-the-web）
- **ChatGPT Go / Plus / Pro | 同一网页计费渠道下，Go / Plus / Pro 升降级**：同渠道可变更（降级周期末生效） — 在 chatgpt.com「Settings → Billing / Account」变更档位。降级通常在当前账单周期结束时生效，官方不提供中途按日比例退款。（https://chatgpt.com/pricing/）
- **ChatGPT Plus | 账号仍有有效 Plus 或自动续费，准备买第三方本人号直充**：多数渠道不支持叠加覆盖 — 先关闭原渠道自动续费并等待会员彻底到期变回免费账号，再购买本人号直充；未到期强行兑换极易失败或触发售后免责。（https://shukaplanet.com/products/chatgpt-plus/）
- **Claude Pro | Apple App Store（iOS）与网页版（claude.ai）之间切换计费**：不可直接迁移（计费完全隔离） — 先在原购买平台取消订阅（iOS 在系统订阅页取消，Web 在 claude.ai Settings → Billing 取消），等周期结束降回 Free 后再在目标平台重新开通。（https://claude.com/pricing）
- **Gemini Google AI Pro（Google One） | Web（one.google.com）、Apple App Store 与 Google Play 之间切换**：不可直接切换（绑定原计费平台） — 在原购买平台取消会员并等待当前计费周期完全到期，再于目标平台重新订阅；尤其购买第三方 iOS 月卡前必须确认当前无有效订阅，否则无法叠加。（https://one.google.com/about/google-ai-plans/）

[JSON 接口](https://shukaplanet.com/api/renewal-compatibility.json) · [数卡星球](https://shukaplanet.com/databases/renewal-compatibility/)
