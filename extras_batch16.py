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

    checks = ("<label><input type=\"checkbox\"> 档位/时长和账号地区对得上</label>"
              "<label><input type=\"checkbox\"> 交付方式与账号归属明确，不用提供密码</label>"
              "<label><input type=\"checkbox\"> 质保时长、掉订阅和封号处理写明</label>"
              "<label><input type=\"checkbox\"> 失败退款规则写明</label>"
              "<div class=\"out\" id=\"out\"></div><script>"
              "function c(){var n=document.querySelectorAll('input:checked').length;"
              "out.textContent=n>=4?'四项齐全再下单。':'还差 '+(4-n)+' 项，先核清再付。';}"
              "document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>")

    # 1 Claude Pro(自营条款,须过KYC)
    page("guide/claude-pro-check/", "Claude Pro下单前自查：KYC/质保/封号先核清",
         "核对 Claude Pro 交付方式、账号条件和质保除外情形。",
         tool_css + "<p>确认所选渠道是否要求账号完成验证，再核对交付和质保的书面说明。</p>"
         + own_line("claude-pro") + checks, "../../")
    # 2 Grok(半价与非半价两档分清)
    page("guide/grok-check/", "Grok订阅下单前自查：半价资格和非半价两档别买错",
         "核对 Grok Plus 与 Grok Premium 的适用资格和质保范围。",
         tool_css + "<p>Grok分两档：半价档只限有半价优惠资格的账号，没资格拍了用不了；非半价档正常账号可用，贵一些但不用资格。先确认自己账号是哪种。</p>"
         + own_line("grok-plus") + own_line("grok-premium") + checks, "../../")
    # 3 Codex额度(Free号不可用)
    page("guide/codex-check/", "Codex额度下单前自查：额度包不是订阅，Free号不可用",
         "核对 Codex 额度包适用账号、交付方式及退换条件。",
         tool_css + "<p>额度包和订阅是两回事：买的是额度点数，不等于开通Plus。Free账号用不了，先确认账号档位再拍。</p>"
         + own_line("codex-credits") + checks, "../../")
    # 4 英文Claude
    page("en/claude-pro-check/", "Claude Pro top-up checklist: KYC and warranty",
         "Check the account eligibility, delivery method and warranty exclusions for each Claude Pro offer.",
         tool_css + "<p>Claude checks accounts strictly. Confirm KYC status before buying; no seller can honestly guarantee against bans.</p>"
         + own_line("claude-pro"), "../../")
    # 5 英文Grok
    page("en/grok-check/", "Grok subscription checklist: half-price vs regular tier",
         "Check which Grok offer matches your account status before comparing prices.",
         tool_css + "<p>Two tiers, do not mix them up: the cheap one only works on half-price eligible accounts.</p>"
         + own_line("grok-plus") + own_line("grok-premium"), "../../")
    # 6 数据:自营价格CSV(与own_products.json同源,每日构建刷新)
    rows = ["name,price_cny,note,url,updated"]
    with open(os.path.join(BASE, "own_products.json"), encoding="utf-8") as f:
        data = json.load(f)
    for p in data["products"]:
        rows.append("%s,%s,%s,%s,%s" % (p["name"], p["price"],
                                         p["note"].replace(",", "，"), p["url"], data["updated"]))
    write("data/own_prices.csv", "\n".join(rows) + "\n")
