#!/usr/bin/env python3
"""
Clover Capital Page Generator
Generates 2,500 SEO landing pages targeting "Clover Capital" keywords.
Uses 25 parallel workers, each generating 100 pages.
"""

import json
import os
import re
import random
import sys
import time
import hashlib
import multiprocessing
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
from concurrent.futures import ProcessPoolExecutor, as_completed

# Configuration
BASE_DIR = Path(__file__).parent.parent
KEYWORDS_FILE = BASE_DIR / "data" / "clover_capital_keywords.json"
TEMPLATE_FILE = BASE_DIR / "templates" / "clover_capital_template.html"
OUTPUT_DIR = BASE_DIR / "clover_capital_pages"
SITEMAP_FILE = BASE_DIR / "clover_capital_sitemap.xml"
INDEX_FILE = BASE_DIR / "clover_capital_index.html"
BASE_URL = "https://capclover.com/funding"

PHONE_NUMBER = "(971) 408-0163"
CURRENT_YEAR = datetime.now().year

# Number of parallel workers and pages per worker
NUM_WORKERS = 25
PAGES_PER_WORKER = 100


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


def generate_all_keywords(data: Dict) -> List[str]:
    """Generate all keyword variations including geo and industry combinations."""
    keywords = []
    categories = data.get("categories", {})
    geo = data.get("geo_modifiers", {})
    industries = data.get("industries", [])
    cities = geo.get("major_cities", [])
    states = geo.get("states", [])

    # Base keywords from categories
    for cat_key, category in categories.items():
        if "keywords" in category:
            keywords.extend(category["keywords"])

    # Add geo variations
    base_phrases = [
        "clover capital",
        "clover capital funding",
        "clover capital loan",
        "clover capital reviews",
        "clover capital complaints",
        "clover capital alternative",
    ]

    for city in cities:
        for phrase in base_phrases[:3]:  # Limit combinations
            keywords.append(f"{phrase} {city}")

    for state in states:
        for phrase in base_phrases[:2]:
            keywords.append(f"{phrase} {state}")

    # Add industry variations
    for industry in industries:
        keywords.append(f"clover capital for {industry}")
        keywords.append(f"clover capital {industry} funding")
        keywords.append(f"clover capital {industry} loan")
        keywords.append(f"business funding for {industry}")
        keywords.append(f"merchant cash advance {industry}")

    # Add comparison keywords
    competitors = [
        "ondeck",
        "kabbage",
        "bluevine",
        "fundbox",
        "lendio",
        "square capital",
        "paypal working capital",
        "shopify capital",
        "amazon lending",
        "stripe capital",
        "credibly",
        "fora financial",
    ]

    for comp in competitors:
        keywords.append(f"clover capital vs {comp}")
        keywords.append(f"{comp} vs clover capital")
        keywords.append(f"clover capital or {comp}")

    # Add question keywords
    questions = [
        "is clover capital legit",
        "is clover capital a scam",
        "is clover capital worth it",
        "how does clover capital work",
        "how to apply for clover capital",
        "how to cancel clover capital",
        "how long does clover capital take",
        "what is clover capital",
        "who owns clover capital",
        "why was i denied by clover capital",
        "can i refinance clover capital",
        "does clover capital report to credit",
        "does clover capital do hard pull",
        "when does clover capital withdraw payments",
    ]
    keywords.extend(questions)

    # Add long-tail variations
    long_tail = [
        "clover capital denied what now",
        "clover capital taking too much money",
        "clover capital ruined my business",
        "clover capital wont stop calling",
        "clover capital harassing me",
        "clover capital payment too high",
        "clover capital destroying my business",
        "get out of clover capital loan",
        "stuck with clover capital",
        "clover capital nightmare",
        "clover capital horror story",
        "clover capital help needed",
        "clover capital emergency",
        "clover capital problem solved",
        "escape clover capital",
        "better than clover capital 2024",
        "clover capital alternative 2025",
        "cheapest alternative to clover capital",
        "fastest alternative to clover capital",
        "easiest alternative to clover capital",
    ]
    keywords.extend(long_tail)

    # Remove duplicates while preserving order
    seen = set()
    unique_keywords = []
    for kw in keywords:
        kw_normalized = kw.lower().strip()
        if kw_normalized not in seen:
            seen.add(kw_normalized)
            unique_keywords.append(kw)

    return unique_keywords


