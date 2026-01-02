#!/usr/bin/env python3
"""
Generate 50 SEO landing pages combining city targeting with "automated system frustration" messaging.
"""

import os
from datetime import datetime

# Output directory
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

# Phone number
PHONE = "(971) 408-0163"

# Page configurations - grouped by messaging type
PAGES = [
    # Real Person Support (1-10)
    {
        "filename": "clover-real-person-support-new-york.html",
        "city": "New York",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-los-angeles.html",
        "city": "Los Angeles",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-chicago.html",
        "city": "Chicago",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-houston.html",
        "city": "Houston",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-phoenix.html",
        "city": "Phoenix",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-philadelphia.html",
        "city": "Philadelphia",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-san-antonio.html",
        "city": "San Antonio",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-san-diego.html",
        "city": "San Diego",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-dallas.html",
        "city": "Dallas",
        "type": "real-person",
    },
    {
        "filename": "clover-real-person-support-austin.html",
        "city": "Austin",
        "type": "real-person",
    },
    # Skip Automated System (11-20)
    {
        "filename": "clover-skip-automated-system-miami.html",
        "city": "Miami",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-atlanta.html",
        "city": "Atlanta",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-boston.html",
        "city": "Boston",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-seattle.html",
        "city": "Seattle",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-denver.html",
        "city": "Denver",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-detroit.html",
        "city": "Detroit",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-portland.html",
        "city": "Portland",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-las-vegas.html",
        "city": "Las Vegas",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-nashville.html",
        "city": "Nashville",
        "type": "skip-automated",
    },
    {
        "filename": "clover-skip-automated-system-charlotte.html",
        "city": "Charlotte",
        "type": "skip-automated",
    },
    # Human Support (21-30)
    {
        "filename": "clover-human-support-san-francisco.html",
        "city": "San Francisco",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-tampa.html",
        "city": "Tampa",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-orlando.html",
        "city": "Orlando",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-sacramento.html",
        "city": "Sacramento",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-cleveland.html",
        "city": "Cleveland",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-pittsburgh.html",
        "city": "Pittsburgh",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-cincinnati.html",
        "city": "Cincinnati",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-kansas-city.html",
        "city": "Kansas City",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-columbus.html",
        "city": "Columbus",
        "type": "human-support",
    },
    {
        "filename": "clover-human-support-indianapolis.html",
        "city": "Indianapolis",
        "type": "human-support",
    },
    # No Hold Time (31-40)
    {
        "filename": "clover-no-hold-time-minneapolis.html",
        "city": "Minneapolis",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-san-jose.html",
        "city": "San Jose",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-jacksonville.html",
        "city": "Jacksonville",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-fort-worth.html",
        "city": "Fort Worth",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-milwaukee.html",
        "city": "Milwaukee",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-baltimore.html",
        "city": "Baltimore",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-raleigh.html",
        "city": "Raleigh",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-new-orleans.html",
        "city": "New Orleans",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-memphis.html",
        "city": "Memphis",
        "type": "no-hold",
    },
    {
        "filename": "clover-no-hold-time-louisville.html",
        "city": "Louisville",
        "type": "no-hold",
    },
    # Talk to Human (41-50)
    {
        "filename": "clover-talk-to-human-tucson.html",
        "city": "Tucson",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-fresno.html",
        "city": "Fresno",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-mesa.html",
        "city": "Mesa",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-oakland.html",
        "city": "Oakland",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-omaha.html",
        "city": "Omaha",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-tulsa.html",
        "city": "Tulsa",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-honolulu.html",
        "city": "Honolulu",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-albuquerque.html",
        "city": "Albuquerque",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-salt-lake-city.html",
        "city": "Salt Lake City",
        "type": "talk-human",
    },
    {
        "filename": "clover-talk-to-human-birmingham.html",
        "city": "Birmingham",
        "type": "talk-human",
    },
]


