# 自部署查价页（可 fork 最小版）

单文件 `index.html`，零依赖、零构建：接数卡星球公开价格接口
`https://shukaplanet.com/api/prices.json`（CORS 开放），按交付类型 +
成品号规格分档（整月/残期/半价/多月/未知）显示行情，含过滤截断与
自营披露口径。数据每日随上游抓价更新，你的页面不用维护价格表。

## 一键部署（任选其一）

1. **GitHub Pages**：fork 本仓 → Settings → Pages → 选分支根目录，
   访问 `https://<你的用户名>.github.io/ai-subscription-price-compare/self-deploy/`
   （只想要这一页：新建仓，只把 `self-deploy/index.html` 拷为根目录 `index.html` 再开 Pages）。
2. **Cloudflare Pages**：新建项目 → 上传 `self-deploy` 文件夹 → 部署，免费档够用。
3. **本地看**：`python3 -m http.server -d self-deploy 8000` 后开 http://127.0.0.1:8000
   （直接双击打开文件时浏览器可能拦截跨域请求，用本地服务器更稳）。

## 自定义

改 `index.html` 顶部 `CONFIG`：`ref` 换成你的来源标识（统计带来的查价访问）；
`api` 默认官方公开接口，一般不用改。

## 使用边界（请保留）

- 保留页内口径披露与数据来源署名（数卡星球 shukaplanet.com）；汇总数据 CC BY 4.0。
- 不要摘掉口径只截价格数字：最低价受 ¥60 过滤阈值截断、直充中位是小样本锚定、成品号须分规格看。
- 自营条目标注是利益披露的一部分，不要删除或改成置顶推荐。
- 本模板只做查价展示，不含下单/收款功能；与 OpenAI 等厂商无隶属关系，不承诺永不封号。

## 验证

核心统计函数在 `index.html` 的 `<script id="core">` 中，可被 Node 直接
require 做单元验证（median/分档/汇总），页面渲染与统计共用同一份代码。
