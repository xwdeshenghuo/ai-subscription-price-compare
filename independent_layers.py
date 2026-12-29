#!/usr/bin/env python3
"""独立站样本分层中位（AD 线，2026-12-30）。

背景：独立站直爬条目进比价池时标题被归一化成「ChatGPT Plus 月付 ¥X档
（独立站公开页标价，规格以商家页为准）」，交付模式信息全丢，池内一律标
「待核实商品/裸低价」。原文片段保留在 data/independent-merchants.json 的
context（窄窗口）/ context_wide（宽窗口）里，本模块只凭原文明示词分层：

- 直充带质保：原文同时明示「充到本人/自己账号」类交付 + 质保类承诺；
- 成品号：窄窗口原文（价格紧邻处）明示成品号类交付；
- 规格未知：其余一律未知，不凭价格、不凭店名猜。

成品号只看窄窗口：宽窗口可能提到同站其他 SKU 的成品号，误判风险高。
直充/质保看宽窗口：这类承诺常写在价格上方几行，窄窗口截不到。
样本小、截断口径（抓取价带 ¥80–220、排除成品号语境）必须随数字一起披露，
中位只作量级参考，不假精度。
"""
import re
import statistics

LAYER_DIRECT_WARRANTY = "直充带质保"
LAYER_FINISHED = "成品号"
LAYER_UNKNOWN = "规格未知"
LAYER_ORDER = [LAYER_DIRECT_WARRANTY, LAYER_FINISHED, LAYER_UNKNOWN]

# 充到本人/自己账号的明示词（代充二字本身不算，成品号商家也写代充）
_DIRECT = re.compile(
    r"直[冲充]|充你自己的号|充到你|本人账号|本人帐号|本人号|个人账号|个人帐号"
    r"|原号|自己的账号|自己的帐号|自己账号|自己帐号"
    r"|适用账号[^。]{0,20}免费账号|不要密码|无需(?:提供)?(?:账号)?密码"
    r"|不需(?:要)?(?:提供)?(?:账号)?密码|免密开通|session\s*token|会话凭证",
    re.I,
)
# 质保类承诺；先剔除否定表述再判定（封号不在质保范围≠无质保承诺）。
# 裸「质保」不算（导航栏「质保规则」不是承诺），须带天数/订阅/全程口径。
_WARRANTY_NEG = re.compile(r"无质保|不质保|不含质保|不在质保范围|封号不保|不保封号")
_WARRANTY = re.compile(
    r"\d+\s*天\s*质保|质保\s*\d+\s*天|质保订阅|订阅期质保|全程质保|质保全程"
    r"|掉会员补|掉订阅[^。]{0,8}(?:补|退|赔)|按剩余天数退款"
    r"|保\s*30\s*天|30\s*天保|保满\s*30\s*天"
)
_FINISHED = re.compile(r"成品号|成品账号|现成账号|带邮箱发货|账密发货|全新账号")


def classify_context(narrow, wide=None):
    """凭原文片段判定一层。返回 (layer, direct_evidence, warranty_evidence)。"""
    narrow = narrow or ""
    wide = wide or narrow
    direct = bool(_DIRECT.search(wide))
    warranty = bool(_WARRANTY.search(_WARRANTY_NEG.sub("", wide)))
    if _FINISHED.search(narrow):
        return LAYER_FINISHED, direct, warranty
    if direct and warranty:
        return LAYER_DIRECT_WARRANTY, direct, warranty
    return LAYER_UNKNOWN, direct, warranty


def _seg(prices):
    ps = sorted(prices)
    if not ps:
        return None
    return {"count": len(ps), "min": ps[0],
            "median": statistics.median(ps), "max": ps[-1]}


def layered_stats(pool_items, snapshot):
    """池内 independent 条目 × 直爬快照原文 → 分层统计。

    按 (店名, 价格) 连接；连不上原文的条目计入规格未知并单独计数，
    不静默丢弃。镜像站同价同原文在进池时已去重，这里以池为准。
    """
    ctx = {}
    for m in (snapshot or {}).get("merchants", []):
        for o in m.get("offers", {}).get("plus", []):
            ctx.setdefault((m.get("name"), o.get("price_cny")), o)
    ind = [i for i in pool_items if i.get("source") == "independent"]
    layers = {k: [] for k in LAYER_ORDER}
    unknown_direct_only = unknown_warranty_only = no_context = 0
    for i in ind:
        o = ctx.get((i.get("shop"), i.get("price")))
        if o is None:
            no_context += 1
            layers[LAYER_UNKNOWN].append(i["price"])
            continue
        layer, direct, warranty = classify_context(
            o.get("context"), o.get("context_wide"))
        layers[layer].append(i["price"])
        if layer == LAYER_UNKNOWN:
            unknown_direct_only += bool(direct and not warranty)
            unknown_warranty_only += bool(warranty and not direct)
    return {
        "total": len(ind),
        "shops": len({i.get("shop") for i in ind}),
        "all": _seg([i["price"] for i in ind]),
        "layers": {k: _seg(v) for k, v in layers.items()},
        "unknown_direct_only": unknown_direct_only,
        "unknown_warranty_only": unknown_warranty_only,
        "no_context": no_context,
        "snapshot_at": (snapshot or {}).get("generated_at"),
        "method": ("按独立站公开页原文片段明示词分层（直充+质保两项都明示才算"
                   "直充带质保，成品号只认价格紧邻原文，其余规格未知不猜）；"
                   "抓取价带 ¥80–220 且排除成品号语境，成品号层天然被截断，"
                   "样本小，中位只作量级参考，引用须带样本数"),
    }
