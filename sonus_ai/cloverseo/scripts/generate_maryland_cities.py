#!/usr/bin/env python3
"""Generate 50 Maryland city SEO landing pages for CapClover."""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
TEMPLATE_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
YEAR = datetime.now().year

# Maryland cities list
CITIES = [
    "Baltimore", "Frederick", "Rockville", "Gaithersburg", "Bowie",
    "Hagerstown", "Annapolis", "College-Park", "Salisbury", "Laurel",
    "Greenbelt", "Cumberland", "Westminster", "Hyattsville", "Takoma-Park",
    "Easton", "Elkton", "Havre-de-Grace", "Cambridge", "Pocomoke-City",
    "La-Plata", "Lexington-Park", "Waldorf", "Clinton", "Severn",
    "Odenton", "Columbia-MD", "Ellicott-City", "Catonsville", "Dundalk",
    "Towson", "Pikesville", "Owings-Mills", "Reisterstown", "Randallstown",
    "Lutherville", "Timonium", "Cockeysville", "Hunt-Valley", "Glen-Burnie",
    "Pasadena-MD", "Severna-Park", "Arnold", "Crofton", "Gambrills",
    "Bel-Air", "Aberdeen", "Edgewood", "Joppa", "Middle-River"
]

def get_display_name(city_slug):
    """Convert slug to display name."""
    # Handle special cases
    special_cases = {
        "Columbia-MD": "Columbia",
        "Pasadena-MD": "Pasadena",
        "Havre-de-Grace": "Havre de Grace",
        "La-Plata": "La Plata",
        "College-Park": "College Park",
        "Takoma-Park": "Takoma Park",
        "Pocomoke-City": "Pocomoke City",
        "Lexington-Park": "Lexington Park",
        "Ellicott-City": "Ellicott City",
        "Owings-Mills": "Owings Mills",
        "Hunt-Valley": "Hunt Valley",
        "Glen-Burnie": "Glen Burnie",
        "Severna-Park": "Severna Park",
        "Bel-Air": "Bel Air",
        "Middle-River": "Middle River"
    }
    if city_slug in special_cases:
        return special_cases[city_slug]
    return city_slug.replace("-", " ")

def get_nearby_cities(city_slug, all_cities):
    """Get 4 nearby cities for related links."""
    idx = all_cities.index(city_slug)
    nearby = []
    # Get 2 before and 2 after, wrapping around
    for offset in [-2, -1, 1, 2]:
        nearby_idx = (idx + offset) % len(all_cities)
        nearby.append(all_cities[nearby_idx])
    return nearby