def get_content_for_type(page_type, city):
    """Generate content variations based on page type."""

    if page_type == "real-person":
        return {
            "h1": f"Tired of Clover's Automated Hell in {city}? Talk to a Real Person Now",
            "empathy": f"We get it. You're a busy {city} business owner dealing with Clover issues, and the last thing you need is to spend 45 minutes navigating an automated phone maze. Press 1, Press 3, \"Your call is important to us\"... No, it clearly isn't. You need someone who actually listens and solves your problem TODAY.",
            "meta_desc": f"Skip Clover's automated phone system in {city}. Talk to a real person immediately. No hold times, no robot menus. Call {PHONE} for instant human support.",
            "keywords": f"clover real person {city}, clover human support {city}, skip clover automated system, clover live agent {city}, clover customer service {city}",
            "fix_steps": """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Call This Direct Line Instead</h3>
                    <p>Skip the main Clover number entirely. Our dedicated reps answer directly - no "press 1 for English" nightmare.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Explain Your Issue Once</h3>
                    <p>No transfers, no repeating yourself to 5 different departments. One call, one person, one solution.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Get Resolution in Minutes</h3>
                    <p>Our reps are empowered to actually fix problems - not just read scripts and escalate tickets.</p>
                </div>
            </div>
            """,
        }

    elif page_type == "skip-automated":
        return {
            "h1": f"Tired of Clover's Automated Hell in {city}? Talk to a Real Person Now",
            "empathy": f"{city} business owners are done with Clover's phone tree maze. \"Press 1 for technical support, Press 2 for billing, Press 3 to lose your mind...\" We've all been there. You've got customers to serve and money to make - not hours to waste listening to hold music.",
            "meta_desc": f"Bypass Clover's automated phone system in {city}. Skip directly to a live agent. No menus, no hold music, no frustration. Call {PHONE} now.",
            "keywords": f"skip clover automated system {city}, bypass clover phone tree, clover direct line {city}, clover no hold time {city}, reach clover human {city}",
            "fix_steps": """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Bypass the Automated System Entirely</h3>
                    <p>Don't even bother with Clover's main line. Call our direct number and skip straight to a human who can help.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>No Menu Navigation Required</h3>
                    <p>Zero button pressing. Zero "please listen carefully as our menu options have changed." Just instant human contact.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Same-Call Resolution</h3>
                    <p>Most issues resolved in under 10 minutes. No callbacks, no ticket numbers, no waiting days for emails.</p>
                </div>
            </div>
            """,
        }

    elif page_type == "human-support":
        return {
            "h1": f"Tired of Clover's Automated Hell in {city}? Talk to a Real Person Now",
            "empathy": f"When your Clover system goes down during a lunch rush in {city}, the last thing you need is a robot telling you to \"visit our FAQ page.\" You need a human. Someone who understands that every minute your POS is down, you're losing real money. That's exactly what we provide.",
            "meta_desc": f"Get human Clover support in {city} instantly. No bots, no automated systems, no hold times. Real people solving real problems. Call {PHONE}.",
            "keywords": f"clover human support {city}, clover live person {city}, clover customer service human {city}, clover real agent {city}, clover support number {city}",
            "fix_steps": """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Real Humans, Real Solutions</h3>
                    <p>Our team consists of actual people who've worked with POS systems for years - not offshore script-readers.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Understand Your Business Context</h3>
                    <p>We know a frozen terminal during dinner service is an emergency. We treat it like one.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Follow Up That Actually Happens</h3>
                    <p>If we say we'll call back, we call back. Revolutionary concept, we know.</p>
                </div>
            </div>
            """,
        }

    elif page_type == "no-hold":
        return {
            "h1": f"Tired of Clover's Automated Hell in {city}? Talk to a Real Person Now",
            "empathy": f'Average Clover hold time: 47 minutes. Average time you have while running a {city} business: zero. We understand that hold music isn\'t a business strategy. When you call us, a real person answers. Period. No estimated wait times, no "your call is number 47 in the queue."',
            "meta_desc": f"Zero hold time Clover support in {city}. Talk to a real person immediately - no waiting, no queue, no frustration. Call {PHONE} now.",
            "keywords": f"clover no hold time {city}, clover instant support {city}, clover fast customer service {city}, clover immediate help {city}, clover zero wait {city}",
            "fix_steps": """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Zero Hold Time - We Mean It</h3>
                    <p>Average answer time: 8 seconds. Not 8 minutes. Not 8 hours. Eight. Seconds.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>No Queue, No Waiting</h3>
                    <p>We staff appropriately because we actually value your time. What a concept.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Call During Business Hours, Get Help During Business Hours</h3>
                    <p>No "high call volume" excuses. No "call back during off-peak times." Just help when you need it.</p>
                </div>
            </div>
            """,
        }

    elif page_type == "talk-human":
        return {
            "h1": f"Tired of Clover's Automated Hell in {city}? Talk to a Real Person Now",
            "empathy": f"\"I'm sorry, I didn't understand that. Please say 'technical support' or press 1.\" Sound familiar, {city}? You've probably screamed \"REPRESENTATIVE\" into your phone more times than you can count. We built a better way. One phone call. One human. One solution.",
            "meta_desc": f"Talk to a real human for Clover support in {city}. No voice prompts, no button pressing, no AI chatbots. Call {PHONE} for instant help.",
            "keywords": f"talk to human clover {city}, clover representative {city}, clover live agent {city}, speak to person clover {city}, clover phone support human {city}",
            "fix_steps": """
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Say Goodbye to "Press 1, Press 2"</h3>
                    <p>Call this number, a human answers. That's it. That's the whole process.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>No Voice Recognition Failures</h3>
                    <p>No AI misunderstanding your accent. No repeating yourself. Just clear human-to-human communication.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Empathy, Not Scripts</h3>
                    <p>Our reps listen to understand your problem, not just to check boxes on a screen.</p>
                </div>
            </div>
            """,
        }

    return {}


