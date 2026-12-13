# 全站自检报告

- sitemap URL: 133 条
- Markdown 双份: 16 份(products/platforms/submit)+llms.txt/llms-full.txt
- 站内死链/锚点缺失: 0
- 缺购买入口(16688链接): 0 页
- 缺 TG 入口(@wzrjjl): 0 页
- 缺统计代码位: 0 页
- Markdown 双份问题: 0
- 线上非200: 0
- 外链疑似死链(404/410/连不上): 1 / 唯一外链 83 条

## 外链疑似死链
- https://catfk.com/item/9eigkr 000

## 本次修复记录
- 自检前：118/133页缺16688购买入口、1页(tools/cost-calculator)缺TG入口、全站无点击统计代码位。
- 模板层修复：_v5_footer页脚加站长自营店16688入口(覆盖全部shell页+首页)；cost-calculator老静态页构建时补转化入口；全站挂analytics点击事件代码位(order_click/tg_click)。
- 复扫：本地133页死链0、缺购买入口0、缺TG 0、缺统计代码位0、Markdown双份16份问题0；线上133条全200。
- 外链83条唯一链接验活：1条catfk.com/item/9eigkr首次超时(000)，复测200，为瞬时超时非死链；该链接为第三方报价行，每日抓价自动刷新。
- 统计状态：analytics.json双token均空，未加载外部脚本；等站长填Cloudflare beacon token或Umami Website ID后构建即生效。点击事件经Umami上报，Cloudflare只看访问/来源。
