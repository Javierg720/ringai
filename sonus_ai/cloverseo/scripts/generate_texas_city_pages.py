#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for CapClover targeting Texas cities.
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)

# Texas cities list
TEXAS_CITIES = [
    "Houston",
    "San-Antonio",
    "Dallas",
    "Austin",
    "Fort-Worth",
    "El-Paso",
    "Arlington",
    "Corpus-Christi",
    "Plano",
    "Laredo",
    "Lubbock",
    "Garland",
    "Irving",
    "Amarillo",
    "Grand-Prairie",
    "McKinney",
    "Frisco",
    "Brownsville",
    "Pasadena-TX",
    "Mesquite",
    "Killeen",
    "McAllen",
    "Midland",
    "Denton",
    "Waco",
    "Carrollton",
    "Round-Rock",
    "Abilene",
    "Pearland",
    "Richardson",
    "Odessa",
    "College-Station",
    "Lewisville",
    "Tyler",
    "Beaumont",
    "Allen",
    "League-City",
    "San-Angelo",
    "Edinburg",
    "Conroe",
    "Bryan",
    "Mission",
    "Longview",
    "Pharr",
    "Sugar-Land",
    "Temple",
    "New-Braunfels",
    "Missouri-City",
    "Flower-Mound",
    "North-Richland-Hills",
]


def format_city_name(city_slug):
    """Convert slug to display name"""
    # Handle special cases
    if city_slug == "Pasadena-TX":
        return "Pasadena"
    return city_slug.replace("-", " ")


def generate_fix_steps(city_name):
    """Generate fix steps HTML"""
    steps = [
        (
            "Restart Your Clover Device",
            f"Unplug your Clover device, wait 30 seconds, and plug it back in. This resolves most connectivity issues {city_name} businesses experience.",
        ),
        (
            "Check Your Internet Connection",
            f"Ensure your WiFi or ethernet connection is stable. Many {city_name} merchants find that switching to a wired connection improves reliability.",
        ),
        (
            "Clear the App Cache",
            "Go to Settings > Apps > Clover > Clear Cache. This can resolve freezing and slow performance issues.",
        ),
        (
            "Update Your Software",
            "Check for pending updates in Settings > About > System Updates. Outdated software causes many common problems.",
        ),
        (
            "Contact Support (Or Switch)",
            f"If these steps don't work, you're likely facing a deeper issue. {city_name} business owners are switching to CapClover for dedicated support.",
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


def generate_faq_html(city_name):
    """Generate FAQ HTML"""
    faqs = [
        (
            f"Why is my Clover not working in {city_name}?",
            f"Clover devices in {city_name} commonly experience connectivity issues, software glitches, and payment processing errors. Start with basic troubleshooting: restart the device, check your internet, and clear the cache.",
        ),
        (
            f"How do I reach Clover support in {city_name}?",
            f"Clover's official support can be reached at 1-888-720-0469, but {city_name} business owners report long hold times. CapClover offers a direct line to your dedicated rep instead.",
        ),
        (
            f"What is CapClover and how does it help {city_name} businesses?",
            f"CapClover provides business funding up to $500,000 with dedicated support for {city_name} merchants. Unlike Clover's call centers, you get a direct line to your assigned representative.",
        ),
        (
            "Can I get business funding with bad credit?",
            "CapClover considers your overall business performance, not just credit scores. Many business owners with less-than-perfect credit qualify for funding.",
        ),
        (
            f"How fast can I get approved in {city_name}?",
            f"CapClover offers same-day decisions for {city_name} businesses. Once approved, funding can arrive in as little as 24-48 hours.",
        ),
    ]

    html = ""
    for question, answer in faqs:
        html += f"""
            <div class="faq-item">
                <div class="faq-question">{question}</div>
                <div class="faq-answer">{answer}</div>
            </div>"""
    return html


def generate_faq_schema(city_name):
    """Generate FAQ schema JSON"""
    faqs = [
        (
            f"Why is my Clover not working in {city_name}?",
            f"Clover devices in {city_name} commonly experience connectivity issues, software glitches, and payment processing errors. Start with basic troubleshooting: restart the device, check your internet, and clear the cache.",
        ),
        (
            f"How do I reach Clover support in {city_name}?",
            f"Clover's official support can be reached at 1-888-720-0469, but {city_name} business owners report long hold times. CapClover offers a direct line to your dedicated rep instead.",
        ),
        (
            f"What is CapClover and how does it help {city_name} businesses?",
            f"CapClover provides business funding up to $500,000 with dedicated support for {city_name} merchants. Unlike Clover's call centers, you get a direct line to your assigned representative.",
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
    """Generate related links HTML"""
    # Get nearby cities (just pick 4 different ones)
    import random

    other_cities = [c for c in all_cities if c != current_city]
    selected = random.sample(other_cities, min(4, len(other_cities)))

    html = ""
    for city in selected:
        city_display = format_city_name(city)
        html += f"""
                <a href="clover-support-{city.lower()}-texas.html" class="related-link">Clover Support {city_display}, TX</a>"""

    # Add some general links
    html += """
                <a href="clover-pos-not-working.html" class="related-link">Clover POS Not Working</a>
                <a href="clover-payment-declined.html" class="related-link">Clover Payment Declined</a>"""

    return html


def generate_page(city_slug, all_cities):
    """Generate a single city page"""
    city_name = format_city_name(city_slug)
    year = datetime.now().year

    # Read template
    with open(TEMPLATE_PATH, "r") as f:
        template = f.read()

    # Prepare replacements
    replacements = {
        "{{meta_description}}": f"Having Clover POS issues in {city_name}, Texas? Get quick fixes and connect with CapClover for dedicated support and business funding up to $500,000. Skip the call center.",
        "{{keywords}}": f"clover support {city_name}, clover not working {city_name} TX, clover pos help texas, clover alternative {city_name}, business funding {city_name}",
        "{{page_title}}": f"Clover Support {city_name}, Texas",
        "{{slug}}": f"clover-support-{city_slug.lower()}-texas",
        "{{phone_number}}": PHONE_NUMBER,
        "{{h1_title}}": f"Clover Support in {city_name}, Texas - Quick Fixes & Better Alternatives",
        "{{empathy_text}}": f"We know how frustrating it is when your Clover system isn't working and you can't reach support. {city_name} business owners deserve better. Whether you need immediate troubleshooting help or you're ready to explore better options with dedicated support, we're here to help.",
        "{{fix_steps}}": generate_fix_steps(city_name),
        "{{faq_schema}}": generate_faq_schema(city_name),
        "{{faq_html}}": generate_faq_html(city_name),
        "{{related_links}}": generate_related_links(city_slug, all_cities),
        "{{disclaimer}}": f"CapClover is not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. Clover is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information and presents CapClover as an alternative solution for {city_name}, Texas business owners. Business funding subject to approval. Terms and conditions apply.",
        "{{year}}": str(year),
    }

    # Apply replacements
    content = template
    for key, value in replacements.items():
        content = content.replace(key, value)

    return content


def main():
    """Generate all city pages"""
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Generating {len(TEXAS_CITIES)} Texas city pages...")

    for city in TEXAS_CITIES:
        filename = f"clover-support-{city.lower()}-texas.html"
        filepath = os.path.join(OUTPUT_DIR, filename)

        content = generate_page(city, TEXAS_CITIES)

        with open(filepath, "w") as f:
            f.write(content)

        print(f"  Created: {filename}")

    print(f"\nDone! Generated {len(TEXAS_CITIES)} pages in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
