#!/usr/bin/env python3
"""推广矩阵第十六批(2026-12-13审计维护批):扩货后把已上架品类的旧自查页
从"未上架不标价"更新为标自营价+限制,避免误导。覆盖同名旧页,sitemap由
build_static去重。数据来源 own_products.json(2026-12-13后台实查9件)。
保账号:半价专用/KYC/Free号不可用逐项写清,官方优先,不推成品号。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))


def build_batch16(page, write, st, kept, date_str, esc, errors, tool_css):
    with open(os.path.join(BASE, "own_products.json"), encoding="utf-8") as f:
        own = {p["name"]: p for p in json.load(f)["products"]}
    foot = ("<p>站长自营全清单见 <a href=\"/own/\">自营在售页</a>，价格库存以下单页为准。"
            "能官方付款优先官方，验证码不要发给任何商家。整理：数卡星球。</p>")

    def own_line(name):
        p = own[name]
        return ("<p><b>站长自营：%s ¥%s</b>（%s）。"
                "<a href=\"%s\" rel=\"nofollow sponsored\">16688下单页</a>，下单前先核限制符不符合。</p>"
                % (esc(p["name"]), p["price"], esc(p["note"]), esc(p["url"])))

    checks = ("<label><input type=\"checkbox\"> 档位/时长和账号地区对得上</label>"
              "<label><input type=\"checkbox\"> 直充到自己账号，不用交密码</label>"
              "<label><input type=\"checkbox\"> 质保时长、掉订阅和封号处理写明</label>"
              "<label><input type=\"checkbox\"> 失败退款规则写明</label>"
              "<div class=\"out\" id=\"out\"></div><script>"
              "function c(){var n=document.querySelectorAll('input:checked').length;"
              "out.textContent=n>=4?'四项齐全再下单。':'还差 '+(4-n)+' 项，先核清再付。';}"
              "document.querySelectorAll('input').forEach(function(i){i.addEventListener('change',c)});c();</script>")

    # 1 Claude Pro(已上架162,须过KYC)
    page("guide/claude-pro-check/", "Claude Pro下单前自查：KYC/质保/封号先核清",
         "Claude Pro直充前核对：账号须已过KYC、卡密充本人号、质保掉订阅、封号不保。站长自营¥162。数卡星球整理。",
         tool_css + "<p>Claude查得严，没过KYC的账号充了也容易出问题，先确认账号状态再买。封号不保是全市场口径，谁承诺保封号反而要小心。</p>"
         + own_line("Claude Pro") + checks + foot, "../../")
    # 2 Grok(半价63.75/非半价219两档分清)
    page("guide/grok-check/", "Grok订阅下单前自查：半价资格和非半价两档别买错",
         "Grok Plus半价资格专用¥63.75、Grok Premium非半价可用¥219，两档区别与质保核对。数卡星球整理。",
         tool_css + "<p>Grok分两档：半价档只限有半价优惠资格的账号，没资格拍了用不了；非半价档正常账号可用，贵一些但不用资格。先确认自己账号是哪种。</p>"
         + own_line("Grok Plus CDK") + own_line("Grok Premium CDK") + checks + foot, "../../")
    # 3 Codex额度(85,Free号不可用)
    page("guide/codex-check/", "Codex额度下单前自查：额度包不是订阅，Free号不可用",
         "Codex 250额度¥85：额度包非订阅、Free账号不可用、卡密无效换退口径。数卡星球整理。",
         tool_css + "<p>额度包和订阅是两回事：买的是额度点数，不等于开通Plus。Free账号用不了，先确认账号档位再拍。</p>"
         + own_line("Codex 250额度") + checks + foot, "../../")
    # 4 英文Claude
    page("en/claude-pro-check/", "Claude Pro top-up checklist: KYC and warranty",
         "Before buying Claude Pro top-up: account must have passed KYC, CDK to your own account, warranty covers subscription drop, bans not covered. Own shop ¥162.",
         tool_css + "<p>Claude checks accounts strictly. Confirm KYC status before buying; no seller can honestly guarantee against bans.</p>"
         + own_line("Claude Pro") + foot, "../../")
    # 5 英文Grok
    page("en/grok-check/", "Grok subscription checklist: half-price vs regular tier",
         "Grok Plus ¥63.75 is half-price-eligible accounts only; Grok Premium ¥219 works on regular accounts. Check your tier first.",
         tool_css + "<p>Two tiers, do not mix them up: the cheap one only works on half-price eligible accounts.</p>"
         + own_line("Grok Plus CDK") + own_line("Grok Premium CDK") + foot, "../../")
    # 6 数据:自营价格CSV(与own_products.json同源,每日构建刷新)
    rows = ["name,price_cny,note,url,updated"]
    with open(os.path.join(BASE, "own_products.json"), encoding="utf-8") as f:
        data = json.load(f)
    for p in data["products"]:
        rows.append("%s,%s,%s,%s,%s" % (p["name"], p["price"],
                                         p["note"].replace(",", "，"), p["url"], data["updated"]))
    write("data/own_prices.csv", "\n".join(rows) + "\n")
