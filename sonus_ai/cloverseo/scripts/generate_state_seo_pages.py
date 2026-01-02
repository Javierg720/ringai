#!/usr/bin/env python3
"""
Generate 30 SEO landing pages for CapClover targeting remaining states.
"""

import os
from datetime import datetime

TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
PHONE_NUMBER = "(971) 408-0163"

# State lists
SUPPORT_STATES = [
    "Iowa",
    "Nevada",
    "Arkansas",
    "Mississippi",
    "Kansas",
    "New-Mexico",
    "Nebraska",
    "West-Virginia",
    "Idaho",
    "Hawaii",
]
DOWN_STATES = [
    "Maine",
    "New-Hampshire",
    "Montana",
    "Rhode-Island",
    "Delaware",
    "South-Dakota",
    "North-Dakota",
    "Alaska",
    "Vermont",
    "Wyoming",
]
FEES_STATES = [
    "Iowa",
    "Nevada",
    "Arkansas",
    "Mississippi",
    "Kansas",
    "New-Mexico",
    "Nebraska",
    "West-Virginia",
    "Idaho",
    "Hawaii",
]


def get_state_display_name(state):
    """Convert state slug to display name."""
    return state.replace("-", " ")


def read_template():
    with open(TEMPLATE_PATH, "r") as f:
        return f.read()


def generate_faq_schema(faqs):
    """Generate JSON-LD FAQ schema."""
    items = []
    for q, a in faqs:
        items.append(f'''{{
                "@type": "Question",
                "name": "{q}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{a}"
                }}
            }}''')
    return ",\n            ".join(items)


def generate_faq_html(faqs):
    """Generate HTML for FAQ section."""
    html = ""
    for q, a in faqs:
        html += f"""            <div class="faq-item">
                <div class="faq-question">{q}</div>
                <div class="faq-answer">{a}</div>
            </div>
"""
    return html


def generate_fix_steps(steps):
    """Generate HTML for fix steps."""
    html = ""
    for i, (title, desc) in enumerate(steps, 1):
        html += f"""            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{desc}</p>
                </div>
            </div>
"""
    return html


def generate_related_links(links):
    """Generate HTML for related links."""
    html = ""
    for text, href in links:
        html += f'''                <a href="{href}" class="related-link">{text}</a>
'''
    return html


def generate_support_page(state):
    """Generate a support page for a state."""
    state_name = get_state_display_name(state)
    slug = f"clover-support-{state.lower()}"

    page_data = {
        "page_title": f"Clover Support in {state_name}",
        "meta_description": f"Need Clover POS support in {state_name}? Skip the call center and reach your dedicated rep directly. Get fast help for Clover issues or explore better alternatives.",
        "keywords": f"clover support {state_name}, clover customer service {state_name}, clover pos help {state_name}, clover technical support {state_name}, clover problems {state_name}",
        "slug": slug,
        "h1_title": f"Clover POS Support in {state_name} - Skip the Call Center",
        "empathy_text": f"Dealing with Clover issues in {state_name} can be frustrating. Long hold times, unhelpful agents, and unresolved problems are all too common. You deserve better support - a dedicated rep who answers your calls and actually solves your problems.",
        "fix_steps": generate_fix_steps(
            [
                (
                    "Check Clover Status Page",
                    f"Before calling support, visit status.clover.com to check if there's a known outage affecting {state_name}. This can save you time on hold.",
                ),
                (
                    "Restart Your Clover Device",
                    "Hold the power button for 10 seconds, wait 30 seconds, then power back on. This resolves 60% of common issues.",
                ),
                (
                    "Clear Cache and Data",
                    "Go to Settings > Apps > Clover > Clear Cache. This can fix freezing and slow performance issues.",
                ),
                (
                    "Document Your Issue",
                    "Before calling, write down error codes, when the issue started, and steps you've tried. This speeds up resolution.",
                ),
                (
                    "Consider a Better Alternative",
                    f"If you're tired of poor support in {state_name}, CapClover offers dedicated reps with direct lines - no call centers.",
                ),
            ]
        ),
        "faqs": [
            (
                f"How do I reach Clover support in {state_name}?",
                f"Clover's main support line is 1-855-853-8340, but wait times can be long. For faster service in {state_name}, consider CapClover where you get your own dedicated rep's direct line at {PHONE_NUMBER}.",
            ),
            (
                f"Why is Clover support so hard to reach in {state_name}?",
                "Clover uses centralized call centers that handle millions of merchants nationwide. This means long hold times regardless of your location. CapClover provides local-feeling service with dedicated reps.",
            ),
            (
                f"What are the most common Clover problems in {state_name}?",
                f"Merchants in {state_name} frequently report connectivity issues, payment processing errors, and billing disputes. These are often related to network infrastructure and can be resolved faster with dedicated support.",
            ),
            (
                "Can I switch from Clover to a better provider?",
                f"Yes! Many {state_name} businesses are switching to providers with better support. CapClover offers easy migration, up to $500,000 in business funding, and your own dedicated rep.",
            ),
        ],
        "related_links": [
            (f"Clover Down in {state_name}", f"clover-down-{state.lower()}.html"),
            (f"Clover Fees in {state_name}", f"clover-fees-{state.lower()}.html"),
            ("Clover Error Codes", "clover-error-500.html"),
            ("Switch from Clover", "clover-switching-providers.html"),
        ],
    }
    return page_data


