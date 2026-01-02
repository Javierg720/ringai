#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for CapClover targeting Georgia cities.
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
YEAR = datetime.now().year

# Georgia cities list
GEORGIA_CITIES = [
    "Atlanta",
    "Augusta",
    "Columbus-GA",
    "Macon",
    "Savannah",
    "Athens",
    "Sandy-Springs",
    "Roswell",
    "Johns-Creek",
    "Albany",
    "Alpharetta",
    "Marietta",
    "Warner-Robins",
    "Smyrna",
    "Valdosta",
    "Dunwoody",
    "Brookhaven",
    "Peachtree-Corners",
    "Gainesville",
    "Newnan",
    "Milton",
    "Douglasville",
    "Lawrenceville",
    "Woodstock",
    "Kennesaw",
    "Statesboro",
    "Dalton",
    "Hinesville",
    "Rome",
    "Pooler",
    "Carrollton",
    "Canton",
    "Acworth",
    "Griffin",
    "McDonough",
    "Suwanee",
    "Duluth",
    "Sugar-Hill",
    "Snellville",
    "Chamblee",
    "Tucker",
    "Decatur",
    "East-Point",
    "Cartersville",
    "Fayetteville",
    "Peachtree-City",
    "Stockbridge",
    "Conyers",
    "Covington",
    "Forest-Park",
]


def get_display_name(city_slug):
    """Convert city slug to display name."""
    # Handle special cases
    if city_slug == "Columbus-GA":
        return "Columbus"
    elif city_slug == "Johns-Creek":
        return "Johns Creek"
    elif city_slug == "Sandy-Springs":
        return "Sandy Springs"
    elif city_slug == "Warner-Robins":
        return "Warner Robins"
    elif city_slug == "Peachtree-Corners":
        return "Peachtree Corners"
    elif city_slug == "Sugar-Hill":
        return "Sugar Hill"
    elif city_slug == "East-Point":
        return "East Point"
    elif city_slug == "Peachtree-City":
        return "Peachtree City"
    elif city_slug == "Forest-Park":
        return "Forest Park"
    else:
        return city_slug.replace("-", " ")


def generate_faq_schema(city):
    """Generate FAQ schema JSON for a city."""
    faqs = [
        {
            "question": f"How do I contact Clover support in {city}, Georgia?",
            "answer": f"While Clover's official support often has long hold times, {city} business owners can call CapClover directly at {PHONE_NUMBER} for immediate assistance. Skip the call center - reach your dedicated rep directly.",
        },
        {
            "question": f"What are the best Clover alternatives for {city} businesses?",
            "answer": f"CapClover offers {city}, GA businesses a superior alternative with dedicated support, transparent pricing, and business funding up to $500,000. Unlike Clover, you get your own assigned representative.",
        },
        {
            "question": f"Can I get business funding if I'm having Clover issues in {city}?",
            "answer": f"Yes! CapClover provides {city} businesses with funding up to $500,000, same-day decisions, and flexible terms - all with a dedicated representative instead of a call center.",
        },
        {
            "question": f"Why do {city} business owners switch from Clover to CapClover?",
            "answer": f"Common reasons include Clover's unresponsive support, hidden fees, and limited funding options. {city} business owners prefer CapClover's direct rep line, transparent pricing, and fast funding.",
        },
    ]

    schema_items = []
    for faq in faqs:
        schema_items.append(f'''{{
                "@type": "Question",
                "name": "{faq["question"]}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{faq["answer"]}"
                }}
            }}''')

    return ",\n            ".join(schema_items)