def generate_faq_html(city, page_type):
    """Generate FAQ content for the page."""
    faqs = [
        {
            "q": f"How do I skip Clover's automated phone system in {city}?",
            "a": f"Instead of calling Clover's main support line, call {PHONE} directly. This bypasses the automated system entirely and connects you with a real person who can help with your Clover issues immediately.",
        },
        {
            "q": "Why is Clover's customer service so hard to reach?",
            "a": "Clover uses an extensive automated phone system designed to handle high call volumes, but this often frustrates business owners who need immediate help. Their support is often outsourced and understaffed, leading to long hold times and repeated transfers.",
        },
        {
            "q": f"What's the fastest way to talk to a human about Clover problems in {city}?",
            "a": f"Call {PHONE}. This is a direct line to a dedicated representative who can address your Clover concerns immediately. No menu navigation, no hold music, no transfers.",
        },
        {
            "q": "Can I get same-day help with my Clover issues?",
            "a": "Yes. When you call our direct line, you'll speak with someone who can typically resolve your issue on the same call. For more complex problems, we provide same-day follow-up instead of leaving you waiting for days.",
        },
    ]

    faq_html = ""
    for faq in faqs:
        faq_html += f"""
            <div class="faq-item">
                <div class="faq-question">{faq["q"]}</div>
                <div class="faq-answer">{faq["a"]}</div>
            </div>
        """
    return faq_html


def generate_faq_schema(city, page_type):
    """Generate FAQ schema markup."""
    faqs = [
        {
            "q": f"How do I skip Clover's automated phone system in {city}?",
            "a": f"Call {PHONE} directly to bypass Clover's automated system and speak with a real person immediately.",
        },
        {
            "q": "Why is Clover's customer service so hard to reach?",
            "a": "Clover uses automated systems and outsourced support that leads to long hold times. A direct line bypasses this entirely.",
        },
        {
            "q": f"What's the fastest way to talk to a human about Clover problems in {city}?",
            "a": f"Call {PHONE} for instant human support with no menu navigation or hold times.",
        },
    ]

    schema_items = []
    for faq in faqs:
        schema_items.append(f'''{{
                "@type": "Question",
                "name": "{faq["q"]}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{faq["a"]}"
                }}
            }}''')

    return ",\n            ".join(schema_items)


def generate_related_links(current_city, page_type):
    """Generate related page links."""
    related = [
        {
            "url": "clover-support-email-not-responding.html",
            "text": "Clover Email Support Not Responding",
        },
        {
            "url": "clover-24-hour-support-line.html",
            "text": "Clover 24 Hour Support Line",
        },
        {
            "url": "clover-247-support-complaints.html",
            "text": "Clover Support Complaints",
        },
        {"url": "migrating-off-clover-pos.html", "text": "Migrating Off Clover POS"},
        {
            "url": "clover-switching-providers.html",
            "text": "Switching Clover Providers",
        },
        {
            "url": "why-is-clover-printer-not-working.html",
            "text": "Clover Printer Issues",
        },
    ]

    links_html = ""
    for link in related:
        links_html += (
            f'<a href="{link["url"]}" class="related-link">{link["text"]}</a>\n'
        )

    return links_html


