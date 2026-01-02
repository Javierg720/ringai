#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for CapClover targeting Colorado cities.
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"

# Colorado cities with their display names and slug names
COLORADO_CITIES = [
    ("Denver", "denver"),
    ("Colorado Springs", "colorado-springs"),
    ("Aurora", "aurora-co"),
    ("Fort Collins", "fort-collins"),
    ("Lakewood", "lakewood-co"),
    ("Thornton", "thornton"),
    ("Arvada", "arvada"),
    ("Westminster", "westminster"),
    ("Pueblo", "pueblo"),
    ("Centennial", "centennial"),
    ("Boulder", "boulder"),
    ("Greeley", "greeley"),
    ("Longmont", "longmont"),
    ("Loveland", "loveland"),
    ("Grand Junction", "grand-junction"),
    ("Broomfield", "broomfield"),
    ("Castle Rock", "castle-rock"),
    ("Commerce City", "commerce-city"),
    ("Parker", "parker"),
    ("Littleton", "littleton"),
    ("Northglenn", "northglenn"),
    ("Brighton", "brighton"),
    ("Englewood", "englewood"),
    ("Wheat Ridge", "wheat-ridge"),
    ("Fountain", "fountain"),
    ("Lafayette", "lafayette"),
    ("Windsor", "windsor"),
    ("Erie", "erie"),
    ("Evans", "evans"),
    ("Louisville", "louisville"),
    ("Durango", "durango"),
    ("Montrose", "montrose"),
    ("Cañon City", "canon-city"),
    ("Sterling", "sterling"),
    ("Delta", "delta"),
    ("Alamosa", "alamosa"),
    ("Trinidad", "trinidad"),
    ("Fort Morgan", "fort-morgan"),
    ("Glenwood Springs", "glenwood-springs"),
    ("Steamboat Springs", "steamboat-springs"),
    ("Fruita", "fruita"),
    ("Craig", "craig"),
    ("Rifle", "rifle"),
    ("Cortez", "cortez"),
    ("Salida", "salida"),
    ("Lamar", "lamar"),
    ("Vail", "vail"),
    ("Aspen", "aspen"),
    ("Breckenridge", "breckenridge"),
    ("Telluride", "telluride"),
]

def get_template():
    with open(TEMPLATE_PATH, 'r') as f:
        return f.read()

def generate_fix_steps():
    """Generate the fix steps HTML"""
    return """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Hold the power button for 10 seconds until it shuts off completely. Wait 30 seconds, then power back on. This clears temporary glitches and refreshes the connection.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Verify your WiFi or Ethernet is working. Try loading a webpage on another device. If the internet is down, restart your router and wait 2 minutes.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear the Clover Cache</h3>
                    <p>Go to Settings > Apps > Clover > Clear Cache. This often resolves slow performance, freezing, and display issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Check for Software Updates</h3>
                    <p>Go to Settings > About > System Updates. Outdated software causes many common issues. Install any available updates.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Still Stuck? Talk to a Real Person</h3>
                    <p>If these steps didn't help, you're dealing with a deeper issue. Call <strong>(971) 408-0163</strong> to speak with a dedicated rep who can help - not a call center.</p>
                </div>
            </div>
"""

def generate_faq_html(city_name):
    """Generate FAQ HTML for a specific city"""
    return f"""
            <div class="faq-item">
                <div class="faq-question">How do I get Clover support in {city_name}?</div>
                <div class="faq-answer">Clover's official support can be reached at 1-866-850-9656, but many {city_name} business owners report long wait times and unhelpful responses. For faster, personalized assistance, call CapClover at (971) 408-0163 to speak directly with a dedicated representative.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Why is my Clover POS not working in {city_name}?</div>
                <div class="faq-answer">Common issues include internet connectivity problems, outdated software, or hardware malfunctions. Try restarting your device, checking your internet connection, and clearing the app cache. If problems persist, it may be time to consider alternative solutions.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Can I get business funding if I'm having Clover issues?</div>
                <div class="faq-answer">Yes! CapClover offers business funding up to $500,000 for {city_name} businesses, regardless of your current POS provider. We offer same-day decisions and flexible terms. Call (971) 408-0163 to learn more.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">What are alternatives to Clover in {city_name}, Colorado?</div>
                <div class="faq-answer">{city_name} businesses have several options including Square, Toast, TouchBistro, and CapClover's partner solutions. Each has different strengths depending on your business type. Call us to discuss which solution best fits your needs.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">How fast can I get approved for business funding?</div>
                <div class="faq-answer">CapClover offers same-day funding decisions for {city_name} businesses. Unlike traditional lenders that take weeks, we understand that business owners need quick access to capital. Pre-qualify online or call (971) 408-0163.</div>
            </div>
"""