def generate_faq_html(city):
    """Generate FAQ HTML for a city."""
    faqs = [
        {
            "question": f"How do I contact Clover support in {city}, Georgia?",
            "answer": f"While Clover's official support often has long hold times, {city} business owners can call CapClover directly at {PHONE_NUMBER} for immediate assistance. Skip the call center - reach your dedicated rep directly.",
        },
        {
            "question": f"What are the best Clover alternatives for {city} businesses?",
            "answer": f"CapClover offers {city}, GA businesses a superior alternative with dedicated support, transparent pricing, and business funding up to $500,000. Unlike Clover, you get your own assigned representative.",
        },
        {
            "question": f"Can I get business funding if I'm having Clover issues in {city}?",
            "answer": f"Yes! CapClover provides {city} businesses with funding up to $500,000, same-day decisions, and flexible terms - all with a dedicated representative instead of a call center.",
        },
        {
            "question": f"Why do {city} business owners switch from Clover to CapClover?",
            "answer": f"Common reasons include Clover's unresponsive support, hidden fees, and limited funding options. {city} business owners prefer CapClover's direct rep line, transparent pricing, and fast funding.",
        },
    ]

    html_items = []
    for faq in faqs:
        html_items.append(f"""<div class="faq-item">
                <div class="faq-question">{faq["question"]}</div>
                <div class="faq-answer">{faq["answer"]}</div>
            </div>""")

    return "\n            ".join(html_items)


def generate_fix_steps(city):
    """Generate troubleshooting steps HTML."""
    steps = [
        {
            "title": "Restart Your Clover Device",
            "description": f"Power off your Clover device completely, wait 30 seconds, then power it back on. This resolves most common issues for {city} businesses.",
        },
        {
            "title": "Check Your Internet Connection",
            "description": "Ensure your WiFi or ethernet connection is stable. Try disconnecting and reconnecting, or test with a mobile hotspot.",
        },
        {
            "title": "Clear the Clover Cache",
            "description": "Go to Settings > Apps > Clover > Clear Cache. This can fix slow performance and glitches without losing your data.",
        },
        {
            "title": "Update Your Software",
            "description": "Check for pending updates in Settings > About > Software Updates. Outdated software causes many reported issues.",
        },
        {
            "title": "Still Need Help?",
            "description": f"If these steps don't resolve your issue, {city} business owners can call CapClover at {PHONE_NUMBER} for immediate support from a dedicated representative - not a call center.",
        },
    ]

    html_items = []
    for i, step in enumerate(steps, 1):
        html_items.append(f"""<div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{step["title"]}</h3>
                    <p>{step["description"]}</p>
                </div>
            </div>""")

    return "\n            ".join(html_items)


def generate_related_links(current_city, all_cities):
    """Generate related links to other Georgia city pages."""
    # Get 4 random other cities (excluding current)
    other_cities = [c for c in all_cities if c != current_city][:6]

    links = []
    for city_slug in other_cities:
        display = get_display_name(city_slug)
        links.append(
            f'<a href="clover-support-{city_slug.lower()}-georgia.html" class="related-link">Clover Support {display}, GA</a>'
        )

    # Add some general help links
    links.append('<a href="../index.html" class="related-link">CapClover Home</a>')
    links.append(
        '<a href="https://capclover.com/#apply" class="related-link">Apply for Business Funding</a>'
    )

    return "\n                ".join(links)


