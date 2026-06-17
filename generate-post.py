#!/usr/bin/env python3
"""
UK Side Hustles 2026 — Daily Blog Post Generator
Generates a 1,200-word SEO-optimised HTML blog post using Claude,
saves it to blog/<slug>.html, updates blog/index.html and sitemap.xml,
then optionally commits and pushes to GitHub.

Usage:
    python3 generate-post.py           # generate + save
    python3 generate-post.py --push    # generate + save + git commit + push
    python3 generate-post.py --dry-run # print chosen topic without generating
"""

import os
import sys
import re
import datetime
import subprocess

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

SITE_DIR  = os.path.dirname(os.path.abspath(__file__))
BLOG_DIR  = os.path.join(SITE_DIR, "blog")
INDEX     = os.path.join(BLOG_DIR, "index.html")
SITEMAP   = os.path.join(SITE_DIR, "sitemap.xml")
ENV_FILE  = os.path.join(os.path.dirname(SITE_DIR), ".env")  # ~/jarvis/.env
BASE_URL  = "https://conor-coder.github.io/uk-side-hustles-2026"

# ---------------------------------------------------------------------------
# Topic pool — add new rows to extend the queue indefinitely
# (slug, title, category, emoji, gradient-css)
# ---------------------------------------------------------------------------

TOPICS = [
    ("best-uk-side-hustles-no-experience",
     "Best UK Side Hustles You Can Start With No Experience in 2026",
     "Getting Started", "🚀",
     "rgba(22,163,74,0.35), rgba(34,197,94,0.20)"),

    ("uk-freelance-rates-2026",
     "UK Freelance Rates 2026: What to Charge as a Freelancer",
     "Freelancing", "💷",
     "rgba(22,163,74,0.25), rgba(134,239,172,0.20)"),

    ("fiverr-uk-guide",
     "How to Make Money on Fiverr in the UK: A Beginner's Guide",
     "Platforms", "💼",
     "rgba(34,197,94,0.25), rgba(22,163,74,0.30)"),

    ("uk-sole-trader-tax-guide",
     "UK Sole Trader Tax Guide for Side Hustlers: What You Need to Know",
     "Tax & Finance", "📋",
     "rgba(22,163,74,0.30), rgba(34,197,94,0.20)"),

    ("etsy-digital-products-uk",
     "Selling Digital Products on Etsy as a UK Seller: Getting Started",
     "Digital Products", "🎨",
     "rgba(134,239,172,0.25), rgba(22,163,74,0.25)"),

    ("canva-side-hustle-uk",
     "How to Make Money with Canva in the UK in 2026",
     "Design", "🖼️",
     "rgba(22,163,74,0.30), rgba(134,239,172,0.20)"),

    ("uk-virtual-assistant-guide",
     "How to Become a Virtual Assistant in the UK: A Complete Guide",
     "Freelancing", "💻",
     "rgba(34,197,94,0.30), rgba(22,163,74,0.20)"),

    ("print-on-demand-uk",
     "Print on Demand in the UK: Which Platforms Are Worth Using in 2026?",
     "Passive Income", "👕",
     "rgba(22,163,74,0.25), rgba(34,197,94,0.25)"),

    ("uk-online-tutoring",
     "How to Start Online Tutoring in the UK: Platforms, Rates, and Tips",
     "Tutoring", "🎓",
     "rgba(34,197,94,0.25), rgba(134,239,172,0.20)"),

    ("upwork-uk-guide",
     "Getting Started on Upwork as a UK Freelancer in 2026",
     "Platforms", "🌐",
     "rgba(22,163,74,0.30), rgba(34,197,94,0.20)"),

    ("affiliate-blogging-uk-beginners",
     "Affiliate Blogging for UK Beginners: What You Actually Need to Know",
     "Affiliate Income", "✍️",
     "rgba(134,239,172,0.20), rgba(22,163,74,0.30)"),

    ("uk-content-writing-side-hustle",
     "Starting a Freelance Content Writing Side Hustle in the UK",
     "Freelancing", "📝",
     "rgba(22,163,74,0.25), rgba(34,197,94,0.30)"),

    ("social-media-management-uk",
     "How to Offer Social Media Management as a UK Side Hustle",
     "Digital Marketing", "📱",
     "rgba(34,197,94,0.30), rgba(22,163,74,0.20)"),

    ("uk-side-hustle-tax-allowance",
     "The UK £1,000 Trading Allowance Explained for Side Hustlers",
     "Tax & Finance", "💰",
     "rgba(22,163,74,0.20), rgba(134,239,172,0.25)"),

    ("redbubble-uk-sellers",
     "Selling on Redbubble as a UK Artist: Is It Worth It in 2026?",
     "Passive Income", "🎨",
     "rgba(134,239,172,0.25), rgba(22,163,74,0.25)"),

    ("uk-youtube-channel-side-hustle",
     "Starting a UK YouTube Channel as a Side Hustle: What to Expect",
     "Content Creation", "🎬",
     "rgba(22,163,74,0.30), rgba(34,197,94,0.20)"),

    ("freelance-bookkeeping-uk",
     "Freelance Bookkeeping as a UK Side Hustle: Getting Started",
     "Finance", "📊",
     "rgba(34,197,94,0.25), rgba(134,239,172,0.20)"),

    ("uk-proofreading-side-hustle",
     "Proofreading as a UK Side Hustle: What It Pays and How to Find Work",
     "Freelancing", "🔍",
     "rgba(22,163,74,0.25), rgba(34,197,94,0.25)"),

    ("teachable-uk-course-creator",
     "Creating and Selling Online Courses as a UK Side Hustle",
     "Digital Products", "🏫",
     "rgba(134,239,172,0.20), rgba(22,163,74,0.30)"),

    ("awin-affiliate-marketing-uk",
     "Getting Started with Awin Affiliate Marketing as a UK Publisher",
     "Affiliate Income", "🔗",
     "rgba(22,163,74,0.30), rgba(34,197,94,0.20)"),
]

