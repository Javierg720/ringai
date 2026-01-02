#!/usr/bin/env python3
"""
Generate 30 SEO landing pages for CapClover targeting cities.
"""

import os
from datetime import datetime

TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
PHONE_NUMBER = "(971) 408-0163"
YEAR = datetime.now().year

# Read template
with open(TEMPLATE_PATH, "r") as f:
    TEMPLATE = f.read()

# Page configurations
PAGES = {
    # 1-10: clover-help-{city}.html
    "help": [
        "Irving",
        "Fremont",
        "Spokane",
        "Richmond",
        "Boise",
        "San-Bernardino",
        "Birmingham",
        "Modesto",
        "Des-Moines",
        "Rochester",
    ],
    # 11-20: clover-problems-{city}.html
    "problems": [
        "Tacoma",
        "Fontana",
        "Oxnard",
        "Moreno-Valley",
        "Fayetteville",
        "Huntington-Beach",
        "Yonkers",
        "Glendale-AZ",
        "Aurora-CO",
        "Montgomery",
    ],
    # 21-30: clover-issues-{city}.html
    "issues": [
        "Columbus-GA",
        "Amarillo",
        "Little-Rock",
        "Akron",
        "Shreveport",
        "Augusta",
        "Grand-Rapids",
        "Salt-Lake-City",
        "Tallahassee",
        "Huntsville",
    ],
}


def get_display_city(city):
    """Convert hyphenated city to display format."""
    return city.replace("-", " ")


def generate_help_page(city):
    """Generate content for clover-help-{city}.html pages."""
    display_city = get_display_city(city)
    slug = f"clover-help-{city.lower()}"

    return {
        "filename": f"clover-help-{city.lower()}.html",
        "slug": slug,
        "page_title": f"Clover Help in {display_city} - Get Assistance Now",
        "meta_description": f"Need Clover POS help in {display_city}? Skip the call center - reach your dedicated rep directly at {PHONE_NUMBER}. Fast solutions for {display_city} businesses.",
        "keywords": f"clover help {display_city}, clover support {display_city}, clover customer service {display_city}, clover pos help {display_city}, clover assistance {display_city}",
        "h1_title": f"Need Clover Help in {display_city}? Get Fast Solutions Today",
        "empathy_text": f"We understand how frustrating it is when your Clover POS isn't working and you can't reach support. {display_city} business owners deserve better than endless hold times and unhelpful responses. Skip the call center - reach your dedicated rep directly.",
        "fix_steps": f"""
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Restart Your Clover Device</h3>
                    <p>Hold the power button for 10 seconds, wait 30 seconds, then power back on. This resolves 60% of common issues for {display_city} merchants.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check Your Internet Connection</h3>
                    <p>Ensure your WiFi or Ethernet is working at your {display_city} location. Try switching between connections if one fails.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Clear the App Cache</h3>
                    <p>Go to Settings > Apps > Select the problematic app > Clear Cache. This fixes most app freezing issues affecting {display_city} businesses.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Contact Clover Support</h3>
                    <p>If issues persist, try Clover's support at 1-888-778-4763. Expect wait times of 30+ minutes for {display_city} merchants.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Skip the Wait - Call Your Dedicated Rep</h3>
                    <p>Tired of waiting? Call {PHONE_NUMBER} now to reach your dedicated CapClover rep directly - no call center, no hold times for {display_city} business owners.</p>
                </div>
            </div>
        """,
        "faq_html": f"""
            <div class="faq-item">
                <div class="faq-question">Why is my Clover device not connecting in {display_city}?</div>
                <div class="faq-answer">Common causes include WiFi issues, outdated software, or hardware problems. Try restarting your router and device first. If problems persist, {display_city} merchants can reach a dedicated CapClover rep directly at {PHONE_NUMBER} for faster solutions.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">How long is Clover's support wait time for {display_city}?</div>
                <div class="faq-answer">Many {display_city} business owners report wait times of 30-60 minutes or more. Skip the call center - CapClover offers direct access to your dedicated rep at {PHONE_NUMBER}.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Can I switch from Clover to another POS in {display_city}?</div>
                <div class="faq-answer">Yes! Many {display_city} businesses are switching to alternatives with better support and funding options up to $500,000. Call {PHONE_NUMBER} to learn more.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Is there local Clover help available in {display_city}?</div>
                <div class="faq-answer">Clover uses centralized support, not local offices. However, CapClover provides dedicated reps who understand {display_city} business needs and answer their direct line at {PHONE_NUMBER}.</div>
            </div>
        """,
        "faq_schema": f"""
            {{
                "@type": "Question",
                "name": "Why is my Clover device not connecting in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Common causes include WiFi issues, outdated software, or hardware problems. {display_city} merchants can reach a dedicated CapClover rep directly at {PHONE_NUMBER}."
                }}
            }},
            {{
                "@type": "Question",
                "name": "How long is Clover's support wait time for {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Many {display_city} business owners report wait times of 30-60 minutes or more. CapClover offers direct access to your dedicated rep."
                }}
            }},
            {{
                "@type": "Question",
                "name": "Can I switch from Clover to another POS in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Yes! Many {display_city} businesses are switching to alternatives with better support and funding options up to $500,000."
                }}
            }}
        """,
        "related_links": f"""
            <a href="clover-problems-tacoma.html" class="related-link">Clover Problems in Tacoma</a>
            <a href="clover-issues-columbus-ga.html" class="related-link">Clover Issues in Columbus</a>
            <a href="clover-help-fremont.html" class="related-link">Clover Help in Fremont</a>
            <a href="clover-billing-problems.html" class="related-link">Clover Billing Problems</a>
        """,
    }


