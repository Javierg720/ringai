#!/usr/bin/env python3
"""
Clover Capital Page Generator - EXPANDED EDITION
Generates 2,500+ SEO landing pages targeting "Clover Capital" keywords.
Uses 25 parallel workers for maximum speed.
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

# Number of parallel workers
NUM_WORKERS = 25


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
    """Generate massive keyword list with all variations."""
    keywords = set()
    geo = data.get("geo_modifiers", {})
    industries = data.get("industries", [])
    cities = geo.get("major_cities", [])
    states = geo.get("states", [])

    # =====================
    # BASE KEYWORDS
    # =====================
    base_keywords = [
        # Core support keywords
        "clover capital customer service",
        "clover capital phone number",
        "clover capital support",
        "clover capital contact",
        "clover capital help",
        "clover capital hotline",
        "clover capital call",
        "clover capital email",
        "clover capital chat",
        "clover capital representative",
        # Funding issues
        "clover capital loan",
        "clover capital funding",
        "clover capital application",
        "clover capital denied",
        "clover capital rejected",
        "clover capital declined",
        "clover capital approval",
        "clover capital requirements",
        "clover capital eligibility",
        "clover capital qualification",
        # Fee/billing keywords
        "clover capital fees",
        "clover capital rates",
        "clover capital cost",
        "clover capital interest",
        "clover capital factor rate",
        "clover capital payment",
        "clover capital daily payment",
        "clover capital weekly payment",
        "clover capital hidden fees",
        "clover capital overcharged",
        # Cancellation keywords
        "cancel clover capital",
        "clover capital cancellation",
        "stop clover capital",
        "clover capital payoff",
        "clover capital early payoff",
        "clover capital balance",
        "clover capital settlement",
        "clover capital buyout",
        "get out of clover capital",
        "escape clover capital",
        # Review/complaint keywords
        "clover capital reviews",
        "clover capital complaints",
        "clover capital scam",
        "clover capital ripoff",
        "clover capital lawsuit",
        "clover capital bbb",
        "clover capital legit",
        "clover capital fraud",
        "clover capital predatory",
        "clover capital nightmare",
        # Alternative keywords
        "clover capital alternative",
        "clover capital competitor",
        "better than clover capital",
        "instead of clover capital",
        "switch from clover capital",
        "clover capital replacement",
    ]

    keywords.update(base_keywords)

    # =====================
    # QUESTION KEYWORDS
    # =====================
    questions = [
        "is clover capital legit",
        "is clover capital a scam",
        "is clover capital worth it",
        "is clover capital safe",
        "is clover capital good",
        "is clover capital trustworthy",
        "how does clover capital work",
        "how to apply for clover capital",
        "how to cancel clover capital",
        "how to pay off clover capital early",
        "how long does clover capital take",
        "how much does clover capital charge",
        "how to get approved by clover capital",
        "how to escape clover capital",
        "how to stop clover capital payments",
        "what is clover capital",
        "what is clover capital factor rate",
        "what is clover capital interest rate",
        "what are clover capital fees",
        "what happens if i stop paying clover capital",
        "why was i denied by clover capital",
        "why is clover capital taking so much",
        "why is clover capital so expensive",
        "when does clover capital withdraw",
        "when is clover capital payment due",
        "where is clover capital located",
        "who owns clover capital",
        "can i refinance clover capital",
        "can i cancel clover capital",
        "can i sue clover capital",
        "can clover capital sue me",
        "does clover capital report to credit",
        "does clover capital do hard pull",
        "does clover capital check credit",
        "should i use clover capital",
    ]
    keywords.update(questions)

    # =====================
    # PROBLEM KEYWORDS
    # =====================
    problems = [
        "clover capital taking too much money",
        "clover capital ruined my business",
        "clover capital destroying my credit",
        "clover capital wont stop calling",
        "clover capital harassing me",
        "clover capital payment too high",
        "clover capital double charged me",
        "clover capital wrong amount",
        "clover capital unauthorized withdrawal",
        "clover capital ach failed",
        "clover capital payment returned",
        "clover capital nsf fee",
        "clover capital late payment",
        "clover capital missed payment",
        "clover capital collections",
        "clover capital debt collector",
        "clover capital garnishment",
        "clover capital lawsuit threat",
        "clover capital legal action",
        "stuck with clover capital",
        "trapped by clover capital",
        "clover capital help needed",
        "clover capital emergency",
        "clover capital urgent help",
        "clover capital crisis",
    ]
    keywords.update(problems)

    # =====================
    # COMPARISON KEYWORDS
    # =====================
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
        "national funding",
        "can capital",
        "rapid finance",
        "headway capital",
        "forward financing",
        "bizfund",
        "lendify",
        "clearco",
        "pipe",
        "capchase",
        "wayflyer",
        "kickfurther",
        "libertas funding",
    ]

    for comp in competitors:
        keywords.add(f"clover capital vs {comp}")
        keywords.add(f"{comp} vs clover capital")
        keywords.add(f"clover capital or {comp}")
        keywords.add(f"{comp} alternative to clover capital")
        keywords.add(f"switch from clover capital to {comp}")

    # =====================
    # CITY KEYWORDS
    # =====================
    city_templates = [
        "clover capital {city}",
        "clover capital reviews {city}",
        "clover capital {city} reviews",
        "clover capital alternative {city}",
        "clover capital customer service {city}",
        "business funding {city}",
        "merchant cash advance {city}",
        "small business loan {city}",
    ]

    for city in cities:
        for template in city_templates:
            keywords.add(template.format(city=city.lower()))

    # =====================
    # STATE KEYWORDS
    # =====================
    state_templates = [
        "clover capital {state}",
        "clover capital reviews {state}",
        "clover capital {state} complaints",
        "clover capital alternative {state}",
        "business funding {state}",
        "merchant cash advance {state}",
    ]

    for state in states:
        for template in state_templates:
            keywords.add(template.format(state=state.lower()))

    # =====================
    # INDUSTRY KEYWORDS
    # =====================
    industry_templates = [
        "clover capital for {industry}",
        "clover capital {industry} funding",
        "clover capital {industry} loan",
        "clover capital {industry} reviews",
        "business funding for {industry}",
        "merchant cash advance for {industry}",
        "{industry} business loan",
        "{industry} working capital",
        "best funding for {industry}",
        "{industry} financing options",
    ]

    for industry in industries:
        for template in industry_templates:
            keywords.add(template.format(industry=industry.lower()))

    # =====================
    # YEAR KEYWORDS
    # =====================
    years = ["2024", "2025"]
    year_keywords = [
        "clover capital reviews {year}",
        "clover capital {year}",
        "clover capital alternative {year}",
        "best clover capital alternative {year}",
        "clover capital complaints {year}",
        "is clover capital good {year}",
    ]

    for year in years:
        for template in year_keywords:
            keywords.add(template.format(year=year))

    # =====================
    # AMOUNT KEYWORDS
    # =====================
    amounts = ["5000", "10000", "25000", "50000", "100000", "250000", "500000"]
    amount_words = ["5k", "10k", "25k", "50k", "100k", "250k", "500k"]

    for amt, word in zip(amounts, amount_words):
        keywords.add(f"clover capital {word} loan")
        keywords.add(f"clover capital {word} funding")
        keywords.add(f"business loan {word}")
        keywords.add(f"merchant cash advance {word}")

    # =====================
    # ACTION KEYWORDS
    # =====================
    actions = ["apply", "get", "find", "compare", "review", "check"]
    for action in actions:
        keywords.add(f"{action} clover capital")
        keywords.add(f"{action} clover capital alternative")
        keywords.add(f"{action} business funding")

    # =====================
    # URGENCY KEYWORDS
    # =====================
    urgency = [
        "clover capital same day",
        "clover capital fast approval",
        "clover capital quick funding",
        "clover capital instant",
        "clover capital urgent",
        "clover capital emergency funding",
        "need money fast clover capital",
        "quick alternative to clover capital",
        "fast business loan alternative",
    ]
    keywords.update(urgency)

    # =====================
    # LONG-TAIL KEYWORDS
    # =====================
    long_tail = [
        "why is clover capital withdrawing more than agreed",
        "clover capital took money without permission",
        "clover capital charged me twice",
        "how to dispute clover capital charges",
        "how to file complaint against clover capital",
        "clover capital not responding to calls",
        "clover capital customer service nightmare",
        "clover capital worst customer service",
        "clover capital support not helpful",
        "clover capital lied to me",
        "clover capital misleading terms",
        "clover capital hidden terms",
        "clover capital fine print",
        "clover capital contract review",
        "lawyer for clover capital dispute",
        "attorney for clover capital",
        "clover capital class action",
        "join clover capital lawsuit",
        "clover capital merchant cash advance problems",
        "clover capital mca issues",
        "clover capital revenue based financing",
        "clover capital factoring problems",
        "clover capital destroying small business",
        "clover capital killing my business",
        "clover capital bleeding me dry",
        "clover capital taking all my money",
        "clover capital leaving me broke",
        "how to survive clover capital",
        "clover capital survival guide",
        "clover capital exit strategy",
        "best way to pay off clover capital",
        "cheapest way to escape clover capital",
        "refinance clover capital debt",
        "consolidate clover capital loan",
        "clover capital debt relief",
        "clover capital debt help",
        "clover capital restructuring",
        "negotiate with clover capital",
        "clover capital settlement offer",
        "clover capital reduced payoff",
    ]
    keywords.update(long_tail)

    return list(keywords)


def generate_h1_title(keyword: str) -> str:
    """Generate H1 title from keyword."""
    title = keyword.title()
    title = title.replace("Clover Capital", "Clover Capital")
    title = title.replace(" Vs ", " vs ")
    title = title.replace(" Or ", " or ")
    title = title.replace("Mca", "MCA")
    title = title.replace("Bbb", "BBB")
    title = title.replace("Ach", "ACH")
    title = title.replace("Nsf", "NSF")

    if not any(
        q in keyword.lower()
        for q in ["how", "what", "why", "when", "is ", "can ", "does ", "should"]
    ):
        if "alternative" not in keyword.lower() and "vs" not in keyword.lower():
            title = f"{title}: Complete Guide"

    return title


def generate_meta_description(keyword: str) -> str:
    """Generate SEO meta description."""
    keyword_lower = keyword.lower()

    if any(x in keyword_lower for x in ["denied", "rejected", "declined"]):
        return f"Were you denied by Clover Capital? Learn why and discover better funding options with CapClover - up to $500K, same-day decisions, real support."[
            :160
        ]
    elif any(
        x in keyword_lower for x in ["alternative", "vs", "or ", "switch", "better"]
    ):
        return f"Looking for {keyword}? CapClover offers up to $500K funding with transparent pricing, fast approvals, and a dedicated rep who answers the phone."[
            :160
        ]
    elif any(
        x in keyword_lower for x in ["cancel", "stop", "escape", "get out", "payoff"]
    ):
        return f"Need help with {keyword}? Get your options and find better funding at CapClover - transparent terms, responsive support, up to $500K."[
            :160
        ]
    elif any(
        x in keyword_lower for x in ["fee", "rate", "cost", "charge", "expensive"]
    ):
        return f"Concerned about {keyword}? Compare to CapClover's transparent pricing. Up to $500K funding with no hidden fees."[
            :160
        ]
    elif any(
        x in keyword_lower for x in ["scam", "fraud", "ripoff", "lawsuit", "complaint"]
    ):
        return f"Researching {keyword}? Get the facts and discover why businesses choose CapClover for transparent, reliable funding up to $500K."[
            :160
        ]
    else:
        return f"Dealing with {keyword}? CapClover offers better funding up to $500K with dedicated support, same-day decisions, and transparent terms."[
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
                "Common reasons include low credit, insufficient revenue, short time in business, or recent inquiries. Request the specific reason from Clover Capital.",
            ),
            (
                "Check Your Credit Report",
                "Get free copies from annualcreditreport.com. Dispute any errors that might be hurting your score.",
            ),
            (
                "Gather Updated Financials",
                "Prepare recent bank statements, tax returns, and P&L statements. Strong financials can overcome other issues.",
            ),
            (
                "Consider Alternative Lenders",
                "CapClover evaluates your whole business, not just credit scores. Many rejected by Clover Capital get approved with us.",
            ),
            (
                "Apply With CapClover Today",
                "Same-day decisions, funding up to $500,000. Call (971) 408-0163 to speak with a real person - not a call center.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["fee", "rate", "cost", "expensive", "overcharged", "payment too high"]
    ):
        steps = [
            (
                "Review Your Agreement",
                "Look for the factor rate (not APR). A 1.3 factor on $50K means you repay $65K. Calculate your true cost.",
            ),
            (
                "Identify Hidden Fees",
                "Check for origination, processing, ACH, late, and prepayment fees. These add up fast.",
            ),
            (
                "Calculate Effective Rate",
                "Convert factor rate to APR. A 6-month term at 1.3 factor ≈ 60% APR. Know what you're really paying.",
            ),
            (
                "Compare With CapClover",
                "We provide clear, upfront pricing. No hidden fees. Know exactly what you'll pay before signing.",
            ),
            (
                "Get a Free Quote",
                "Call (971) 408-0163 for a no-obligation comparison. See how much you could save.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["cancel", "stop", "escape", "get out", "stuck", "payoff"]
    ):
        steps = [
            (
                "Review Your Contract",
                "Check for early payoff options and prepayment penalties. Some contracts allow early payoff with a discount.",
            ),
            (
                "Calculate Payoff Amount",
                "Contact Clover Capital for your exact payoff balance. This may differ from remaining balance.",
            ),
            (
                "Document Everything",
                "Keep records of all calls, emails, and letters. Note dates and what was discussed.",
            ),
            (
                "Know Your Rights",
                "MCAs aren't technically loans, so different rules apply. Consider consulting a business attorney.",
            ),
            (
                "Consider Refinancing",
                "CapClover may help you refinance into better terms. Call (971) 408-0163 to discuss options.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["alternative", "vs", "better", "instead", "switch", "compare"]
    ):
        steps = [
            (
                "Compare Funding Amounts",
                "Clover Capital offers limited amounts tied to card sales. CapClover offers up to $500,000 based on overall business health.",
            ),
            (
                "Compare Approval Speed",
                "Clover Capital can take days. CapClover provides same-day decisions for qualified businesses.",
            ),
            (
                "Compare Support Quality",
                "Tired of hold times? CapClover assigns you a dedicated rep with their direct phone line.",
            ),
            (
                "Compare Total Cost",
                "Look beyond factor rates. Consider all fees, term length, and payment flexibility.",
            ),
            (
                "Make the Switch",
                "Call (971) 408-0163 to see if you qualify. Many businesses save by switching to CapClover.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["scam", "fraud", "ripoff", "lawsuit", "complaint", "bbb"]
    ):
        steps = [
            (
                "Research Thoroughly",
                "Check BBB ratings, Trustpilot reviews, and state attorney general complaints. Look for patterns.",
            ),
            (
                "Document Your Issues",
                "Keep records of all problems, unauthorized charges, or misleading information.",
            ),
            (
                "File Complaints",
                "Report issues to BBB, FTC, and your state attorney general. This creates a paper trail.",
            ),
            (
                "Consult an Attorney",
                "If you believe you've been defrauded, a business attorney can advise on your options.",
            ),
            (
                "Find a Better Provider",
                "CapClover is transparent and responsive. Call (971) 408-0163 for honest funding options.",
            ),
        ]
    elif any(
        x in keyword_lower
        for x in ["support", "contact", "phone", "help", "customer service"]
    ):
        steps = [
            (
                "Try Multiple Methods",
                "If phone wait times are long, try email or online portal. Document all contact attempts.",
            ),
            (
                "Be Prepared",
                "Have account number, statements, and specific questions ready before calling.",
            ),
            (
                "Escalate If Needed",
                "Ask for a supervisor if the first rep can't help. Get a case number for tracking.",
            ),
            (
                "Consider Alternatives",
                "Persistent support issues may signal it's time for a different funding partner.",
            ),
            (
                "Experience Real Support",
                "CapClover clients get their rep's direct line. Call (971) 408-0163 and talk to a real person now.",
            ),
        ]
    else:
        steps = [
            (
                "Understand Your Situation",
                "Review your Clover Capital account, payment history, and outstanding balance. Knowledge is power.",
            ),
            (
                "Document Everything",
                "Keep records of agreements, payments, and communications. You may need this later.",
            ),
            (
                "Know Your Options",
                "Whether paying off early, refinancing, or switching providers, you have choices.",
            ),
            (
                "Research Alternatives",
                "Compare rates, terms, and reviews from multiple funding providers.",
            ),
            (
                "Talk to CapClover",
                "Free consultation at (971) 408-0163. We'll explain your options with no pressure.",
            ),
        ]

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
    faqs = [
        (
            f"What should I know about {keyword}?",
            f"When dealing with {keyword.replace('clover capital ', '')}, it's important to understand your options. Many businesses find switching to CapClover provides better terms, faster approvals, and more responsive support.",
        ),
        (
            "Why do businesses choose CapClover over Clover Capital?",
            "CapClover offers up to $500,000 funding with transparent pricing, same-day decisions, and dedicated personal support. Every client gets their rep's direct number - no call centers.",
        ),
        (
            "How fast can CapClover fund my business?",
            "Qualified businesses receive same-day approval decisions and funding within 24-48 hours. Call (971) 408-0163 to start.",
        ),
        (
            "What does CapClover require for approval?",
            "Generally: 6+ months in business and $10,000+ monthly revenue. But we evaluate each application individually based on your full business picture.",
        ),
        (
            "Can CapClover help refinance my Clover Capital loan?",
            "Yes, many businesses use CapClover funding to pay off Clover Capital and get better terms. Contact us to discuss your situation.",
        ),
    ]

    faq_html = ""
    for question, answer in faqs:
        faq_html += f"""
            <div class="faq-item">
                <div class="faq-question">{question}</div>
                <div class="faq-answer">{answer}</div>
            </div>"""

    schema_items = []
    for question, answer in faqs:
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


def generate_related_links(all_slugs: List[str], current_slug: str) -> str:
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
    related_links = generate_related_links(all_slugs, slug)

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

    categories = {
        "Support Issues": [],
        "Funding Problems": [],
        "Fees & Billing": [],
        "Cancellation Help": [],
        "Alternatives & Comparisons": [],
        "Reviews & Complaints": [],
        "Location Pages": [],
        "Industry Pages": [],
        "Questions Answered": [],
        "Other Topics": [],
    }

    cities = [
        c.lower().replace(" ", "-")
        for c in data.get("geo_modifiers", {}).get("major_cities", [])
    ]
    industries = [i.lower().replace(" ", "-") for i in data.get("industries", [])]

    for slug in slugs:
        slug_lower = slug.lower()
        if any(
            x in slug_lower
            for x in ["support", "customer-service", "contact", "phone", "help", "call"]
        ):
            categories["Support Issues"].append(slug)
        elif any(
            x in slug_lower
            for x in [
                "denied",
                "rejected",
                "loan",
                "funding",
                "application",
                "approved",
            ]
        ):
            categories["Funding Problems"].append(slug)
        elif any(
            x in slug_lower
            for x in ["fee", "rate", "cost", "price", "payment", "billing", "charge"]
        ):
            categories["Fees & Billing"].append(slug)
        elif any(
            x in slug_lower
            for x in ["cancel", "stop", "escape", "get-out", "stuck", "payoff"]
        ):
            categories["Cancellation Help"].append(slug)
        elif any(
            x in slug_lower
            for x in ["alternative", "vs", "better", "instead", "switch", "compare"]
        ):
            categories["Alternatives & Comparisons"].append(slug)
        elif any(
            x in slug_lower
            for x in ["review", "complaint", "scam", "fraud", "bbb", "lawsuit"]
        ):
            categories["Reviews & Complaints"].append(slug)
        elif any(
            x in slug_lower
            for x in ["how", "what", "why", "when", "is-", "can-", "does-", "should"]
        ):
            categories["Questions Answered"].append(slug)
        elif any(city in slug_lower for city in cities):
            categories["Location Pages"].append(slug)
        elif any(ind in slug_lower for ind in industries):
            categories["Industry Pages"].append(slug)
        else:
            categories["Other Topics"].append(slug)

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
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; background: #f8f9fa; }}
        .header {{ background: linear-gradient(135deg, #1a5f2a 0%, #2d8a3e 100%); color: white; padding: 40px 20px; text-align: center; }}
        .header h1 {{ font-size: 2.5rem; margin-bottom: 10px; }}
        .header p {{ font-size: 1.2rem; opacity: 0.9; }}
        .header .phone {{ display: inline-block; margin-top: 20px; padding: 15px 30px; background: white; color: #1a5f2a; border-radius: 50px; text-decoration: none; font-weight: bold; font-size: 1.2rem; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 40px 20px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 40px; }}
        .stat {{ background: white; padding: 25px; border-radius: 12px; text-align: center; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }}
        .stat .number {{ font-size: 2.5rem; color: #1a5f2a; font-weight: bold; }}
        .stat .label {{ color: #666; }}
        .category-section {{ background: white; padding: 30px; border-radius: 12px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }}
        .category-section h2 {{ color: #1a5f2a; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #e8f5e9; }}
        .category-section ul {{ list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 10px; }}
        .category-section li a {{ display: block; padding: 10px 15px; background: #f8f9fa; border-radius: 6px; text-decoration: none; color: #333; transition: background 0.2s; }}
        .category-section li a:hover {{ background: #e8f5e9; }}
        .category-section li em {{ color: #666; padding: 10px 15px; display: block; }}
        .footer {{ background: #333; color: #999; padding: 30px; text-align: center; margin-top: 40px; }}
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
            <div class="stat"><div class="number">{len(slugs)}</div><div class="label">Help Articles</div></div>
            <div class="stat"><div class="number">$500K</div><div class="label">Max Funding</div></div>
            <div class="stat"><div class="number">Same Day</div><div class="label">Decisions</div></div>
            <div class="stat"><div class="number">Direct Line</div><div class="label">No Hold Times</div></div>
        </div>
        {sections_html}
    </div>
    <footer class="footer">
        <p>&copy; {CURRENT_YEAR} CapClover. All rights reserved.</p>
        <p style="margin-top: 10px; font-size: 0.85rem;">CapClover is not affiliated with Clover Capital or any of its subsidiaries.</p>
    </footer>
</body>
</html>"""


