#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for Western US cities targeting Clover POS users.
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

# All 50 Western cities
CITIES = [
    ("Phoenix", "AZ", "Arizona"),
    ("Denver", "CO", "Colorado"),
    ("Las-Vegas", "NV", "Nevada"),
    ("Seattle", "WA", "Washington"),
    ("Portland", "OR", "Oregon"),
    ("Tucson", "AZ", "Arizona"),
    ("Albuquerque", "NM", "New Mexico"),
    ("Colorado-Springs", "CO", "Colorado"),
    ("Salt-Lake-City", "UT", "Utah"),
    ("Boise", "ID", "Idaho"),
    ("Spokane", "WA", "Washington"),
    ("Tacoma", "WA", "Washington"),
    ("Reno", "NV", "Nevada"),
    ("Henderson", "NV", "Nevada"),
    ("Mesa", "AZ", "Arizona"),
    ("Chandler", "AZ", "Arizona"),
    ("Gilbert", "AZ", "Arizona"),
    ("Scottsdale", "AZ", "Arizona"),
    ("Glendale-AZ", "AZ", "Arizona"),
    ("Tempe", "AZ", "Arizona"),
    ("Peoria-AZ", "AZ", "Arizona"),
    ("Surprise-AZ", "AZ", "Arizona"),
    ("Yuma", "AZ", "Arizona"),
    ("Flagstaff", "AZ", "Arizona"),
    ("Lake-Havasu-City", "AZ", "Arizona"),
    ("Casper", "WY", "Wyoming"),
    ("Cheyenne", "WY", "Wyoming"),
    ("Billings", "MT", "Montana"),
    ("Missoula", "MT", "Montana"),
    ("Great-Falls", "MT", "Montana"),
    ("Bozeman", "MT", "Montana"),
    ("Helena", "MT", "Montana"),
    ("Butte", "MT", "Montana"),
    ("Pocatello", "ID", "Idaho"),
    ("Idaho-Falls", "ID", "Idaho"),
    ("Twin-Falls", "ID", "Idaho"),
    ("Nampa", "ID", "Idaho"),
    ("Meridian", "ID", "Idaho"),
    ("Coeur-dAlene", "ID", "Idaho"),
    ("Provo", "UT", "Utah"),
    ("Ogden", "UT", "Utah"),
    ("St-George", "UT", "Utah"),
    ("Logan", "UT", "Utah"),
    ("Orem", "UT", "Utah"),
    ("West-Valley-City", "UT", "Utah"),
    ("Sandy-UT", "UT", "Utah"),
    ("West-Jordan-UT", "UT", "Utah"),
    ("Layton", "UT", "Utah"),
    ("South-Jordan", "UT", "Utah"),
    ("Lehi", "UT", "Utah"),
]


def get_display_name(city_slug):
    """Convert slug to display name."""
    # Handle special cases
    special_cases = {
        "Las-Vegas": "Las Vegas",
        "Colorado-Springs": "Colorado Springs",
        "Salt-Lake-City": "Salt Lake City",
        "Glendale-AZ": "Glendale",
        "Peoria-AZ": "Peoria",
        "Surprise-AZ": "Surprise",
        "Lake-Havasu-City": "Lake Havasu City",
        "Great-Falls": "Great Falls",
        "Idaho-Falls": "Idaho Falls",
        "Twin-Falls": "Twin Falls",
        "Coeur-dAlene": "Coeur d'Alene",
        "St-George": "St. George",
        "West-Valley-City": "West Valley City",
        "Sandy-UT": "Sandy",
        "West-Jordan-UT": "West Jordan",
        "South-Jordan": "South Jordan",
    }
    if city_slug in special_cases:
        return special_cases[city_slug]
    return city_slug.replace("-", " ")


