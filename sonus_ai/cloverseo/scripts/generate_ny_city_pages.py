#!/usr/bin/env python3
"""Generate SEO landing pages for New York cities targeting Clover support searches."""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)

# 50 New York cities
NY_CITIES = [
    "New-York-City",
    "Buffalo",
    "Rochester",
    "Yonkers",
    "Syracuse",
    "Albany",
    "New-Rochelle",
    "Mount-Vernon",
    "Schenectady",
    "Utica",
    "White-Plains",
    "Troy",
    "Niagara-Falls",
    "Binghamton",
    "Freeport",
    "Long-Beach-NY",
    "Valley-Stream",
    "Rome",
    "Spring-Valley",
    "Elmira",
    "North-Tonawanda",
    "Ithaca",
    "Jamestown",
    "Newburgh",
    "Poughkeepsie",
    "Middletown",
    "Watertown",
    "Auburn",
    "Lindenhurst",
    "Saratoga-Springs",
    "Cohoes",
    "Glens-Falls",
    "Oswego",
    "Kingston",
    "Peekskill",
    "Lockport",
    "Plattsburgh",
    "Cortland",
    "Amsterdam",
    "Ogdensburg",
    "Geneva",
    "Fulton",
    "Dunkirk",
    "Oneida",
    "Hornell",
    "Batavia",
    "Corning",
    "Oneonta",
    "Canandaigua",
    "Gloversville",
]


def get_display_name(city_slug):
    """Convert slug to display name."""
    # Special cases
    special_cases = {
        "New-York-City": "New York City",
        "Long-Beach-NY": "Long Beach",
        "Mount-Vernon": "Mount Vernon",
        "New-Rochelle": "New Rochelle",
        "White-Plains": "White Plains",
        "Niagara-Falls": "Niagara Falls",
        "Valley-Stream": "Valley Stream",
        "Spring-Valley": "Spring Valley",
        "North-Tonawanda": "North Tonawanda",
        "Saratoga-Springs": "Saratoga Springs",
        "Glens-Falls": "Glens Falls",
    }
    if city_slug in special_cases:
        return special_cases[city_slug]
    return city_slug.replace("-", " ")


def generate_fix_steps(city_name):
    """Generate the fix steps HTML."""
    steps = [
        (
            "Restart Your Clover Device",
            f"Power off your Clover completely, wait 30 seconds, then restart. This resolves most {city_name} merchant issues with frozen screens and connectivity problems.",
        ),
        (
            "Check Your Internet Connection",
            f"Verify your WiFi or ethernet is working. Many {city_name} businesses experience Clover issues due to unstable internet. Try switching between WiFi and ethernet if available.",
        ),
        (
            "Clear the Clover Cache",
            "Go to Settings > Apps > Clover > Clear Cache. This often fixes slow performance and app crashes without affecting your data.",
        ),
        (
            "Update Your Clover Software",
            f"Outdated software causes many problems. Go to Settings > About > System Updates to ensure your {city_name} location has the latest version.",
        ),
        (
            "Contact Support Directly",
            f"If these steps don't work, {city_name} businesses can call CapClover at {PHONE_NUMBER} to speak directly with a dedicated rep - no call center, no hold times.",
        ),
    ]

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


def generate_faq_html(city_name):
    """Generate FAQ HTML."""
    faqs = [
        (
            f"Why is Clover support so hard to reach in {city_name}?",
            f"Clover uses centralized call centers that serve the entire country, leading to long hold times for {city_name} businesses. CapClover provides a dedicated rep with a direct line - no call center runaround.",
        ),
        (
            f"Can I switch from Clover to CapClover in {city_name}?",
            f"Yes! Many {city_name} businesses have made the switch. CapClover offers competitive rates, better support, and business funding up to $500,000. Call {PHONE_NUMBER} for a free consultation.",
        ),
        (
            f"What funding options are available for {city_name} businesses?",
            f"CapClover offers business funding from $10,000 to $500,000 for qualified {city_name} merchants. Same-day decisions, transparent terms, and your own dedicated account rep.",
        ),
        (
            "How do I fix Clover error messages?",
            f"Most Clover errors in {city_name} can be resolved by restarting the device, checking internet connectivity, or clearing the cache. For persistent issues, call {PHONE_NUMBER} for expert help.",
        ),
        (
            "Is CapClover available in New York?",
            f"Yes! CapClover serves businesses throughout New York state, including {city_name}. We provide payment processing, business funding, and dedicated support with a direct line to your rep.",
        ),
    ]

    html = ""
    for question, answer in faqs:
        html += f"""            <div class="faq-item">
                <div class="faq-question">{question}</div>
                <div class="faq-answer">{answer}</div>
            </div>
"""
    return html