# Affiliate links to weave into generated posts
AFFILIATE_LINKS = {
    "Claude":      ("https://claude.ai", "Try Claude Free"),
    "Canva":       ("https://www.canva.com/pro/", "Try Canva Pro"),
    "Jasper":      ("https://www.jasper.ai", "Try Jasper AI"),
    "Zapier":      ("https://zapier.com", "Try Zapier Free"),
    "Hostinger":   ("https://www.hostinger.co.uk/", "Get Hostinger"),
    "Awin":        ("https://www.awin.com/", "Join Awin"),
    # Add Fiverr, Upwork, Teachable affiliate links when approved
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_api_key():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE) as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    k, v = line.strip().split("=", 1)
                    if k.strip() == "ANTHROPIC_API_KEY":
                        return v.strip()
    return None


def existing_slugs():
    slugs = set()
    for f in os.listdir(BLOG_DIR):
        if f.endswith(".html") and f != "index.html":
            slugs.add(f[:-5])
    return slugs


def pick_topic():
    done = existing_slugs()
    for slug, title, category, emoji, gradient in TOPICS:
        if slug not in done:
            return slug, title, category, emoji, gradient
    return None, None, None, None, None


def build_affiliate_context(title):
    lines = []
    title_lower = title.lower()
    for name, (url, cta) in AFFILIATE_LINKS.items():
        if name.lower() in title_lower:
            lines.append(f"  - {name}: {url} (CTA: \"{cta}\")")
    if not lines:
        for name in ["Claude", "Canva"]:
            url, cta = AFFILIATE_LINKS[name]
            lines.append(f"  - {name}: {url} (CTA: \"{cta}\")")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Content generation
# ---------------------------------------------------------------------------

