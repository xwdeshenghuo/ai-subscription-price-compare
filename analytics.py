#!/usr/bin/env python3
"""Inject the V5 event adapter before the optional, domain-limited Umami SDK."""
import html
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
MARKER = "<!-- shuka-analytics -->"
END = "<!-- /shuka-analytics -->"
CLICK_JS = ""  # Older shells import this. head_snippet now includes all handlers.

# The pre-V5 calculator and other static pages may already have the old footer
# listener. Remove only our own snippets, never adjacent application scripts.
# Match the whole marker pair whatever is inside: build_static strips the
# v5-metrics <script> from hand-written pages before calling inject(), so
# requiring that script here left an empty marker pair behind on every build.
# The tempered body never crosses another marker or </head>, so a stray
# opening marker cannot swallow page content up to some later END.
_MANAGED = re.compile(
    r"(?m:^[ \t]*)?" + re.escape(MARKER)
    + r"(?:(?!" + re.escape(MARKER) + r"|</head>).)*?"
    + re.escape(END) + r"(?:[ \t]*\r?\n)?", re.S | re.I)
_LEGACY = re.compile(
    re.escape(MARKER) + r"\s*<script>\s*\(function\(\)\{\s*document\.addEventListener\("
    + r"""["']click["'](?:(?!</script>).)*order_click.*?</script>""", re.S)
_PROVIDER = re.compile(
    r"""<script\b[^>]*\bsrc=["']https://(?:cloud\.umami\.is/script\.js|"""
    r"""static\.cloudflareinsights\.com/beacon\.min\.js)["'][^>]*>\s*</script>""", re.I)


def load_config():
    cfg = {"cloudflare_beacon_token": "", "umami_website_id": ""}
    p = os.path.join(BASE, "analytics.json")
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            for k in cfg:
                cfg[k] = str(data.get(k) or "").strip()
        except (ValueError, OSError):
            pass
    return cfg


def head_snippet(cfg=None, *, root="/"):
    """A missing provider ID retains local dataLayer events without a network SDK."""
    cfg = cfg if cfg is not None else load_config()
    out = [
        MARKER,
        '<script defer src="%sassets/v5-metrics.js"></script>' % html.escape(root, quote=True),
    ]
    if cfg.get("cloudflare_beacon_token"):
        data = json.dumps({"token": cfg["cloudflare_beacon_token"]})
        out.append(
            '<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
            'data-cf-beacon="%s"></script>' % html.escape(data, quote=True))
    if cfg.get("umami_website_id"):
        out.append(
            '<script defer src="https://cloud.umami.is/script.js" '
            'data-website-id="%s" data-domains="shukaplanet.com,www.shukaplanet.com" '
            'data-exclude-search="true" data-exclude-hash="true" '
            'data-before-send="shukaBeforeSend" referrerpolicy="no-referrer"></script>'
            % html.escape(cfg["umami_website_id"], quote=True))
    out.append(END)
    return "\n  " + "\n  ".join(out)


def inject(page, cfg=None, *, root="/"):
    """Migrate old static pages as well as newly rendered HTML, idempotently."""
    if "</head>" not in page:
        return page
    head = head_snippet(cfg, root=root)
    page = _MANAGED.sub("", page)
    page = _LEGACY.sub("", page)
    page = _PROVIDER.sub("", page)
    before, after = page.split("</head>", 1)
    return before.rstrip() + head + "\n</head>" + after
