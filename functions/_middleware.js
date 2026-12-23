// Canonical host: www.shukaplanet.com 301 -> shukaplanet.com (path + query preserved).
// Cloudflare Pages _redirects cannot do domain-level redirects, so this runs as a
// Pages Function. Every other host passes through untouched.
export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (url.hostname === "www.shukaplanet.com") {
    url.hostname = "shukaplanet.com";
    url.protocol = "https:";
    return Response.redirect(url.toString(), 301);
  }
  return context.next();
}
