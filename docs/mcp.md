# 数卡星球 MCP 查价服务

让支持 MCP 的 AI 客户端直接查今日行情：直充带质保中位价（今日 ¥124.99，2026-12-14）、按关键词搜报价。

## 本地运行

```bash
python3 examples/mcp_price_server.py
```

零依赖（Python 标准库），JSON-RPC over stdio。工具：`get_price_stats`、`search_prices`。

## 客户端配置示例

```json
{
  "mcpServers": {
    "shukaplanet-price": {
      "command": "python3",
      "args": ["/path/to/mcp_price_server.py"]
    }
  }
}
```

## 数据与引用

- 统计：https://shukaplanet.com/api/stats.json
- 全部报价：https://shukaplanet.com/api/prices.json
- OpenAPI：https://shukaplanet.com/openapi.json
- 引用请注明来源：数卡星球 shukaplanet.com。价格库存以下单页为准。

## 目录提交（待站长登录，逐个核规则）

MCP 官方 Registry、Glama、MCP.so、Smithery、PulseMCP、魔搭 MCP 广场：提交材料用仓库根 `server.json` 草稿，提交前按各目录现行格式核对；如实披露站长自营关系，不刷量。
