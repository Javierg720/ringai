#!/usr/bin/env python3
"""
Generate state-targeted SEO landing pages for CapClover
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)

# Page definitions: (filename, keyword_type, state_name)
PAGES = [
    ("clover-support-california.html", "support", "California"),
    ("clover-customer-service-texas.html", "customer-service", "Texas"),
    ("clover-down-florida.html", "down", "Florida"),
    ("clover-problems-new-york-state.html", "problems", "New York State"),
    ("clover-help-pennsylvania.html", "help", "Pennsylvania"),
    ("clover-error-illinois.html", "error", "Illinois"),
    ("clover-fees-ohio.html", "fees", "Ohio"),
    ("clover-outage-georgia.html", "outage", "Georgia"),
    ("clover-support-north-carolina.html", "support", "North Carolina"),
    ("clover-issues-michigan.html", "issues", "Michigan"),
    ("clover-down-new-jersey.html", "down", "New Jersey"),
    ("clover-help-virginia.html", "help", "Virginia"),
    ("clover-problems-washington.html", "problems", "Washington"),
    ("clover-support-arizona.html", "support", "Arizona"),
    ("clover-error-massachusetts.html", "error", "Massachusetts"),
    ("clover-customer-service-tennessee.html", "customer-service", "Tennessee"),
    ("clover-fees-indiana.html", "fees", "Indiana"),
    ("clover-outage-missouri.html", "outage", "Missouri"),
    ("clover-support-maryland.html", "support", "Maryland"),
    ("clover-issues-wisconsin.html", "issues", "Wisconsin"),
    ("clover-down-colorado.html", "down", "Colorado"),
    ("clover-help-minnesota.html", "help", "Minnesota"),
    ("clover-problems-south-carolina.html", "problems", "South Carolina"),
    ("clover-support-alabama.html", "support", "Alabama"),
    ("clover-error-louisiana.html", "error", "Louisiana"),
    ("clover-customer-service-kentucky.html", "customer-service", "Kentucky"),
    ("clover-fees-oregon.html", "fees", "Oregon"),
    ("clover-outage-oklahoma.html", "outage", "Oklahoma"),
    ("clover-support-connecticut.html", "support", "Connecticut"),
    ("clover-issues-utah.html", "issues", "Utah"),
]

# Content templates by keyword type
CONTENT_BY_TYPE = {
    "support": {
        "h1": "Clover POS Support in {state} - Get Real Help Now",
        "meta_desc": "Frustrated with Clover support in {state}? Skip the call center and reach a dedicated rep directly at {phone}. Same-day responses, real solutions.",
        "keywords": "clover support {state}, clover help {state_lower}, clover customer service {state_lower}, clover pos support, clover tech support {state_lower}",
        "empathy": "We know how frustrating it is trying to get support from Clover in {state}. Hours on hold, transferred between departments, and still no resolution. {state} business owners deserve better - that's why we offer direct access to your own dedicated representative who actually picks up the phone.",
        "steps": [
            (
                "Check Clover Status Page",
                "Before calling support, verify if there's a known system outage affecting {state} merchants at status.clover.com.",
            ),
            (
                "Restart Your Device",
                "Power off your Clover device completely, wait 30 seconds, then power back on. This resolves 60% of common issues.",
            ),
            (
                "Verify Network Connection",
                "Ensure your WiFi or ethernet connection is stable. Test by opening another app that requires internet.",
            ),
            (
                "Clear App Cache",
                "Go to Settings > Apps > [Problem App] > Clear Cache to resolve many software glitches.",
            ),
            (
                "Call Your Dedicated Rep",
                "Skip the Clover call center entirely. Call {phone} to reach your assigned CapClover representative directly.",
            ),
        ],
        "faqs": [
            (
                "How do I contact Clover support in {state}?",
                "Clover's general support line often has long wait times. For faster service, {state} business owners can call CapClover at {phone} for immediate assistance from a dedicated representative.",
            ),
            (
                "Why is Clover support so hard to reach?",
                "Clover routes all calls through centralized call centers, leading to long hold times and impersonal service. CapClover assigns you a dedicated rep whose direct line is {phone}.",
            ),
            (
                "Can I get same-day support for my Clover issues?",
                "With CapClover, yes. Your dedicated representative is available during business hours and typically responds within minutes, not hours.",
            ),
            (
                "Is there a Clover support office in {state}?",
                "Clover doesn't maintain state-specific support offices. However, CapClover provides personalized support for {state} merchants at {phone}.",
            ),
        ],
    },
    "customer-service": {
        "h1": "Clover Customer Service Problems in {state}? Here's Your Solution",
        "meta_desc": "Tired of poor Clover customer service in {state}? Call {phone} for a dedicated rep who answers - no more hold music or transfers.",
        "keywords": "clover customer service {state_lower}, clover service problems, clover support issues {state_lower}, clover help line, clover customer care {state_lower}",
        "empathy": "If you're a {state} business owner fed up with Clover's customer service, you're not alone. We hear daily from merchants who've waited hours on hold, been transferred endlessly, or simply hung up on. It's time for something better - a real person who knows your business and answers when you call.",
        "steps": [
            (
                "Document Your Issue",
                "Write down the specific problem, error codes, and steps to reproduce before contacting support.",
            ),
            (
                "Try the Clover Dashboard",
                "Log into your Clover dashboard at clover.com to check for account alerts or messages.",
            ),
            (
                "Check Payment Processing",
                "If transactions are failing, verify your merchant account status hasn't changed.",
            ),
            (
                "Review Recent Updates",
                "Check if your device recently updated - new software can sometimes cause temporary issues.",
            ),
            (
                "Reach Your Dedicated Rep",
                "Skip the frustration - call {phone} to speak directly with your CapClover representative.",
            ),
        ],
        "faqs": [
            (
                "Why is Clover customer service so bad?",
                "Clover uses large call centers where representatives handle thousands of merchants. CapClover assigns you one dedicated rep at {phone} who knows your business.",
            ),
            (
                "How long are Clover hold times in {state}?",
                "Many {state} merchants report 30-60+ minute hold times with Clover. CapClover clients reach their rep directly - average connection time under 30 seconds.",
            ),
            (
                "Can I complain about Clover service?",
                "You can file complaints with Clover, but response times vary. For immediate help, {state} businesses call CapClover at {phone}.",
            ),
            (
                "Is there a better alternative to Clover support?",
                "Yes. CapClover provides {state} merchants with dedicated representatives, same-day responses, and direct phone lines - no call centers.",
            ),
        ],
    },
    "down": {
        "h1": "Clover Down in {state}? Check Status & Get Help Now",
        "meta_desc": "Is Clover down in {state}? Check real-time status and get immediate help at {phone}. Don't lose sales - we'll help you process payments.",
        "keywords": "clover down {state_lower}, clover outage {state_lower}, clover not working {state_lower}, clover system down, is clover down today {state_lower}",
        "empathy": "When Clover goes down, every minute costs your {state} business money. We understand the panic of a busy day with no way to process payments. That's why CapClover offers immediate response - because your business can't wait on hold while Clover figures things out.",
        "steps": [
            (
                "Check Official Status",
                "Visit status.clover.com to see if there's a known outage affecting {state} merchants.",
            ),
            (
                "Verify Your Internet",
                "Run a speed test - Clover needs stable connectivity. Try switching between WiFi and cellular/ethernet.",
            ),
            (
                "Force Restart Device",
                "Hold power button for 10 seconds to force restart. This often resolves connection issues.",
            ),
            (
                "Enable Offline Mode",
                "If available, enable offline payment mode to continue processing while connectivity is restored.",
            ),
            (
                "Call for Backup Solutions",
                "Reach your CapClover rep at {phone} for alternative payment processing options during outages.",
            ),
        ],
        "faqs": [
            (
                "Is Clover down right now in {state}?",
                "Check status.clover.com for real-time updates. If you need immediate assistance, {state} merchants can call {phone} for help.",
            ),
            (
                "What do I do if Clover is down during business hours?",
                "Enable offline mode if available, then call {phone} for backup payment processing solutions and status updates.",
            ),
            (
                "How often does Clover have outages?",
                "Clover experiences occasional outages that can affect merchants. CapClover helps {state} businesses prepare backup solutions at {phone}.",
            ),
            (
                "Can I process payments when Clover is down?",
                "Some Clover devices support offline mode. For additional backup options, {state} businesses call CapClover at {phone}.",
            ),
        ],
    },
    "problems": {
        "h1": "Clover Problems in {state}? Fast Solutions & Better Alternatives",
        "meta_desc": "Experiencing Clover problems in {state}? Get troubleshooting help and explore better options. Call {phone} for your dedicated rep.",
        "keywords": "clover problems {state_lower}, clover issues {state_lower}, clover not working, clover troubleshooting {state_lower}, clover pos problems {state_lower}",
        "empathy": "Clover problems don't just slow you down - they cost {state} businesses real money. Whether it's frozen screens, failed transactions, or software glitches, we've helped hundreds of {state} merchants find solutions. Sometimes the best solution is a better partner.",
        "steps": [
            (
                "Identify the Problem",
                "Note exactly what's happening - error messages, when it started, and what you were doing when it occurred.",
            ),
            (
                "Basic Troubleshooting",
                "Restart device, check connections, and ensure all cables are secure. 70% of issues resolve with these steps.",
            ),
            (
                "Check for Updates",
                "Go to Settings > About > System Updates to ensure your Clover software is current.",
            ),
            (
                "Review Transaction Logs",
                "Access your Clover dashboard to check if transactions are processing despite device issues.",
            ),
            (
                "Get Expert Help",
                "For persistent problems, {state} merchants call {phone} to speak with a dedicated CapClover rep.",
            ),
        ],
        "faqs": [
            (
                "Why does my Clover keep having problems?",
                "Common causes include outdated software, network issues, and hardware wear. {state} merchants get personalized diagnostics at {phone}.",
            ),
            (
                "Should I replace my Clover device?",
                "Not always necessary. Call {phone} for a free assessment - our {state} team can often resolve issues remotely.",
            ),
            (
                "What are common Clover problems in {state}?",
                "Payment processing failures, connectivity issues, and software freezes are frequently reported. Call {phone} for solutions.",
            ),
            (
                "Is there a more reliable POS option?",
                "CapClover helps {state} merchants evaluate their options with no obligation. Call {phone} to discuss.",
            ),
        ],
    },
    "help": {
        "h1": "Need Clover Help in {state}? Direct Line to Real Support",
        "meta_desc": "Need Clover help in {state}? Skip the wait - call {phone} for your dedicated rep. Real solutions from real people who answer the phone.",
        "keywords": "clover help {state_lower}, clover assistance {state_lower}, clover support {state_lower}, get help with clover, clover pos help {state_lower}",
        "empathy": "Getting help with Clover shouldn't feel like a part-time job. {state} business owners have enough to worry about without spending hours on hold. That's why we created CapClover - because you deserve a dedicated rep who actually picks up when you call.",
        "steps": [
            (
                "Define What You Need",
                "Be specific about whether you need technical help, billing assistance, or general guidance.",
            ),
            (
                "Access Self-Service Options",
                "Clover's Help Center at help.clover.com has guides for common tasks and issues.",
            ),
            (
                "Check Video Tutorials",
                "Clover's YouTube channel has step-by-step tutorials for device setup and features.",
            ),
            (
                "Join Merchant Forums",
                "Community forums sometimes have faster answers than official support.",
            ),
            (
                "Call Your Direct Line",
                "For immediate, personalized help, {state} businesses call their CapClover rep at {phone}.",
            ),
        ],
        "faqs": [
            (
                "Where can I get Clover help in {state}?",
                "While Clover offers general support, {state} merchants get faster, personalized help from CapClover at {phone}.",
            ),
            (
                "Is there free Clover help available?",
                "Yes, Clover has a help center online. For priority support, {state} businesses call CapClover at {phone} at no charge.",
            ),
            (
                "How do I learn to use Clover better?",
                "Online tutorials help with basics. For personalized training, {state} merchants contact their CapClover rep at {phone}.",
            ),
            (
                "Can someone walk me through Clover setup?",
                "Absolutely. {state} business owners call {phone} for guided setup assistance from a dedicated representative.",
            ),
        ],
    },
    "error": {
        "h1": "Clover Errors in {state}? Troubleshooting Guide & Expert Help",
        "meta_desc": "Getting Clover errors in {state}? Find quick fixes and expert help at {phone}. Your dedicated rep resolves errors fast - no call center wait.",
        "keywords": "clover error {state_lower}, clover error codes, clover troubleshooting {state_lower}, fix clover error, clover pos error {state_lower}",
        "empathy": "Clover errors can bring your {state} business to a standstill. Whether it's Error 400, 500, or a cryptic message you've never seen before, the last thing you need is to spend hours on hold. Get direct access to someone who can actually fix it.",
        "steps": [
            (
                "Note the Error Code",
                "Write down the exact error code and message - this helps diagnose the issue quickly.",
            ),
            (
                "Restart the Device",
                "Many error codes clear after a full restart. Power off completely, wait 30 seconds, restart.",
            ),
            (
                "Check Network Status",
                "Error codes 400-500 often relate to connectivity. Verify your internet is working properly.",
            ),
            (
                "Clear Cache and Data",
                "Go to Settings > Apps > Clover > Clear Cache. This resolves many software-related errors.",
            ),
            (
                "Get Expert Diagnosis",
                "For persistent errors, {state} merchants call {phone} for immediate troubleshooting from a dedicated rep.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error 500 mean?",
                "Error 500 indicates a server-side issue. If it persists, {state} merchants call {phone} for immediate assistance.",
            ),
            (
                "How do I fix Clover error codes?",
                "Start with a device restart, then check connectivity. For complex errors, call {phone} for expert help.",
            ),
            (
                "Why do I keep getting Clover errors?",
                "Recurring errors may indicate hardware, software, or account issues. {state} businesses get diagnostics at {phone}.",
            ),
            (
                "Is there a list of Clover error codes?",
                "Common codes include 400 (bad request), 500 (server error), and device-specific codes. Call {phone} for specific help.",
            ),
        ],
    },
    "fees": {
        "h1": "Frustrated with Clover Fees in {state}? Compare Your Options",
        "meta_desc": "Tired of high Clover fees in {state}? Get transparent pricing and up to $500K in business funding. Call {phone} to compare options.",
        "keywords": "clover fees {state_lower}, clover pricing {state_lower}, clover hidden fees, clover costs {state_lower}, clover processing fees {state_lower}",
        "empathy": "Many {state} business owners are shocked when they see their Clover statement - fees they didn't know existed, rates that keep climbing, and charges that seem to appear from nowhere. You deserve transparent pricing and a partner who doesn't nickel-and-dime you.",
        "steps": [
            (
                "Review Your Statement",
                "Go through your merchant statement line by line to identify all fees being charged.",
            ),
            (
                "Identify Hidden Fees",
                "Look for PCI fees, batch fees, statement fees, and other charges beyond processing rates.",
            ),
            (
                "Calculate Effective Rate",
                "Divide total fees by total sales to find your true processing cost percentage.",
            ),
            (
                "Compare Market Rates",
                "Research what competitors charge - you may be overpaying significantly.",
            ),
            (
                "Get a Free Analysis",
                "{state} merchants call {phone} for a no-obligation fee comparison and savings estimate.",
            ),
        ],
        "faqs": [
            (
                "What fees does Clover charge?",
                "Clover charges processing fees, monthly fees, equipment fees, and often hidden charges. {state} merchants get fee analysis at {phone}.",
            ),
            (
                "How can I lower my Clover fees?",
                "Negotiate rates, reduce chargebacks, or switch providers. Call {phone} for a free {state} merchant fee review.",
            ),
            (
                "Are Clover fees higher than competitors?",
                "Many {state} merchants find better rates elsewhere. Call {phone} for a no-obligation comparison.",
            ),
            (
                "What hidden fees should I watch for?",
                "PCI compliance, batch, statement, and early termination fees are common. {state} businesses call {phone} for transparent pricing.",
            ),
        ],
    },
    "outage": {
        "h1": "Clover Outage in {state}? Real-Time Status & Backup Solutions",
        "meta_desc": "Clover outage affecting {state}? Get real-time status updates and backup payment solutions. Call {phone} for immediate assistance.",
        "keywords": "clover outage {state_lower}, clover system down {state_lower}, clover service outage, clover server down {state_lower}, clover outage today {state_lower}",
        "empathy": "A Clover outage can turn a profitable day into a disaster for {state} businesses. Lost sales, frustrated customers, and no answers from support - it's a nightmare. CapClover ensures you're never left stranded with dedicated support and backup solutions.",
        "steps": [
            (
                "Confirm the Outage",
                "Check status.clover.com and Downdetector to verify if others in {state} are affected.",
            ),
            (
                "Test Alternative Devices",
                "If you have multiple Clover devices, test each one to isolate the issue.",
            ),
            (
                "Switch Connection Methods",
                "Try switching from WiFi to cellular hotspot or ethernet if available.",
            ),
            (
                "Prepare Backup Payment",
                "Have a backup payment method ready - mobile card reader, cash, or manual imprinter.",
            ),
            (
                "Get Outage Support",
                "{state} merchants call {phone} for real-time updates and alternative processing options.",
            ),
        ],
        "faqs": [
            (
                "Is there a Clover outage in {state} right now?",
                "Check status.clover.com for official updates. For immediate help, {state} businesses call {phone}.",
            ),
            (
                "How long do Clover outages last?",
                "Duration varies from minutes to hours. {state} merchants get real-time updates from their CapClover rep at {phone}.",
            ),
            (
                "What should I do during a Clover outage?",
                "Enable offline mode if available, prepare backup payment methods, and call {phone} for assistance.",
            ),
            (
                "How can I prepare for future outages?",
                "CapClover helps {state} businesses implement backup solutions. Call {phone} to discuss options.",
            ),
        ],
    },
    "issues": {
        "h1": "Clover Issues in {state}? Quick Fixes & Expert Support",
        "meta_desc": "Experiencing Clover issues in {state}? Get quick fixes and expert support at {phone}. Your dedicated rep solves problems fast.",
        "keywords": "clover issues {state_lower}, clover problems {state_lower}, clover not working {state_lower}, clover troubleshooting, clover pos issues {state_lower}",
        "empathy": "Every Clover issue costs your {state} business time and money. Whether transactions are failing, the screen is frozen, or you're getting strange errors, you need solutions now - not after an hour on hold with a call center.",
        "steps": [
            (
                "Identify the Issue Type",
                "Determine if it's hardware (device), software (app), or connectivity (network) related.",
            ),
            (
                "Perform Basic Reset",
                "Restart the device and router. This resolves the majority of common issues.",
            ),
            (
                "Check for Known Issues",
                "Search the Clover community forums and status page for your specific issue.",
            ),
            (
                "Document Everything",
                "Take screenshots or notes of error messages and behavior for faster troubleshooting.",
            ),
            (
                "Contact Your Rep",
                "For quick resolution, {state} businesses call their CapClover representative at {phone}.",
            ),
        ],
        "faqs": [
            (
                "Why does my Clover have so many issues?",
                "Common causes include software bugs, network problems, and hardware age. {state} merchants get diagnostics at {phone}.",
            ),
            (
                "How do I report Clover issues?",
                "You can report via Clover support, but for faster resolution, {state} businesses call CapClover at {phone}.",
            ),
            (
                "Are Clover issues common in {state}?",
                "We hear from many {state} merchants with similar frustrations. Call {phone} for personalized solutions.",
            ),
            (
                "Should I switch from Clover due to issues?",
                "That depends on your situation. {state} business owners call {phone} for an honest assessment.",
            ),
        ],
    },
}

# Related links for each page type
RELATED_LINKS = {
    "support": [
        ("Clover Customer Service Issues", "clover-customer-service-complaints.html"),
        ("Clover Error Troubleshooting", "clover-error-500.html"),
        ("Clover Outage Status", "clover-server-outage.html"),
        ("Switching from Clover", "clover-switching-providers.html"),
    ],
    "customer-service": [
        ("Clover Support Direct Line", "clover-support-contact-number.html"),
        ("Clover Tech Support Issues", "clover-tech-support-complaints.html"),
        ("Clover 24/7 Support Problems", "clover-247-support-complaints.html"),
        ("Migrating from Clover", "migrating-off-clover-pos.html"),
    ],
    "down": [
        ("Clover Server Outage", "clover-server-outage.html"),
        ("Clover Status Check", "clover-status-check.html"),
        ("Clover Error 500", "clover-error-500.html"),
        ("Clover Connection Error", "clover-cloud-connection-error.html"),
    ],
    "problems": [
        ("Clover Billing Problems", "clover-billing-problems.html"),
        ("Clover Pricing Complaints", "clover-pricing-complaints.html"),
        ("Clover Error Codes", "clover-error-500.html"),
        ("Clover Alternatives", "clover-switching-providers.html"),
    ],
    "help": [
        ("Clover Support Number", "clover-support-contact-number.html"),
        ("Clover Merchant Support", "clover-merchant-support-direct-line.html"),
        ("Fix Clover Errors", "clover-error-500.html"),
        ("Clover Setup Help", "clover-cloud-connection-error.html"),
    ],
    "error": [
        ("Clover Error 400", "clover-error-400.html"),
        ("Clover Error 500", "clover-error-500.html"),
        ("Clover Error 502", "clover-error-502.html"),
        ("Clover Connection Issues", "clover-cloud-connection-error.html"),
    ],
    "fees": [
        ("Clover Pricing Complaints", "clover-pricing-complaints.html"),
        ("Clover Fee Negotiation", "clover-fee-negotiation.html"),
        ("Clover Billing Problems", "clover-billing-problems.html"),
        ("Clover Hidden Charges", "clover-charges-increased.html"),
    ],
    "outage": [
        ("Clover Server Outage", "clover-server-outage.html"),
        ("Clover Status Check", "clover-status-check.html"),
        ("Clover Down Today", "clover-down-today.html"),
        ("Clover Error 504 Timeout", "clover-error-504-timeout.html"),
    ],
    "issues": [
        ("Clover Troubleshooting", "clover-cloud-connection-error.html"),
        ("Clover Error Codes", "clover-error-500.html"),
        ("Clover Support Contact", "clover-support-contact-number.html"),
        ("Clover Alternatives", "clover-switching-providers.html"),
    ],
}

# Disclaimer text
DISCLAIMER = """CapClover is an independent business funding company and is not affiliated with, endorsed by, or sponsored by Clover Network, Inc. or Fiserv, Inc. The Clover name, logo, and related trademarks are the property of Clover Network, Inc. This website provides general troubleshooting information and offers alternative business solutions. We do not provide official Clover technical support. For official Clover support, visit clover.com. Business funding subject to approval. Terms and conditions apply."""


def generate_fix_steps_html(steps, state, phone):
    """Generate HTML for troubleshooting steps"""
    html = ""
    for i, (title, desc) in enumerate(steps, 1):
        formatted_desc = desc.format(state=state, phone=phone)
        html += f"""
            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{formatted_desc}</p>
                </div>
            </div>"""
    return html


def generate_faq_html(faqs, state, phone):
    """Generate HTML for FAQ section"""
    html = ""
    for question, answer in faqs:
        formatted_q = question.format(state=state, phone=phone)
        formatted_a = answer.format(state=state, phone=phone)
        html += f"""
            <div class="faq-item">
                <div class="faq-question">{formatted_q}</div>
                <div class="faq-answer">{formatted_a}</div>
            </div>"""
    return html


def generate_faq_schema(faqs, state, phone):
    """Generate JSON-LD schema for FAQs"""
    items = []
    for question, answer in faqs:
        formatted_q = question.format(state=state, phone=phone).replace('"', '\\"')
        formatted_a = answer.format(state=state, phone=phone).replace('"', '\\"')
        items.append(f'''{{
                "@type": "Question",
                "name": "{formatted_q}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{formatted_a}"
                }}
            }}''')
    return ",\n            ".join(items)


def generate_related_links_html(keyword_type):
    """Generate HTML for related links"""
    links = RELATED_LINKS.get(keyword_type, RELATED_LINKS["support"])
    html = ""
    for title, href in links:
        html += f"""
                <a href="{href}" class="related-link">{title}</a>"""
    return html


def generate_page(filename, keyword_type, state_name, template):
    """Generate a single SEO page"""
    content = CONTENT_BY_TYPE[keyword_type]
    state_lower = state_name.lower().replace(" ", "-")
    slug = filename.replace(".html", "")
    year = datetime.now().year

    # Format all content
    h1 = content["h1"].format(state=state_name)
    meta_desc = content["meta_desc"].format(state=state_name, phone=PHONE_NUMBER)
    keywords = content["keywords"].format(state=state_name, state_lower=state_lower)
    empathy = content["empathy"].format(state=state_name, phone=PHONE_NUMBER)

    # Generate components
    fix_steps_html = generate_fix_steps_html(content["steps"], state_name, PHONE_NUMBER)
    faq_html = generate_faq_html(content["faqs"], state_name, PHONE_NUMBER)
    faq_schema = generate_faq_schema(content["faqs"], state_name, PHONE_NUMBER)
    related_links = generate_related_links_html(keyword_type)

    # Replace all placeholders
    page = template.replace("{{page_title}}", h1)
    page = page.replace("{{meta_description}}", meta_desc)
    page = page.replace("{{keywords}}", keywords)
    page = page.replace("{{slug}}", slug)
    page = page.replace("{{h1_title}}", h1)
    page = page.replace("{{empathy_text}}", empathy)
    page = page.replace("{{fix_steps}}", fix_steps_html)
    page = page.replace("{{faq_html}}", faq_html)
    page = page.replace("{{faq_schema}}", faq_schema)
    page = page.replace("{{related_links}}", related_links)
    page = page.replace("{{phone_number}}", PHONE_NUMBER)
    page = page.replace("{{disclaimer}}", DISCLAIMER)
    page = page.replace("{{year}}", str(year))

    return page


def main():
    """Generate all SEO pages"""
    # Read template
    with open(TEMPLATE_PATH, "r") as f:
        template = f.read()

    # Generate each page
    for filename, keyword_type, state_name in PAGES:
        page_content = generate_page(filename, keyword_type, state_name, template)
        output_path = os.path.join(OUTPUT_DIR, filename)

        with open(output_path, "w") as f:
            f.write(page_content)

        print(f"Generated: {filename}")

    print(f"\n Successfully generated {len(PAGES)} state-targeted SEO pages!")


if __name__ == "__main__":
    main()
