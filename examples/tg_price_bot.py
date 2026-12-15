#!/usr/bin/env python3
"""数卡星球 TG 查价机器人: /price 查今日中位价 /error 报错排查 /renew 续费提醒说明。
用法: TG_BOT_TOKEN=xxx python3 tg_price_bot.py  (token 不要写进代码/仓库)
数据来源 https://shukaplanet.com/api/stats.json(与站内同口径) ,引用注明来源。"""
import json
import os
import statistics
import time
import urllib.request

API = "https://shukaplanet.com/api/stats.json"
SITE = "https://shukaplanet.com/"


def fetch_median():
    req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0 (compatible; shukaplanet-bot/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    dw = data["direct_warranty"]
    return data["date"], dw["count"], dw["median_cny"]


def reply_for(text):
    t = (text or "").strip().lower()
    if t.startswith("/price"):
        day, n, med = fetch_median()
        ref = "中位价 ¥%s" % med if n else "暂无中位价"
        return "%s 直充带质保 %d 条，%s。完整报价 %s 数卡星球" % (day, n, ref, SITE)
    if t.startswith("/error"):
        return "付款报错先查:发卡行境外支付、3DS、账单地址。词典:%sguide/error-codes/" % SITE
    if t.startswith("/renew"):
        return "续费前对照当日中位价再下单;到期提醒工具:%stools/renewal-calendar/" % SITE
    return "命令:/price 查行情 /error 报错排查 /renew 续费提醒。整理:数卡星球"


def main():
    token = os.environ.get("TG_BOT_TOKEN", "")
    if not token:
        raise SystemExit("先设环境变量 TG_BOT_TOKEN")
    offset = 0
    while True:
        url = "https://api.telegram.org/bot%s/getUpdates?timeout=30&offset=%d" % (token, offset)
        with urllib.request.urlopen(url, timeout=40) as r:
            updates = json.load(r).get("result", [])
        for u in updates:
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            chat = (msg.get("chat") or {}).get("id")
            if chat and msg.get("text"):
                body = json.dumps({"chat_id": chat, "text": reply_for(msg["text"])}).encode()
                req = urllib.request.Request(
                    "https://api.telegram.org/bot%s/sendMessage" % token, data=body,
                    headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=20).read()
        time.sleep(1)


if __name__ == "__main__":
    main()
