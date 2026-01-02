#!/usr/bin/env python3
"""Generate Clover Down/Outage SEO pages for 50 cities."""

import os
from datetime import datetime

# Template path
TEMPLATE_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

# Phone number
PHONE_NUMBER = "(971) 408-0163"

# 50 cities for down/outage pages
CITIES = [
    "Topeka", "Waco", "Visalia", "Thousand-Oaks", "Elizabeth", "Gainesville", 
    "Simi-Valley", "Springfield-MO", "Columbia-SC", "Murfreesboro", "Hartford", 
    "Fullerton", "Denton", "West-Valley-City", "Sterling-Heights", "Midland", 
    "Warren", "Cedar-Rapids", "New-Haven", "Stamford", "Concord", "Carrollton", 
    "Coral-Springs", "Victorville", "Athens", "Norman", "Abilene", "Beaumont", 
    "Independence", "Provo", "Vallejo", "Round-Rock", "Pearland", "Columbia-MO", 
    "Ann-Arbor", "Richardson", "El-Monte", "Berkeley", "Lansing", "Fargo", 
    "Wilmington", "Arvada", "Inglewood", "Costa-Mesa", "Miami-Gardens", 
    "Manchester", "Cambridge", "Antioch", "High-Point", "Rochester-MN"
]

def get_display_name(city):
    """Convert slug format to display name."""
    return city.replace("-", " ")

def generate_page_content(city):
    """Generate all content for a city's down/outage page."""
    display_name = get_display_name(city)
    slug = f"clover-down-{city.lower()}"
    
    # Meta description
    meta_description = f"Is Clover POS down in {display_name}? Get quick fixes for Clover outages, system issues, and connection problems. Call {PHONE_NUMBER} for immediate help."
    
    # Keywords
    keywords = f"Clover down {display_name}, Clover outage {display_name}, Clover not working {display_name}, Clover system down, Clover POS issues {display_name}, Clover problems today"
    
    # Page title
    page_title = f"Clover Down in {display_name}? Quick Fixes & Support"
    
    # H1 title
    h1_title = f"Clover Down in {display_name}? Here's What to Do Right Now"
    
    # Empathy text
    empathy_text = f"We know how frustrating it is when your Clover system goes down in the middle of a busy day in {display_name}. Every minute of downtime means lost sales and frustrated customers. Let's get you back up and running fast."
    
    # Fix steps HTML
    fix_steps = """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Verify your WiFi or ethernet is working. Try loading a webpage on your phone using the same network. If the internet is down, restart your router and wait 2 minutes.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Power Cycle Your Clover Device</h3>
                    <p>Unplug your Clover device, wait 30 seconds, then plug it back in. This clears temporary glitches and forces a fresh connection to Clover's servers.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Check Clover's System Status</h3>
                    <p>Visit status.clover.com to see if there's a known outage affecting your region. If there is, you may need to wait for Clover to resolve it on their end.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Enable Offline Mode</h3>
                    <p>If your internet is down but Clover works, enable offline mode to continue taking payments. Go to Settings > Payment Settings > Offline Payments.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Contact Support - Or Get a Better Solution</h3>
                    <p>If nothing works, you can try Clover's support line (prepare for long hold times). Or call us at <strong>""" + PHONE_NUMBER + """</strong> to speak directly with your dedicated rep about switching to a more reliable solution.</p>
                </div>
            </div>
    """
    
    # FAQ content
    faq_items = [
        {
            "question": f"Why is my Clover down in {display_name}?",
            "answer": f"Clover outages in {display_name} can be caused by internet connectivity issues, Clover server problems, local power outages, or device-specific glitches. Check your internet first, then power cycle your device."
        },
        {
            "question": "How long do Clover outages typically last?",
            "answer": "Minor outages usually resolve within 15-30 minutes. Major system-wide outages can last several hours. You can check status.clover.com for real-time updates on known issues."
        },
        {
            "question": "Can I still take payments if Clover is down?",
            "answer": "Yes, if you've enabled offline mode. Clover can store transactions locally and process them once connectivity is restored. Go to Settings > Payment Settings to enable this feature."
        },
        {
            "question": f"Is there a Clover alternative with better uptime in {display_name}?",
            "answer": f"Yes! Many {display_name} businesses are switching to more reliable POS systems with dedicated support. Call {PHONE_NUMBER} to learn about options with 99.9% uptime guarantees."
        },
        {
            "question": "Why is Clover support so hard to reach?",
            "answer": "Clover routes calls through large call centers with long wait times. With CapClover, you get a dedicated rep's direct line - no hold times, no transfers, just immediate help when you need it."
        }
    ]
    
    # Generate FAQ HTML
    faq_html = ""
    for faq in faq_items:
        faq_html += f"""
            <div class="faq-item">
                <div class="faq-question">{faq['question']}</div>
                <div class="faq-answer">{faq['answer']}</div>
            </div>
        """
    
    # Generate FAQ Schema JSON
    faq_schema_items = []
    for faq in faq_items:
        escaped_answer = faq['answer'].replace('"', '\\"')
        faq_schema_items.append(f'''{{
                "@type": "Question",
                "name": "{faq['question']}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{escaped_answer}"
                }}
            }}''')
    faq_schema = ",\n            ".join(faq_schema_items)
    
    # Related links
    related_links = f"""
                <a href="clover-support-{city.lower()}.html" class="related-link">Clover Support in {display_name}</a>
                <a href="clover-not-working-{city.lower()}.html" class="related-link">Clover Not Working in {display_name}</a>
                <a href="clover-alternative-{city.lower()}.html" class="related-link">Best Clover Alternatives in {display_name}</a>
                <a href="clover-customer-service.html" class="related-link">Clover Customer Service Issues</a>
    """
    
    # Disclaimer
    disclaimer = f"CapClover is not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. Clover&reg; is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information for businesses in {display_name} experiencing POS system issues. Results may vary. Business funding subject to approval and underwriting criteria."
    
    return {
        "meta_description": meta_description,
        "keywords": keywords,
        "page_title": page_title,
        "slug": slug,
        "h1_title": h1_title,
        "empathy_text": empathy_text,
        "fix_steps": fix_steps,
        "faq_html": faq_html,
        "faq_schema": faq_schema,
        "related_links": related_links,
        "disclaimer": disclaimer,
        "phone_number": PHONE_NUMBER,
        "year": datetime.now().year
    }

