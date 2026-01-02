#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for CapClover targeting Ohio cities.
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

# Ohio cities list
OHIO_CITIES = [
    ("Columbus", "Columbus"),
    ("Cleveland", "Cleveland"),
    ("Cincinnati", "Cincinnati"),
    ("Toledo", "Toledo"),
    ("Akron", "Akron"),
    ("Dayton", "Dayton"),
    ("Parma", "Parma"),
    ("Canton", "Canton"),
    ("Youngstown", "Youngstown"),
    ("Lorain", "Lorain"),
    ("Hamilton", "Hamilton"),
    ("Springfield-OH", "Springfield"),
    ("Lakewood", "Lakewood"),
    ("Kettering", "Kettering"),
    ("Elyria", "Elyria"),
    ("Euclid", "Euclid"),
    ("Cuyahoga-Falls", "Cuyahoga Falls"),
    ("Middletown", "Middletown"),
    ("Newark", "Newark"),
    ("Mansfield", "Mansfield"),
    ("Mentor", "Mentor"),
    ("Cleveland-Heights", "Cleveland Heights"),
    ("Strongsville", "Strongsville"),
    ("Dublin", "Dublin"),
    ("Fairfield", "Fairfield"),
    ("Findlay", "Findlay"),
    ("Warren", "Warren"),
    ("Lancaster-OH", "Lancaster"),
    ("Lima", "Lima"),
    ("Huber-Heights", "Huber Heights"),
    ("Westerville", "Westerville"),
    ("Marion", "Marion"),
    ("Grove-City", "Grove City"),
    ("Reynoldsburg", "Reynoldsburg"),
    ("Delaware", "Delaware"),
    ("Brunswick", "Brunswick"),
    ("Upper-Arlington", "Upper Arlington"),
    ("Gahanna", "Gahanna"),
    ("Stow", "Stow"),
    ("Massillon", "Massillon"),
    ("Fairborn", "Fairborn"),
    ("North-Olmsted", "North Olmsted"),
    ("Westlake", "Westlake"),
    ("North-Royalton", "North Royalton"),
    ("Bowling-Green-OH", "Bowling Green"),
    ("Sandusky", "Sandusky"),
    ("Wooster", "Wooster"),
    ("Zanesville", "Zanesville"),
    ("Chillicothe", "Chillicothe"),
    ("Portsmouth", "Portsmouth"),
]


