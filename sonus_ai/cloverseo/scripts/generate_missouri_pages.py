#!/usr/bin/env python3
"""Generate 50 Missouri city SEO landing pages for CapClover."""

import os
from datetime import datetime

# Missouri cities list with slug and display name
CITIES = [
    ("Kansas-City-MO", "Kansas City"),
    ("St-Louis", "St. Louis"),
    ("Springfield-MO", "Springfield"),
    ("Columbia-MO", "Columbia"),
    ("Independence", "Independence"),
    ("Lees-Summit", "Lee's Summit"),
    ("OFallon", "O'Fallon"),
    ("St-Joseph", "St. Joseph"),
    ("St-Charles", "St. Charles"),
    ("St-Peters", "St. Peters"),
    ("Blue-Springs", "Blue Springs"),
    ("Florissant", "Florissant"),
    ("Joplin", "Joplin"),
    ("Chesterfield", "Chesterfield"),
    ("Jefferson-City", "Jefferson City"),
    ("Cape-Girardeau", "Cape Girardeau"),
    ("Wildwood", "Wildwood"),
    ("University-City", "University City"),
    ("Ballwin", "Ballwin"),
    ("Raytown", "Raytown"),
    ("Liberty", "Liberty"),
    ("Wentzville", "Wentzville"),
    ("Mehlville", "Mehlville"),
    ("Kirkwood", "Kirkwood"),
    ("Maryland-Heights", "Maryland Heights"),
    ("Hazelwood", "Hazelwood"),
    ("Gladstone", "Gladstone"),
    ("Grandview", "Grandview"),
    ("Belton", "Belton"),
    ("Webster-Groves", "Webster Groves"),
    ("Sedalia", "Sedalia"),
    ("Ferguson", "Ferguson"),
    ("Arnold", "Arnold"),
    ("Affton", "Affton"),
    ("Nixa", "Nixa"),
    ("Ozark", "Ozark"),
    ("Rolla", "Rolla"),
    ("Warrensburg", "Warrensburg"),
    ("Hannibal", "Hannibal"),
    ("Poplar-Bluff", "Poplar Bluff"),
    ("Farmington", "Farmington"),
    ("Sikeston", "Sikeston"),
    ("Kennett", "Kennett"),
    ("West-Plains", "West Plains"),
    ("Branson", "Branson"),
    ("Lebanon", "Lebanon"),
    ("Carthage", "Carthage"),
    ("Nevada", "Nevada"),
    ("Marshall", "Marshall"),
    ("Moberly", "Moberly"),
]

