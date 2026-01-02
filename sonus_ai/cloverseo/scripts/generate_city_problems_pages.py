#!/usr/bin/env python3
"""
Generate 50 SEO landing pages for CapClover targeting cities with Clover problems keywords.
"""

import os

# Template
TEMPLATE = """<!DOCTYPE html>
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
        <a href="tel:{phone_number}" class="phone-btn">
            <svg width="20" height="20" fill="currentColor" viewBox="0 0 16 16">
                <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
            </svg>
            {phone_number}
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
            <h2>Tired of Clover Headaches in {city_display}?</h2>
            <p>Get business funding up to $500,000 with your own dedicated rep - this is their direct line, not a call center.</p>
            <div class="cta-buttons">
                <a href="tel:{phone_number}" class="cta-btn primary">Call Now: {phone_number}</a>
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
            &copy; 2025 CapClover. All rights reserved. | <a href="https://capclover.com/privacy" style="color:#ccc;">Privacy Policy</a> | <a href="https://capclover.com/terms" style="color:#ccc;">Terms of Service</a>
        </footer>
    </div>

    <!-- Mobile Floating Call Button -->
    <a href="tel:{phone_number}" class="mobile-call-btn">
        <svg width="32" height="32" fill="currentColor" viewBox="0 0 16 16">
            <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
        </svg>
    </a>
</body>
</html>"""

# Phone number
PHONE_NUMBER = "(971) 408-0163"

# Cities list
CITIES = [
    "Brockton",
    "New-Bedford",
    "Quincy",
    "Lynn",
    "Fall-River",
    "Newton",
    "Lawrence",
    "Lowell",
    "Springfield-MA",
    "Holyoke",
    "Pittsfield",
    "Haverhill",
    "Malden",
    "Medford",
    "Somerville",
    "Framingham",
    "Waltham",
    "Brookline",
    "Weymouth",
    "Peabody",
    "Chelsea",
    "Revere",
    "Plymouth",
    "Attleboro",
    "Fitchburg",
    "Leominster",
    "Northampton",
    "Westfield",
    "Taunton",
    "Salem-MA",
    "Beverly",
    "Gloucester",
    "Woburn",
    "Melrose",
    "Marlborough",
    "Danvers",
    "Andover",
    "Arlington",
    "Lexington",
    "Natick",
    "Needham",
    "Dedham",
    "Wellesley",
    "Norwood",
    "Canton",
    "Milton",
    "Braintree",
    "Randolph",
    "Stoughton",
    "Holbrook",
]


def get_display_name(city_slug):
    """Convert slug to display name."""
    return city_slug.replace("-", " ")


def get_state_suffix(city_slug):
    """Get state suffix for display."""
    if city_slug.endswith("-MA"):
        return ", MA"
    return ", Massachusetts"