def generate_problems_page(city):
    """Generate content for clover-problems-{city}.html pages."""
    display_city = get_display_city(city)
    slug = f"clover-problems-{city.lower()}"

    return {
        "filename": f"clover-problems-{city.lower()}.html",
        "slug": slug,
        "page_title": f"Clover Problems in {display_city} - Solutions & Help",
        "meta_description": f"Experiencing Clover problems in {display_city}? Get solutions for billing issues, device errors, and poor support. Skip the call center - reach your dedicated rep directly at {PHONE_NUMBER}.",
        "keywords": f"clover problems {display_city}, clover issues {display_city}, clover not working {display_city}, clover billing problems {display_city}, clover device problems {display_city}",
        "h1_title": f"Clover Problems in {display_city}? We Can Help You Fix Them",
        "empathy_text": f"Dealing with Clover problems is the last thing any {display_city} business owner needs. Whether it's billing issues, device malfunctions, or terrible customer service, you're not alone. Skip the call center - reach your dedicated rep directly.",
        "fix_steps": f"""
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Document Your Problem</h3>
                    <p>Take screenshots or note error codes. This speeds up resolution whether you contact Clover or switch providers in {display_city}.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Check for Known Outages</h3>
                    <p>Visit Clover's status page or social media for reported outages affecting {display_city} merchants and businesses.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Review Your Monthly Statement</h3>
                    <p>Many {display_city} businesses find problems stem from unexpected charges. Compare your statement against your contract terms.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>File a Formal Complaint</h3>
                    <p>If Clover isn't resolving your issue, {display_city} merchants can file a BBB complaint to escalate your case.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Explore Better Alternatives</h3>
                    <p>CapClover offers dedicated support, transparent pricing, and business funding up to $500,000 for {display_city} businesses. Call {PHONE_NUMBER} now.</p>
                </div>
            </div>
        """,
        "faq_html": f"""
            <div class="faq-item">
                <div class="faq-question">Why does Clover keep charging hidden fees in {display_city}?</div>
                <div class="faq-answer">Many {display_city} merchants report unexpected fees for PCI compliance, batch processing, and statement fees. CapClover offers transparent pricing with no hidden charges. Call {PHONE_NUMBER} to learn more.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">How do I cancel my Clover account in {display_city}?</div>
                <div class="faq-answer">Contact Clover at 1-888-778-4763 to cancel, but beware of early termination fees. {display_city} businesses switching to CapClover get help navigating the transition at {PHONE_NUMBER}.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">What if Clover won't fix my problem in {display_city}?</div>
                <div class="faq-answer">If you've exhausted Clover's support, {display_city} business owners can call CapClover at {PHONE_NUMBER} for immediate assistance and better alternatives.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Are other {display_city} businesses having Clover problems?</div>
                <div class="faq-answer">Yes, many {display_city} merchants report similar issues with support wait times, billing discrepancies, and device malfunctions. You're not alone - call {PHONE_NUMBER} for solutions.</div>
            </div>
        """,
        "faq_schema": f"""
            {{
                "@type": "Question",
                "name": "Why does Clover keep charging hidden fees in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Many {display_city} merchants report unexpected fees for PCI compliance, batch processing, and statement fees. CapClover offers transparent pricing."
                }}
            }},
            {{
                "@type": "Question",
                "name": "How do I cancel my Clover account in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Contact Clover at 1-888-778-4763 to cancel, but beware of early termination fees. CapClover helps {display_city} businesses navigate the transition."
                }}
            }},
            {{
                "@type": "Question",
                "name": "What if Clover won't fix my problem in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "If you've exhausted Clover's support, {display_city} business owners can call CapClover for immediate assistance and better alternatives."
                }}
            }}
        """,
        "related_links": f"""
            <a href="clover-help-irving.html" class="related-link">Clover Help in Irving</a>
            <a href="clover-issues-amarillo.html" class="related-link">Clover Issues in Amarillo</a>
            <a href="clover-problems-fontana.html" class="related-link">Clover Problems in Fontana</a>
            <a href="clover-bad-customer-service.html" class="related-link">Clover Bad Customer Service</a>
        """,
    }