def generate_faq_schema(city_name):
    """Generate FAQ schema JSON."""
    faqs = [
        (
            f"Why is Clover support so hard to reach in {city_name}?",
            f"Clover uses centralized call centers that serve the entire country, leading to long hold times for {city_name} businesses. CapClover provides a dedicated rep with a direct line.",
        ),
        (
            f"Can I switch from Clover to CapClover in {city_name}?",
            f"Yes! Many {city_name} businesses have made the switch. CapClover offers competitive rates, better support, and business funding up to $500,000.",
        ),
        (
            f"What funding options are available for {city_name} businesses?",
            f"CapClover offers business funding from $10,000 to $500,000 for qualified {city_name} merchants with same-day decisions.",
        ),
    ]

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

    return ",\n            ".join(schema_items)


def generate_related_links(current_city, all_cities):
    """Generate related links to nearby cities."""
    # Get 4 related cities (excluding current)
    related = [c for c in all_cities if c != current_city][:4]

    html = ""
    for city in related:
        display = get_display_name(city)
        html += f"""                <a href="clover-support-{city.lower()}-new-york.html" class="related-link">Clover Support {display}, NY</a>
"""

    # Add some general support links
    html += """                <a href="clover-pos-not-working.html" class="related-link">Clover POS Not Working</a>
                <a href="clover-support-phone-number.html" class="related-link">Clover Support Phone Number</a>
"""
    return html


def generate_page(city_slug, all_cities):
    """Generate a complete page for a city."""
    city_name = get_display_name(city_slug)

    # Read template
    with open(TEMPLATE_PATH, "r") as f:
        template = f.read()

    # Prepare all replacements
    replacements = {
        "{{meta_description}}": f"Need Clover support in {city_name}, New York? Skip the call center - reach your dedicated CapClover rep directly at {PHONE_NUMBER}. Fast fixes, business funding up to $500K.",
        "{{keywords}}": f"clover support {city_name}, clover customer service {city_name} NY, clover POS help New York, clover not working {city_name}, clover alternative {city_name}",
        "{{page_title}}": f"Clover Support {city_name}, New York",
        "{{slug}}": f"clover-support-{city_slug.lower()}-new-york",
        "{{faq_schema}}": generate_faq_schema(city_name),
        "{{phone_number}}": PHONE_NUMBER,
        "{{h1_title}}": f"Clover Support in {city_name}, New York - Get Help Now",
        "{{empathy_text}}": f"Frustrated with Clover in {city_name}? You're not alone. Many New York business owners struggle with long hold times, unresponsive support, and technical issues that hurt their bottom line. Whether your Clover is frozen, showing errors, or you just can't get through to support - we're here to help.",
        "{{fix_steps}}": generate_fix_steps(city_name),
        "{{faq_html}}": generate_faq_html(city_name),
        "{{related_links}}": generate_related_links(city_slug, all_cities),
        "{{disclaimer}}": f"CapClover is an independent payment processing and business funding company. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. 'Clover' is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information for {city_name}, NY businesses. For official Clover support, visit clover.com. Business funding subject to approval; terms and conditions apply.",
        "{{year}}": str(datetime.now().year),
    }

    # Apply replacements
    content = template
    for placeholder, value in replacements.items():
        content = content.replace(placeholder, value)

    return content


def main():
    """Generate all 50 city pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    generated = []
    for city in NY_CITIES:
        filename = f"clover-support-{city.lower()}-new-york.html"
        filepath = os.path.join(OUTPUT_DIR, filename)

        content = generate_page(city, NY_CITIES)

        with open(filepath, "w") as f:
            f.write(content)

        generated.append(filename)
        print(f"Generated: {filename}")

    print(f"\nSuccessfully generated {len(generated)} pages in {OUTPUT_DIR}")
    return generated


if __name__ == "__main__":
    main()