def main():
    """Main execution function with parallel processing."""
    start_time = time.time()

    print("=" * 70)
    print("CLOVER CAPITAL PAGE GENERATOR - EXPANDED EDITION")
    print("=" * 70)

    print("\n[1/6] Loading keyword database...")
    data = load_keywords()

    print("[2/6] Loading HTML template...")
    template = load_template()

    print("[3/6] Generating expanded keyword list...")
    all_keywords = generate_all_keywords(data)
    print(f"       Generated {len(all_keywords)} unique keywords")

    all_slugs = [slugify(kw) for kw in all_keywords]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    batch_size = max(1, len(all_keywords) // NUM_WORKERS)
    batches = []
    for i in range(NUM_WORKERS):
        start_idx = i * batch_size
        end_idx = start_idx + batch_size if i < NUM_WORKERS - 1 else len(all_keywords)
        if start_idx < len(all_keywords):
            batches.append(all_keywords[start_idx:end_idx])

    worker_args = [
        (i, batch, template, data, all_slugs) for i, batch in enumerate(batches)
    ]

    print(f"\n[4/6] Generating pages with {len(batches)} parallel workers...")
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
                    f"       Worker {worker_id + 1}/{len(batches)} completed: {len(generated)} pages"
                )
            except Exception as e:
                print(f"       Worker {worker_id + 1} failed: {e}")

    print(f"\n       Total pages generated: {len(all_generated)}")

    print("[5/6] Generating sitemap.xml...")
    sitemap = generate_sitemap(all_generated)
    with open(SITEMAP_FILE, "w") as f:
        f.write(sitemap)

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


if __name__ == "__main__":
    main()