def generate_body(client, slug, title, category):
    today_year = datetime.date.today().year
    aff_ctx = build_affiliate_context(title)

    prompt = f"""Write a 1,200-word SEO-optimised blog post for UK Side Hustles 2026 (conor-coder.github.io/uk-side-hustles-2026), a UK-focused side hustle guide.

ARTICLE DETAILS
Title: {title}
Category: {category}
Primary keyword: {title.lower().split(":")[0].strip()}
Target audience: UK residents looking to earn money alongside their main income
Tone: Direct, practical, honest. British English (colour/practise/organise). No hype.

CONTENT REQUIREMENTS
- Exactly 1,200 words of body content
- Opening that addresses a realistic concern or pain point the reader has
- 4–6 <h2> headings using natural keyword variations
- At least 2 <h3> subheadings
- 2–3 <ul> or <ol> lists
- 1 info/callout box: <div class="info-box fade-in"><p>content</p></div>
- Include UK-specific context: HMRC, tax allowances, UK platforms, GBP pricing
- Honest about timelines and realistic income expectations — no inflated claims
- No fabricated statistics, fake case studies, or made-up survey data
- A practical conclusion with a clear next step
- Naturally mention {today_year} where appropriate

INTERNAL LINKS (use exactly)
- "how to start freelancing in the UK" → href="how-to-start-freelancing-uk.html"
- "best AI tools for UK side hustlers" → href="best-ai-tools-uk-side-hustlers-2026.html"
- "passive income ideas" → href="passive-income-ideas-uk-2026.html"

AFFILIATE LINKS (include 1–2 maximum, as <a> with rel="nofollow sponsored" target="_blank")
{aff_ctx}
Format CTAs as: <a href="URL" class="btn-tool" rel="nofollow sponsored" target="_blank">CTA TEXT →</a>

HTML OUTPUT RULES
- Output ONLY the HTML inside <main class="article-body"> — no <html>, <head>, <body>, nav, or footer
- Use only: <h2>, <h3>, <p>, <ul>, <ol>, <li>, <strong>, <em>, <a>, <div class="info-box fade-in">
- Add class="fade-in" to every <h2> and <p> element
- No markdown, no code fences, no explanations — raw HTML only
"""

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=4000,
        system=(
            "You are a practical UK personal finance and side hustle writer. "
            "Write in British English. Be direct and honest — no hype. "
            "Output ONLY the HTML article body as specified."
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


# ---------------------------------------------------------------------------
# HTML page assembly
# ---------------------------------------------------------------------------

PAGE_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | UK Side Hustles 2026</title>
  <meta name="description" content="{meta_desc}">
  <link rel="canonical" href="{base_url}/blog/{slug}.html">
  <meta property="og:type"                   content="article">
  <meta property="og:url"                    content="{base_url}/blog/{slug}.html">
  <meta property="og:title"                  content="{title}">
  <meta property="og:description"            content="{meta_desc}">
  <meta property="og:image"                  content="{base_url}/og-image.png">
  <meta property="og:article:published_time" content="{iso_date}T09:00:00+01:00">
  <meta name="twitter:card"                  content="summary_large_image">
  <meta name="twitter:title"                 content="{title}">
  <link rel="stylesheet" href="../style.css">
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "Article",
    "headline": "{title}",
    "datePublished": "{iso_date}T09:00:00+01:00",
    "dateModified":  "{iso_date}T09:00:00+01:00",
    "author": {{"@type": "Organization", "name": "UK Side Hustles 2026", "url": "{base_url}/about.html"}},
    "publisher": {{"@type": "Organization", "name": "UK Side Hustles 2026", "url": "{base_url}"}},
    "mainEntityOfPage": {{"@type": "WebPage", "@id": "{base_url}/blog/{slug}.html"}}
  }}
  </script>
