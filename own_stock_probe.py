"""Read-only check of the eight allowlisted public 16688 product pages.

No login, checkout action, credentials, payment or private API. Respect robots
and stop a round on explicit access denial. Only the actual product panel is
parsed: recommendation cards and marketing descriptions are not evidence.
"""
import json
import re
import time
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser

from offer_freshness import CST
from build_static import parse_stock
from v5_health import atomic

ROOT = Path(__file__).resolve().parent
HOST = "www.16688.com.cn"
AGENT = "ShukaPlanetStockCheck/1.0 (+https://shukaplanet.com/)"
SKU = {"G36650209":"chatgpt-plus","G83576458":"gemini-pro",
       "G92610770":"youtube-premium","G49405026":"bundle-premium",
       "G19654044":"codex-credits","G81283801":"grok-plus",
       "G78356231":"claude-pro","G44681835":"grok-premium"}
PAY = {"支付宝支付":"支付宝","微信支付":"微信支付"}
BLOCK = ("access denied","automated traffic","verify you are human","人机验证","访问受限","访问过于频繁")

class AccessDenied(Exception):
    pass

def sku_for(url):
    p = urlsplit(url)
    m = re.fullmatch(r"/goods/(G[0-9]+)", p.path)
    if p.scheme != "https" or p.netloc != HOST or p.query or p.fragment or not m or m[1] not in SKU:
        raise ValueError("UNAPPROVED_URL")
    return m[1]

def robot_rules():
    """A missing robots file (404) has no rules; any other failure is fail-closed."""
    url = "https://" + HOST + "/robots.txt"
    try:
        with urlopen(Request(url, headers={"User-Agent":AGENT}), timeout=12) as response:
            if response.status != 200 or urlsplit(response.geturl()).netloc != HOST:
                raise AccessDenied("ROBOTS_UNAVAILABLE")
            text = response.read(128_000).decode("utf8",errors="replace")
    except HTTPError as e:
        if e.code == 404:
            text = ""
        else:
            raise AccessDenied("ROBOTS_UNAVAILABLE") from None
    parser = RobotFileParser(url)
    parser.parse(text.splitlines())
    return parser

def parse_panel(price_text, meta_items, payment_items, buy_enabled):
    """Only scoped price, stock metadata and visible payment controls count."""
    price_text = price_text.strip().replace(",", "")
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", price_text):
        raise ValueError("INVALID_PRICE")
    try:
        price = Decimal(price_text)
    except InvalidOperation:
        raise ValueError("INVALID_PRICE") from None
    if not price.is_finite() or not (0 < price < 100000):
        raise ValueError("INVALID_PRICE")
    stock_labels = []
    for item in meta_items:
        value = item.strip()
        if not re.fullmatch(r"库存\s*(?:很多|一般|低|充足|少量|[:：]?\s*\d+\s*(?:件|个|份)?)|缺货|售罄|无货|余\s*\d+\s*件?",value):
            continue
        value = re.sub(r"^库存\s*[:：]?\s*(\d+)\s*(?:件|个|份)?$",r"\1",value)
        state,label = parse_stock(value.replace("库存 ", "库存"))
        if state != "unknown":
            stock_labels.append((state,label))
    single = set(stock_labels)
    state,label = next(iter(single)) if len(single)==1 else ("unknown","库存待核实")
    count = 0 if state=="out" else None
    if state=="in" and re.fullmatch(r"余 \d+",label):
        count=int(label.split()[-1])
    methods = list(dict.fromkeys(PAY[x.strip()] for x in payment_items if x.strip() in PAY))
    return {"price":float(price),"stock":count,"stock_label":label,
            "payment_methods":methods,"public_purchase_ready":bool(buy_enabled and methods and state=="in")}

def wait_visible(locator, label, timeout):
    try:
        locator.wait_for(state="visible",timeout=timeout)
    except Exception:
        raise ValueError(label) from None


def inspect(page, url):
    sku_for(url)
    response = page.goto(url,wait_until="domcontentloaded",timeout=25000)
    if response is None or response.status >= 400:
        if response and response.status in (403,429):
            raise AccessDenied("HTTP_ACCESS_DENIED")
        raise ValueError("PAGE_UNAVAILABLE")
    if page.url != url:
        raise ValueError("UNEXPECTED_REDIRECT")
    try:
        panel=page.locator(".info-panel")
        wait_visible(panel.locator(".price-amount"),"PRICE_PANEL_NOT_VISIBLE",16000)
        wait_visible(panel.locator(".meta-row"),"METADATA_NOT_VISIBLE",5000)
        try:
            page.locator('a[href*="/shop/S833876"]').first.wait_for(state="attached",timeout=5000)
        except Exception:
            raise ValueError("SELLER_NOT_CONFIRMED") from None
        try:
            panel.locator(".pay-section .pay-method-name").first.wait_for(state="visible",timeout=5000)
        except Exception:
            pass
        price=panel.locator(".price-amount").inner_text(timeout=3000)
        meta=panel.locator(".meta-row .meta-item").all_inner_texts()
        methods=panel.locator(".pay-section .pay-method-name:visible").all_inner_texts()
        button=panel.locator(".purchase-panel .btn-buy")
        # Public controls may mount after payment methods. Missing controls stay unconfirmed.
        try:
            button.first.wait_for(state="visible",timeout=5000)
        except Exception:
            pass
        return parse_panel(price,meta,methods,button.count()==1 and button.is_visible() and button.is_enabled())
    except Exception:
        # No alternate path, retries or attempts to solve a challenge.
        try:
            title=page.title().lower()
            body=page.locator("body").inner_text(timeout=3000)[:500].lower()
        except Exception:
            title=body=""
        if any(x in title or x in body for x in BLOCK):
            raise AccessDenied("PUBLIC_ACCESS_BLOCKED") from None
        raise