def generate_page(city_slug):
    """Generate a single city problems page."""
    city_display = get_display_name(city_slug)
    state_suffix = get_state_suffix(city_slug)
    full_city = f"{city_display}{state_suffix}"

    # Clean city name without state for some contexts
    city_clean = city_display.replace(" MA", "")

    slug = f"clover-problems-{city_slug.lower()}"

    # Page content
    page_title = f"Clover POS Problems in {city_clean}"
    meta_description = f"Having Clover POS problems in {full_city}? Get instant solutions for frozen screens, payment failures, and billing issues. Or switch to CapClover for dedicated support. Call {PHONE_NUMBER}."
    keywords = f"Clover problems {city_clean}, Clover POS issues {city_clean}, Clover not working {city_clean}, Clover support {city_clean}, Clover alternative {city_clean}, CapClover {city_clean}"

    h1_title = f"Clover POS Problems in {city_clean}? We Can Help"
    empathy_text = f"If you're a business owner in {full_city} dealing with Clover POS issues, you're not alone. From frozen terminals and failed transactions to billing surprises and support nightmares, these problems cost you time and money. Below are quick fixes to try - and a better alternative if you're ready for change."

    # Fix steps
    fix_steps = """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Hold the power button for 10 seconds until the screen goes dark. Wait 30 seconds, then power back on. This fixes 60% of freezing and connectivity issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Go to Settings > Network and verify WiFi or Ethernet is connected. Try switching from WiFi to a wired connection if payments are failing intermittently.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear Cache and Update Software</h3>
                    <p>Navigate to Settings > Apps > Clover and clear cache. Then check for system updates under Settings > About > System Updates.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Review Your Recent Transactions</h3>
                    <p>If payments are "missing," check Transactions in the dashboard. Sometimes pending batches take 24-48 hours. Contact your processor if funds are delayed beyond 3 business days.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Still Stuck? Call CapClover Directly</h3>
                    <p>Skip the Clover support maze. Our dedicated reps answer immediately and can help troubleshoot or discuss switching to a better solution.</p>
                </div>
            </div>"""

    # FAQs
    faq_html = f"""
            <div class="faq-item">
                <div class="faq-question">Why does my Clover keep freezing in {city_clean}?</div>
                <p class="faq-answer">Clover devices commonly freeze due to outdated software, WiFi interference, or memory overload. Start with a hard restart (hold power 10 seconds). If it persists, check for updates and clear app cache. Persistent freezing often indicates hardware issues requiring replacement.</p>
            </div>
            <div class="faq-item">
                <div class="faq-question">How do I contact Clover support for my {city_clean} business?</div>
                <p class="faq-answer">Clover's main support line is 1-888-778-4458, but wait times average 45+ minutes. Many {city_clean} business owners report being transferred multiple times without resolution. For faster help, call CapClover at {PHONE_NUMBER} for immediate dedicated support.</p>
            </div>
            <div class="faq-item">
                <div class="faq-question">Why am I seeing unexpected charges on my Clover statement?</div>
                <p class="faq-answer">Common hidden fees include PCI compliance fees ($99+/year), statement fees ($10-15/month), batch fees, and equipment lease markups. Review your merchant agreement carefully. CapClover offers transparent pricing with no surprise fees.</p>
            </div>
            <div class="faq-item">
                <div class="faq-question">Can I switch from Clover to another POS system?</div>
                <p class="faq-answer">Yes, but check your contract for early termination fees (often $500-2,000). Many businesses find the switch worth it for better support and lower fees. CapClover can help cover switching costs for qualifying {city_clean} businesses.</p>
            </div>
            <div class="faq-item">
                <div class="faq-question">Is there a local Clover repair service in {city_clean}?</div>
                <p class="faq-answer">Clover doesn't authorize third-party repairs, which means you're stuck with their support process. If your device is under warranty, contact Clover for replacement. Out of warranty? Consider upgrading to CapClover's equipment program with included support.</p>
            </div>"""

    # FAQ Schema
    faq_schema = f"""
            {{
                "@type": "Question",
                "name": "Why does my Clover keep freezing in {city_clean}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Clover devices commonly freeze due to outdated software, WiFi interference, or memory overload. Start with a hard restart (hold power 10 seconds). If it persists, check for updates and clear app cache."
                }}
            }},
            {{
                "@type": "Question",
                "name": "How do I contact Clover support for my {city_clean} business?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Clover's main support line is 1-888-778-4458, but wait times average 45+ minutes. For faster help, call CapClover at {PHONE_NUMBER} for immediate dedicated support."
                }}
            }},
            {{
                "@type": "Question",
                "name": "Why am I seeing unexpected charges on my Clover statement?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Common hidden fees include PCI compliance fees, statement fees, batch fees, and equipment lease markups. CapClover offers transparent pricing with no surprise fees."
                }}
            }},
            {{
                "@type": "Question",
                "name": "Can I switch from Clover to another POS system?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Yes, but check your contract for early termination fees. CapClover can help cover switching costs for qualifying businesses."
                }}
            }}"""

    # Related links - pick 4 nearby cities
    city_index = CITIES.index(city_slug)
    related_cities = []
    for i in range(-2, 3):
        idx = (city_index + i) % len(CITIES)
        if idx != city_index:
            related_cities.append(CITIES[idx])
    related_cities = related_cities[:4]

    related_links = ""
    for rel_city in related_cities:
        rel_display = get_display_name(rel_city).replace(" MA", "")
        related_links += f"""
                <a href="clover-problems-{rel_city.lower()}.html" class="related-link">Clover Problems in {rel_display}</a>"""

    # Add some general related links
    related_links += """
                <a href="clover-billing-problems.html" class="related-link">Clover Billing Issues</a>
                <a href="clover-tech-support-complaints.html" class="related-link">Clover Support Complaints</a>"""

    # Disclaimer
    disclaimer = f"CapClover is an independent business funding and merchant services provider. We are not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. Clover is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information for educational purposes. For official Clover support, contact Clover directly. Business funding subject to approval. Terms and conditions apply. Services available to qualified {city_clean} area businesses."

    # Generate page
    page_content = TEMPLATE.format(
        meta_description=meta_description,
        keywords=keywords,
        page_title=page_title,
        slug=slug,
        faq_schema=faq_schema,
        phone_number=PHONE_NUMBER,
        h1_title=h1_title,
        empathy_text=empathy_text,
        fix_steps=fix_steps,
        city_display=city_clean,
        faq_html=faq_html,
        related_links=related_links,
        disclaimer=disclaimer,
    )

    return page_content


def main():
    output_dir = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

    for city in CITIES:
        filename = f"clover-problems-{city.lower()}.html"
        filepath = os.path.join(output_dir, filename)

        content = generate_page(city)

        with open(filepath, "w") as f:
            f.write(content)

        print(f"Generated: {filename}")

    print(f"\nSuccessfully generated {len(CITIES)} city problems pages!")


if __name__ == "__main__":
    main()
