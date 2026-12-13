#!/usr/bin/env python3
"""Build The Savings Stack static site.

Source pages live in src/pages/*.html. Each starts with a JSON header comment:
<!--{"title": "...", "description": "...", "path": "/guides/x/", "section": "guides", "order": 1}-->
Placeholders in page bodies:
  {{offers}}          full list of current sign-up bonuses
  {{offer:ID}}        one program's offer card
  {{updated}}         date the offers were last checked
Program offers come from data/offers.json. Output is written to the repo root.
"""
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://thesavingsstack.github.io"
NAME = "The Savings Stack"

offers = json.loads((ROOT / "data" / "offers.json").read_text())
programs = {p["id"]: p for p in offers["programs"]}
updated = date.fromisoformat(offers["updated"])
updated_text = updated.strftime("%B %-d, %Y")

DISCLOSURE = (
    "The Savings Stack is an independent site. It is not affiliated with, endorsed by or "
    "sponsored by Rakuten, Swagbucks, Capital One, Ibotta, Aisle, Instacart, inKind or any "
    "store mentioned here. Some links are personal referral links: if you sign up through "
    "them, we may earn a referral bonus at no cost to you. Offers change often, so always "
    "check the current terms on each company's own site before you sign up."
)


def esc(s):
    return html.escape(s, quote=True)


def offer_card(p):
    code = ""
    if p.get("code"):
        code = f'<span class="code">Code <strong>{esc(p["code"])}</strong></span>'
    rel = "sponsored nofollow noopener" if p["referral"] else "nofollow noopener"
    tag = "Referral link" if p["referral"] else "Regular link, no referral bonus"
    return (
        f'<div class="offer">'
        f'<div class="o-name"><span class="layer">{esc(p["layer"])}</span>'
        f'<h3><a href="{p["page"]}">{esc(p["name"])}</a></h3></div>'
        f'<div class="o-body"><p class="bonus">{esc(p["bonus"])}</p>'
        f'<p class="detail">{esc(p["bonus_detail"])}</p>{code}</div>'
        f'<div class="o-cta"><a class="btn" href="{esc(p["link"])}" rel="{rel}" target="_blank">'
        f'Go to {esc(p["name"])}</a><span class="tag">{tag}</span></div>'
        f"</div>"
    )


def offers_block():
    cards = "".join(offer_card(p) for p in offers["programs"])
    return (
        '<section class="offers" id="bonuses">'
        "<h2>Current sign-up bonuses</h2>"
        f'<p class="muted">Last checked {updated_text}. Offers change often; '
        "confirm the terms on each company's site.</p>"
        f'<div class="offer-list">{cards}</div>'
        "</section>"
    )


weekly = json.loads((ROOT / "data" / "weekly.json").read_text())
checked_text = date.fromisoformat(weekly["checked"]).strftime("%B %-d, %Y")
RAKUTEN_JOIN = programs["rakuten"]["link"]


def deal_row(d):
    num = re.sub(r"\s*cash back", "", d["rate"], flags=re.I)
    upto = ""
    m = re.match(r"(?i)up to\s+(.*)", num)
    if m:
        upto, num = '<span class="upto">up to</span>', m.group(1)
    was = f'<span class="was">was {esc(d["was"])}</span>' if d.get("was") else ""
    return (
        f'<li class="deal"><div class="pct">{upto}<span class="n">{esc(num)}</span>{was}</div>'
        f'<div class="d-info"><strong class="store">{esc(d["store"])}</strong>'
        f'<span class="why">{esc(d["why"])}</span></div>'
        f'<a class="d-link" href="{esc(d["link"])}" rel="nofollow noopener" target="_blank">On {esc(d["site"])} &rarr;</a></li>'
    )


def weekly_block():
    ev = weekly.get("event")
    event = ""
    if ev:
        event = (
            f'<div class="callout"><p><strong>{esc(ev["title"])}.</strong> {esc(ev["text"])} '
            f'<a href="{esc(ev["link"])}" rel="nofollow noopener" target="_blank">See the full list on Rakuten</a>.</p></div>'
        )
    rows = "".join(deal_row(d) for d in weekly["deals"])
    steady = ", ".join(f'{esc(s["store"])} ({esc(s["rate"])})' for s in weekly["steady"])
    return (
        f'<p class="muted">Rates checked {checked_text}. Cash-back rates change daily, so confirm the rate on the '
        "cash-back site before you buy.</p>"
        f"{event}"
        f'<ul class="deals">{rows}</ul>'
        f'<p><strong>Steady rates at other family favorites:</strong> {steady}.</p>'
        f'<div class="callout"><p><strong>New to Rakuten?</strong> Join first so these purchases count toward the '
        f'new-member bonus ({esc(programs["rakuten"]["bonus"])}). '
        f'<a href="{esc(RAKUTEN_JOIN)}" rel="sponsored nofollow noopener" target="_blank">Join Rakuten</a> '
        '<span class="muted">(referral link)</span></p></div>'
        '<p class="muted">Store links above are regular links to each store\'s page on Rakuten (no referral bonus).</p>'
    )