def generate_down_page(state):
    """Generate a 'clover down' page for a state."""
    state_name = get_state_display_name(state)
    slug = f"clover-down-{state.lower()}"

    page_data = {
        "page_title": f"Clover Down in {state_name}",
        "meta_description": f"Is Clover down in {state_name}? Get real-time status updates and immediate solutions. Skip the call center - reach your dedicated rep directly.",
        "keywords": f"clover down {state_name}, clover outage {state_name}, clover not working {state_name}, clover status {state_name}, clover problems today {state_name}",
        "slug": slug,
        "h1_title": f"Is Clover Down in {state_name}? Get Immediate Help",
        "empathy_text": f"When your Clover system goes down in {state_name}, every minute counts. Lost sales, frustrated customers, and no answers from support - we understand the urgency. Skip the call center and get real solutions now.",
        "fix_steps": generate_fix_steps(
            [
                (
                    "Check Official Status",
                    "Visit status.clover.com to confirm if there's a widespread outage. If the status shows operational, the issue may be local to your setup.",
                ),
                (
                    "Test Your Internet Connection",
                    f"Clover requires a stable internet connection. Test your WiFi or ethernet in {state_name} - try loading a website on another device.",
                ),
                (
                    "Switch to Offline Mode",
                    "Clover can process payments offline temporarily. Go to Settings > Payment Settings > Offline Mode to keep your business running.",
                ),
                (
                    "Power Cycle Your Network",
                    "Unplug your router and modem for 60 seconds. Then plug in modem first, wait 2 minutes, then router. Wait for full connection before testing Clover.",
                ),
                (
                    "Call Your Dedicated Rep",
                    f"Still down? Skip Clover's call center. Call CapClover at {PHONE_NUMBER} - you'll reach your dedicated rep directly, not a queue.",
                ),
            ]
        ),
        "faqs": [
            (
                f"How do I know if Clover is down in {state_name}?",
                f"Check status.clover.com for official updates. You can also search social media for reports from other {state_name} merchants. If the status page shows green but you're still having issues, it's likely a local problem.",
            ),
            (
                f"What should I do if Clover is down during a rush in {state_name}?",
                "Enable offline mode immediately to continue processing cards. You can also accept cash, Venmo, or other payment apps temporarily. Document all offline transactions for reconciliation later.",
            ),
            (
                "How often does Clover go down?",
                f"While Clover maintains generally good uptime, outages do occur several times per year affecting various regions including {state_name}. Having a backup payment method is essential for any business.",
            ),
            (
                f"Can I get a more reliable POS system in {state_name}?",
                f"Yes! CapClover offers reliable payment processing with dedicated support. When issues arise, you call your rep directly at {PHONE_NUMBER} - no hold times, no call centers.",
            ),
        ],
        "related_links": [
            ("Clover Server Outage Info", "clover-server-outage.html"),
            ("Clover Error 500", "clover-error-500.html"),
            ("Clover Error 502", "clover-error-502.html"),
            ("Switch to Better Support", "clover-switching-providers.html"),
        ],
    }
    return page_data


