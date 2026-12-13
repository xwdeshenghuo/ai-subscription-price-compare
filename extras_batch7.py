#!/usr/bin/env python3
"""推广矩阵第七批(2026-12-13 新渠道合并):英文报错长尾页/报错分享页/订阅台账页。
数字来自当日真实报价;创作类不自写。由 extras_pages.build_extras 调用。"""
SITE="https://shukaplanet.com/"

def build_batch7(page, write, st, kept, date_str, esc, errors, tool_css):
    med=st["warr_med"]
    # 英文报错长尾 x2 (Gemini新#100/GPT官方社区长尾)
    for slug,title,body in [
      ("en/card-declined/","Your card was declined on ChatGPT Plus? Checklist",
       "<p>Common causes: issuer blocks foreign/online transactions, 3DS verification not completed, billing address mismatch, or risk control after repeated attempts. Check in order: enable international online payments with your issuer, use your real billing address, wait before retrying, and confirm the subscription region matches your account.</p>"),
      ("en/unable-to-process-payment/","Unable to process payment: AI subscription fixes",
       "<p>This generic error usually means issuer decline, unsupported card type, region mismatch, or too many attempts. Stop retrying repeatedly (it can trigger risk control), verify card type and billing details with your issuer, and check official supported payment methods for your country.</p>")]:
        page(slug,title,"Troubleshooting checklist by Shuka Planet (数卡星球). Daily price data: direct top-up with warranty median ¥%s on %s."%(med,date_str),
             tool_css+body+"<p>Price tracker and Chinese guides: <a href='../../'>shukaplanet.com</a>. We disclose: the site operator also sells direct top-up (Plus ¥122, 30-day warranty). Always prefer official payment when available.</p>","../../")
    # 报错分享页 URL hash (Gemini新#97)
    page("tools/error-share/","报错排查分享页：把排查结果甩给朋友",
         "点选报错类型生成带 #issue= 的分享链接，朋友打开直达对应排查。数卡星球整理。",
         tool_css+"""
<p>选你的报错，页面会生成可分享链接（网址带 #issue= 参数），发到微信群/TG群，朋友打开就是对应排查。</p>
<label>报错类型</label><select id="s"><option value="declined">卡被拒 card declined</option><option value="region">地区不支持</option><option value="renew">续费失败</option><option value="attempts">尝试次数过多</option></select>
<div class="out" id="out"></div><button id="cp">复制分享链接</button>
<p>今日直充带质保中位价 ¥__MED__（__DATE__）。整理：数卡星球。</p>
<script>
var T={declined:'先查发卡行境外/线上交易开关与3DS，账单地址用真实地址，别连刷。',region:'确认账号地区与官方支持地区、支付方式是否匹配。',renew:'查卡余额、自动续费开关、卡是否过期，再看官方账单页。',attempts:'停手等几小时到一天再试，连刷会加重风控。'};
function show(){var k=(location.hash.match(/issue=([a-z]+)/)||[])[1]||s.value;s.value=T[k]?k:'declined';out.textContent=T[s.value];history.replaceState(null,'','#issue='+s.value);}
s.onchange=show;show();
cp.onclick=function(){navigator.clipboard&&navigator.clipboard.writeText(location.href);cp.textContent='已复制';};
</script>""".replace("__MED__",str(med)).replace("__DATE__",date_str),"../../")
    # 订阅台账模板页 (Gemini新#30/#31 WPS/腾讯文档模板承接)
    page("tools/subscription-ledger/","AI订阅台账模板：到期日与月费一表管清",
         "免费下载 CSV 台账模板（WPS/Excel/腾讯文档可打开），记录订阅、到期日、月费。数卡星球整理。",
         tool_css+"""
<p>个人和小团队最容易漏的是到期日。下载模板填上你的订阅，到期前对照当日中位价再续。</p>
<button id="dl">下载台账模板 CSV</button>
<div class="out">今日直充带质保中位价 ¥__MED__（__DATE__），站长自营 Plus ¥122、质保30天。整理：数卡星球。</div>
<script>
dl.onclick=function(){var csv='订阅名称,账号邮箱,开通日,到期日,月费(元),渠道,质保到期,备注\nChatGPT Plus,,, ,122,直充带质保,,示例行可删\n';
var a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv'}));a.download='ai-subscription-ledger.csv';a.click();};
</script>""".replace("__MED__",str(med)).replace("__DATE__",date_str),"../../")
