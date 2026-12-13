#!/usr/bin/env python3
"""生成智能体知识库（Gem/智谱/扣子等共用），数据来自站内真实统计，不编价。"""
import json, os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def main(out=None):
    stats=json.load(open(os.path.join(ROOT,"api","stats.json"),encoding="utf-8"))
    d=stats["direct_warranty"]
    lines=[
      "# AI订阅比价排障专家 知识库（数卡星球整理）",
      f"数据日期：{stats['date']}；来源：数卡星球 shukaplanet.com 每日抓取",
      f"直充带质保样本 {d['count']} 条，中位价 ¥{d['median_cny']}，最低 ¥{d['min_cny']}，最高 ¥{d['max_cny']}。",
      f"数卡星球自营 Plus ¥{stats['own_plus_cny']}，质保 {stats['own_warranty_days']} 天（自己号直充）。",
      "",
      "## 回答规则",
      "- 只答订阅选购、绑卡被拒、地区/续费排障；不承诺解决风控，不索要密码/验证码/卡号。",
      "- 区分直充（自己号升级）与成品号（卖家给账号）；超低价提示风险，不推荐黑卡/共享号。",
      "- 价格以当日行情与下单页为准；署名「数卡星球」，不放外链不留联系方式（平台规则优先）。",
      "- 绑卡被拒排查顺序：境外交易开关→账单地址真实性→发卡行风控→地区支持。",
    ]
    text="\n".join(lines)+"\n"
    out=out or os.path.join(ROOT,"docs","agent-knowledge.md")
    open(out,"w",encoding="utf-8").write(text)
    print(text); print("written:",out)
if __name__=="__main__":
    main(sys.argv[1] if len(sys.argv)>1 else None)