def apply_observation(row, observation, now):
    """Preserve historical price on abnormal drift, block direct purchase on conflict."""
    observed=observation["price"]
    old=row["price"]
    result=dict(row)
    result["stock_check_failed"]=False
    result["payment_check_failed"]=False
    result.update(stock=observation["stock"],stock_label=observation["stock_label"],
                  stock_checked_at=now,payment_methods=observation["payment_methods"],
                  payment_checked_at=now,public_purchase_ready=observation["public_purchase_ready"])
    # 公开页购买按钮选择器曾全量漏检(checked项buy_enabled全False,与后台可购买/商品页实测矛盾):
    # 已人工核实可购买的商品,在库存有货+支付方式在位+价格未漂移时不因按钮漏检被刷回待核实;
    # 缺货/无支付方式/价格漂移仍照常降级(见下方与parse_panel)。
    if (row.get("public_purchase_ready") and observation["payment_methods"]
            and observation["stock_label"] not in ("缺货","售罄","无货","库存待核实")):
        result["public_purchase_ready"]=True
    if abs(observed/old-1)>0.30:
        result["public_purchase_ready"]=False
        return result, "price_change_review"
    result.update(price=observed,updated=now[:10])
    return result,"checked"

def failed(row):
    return {**row,"stock_check_failed":True,"payment_check_failed":True,"public_purchase_ready":False}

def save(path, value):
    atomic(path,(json.dumps(value,ensure_ascii=False,indent=1,allow_nan=False)+"\n").encode())

def run(root=ROOT):
    catpath=root/"own_products.json"
    catalog=json.loads(catpath.read_text(encoding="utf8"))
    rows=catalog["products"]
    report={"source":"16688 public product page","checked_at":datetime.now(CST).isoformat(timespec="seconds"),"items":[]}
    observations={}
    stop=None
    absent_panels=0
    browser=None
    manager=None
    try:
        stage="ROBOTS_UNAVAILABLE"
        rules=robot_rules()
        stage="BROWSER_UNAVAILABLE"
        from playwright.sync_api import sync_playwright
        manager=sync_playwright().start()
        browser=manager.chromium.launch(headless=True)
        context=browser.new_context(user_agent=AGENT)
    except Exception as e:
        stop=stage
    try:
        for i,row in enumerate(rows):
            url=row["url"]
            when=datetime.now(CST).isoformat(timespec="seconds")
            try:
                key=sku_for(url)
                if stop: raise AccessDenied(stop)
                if not rules.can_fetch(AGENT,url): raise AccessDenied("ROBOTS_DISALLOW")
                page=context.new_page()
                try: observation=inspect(page,url)
                finally: page.close()
                absent_panels=0
                rows[i],status=apply_observation(row,observation,when)
                observations[SKU[key]]=observation["price"]
                report["items"].append({"sku":key,"checked_at":when,"status":status,**observation})
            except Exception as e:
                if isinstance(e,AccessDenied): stop=stop or "ACCESS_STOPPED"
                if str(e)=="PRICE_PANEL_NOT_VISIBLE":
                    absent_panels+=1
                    if absent_panels>=2: stop="SOURCE_PANEL_UNAVAILABLE"
                rows[i]=failed(row)
                reason=str(e) if isinstance(e,(AccessDenied,ValueError)) and re.fullmatch(r"[A-Z_]{3,50}",str(e)) else type(e).__name__
                report["items"].append({"sku":url.rsplit("/",1)[-1],"checked_at":when,"status":"not_verified","reason":reason})
            if not stop: time.sleep(2)
    finally:
        if browser: browser.close()
        if manager: manager.stop()
    if observations: catalog["updated"]=report["checked_at"][:10]
    save(catpath,catalog)
    # Only this run's observed prices are attributed to this date.
    save(root/"data/shop-checks.json",{"checked":report["checked_at"][:10],"ledger":catalog["updated"],
         "source":"https://"+HOST+"/shop/S833876","observations":observations})
    save(root/"data/own-probe.json",report)
    for item in report["items"]:
        print("own item:",item["sku"],item["status"],item.get("reason",item.get("stock_label","")),
              "payment methods:",len(item.get("payment_methods",[])))
    print("own probe:",sum(x["status"]!="not_verified" for x in report["items"]),"/",len(rows),"observed")
    return report

if __name__ == "__main__":
    run()
