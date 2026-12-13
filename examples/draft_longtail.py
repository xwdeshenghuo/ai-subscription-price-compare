#!/usr/bin/env python3
"""长尾页草稿自动生成(#181):只生成草稿到 drafts/,人工/Gemini审过才发布,不灌水。
用法: python3 draft_longtail.py "报错原文" slug
"""
import os, sys
err = sys.argv[1] if len(sys.argv) > 1 else "Your card was declined."
slug = sys.argv[2] if len(sys.argv) > 2 else "card-declined"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(root, "drafts"), exist_ok=True)
p = os.path.join(root, "drafts", "error-%s.md" % slug)
with open(p, "w", encoding="utf-8") as f:
    f.write("# ChatGPT 报错「%s」是什么意思\n\n> 草稿:待人工/Gemini审,数字发布前用当日中位价核对。\n\n"
            "## 先查什么\n- 发卡行境外线上支付与3DS\n- 账单地址与账号地区\n- 不要短时间反复重试\n" % err)
print("草稿已生成(未发布):", p)