</head>
<body>

  <nav class="nav scrolled" id="nav" role="navigation" aria-label="Main navigation">
    <div class="nav-inner">
      <a href="../index.html" class="nav-logo">💰 UK Side Hustles</a>
      <ul class="nav-links" id="navLinks">
        <li><a href="../index.html">Home</a></li>
        <li><a href="../about.html">About</a></li>
        <li><a href="index.html">Blog</a></li>
        <li><a href="../contact.html">Contact</a></li>
      </ul>
      <button class="nav-toggle" id="navToggle" aria-label="Toggle menu" aria-expanded="false">
        <span></span><span></span><span></span>
      </button>
    </div>
  </nav>

  <header class="article-header" aria-labelledby="article-heading">
    <div class="article-header-content">
      <nav aria-label="Breadcrumb" style="margin-bottom:24px; font-size:0.85rem; color:var(--text-muted);">
        <a href="../index.html" style="color:var(--text-muted);">Home</a>
        <span style="margin:0 8px;">›</span>
        <a href="index.html" style="color:var(--text-muted);">Blog</a>
        <span style="margin:0 8px;">›</span>
        <span style="color:var(--accent);">{category}</span>
      </nav>
      <span class="blog-tag" style="margin-bottom:20px; display:inline-block;">{category}</span>
      <h1 id="article-heading">{title}</h1>
      <div class="article-meta" style="margin-top:28px;">
        <span>✍️ UK Side Hustles 2026 Editorial</span>
        <span>📅 {display_date}</span>
        <span>⏱️ 6 min read</span>
      </div>
    </div>
  </header>

  <main class="article-body">
{body}
  </main>

  <section style="padding:60px 0 90px; border-top:1px solid var(--border);">
    <div class="container">
      <h2 style="text-align:center; margin-bottom:36px;">Related Guides</h2>
      <div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:22px;">
        <a href="best-ai-tools-uk-side-hustlers-2026.html" class="glass-card" style="display:block; text-decoration:none; padding:26px;">
          <span class="blog-tag" style="margin-bottom:12px; display:inline-block;">AI Tools</span>
          <h3 style="color:var(--text); margin-bottom:8px;">Best AI Tools for UK Side Hustlers</h3>
          <span class="read-more" style="margin-top:12px; display:inline-flex;">Read →</span>
        </a>
        <a href="how-to-start-freelancing-uk.html" class="glass-card" style="display:block; text-decoration:none; padding:26px;">
          <span class="blog-tag" style="margin-bottom:12px; display:inline-block;">Freelancing</span>
          <h3 style="color:var(--text); margin-bottom:8px;">Start Freelancing in the UK</h3>
          <span class="read-more" style="margin-top:12px; display:inline-flex;">Read →</span>
        </a>
        <a href="index.html" class="glass-card" style="display:block; text-decoration:none; padding:26px;">
          <span class="blog-tag" style="margin-bottom:12px; display:inline-block;">All Guides</span>
          <h3 style="color:var(--text); margin-bottom:8px;">Browse All Articles</h3>
          <span class="read-more" style="margin-top:12px; display:inline-flex;">Browse →</span>
        </a>
      </div>
    </div>
  </section>

  <footer role="contentinfo">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-brand">
          <a href="../index.html" class="footer-logo">💰 UK Side Hustles 2026</a>
          <p>Practical, honest guides for UK residents looking to earn more.</p>
        </div>
        <div class="footer-col">
          <h4>Resources</h4>
          <ul>
            <li><a href="index.html">Blog</a></li>
            <li><a href="../about.html">About</a></li>
            <li><a href="../contact.html">Contact</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Legal</h4>
          <ul>
            <li><a href="../privacy.html">Privacy Policy</a></li>
            <li><a href="../terms.html">Terms of Use</a></li>
            <li><a href="../terms.html#affiliate">Affiliate Disclosure</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <p>© {year} UK Side Hustles 2026. Affiliate links are disclosed — <a href="../terms.html#affiliate">see our policy</a>.</p>
        <a href="#">Back to top ↑</a>
      </div>
    </div>
  </footer>

  <div class="cookie-banner" id="cookieBanner" role="dialog" aria-label="Cookie consent">
    <div class="cookie-inner">
      <p>🍪 We use cookies to improve your experience. By continuing you agree to our <a href="../privacy.html">Privacy Policy</a>.</p>
      <div class="cookie-actions">
        <button class="btn-cookie-accept" id="cookieAccept">Accept All</button>
        <button class="btn-cookie-reject" id="cookieReject">Decline</button>
      </div>
    </div>
  </div>

  <script>
    const nav = document.getElementById('nav');
    window.addEventListener('scroll', () => {{ nav.classList.toggle('scrolled', window.scrollY > 0); }}, {{ passive: true }});
    const toggle = document.getElementById('navToggle');
    const navLinks = document.getElementById('navLinks');
    toggle.addEventListener('click', () => {{
      const open = navLinks.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
    }});
    const observer = new IntersectionObserver((entries) => {{
      entries.forEach(e => {{ if (e.isIntersecting) {{ e.target.classList.add('visible'); observer.unobserve(e.target); }} }});
    }}, {{ threshold: 0.1, rootMargin: '0px 0px -48px 0px' }});
    document.querySelectorAll('.fade-in').forEach(el => observer.observe(el));
    (function() {{
      var b = document.getElementById('cookieBanner');
      if (!localStorage.getItem('uksidehustles_consent')) setTimeout(function() {{ b.classList.add('visible'); }}, 1000);
      document.getElementById('cookieAccept').addEventListener('click', function() {{
        localStorage.setItem('uksidehustles_consent', 'all'); b.classList.remove('visible');
      }});
      document.getElementById('cookieReject').addEventListener('click', function() {{
        localStorage.setItem('uksidehustles_consent', 'essential'); b.classList.remove('visible');
      }});
    }})();
  </script>
