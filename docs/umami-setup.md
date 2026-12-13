# Umami 统计接入（#99，2026-12-13 已备）

- 代码侧已就绪：build_static.py 顶部 UMAMI_WEBSITE_ID 留空则不注入；填入后每日构建自动注入。
- 待站长一次操作：Umami Cloud 免费版注册 -> Add website（shukaplanet.com）-> 复制 Website ID 发回。
- 填入后验证：打开首页看 Umami 实时访客 +1；只看来源/页面，不收集个人信息。
- 在拿到 ID 前不冒充已接入、无访客数据不编造。