def generate_page(city, template):
    """Generate a single page for a city."""
    content = generate_page_content(city)
    
    # Replace all placeholders
    html = template
    html = html.replace("{{meta_description}}", content["meta_description"])
    html = html.replace("{{keywords}}", content["keywords"])
    html = html.replace("{{page_title}}", content["page_title"])
    html = html.replace("{{slug}}", content["slug"])
    html = html.replace("{{h1_title}}", content["h1_title"])
    html = html.replace("{{empathy_text}}", content["empathy_text"])
    html = html.replace("{{fix_steps}}", content["fix_steps"])
    html = html.replace("{{faq_html}}", content["faq_html"])
    html = html.replace("{{faq_schema}}", content["faq_schema"])
    html = html.replace("{{related_links}}", content["related_links"])
    html = html.replace("{{disclaimer}}", content["disclaimer"])
    html = html.replace("{{phone_number}}", content["phone_number"])
    html = html.replace("{{year}}", str(content["year"]))
    
    # Update the sticky CTA message
    html = html.replace(
        '<span class="message">Skip the call center - reach your dedicated rep directly</span>',
        '<span class="message">Skip the call center - reach your dedicated rep directly</span>'
    )
    
    return html

def main():
    # Read template
    with open(TEMPLATE_PATH, 'r') as f:
        template = f.read()
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Generate pages
    generated = []
    for city in CITIES:
        html = generate_page(city, template)
        filename = f"clover-down-{city.lower()}.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        with open(filepath, 'w') as f:
            f.write(html)
        
        generated.append(filename)
        print(f"Generated: {filename}")
    
    print(f"\n✓ Successfully generated {len(generated)} pages in {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