def generate_page(city_slug, all_cities):
    """Generate a complete HTML page for a city."""
    city = get_display_name(city_slug)
    slug = f"clover-support-{city_slug.lower()}-georgia"

    # Page content
    page_title = f"Clover Support {city}, Georgia"
    meta_description = f"Need Clover POS support in {city}, GA? Get immediate help from a dedicated representative. Skip the call center - call {PHONE_NUMBER} for fast solutions and business funding up to $500K."
    keywords = f"clover support {city}, clover help {city} GA, clover customer service georgia, clover alternative {city}, clover problems {city}, POS support {city} georgia"
    h1_title = f"Clover Support for {city}, Georgia Businesses"
    empathy_text = f"Dealing with Clover issues in {city}? You're not alone. Many Georgia business owners face long hold times, unresponsive support, and frustrating technical problems. We're here to help you get back to business fast - with solutions that actually work."

    disclaimer = f"CapClover is an independent business funding and merchant services provider. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. Clover is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information and alternative solutions for {city}, Georgia business owners experiencing POS system issues. Individual results may vary. Business funding subject to approval and terms."

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="{meta_description}">
    <meta name="keywords" content="{keywords}">
    <title>{page_title} - Fast Fixes & Alternatives | CapClover</title>
    
    <!-- Open Graph -->
    <meta property="og:title" content="{page_title} - CapClover">
    <meta property="og:description" content="{meta_description}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://capclover.com/help/{slug}">
    
    <!-- Schema.org FAQ Markup -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {generate_faq_schema(city)}
        ]
    }}
    </script>
    
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f8f9fa;
        }}
        
        /* Sticky CTA Header */
        .sticky-cta {{
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            background: linear-gradient(135deg, #1a5f2a 0%, #2d8a3e 100%);
            color: white;
            padding: 12px 20px;
            z-index: 1000;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }}
        
        .sticky-cta .message {{
            font-size: 14px;
        }}
        
        .sticky-cta .phone-btn {{
            background: #fff;
            color: #1a5f2a;
            padding: 10px 25px;
            border-radius: 50px;
            text-decoration: none;
            font-weight: bold;
            font-size: 18px;
            display: flex;
            align-items: center;
            gap: 8px;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .sticky-cta .phone-btn:hover {{
            transform: scale(1.05);
            box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        }}
        
        /* Main Content */
        .container {{
            max-width: 900px;
            margin: 0 auto;
            padding: 100px 20px 40px;
        }}
        
        /* Hero Section */
        .hero {{
            background: white;
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 30px;
            box-shadow: 0 2px 20px rgba(0,0,0,0.08);
        }}
        
        .hero h1 {{
            font-size: 2.2rem;
            color: #1a5f2a;
            margin-bottom: 20px;
            line-height: 1.3;
        }}
        
        .hero .empathy {{
            font-size: 1.1rem;
            color: #666;
            padding: 20px;
            background: #f0f7f1;
            border-left: 4px solid #2d8a3e;
            border-radius: 0 8px 8px 0;
        }}
        
        /* Quick Fixes Section */
        .fixes-section {{
            background: white;
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 30px;
            box-shadow: 0 2px 20px rgba(0,0,0,0.08);
        }}
        
        .fixes-section h2 {{
            font-size: 1.6rem;
            color: #333;
            margin-bottom: 25px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .fixes-section h2::before {{
            content: "\\1F527";
        }}
        
        .fix-step {{
            display: flex;
            gap: 20px;
            margin-bottom: 25px;
            padding-bottom: 25px;
            border-bottom: 1px solid #eee;
        }}
        
        .fix-step:last-child {{
            border-bottom: none;
            margin-bottom: 0;
            padding-bottom: 0;
        }}
        
        .step-number {{
            width: 40px;
            height: 40px;
            background: #1a5f2a;
            color: white;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            flex-shrink: 0;
        }}
        
        .step-content h3 {{
            font-size: 1.1rem;
            color: #333;
            margin-bottom: 8px;
        }}
        
        .step-content p {{
            color: #666;
            font-size: 0.95rem;
        }}
        
        /* Comparison Section */
        .comparison-section {{
            background: white;
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 30px;
            box-shadow: 0 2px 20px rgba(0,0,0,0.08);
        }}
        
        .comparison-section h2 {{
            font-size: 1.6rem;
            color: #333;
            margin-bottom: 25px;
            text-align: center;
        }}
        
        .comparison-table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }}
        
        .comparison-table th {{
            padding: 15px;
            background: #f8f9fa;
            text-align: left;
            font-weight: 600;
        }}
        
        .comparison-table th:nth-child(2) {{
            color: #dc3545;
        }}
        
        .comparison-table th:nth-child(3) {{
            color: #1a5f2a;
        }}
        
        .comparison-table td {{
            padding: 15px;
            border-bottom: 1px solid #eee;
        }}
        
        .comparison-table td:nth-child(2) {{
            color: #666;
        }}
        
        .comparison-table td:nth-child(3) {{
            color: #1a5f2a;
            font-weight: 500;
        }}
        
        .check {{
            color: #1a5f2a;
        }}
        
        .x-mark {{
            color: #dc3545;
        }}
        
        /* CTA Section */
        .cta-section {{
            background: linear-gradient(135deg, #1a5f2a 0%, #2d8a3e 100%);
            border-radius: 16px;
            padding: 50px 40px;
            margin-bottom: 30px;
            text-align: center;
            color: white;
        }}
        
        .cta-section h2 {{
            font-size: 1.8rem;
            margin-bottom: 15px;
        }}
        
        .cta-section p {{
            font-size: 1.1rem;
            opacity: 0.9;
            margin-bottom: 30px;
        }}
        
        .cta-buttons {{
            display: flex;
            justify-content: center;
            gap: 20px;
            flex-wrap: wrap;
        }}
        
        .cta-btn {{
            padding: 15px 40px;
            border-radius: 50px;
            text-decoration: none;
            font-weight: bold;
            font-size: 1.1rem;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .cta-btn.primary {{
            background: white;
            color: #1a5f2a;
        }}
        
        .cta-btn.secondary {{
            background: transparent;
            color: white;
            border: 2px solid white;
        }}
        
        .cta-btn:hover {{
            transform: scale(1.05);
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }}
        
        /* FAQ Section */
        .faq-section {{
            background: white;
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 30px;
            box-shadow: 0 2px 20px rgba(0,0,0,0.08);
        }}
        
        .faq-section h2 {{
            font-size: 1.6rem;
            color: #333;
            margin-bottom: 25px;
        }}
        
        .faq-item {{
            margin-bottom: 20px;
            padding-bottom: 20px;
            border-bottom: 1px solid #eee;
        }}
        
        .faq-item:last-child {{
            border-bottom: none;
        }}
        
        .faq-question {{
            font-weight: 600;
            color: #333;
            margin-bottom: 10px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .faq-answer {{
            color: #666;
            font-size: 0.95rem;
        }}
        
        /* Related Pages */
        .related-section {{
            background: white;
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 30px;
            box-shadow: 0 2px 20px rgba(0,0,0,0.08);
        }}
        
        .related-section h2 {{
            font-size: 1.4rem;
            color: #333;
            margin-bottom: 20px;
        }}
        
        .related-links {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }}
        
        .related-link {{
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
            text-decoration: none;
            color: #1a5f2a;
            transition: background 0.2s;
        }}
        
        .related-link:hover {{
            background: #e8f5e9;
        }}
        
        /* Footer Disclaimer */
        .disclaimer {{
            background: #333;
            color: #999;
            padding: 30px;
            border-radius: 16px;
            font-size: 0.85rem;
            line-height: 1.8;
        }}
        
        .disclaimer strong {{
            color: #fff;
            display: block;
            margin-bottom: 10px;
        }}
        
        /* Mobile Styles */
        @media (max-width: 768px) {{
            .sticky-cta {{
                flex-direction: column;
                text-align: center;
            }}
            
            .sticky-cta .phone-btn {{
                width: 100%;
                justify-content: center;
            }}
            
            .container {{
                padding-top: 140px;
            }}
            
            .hero h1 {{
                font-size: 1.6rem;
            }}
            
            .hero, .fixes-section, .comparison-section, .cta-section, .faq-section, .related-section {{
                padding: 25px;
            }}
            
            .comparison-table {{
                font-size: 0.85rem;
            }}
            
            .comparison-table th, .comparison-table td {{
                padding: 10px 8px;
            }}
        }}
        
        /* Mobile Floating Call Button */
        .mobile-call-btn {{
            display: none;
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 70px;
            height: 70px;
            background: #1a5f2a;
            border-radius: 50%;
            justify-content: center;
            align-items: center;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            z-index: 1000;
            text-decoration: none;
            color: white;
            font-size: 28px;
            animation: pulse 2s infinite;
        }}
        
        @keyframes pulse {{
            0% {{ box-shadow: 0 0 0 0 rgba(26, 95, 42, 0.7); }}
            70% {{ box-shadow: 0 0 0 15px rgba(26, 95, 42, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(26, 95, 42, 0); }}
        }}
        
        @media (max-width: 768px) {{
            .mobile-call-btn {{
                display: flex;
            }}
        }}
    </style>
</head>
<body>
    <!-- Sticky CTA Header -->
    <div class="sticky-cta">
        <span class="message">Skip the call center - reach your dedicated rep directly</span>
        <a href="tel:+19714080163" class="phone-btn">
            <svg width="20" height="20" fill="currentColor" viewBox="0 0 16 16">
                <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
            </svg>
            {PHONE_NUMBER}
        </a>
    </div>

    <div class="container">
        <!-- Hero Section -->
        <section class="hero">
            <h1>{h1_title}</h1>
            <p class="empathy">{empathy_text}</p>
        </section>

        <!-- Quick Fixes Section -->
        <section class="fixes-section">
            <h2>Quick Fixes to Try Right Now</h2>
            {generate_fix_steps(city)}
        </section>

        <!-- Comparison Section -->
        <section class="comparison-section">
            <h2>Still Having Issues? Compare Your Options</h2>
            <table class="comparison-table">
                <thead>
                    <tr>
                        <th>Feature</th>
                        <th>Clover</th>
                        <th>CapClover</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Customer Support</td>
                        <td><span class="x-mark">&#10007;</span> Long hold times, unresponsive</td>
                        <td><span class="check">&#10003;</span> Your assigned rep's direct line</td>
                    </tr>
                    <tr>
                        <td>Business Funding</td>
                        <td><span class="x-mark">&#10007;</span> Limited or no options</td>
                        <td><span class="check">&#10003;</span> Up to $500,000</td>
                    </tr>
                    <tr>
                        <td>Approval Time</td>
                        <td><span class="x-mark">&#10007;</span> Weeks or denied</td>
                        <td><span class="check">&#10003;</span> Same-day decisions</td>
                    </tr>
                    <tr>
                        <td>Hidden Fees</td>
                        <td><span class="x-mark">&#10007;</span> Frequently reported</td>
                        <td><span class="check">&#10003;</span> Transparent pricing</td>
                    </tr>
                    <tr>
                        <td>Contract Terms</td>
                        <td><span class="x-mark">&#10007;</span> Early termination fees</td>
                        <td><span class="check">&#10003;</span> Flexible terms</td>
                    </tr>
                </tbody>
            </table>
        </section>

        <!-- CTA Section -->
        <section class="cta-section">
            <h2>Tired of Clover Headaches in {city}?</h2>
            <p>Get business funding up to $500,000 with your own dedicated rep - this is their direct line, not a call center.</p>
            <div class="cta-buttons">
                <a href="tel:+19714080163" class="cta-btn primary">Call Now: {PHONE_NUMBER}</a>
                <a href="https://capclover.com/#apply" class="cta-btn secondary">Pre-Qualify Online</a>
            </div>
        </section>

        <!-- FAQ Section -->
        <section class="faq-section">
            <h2>Frequently Asked Questions</h2>
            {generate_faq_html(city)}
        </section>

        <!-- Related Pages -->
        <section class="related-section">
            <h2>Related Help Topics</h2>
            <div class="related-links">
                {generate_related_links(city_slug, all_cities)}
            </div>
        </section>

        <!-- Disclaimer -->
        <footer class="disclaimer">
            <strong>Important Disclaimer</strong>
            {disclaimer}
            <br><br>
            &copy; {YEAR} CapClover. All rights reserved. | <a href="https://capclover.com/privacy" style="color:#ccc;">Privacy Policy</a> | <a href="https://capclover.com/terms" style="color:#ccc;">Terms of Service</a>
        </footer>
    </div>

    <!-- Mobile Floating Call Button -->
    <a href="tel:+19714080163" class="mobile-call-btn">
        <svg width="32" height="32" fill="currentColor" viewBox="0 0 16 16">
            <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
        </svg>
    </a>
</body>
</html>'''

    return html


def main():
    """Generate all Georgia city pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Generating {len(GEORGIA_CITIES)} Georgia city SEO pages...")

    for city_slug in GEORGIA_CITIES:
        filename = f"clover-support-{city_slug.lower()}-georgia.html"
        filepath = os.path.join(OUTPUT_DIR, filename)

        html_content = generate_page(city_slug, GEORGIA_CITIES)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)

        city_display = get_display_name(city_slug)
        print(f"  Created: {filename} ({city_display})")

    print(f"\nSuccessfully generated {len(GEORGIA_CITIES)} pages in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
