# ChatGPT 付款报错词典

整理：数卡星球 https://shukaplanet.com/guide/error-codes/

- `Your card was declined`：发卡行拒绝。查卡是否开通境外线上支付、余额与限额，不要短时间反复重试。
- `Insufficient funds`：余额不足或预授权占用。补足余额后再试，注意税费会让实际扣款高于标价。
- `Authentication required / 3DS`：银行验证没完成。在银行 App 里确认这笔交易，或换一张支持 3DS 的卡。
- `Billing address mismatch`：账单地址与发卡行记录不一致。按卡面/银行预留地址填写，真实地址优先。
- `Region / country not supported`：账号或支付地区不支持。核对账号地区与支付方式地区是否一致。
- `Subscription already active`：账号已有有效订阅，不能叠加覆盖。等到期后再续，或先取消自动续订。
- `Too many attempts`：重试太频繁触发风控。停一段时间再试，期间不要换着卡连刷。
- `Payment method not supported`：支付方式不被接受。换支持境外线上支付的卡，或走直充渠道。
- `Payment was not approved（付款未获批准）`：只说明付款没完成，看不出是谁拒的。先查银行有没有记录，再查地区、卡片信息、3DS 验证和试用资格，详解见本站「付款未获批准」排障页。
- `Too many subscriptions associated with this card or device / Device limit reached`：ChatGPT 自己的卡/设备限制，不是银行拒付。同一张卡关联太多订阅或同一设备用太多付费账号会触发；别为了腾名额先取消原订阅，取消后可能买不回来，详解见本站同名排障页。
- `您无法购买所选的订阅内容`：Plus无法提前叠加，已有有效订阅充不进去，等掉回免费版再买。
- `订阅被撤销 / 变回免费版（掉订阅）`：先核对登录账号和到期日，留好截图联系原店铺按质保核查（不保封号）。
- `开通后没到账 / 套餐页仍显示免费版`：先查账号、套餐页及开通状态，切勿重复付款。
- `自动续费失败 / 付款方式被移除`：常见于付款方式失效，请更新支付方式或等到期后重新订阅。
- `账号已停用或受限（account deactivated / restricted）`：先走官方申诉渠道，代充质保通常不保封号。
- `无法完成购买，请稍后再试`：多为风控或地区支付问题，请停一段时间再试，切勿连刷换卡。

## 官方来源与双语速查

- 双语速查表（报错原文→原因→怎么办→何时换渠道）：[qa/error-codes.md](../qa/error-codes.md) · [English](../qa/error-codes.en.md)
- OpenAI：https://help.openai.com/en/articles/7232916-why-was-my-credit-card-declined
- Anthropic：https://support.claude.com/en/articles/9402418-why-was-my-card-declined
- Google Play：https://support.google.com/googleplay/answer/9818348
