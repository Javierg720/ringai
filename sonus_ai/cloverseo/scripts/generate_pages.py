#!/usr/bin/env python3
"""
CloverSEO Page Generator
Generates SEO landing pages from keyword database and HTML template.
Targets frustrated Clover POS users searching for support/fixes.
"""

import json
import os
import re
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
import hashlib

# Configuration
BASE_DIR = Path(__file__).parent.parent
KEYWORDS_FILE = BASE_DIR / "data" / "keywords.json"
TEMPLATE_FILE = BASE_DIR / "templates" / "page_template.html"
OUTPUT_DIR = BASE_DIR / "pages"
SITEMAP_FILE = BASE_DIR / "sitemap.xml"
INDEX_FILE = BASE_DIR / "index.html"
BASE_URL = "https://capclover.com/help"

# Company info (can be overridden from keywords.json)
PHONE_NUMBER = "(888) 555-0123"
CURRENT_YEAR = datetime.now().year


def load_keywords() -> Dict:
    """Load keywords database from JSON file."""
    with open(KEYWORDS_FILE, "r") as f:
        return json.load(f)


def load_template() -> str:
    """Load HTML template."""
    with open(TEMPLATE_FILE, "r") as f:
        return f.read()


def slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    return text


def generate_h1_title(keyword: str, geo: str = None) -> str:
    """Generate H1 title from keyword."""
    # Capitalize appropriately
    title = keyword.title()
    # Fix common acronyms
    title = title.replace("Pos", "POS").replace("Api", "API").replace("Wifi", "WiFi")

    if geo:
        title = f"{title} in {geo}"

    # Add action suffix if not present
    action_words = ["fix", "help", "resolve", "troubleshoot", "solution", "guide"]
    if not any(word in keyword.lower() for word in action_words):
        title = f"{title}: Quick Fix Guide"

    return title


def generate_empathy_text(keyword: str, templates: List[str]) -> str:
    """Generate empathy opener text."""
    template = random.choice(templates)
    # Extract the problem from keyword
    problem = keyword.replace("clover ", "").replace("Clover ", "")
    return template.replace("{problem}", problem)


def generate_meta_description(keyword: str, geo: str = None) -> str:
    """Generate SEO meta description."""
    base = f"Experiencing {keyword}? Get instant troubleshooting help and discover why thousands of businesses are switching to CapClover for better support and funding up to $500K."
    if geo:
        base = f"{keyword} in {geo}? " + base[base.find("Get") :]
    return base[:160]  # Limit to 160 chars


