"""Browser regression for the homepage's responsive hot-subscription list.

Serve generated files only. Block all requests to other origins; no visitor
analytics, traffic to shops, checkout, or credentials.
"""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

@contextmanager
def serving():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

def run():
    from playwright.sync_api import sync_playwright
    with serving() as origin, sync_playwright() as pw:
        with pw.chromium.launch() as browser:
            for width in (320, 375, 390, 768, 1024, 1440):
                page = browser.new_page(viewport={"width":width,"height":900})
                page.route("**/*", lambda route: route.continue_() if urlsplit(route.request.url).netloc == urlsplit(origin).netloc else route.abort())
                page.goto(origin,wait_until="domcontentloaded")
                page.locator(".hot").wait_for()
                result = page.locator(".hot-row").evaluate_all("""rows => rows.flatMap(row => {
                   const children = [...row.children].map(e => ({name:e.tagName, r:e.getBoundingClientRect()}));
                   const outer = row.getBoundingClientRect();
                   const bad = [];
                   for (const a of children) {
                     if (a.r.left < outer.left - 1 || a.r.right > outer.right + 1)
                       bad.push(a.name+' outside row');
                   }
                   for(let i=0;i<children.length;i++) for(let j=i+1;j<children.length;j++){
                     const a=children[i], b=children[j];
                     if (Math.min(a.r.right,b.r.right)-Math.max(a.r.left,b.r.left)>1 &&
                         Math.min(a.r.bottom,b.r.bottom)-Math.max(a.r.top,b.r.top)>1)
                       bad.push(a.name+' overlaps '+b.name);
                   }
                   if (row.scrollWidth > row.clientWidth+1) bad.push('row overflow');
                   return bad;
                })""")
                count=page.locator(".hot-row").count()
                print(f"{width}px: {count} rows; issues={result}")
                if result:
                    raise AssertionError(f"Responsive layout failed at {width}px: {result}")
                page.close()

if __name__ == "__main__":
    run()