def generate_page(city_slug, city_name):
    """Generate a single city page."""

    # Build content
    page_title = f"Clover POS Support in {city_name}, Ohio"
    meta_description = f"Need Clover POS support in {city_name}, OH? Skip the call center and get direct access to your dedicated rep. Fast business funding up to $500K. Call {PHONE_NUMBER}."
    keywords = f"Clover support {city_name}, Clover POS help Ohio, Clover customer service {city_name} OH, Clover alternative {city_name}, business funding Ohio"
    h1_title = f"Clover POS Support in {city_name}, Ohio"
    slug = f"clover-support-{city_slug.lower()}-ohio"

    empathy_text = f"We know how frustrating Clover issues can be for {city_name} business owners. Whether you're dealing with payment processing problems, terminal errors, or just can't get through to support, we're here to help. Skip the call center - reach your dedicated rep directly."

    # Fix steps
    fix_steps = (
        """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Hold the power button for 10 seconds until the device powers off. Wait 30 seconds, then turn it back on. This resolves most common issues including frozen screens and connectivity problems.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Verify your WiFi or ethernet is working. Try loading a website on another device. If your connection is down, contact your internet provider. Clover requires stable internet for payment processing.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear Cache and Restart Apps</h3>
                    <p>Go to Settings > Apps on your Clover device. Select the problematic app and tap "Clear Cache." Restart the app and try again. This fixes most app-specific issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Still Having Issues? Call Your Dedicated Rep</h3>
                    <p>If the above steps don't resolve your issue, don't waste hours on hold with Clover support. Call us directly at """
        + PHONE_NUMBER
        + """ - you'll reach your assigned representative, not a call center.</p>
                </div>
            </div>
"""
    )

    # FAQ content
    faq_items = [
        (
            f"How do I get Clover support in {city_name}?",
            f"You can call Clover's general support line, but expect long hold times. For faster service, {city_name} business owners can call {PHONE_NUMBER} to speak directly with a dedicated representative who can help resolve your issues or discuss better alternatives.",
        ),
        (
            "Why is my Clover terminal not processing payments?",
            "This is usually caused by connectivity issues, outdated software, or account problems. Try the troubleshooting steps above. If problems persist, there may be a hold on your merchant account that requires escalation.",
        ),
        (
            f"What's the best Clover alternative for {city_name} businesses?",
            f"CapClover offers {city_name} businesses dedicated support, transparent pricing, and access to business funding up to $500,000. Unlike Clover, you get a direct line to your own rep - no call centers.",
        ),
        (
            "How long does Clover support take to respond?",
            "Many business owners report hold times of 30-60 minutes or more. Email responses can take days. That's why we offer direct access to your dedicated rep at {}.".format(
                PHONE_NUMBER
            ),
        ),
        (
            f"Can I get business funding in {city_name}, Ohio?",
            f"Yes! {city_name} business owners can qualify for up to $500,000 in funding with same-day decisions. Call {PHONE_NUMBER} to check your eligibility without affecting your credit score.",
        ),
    ]

    faq_html = ""
    faq_schema_items = []

    for question, answer in faq_items:
        faq_html += f"""
            <div class="faq-item">
                <div class="faq-question">{question}</div>
                <div class="faq-answer">{answer}</div>
            </div>
"""
        # Escape quotes for JSON
        q_escaped = question.replace('"', '\\"')
        a_escaped = answer.replace('"', '\\"')
        faq_schema_items.append(f'''{{
                "@type": "Question",
                "name": "{q_escaped}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{a_escaped}"
                }}
            }}''')

    faq_schema = ",\n            ".join(faq_schema_items)

    # Related links - mix of nearby cities and topic pages
    related_cities = [c for c in OHIO_CITIES if c[0] != city_slug][:5]
    related_links = ""
    for rc_slug, rc_name in related_cities:
        related_links += f'                <a href="clover-support-{rc_slug.lower()}-ohio.html" class="related-link">Clover Support in {rc_name}, OH</a>\n'
    related_links += '                <a href="clover-pos-problems.html" class="related-link">Common Clover POS Problems</a>\n'

    # Disclaimer
    disclaimer = f'CapClover is an independent business funding and merchant services company. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. "Clover" is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information and alternative solutions for {city_name}, Ohio business owners experiencing issues with their point-of-sale systems. Results may vary. Business funding subject to approval and terms.'

    year = datetime.now().year

    # Build the full HTML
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
            {faq_schema}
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
        <a href="tel:{PHONE_NUMBER.replace("(", "").replace(")", "").replace(" ", "").replace("-", "")}" class="phone-btn">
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
            <h2>Tired of Clover Headaches?</h2>
            <p>Get business funding up to $500,000 with your own dedicated rep - this is their direct line, not a call center.</p>
            <div class="cta-buttons">
                <a href="tel:{PHONE_NUMBER.replace("(", "").replace(")", "").replace(" ", "").replace("-", "")}" class="cta-btn primary">Call Now: {PHONE_NUMBER}</a>
                <a href="https://capclover.com/#apply" class="cta-btn secondary">Pre-Qualify Online</a>
            </div>
        </section>

        <!-- FAQ Section -->
        <section class="faq-section">
            <h2>Frequently Asked Questions</h2>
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
    <a href="tel:{PHONE_NUMBER.replace("(", "").replace(")", "").replace(" ", "").replace("-", "")}" class="mobile-call-btn">
        <svg width="32" height="32" fill="currentColor" viewBox="0 0 16 16">
            <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
        </svg>
    </a>
</body>
</html>
'''

    return html


def main():
    """Generate all Ohio city pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    generated = []
    for city_slug, city_name in OHIO_CITIES:
        filename = f"clover-support-{city_slug.lower()}-ohio.html"
        filepath = os.path.join(OUTPUT_DIR, filename)

        html = generate_page(city_slug, city_name)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)

        generated.append(filename)
        print(f"Generated: {filename}")

    print(f"\nTotal pages generated: {len(generated)}")
    return generated


if __name__ == "__main__":
    main()