def generate_faq_schema(city_name):
    """Generate FAQ schema JSON for SEO"""
    faqs = [
        {
            "question": f"How do I get Clover support in {city_name}?",
            "answer": f"Clover's official support can be reached at 1-866-850-9656, but many {city_name} business owners report long wait times. For faster assistance, call CapClover at (971) 408-0163 to speak directly with a dedicated representative."
        },
        {
            "question": f"Why is my Clover POS not working in {city_name}?",
            "answer": "Common issues include internet connectivity problems, outdated software, or hardware malfunctions. Try restarting your device, checking your internet connection, and clearing the app cache."
        },
        {
            "question": "Can I get business funding if I'm having Clover issues?",
            "answer": f"Yes! CapClover offers business funding up to $500,000 for {city_name} businesses with same-day decisions and flexible terms. Call (971) 408-0163 to learn more."
        },
        {
            "question": f"What are alternatives to Clover in {city_name}, Colorado?",
            "answer": f"{city_name} businesses have several options including Square, Toast, TouchBistro, and CapClover's partner solutions."
        },
        {
            "question": "How fast can I get approved for business funding?",
            "answer": f"CapClover offers same-day funding decisions for {city_name} businesses. Pre-qualify online or call (971) 408-0163."
        }
    ]
    
    schema_items = []
    for faq in faqs:
        schema_items.append(f'''{{
                "@type": "Question",
                "name": "{faq['question']}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{faq['answer']}"
                }}
            }}''')
    
    return ",\n            ".join(schema_items)

def generate_related_links(current_city_slug, city_list):
    """Generate related links to other Colorado city pages"""
    links = []
    count = 0
    for city_name, city_slug in city_list:
        if city_slug != current_city_slug and count < 6:
            links.append(f'<a href="clover-support-{city_slug}-colorado.html" class="related-link">Clover Support {city_name}, CO</a>')
            count += 1
    return "\n                ".join(links)

def generate_page(city_name, city_slug, template, city_list):
    """Generate a single city page"""
    
    # Content variables
    page_title = f"Clover Support {city_name}, Colorado"
    h1_title = f"Clover Support in {city_name}, Colorado - Quick Fixes & Better Alternatives"
    meta_description = f"Having Clover POS issues in {city_name}, CO? Get quick fixes, troubleshooting tips, and discover better alternatives. Call (971) 408-0163 for dedicated support."
    keywords = f"clover support {city_name}, clover pos {city_name} colorado, clover help {city_name} co, clover customer service colorado, pos system {city_name}, clover alternatives {city_name}"
    empathy_text = f"We know how frustrating it is when your Clover system isn't working and you can't reach anyone who can help. {city_name} business owners deserve better than endless hold times and scripted responses. Whether you need immediate troubleshooting help or you're ready to explore better options, we're here for you."
    slug = f"clover-support-{city_slug}-colorado"
    
    disclaimer = f"CapClover is an independent business funding and merchant services provider. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or First Data Corporation. Clover® is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information and alternative solutions for {city_name}, Colorado business owners. Funding amounts and approval are subject to qualification. Individual results may vary."
    
    # Replace template variables
    content = template
    content = content.replace("{{page_title}}", page_title)
    content = content.replace("{{h1_title}}", h1_title)
    content = content.replace("{{meta_description}}", meta_description)
    content = content.replace("{{keywords}}", keywords)
    content = content.replace("{{empathy_text}}", empathy_text)
    content = content.replace("{{slug}}", slug)
    content = content.replace("{{phone_number}}", PHONE_NUMBER)
    content = content.replace("{{fix_steps}}", generate_fix_steps())
    content = content.replace("{{faq_html}}", generate_faq_html(city_name))
    content = content.replace("{{faq_schema}}", generate_faq_schema(city_name))
    content = content.replace("{{related_links}}", generate_related_links(city_slug, city_list))
    content = content.replace("{{disclaimer}}", disclaimer)
    content = content.replace("{{year}}", str(datetime.now().year))
    
    # Also update the sticky CTA message
    content = content.replace("Skip the call center - reach your dedicated rep directly", "Skip the call center - reach your dedicated rep directly")
    
    return content

def main():
    # Load template
    template = get_template()
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Generate pages for each city
    generated_count = 0
    for city_name, city_slug in COLORADO_CITIES:
        content = generate_page(city_name, city_slug, template, COLORADO_CITIES)
        
        filename = f"clover-support-{city_slug}-colorado.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        with open(filepath, 'w') as f:
            f.write(content)
        
        print(f"Generated: {filename}")
        generated_count += 1
    
    print(f"\nTotal pages generated: {generated_count}")

if __name__ == "__main__":
    main()