</body>
</html>
"""


def build_page(slug, title, category, body, today):
    iso_date     = today.isoformat()
    display_date = today.strftime("%d %B %Y")
    year         = today.year
    meta_desc    = f"{title}. Practical, honest UK side hustle guide for {year}."[:160]
    return PAGE_TEMPLATE.format(
        slug=slug, title=title, category=category, body=body,
        iso_date=iso_date, display_date=display_date, year=year,
        meta_desc=meta_desc, base_url=BASE_URL,
    )


# ---------------------------------------------------------------------------
# blog/index.html updater
# ---------------------------------------------------------------------------

CARD_TEMPLATE = """\

        <a href="{slug}.html" class="blog-card glass-card fade-in" style="padding:0; overflow:hidden; text-decoration:none;">
          <div class="blog-card-thumb" style="background: linear-gradient(135deg, {gradient});">{emoji}</div>
          <div class="blog-card-body">
            <div class="blog-meta"><span class="blog-tag">{category}</span><span>{display_date}</span><span>6 min</span></div>
            <h3>{title}</h3>
            <p>Practical UK guide for {year}. Honest advice on getting started and what to realistically expect.</p>
            <span class="read-more">Read article →</span>
          </div>
        </a>
"""

def update_blog_index(slug, title, category, emoji, gradient, today):
    with open(INDEX, "r", encoding="utf-8") as f:
        html = f.read()

    card = CARD_TEMPLATE.format(
        slug=slug, title=title, category=category, emoji=emoji,
        gradient=gradient, display_date=today.strftime("%B %Y"), year=today.year,
    )

    marker = '<div class="blog-grid">'
    if marker not in html:
        print("WARNING: Could not find blog-grid marker in blog/index.html")
        return False

    html = html.replace(marker, marker + card, 1)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(html)
    return True


# ---------------------------------------------------------------------------
# sitemap.xml updater
# ---------------------------------------------------------------------------

def update_sitemap(slug, today):
    with open(SITEMAP, "r", encoding="utf-8") as f:
        xml = f.read()

    entry = f"""
  <url>
    <loc>{BASE_URL}/blog/{slug}.html</loc>
    <lastmod>{today.isoformat()}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>

"""
    xml = xml.replace("</urlset>", entry + "</urlset>")
    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write(xml)


# ---------------------------------------------------------------------------
# Git helper
# ---------------------------------------------------------------------------

def git_push(slug):
    cmds = [
        ["git", "-C", SITE_DIR, "add", "."],
        ["git", "-C", SITE_DIR, "commit", "-m", f"Daily post: {slug}"],
        ["git", "-C", SITE_DIR, "push"],
    ]
    for cmd in cmds:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Git error: {result.stderr.strip()}")
            return False
        print(result.stdout.strip())
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    dry_run = "--dry-run" in sys.argv
    do_push = "--push" in sys.argv

    slug, title, category, emoji, gradient = pick_topic()
    if not slug:
        print("All topics covered — add more rows to TOPICS to continue.")
        sys.exit(0)

    print(f"Topic    : {title}")
    print(f"Slug     : {slug}")
    print(f"Category : {category}")

    if dry_run:
        print("[dry-run] Exiting without generating.")
        sys.exit(0)

    api_key = load_api_key()
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY not found in environment or in", ENV_FILE)
        sys.exit(1)

    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)

    today = datetime.date.today()

    print("Generating article with Claude...")
    body = generate_body(client, slug, title, category)
    print(f"Generated ~{len(body.split())} words of HTML body content.")

    page_html = build_page(slug, title, category, body, today)

    out_path = os.path.join(BLOG_DIR, f"{slug}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page_html)
    print(f"Saved  : blog/{slug}.html")

    if update_blog_index(slug, title, category, emoji, gradient, today):
        print("Updated: blog/index.html")

    update_sitemap(slug, today)
    print("Updated: sitemap.xml")

    if do_push:
        print("Pushing to GitHub...")
        if git_push(slug):
            print(f"Live at: {BASE_URL}/blog/{slug}.html")
    else:
        print(f"\nNext: git -C {SITE_DIR} add . && git -C {SITE_DIR} commit -m 'Daily post: {slug}' && git -C {SITE_DIR} push")


if __name__ == "__main__":
    main()
