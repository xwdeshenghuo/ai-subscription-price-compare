# shukaplanet.com 迁移 Runbook（数卡星球比价站 → Cloudflare Pages）

> 只写步骤，不执行需要账号的操作。Cloudflare 账号须用户本人创建；DNS 改动须等域名实名通过后再做。
> 现状（2026-12-11）：域名 shukaplanet.com 已买（阿里云万网 ¥85，订单 D20269L164K76695），
> 实名模板（ID 25544453）已提交、正在审核中；域名处 ClientHold 暂停解析状态。
> **前置条件：实名审核通过、ClientHold 解除后，才能开始第 4 步的 DNS 切换。**

## 0. 现状与结论

- 仓库：`xwdeshenghuo/ai-subscription-price-compare`，分支 `main`，无构建流程（无 `.github`）。
- 线上站：`https://xwdeshenghuo.github.io/ai-subscription-price-compare/`（GitHub Pages）。
- 每日 11:02 任务在本地跑 `fetch_prices.py`（抓 CardNav + 合并 `bijia-tracker.md`）→
  `build_static.py` 生成 `index.html`/`sitemap.xml`/博客页 → `git push` 到 `main`。
- 本次迁移不改变每日流程：Cloudflare Pages 接 GitHub 后，每次 push 自动部署。

## 1. 创建 Cloudflare Pages 项目（用户本人操作）

1. 注册/登录 Cloudflare 账号（cloudflare.com），进 Workers & Pages → Create → Pages → Connect to Git。
2. 选仓库 `xwdeshenghuo/ai-subscription-price-compare`，分支 `main`。
3. 构建设置（准确值）：
   - Framework preset：`None`
   - Build command：（留空。本站 `index.html` 由每日任务在本地构建后提交进仓库，Cloudflare 不参与构建）
   - Build output directory：`/`（仓库根目录）
   - Production branch：`main`
   - 自动部署：保持开启（每次 push 到 `main` 自动部署，这样每日 11:02 的抓价推送会自动上线）。
4. 部署后得到预览地址 `https://<项目名>.pages.dev`，打开确认与线上 GitHub Pages 版一致
   （报价行、矩阵顺序、模式标注、博客页均正常）。

## 2. 改代码里的域名（迁移执行时做，不要提前改）

以下 4 处由旧域名改成 `https://shukaplanet.com`（结尾不带路径）：

| 文件 | 改什么 |
|---|---|
| `build_static.py` 第 56 行 | `SITE_URL = "https://shukaplanet.com/"`（canonical、OG、sitemap、博客页 URL 都由此生成） |
| `template_v2.html` 第 8、13 行 | `<link rel="canonical">` 与 `<meta property="og:url">` 的 href（构建不改写这两处，须手动改） |
| `robots.txt` 第 3 行 | `Sitemap: https://shukaplanet.com/sitemap.xml`（构建不生成 robots.txt，须手动改） |
| `README.md` 与 `posts/*.md` 正文里的旧站链接 | 仅为站内引用与文档，顺手改（博客页由构建从 `.md` 重新生成） |

改完本地跑 `python3 build_static.py`，确认：
- `index.html` 里 canonical 与 og:url 已是 `https://shukaplanet.com/`；
- `sitemap.xml` 里全部 URL 已是新域名；
- `git push` 后在 `<项目名>.pages.dev` 预览上复核一遍（此时 DNS 还没切，预览看的是新代码、旧域名 canonical，不影响）。

## 3. 绑自定义域名与 DNS

推荐走 **DNS 托管迁到 Cloudflare**（最省事，SSL 与记录全自动）：

1. Cloudflare 控制台 → 域名 → 添加站点 `shukaplanet.com`，记下分配的 2 个 NS 地址。
2. 阿里云万网域名控制台 → `shukaplanet.com` → DNS 修改 → 把 DNS 服务器改成 Cloudflare 给的 2 个 NS。
3. 回到 Pages 项目 → Custom domains → Set up a custom domain → 输入 `shukaplanet.com`，
   再加一个 `www.shukaplanet.com`。DNS 由 Cloudflare 自动建记录，Universal SSL 自动签发。
4. 等待 DNS 生效（通常几分钟到几小时）。

备选（DNS 继续留在阿里云，不推荐用于根域名）：
- 在阿里云 DNS 加 CNAME：`www` → `<项目名>.pages.dev`，`www.shukaplanet.com` 可用。
- 根域名 `shukaplanet.com`（不带 www）在外部 DNS 下无法用 CNAME 指向 Pages（Pages 不公布固定 A 记录 IP），
  根域名想用必须走上面那条 NS 迁移。只做 www、不做根域名也可以，但全站链接与收录都以根域名为准，
  仍建议走 NS 迁移。

## 4. 切换验证（curl 为准，`browser.open` 可能返回旧缓存）

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://shukaplanet.com/
curl -s https://shukaplanet.com/ | grep -o '<link rel="canonical" href="[^"]*"' | head -1
curl -s https://shukaplanet.com/ | grep -c '<tr class="hover:bg-paper/70 transition-colors">'
curl -s https://shukaplanet.com/sitemap.xml | head -5
curl -s -o /dev/null -w "%{http_code}\n" https://www.shukaplanet.com/
```

通过标准：首页 200；canonical 是 `https://shukaplanet.com/`；静态报价行数与当日展示数一致；
sitemap 全部为新域名；www 200（或 301 到根域名）。
再用桌面与手机浏览器各打开一次首页与一篇博客文章，确认渲染正常。

## 5. GSC / Bing 提交清单

- Google Search Console：添加资源 → 域名资源 `shukaplanet.com` → 按提示在 Cloudflare DNS 加 TXT 验证记录 →
  验证通过后提交站点地图 `https://shukaplanet.com/sitemap.xml` → 对首页请求编入索引。
- Bing Webmaster Tools：添加站点 `https://shukaplanet.com/` → 验证（DNS TXT，或从 GSC 导入）→
  提交站点地图 `https://shukaplanet.com/sitemap.xml`。
- 旧站收录处理：新站收录稳定后，可在 GSC 里对旧 `github.io` 地址做地址变更（Change of address）；
  收录为 0 的现状下此步可暂缓，先保证新站被收录。

## 6. 收尾

- GitHub Pages 先保留几天当回退；确认新站稳定后，可在仓库 Settings → Pages 里停用，避免新旧站重复内容。
- 对外链接改新域名：TG `@wzrjjl` 置顶/简介里的站链接、比价站页脚与博客相关入口（构建时随 `SITE_URL` 自动改）。
- 每日 11:02 抓价任务不用改：它照常构建并 push 到 GitHub，Cloudflare 自动部署。

## 7. 明确不是什么（别指望它解决的问题）

- **Cloudflare Pages 免费版是海外节点，国内访问同样不稳，解决不了国内打不开的问题**（与 GitHub Pages 同一局限）。
  国内稳定打开的唯一路是域名 + ICP 备案 + 国内静态托管，本次迁移不包含这部分。
- 备案已按用户决定暂缓（2026-12-10）。以后要备再说，卡点先记下：
  - 备案须用户本人人脸核验 + 工信部核验短信发到一个能收短信的中国手机号（他那个 173 号目前收不到短信，得先解决手机号问题）；
  - 管局审核 1–3 周；
  - 个人备案要求网站非经营性，比价站挂卖货链接可能被认定经营性、要求企业备案或打回，申报须按个人资讯站口径；
  - 备案一般要挂一台国内云资源，最便宜是轻量服务器当载体，也有纯静态托管就能备的路子，规则常变、以办理时为准。