PHONE_NUMBER = "(971) 408-0163"
YEAR = datetime.now().year

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Clover POS support in {city}, Missouri. Get help with Clover issues or explore better alternatives with dedicated support. Call {phone} for immediate assistance.">
    <meta name="keywords" content="Clover support {city}, Clover POS help Missouri, Clover alternative {city}, POS system {city} MO, Clover customer service Missouri">
    <title>Clover Support in {city}, Missouri - Fast Fixes & Alternatives | CapClover</title>
    
    <!-- Open Graph -->
    <meta property="og:title" content="Clover Support in {city}, Missouri - CapClover">
    <meta property="og:description" content="Clover POS support in {city}, Missouri. Get help with Clover issues or explore better alternatives with dedicated support.">
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://capclover.com/help/clover-support-{slug}-missouri">
    
    <!-- Schema.org FAQ Markup -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {{
                "@type": "Question",
                "name": "How do I get Clover support in {city}, Missouri?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "For immediate Clover support in {city}, you can call CapClover at {phone}. Skip the call center and reach your dedicated rep directly for faster resolution of your POS issues."
                }}
            }},
            {{
                "@type": "Question",
                "name": "What are the best Clover alternatives in {city}, MO?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "CapClover offers {city} businesses a superior alternative with dedicated support, transparent pricing, and access to business funding up to $500,000. Call {phone} for a free consultation."
                }}
            }},
            {{
                "@type": "Question",
                "name": "Why is my Clover POS not working in {city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Common Clover issues in {city} include connectivity problems, software glitches, and hardware malfunctions. Try restarting your device, checking your internet connection, or call {phone} for expert troubleshooting."
                }}
            }},
            {{
                "@type": "Question",
                "name": "Can I get same-day Clover support in {city}, Missouri?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Yes! CapClover provides same-day support for {city} businesses. Call {phone} to speak directly with your dedicated representative - no call center wait times."
                }}
            }}
        ]
    }}
    </script>
    
    <!-- Schema.org LocalBusiness Markup -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": "CapClover - {city} Clover Support",
        "description": "Clover POS support and business funding solutions for {city}, Missouri businesses",
        "telephone": "{phone}",
        "areaServed": {{
            "@type": "City",
            "name": "{city}",
            "containedInPlace": {{
                "@type": "State",
                "name": "Missouri"
            }}
        }},
        "serviceType": ["POS Support", "Business Funding", "Merchant Services"]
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
        <a href="tel:{phone}" class="phone-btn">
            <svg width="20" height="20" fill="currentColor" viewBox="0 0 16 16">
                <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
            </svg>
            {phone}
        </a>
    </div>

    <div class="container">
        <!-- Hero Section -->
        <section class="hero">
            <h1>Clover POS Support in {city}, Missouri</h1>
            <p class="empathy">Dealing with Clover issues in {city}? You're not alone. Many Missouri business owners struggle with long hold times, unresponsive support, and recurring technical problems. We're here to help you get back to business fast.</p>
        </section>

        <!-- Quick Fixes Section -->
        <section class="fixes-section">
            <h2>Quick Fixes to Try Right Now</h2>
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Hold the power button for 10 seconds, wait 30 seconds, then power back on. This resolves 60% of common Clover issues for {city} businesses.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Ensure your WiFi or ethernet is working. Try loading a webpage on another device. Many Clover problems in Missouri stem from connectivity issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear the Clover Cache</h3>
                    <p>Go to Settings > Apps > Clover > Clear Cache. This can fix slow performance and freezing issues.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Still Having Issues? Call Us Directly</h3>
                    <p>Skip the Clover call center. Reach your dedicated CapClover rep at <a href="tel:{phone}" style="color:#1a5f2a;font-weight:bold;">{phone}</a> for immediate {city} support.</p>
                </div>
            </div>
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
                <a href="tel:{phone}" class="cta-btn primary">Call Now: {phone}</a>
                <a href="https://capclover.com/#apply" class="cta-btn secondary">Pre-Qualify Online</a>
            </div>
        </section>

        <!-- FAQ Section -->
        <section class="faq-section">
            <h2>Frequently Asked Questions</h2>
            <div class="faq-item">
                <div class="faq-question">How do I get Clover support in {city}, Missouri?</div>
                <div class="faq-answer">For immediate Clover support in {city}, you can call CapClover at {phone}. Skip the call center and reach your dedicated rep directly for faster resolution of your POS issues.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">What are the best Clover alternatives in {city}, MO?</div>
                <div class="faq-answer">CapClover offers {city} businesses a superior alternative with dedicated support, transparent pricing, and access to business funding up to $500,000. Call {phone} for a free consultation.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Why is my Clover POS not working in {city}?</div>
                <div class="faq-answer">Common Clover issues in {city} include connectivity problems, software glitches, and hardware malfunctions. Try restarting your device, checking your internet connection, or call {phone} for expert troubleshooting.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Can I get same-day Clover support in {city}, Missouri?</div>
                <div class="faq-answer">Yes! CapClover provides same-day support for {city} businesses. Call {phone} to speak directly with your dedicated representative - no call center wait times.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">How much does CapClover cost for {city} businesses?</div>
                <div class="faq-answer">CapClover offers transparent, competitive pricing for {city} merchants. Call {phone} for a personalized quote based on your business needs - no hidden fees or surprises.</div>
            </div>
        </section>

        <!-- Related Pages -->
        <section class="related-section">
            <h2>Related Help Topics</h2>
            <div class="related-links">
                <a href="clover-pos-not-working.html" class="related-link">Clover POS Not Working</a>
                <a href="clover-offline-mode.html" class="related-link">Clover Offline Mode Issues</a>
                <a href="clover-payment-declined.html" class="related-link">Payment Declined Errors</a>
                <a href="clover-printer-issues.html" class="related-link">Clover Printer Problems</a>
                <a href="cancel-clover-subscription.html" class="related-link">Cancel Clover Subscription</a>
                <a href="clover-alternatives-better-pricing.html" class="related-link">Better Priced Alternatives</a>
            </div>
        </section>

        <!-- Disclaimer -->
        <footer class="disclaimer">
            <strong>Important Disclaimer</strong>
            CapClover is an independent merchant services provider and is not affiliated with, endorsed by, or sponsored by Clover Network, LLC or First Data Corporation. "Clover" is a registered trademark of Clover Network, LLC. This page is intended to provide helpful information and alternative solutions for businesses experiencing issues with their POS systems. Individual results may vary. Business funding subject to approval and terms.
            <br><br>
            &copy; {year} CapClover. All rights reserved. | <a href="https://capclover.com/privacy" style="color:#ccc;">Privacy Policy</a> | <a href="https://capclover.com/terms" style="color:#ccc;">Terms of Service</a>
        </footer>
    </div>

    <!-- Mobile Floating Call Button -->
    <a href="tel:{phone}" class="mobile-call-btn">
        <svg width="32" height="32" fill="currentColor" viewBox="0 0 16 16">
            <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
        </svg>
    </a>
</body>
</html>"""


def generate_pages():
    """Generate all 50 Missouri city pages."""
    output_dir = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
    os.makedirs(output_dir, exist_ok=True)

    generated = []

    for slug, city in CITIES:
        filename = f"clover-support-{slug}-missouri.html"
        filepath = os.path.join(output_dir, filename)

        content = TEMPLATE.format(city=city, slug=slug, phone=PHONE_NUMBER, year=YEAR)

        with open(filepath, "w") as f:
            f.write(content)

        generated.append(filename)
        print(f"Generated: {filename}")

    print(f"\nTotal pages generated: {len(generated)}")
    return generated


if __name__ == "__main__":
    generate_pages()
