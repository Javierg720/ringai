#!/usr/bin/env python3
"""Generate 50 Indiana city SEO landing pages for CapClover"""

import os
from datetime import datetime

# Template path
TEMPLATE_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

# Phone number
PHONE = "(971) 408-0163"

# Indiana cities
CITIES = [
    ("Indianapolis", "Indianapolis"),
    ("Fort-Wayne", "Fort Wayne"),
    ("Evansville", "Evansville"),
    ("South-Bend", "South Bend"),
    ("Carmel", "Carmel"),
    ("Fishers", "Fishers"),
    ("Bloomington-IN", "Bloomington"),
    ("Hammond", "Hammond"),
    ("Gary", "Gary"),
    ("Lafayette", "Lafayette"),
    ("Muncie", "Muncie"),
    ("Terre-Haute", "Terre Haute"),
    ("Noblesville", "Noblesville"),
    ("Kokomo", "Kokomo"),
    ("Anderson", "Anderson"),
    ("Greenwood", "Greenwood"),
    ("Elkhart", "Elkhart"),
    ("Mishawaka", "Mishawaka"),
    ("Lawrence", "Lawrence"),
    ("Jeffersonville", "Jeffersonville"),
    ("Columbus-IN", "Columbus"),
    ("Portage", "Portage"),
    ("New-Albany", "New Albany"),
    ("Richmond-IN", "Richmond"),
    ("Westfield", "Westfield"),
    ("Valparaiso", "Valparaiso"),
    ("Goshen", "Goshen"),
    ("Michigan-City", "Michigan City"),
    ("Merrillville", "Merrillville"),
    ("Crown-Point", "Crown Point"),
    ("Schererville", "Schererville"),
    ("Hobart", "Hobart"),
    ("Marion", "Marion"),
    ("East-Chicago", "East Chicago"),
    ("Highland", "Highland"),
    ("Granger", "Granger"),
    ("Franklin-IN", "Franklin"),
    ("Plainfield", "Plainfield"),
    ("Zionsville", "Zionsville"),
    ("Brownsburg", "Brownsburg"),
    ("Avon", "Avon"),
    ("Greenfield-IN", "Greenfield"),
    ("Clarksville", "Clarksville"),
    ("Seymour", "Seymour"),
    ("Shelbyville-IN", "Shelbyville"),
    ("New-Castle-IN", "New Castle"),
    ("Logansport", "Logansport"),
    ("Bedford-IN", "Bedford"),
    ("Vincennes", "Vincennes"),
    ("Jasper", "Jasper"),
]

def get_nearby_cities(current_slug, all_cities, count=4):
    """Get nearby cities for related links"""
    idx = next((i for i, c in enumerate(all_cities) if c[0] == current_slug), 0)
    nearby = []
    # Get cities before and after
    for offset in [1, 2, -1, -2, 3, -3]:
        new_idx = (idx + offset) % len(all_cities)
        if all_cities[new_idx][0] != current_slug and len(nearby) < count:
            nearby.append(all_cities[new_idx])
    return nearby[:count]