def generate_h1_title(keyword: str) -> str:
    """Generate H1 title from keyword."""
    title = keyword.title()
    # Fix common terms
    title = title.replace("Clover Capital", "Clover Capital")
    title = title.replace(" Vs ", " vs ")
    title = title.replace(" Or ", " or ")

    # Add suffix if not a question
    if not any(
        q in keyword.lower()
        for q in ["how", "what", "why", "when", "is ", "can ", "does "]
    ):
        if "alternative" not in keyword.lower() and "vs" not in keyword.lower():
            title = f"{title}: Complete Guide"

    return title


def generate_meta_description(keyword: str) -> str:
    """Generate SEO meta description."""
    keyword_lower = keyword.lower()

    if "denied" in keyword_lower or "rejected" in keyword_lower:
        return f"Were you denied by Clover Capital? Learn why applications get rejected and discover better funding options with CapClover - up to $500K with same-day decisions."[
            :160
        ]
    elif "alternative" in keyword_lower or "vs" in keyword_lower:
        return f"Looking for a {keyword}? CapClover offers up to $500K in business funding with transparent pricing, faster approvals, and dedicated support."[
            :160
        ]
    elif "cancel" in keyword_lower or "stop" in keyword_lower:
        return f"Need help with {keyword}? Learn your options and discover better funding alternatives with CapClover - transparent terms and responsive support."[
            :160
        ]
    elif "fee" in keyword_lower or "rate" in keyword_lower or "cost" in keyword_lower:
        return f"Concerned about {keyword}? Compare Clover Capital fees to CapClover's transparent pricing. Get up to $500K with no hidden charges."[
            :160
        ]
    else:
        return f"Experiencing issues with {keyword}? Get help now and discover why businesses are switching to CapClover for better funding up to $500K."[
            :160
        ]


def generate_empathy_text(keyword: str, templates: List[str]) -> str:
    """Generate empathy opener text."""
    template = random.choice(templates)
    problem = keyword.replace("clover capital ", "").replace("Clover Capital ", "")
    return template.replace("{problem}", problem)


