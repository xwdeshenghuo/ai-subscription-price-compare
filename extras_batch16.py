#!/usr/bin/env python3
"""推广矩阵第十六批(2026-12-13审计维护批):扩货后把已上架品类的旧自查页
从"未上架不标价"更新为标自营价+限制,避免误导。覆盖同名旧页,sitemap由
build_static去重。数据来源 own_products.json(2026-12-13后台实查9件)。
保账号:半价专用/KYC/Free号不可用逐项写清,官方优先,不推成品号。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))


def build_batch16(page, write, st, kept, date_str, esc, errors, tool_css):
    def own_line(slug):
        return '<p data-catalog="%s"></p>' % slug

    checks = ("<label><input type=\"checkbox\"> 套餐、有效期和适用地区符合需求</label>"
              "<label><input type=\"checkbox\"> 交付方式与账号归属明确，不用提供密码</label>"
              "<label><input type=\"checkbox\"> 已核对质保期限、订阅中断和账号封禁的处理方式</label>"
              "<label><input type=\"checkbox\"> 已确认开通失败后的退款规则</label>"
              "<div class=\"out\" id=\"out\"></div><script>"
              "function c(){var n=document.querySelectorAll('input:checked').length;"
              "out.textContent=n>=4?'已完成四项核对，付款前请再次查看订单条款。':'还差 '+(4-n)+' 项待确认。';}"
              "document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>")

    # 1 Claude Pro(自营条款,须过KYC)
    page("guide/claude-pro-check/", "Claude Pro 购买前如何核对身份验证和质保范围？",
         "核对 Claude Pro 交付方式、账号条件和质保除外情形。",
         tool_css + "<p>确认所选渠道是否要求账号完成验证，再核对交付和质保的书面说明。</p>"
         + own_line("claude-pro") + checks, "../../")
    # 2 Grok(半价与非半价两档分清)
    page("guide/grok-check/", "Grok Plus 与 Premium 的适用条件有什么区别？",
         "核对 Grok Plus 与 Grok Premium 的适用资格和质保范围。",
         tool_css + "<p>这两款自营商品对优惠资格的要求不同。请先确认账号地区、优惠资格和已有会员状态，再比较价格。</p>"
         + own_line("grok-plus") + own_line("grok-premium") + checks, "../../")
    # 3 Codex额度(Free号不可用)
    page("guide/codex-check/", "Codex 额度包适用于哪些账号？",
         "核对 Codex 额度包适用账号、交付方式及退换条件。",
         tool_css + "<p>这款额度包只增加 Codex 个人使用额度，不包含 Plus 订阅。</p>"
         + own_line("codex-credits") + checks, "../../")
    # 4 英文Claude
    page("en/claude-pro-check/", "Claude Pro top-up checklist: KYC and warranty",
         "Check the account eligibility, delivery method and warranty exclusions for each Claude Pro offer.",
         tool_css + "<p>Check that your account has passed identity verification (KYC). Our offer excludes account bans from coverage.</p>"
         + own_line("claude-pro"), "../../")
    # 5 英文Grok
    page("en/grok-check/", "Grok subscription checklist: half-price vs regular tier",
         "Check which Grok offer matches your account status before comparing prices.",
         tool_css + "<p>Both store offers require a US account with no active membership. The Plus offer requires the half-price promotion and excludes Bot.</p>"
         + own_line("grok-plus") + own_line("grok-premium"), "../../")
    # 6 数据:自营价格CSV(与own_products.json同源,每日构建刷新)
    rows = ["name,price_cny,note,url,updated"]
    with open(os.path.join(BASE, "own_products.json"), encoding="utf-8") as f:
        data = json.load(f)
    for p in data["products"]:
        rows.append("%s,%s,%s,%s,%s" % (p["name"], p["price"],
                                         p["note"].replace(",", "，"), p["url"], data["updated"]))
    write("data/own_prices.csv", "\n".join(rows) + "\n")
