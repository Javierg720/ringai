#!/usr/bin/env python3
"""Generate SEO landing pages for Massachusetts cities."""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"

# Massachusetts cities with their URL slugs and display names
CITIES = [
    ("Boston", "Boston"),
    ("Worcester", "Worcester"),
    ("Springfield-MA", "Springfield"),
    ("Lowell", "Lowell"),
    ("Cambridge", "Cambridge"),
    ("New-Bedford", "New Bedford"),
    ("Brockton", "Brockton"),
    ("Quincy", "Quincy"),
    ("Lynn", "Lynn"),
    ("Fall-River", "Fall River"),
    ("Newton", "Newton"),
    ("Lawrence", "Lawrence"),
    ("Somerville", "Somerville"),
    ("Framingham", "Framingham"),
    ("Haverhill", "Haverhill"),
    ("Waltham", "Waltham"),
    ("Malden", "Malden"),
    ("Brookline", "Brookline"),
    ("Plymouth-MA", "Plymouth"),
    ("Medford", "Medford"),
    ("Taunton", "Taunton"),
    ("Chicopee", "Chicopee"),
    ("Weymouth", "Weymouth"),
    ("Revere", "Revere"),
    ("Peabody", "Peabody"),
    ("Methuen", "Methuen"),
    ("Barnstable", "Barnstable"),
    ("Pittsfield", "Pittsfield"),
    ("Attleboro", "Attleboro"),
    ("Everett", "Everett"),
    ("Salem-MA", "Salem"),
    ("Westfield", "Westfield"),
    ("Leominster", "Leominster"),
    ("Fitchburg", "Fitchburg"),
    ("Beverly", "Beverly"),
    ("Holyoke", "Holyoke"),
    ("Marlborough", "Marlborough"),
    ("Woburn", "Woburn"),
    ("Chelsea", "Chelsea"),
    ("Braintree", "Braintree"),
    ("Natick", "Natick"),
    ("Randolph-MA", "Randolph"),
    ("Watertown-MA", "Watertown"),
    ("Arlington", "Arlington"),
    ("Needham", "Needham"),
    ("Dedham", "Dedham"),
    ("Danvers", "Danvers"),
    ("Andover-MA", "Andover"),
    ("Lexington-MA", "Lexington"),
    ("Milton-MA", "Milton"),
]

def get_template():
    with open(TEMPLATE_PATH, 'r') as f:
        return f.read()

def generate_fix_steps(city):
    """Generate troubleshooting steps HTML."""
    steps = [
        ("Restart Your Clover Device", f"Power off your Clover terminal completely, wait 30 seconds, then power it back on. Many {city} business owners find this resolves 60% of common issues."),
        ("Check Your Internet Connection", f"Ensure your WiFi or ethernet connection is stable. Clover devices in {city} often experience issues during peak business hours due to network congestion."),
        ("Clear Cache and Refresh", f"Go to Settings > Apps > Clear Cache on your Clover device. This can resolve slow performance issues that many {city} merchants report."),
        ("Verify Payment Settings", f"Double-check your payment settings and merchant account status. Some {city} businesses experience processing issues after automatic updates."),
        ("Contact Support - Or Switch to Better Service", f"If issues persist, you can wait on hold with Clover support, or call CapClover at {PHONE_NUMBER} for immediate assistance and funding options up to $500,000."),
    ]
    
    html = ""
    for i, (title, desc) in enumerate(steps, 1):
        html += f'''
            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{desc}</p>
                </div>
            </div>'''
    return html

def generate_faq_html(city):
    """Generate FAQ section HTML."""
    faqs = [
        (f"Why is my Clover POS not working in {city}?", f"Common causes include internet connectivity issues, outdated software, or account verification problems. Many {city} business owners experience these issues, especially during busy periods. Try the quick fixes above, or call CapClover at {PHONE_NUMBER} for immediate support."),
        (f"How do I get Clover support in {city}, Massachusetts?", f"You can call Clover's general support line, but wait times are often 30+ minutes. For faster service, {city} business owners can call CapClover at {PHONE_NUMBER} - you'll reach your dedicated rep directly, not a call center."),
        ("What are alternatives to Clover for my business?", f"CapClover offers {city} businesses better support, transparent pricing, and access to business funding up to $500,000. Call {PHONE_NUMBER} to learn about switching options and same-day funding decisions."),
        (f"Can I get business funding in {city} if Clover denied me?", f"Yes! CapClover works with {city} businesses that have been denied elsewhere. We offer funding up to $500,000 with same-day decisions. Call {PHONE_NUMBER} to pre-qualify without affecting your credit score."),
        ("How long does it take to switch from Clover?", f"Most {city} businesses can switch within 24-48 hours. CapClover handles the transition seamlessly, and your dedicated rep will guide you through every step. Call {PHONE_NUMBER} to get started."),
    ]
    
    html = ""
    for q, a in faqs:
        html += f'''
            <div class="faq-item">
                <div class="faq-question">{q}</div>
                <div class="faq-answer">{a}</div>
            </div>'''
    return html