def generate_issues_page(city):
    """Generate content for clover-issues-{city}.html pages."""
    display_city = get_display_city(city)
    slug = f"clover-issues-{city.lower()}"

    return {
        "filename": f"clover-issues-{city.lower()}.html",
        "slug": slug,
        "page_title": f"Clover Issues in {display_city} - Expert Help Available",
        "meta_description": f"Clover issues in {display_city}? Get expert help with device errors, payment failures, and support problems. Skip the call center - reach your dedicated rep directly at {PHONE_NUMBER}.",
        "keywords": f"clover issues {display_city}, clover errors {display_city}, clover device issues {display_city}, clover payment issues {display_city}, fix clover {display_city}",
        "h1_title": f"Resolve Clover Issues in {display_city} - Expert Support Available",
        "empathy_text": f"Clover issues shouldn't stop your {display_city} business from running smoothly. From frozen screens to payment processing failures, we've helped thousands of merchants get back on track. Skip the call center - reach your dedicated rep directly.",
        "fix_steps": f"""
            <div class="fix-step">
                <div class="step-number">1</div>
                <div class="step-content">
                    <h3>Identify the Error Code</h3>
                    <p>Write down any error codes or messages. Search Clover's knowledge base for specific solutions for {display_city} merchants.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">2</div>
                <div class="step-content">
                    <h3>Perform a Soft Reset</h3>
                    <p>Press and hold the power button for 8 seconds. This clears temporary glitches without losing data for your {display_city} business.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">3</div>
                <div class="step-content">
                    <h3>Update Your Software</h3>
                    <p>Go to Settings > About > Check for Updates. Outdated software causes many common issues for {display_city} Clover users.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">4</div>
                <div class="step-content">
                    <h3>Test with a Different Payment Method</h3>
                    <p>If card processing fails, try cash mode to determine if it's a network or device issue at your {display_city} location.</p>
                </div>
            </div>
            <div class="fix-step">
                <div class="step-number">5</div>
                <div class="step-content">
                    <h3>Get Expert Help Fast</h3>
                    <p>Stop struggling alone. CapClover connects {display_city} merchants with dedicated reps who answer immediately at {PHONE_NUMBER}.</p>
                </div>
            </div>
        """,
        "faq_html": f"""
            <div class="faq-item">
                <div class="faq-question">Why does my Clover keep freezing in {display_city}?</div>
                <div class="faq-answer">Freezing often indicates memory issues, software bugs, or connectivity problems. {display_city} merchants can try clearing cache or performing a factory reset. For persistent issues, call {PHONE_NUMBER} to discuss upgrading to a more reliable system.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">How do I fix Clover payment declined errors in {display_city}?</div>
                <div class="faq-answer">Payment declines may be due to card issues, network problems, or account holds. Check your merchant account status and contact your processor. {display_city} businesses report faster resolution with CapClover's direct support at {PHONE_NUMBER}.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">Is there a better alternative to Clover in {display_city}?</div>
                <div class="faq-answer">Yes! Many {display_city} business owners are switching to solutions with better support, lower fees, and access to business funding up to $500,000. Call {PHONE_NUMBER} to learn more.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question">How can I get faster support for Clover issues in {display_city}?</div>
                <div class="faq-answer">Skip Clover's long hold times. Call {PHONE_NUMBER} to reach your dedicated CapClover rep directly - no call center, immediate answers for {display_city} businesses.</div>
            </div>
        """,
        "faq_schema": f"""
            {{
                "@type": "Question",
                "name": "Why does my Clover keep freezing in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Freezing often indicates memory issues, software bugs, or connectivity problems. {display_city} merchants can try clearing cache or performing a factory reset."
                }}
            }},
            {{
                "@type": "Question",
                "name": "How do I fix Clover payment declined errors in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Payment declines may be due to card issues, network problems, or account holds. {display_city} businesses report faster resolution with CapClover's direct support."
                }}
            }},
            {{
                "@type": "Question",
                "name": "Is there a better alternative to Clover in {display_city}?",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "Yes! Many {display_city} business owners are switching to solutions with better support, lower fees, and access to business funding up to $500,000."
                }}
            }}
        """,
        "related_links": f"""
            <a href="clover-help-spokane.html" class="related-link">Clover Help in Spokane</a>
            <a href="clover-problems-yonkers.html" class="related-link">Clover Problems in Yonkers</a>
            <a href="clover-issues-shreveport.html" class="related-link">Clover Issues in Shreveport</a>
            <a href="clover-alternatives-better-support.html" class="related-link">Clover Alternatives</a>
        """,
    }