def generate_page(city_slug, city_name):
    """Generate a single city page"""
    
    # Read template
    with open(TEMPLATE_PATH, 'r') as f:
        template = f.read()
    
    # Page content
    page_title = f"Clover POS Support in {city_name}, Indiana"
    meta_description = f"Need Clover POS support in {city_name}, IN? Get instant help with Clover issues or discover CapClover - business funding up to $500K with dedicated support. Call {PHONE}"
    keywords = f"Clover support {city_name}, Clover POS help Indiana, Clover problems {city_name} IN, Clover alternative {city_name}, business funding {city_name} Indiana"
    slug = f"clover-support-{city_slug.lower()}-indiana"
    h1_title = f"Clover POS Support in {city_name}, Indiana"
    empathy_text = f"Dealing with Clover POS issues in {city_name}? You're not alone. Many Indiana business owners face long hold times, unresponsive support, and frustrating technical problems. We're here to help you troubleshoot - or show you a better alternative with dedicated support."
    
    # Fix steps
    fix_steps = """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Power off your Clover station completely (hold power button for 10 seconds), wait 30 seconds, then power back on. This resolves 60% of common issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Verify your WiFi or ethernet is working. Try loading a webpage on another device. If internet is down, Clover will have issues processing transactions.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear the Clover Cache</h3>
                    <p>Go to Settings > Apps > Select the problematic app > Clear Cache. This can resolve freezing and slow performance issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Check for Software Updates</h3>
                    <p>Go to Settings > About > System Updates. Outdated software is a common cause of Clover malfunctions.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Still Stuck? Call Your Dedicated Rep</h3>
                    <p>Skip the Clover call center. Call <a href="tel:+19714080163" style="color:#1a5f2a;font-weight:bold;">(971) 408-0163</a> to speak directly with your assigned representative about switching to CapClover.</p>
                </div>
            </div>"""
    
    # FAQ content
    faqs = [
        {
            "q": f"How do I get Clover support in {city_name}, Indiana?",
            "a": f"You can call Clover's general support line, but many {city_name} business owners report long hold times. For faster service, consider CapClover where you get a dedicated rep's direct phone number - call {PHONE}."
        },
        {
            "q": "What should I do if my Clover POS is frozen?",
            "a": "First, try a hard restart by holding the power button for 10 seconds. If the problem persists, check for software updates and clear the app cache. Still having issues? Call us at " + PHONE + " for immediate assistance."
        },
        {
            "q": f"Is there a Clover alternative for {city_name} businesses?",
            "a": f"Yes! CapClover offers {city_name} businesses a better experience with dedicated account managers, transparent pricing, and business funding up to $500,000. No more call center runaround."
        },
        {
            "q": "How much business funding can I get through CapClover?",
            "a": "CapClover offers business funding from $10,000 to $500,000 with same-day decisions. Unlike traditional lenders, we work with businesses of all credit profiles and don't require perfect credit scores."
        },
        {
            "q": "Why do so many business owners switch from Clover to CapClover?",
            "a": "The top reasons are: dedicated support (your own rep's direct line, not a call center), transparent pricing with no hidden fees, flexible contract terms, and access to business funding up to $500K."
        }
    ]
    
    # Generate FAQ HTML
    faq_html = ""
    for faq in faqs:
        faq_html += f'''
            <div class="faq-item">
                <div class="faq-question">{faq["q"]}</div>
                <div class="faq-answer">{faq["a"]}</div>
            </div>'''
    
    # Generate FAQ Schema
    faq_schema_items = []
    for faq in faqs:
        escaped_q = faq["q"].replace('"', '\\"')
        escaped_a = faq["a"].replace('"', '\\"')
        faq_schema_items.append(f'''{{
                "@type": "Question",
                "name": "{escaped_q}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{escaped_a}"
                }}
            }}''')
    faq_schema = ",\n            ".join(faq_schema_items)
    
    # Related links
    nearby = get_nearby_cities(city_slug, CITIES)
    related_links = ""
    for nearby_slug, nearby_name in nearby:
        related_links += f'''
                <a href="clover-support-{nearby_slug.lower()}-indiana.html" class="related-link">Clover Support in {nearby_name}, IN</a>'''
    # Add general help topics
    related_links += '''
                <a href="clover-pos-not-working.html" class="related-link">Clover POS Not Working</a>
                <a href="clover-payment-declined.html" class="related-link">Clover Payment Declined</a>'''
    
    # Disclaimer
    disclaimer = "CapClover is an independent business funding provider and is not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. Clover&reg; is a registered trademark of Clover Network, LLC. Any references to Clover products or services are for informational purposes only. CapClover provides business funding and merchant services as a separate entity. Results may vary. Funding subject to approval and terms."
    
    # Replace placeholders
    html = template.replace("{{meta_description}}", meta_description)
    html = html.replace("{{keywords}}", keywords)
    html = html.replace("{{page_title}}", page_title)
    html = html.replace("{{slug}}", slug)
    html = html.replace("{{faq_schema}}", faq_schema)
    html = html.replace("{{phone_number}}", PHONE)
    html = html.replace("{{h1_title}}", h1_title)
    html = html.replace("{{empathy_text}}", empathy_text)
    html = html.replace("{{fix_steps}}", fix_steps)
    html = html.replace("{{faq_html}}", faq_html)
    html = html.replace("{{related_links}}", related_links)
    html = html.replace("{{disclaimer}}", disclaimer)
    html = html.replace("{{year}}", str(datetime.now().year))
    
    # Update sticky CTA message
    html = html.replace("Skip the call center - reach your dedicated rep directly", "Skip the call center - reach your dedicated rep directly")
    
    # Write file
    filename = f"clover-support-{city_slug.lower()}-indiana.html"
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'w') as f:
        f.write(html)
    
    return filename

def main():
    """Generate all Indiana city pages"""
    print(f"Generating {len(CITIES)} Indiana city pages...")
    
    generated = []
    for city_slug, city_name in CITIES:
        filename = generate_page(city_slug, city_name)
        generated.append(filename)
        print(f"  Created: {filename}")
    
    print(f"\nSuccessfully generated {len(generated)} pages in {OUTPUT_DIR}")
    return generated

if __name__ == "__main__":
    main()