def generate_fix_steps(keyword: str) -> str:
    """Generate troubleshooting steps based on keyword category."""
    # Categorize the keyword
    keyword_lower = keyword.lower()

    if any(
        x in keyword_lower
        for x in ["frozen", "not responding", "unresponsive", "stuck"]
    ):
        steps = [
            (
                "Force Restart Your Device",
                "Press and hold the power button for 10-15 seconds until the device completely powers off. Wait 30 seconds, then power back on.",
            ),
            (
                "Clear App Cache",
                "Go to Settings > Apps > Clover > Storage > Clear Cache. This often resolves freezing issues.",
            ),
            (
                "Check for Updates",
                "Ensure your Clover software is up to date. Outdated software causes 40% of freezing issues.",
            ),
            (
                "Test Your Network",
                "Unstable WiFi can cause freezing. Try switching to cellular/ethernet or restart your router.",
            ),
            (
                "Factory Reset (Last Resort)",
                "If issues persist, back up your data and perform a factory reset through Settings > System > Reset.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["not powering", "won't turn on", "black screen", "not booting"]
    ):
        steps = [
            (
                "Check Power Connection",
                "Ensure the power cable is securely connected to both the device and outlet. Try a different outlet.",
            ),
            (
                "Inspect the Charging Cable",
                "Look for any visible damage to the power cable. Frayed cables are a common cause of power issues.",
            ),
            (
                "Try a Hard Reset",
                "With the device plugged in, hold the power button for 30 seconds. Release and wait 2 minutes.",
            ),
            (
                "Check Battery (Flex/Go)",
                "If using a portable device, the battery may be completely drained. Leave it charging for at least 1 hour.",
            ),
            (
                "Contact Hardware Support",
                "If the device still won't power on, it may need replacement. CapClover can help you transition smoothly.",
            ),
        ]
    elif any(x in keyword_lower for x in ["error", "code", "failed", "declined"]):
        steps = [
            (
                "Note the Error Code",
                "Write down the exact error code and message. This helps identify the specific issue.",
            ),
            (
                "Restart the Transaction",
                "Cancel the current transaction and try again. Many errors are temporary network glitches.",
            ),
            (
                "Check Internet Connection",
                "Run a speed test. Slow or unstable internet causes most transaction errors.",
            ),
            (
                "Verify Card/Payment Method",
                "Ask the customer to try a different card. The issue may be with their bank, not your system.",
            ),
            (
                "Clear Transaction Queue",
                "Go to Transactions > Pending and clear any stuck items that may be blocking new sales.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["support", "customer service", "contact", "phone", "help"]
    ):
        steps = [
            (
                "Try Online Resources First",
                "Visit help.clover.com for FAQs. Many common issues have documented solutions.",
            ),
            (
                "Use the Clover Dashboard",
                "Log into your merchant dashboard at clover.com for account-specific support options.",
            ),
            (
                "Call During Off-Peak Hours",
                "Try calling early morning (7-8 AM) or late evening (after 7 PM) for shorter wait times.",
            ),
            (
                "Request a Callback",
                "If available, use the callback option instead of waiting on hold.",
            ),
            (
                "Consider a Better Alternative",
                "Frustrated with support? CapClover offers dedicated account managers who actually answer.",
            ),
        ]
    elif any(
        x in keyword_lower for x in ["fee", "charge", "billing", "cancel", "contract"]
    ):
        steps = [
            (
                "Review Your Statement",
                "Log into your dashboard and download recent statements. Identify each charge line by line.",
            ),
            (
                "Document Everything",
                "Screenshot charges and note dates. This documentation is crucial for disputes.",
            ),
            (
                "Request Fee Breakdown",
                "Call billing support and ask for a detailed breakdown of every fee on your account.",
            ),
            (
                "Review Your Contract",
                "Check your original agreement for early termination clauses and fee disclosures.",
            ),
            (
                "Explore Alternatives",
                "Before canceling, have a backup processor ready. CapClover offers transparent pricing with no hidden fees.",
            ),
        ]
    elif any(x in keyword_lower for x in ["down", "outage", "not working today"]):
        steps = [
            (
                "Check Clover Status Page",
                "Visit status.clover.com to see if there's a known outage affecting your region.",
            ),
            (
                "Test Your Internet",
                "Verify your internet is working by testing other devices on the same network.",
            ),
            (
                "Enable Offline Mode",
                "If available, switch to offline mode to continue taking payments during outages.",
            ),
            (
                "Restart Network Equipment",
                "Power cycle your router and modem. Wait 2 minutes before reconnecting.",
            ),
            (
                "Have a Backup Ready",
                "Outages happen. Consider having a secondary payment method like a mobile card reader.",
            ),
        ]
    else:
        # Generic steps
        steps = [
            (
                "Restart Your Device",
                "The classic fix works more often than you'd think. Power off completely, wait 30 seconds, power on.",
            ),
            (
                "Check All Connections",
                "Verify all cables are secure and your internet connection is stable.",
            ),
            (
                "Update Your Software",
                "Outdated software causes many issues. Check for and install any available updates.",
            ),
            (
                "Clear Cache and Data",
                "Go to Settings > Apps > Clover and clear the cache to resolve many common problems.",
            ),
            (
                "Contact Support (or Switch)",
                "If these steps don't help, you may need professional support. CapClover offers responsive help when you need it.",
            ),
        ]

    # Generate HTML for steps
    html = ""
    for i, (title, description) in enumerate(steps, 1):
        html += f"""
            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
            </div>"""

    return html


def generate_faq(keyword: str) -> Tuple[str, str]:
    """Generate FAQ HTML and schema markup."""
    keyword_lower = keyword.lower()

    # Base FAQs that appear on all pages
    faqs = [
        (
            f"How do I fix {keyword}?",
            f"Start by restarting your device and checking your internet connection. Follow our step-by-step troubleshooting guide above. If the issue persists, you may need to contact support or consider switching to a more reliable provider like CapClover.",
        ),
        (
            "Why is Clover support so hard to reach?",
            "Many Clover users report long hold times and difficulty reaching live support. This is often due to high call volumes and limited support staff. CapClover assigns you a dedicated rep with their own direct line - no call centers, no hold music.",
        ),
        (
            "What is CapClover and how is it different?",
            "CapClover is a business funding provider that offers up to $500,000 in funding with transparent pricing and no hidden fees. Every client gets their assigned rep's direct contact info - the number on this page goes straight to a real person, not a queue.",
        ),
        (
            "Can I switch from Clover to another provider?",
            "Yes, you can switch providers. Review your contract for any early termination fees. Many businesses find the switch worthwhile for better support and pricing. Contact CapClover to discuss your transition options.",
        ),
        (
            "How quickly can CapClover approve funding?",
            "CapClover offers same-day funding decisions for qualified businesses. Unlike traditional lenders or Clover's limited options, we streamline the process to get you funds fast.",
        ),
    ]

    # Add keyword-specific FAQ
    if "fee" in keyword_lower or "charge" in keyword_lower:
        faqs.insert(
            0,
            (
                "What are Clover's hidden fees?",
                "Common hidden fees include PCI compliance fees ($9.95-$19.95/month), statement fees, batch fees, and equipment lease charges. Always request a complete fee breakdown from your provider.",
            ),
        )
    elif "error" in keyword_lower or "code" in keyword_lower:
        faqs.insert(
            0,
            (
                "What do Clover error codes mean?",
                "Clover error codes indicate specific issues: 4xx codes are client-side errors, 5xx codes are server issues, and specific codes like 402 indicate declined payments. See our guide above for your specific error.",
            ),
        )

    # Generate HTML
    faq_html = ""
    for question, answer in faqs:
        faq_html += f"""
            <div class="faq-item">
                <div class="faq-question">{question}</div>
                <div class="faq-answer">{answer}</div>
            </div>"""

    # Generate Schema.org JSON-LD
    schema_items = []
    for question, answer in faqs:
        schema_items.append(f'''{{
            "@type": "Question",
            "name": "{question}",
            "acceptedAnswer": {{
                "@type": "Answer",
                "text": "{answer}"
            }}
        }}''')

    faq_schema = ",\n            ".join(schema_items)

    return faq_html, faq_schema


def generate_related_links(
    keyword: str, all_slugs: List[str], current_slug: str
) -> str:
    """Generate related page links."""
    # Filter out current page and select random related pages
    other_slugs = [s for s in all_slugs if s != current_slug]
    related = random.sample(other_slugs, min(6, len(other_slugs)))

    html = ""
    for slug in related:
        # Convert slug back to title
        title = slug.replace("-", " ").title()
        title = title.replace("Pos", "POS").replace("Api", "API")
        html += (
            f'<a href="{slug}.html" class="related-link">{title}</a>\n                '
        )

    return html


def generate_page(
    keyword: str, template: str, data: Dict, all_slugs: List[str], geo: str = None
) -> Tuple[str, str]:
    """Generate a single page from keyword."""
    slug = slugify(keyword)
    if geo:
        slug = f"{slug}-{slugify(geo)}"

    # Get empathy templates
    empathy_templates = data.get("content_templates", {}).get(
        "empathy_openers", ["We understand how frustrating it is when {problem}."]
    )

    # Get company info
    company = data.get("company_info", {})
    phone = company.get("phone", PHONE_NUMBER)
    disclaimer = company.get("disclaimer", "Independent business funding provider.")

    # Generate content
    h1_title = generate_h1_title(keyword, geo)
    empathy_text = generate_empathy_text(keyword, empathy_templates)
    meta_description = generate_meta_description(keyword, geo)
    fix_steps = generate_fix_steps(keyword)
    faq_html, faq_schema = generate_faq(keyword)
    related_links = generate_related_links(keyword, all_slugs, slug)

    # Keywords for meta tag
    keywords = f"{keyword}, clover help, clover support, clover alternative, capclover, business funding"
    if geo:
        keywords = f"{keyword} {geo}, {keywords}"

    # Replace placeholders in template
    page = template
    replacements = {
        "{{page_title}}": h1_title,
        "{{meta_description}}": meta_description,
        "{{keywords}}": keywords,
        "{{slug}}": slug,
        "{{h1_title}}": h1_title,
        "{{empathy_text}}": empathy_text,
        "{{fix_steps}}": fix_steps,
        "{{faq_html}}": faq_html,
        "{{faq_schema}}": faq_schema,
        "{{related_links}}": related_links,
        "{{phone_number}}": phone,
        "{{disclaimer}}": disclaimer,
        "{{year}}": str(CURRENT_YEAR),
    }

    for placeholder, value in replacements.items():
        page = page.replace(placeholder, value)

    return slug, page


def generate_all_keywords(data: Dict) -> List[str]:
    """Extract all keywords from the data structure."""
    keywords = []
    categories = data.get("categories", {})

    for cat_key, category in categories.items():
        # Direct keywords list
        if "keywords" in category:
            keywords.extend(category["keywords"])

        # Hardware failures - generate combinations
        if cat_key == "hardware_failures":
            devices = category.get("devices", [])
            issues = category.get("issues", [])
            actions = category.get("actions", [])

            for device in devices:
                for issue in issues:
                    # Generate "clover mini frozen" style keywords
                    keywords.append(f"{device.lower()} {issue}")
                    # Generate with action: "fix clover mini frozen"
                    if actions:
                        action = random.choice(actions)
                        keywords.append(f"{action} {device.lower()} {issue}")

        # Error codes - generate variations
        if cat_key == "error_codes":
            errors = category.get("errors", [])
            for error in errors:
                code = error.get("code", "")
                desc = error.get("description", "")
                keywords.append(f"clover error {code}")
                keywords.append(f"clover error {code} {desc}")
                keywords.append(f"fix clover error {code}")

    # Remove duplicates while preserving order
    seen = set()
    unique_keywords = []
    for kw in keywords:
        if kw not in seen:
            seen.add(kw)
            unique_keywords.append(kw)

    return unique_keywords


def generate_sitemap(slugs: List[str], base_url: str) -> str:
    """Generate sitemap.xml content."""
    urls = []
    for slug in slugs:
        urls.append(f"""  <url>
    <loc>{base_url}/{slug}.html</loc>
    <lastmod>{datetime.now().strftime("%Y-%m-%d")}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>""")

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{base_url}/</loc>
    <lastmod>{datetime.now().strftime("%Y-%m-%d")}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
{chr(10).join(urls)}
</urlset>"""


def generate_index(slugs: List[str], data: Dict) -> str:
    """Generate index.html hub page."""
    company = data.get("company_info", {})
    phone = company.get("phone", PHONE_NUMBER)

    # Group pages by category
    categories = {
        "Support Issues": [],
        "Device Problems": [],
        "Error Codes": [],
        "Billing & Fees": [],
        "Outages": [],
        "Other": [],
    }

    for slug in slugs:
        slug_lower = slug.lower()
        if any(
            x in slug_lower
            for x in ["support", "customer-service", "contact", "phone", "help"]
        ):
            categories["Support Issues"].append(slug)
        elif any(
            x in slug_lower
            for x in ["mini", "flex", "station", "go", "device", "hardware"]
        ):
            categories["Device Problems"].append(slug)
        elif any(x in slug_lower for x in ["error", "code", "failed"]):
            categories["Error Codes"].append(slug)
        elif any(
            x in slug_lower for x in ["fee", "billing", "charge", "cancel", "contract"]
        ):
            categories["Billing & Fees"].append(slug)
        elif any(x in slug_lower for x in ["down", "outage", "not-working"]):
            categories["Outages"].append(slug)
        else:
            categories["Other"].append(slug)

    # Generate category sections
    sections_html = ""
    for cat_name, cat_slugs in categories.items():
        if cat_slugs:
            links = "\n".join(
                [
                    f'<li><a href="pages/{s}.html">{s.replace("-", " ").title()}</a></li>'
                    for s in sorted(cat_slugs)[:20]
                ]
            )  # Limit to 20 per category for readability
            more_text = (
                f"<li><em>...and {len(cat_slugs) - 20} more</em></li>"
                if len(cat_slugs) > 20
                else ""
            )
            sections_html += f"""
        <div class="category-section">
            <h2>{cat_name} ({len(cat_slugs)} pages)</h2>
            <ul>
                {links}
                {more_text}
            </ul>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Complete guide to fixing Clover POS issues. Troubleshooting help for support problems, device errors, billing issues, and more.">
    <title>Clover POS Help Center - CapClover Support Hub</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f8f9fa;
        }}
        .header {{
            background: linear-gradient(135deg, #1a5f2a 0%, #2d8a3e 100%);
            color: white;
            padding: 40px 20px;
            text-align: center;
        }}
        .header h1 {{ font-size: 2.5rem; margin-bottom: 10px; }}
        .header p {{ font-size: 1.2rem; opacity: 0.9; }}
        .header .phone {{
            display: inline-block;
            margin-top: 20px;
            padding: 15px 30px;
            background: white;
            color: #1a5f2a;
            border-radius: 50px;
            text-decoration: none;
            font-weight: bold;
            font-size: 1.2rem;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 40px 20px; }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}
        .stat {{
            background: white;
            padding: 25px;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        }}
        .stat .number {{ font-size: 2.5rem; color: #1a5f2a; font-weight: bold; }}
        .stat .label {{ color: #666; }}
        .category-section {{
            background: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        }}
        .category-section h2 {{
            color: #1a5f2a;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #e8f5e9;
        }}
        .category-section ul {{
            list-style: none;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 10px;
        }}
        .category-section li a {{
            display: block;
            padding: 10px 15px;
            background: #f8f9fa;
            border-radius: 6px;
            text-decoration: none;
            color: #333;
            transition: background 0.2s;
        }}
        .category-section li a:hover {{ background: #e8f5e9; }}
        .category-section li em {{ color: #666; padding: 10px 15px; display: block; }}
        .footer {{
            background: #333;
            color: #999;
            padding: 30px;
            text-align: center;
            margin-top: 40px;
        }}
    </style>
</head>
<body>
    <header class="header">
        <h1>Clover POS Help Center</h1>
        <p>Troubleshooting guides, fixes, and alternatives for frustrated Clover users</p>
        <p style="margin-top: 10px; font-size: 0.95rem; opacity: 0.85;">Skip the call center - reach your dedicated rep directly</p>
        <a href="tel:{phone}" class="phone">Direct Line: {phone}</a>
    </header>
    
    <div class="container">
        <div class="stats">
            <div class="stat">
                <div class="number">{len(slugs)}</div>
                <div class="label">Help Articles</div>
            </div>
            <div class="stat">
                <div class="number">$500K</div>
                <div class="label">Max Funding</div>
            </div>
            <div class="stat">
                <div class="number">24/7</div>
                <div class="label">Support Available</div>
            </div>
            <div class="stat">
                <div class="number">Same Day</div>
                <div class="label">Decisions</div>
            </div>
        </div>
        
        {sections_html}
    </div>
    
    <footer class="footer">
        <p>&copy; {CURRENT_YEAR} CapClover. All rights reserved.</p>
        <p style="margin-top: 10px; font-size: 0.85rem;">
            CapClover is not affiliated with Clover Network, LLC or Fiserv.
        </p>
    </footer>
</body>
</html>"""


def main():
    """Main execution function."""
    print("=" * 60)
    print("CloverSEO Page Generator")
    print("=" * 60)

    # Load data
    print("\n[1/6] Loading keyword database...")
    data = load_keywords()

    print("[2/6] Loading HTML template...")
    template = load_template()

    # Generate all keywords
    print("[3/6] Generating keyword list...")
    keywords = generate_all_keywords(data)
    print(f"       Found {len(keywords)} unique keywords")

    # Pre-generate all slugs for related links
    all_slugs = [slugify(kw) for kw in keywords]

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate pages
    print(f"[4/6] Generating {len(keywords)} pages...")
    generated_slugs = []

    for i, keyword in enumerate(keywords, 1):
        try:
            slug, page_content = generate_page(keyword, template, data, all_slugs)

            # Write page file
            output_path = OUTPUT_DIR / f"{slug}.html"
            with open(output_path, "w") as f:
                f.write(page_content)

            generated_slugs.append(slug)

            if i % 50 == 0:
                print(f"       Generated {i}/{len(keywords)} pages...")

        except Exception as e:
            print(f"       Error generating page for '{keyword}': {e}")

    print(f"       Successfully generated {len(generated_slugs)} pages")

    # Generate sitemap
    print("[5/6] Generating sitemap.xml...")
    sitemap = generate_sitemap(generated_slugs, BASE_URL)
    with open(SITEMAP_FILE, "w") as f:
        f.write(sitemap)

    # Generate index
    print("[6/6] Generating index.html...")
    index = generate_index(generated_slugs, data)
    with open(INDEX_FILE, "w") as f:
        f.write(index)

    print("\n" + "=" * 60)
    print("GENERATION COMPLETE!")
    print("=" * 60)
    print(f"\nPages generated: {len(generated_slugs)}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Sitemap: {SITEMAP_FILE}")
    print(f"Index: {INDEX_FILE}")
    print("\nNext steps:")
    print("1. Review generated pages in the 'pages/' directory")
    print("2. Upload to capclover.com/help/")
    print("3. Submit sitemap.xml to Google Search Console")


if __name__ == "__main__":
    main()