DISCLAIMER = """CapClover is an independent business funding provider and is not affiliated with, endorsed by, or sponsored by Clover Network, LLC or Fiserv, Inc. "Clover" is a registered trademark of Clover Network, LLC. This page provides general troubleshooting information and alternative solutions. We do not provide technical support for Clover products directly. CapClover offers business funding solutions as an alternative for merchants experiencing difficulties with their current providers. All funding decisions are subject to credit approval and other eligibility requirements."""


def generate_page(page_type, city):
    """Generate a single page based on type and city."""
    if page_type == "help":
        content = generate_help_page(city)
    elif page_type == "problems":
        content = generate_problems_page(city)
    elif page_type == "issues":
        content = generate_issues_page(city)
    else:
        raise ValueError(f"Unknown page type: {page_type}")

    # Fill template
    html = TEMPLATE
    html = html.replace("{{slug}}", content["slug"])
    html = html.replace("{{page_title}}", content["page_title"])
    html = html.replace("{{meta_description}}", content["meta_description"])
    html = html.replace("{{keywords}}", content["keywords"])
    html = html.replace("{{h1_title}}", content["h1_title"])
    html = html.replace("{{empathy_text}}", content["empathy_text"])
    html = html.replace("{{fix_steps}}", content["fix_steps"])
    html = html.replace("{{faq_html}}", content["faq_html"])
    html = html.replace("{{faq_schema}}", content["faq_schema"])
    html = html.replace("{{related_links}}", content["related_links"])
    html = html.replace("{{phone_number}}", PHONE_NUMBER)
    html = html.replace("{{disclaimer}}", DISCLAIMER)
    html = html.replace("{{year}}", str(YEAR))

    return content["filename"], html


def main():
    """Generate all 30 pages."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    generated = []

    for page_type, cities in PAGES.items():
        for city in cities:
            filename, html = generate_page(page_type, city)
            filepath = os.path.join(OUTPUT_DIR, filename)

            with open(filepath, "w") as f:
                f.write(html)

            generated.append(filename)
            print(f"Generated: {filename}")

    print(f"\nTotal pages generated: {len(generated)}")
    return generated


if __name__ == "__main__":
    main()