def generate_page(city_slug, state_abbr, state_name):
    """Generate HTML content for a city page."""
    city_name = get_display_name(city_slug)
    year = datetime.now().year

    # Generate FAQ schema
    faq_items = [
        {
            "question": f"Why do {city_name} businesses switch from Clover?",
            "answer": f"Many {city_name} business owners report frustration with Clover's customer support, hidden fees, and lack of business funding options. CapClover offers dedicated account representatives and business funding up to $500,000.",
        },
        {
            "question": f"How quickly can I get business funding in {city_name}?",
            "answer": f"CapClover offers same-day funding decisions for {city_name} businesses. Once approved, funds can be deposited as quickly as 24-48 hours.",
        },
        {
            "question": f"Is there a dedicated rep for {city_name} area businesses?",
            "answer": f"Yes! When you call {PHONE_NUMBER}, you'll reach a dedicated representative who handles {city_name} and {state_name} accounts directly - not a call center.",
        },
        {
            "question": f"What POS alternatives work best for {city_name} businesses?",
            "answer": f"CapClover provides flexible POS solutions tailored to {city_name} businesses, with transparent pricing, no hidden fees, and dedicated local support.",
        },
    ]

    faq_schema = ",\n            ".join(
        [
            f'''{{"@type": "Question", "name": "{item["question"]}", "acceptedAnswer": {{"@type": "Answer", "text": "{item["answer"]}"}}}}'''
            for item in faq_items
        ]
    )

    faq_html = "\n".join(
        [
            f"""            <div class="faq-item">
                <div class="faq-question">{item["question"]}</div>
                <div class="faq-answer">{item["answer"]}</div>
            </div>"""
            for item in faq_items
        ]
    )

    # Generate fix steps
    fix_steps = f"""            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Check Your Clover Dashboard</h3>
                    <p>Log into your Clover account at clover.com and verify your account status. Look for any pending verifications or account alerts that may be affecting your service.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Power cycle your Clover device by holding the power button for 10 seconds. Wait 30 seconds, then turn it back on. This resolves many common connectivity issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Contact Clover Support (Or Skip the Wait)</h3>
                    <p>Clover support can be reached at 1-855-853-8340, but many {city_name} business owners report long hold times. For immediate help with POS alternatives and business funding, call your dedicated CapClover rep at {PHONE_NUMBER}.</p>
                </div>
            </div>"""

    # Related links
    related_links = f"""                <a href="clover-pos-support-{state_abbr.lower()}.html" class="related-link">Clover Support in {state_name}</a>
                <a href="clover-alternatives-{city_slug.lower()}.html" class="related-link">Best Clover Alternatives in {city_name}</a>
                <a href="business-funding-{city_slug.lower()}.html" class="related-link">{city_name} Business Funding</a>
                <a href="pos-systems-{city_slug.lower()}.html" class="related-link">POS Systems for {city_name} Businesses</a>"""

    # Disclaimer
    disclaimer = f"""CapClover is an independent business services provider and is not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. "Clover" is a registered trademark of Clover Network, LLC. This page is intended to provide helpful information for {city_name}, {state_name} business owners seeking POS solutions and business funding alternatives. Business funding amounts, approval times, and terms vary based on individual business qualifications. Contact CapClover directly for current offers and eligibility requirements."""

    html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Clover POS support and alternatives for {city_name}, {state_name} businesses. Get dedicated support, business funding up to $500K, and transparent pricing. Call {PHONE_NUMBER}.">
    <meta name="keywords" content="Clover POS {city_name}, Clover support {city_name}, Clover alternative {city_name}, business funding {city_name}, POS system {city_name} {state_name}">
    <title>Clover POS Support & Alternatives in {city_name}, {state_name} | CapClover</title>
    
    <!-- Open Graph -->
    <meta property="og:title" content="Clover POS Support & Alternatives in {city_name} - CapClover">
    <meta property="og:description" content="Clover POS support and alternatives for {city_name}, {state_name} businesses. Get dedicated support, business funding up to $500K, and transparent pricing.">
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://capclover.com/help/clover-pos-{city_slug.lower()}">
    
    <!-- Schema.org FAQ Markup -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {faq_schema}
        ]
    }}
    </script>
    
    <!-- Schema.org LocalBusiness Markup -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": "CapClover - {city_name}",
        "description": "Business funding and POS solutions for {city_name}, {state_name} businesses",
        "telephone": "{PHONE_NUMBER}",
        "areaServed": {{
            "@type": "City",
            "name": "{city_name}",
            "containedInPlace": {{
                "@type": "State",
                "name": "{state_name}"
            }}
        }}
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
            <h1>Clover POS Support & Alternatives in {city_name}, {state_name}</h1>
            <p class="empathy">Frustrated with Clover support in {city_name}? You're not alone. Many {state_name} business owners struggle with long hold times, hidden fees, and limited funding options. Whether you need immediate help with your Clover system or you're ready to explore better alternatives, we're here to help.</p>
        </section>

        <!-- Quick Fixes Section -->
        <section class="fixes-section">
            <h2>Quick Fixes to Try Right Now</h2>
{fix_steps}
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
                    <tr>
                        <td>{city_name} Support</td>
                        <td><span class="x-mark">&#10007;</span> Generic call center</td>
                        <td><span class="check">&#10003;</span> Dedicated {state_name} rep</td>
                    </tr>
                </tbody>
            </table>
        </section>

        <!-- CTA Section -->
        <section class="cta-section">
            <h2>Ready for Better Service in {city_name}?</h2>
            <p>Get business funding up to $500,000 with your own dedicated rep - this is their direct line, not a call center.</p>
            <div class="cta-buttons">
                <a href="tel:+19714080163" class="cta-btn primary">Call Now: {PHONE_NUMBER}</a>
                <a href="https://capclover.com/#apply" class="cta-btn secondary">Pre-Qualify Online</a>
            </div>
        </section>

        <!-- FAQ Section -->
        <section class="faq-section">
            <h2>Frequently Asked Questions - {city_name}</h2>
{faq_html}
        </section>

        <!-- Related Pages -->
        <section class="related-section">
            <h2>Related Help Topics</h2>
            <div class="related-links">
{related_links}
            </div>
        </section>

        <!-- Disclaimer -->
        <footer class="disclaimer">
            <strong>Important Disclaimer</strong>
            {disclaimer}
            <br><br>
            &copy; {year} CapClover. All rights reserved. | <a href="https://capclover.com/privacy" style="color:#ccc;">Privacy Policy</a> | <a href="https://capclover.com/terms" style="color:#ccc;">Terms of Service</a>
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

    return html_content


def main():
    """Generate all 50 city pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    generated = []
    for city_slug, state_abbr, state_name in CITIES:
        filename = f"clover-pos-{city_slug.lower()}.html"
        filepath = os.path.join(OUTPUT_DIR, filename)

        html_content = generate_page(city_slug, state_abbr, state_name)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)

        generated.append(filename)
        print(f"Generated: {filename}")

    print(f"\n✓ Successfully generated {len(generated)} pages in {OUTPUT_DIR}")
    return generated


if __name__ == "__main__":
    main()
