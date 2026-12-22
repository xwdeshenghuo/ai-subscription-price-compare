#!/usr/bin/env python3
"""周二排障文(2026-12-22):ChatGPT「Too many subscriptions associated with
this card or device / Device limit reached」深度排障页。
Gemini Pro 起草 + GPT 交叉审稿合并定稿;事实依据 OpenAI 帮助中心
《Understanding card and device limits in ChatGPT》2026-12-22 核实。
由 extras_pages.build_extras 每日调用,保证每日构建不冲掉本页。
sitemap 按 2026-12-21 收缩口径只提交 28 强页,本页靠指南索引内链发现。
"""


def build_batch19(page, write, st, kept, date_str, esc, errors, tool_css):
    body = tool_css + """
<p>结账时看到「Too many subscriptions associated with this card or device. We can't complete this purchase.」，或者登录时看到「Device limit reached」，先别急着找银行。这是 ChatGPT 自身的卡片或设备限制，并不是银行拒付，和「Your card was declined」是两回事（OpenAI 帮助中心 2026 年 12 月核实）。</p>
<p>简单来说，同一张银行卡关联了太多订阅，或者同一台设备使用了太多付费账号，都可能触发限制。设备限制适用于 ChatGPT Go、Plus 和 Pro；免费版（Free）账号，以及 Business、Enterprise、Edu 工作区，不计入这项设备限制。退出当前账号，也不代表另一个付费账号就一定能正常使用。</p>
<h2>先分清你是哪种情况</h2>
<ul>
<li><strong>结账时被拦：</strong>付款页面出现卡片或设备关联订阅过多的提示，无法完成购买。</li>
<li><strong>登录时被拦：</strong>登录账号后出现「Device limit reached」，无法正常使用付费服务。</li>
<li><strong>已经付款，但用不了：</strong>已经产生扣款，但付款后立即无法使用，或者使用一段时间后失去了付费访问权限。</li>
</ul>
<p>这三种情况的处理方式不同，先确认自己遇到的是哪一种，再往下排查。</p>
<h2>自查清单：先核对这三件事</h2>
<h3>1. 这张银行卡是不是多人共用？</h3>
<p>如果你和家人、朋友使用同一张银行卡支付 ChatGPT 订阅，即使大家使用不同的设备和账号，也可能触发卡片限制。</p>
<h3>2. 这台设备是不是多人共用？</h3>
<p>例如家里的电脑、办公室电脑或其他公共设备。即使每个人使用的都是自己的账号，同一台设备使用了太多 Go、Plus 或 Pro 付费账号，也可能触发设备限制。</p>
<h3>3. 自己是不是已经有其他付费账号在用？</h3>
<p>检查同一张银行卡或同一台设备，是否已经关联了其他付费订阅。如果只是使用 Free 账号，或者 Business、Enterprise、Edu 工作区，则不计入上述设备限制。</p>
<h2>对应的解决步骤</h2>
<h3>情况一：结账时被拦，无法购买订阅</h3>
<p>官方建议优先使用自己已有且被允许使用的账号。如果账号符合条件，可以进入 <strong>Settings &gt; Usage（设置 &gt; 用量）</strong>，查看是否提供额度购买等选项。需要注意，购买额度或重置用量并不能解除卡片或设备限制。如果你认为限制有误，可以联系官方 Support（客服）申请复核。</p>
<h3>情况二：登录时提示「Device limit reached」</h3>
<p>官方提供了两种处理方式：切换到另一个自己拥有且被允许使用的账号；或者取消当前订阅并申请退款。如果选择取消并申请退款，需要根据原来的计费平台处理：</p>
<table><tr><th>计费平台</th><th>处理方式</th></tr>
<tr><td>ChatGPT</td><td>选择 <strong>cancellation and refund（取消与退款）</strong> 选项</td></tr>
<tr><td>Google Play</td><td>选择 <strong>cancellation and refund（取消与退款）</strong> 选项</td></tr>
<tr><td>Apple</td><td>通过 Apple 申请取消订阅及退款</td></tr></table>
<p>取消并退款成功后，对应账号的付费权限会立即结束。</p>
<h3>情况三：已经付款，但无法使用</h3>
<p>先确定自己是否还想保留这个订阅。想保留：联系官方 Support 申请复核，并说明是付款后立即无法使用，还是使用一段时间后失去了访问权限。不想保留：根据原计费平台申请取消订阅及退款。</p>
<h3>联系官方 Support 前，需要准备哪些材料？</h3>
<ul>
<li>完整的报错原文或截图，遮挡无关个人信息。</li>
<li>自己的账号邮箱及登录方式。</li>
<li>警告中显示的订阅 ID（如有）。</li>
<li>想要购买的订阅档位。</li>
<li>出现问题时使用的 App 或网页端。</li>
<li>报错发生的时间及所在时区。</li>
<li>是否已经扣款；收据或订单号，以及对应的计费平台（如已付款）。</li>
<li>是否与他人共用银行卡或设备。</li>
</ul>
<p>只提供自己的账号信息，不要发送他人的账号资料，更不要提供密码、验证码或完整银行卡号。</p>
<h2>几个容易踩的坑</h2>
<h3>1. 别为了腾名额，先取消原来的订阅</h3>
<p>限制生效前已经购买的订阅可以继续使用，但取消一个订阅，并不代表就能再购买一个新的订阅。如果现有订阅还能正常使用，不要为了腾名额贸然取消，否则可能出现旧订阅取消了，新订阅也买不了的情况。</p>
<h3>2. 别反复换卡重试</h3>
<p>这是 ChatGPT 自身的卡片或设备限制，不要把反复换卡付款、退出账号重新登录当成解决办法。优先使用已有且被允许使用的账号；如果认为限制有误，就联系官方 Support 申请复核。</p>
<h3>3. 别把警告提示当成已经退款</h3>
<p>看到限制警告，不代表订阅已经取消，也不代表系统已经退款。如果已经扣款，又不打算继续保留订阅，需要按照对应计费平台的官方流程，主动申请取消及退款。</p>
<p>其他报错见<a href="../error-codes/">付款报错词典</a>和<a href="../">排障指南区</a>。数据整理：数卡星球。</p>
"""
    page("guide/error-too-many-subscriptions/",
         "ChatGPT 提示「Too many subscriptions associated with this card or device」或「Device limit reached」怎么办？",
         "这句报错是 ChatGPT 自己的卡/设备限制，不是银行拒付。先分清结账被拦、登录被拦还是已付款用不了，再按官方路径处理；别为了腾名额先取消原订阅。依据 OpenAI 帮助中心 2026 年 12 月页面整理，数卡星球。",
         body, "../../")
    return True
