"""Browser event contract test without network requests or synthetic business records."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="https://shukaplanet.com"
JS=(ROOT/"assets/v5-metrics.js").read_text()
PAGE="""<!doctype html><link rel="canonical" href="https://shukaplanet.com/products/chatgpt-plus/">
<script>window.calls=[]; window.umami={track:(name,data)=>{
const clean=window.shukaBeforeSend('event',{website:'test',name,data,url:location.href});
if(clean) window.calls.push(clean);
}}; document.addEventListener('click',e=>e.preventDefault());</script>
<script src="/assets/v5-metrics.js" defer></script>
<a id="buy" href="https://www.16688.com.cn/goods/G36650209" data-event="own_product_click" data-product="chatgpt-plus">Buy</a>
<a id="detail" href="https://www.16688.com.cn/goods/G36650209" data-event="own_listing_click" data-product="chatgpt-plus">Detail</a>
<a id="shop" href="https://www.16688.com.cn/shop/S833876" data-event="own_shop_click">Shop</a>
<a id="legacy" href="https://www.16688.com.cn/shop/S833876" data-event="own_product_click">Old Shop</a>
"""

def run():
    with sync_playwright() as pw, pw.chromium.launch() as browser:
        context=browser.new_context(service_workers="block")
        def route(req):
            url=req.request.url
            if url==ORIGIN+"/assets/v5-metrics.js":
                req.fulfill(content_type="application/javascript",body=JS)
            elif url.startswith(ORIGIN+"/products/chatgpt-plus/"):
                req.fulfill(content_type="text/html",body=PAGE)
            else:
                req.abort()
        context.route("**/*",route)
        page=context.new_page()
        page.goto(ORIGIN+"/products/chatgpt-plus/?email=TEST_PRIVATE",
                  referer="https://priceai.cc/path?token=TEST_PRIVATE")
        for key in ("buy","detail","shop","legacy"):
            page.locator("#"+key).click()
        rows=page.evaluate("window.calls")
        names=[r["name"] for r in rows]
        assert names.count("own_product_click")==1, names
        assert names.count("own_listing_click")==1, names
        assert names.count("own_shop_click")==2, names
        assert all(r["data"]["src"]=="compare" and r["data"]["ref_site"]=="priceai.cc" for r in rows if r["name"].startswith("own_")),rows
        assert "TEST_PRIVATE" not in str(rows)
        assert not any(n in ("purchase","order_click") for n in names)
        # Internal traffic exclusion must block outbound provider events.
        page.goto(ORIGIN+"/products/chatgpt-plus/?internal=1")
        page.locator("#buy").click()
        assert page.evaluate("window.calls")==[]
        print("Metrics contract passed: 1 purchase intent, 1 detail click, 2 shop clicks; referral host, privacy and internal exclusion verified offline.")
        context.close()

if __name__=="__main__":
    run()