def generate_fees_page(state):
    """Generate a fees page for a state."""
    state_name = get_state_display_name(state)
    slug = f"clover-fees-{state.lower()}"

    page_data = {
        "page_title": f"Clover Fees in {state_name}",
        "meta_description": f"Confused about Clover fees in {state_name}? Understand hidden charges, processing rates, and how to reduce your costs. Skip the call center for billing help.",
        "keywords": f"clover fees {state_name}, clover pricing {state_name}, clover processing fees {state_name}, clover hidden fees {state_name}, clover monthly fee {state_name}",
        "slug": slug,
        "h1_title": f"Understanding Clover Fees in {state_name} - Stop Overpaying",
        "empathy_text": f"Surprised by unexpected charges on your Clover statement in {state_name}? You're not alone. Hidden fees, unexplained rate increases, and confusing billing are common complaints. Let's break down what you're paying and how to reduce costs.",
        "fix_steps": generate_fix_steps(
            [
                (
                    "Review Your Monthly Statement",
                    f"Log into your Clover dashboard and download your detailed statement. Look for line items like 'regulatory compliance fee', 'PCI fee', or 'batch fee' that may have been added in {state_name}.",
                ),
                (
                    "Compare Your Actual Rate",
                    "Calculate your effective rate by dividing total fees by total volume. Many merchants discover they're paying 3-4% when they were quoted 2.6%.",
                ),
                (
                    "Identify Hidden Fees",
                    "Common hidden Clover fees include: equipment rental ($49-149/mo), software fees ($14.95-89.95/mo), PCI compliance ($19.95/mo), and statement fees ($10-15/mo).",
                ),
                (
                    "Negotiate or Dispute Charges",
                    f"Call Clover billing (prepare for hold times) and ask for fee explanations. Some fees can be waived or reduced for {state_name} merchants.",
                ),
                (
                    "Get a Free Rate Comparison",
                    f"Call CapClover at {PHONE_NUMBER} for a free, no-obligation rate comparison. Many {state_name} businesses save hundreds per month by switching.",
                ),
            ]
        ),
        "faqs": [
            (
                f"What are typical Clover fees in {state_name}?",
                f"Clover fees in {state_name} typically include: processing fees (2.3-3.5% + $0.10), monthly software fees ($14.95-$89.95), equipment costs ($49-$149/month or $599-$1,799 purchase), and various compliance fees that can add $50-100+/month.",
            ),
            (
                "Why did my Clover fees increase without notice?",
                "Clover's merchant agreements often include clauses allowing rate increases with minimal notice. These increases are usually buried in statements. Review your contract's 'rate adjustment' section.",
            ),
            (
                f"How can I lower my Clover fees in {state_name}?",
                f"Options include: negotiating with your current rep, removing unused features, ensuring PCI compliance to avoid non-compliance fees, or switching to a provider with transparent pricing. CapClover offers clear rates with no hidden fees.",
            ),
            (
                "What's the early termination fee for Clover?",
                f"Clover contracts often have ETFs ranging from $250-$500 or remaining lease payments. However, the savings from switching often exceed these fees within months. Call {PHONE_NUMBER} to calculate your potential savings.",
            ),
        ],
        "related_links": [
            ("Clover Pricing Complaints", "clover-pricing-complaints.html"),
            (
                "Why Clover Charges Extra Fees",
                "why-is-clover-charging-me-extra-fees.html",
            ),
            (
                "Clover Hidden Fees Explained",
                "clover-regulatory-compliance-charge.html",
            ),
            ("Switch to Transparent Pricing", "clover-switching-providers.html"),
        ],
    }
    return page_data


def create_page(page_data, template):
    """Create a page from page data and template."""
    content = template

    # Replace all placeholders
    content = content.replace("{{page_title}}", page_data["page_title"])
    content = content.replace("{{meta_description}}", page_data["meta_description"])
    content = content.replace("{{keywords}}", page_data["keywords"])
    content = content.replace("{{slug}}", page_data["slug"])
    content = content.replace("{{h1_title}}", page_data["h1_title"])
    content = content.replace("{{empathy_text}}", page_data["empathy_text"])
    content = content.replace("{{phone_number}}", PHONE_NUMBER)
    content = content.replace("{{year}}", str(datetime.now().year))

    # Generate and replace complex sections
    content = content.replace("{{fix_steps}}", page_data["fix_steps"])
    content = content.replace("{{faq_schema}}", generate_faq_schema(page_data["faqs"]))
    content = content.replace("{{faq_html}}", generate_faq_html(page_data["faqs"]))
    content = content.replace(
        "{{related_links}}", generate_related_links(page_data["related_links"])
    )

    # Add disclaimer
    disclaimer = f"CapClover is not affiliated with Clover Network, LLC or Fiserv, Inc. Clover is a registered trademark of Clover Network, LLC. This website provides independent support resources and alternative solutions for merchants. Processing rates, funding amounts, and approval decisions vary based on business qualifications. Call {PHONE_NUMBER} for details."
    content = content.replace("{{disclaimer}}", disclaimer)

    return content


def main():
    template = read_template()
    pages_generated = []

    # Generate support pages (1-10)
    print("Generating support pages...")
    for state in SUPPORT_STATES:
        page_data = generate_support_page(state)
        content = create_page(page_data, template)
        filename = f"clover-support-{state.lower()}.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        with open(filepath, "w") as f:
            f.write(content)
        pages_generated.append(filename)
        print(f"  Created: {filename}")

    # Generate down pages (11-20)
    print("\nGenerating 'clover down' pages...")
    for state in DOWN_STATES:
        page_data = generate_down_page(state)
        content = create_page(page_data, template)
        filename = f"clover-down-{state.lower()}.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        with open(filepath, "w") as f:
            f.write(content)
        pages_generated.append(filename)
        print(f"  Created: {filename}")

    # Generate fees pages (21-30)
    print("\nGenerating fees pages...")
    for state in FEES_STATES:
        page_data = generate_fees_page(state)
        content = create_page(page_data, template)
        filename = f"clover-fees-{state.lower()}.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        with open(filepath, "w") as f:
            f.write(content)
        pages_generated.append(filename)
        print(f"  Created: {filename}")

    print(f"\n{'=' * 50}")
    print(f"Successfully generated {len(pages_generated)} SEO landing pages!")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