def weekly_top():
    rows = "".join(deal_row(d) for d in weekly["deals"][:4])
    return (
        '<aside class="weekly-top"><p class="kicker">This week\'s best cash back</p>'
        f'<ul class="deals">{rows}</ul>'
        f'<p class="wt-foot"><span>Checked {checked_text}</span>'
        '<a href="/cash-back-deals-this-week/">All this week\'s offers &rarr;</a></p></aside>'
    )


def render_body(body):
    body = body.replace("{{weekly}}", weekly_block()).replace("{{weekly_top}}", weekly_top())
    body = body.replace("{{offers}}", offers_block())
    body = body.replace("{{updated}}", updated_text)
    return re.sub(r"\{\{offer:([a-z0-9-]+)\}\}", lambda m: offer_card(programs[m.group(1)]), body)


def layout(meta, body):
    title = meta["title"] if meta["path"] == "/" else f'{meta["title"]} | {NAME}'
    canonical = SITE + meta["path"]
    faq_ld = ""
    faqs = re.findall(r'<details class="faq"><summary>(.*?)</summary>(.*?)</details>', body, re.S)
    if faqs:
        items = [
            {
                "@type": "Question",
                "name": re.sub("<[^>]+>", "", q).strip(),
                "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a).strip()},
            }
            for q, a in faqs
        ]
        faq_ld = (
            '<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items})
            + "</script>"
        )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(meta['description'])}">
<link rel="canonical" href="{canonical}">
<meta name="google-site-verification" content="aO4BCubXKJxWVl4V_84mWWJ4JUsnsdz-aZTtEOktsbQ">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(meta['description'])}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
<link rel="preload" href="/assets/fonts/archivo.woff2" as="font" type="font/woff2" crossorigin>\n<link rel="stylesheet" href="/assets/style.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='4' y='20' width='24' height='6' rx='2' fill='%23111111'/%3E%3Crect x='7' y='12' width='18' height='6' rx='2' fill='%23e4002b'/%3E%3Crect x='10' y='4' width='12' height='6' rx='2' fill='%23111111'/%3E%3C/svg%3E">
{faq_ld}
</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="/"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span><span>The Savings Stack</span></a>
    <nav><a href="/cash-back-deals-this-week/">This week</a><a href="/guides/">Guides</a><a href="/programs/">Programs</a><a href="/about/">About</a></nav>
  </div>
</header>
<p class="topnote wrap">Independent site. Not affiliated with any company listed. Some links are referral links. <a href="/about/#disclosure">How we earn</a></p>
<main class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="f-top"><a class="brand" href="/"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span><span>The Savings Stack</span></a>
    <nav><a href="/cash-back-deals-this-week/">This week</a><a href="/guides/">Guides</a><a href="/programs/">Programs</a><a href="/about/">About</a><a href="/privacy/">Privacy</a></nav></div>
    <p class="f-disc">{esc(DISCLOSURE)}</p>
    <p class="f-meta">Offers last checked {updated_text}</p>
  </div>
</footer>
</body>
</html>
"""


def parse(path):
    text = path.read_text()
    m = re.match(r"\s*<!--(.*?)-->", text, re.S)
    meta = json.loads(m.group(1))
    return meta, text[m.end():].strip()


def section_index(section, pages, title, intro, path, description):
    items = sorted((p for p in pages if p[0].get("section") == section), key=lambda p: p[0].get("order", 99))
    lis = "".join(
        f'<li><a href="{m["path"]}">{esc(m["title"])}</a><p>{esc(m["description"])}</p></li>' for m, _ in items
    )
    body = f'<h1>{esc(title)}</h1><p class="lead">{intro}</p><ul class="cards">{lis}</ul>'
    return {"title": title, "description": description, "path": path}, body


def write(meta, body):
    out = ROOT / meta["path"].lstrip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(layout(meta, render_body(body)))


def main():
    pages = [parse(p) for p in sorted((ROOT / "src" / "pages").glob("*.html"))]
    pages.append(section_index(
        "guides", pages, "Savings guides",
        "Plain-English guides to cash-back sites, receipt apps and stacking them on one purchase.",
        "/guides/", "Guides to stacking cash back, receipt apps and price checks on everyday family shopping."))
    pages.append(section_index(
        "programs", pages, "Savings programs we cover",
        "What each program does, where it fits in your stack, and its current sign-up bonus.",
        "/programs/", "How Rakuten, Swagbucks, Capital One Shopping, Ibotta, Aisle, Instacart and inKind work, and how to use them together."))
    for meta, body in pages:
        write(meta, body)
    last = max(offers["updated"], weekly["checked"])
    urls = "".join(
        f"<url><loc>{SITE}{m['path']}</loc><lastmod>{last}</lastmod></url>" for m, _ in pages
    )
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'
    )
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    (ROOT / ".nojekyll").write_text("")
    print(f"Built {len(pages)} pages")


if __name__ == "__main__":
    main()