def generate_fix_steps(keyword: str) -> str:
    """Generate content steps based on keyword category."""
    keyword_lower = keyword.lower()

    if any(
        x in keyword_lower for x in ["denied", "rejected", "declined", "not approved"]
    ):
        steps = [
            (
                "Understand Why You Were Denied",
                "Common reasons include low credit score, insufficient revenue, time in business under 6 months, or too many recent inquiries. Request the specific reason from Clover Capital.",
            ),
            (
                "Check Your Credit Report",
                "Get free copies from annualcreditreport.com. Look for errors that might be hurting your score and dispute any inaccuracies.",
            ),
            (
                "Gather Updated Financials",
                "Prepare recent bank statements, tax returns, and profit/loss statements. Strong financials can overcome other weaknesses.",
            ),
            (
                "Consider Alternative Lenders",
                "CapClover works with businesses that traditional lenders reject. We look at your whole business picture, not just credit scores.",
            ),
            (
                "Apply With CapClover Today",
                "Get a same-day decision with funding up to $500,000. Call (971) 408-0163 to speak with a dedicated rep - not a call center.",
            ),
        ]
    elif any(
        x in keyword_lower for x in ["fee", "rate", "cost", "expensive", "overcharged"]
    ):
        steps = [
            (
                "Review Your Current Agreement",
                "Look for the factor rate, not APR. A 1.3 factor rate on $50,000 means you repay $65,000. Calculate your true cost.",
            ),
            (
                "Identify All Hidden Fees",
                "Check for origination fees, processing fees, ACH fees, late fees, and prepayment penalties. These add up quickly.",
            ),
            (
                "Calculate Your Effective Rate",
                "Convert the factor rate to APR for true comparison. A 6-month term with 1.3 factor = roughly 60% APR.",
            ),
            (
                "Compare With CapClover",
                "We provide clear, upfront pricing with no hidden fees. Know exactly what you'll pay before you sign.",
            ),
            (
                "Get a Free Quote",
                "Call (971) 408-0163 for a no-obligation quote. See how much you could save with transparent pricing.",
            ),
        ]
    elif any(
        x in keyword_lower for x in ["cancel", "stop", "get out", "escape", "stuck"]
    ):
        steps = [
            (
                "Review Your Contract Terms",
                "Check for early payoff options and any prepayment penalties. Some contracts allow early payoff with a discount.",
            ),
            (
                "Calculate Your Payoff Amount",
                "Contact Clover Capital to get your exact payoff balance. This may be different from your remaining balance.",
            ),
            (
                "Document All Communications",
                "Keep records of every call, email, and letter. Note dates, times, and what was discussed.",
            ),
            (
                "Know Your Rights",
                "Merchant cash advances aren't technically loans, so different rules apply. Consult with a business attorney if needed.",
            ),
            (
                "Consider Refinancing",
                "CapClover may be able to help you refinance into better terms. Call (971) 408-0163 to discuss your options.",
            ),
        ]
    elif any(
        x in keyword_lower for x in ["alternative", "vs", "better", "instead", "switch"]
    ):
        steps = [
            (
                "Compare Funding Amounts",
                "Clover Capital typically offers limited amounts tied to card sales. CapClover offers up to $500,000 based on overall business health.",
            ),
            (
                "Compare Approval Speed",
                "While Clover Capital can take days, CapClover provides same-day decisions for qualified businesses.",
            ),
            (
                "Compare Customer Support",
                "Frustrated with hold times? CapClover assigns you a dedicated rep with their own direct phone line.",
            ),
            (
                "Compare Total Cost",
                "Look beyond the factor rate. Consider all fees, term length, and payment flexibility.",
            ),
            (
                "Make the Switch",
                "Call (971) 408-0163 to see if you qualify. Many businesses save money by switching to CapClover.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["support", "contact", "phone", "help", "customer service"]
    ):
        steps = [
            (
                "Try Multiple Contact Methods",
                "If phone wait times are long, try email or their online portal. Document your attempts.",
            ),
            (
                "Be Prepared Before Calling",
                "Have your account number, recent statements, and specific questions ready to save time.",
            ),
            (
                "Escalate If Needed",
                "Ask for a supervisor if the first rep can't help. Request a case number for tracking.",
            ),
            (
                "Consider Your Alternatives",
                "If support continues to frustrate you, it may be time to consider other funding partners.",
            ),
            (
                "Experience Better Support",
                "CapClover clients get their rep's direct line. Call (971) 408-0163 and talk to a real person immediately.",
            ),
        ]
    else:
        # Generic steps
        steps = [
            (
                "Understand Your Current Situation",
                "Review your Clover Capital account, payment history, and any outstanding balance. Knowledge is power.",
            ),
            (
                "Document Everything",
                "Keep records of all agreements, payments, and communications. You may need this later.",
            ),
            (
                "Know Your Options",
                "Whether you want to pay off early, refinance, or switch providers, you have choices.",
            ),
            (
                "Research Alternatives",
                "Compare rates, terms, and reviews from multiple funding providers before making decisions.",
            ),
            (
                "Talk to CapClover",
                "Get a free consultation at (971) 408-0163. We'll help you understand all your options with no pressure.",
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

    faqs = [
        (
            f"What should I do about {keyword}?",
            f"Start by reviewing your current agreement and understanding your options. Many businesses facing {keyword.replace('clover capital ', '')} issues find that switching to CapClover provides better terms and support.",
        ),
        (
            "Is CapClover better than Clover Capital?",
            "CapClover offers up to $500,000 in funding with transparent pricing, same-day decisions, and dedicated personal support. Every client gets their rep's direct phone number - no call centers or long hold times.",
        ),
        (
            "How fast can I get funded through CapClover?",
            "Qualified businesses can receive same-day approval decisions and funding within 24-48 hours. Call (971) 408-0163 to start the process.",
        ),
        (
            "What are the requirements for CapClover funding?",
            "Generally, we look for businesses with at least 6 months in operation and $10,000+ monthly revenue. However, we evaluate each application individually and consider your full business picture.",
        ),
        (
            "Can CapClover help me refinance my Clover Capital loan?",
            "Yes, many businesses use CapClover funding to pay off their Clover Capital balance and switch to better terms. Contact us to discuss your specific situation.",
        ),
    ]

    # Add keyword-specific FAQ
    if "denied" in keyword_lower:
        faqs.insert(
            0,
            (
                "Why was I denied by Clover Capital?",
                "Common denial reasons include credit issues, insufficient revenue, short time in business, or recent funding history. CapClover uses different criteria and may approve businesses that Clover Capital rejected.",
            ),
        )
    elif "cancel" in keyword_lower:
        faqs.insert(
            0,
            (
                "How do I cancel my Clover Capital agreement?",
                "Review your contract for payoff terms. You may be able to pay off early, though some contracts have prepayment penalties. Contact Clover Capital for your exact payoff amount.",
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
        # Escape quotes for JSON
        q_escaped = question.replace('"', '\\"')
        a_escaped = answer.replace('"', '\\"')
        schema_items.append(f'''{{
            "@type": "Question",
            "name": "{q_escaped}",
            "acceptedAnswer": {{
                "@type": "Answer",
                "text": "{a_escaped}"
            }}
        }}''')

    faq_schema = ",\n            ".join(schema_items)

    return faq_html, faq_schema


def generate_related_links(
    keyword: str, all_slugs: List[str], current_slug: str
) -> str:
    """Generate related page links."""
    other_slugs = [s for s in all_slugs if s != current_slug]
    related = random.sample(other_slugs, min(6, len(other_slugs)))

    html = ""
    for slug in related:
        title = slug.replace("-", " ").title()
        title = title.replace("Clover Capital", "Clover Capital").replace(
            " Vs ", " vs "
        )
        html += (
            f'<a href="{slug}.html" class="related-link">{title}</a>\n                '
        )

    return html


def generate_page(
    keyword: str, template: str, data: Dict, all_slugs: List[str]
) -> Tuple[str, str]:
    """Generate a single page from keyword."""
    slug = slugify(keyword)

    empathy_templates = data.get("content_templates", {}).get(
        "empathy_openers", ["We understand how frustrating it is when {problem}."]
    )

    company = data.get("company_info", {})
    phone = company.get("phone", PHONE_NUMBER)
    disclaimer = company.get("disclaimer", "Independent business funding provider.")

    h1_title = generate_h1_title(keyword)
    empathy_text = generate_empathy_text(keyword, empathy_templates)
    meta_description = generate_meta_description(keyword)
    fix_steps = generate_fix_steps(keyword)
    faq_html, faq_schema = generate_faq(keyword)
    related_links = generate_related_links(keyword, all_slugs, slug)

    keywords_meta = f"{keyword}, clover capital help, business funding, capclover, merchant cash advance alternative"

    page = template
    replacements = {
        "{{page_title}}": h1_title,
        "{{meta_description}}": meta_description,
        "{{keywords}}": keywords_meta,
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


def worker_generate_pages(
    args: Tuple[int, List[str], str, Dict, List[str]],
) -> List[str]:
    """Worker function to generate pages in parallel."""
    worker_id, keywords_batch, template, data, all_slugs = args
    generated = []

    for keyword in keywords_batch:
        try:
            slug, page_content = generate_page(keyword, template, data, all_slugs)
            output_path = OUTPUT_DIR / f"{slug}.html"
            with open(output_path, "w") as f:
                f.write(page_content)
            generated.append(slug)
        except Exception as e:
            print(f"  Worker {worker_id}: Error generating '{keyword}': {e}")

    return generated


def generate_sitemap(slugs: List[str]) -> str:
    """Generate sitemap.xml content."""
    urls = []
    for slug in slugs:
        urls.append(f"""  <url>
    <loc>{BASE_URL}/pages/{slug}.html</loc>
    <lastmod>{datetime.now().strftime("%Y-%m-%d")}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>""")

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{BASE_URL}/</loc>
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
        "Funding Problems": [],
        "Fees & Billing": [],
        "Cancellation": [],
        "Alternatives": [],
        "Location Pages": [],
        "Industry Pages": [],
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
            for x in ["denied", "rejected", "loan", "funding", "application"]
        ):
            categories["Funding Problems"].append(slug)
        elif any(
            x in slug_lower
            for x in ["fee", "rate", "cost", "price", "payment", "billing"]
        ):
            categories["Fees & Billing"].append(slug)
        elif any(
            x in slug_lower for x in ["cancel", "stop", "escape", "get-out", "stuck"]
        ):
            categories["Cancellation"].append(slug)
        elif any(
            x in slug_lower
            for x in ["alternative", "vs", "better", "instead", "switch", "compare"]
        ):
            categories["Alternatives"].append(slug)
        elif any(
            city.lower().replace(" ", "-") in slug_lower
            for city in data.get("geo_modifiers", {}).get("major_cities", [])
        ):
            categories["Location Pages"].append(slug)
        elif any(
            ind.lower().replace(" ", "-") in slug_lower
            for ind in data.get("industries", [])
        ):
            categories["Industry Pages"].append(slug)
        else:
            categories["Other"].append(slug)

    sections_html = ""
    for cat_name, cat_slugs in categories.items():
        if cat_slugs:
            links = "\n".join(
                [
                    f'<li><a href="pages/{s}.html">{s.replace("-", " ").title()}</a></li>'
                    for s in sorted(cat_slugs)[:30]
                ]
            )
            more_text = (
                f"<li><em>...and {len(cat_slugs) - 30} more</em></li>"
                if len(cat_slugs) > 30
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
    <meta name="description" content="Complete guide to Clover Capital issues and alternatives. {len(slugs)} help articles.">
    <title>Clover Capital Help Center - {len(slugs)} Guides | CapClover</title>
    <link rel="canonical" href="https://www.capclover.com/funding/">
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
        <h1>Clover Capital Help Center</h1>
        <p>Guides, alternatives, and solutions for Clover Capital customers</p>
        <p style="margin-top: 10px; font-size: 0.95rem; opacity: 0.85;">Looking for better funding? Talk to a real person</p>
        <a href="tel:{phone}" class="phone">Call: {phone}</a>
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
                <div class="number">Same Day</div>
                <div class="label">Decisions</div>
            </div>
            <div class="stat">
                <div class="number">Direct Line</div>
                <div class="label">No Hold Times</div>
            </div>
        </div>
        
        {sections_html}
    </div>
    
    <footer class="footer">
        <p>&copy; {CURRENT_YEAR} CapClover. All rights reserved.</p>
        <p style="margin-top: 10px; font-size: 0.85rem;">
            CapClover is not affiliated with Clover Capital or any of its subsidiaries.
        </p>
    </footer>
</body>
</html>"""


def main():
    """Main execution function with parallel processing."""
    start_time = time.time()

    print("=" * 70)
    print("CLOVER CAPITAL PAGE GENERATOR - PARALLEL EDITION")
    print(
        f"Target: {NUM_WORKERS} workers × {PAGES_PER_WORKER} pages = {NUM_WORKERS * PAGES_PER_WORKER} pages"
    )
    print("=" * 70)

    # Load data
    print("\n[1/6] Loading keyword database...")
    data = load_keywords()

    print("[2/6] Loading HTML template...")
    template = load_template()

    # Generate all keywords
    print("[3/6] Generating keyword list...")
    all_keywords = generate_all_keywords(data)
    print(f"       Generated {len(all_keywords)} unique keywords")

    # Limit to target number
    target_pages = NUM_WORKERS * PAGES_PER_WORKER
    if len(all_keywords) > target_pages:
        all_keywords = all_keywords[:target_pages]
        print(f"       Limited to {target_pages} pages")
    elif len(all_keywords) < target_pages:
        print(f"       Note: Only {len(all_keywords)} keywords available")

    # Pre-generate all slugs for related links
    all_slugs = [slugify(kw) for kw in all_keywords]

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Split keywords into batches for workers
    batch_size = len(all_keywords) // NUM_WORKERS
    batches = []
    for i in range(NUM_WORKERS):
        start_idx = i * batch_size
        end_idx = start_idx + batch_size if i < NUM_WORKERS - 1 else len(all_keywords)
        batches.append(all_keywords[start_idx:end_idx])

    # Prepare worker arguments
    worker_args = [
        (i, batch, template, data, all_slugs) for i, batch in enumerate(batches)
    ]

    # Generate pages in parallel
    print(f"\n[4/6] Generating pages with {NUM_WORKERS} parallel workers...")
    all_generated = []

    with ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {
            executor.submit(worker_generate_pages, args): args[0]
            for args in worker_args
        }

        for future in as_completed(futures):
            worker_id = futures[future]
            try:
                generated = future.result()
                all_generated.extend(generated)
                print(
                    f"       Worker {worker_id + 1}/{NUM_WORKERS} completed: {len(generated)} pages"
                )
            except Exception as e:
                print(f"       Worker {worker_id + 1} failed: {e}")

    print(f"\n       Total pages generated: {len(all_generated)}")

    # Generate sitemap
    print("[5/6] Generating sitemap.xml...")
    sitemap = generate_sitemap(all_generated)
    with open(SITEMAP_FILE, "w") as f:
        f.write(sitemap)

    # Generate index
    print("[6/6] Generating index.html...")
    index = generate_index(all_generated, data)
    with open(INDEX_FILE, "w") as f:
        f.write(index)

    elapsed = time.time() - start_time

    print("\n" + "=" * 70)
    print("GENERATION COMPLETE!")
    print("=" * 70)
    print(f"\nPages generated: {len(all_generated)}")
    print(f"Time elapsed: {elapsed:.1f} seconds")
    print(f"Speed: {len(all_generated) / elapsed:.1f} pages/second")
    print(f"\nOutput directory: {OUTPUT_DIR}")
    print(f"Sitemap: {SITEMAP_FILE}")
    print(f"Index: {INDEX_FILE}")
    print("\nNext steps:")
    print("1. Review generated pages in 'clover_capital_pages/' directory")
    print("2. Upload to capclover.com/funding/")
    print("3. Submit sitemap to Google Search Console")


if __name__ == "__main__":
    main()
