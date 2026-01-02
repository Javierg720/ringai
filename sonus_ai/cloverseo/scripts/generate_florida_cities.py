#!/usr/bin/env python3
"""Generate 50 SEO landing pages for Florida cities."""

import os
from datetime import datetime

# Florida cities with URL-friendly slugs
FLORIDA_CITIES = [
    ("Jacksonville", "Jacksonville"),
    ("Miami", "Miami"),
    ("Tampa", "Tampa"),
    ("Orlando", "Orlando"),
    ("St-Petersburg", "St. Petersburg"),
    ("Hialeah", "Hialeah"),
    ("Port-St-Lucie", "Port St. Lucie"),
    ("Cape-Coral", "Cape Coral"),
    ("Tallahassee", "Tallahassee"),
    ("Fort-Lauderdale", "Fort Lauderdale"),
    ("Pembroke-Pines", "Pembroke Pines"),
    ("Hollywood", "Hollywood"),
    ("Miramar", "Miramar"),
    ("Gainesville", "Gainesville"),
    ("Coral-Springs", "Coral Springs"),
    ("Miami-Gardens", "Miami Gardens"),
    ("Clearwater", "Clearwater"),
    ("Palm-Bay", "Palm Bay"),
    ("Pompano-Beach", "Pompano Beach"),
    ("West-Palm-Beach", "West Palm Beach"),
    ("Lakeland", "Lakeland"),
    ("Davie", "Davie"),
    ("Miami-Beach", "Miami Beach"),
    ("Sunrise", "Sunrise"),
    ("Plantation", "Plantation"),
    ("Boca-Raton", "Boca Raton"),
    ("Deltona", "Deltona"),
    ("Palm-Coast", "Palm Coast"),
    ("Fort-Myers", "Fort Myers"),
    ("Deerfield-Beach", "Deerfield Beach"),
    ("Melbourne", "Melbourne"),
    ("Largo", "Largo"),
    ("Boynton-Beach", "Boynton Beach"),
    ("Homestead", "Homestead"),
    ("Kissimmee", "Kissimmee"),
    ("Lauderhill", "Lauderhill"),
    ("Weston", "Weston"),
    ("Delray-Beach", "Delray Beach"),
    ("Tamarac", "Tamarac"),
    ("Daytona-Beach", "Daytona Beach"),
    ("North-Miami", "North Miami"),
    ("Wellington", "Wellington"),
    ("Jupiter", "Jupiter"),
    ("Ocala", "Ocala"),
    ("Sanford", "Sanford"),
    ("Margate", "Margate"),
    ("Coconut-Creek", "Coconut Creek"),
    ("Sarasota", "Sarasota"),
    ("Bradenton", "Bradenton"),
    ("Pensacola", "Pensacola"),
]

PHONE_NUMBER = "(971) 408-0163"
YEAR = datetime.now().year
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