def generate_fix_steps(city_name):
    """Generate fix steps HTML."""
    steps = [
        ("Restart Your Clover Device", f"Power off your Clover completely, wait 30 seconds, then power it back on. This resolves most common issues {city_name} merchants experience with frozen screens or slow performance."),
        ("Check Your Internet Connection", f"Ensure your WiFi or ethernet is working properly. Many Clover problems in {city_name} businesses stem from connectivity issues. Try running a speed test."),
        ("Clear the Clover Cache", "Go to Settings > Apps > Clover > Clear Cache. This can fix app crashes and performance issues without losing your data."),
        ("Update Your Software", f"Check for pending updates in Settings > About > System Updates. Outdated software causes many issues {city_name} merchants report."),
        ("Contact Support", f"If these steps don't work, you may need professional help. {city_name} business owners can call our dedicated support line for immediate assistance.")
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

def generate_faq_html(city_name):
    """Generate FAQ HTML."""
    faqs = [
        (f"What should I do if my Clover system isn't working in {city_name}?", 
         f"First, try the quick fixes above - restart your device, check internet connectivity, and clear cache. If problems persist, {city_name} merchants can call our dedicated support line at {PHONE_NUMBER} for immediate assistance."),
        (f"How do I get Clover support in {city_name}, Maryland?",
         f"While Clover has general support, {city_name} business owners often experience long wait times. CapClover offers dedicated rep support - call {PHONE_NUMBER} to skip the call center and speak directly with your assigned representative."),
        (f"Can I switch from Clover to another POS system in {city_name}?",
         f"Yes! Many {city_name} businesses are switching to alternatives with better support and funding options. CapClover offers business funding up to $500,000 with same-day decisions and dedicated account managers."),
        (f"What are common Clover problems {city_name} businesses face?",
         f"Common issues include payment processing errors, software glitches, poor customer support, hidden fees, and difficulty getting business funding. CapClover addresses all these concerns with transparent pricing and dedicated support.")
    ]
    
    html = ""
    for q, a in faqs:
        html += f'''
            <div class="faq-item">
                <div class="faq-question">{q}</div>
                <div class="faq-answer">{a}</div>
            </div>'''
    return html

def generate_faq_schema(city_name):
    """Generate FAQ schema JSON."""
    faqs = [
        (f"What should I do if my Clover system isn't working in {city_name}?", 
         f"First, try restarting your device, checking internet connectivity, and clearing cache. If problems persist, {city_name} merchants can call our dedicated support line at {PHONE_NUMBER} for immediate assistance."),
        (f"How do I get Clover support in {city_name}, Maryland?",
         f"While Clover has general support, {city_name} business owners often experience long wait times. CapClover offers dedicated rep support - call {PHONE_NUMBER} to skip the call center and speak directly with your assigned representative."),
        (f"Can I switch from Clover to another POS system in {city_name}?",
         f"Yes! Many {city_name} businesses are switching to alternatives with better support and funding options. CapClover offers business funding up to $500,000 with same-day decisions."),
        (f"What are common Clover problems {city_name} businesses face?",
         f"Common issues include payment processing errors, software glitches, poor customer support, hidden fees, and difficulty getting business funding.")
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

def generate_related_links(city_slug, all_cities):
    """Generate related links HTML."""
    nearby = get_nearby_cities(city_slug, all_cities)
    html = ""
    for nearby_city in nearby:
        display_name = get_display_name(nearby_city)
        html += f'''
                <a href="clover-support-{nearby_city.lower()}-maryland.html" class="related-link">
                    Clover Support {display_name}, MD
                </a>'''
    return html

def generate_page(city_slug, template):
    """Generate a single city page."""
    city_name = get_display_name(city_slug)
    slug = f"clover-support-{city_slug.lower()}-maryland"
    
    # Prepare replacements
    replacements = {
        "{{meta_description}}": f"Clover POS support for {city_name}, Maryland businesses. Get instant help with Clover issues, troubleshooting, and discover better alternatives. Call {PHONE_NUMBER} for dedicated rep support.",
        "{{keywords}}": f"Clover support {city_name}, Clover help {city_name} MD, Clover problems Maryland, Clover alternative {city_name}, POS support {city_name} Maryland, Clover customer service {city_name}",
        "{{page_title}}": f"Clover Support {city_name}, Maryland",
        "{{slug}}": slug,
        "{{phone_number}}": PHONE_NUMBER,
        "{{h1_title}}": f"Clover Support for {city_name}, Maryland Businesses",
        "{{empathy_text}}": f"Dealing with Clover issues at your {city_name} business? We understand how frustrating it can be when your POS system isn't working properly. Whether you're facing payment processing problems, software glitches, or just need reliable support, we're here to help {city_name} merchants get back to business fast.",
        "{{fix_steps}}": generate_fix_steps(city_name),
        "{{faq_html}}": generate_faq_html(city_name),
        "{{faq_schema}}": generate_faq_schema(city_name),
        "{{related_links}}": generate_related_links(city_slug, CITIES),
        "{{disclaimer}}": f"CapClover is an independent business funding and merchant services company. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or First Data Corporation. Clover® is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information for {city_name}, Maryland business owners. For official Clover support, please contact Clover directly. Business funding subject to approval. Terms and conditions apply.",
        "{{year}}": str(YEAR)
    }
    
    # Apply replacements
    content = template
    for key, value in replacements.items():
        content = content.replace(key, value)
    
    return content

def main():
    """Generate all Maryland city pages."""
    # Read template
    with open(TEMPLATE_PATH, 'r') as f:
        template = f.read()
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Generate pages
    generated = []
    for city in CITIES:
        content = generate_page(city, template)
        filename = f"clover-support-{city.lower()}-maryland.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        with open(filepath, 'w') as f:
            f.write(content)
        
        generated.append(filename)
        print(f"Generated: {filename}")
    
    print(f"\n✓ Successfully generated {len(generated)} Maryland city pages!")
    return generated

if __name__ == "__main__":
    main()
