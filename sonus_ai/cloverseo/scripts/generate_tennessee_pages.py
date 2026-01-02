#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for CapClover targeting Tennessee cities.
"""

import os
from datetime import datetime

# Tennessee cities with their slug and display name
TENNESSEE_CITIES = [
    ("Nashville", "Nashville"),
    ("Memphis", "Memphis"),
    ("Knoxville", "Knoxville"),
    ("Chattanooga", "Chattanooga"),
    ("Clarksville", "Clarksville"),
    ("Murfreesboro", "Murfreesboro"),
    ("Franklin-TN", "Franklin"),
    ("Jackson-TN", "Jackson"),
    ("Johnson-City", "Johnson City"),
    ("Bartlett", "Bartlett"),
    ("Hendersonville", "Hendersonville"),
    ("Kingsport", "Kingsport"),
    ("Collierville", "Collierville"),
    ("Smyrna", "Smyrna"),
    ("Cleveland", "Cleveland"),
    ("Brentwood", "Brentwood"),
    ("Spring-Hill-TN", "Spring Hill"),
    ("Germantown", "Germantown"),
    ("Cookeville", "Cookeville"),
    ("Columbia-TN", "Columbia"),
    ("La-Vergne", "La Vergne"),
    ("Gallatin", "Gallatin"),
    ("Mount-Juliet", "Mount Juliet"),
    ("Lebanon", "Lebanon"),
    ("Morristown", "Morristown"),
    ("Oak-Ridge", "Oak Ridge"),
    ("Maryville", "Maryville"),
    ("Bristol-TN", "Bristol"),
    ("Farragut", "Farragut"),
    ("Shelbyville", "Shelbyville"),
    ("Tullahoma", "Tullahoma"),
    ("Sevierville", "Sevierville"),
    ("Dyersburg", "Dyersburg"),
    ("Dickson", "Dickson"),
    ("Springfield-TN", "Springfield"),
    ("Greeneville", "Greeneville"),
    ("McMinnville", "McMinnville"),
    ("Athens", "Athens"),
    ("Soddy-Daisy", "Soddy-Daisy"),
    ("Lawrenceburg", "Lawrenceburg"),
    ("Manchester", "Manchester"),
    ("Martin", "Martin"),
    ("Union-City-TN", "Union City"),
    ("Elizabethton", "Elizabethton"),
    ("Paris", "Paris"),
    ("Crossville", "Crossville"),
    ("Millington", "Millington"),
    ("East-Ridge", "East Ridge"),
    ("Portland", "Portland"),
    ("Lewisburg", "Lewisburg"),
]

PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"


def generate_page(city_slug, city_name):
    """Generate a single city page."""

    # Build page content
    page_title = f"Clover POS Support {city_name}, Tennessee"
    meta_description = f"Having Clover POS problems in {city_name}, TN? Get instant help with Clover issues. Skip the call center - reach your dedicated rep directly at {PHONE_NUMBER}."
    keywords = f"Clover support {city_name}, Clover POS help {city_name} TN, Clover problems Tennessee, Clover customer service {city_name}, Clover alternative {city_name}"
    h1_title = f"Clover POS Support in {city_name}, Tennessee"
    slug = f"clover-support-{city_slug.lower()}-tennessee"

    empathy_text = f"Running a business in {city_name} is challenging enough without your payment system giving you trouble. Whether you're dealing with frozen terminals, declined transactions, or just can't get through to Clover support, we understand your frustration. {city_name} business owners deserve better - that's why we offer direct access to a dedicated representative, not a call center."

    # Fix steps
    fix_steps = """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Power Cycle Your Clover Device</h3>
                    <p>Unplug your Clover terminal, wait 30 seconds, then plug it back in. This resolves about 40% of common issues including frozen screens and connectivity problems.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Ensure your WiFi or ethernet is working. Try loading a webpage on another device. If your internet is down, your Clover won't process payments.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear App Cache</h3>
                    <p>Go to Settings > Apps > Select the problematic app > Clear Cache. This can fix slow performance and glitches without losing your data.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Still Not Working? Call Your Dedicated Rep</h3>
                    <p>If these steps don't resolve your issue, skip the Clover call center and reach out directly to a dedicated representative who can help you immediately.</p>
                </div>
            </div>"""

    # FAQ content
    faq_items = [
        {
            "question": f"Why can't I get through to Clover support in {city_name}?",
            "answer": f"Clover's customer service is notoriously difficult to reach, with many {city_name} business owners reporting hold times of 30+ minutes. That's why CapClover offers direct access to a dedicated rep - no call center, no waiting.",
        },
        {
            "question": f"Is there a Clover service center in {city_name}, Tennessee?",
            "answer": f"Clover doesn't have dedicated service centers in most cities. {city_name} business owners typically have to rely on phone support or third-party providers like CapClover for immediate assistance.",
        },
        {
            "question": "How quickly can I get business funding through CapClover?",
            "answer": "Unlike traditional lenders, CapClover offers same-day decisions on business funding up to $500,000. Most approved applicants receive funds within 24-48 hours.",
        },
        {
            "question": "What makes CapClover different from Clover?",
            "answer": "CapClover isn't just a POS provider - we're a business funding partner. You get a dedicated representative (not a call center), access to business funding up to $500,000, and transparent pricing without hidden fees.",
        },
        {
            "question": f"Can I switch from Clover to another POS system in {city_name}?",
            "answer": f"Yes! Many {city_name} businesses are making the switch due to better support options and funding availability. Call us to discuss your options and see how we can help your business grow.",
        },
    ]

    # Generate FAQ HTML
    faq_html = ""
    for faq in faq_items:
        faq_html += f"""
            <div class="faq-item">
                <div class="faq-question">{faq["question"]}</div>
                <div class="faq-answer">{faq["answer"]}</div>
            </div>"""

    # Generate FAQ Schema
    faq_schema_items = []
    for faq in faq_items:
        faq_schema_items.append(f'''{{
                "@type": "Question",
                "name": "{faq["question"]}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{faq["answer"]}"
                }}
            }}''')
    faq_schema = ",\n            ".join(faq_schema_items)

    # Related links - other Tennessee cities
    related_cities = [c for c in TENNESSEE_CITIES if c[0] != city_slug][:6]
    related_links = ""
    for rel_slug, rel_name in related_cities:
        related_links += f"""
                <a href="clover-support-{rel_slug.lower()}-tennessee.html" class="related-link">Clover Support {rel_name}, TN</a>"""

    # Disclaimer
    disclaimer = "CapClover is an independent business funding and merchant services provider. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or First Data Corporation. Clover is a registered trademark of Clover Network, LLC. The information provided on this page is for general informational purposes only. Results may vary. Business funding subject to approval and terms."

    year = datetime.now().year

    # Read template
    template_path = (
        "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
    )
    with open(template_path, "r") as f:
        template = f.read()

    # Replace placeholders
    html = template.replace("{{page_title}}", page_title)
    html = html.replace("{{meta_description}}", meta_description)
    html = html.replace("{{keywords}}", keywords)
    html = html.replace("{{slug}}", slug)
    html = html.replace("{{h1_title}}", h1_title)
    html = html.replace("{{empathy_text}}", empathy_text)
    html = html.replace("{{phone_number}}", PHONE_NUMBER)
    html = html.replace("{{fix_steps}}", fix_steps)
    html = html.replace("{{faq_html}}", faq_html)
    html = html.replace("{{faq_schema}}", faq_schema)
    html = html.replace("{{related_links}}", related_links)
    html = html.replace("{{disclaimer}}", disclaimer)
    html = html.replace("{{year}}", str(year))

    # Write output file
    output_path = os.path.join(
        OUTPUT_DIR, f"clover-support-{city_slug.lower()}-tennessee.html"
    )
    with open(output_path, "w") as f:
        f.write(html)

    return output_path


def main():
    """Generate all Tennessee city pages."""
    print(f"Generating {len(TENNESSEE_CITIES)} Tennessee city pages...")

    for city_slug, city_name in TENNESSEE_CITIES:
        output_path = generate_page(city_slug, city_name)
        print(f"  Created: {os.path.basename(output_path)}")

    print(f"\nDone! Generated {len(TENNESSEE_CITIES)} pages in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