def generate_page(city_slug, city_name):
    """Generate HTML page for a Florida city."""
    
    # Generate fix steps
    fix_steps = f'''
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Power off your Clover completely, wait 30 seconds, then power back on. This resolves most temporary glitches {city_name} businesses encounter.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Verify your WiFi or ethernet is working. Many {city_name} Clover issues are simply connectivity problems. Try running a speed test.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear the Clover Cache</h3>
                    <p>Go to Settings > Apps > Clear Cache. This can resolve freezing and slow performance issues on your Clover device.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Contact Support Directly</h3>
                    <p>If quick fixes don't work, {city_name} business owners can call our dedicated support line at {PHONE_NUMBER} - no call center, just direct help.</p>
                </div>
            </div>
'''

    # Generate FAQ HTML and Schema
    faqs = [
        (f"How do I get Clover support in {city_name}, Florida?", 
         f"For {city_name} Clover support, you can try Clover's official support line, but many {city_name} businesses report long wait times. For faster service, call CapClover at {PHONE_NUMBER} to speak directly with a dedicated representative."),
        (f"What are common Clover issues in {city_name}?",
         f"Common Clover problems reported by {city_name} businesses include payment processing failures, device freezing, connectivity issues, and difficulty reaching customer support. CapClover provides dedicated support to help resolve these quickly."),
        (f"Can I switch from Clover to another provider in {city_name}?",
         f"Yes, {city_name} businesses can switch payment processors. CapClover offers seamless transitions with up to $500,000 in business funding and dedicated support. Call {PHONE_NUMBER} to discuss your options."),
        (f"Is there same-day Clover support available in {city_name}?",
         f"While Clover's official support can take time, CapClover offers {city_name} businesses immediate phone support. Call {PHONE_NUMBER} to speak with your dedicated rep directly - no call center wait times."),
    ]
    
    faq_html = ""
    faq_schema_items = []
    
    for question, answer in faqs:
        faq_html += f'''
            <div class="faq-item">
                <h3 class="faq-question">{question}</h3>
                <p class="faq-answer">{answer}</p>
            </div>
'''
        faq_schema_items.append(f'''{{
                "@type": "Question",
                "name": "{question}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{answer}"
                }}
            }}''')
    
    faq_schema = ",\n            ".join(faq_schema_items)
    
    # Generate related links (to nearby Florida cities)
    nearby_cities = [c for c in FLORIDA_CITIES if c[0] != city_slug][:6]
    related_links = "\n".join([
        f'                <a href="clover-support-{c[0].lower()}-florida.html" class="related-link">Clover Support in {c[1]}, FL</a>'
        for c in nearby_cities
    ])
    
    # Build the page
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Get fast Clover POS support in {city_name}, Florida. Skip the call center - reach your dedicated rep directly at {PHONE_NUMBER}. Business funding up to $500K available.">
    <meta name="keywords" content="Clover support {city_name}, Clover help {city_name} FL, Clover POS {city_name} Florida, Clover customer service {city_name}, CapClover {city_name}">
    <title>Clover Support {city_name} Florida - Fast Fixes & Alternatives | CapClover</title>
    
    <!-- Open Graph -->
    <meta property="og:title" content="Clover Support {city_name} Florida - CapClover">
    <meta property="og:description" content="Get fast Clover POS support in {city_name}, Florida. Skip the call center - reach your dedicated rep directly at {PHONE_NUMBER}.">
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://capclover.com/help/clover-support-{city_slug.lower()}-florida">
    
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
        "name": "CapClover - {city_name} Clover Support",
        "description": "Clover POS support and business funding solutions for {city_name}, Florida businesses.",
        "telephone": "{PHONE_NUMBER}",
        "areaServed": {{
            "@type": "City",
            "name": "{city_name}",
            "containedInPlace": {{
                "@type": "State",
                "name": "Florida"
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
            content: "🔧";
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
            <h1>Clover Support in {city_name}, Florida - Get Help Now</h1>
            <p class="empathy">Dealing with Clover issues in {city_name}? We understand how frustrating it is when your POS system isn't working and you can't reach support. Whether your Clover is frozen, payments aren't processing, or you're stuck on hold with customer service, you're not alone. Many {city_name} businesses face these same challenges daily.</p>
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
                </tbody>
            </table>
        </section>

        <!-- CTA Section -->
        <section class="cta-section">
            <h2>Tired of Clover Headaches in {city_name}?</h2>
            <p>Get business funding up to $500,000 with your own dedicated rep - this is their direct line, not a call center.</p>
            <div class="cta-buttons">
                <a href="tel:+19714080163" class="cta-btn primary">Call Now: {PHONE_NUMBER}</a>
                <a href="https://capclover.com/#apply" class="cta-btn secondary">Pre-Qualify Online</a>
            </div>
        </section>

        <!-- FAQ Section -->
        <section class="faq-section">
            <h2>Frequently Asked Questions - {city_name}, FL</h2>
{faq_html}
        </section>

        <!-- Related Pages -->
        <section class="related-section">
            <h2>Clover Support in Other Florida Cities</h2>
            <div class="related-links">
{related_links}
            </div>
        </section>

        <!-- Disclaimer -->
        <footer class="disclaimer">
            <strong>Important Disclaimer</strong>
            CapClover is an independent business funding and merchant services company. We are not affiliated with, endorsed by, or connected to Clover Network, LLC, Fiserv, Inc., or any of their subsidiaries. Clover is a registered trademark of Clover Network, LLC. Any references to Clover products or services are for informational purposes only. CapClover provides alternative solutions and support services for businesses in {city_name}, Florida. Funding amounts and approval are subject to qualification.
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
</html>
'''
    return html

def main():
    """Generate all Florida city pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    generated = 0
    for city_slug, city_name in FLORIDA_CITIES:
        filename = f"clover-support-{city_slug.lower()}-florida.html"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        html = generate_page(city_slug, city_name)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        generated += 1
        print(f"Generated: {filename}")
    
    print(f"\n✓ Successfully generated {generated} Florida city pages in {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