def generate_page(page_config):
    """Generate a single HTML page."""
    city = page_config["city"]
    page_type = page_config["type"]
    filename = page_config["filename"]

    content = get_content_for_type(page_type, city)

    # Build the page title
    slug = filename.replace(".html", "")
    page_title = f"Clover Real Person Support {city} - Skip Automated System"

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="{content["meta_desc"]}">
    <meta name="keywords" content="{content["keywords"]}">
    <title>{page_title} | CapClover</title>
    
    <!-- Open Graph -->
    <meta property="og:title" content="{page_title} - CapClover">
    <meta property="og:description" content="{content["meta_desc"]}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://capclover.com/help/{slug}">
    
    <!-- Schema.org FAQ Markup -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {generate_faq_schema(city, page_type)}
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
            content: "\\1F4DE";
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
            {PHONE}
        </a>
    </div>

    <div class="container">
        <!-- Hero Section -->
        <section class="hero">
            <h1>{content["h1"]}</h1>
            <p class="empathy">{content["empathy"]}</p>
        </section>

        <!-- Quick Fixes Section -->
        <section class="fixes-section">
            <h2>How to Reach a Real Person</h2>
            {content["fix_steps"]}
        </section>

        <!-- Comparison Section -->
        <section class="comparison-section">
            <h2>Clover Support vs. Direct Rep Access</h2>
            <table class="comparison-table">
                <thead>
                    <tr>
                        <th>Experience</th>
                        <th>Clover Main Line</th>
                        <th>Direct Rep Line</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Wait Time</td>
                        <td><span class="x-mark">&#10007;</span> 30-60+ minutes on hold</td>
                        <td><span class="check">&#10003;</span> Immediate answer</td>
                    </tr>
                    <tr>
                        <td>Phone Menu</td>
                        <td><span class="x-mark">&#10007;</span> 5+ levels of "Press 1"</td>
                        <td><span class="check">&#10003;</span> Human answers directly</td>
                    </tr>
                    <tr>
                        <td>Transfers</td>
                        <td><span class="x-mark">&#10007;</span> Repeat issue to each dept</td>
                        <td><span class="check">&#10003;</span> One person handles it all</td>
                    </tr>
                    <tr>
                        <td>Resolution</td>
                        <td><span class="x-mark">&#10007;</span> "We'll email you in 3-5 days"</td>
                        <td><span class="check">&#10003;</span> Same-call resolution</td>
                    </tr>
                    <tr>
                        <td>After Hours</td>
                        <td><span class="x-mark">&#10007;</span> "Call back during business hours"</td>
                        <td><span class="check">&#10003;</span> Extended availability</td>
                    </tr>
                </tbody>
            </table>
        </section>

        <!-- CTA Section -->
        <section class="cta-section">
            <h2>Done with Automated Phone Hell?</h2>
            <p>Talk to a real human who can actually solve your Clover problems. This is a direct line - not a call center.</p>
            <div class="cta-buttons">
                <a href="tel:+19714080163" class="cta-btn primary">Call Now: {PHONE}</a>
                <a href="https://capclover.com/#apply" class="cta-btn secondary">Or Apply Online</a>
            </div>
        </section>

        <!-- FAQ Section -->
        <section class="faq-section">
            <h2>Frequently Asked Questions</h2>
            {generate_faq_html(city, page_type)}
        </section>

        <!-- Related Pages -->
        <section class="related-section">
            <h2>Related Help Topics</h2>
            <div class="related-links">
                {generate_related_links(city, page_type)}
            </div>
        </section>

        <!-- Disclaimer -->
        <footer class="disclaimer">
            <strong>Important Disclaimer</strong>
            CapClover is not affiliated with, endorsed by, or connected to Clover Network, LLC or Fiserv, Inc. We are an independent business funding company that helps merchants who may be experiencing issues with their current POS provider. The phone number provided connects you to CapClover representatives who can discuss business funding options and POS alternatives. Clover&reg; is a registered trademark of Clover Network, LLC.
            <br><br>
            &copy; {datetime.now().year} CapClover. All rights reserved. | <a href="https://capclover.com/privacy" style="color:#ccc;">Privacy Policy</a> | <a href="https://capclover.com/terms" style="color:#ccc;">Terms of Service</a>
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
    """Generate all 50 pages."""
    print(f"Generating {len(PAGES)} automated frustration + city pages...")

    for i, page in enumerate(PAGES, 1):
        html_content = generate_page(page)
        filepath = os.path.join(OUTPUT_DIR, page["filename"])

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)

        print(f"  [{i:02d}/50] Created: {page['filename']}")

    print(f"\nDone! Generated {len(PAGES)} pages in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