def generate_faq_schema(city):
    """Generate FAQ schema JSON for SEO."""
    faqs = [
        (f"Why is my Clover POS not working in {city}?", f"Common causes include internet connectivity issues, outdated software, or account verification problems. Many {city} business owners experience these issues. Try restarting your device, checking internet connection, and clearing cache."),
        (f"How do I get Clover support in {city}, Massachusetts?", f"You can call Clover's general support line, but wait times are often long. For faster service, {city} business owners can call CapClover at {PHONE_NUMBER} for dedicated support."),
        ("What are alternatives to Clover for my business?", f"CapClover offers {city} businesses better support, transparent pricing, and access to business funding up to $500,000 with same-day decisions."),
    ]
    
    schema_items = []
    for q, a in faqs:
        schema_items.append(f'''{{
                "@type": "Question",
                "name": "{q}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{a}"
                }}
            }}''')
    return ",\n            ".join(schema_items)

def generate_related_links(current_slug):
    """Generate related links to other Massachusetts city pages."""
    # Select a few nearby cities for related links
    all_cities = [c[0] for c in CITIES]
    current_idx = next((i for i, c in enumerate(CITIES) if c[0] == current_slug.replace("clover-support-", "").replace("-massachusetts", "")), 0)
    
    related = []
    for offset in [-2, -1, 1, 2, 3]:
        idx = (current_idx + offset) % len(all_cities)
        city_slug = all_cities[idx]
        city_name = CITIES[idx][1]
        if len(related) < 4:
            related.append((city_slug, city_name))
    
    html = ""
    for slug, name in related:
        html += f'<a href="clover-support-{slug.lower()}-massachusetts.html" class="related-link">Clover Support in {name}, MA</a>\n                '
    
    # Add some topic-related links
    html += '<a href="clover-pos-not-working.html" class="related-link">Clover POS Not Working - Quick Fixes</a>\n                '
    html += '<a href="clover-support-phone-number.html" class="related-link">Clover Support Phone Numbers</a>\n                '
    
    return html

def generate_page(city_slug, city_name):
    """Generate a complete HTML page for a city."""
    template = get_template()
    
    # Create all the replacement values
    replacements = {
        "{{meta_description}}": f"Having Clover POS issues in {city_name}, Massachusetts? Get fast support, troubleshooting help, and discover better alternatives. Call {PHONE_NUMBER} for dedicated service.",
        "{{keywords}}": f"Clover support {city_name}, Clover POS help {city_name} MA, Clover not working {city_name}, Clover alternative Massachusetts, POS system {city_name}, business funding {city_name} MA",
        "{{page_title}}": f"Clover Support {city_name}, Massachusetts",
        "{{slug}}": f"clover-support-{city_slug.lower()}-massachusetts",
        "{{phone_number}}": PHONE_NUMBER,
        "{{h1_title}}": f"Clover Support & Solutions for {city_name}, Massachusetts Businesses",
        "{{empathy_text}}": f"We understand the frustration of dealing with Clover issues when you're trying to run your {city_name} business. Whether your POS is down, you're facing unexpected fees, or you simply can't get through to support, you're not alone. Thousands of Massachusetts business owners face these same challenges daily. Below you'll find quick fixes to try, plus information about CapClover - a better alternative with dedicated support and business funding up to $500,000.",
        "{{fix_steps}}": generate_fix_steps(city_name),
        "{{faq_schema}}": generate_faq_schema(city_name),
        "{{faq_html}}": generate_faq_html(city_name),
        "{{related_links}}": generate_related_links(city_slug),
        "{{disclaimer}}": f"CapClover is an independent business services provider and is not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. All trademarks belong to their respective owners. The information on this page is for informational purposes only. Results may vary. Business funding subject to approval and underwriting. Services available to qualified {city_name}, Massachusetts businesses.",
        "{{year}}": str(datetime.now().year),
    }
    
    # Apply replacements
    page_content = template
    for key, value in replacements.items():
        page_content = page_content.replace(key, value)
    
    return page_content

def main():
    """Generate all Massachusetts city pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    generated = []
    for city_slug, city_name in CITIES:
        filename = f"clover-support-{city_slug.lower()}-massachusetts.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        page_content = generate_page(city_slug, city_name)
        
        with open(filepath, 'w') as f:
            f.write(page_content)
        
        generated.append(filename)
        print(f"Generated: {filename}")
    
    print(f"\n✓ Successfully generated {len(generated)} Massachusetts city pages")
    return generated

if __name__ == "__main__":
    main()
