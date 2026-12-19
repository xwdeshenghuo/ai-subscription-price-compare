#!/usr/bin/env python3
"""数卡星球 MCP 查价服务:让 AI 客户端(MCP)直接查今日 AI 订阅行情。
零依赖,JSON-RPC over stdio。工具:get_price_stats / search_prices。
数据来源 https://shukaplanet.com/api/stats.json 与 /api/prices.json,引用注明来源:数卡星球。
本地运行: python3 mcp_price_server.py
客户端配置示例见 docs/mcp.md。提交各 MCP 目录前先按目录规则核对。"""
import json
import sys
import urllib.request

STATS = "https://shukaplanet.com/api/stats.json"
PRICES = "https://shukaplanet.com/api/prices.json"
TOOLS = [
    {"name": "get_price_stats",
     "description": "今日 ChatGPT Plus 直充带质保报价统计:样本数、中位价、区间(人民币)。来源:数卡星球 shukaplanet.com",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "search_prices",
     "description": "按关键词搜今日严选公开报价(仅返回与网站口径一致的 included=true 样本;可选 direct_only=true 仅查直充带质保)。来源:数卡星球",
     "inputSchema": {"type": "object", "properties": {
         "keyword": {"type": "string"},
         "limit": {"type": "integer", "default": 5},
         "direct_only": {"type": "boolean", "default": False}},
         "required": ["keyword"]}},
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-mcp/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def call_tool(name, args):
    if name == "get_price_stats":
        d = fetch(STATS)
        dw = d["direct_warranty"]
        return ("今日(%s)直充带质保 %d 条,中位价 ¥%s,区间 ¥%s-%s。"
                "完整报告与复算:https://shukaplanet.com/reports/chatgpt-plus-price-report/ (来源:数卡星球)" % (
                d["date"], dw["count"], dw["median_cny"], dw["min_cny"], dw["max_cny"]))
    if name == "search_prices":
        kw = str(args.get("keyword", "")).strip()
        limit = max(1, min(20, int(args.get("limit", 5))))
        direct_only = bool(args.get("direct_only", False))
        items = [i for i in fetch(PRICES)["items"]
                 if i.get("included") is True
                 and i.get("price") is not None
                 and (not direct_only or i.get("direct") is True)
                 and (not kw or kw.lower() in (i.get("title") or "").lower()
                      or kw.lower() in (i.get("delivery") or "").lower())]
        items.sort(key=lambda i: i["price"])
        lines = ["¥%s [%s|%s] %s %s" % (
                 i["price"], i.get("mode", ""), i.get("warranty", ""),
                 i.get("shop", ""), (i.get("title") or "")[:55])
                 for i in items[:limit]]
        scope = "直充带质保严选" if direct_only else "全站严选"
        return ("%s含「%s」的报价 %d 条,最低 %d 条:\n%s\n来源:数卡星球 https://shukaplanet.com/reports/chatgpt-plus-price-report/ (价格库存以下单页为准)"
                % (scope, kw, len(items), len(lines), "\n".join(lines) or "无"))
    raise ValueError("unknown tool: " + name)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        method, rid = req.get("method", ""), req.get("id")
        if rid is None:
            continue  # notification,不回复
        try:
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05",
                          "capabilities": {"tools": {}},
                          "serverInfo": {"name": "shukaplanet-price", "version": "1.0.0"}}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                p = req.get("params") or {}
                result = {"content": [{"type": "text",
                          "text": call_tool(p.get("name", ""), p.get("arguments") or {})}]}
            elif method == "ping":
                result = {}
            else:
                raise ValueError("unknown method: " + method)
            out = {"jsonrpc": "2.0", "id": rid, "result": result}
        except Exception as e:
            out = {"jsonrpc": "2.0", "id": rid,
                   "error": {"code": -32603, "message": str(e)}}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
