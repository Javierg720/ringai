#!/usr/bin/env python3
"""Generate SEO landing pages for CapClover targeting frustrated Clover POS users in specific cities."""

import os
import json
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)

# Page definitions: (filename, issue_type, city)
PAGES = [
    ("clover-customer-service-new-york.html", "customer-service", "New York"),
    ("clover-support-los-angeles.html", "support", "Los Angeles"),
    ("clover-down-chicago.html", "down", "Chicago"),
    ("clover-error-500-houston.html", "error-500", "Houston"),
    ("clover-hidden-fees-phoenix.html", "hidden-fees", "Phoenix"),
    ("clover-mini-frozen-philadelphia.html", "mini-frozen", "Philadelphia"),
    ("clover-flex-not-working-san-antonio.html", "flex-not-working", "San Antonio"),
    ("clover-station-error-san-diego.html", "station-error", "San Diego"),
    ("clover-support-complaints-dallas.html", "support-complaints", "Dallas"),
    ("clover-pos-problems-san-jose.html", "pos-problems", "San Jose"),
    ("clover-customer-service-austin.html", "customer-service", "Austin"),
    ("clover-down-today-jacksonville.html", "down-today", "Jacksonville"),
    ("clover-billing-issues-fort-worth.html", "billing-issues", "Fort Worth"),
    ("clover-terminal-frozen-columbus.html", "terminal-frozen", "Columbus"),
    ("clover-payment-failed-charlotte.html", "payment-failed", "Charlotte"),
    ("clover-support-san-francisco.html", "support", "San Francisco"),
    ("clover-outage-indianapolis.html", "outage", "Indianapolis"),
    ("clover-fees-seattle.html", "fees", "Seattle"),
    ("clover-not-working-denver.html", "not-working", "Denver"),
    ("clover-help-boston.html", "help", "Boston"),
    ("clover-error-el-paso.html", "error", "El Paso"),
    ("clover-support-nashville.html", "support", "Nashville"),
    ("clover-down-detroit.html", "down", "Detroit"),
    ("clover-problems-oklahoma-city.html", "problems", "Oklahoma City"),
    ("clover-customer-service-portland.html", "customer-service", "Portland"),
    ("clover-issues-las-vegas.html", "issues", "Las Vegas"),
    ("clover-support-memphis.html", "support", "Memphis"),
    ("clover-help-louisville.html", "help", "Louisville"),
    ("clover-error-baltimore.html", "error", "Baltimore"),
    ("clover-support-milwaukee.html", "support", "Milwaukee"),
]

# Issue-specific content
ISSUE_CONTENT = {
    "support": {
        "h1": "Clover Support Not Responding in {city}? Get Real Help Now",
        "meta_description": "Frustrated with Clover support in {city}? Skip the call center and reach a dedicated rep directly. Get the help your business needs today.",
        "keywords": "clover support {city}, clover customer service {city}, clover help {city}, clover phone number {city}, clover not responding {city}",
        "empathy": "We understand how frustrating it is when you can't reach Clover support. {city} business owners like you deserve better than endless hold times and unhelpful agents. Your business can't wait—and neither should you.",
        "steps": [
            (
                "Check Clover Status Page",
                "Before spending hours on hold, check status.clover.com to see if there's a known outage affecting {city} merchants.",
            ),
            (
                "Try the Clover App Chat",
                "Open the Clover Dashboard app and tap the chat icon. Sometimes this gets faster responses than phone support.",
            ),
            (
                "Document Everything",
                "Take screenshots of errors, note the time, and record any case numbers. This helps if you need to escalate.",
            ),
            (
                "Contact Your Payment Processor",
                "If you got Clover through a reseller or bank, contact them directly—they often have dedicated support lines.",
            ),
            (
                "Consider Alternatives",
                "If support issues are recurring, it may be time to explore options with better customer service and business funding.",
            ),
        ],
        "faqs": [
            (
                "Why is Clover support so hard to reach in {city}?",
                "Clover uses centralized call centers that serve all locations nationwide. {city} doesn't have dedicated local support, which means long hold times during peak hours. Many business owners report wait times of 30+ minutes.",
            ),
            (
                "What's the best time to call Clover support?",
                "Early morning (before 9 AM EST) or late evening typically have shorter wait times. Avoid calling on Mondays or the first week of the month when call volumes are highest.",
            ),
            (
                "Can I get a dedicated support rep for my {city} business?",
                "Clover doesn't offer dedicated reps for most merchants. However, CapClover provides every client with their own dedicated representative's direct line—no call centers.",
            ),
            (
                "What should I do if Clover never calls back?",
                "Document your attempts to contact them, escalate through your payment processor, and consider filing a complaint with the BBB. Many {city} business owners have switched providers after persistent support issues.",
            ),
        ],
    },
    "down": {
        "h1": "Clover Down in {city}? Here's What to Do Right Now",
        "meta_description": "Is Clover down in {city}? Get immediate troubleshooting steps and backup solutions to keep your business running. Don't lose sales!",
        "keywords": "clover down {city}, clover outage {city}, clover not working {city}, clover system down {city}, is clover down today {city}",
        "empathy": "When your Clover system goes down in {city}, every minute costs you money. We know the panic of watching customers walk out because you can't process payments. Let's get you back up and running—or set up with a backup.",
        "steps": [
            (
                "Check Your Internet Connection",
                "Clover requires a stable internet connection. Restart your router and modem. Try connecting your phone to the same WiFi to verify it's working.",
            ),
            (
                "Restart Your Clover Device",
                "Hold the power button for 10 seconds to force restart. For Clover Station, unplug for 30 seconds, then reconnect.",
            ),
            (
                "Enable Offline Mode",
                "Go to Settings > Offline Mode to accept payments without internet. Transactions will process when you reconnect.",
            ),
            (
                "Check Clover Status",
                "Visit status.clover.com or downdetector.com/status/clover to see if {city} is experiencing a regional outage.",
            ),
            (
                "Have a Backup Ready",
                "Consider a secondary payment solution. Many {city} merchants use Square or a mobile card reader as backup during Clover outages.",
            ),
        ],
        "faqs": [
            (
                "Is Clover down right now in {city}?",
                "Clover outages can be localized or nationwide. Check status.clover.com for official updates, or downdetector.com for real-time reports from other {city} merchants experiencing issues.",
            ),
            (
                "How long do Clover outages typically last?",
                "Most outages resolve within 1-4 hours. Major outages have lasted 8+ hours in the past. Having a backup payment method is essential for {city} businesses that can't afford downtime.",
            ),
            (
                "Can I still take payments when Clover is down?",
                "If you've enabled Offline Mode before the outage, you can process cards offline. Without it, you'll need a backup solution or accept cash only.",
            ),
            (
                "Will I lose transactions if Clover goes down mid-sale?",
                "Transactions in progress may fail and won't be charged. You'll need to run them again once service restores. Check your batch reports carefully after any outage.",
            ),
        ],
    },
    "down-today": {
        "h1": "Is Clover Down Today in {city}? Check Status & Get Help",
        "meta_description": "Clover down today in {city}? Get real-time status updates, emergency workarounds, and backup solutions to keep your business running.",
        "keywords": "clover down today {city}, is clover down {city}, clover outage today {city}, clover status {city}, clover not working today {city}",
        "empathy": "{city} merchants are reporting Clover issues right now. Whether it's a local problem or a widespread outage, you need solutions to keep serving your customers. Every minute offline costs you money.",
        "steps": [
            (
                "Check Real-Time Status",
                "Visit status.clover.com for official updates and downdetector.com/status/clover for real-time reports from merchants in {city} and nationwide.",
            ),
            (
                "Verify Your Connection",
                "Before assuming it's Clover, test your internet connection. Restart your router and check if other devices can connect.",
            ),
            (
                "Enable Offline Mode Now",
                "If you haven't already, go to Settings > Offline Mode to enable offline payments. This is your lifeline during outages.",
            ),
            (
                "Prepare a Backup",
                "Have Square, PayPal Here, or another mobile reader ready. {city} businesses that survive outages always have a backup plan.",
            ),
            (
                "Document Everything",
                "Track your downtime and lost sales. This documentation is crucial if you need to request credits or file complaints.",
            ),
        ],
        "faqs": [
            (
                "Why is Clover down today in {city}?",
                "Clover outages can result from server issues, network problems, software updates, or regional internet disruptions. Check status.clover.com for official explanations.",
            ),
            (
                "How can I check if Clover is down in {city}?",
                "Visit status.clover.com for official status, downdetector.com for crowd-sourced reports, or check Twitter for #CloverDown to see if other {city} merchants are affected.",
            ),
            (
                "What should I do while Clover is down?",
                "Use offline mode if enabled, accept cash, use a backup payment processor, or note customer information to process later. Keep customers informed about the situation.",
            ),
            (
                "Will Clover compensate me for today's outage?",
                "Clover rarely compensates for outages, but documenting your losses gives you leverage to request credits. Persistent outages are grounds for contract termination discussions.",
            ),
        ],
    },
    "error-500": {
        "h1": "Clover Error 500 in {city}? Quick Fix Guide",
        "meta_description": "Getting Clover Error 500 in {city}? This server error isn't your fault. Learn what it means and how to get your system working again.",
        "keywords": "clover error 500 {city}, clover server error {city}, clover 500 error fix {city}, clover internal server error {city}",
        "empathy": "Error 500 is Clover's way of saying 'something broke on our end'—but you're the one dealing with the consequences in your {city} business. This server error can halt transactions and frustrate customers.",
        "steps": [
            (
                "Wait and Retry",
                "Error 500 is a server-side issue. Wait 2-5 minutes and try your transaction again. Often the problem resolves itself.",
            ),
            (
                "Check Clover Status",
                "Visit status.clover.com to see if there's a known server issue affecting {city} merchants.",
            ),
            (
                "Clear Cache and Restart",
                "Go to Settings > Apps > Clover and clear cache. Then restart your device. This can help re-establish server connections.",
            ),
            (
                "Try the Web Dashboard",
                "If your device gives error 500, try accessing your Clover Dashboard via web browser. If that works, the issue is device-specific.",
            ),
            (
                "Contact Support If Persistent",
                "If error 500 continues for more than 30 minutes with no status page acknowledgment, contact Clover support with the exact error details.",
            ),
        ],
        "faqs": [
            (
                "What does Clover Error 500 mean?",
                "Error 500 (Internal Server Error) means Clover's servers encountered an unexpected problem. It's not caused by anything you did wrong—it's on Clover's end.",
            ),
            (
                "How long does Error 500 usually last?",
                "Most Error 500 issues resolve within 5-30 minutes as Clover's systems recover. Extended issues may indicate a major outage affecting {city} and other regions.",
            ),
            (
                "Can I prevent Clover Error 500?",
                "No, Error 500 is a server-side issue you can't prevent. However, having offline mode enabled and a backup payment solution protects your {city} business when it occurs.",
            ),
            (
                "Should I call Clover support for Error 500?",
                "Check the status page first. If there's a known issue, support can't do much more than confirm it. Call if the error persists without acknowledgment on the status page.",
            ),
        ],
    },
    "hidden-fees": {
        "h1": "Clover Hidden Fees Hitting {city} Businesses Hard",
        "meta_description": "Surprised by Clover hidden fees in {city}? Uncover PCI compliance fees, statement fees, and unexpected charges eating into your profits.",
        "keywords": "clover hidden fees {city}, clover unexpected charges {city}, clover extra fees {city}, clover pci fee {city}, clover statement fee {city}",
        "empathy": "Nothing stings like unexpected fees eating into your hard-earned profits. {city} merchants are discovering charges they never agreed to—PCI fees, statement fees, and rate increases buried in the fine print.",
        "steps": [
            (
                "Audit Your Statements",
                "Review the last 3 months of statements line by line. Note any fees you don't recognize or didn't expect.",
            ),
            (
                "Compare to Your Contract",
                "Find your original agreement and compare quoted rates to actual charges. Note any terms about rate increases.",
            ),
            (
                "Request Fee Explanation",
                "Call Clover and ask for a detailed breakdown of every fee. Get it in writing. Some fees can be negotiated or removed.",
            ),
            (
                "Calculate True Cost",
                "Add up all fees (not just processing rate) and calculate your effective rate. Many {city} merchants find they're paying 4-5% when they were quoted 2.9%.",
            ),
            (
                "Compare Alternatives",
                "Get quotes from other processors. Transparent pricing exists—you don't have to accept hidden fees as normal.",
            ),
        ],
        "faqs": [
            (
                "What hidden fees does Clover charge?",
                "Common surprise fees include: PCI compliance ($99-149/year), statement fees ($10-15/month), batch fees ($0.10-0.25 per batch), regulatory fees, and annual membership fees. These add up significantly.",
            ),
            (
                "How can I avoid Clover hidden fees in {city}?",
                "Read your contract thoroughly before signing, ask for a complete fee schedule in writing, and review statements monthly. Unfortunately, many fees are buried in terms of service.",
            ),
            (
                "Can I negotiate Clover fees?",
                "Sometimes. If you have leverage (high volume, long tenure, credible switching threat), you may negotiate lower rates or fee waivers. Get any agreements in writing.",
            ),
            (
                "Are there alternatives without hidden fees?",
                "Yes. CapClover offers transparent pricing with no hidden fees. Every cost is explained upfront, plus you get access to business funding up to $500,000.",
            ),
        ],
    },
    "mini-frozen": {
        "h1": "Clover Mini Frozen in {city}? Unfreeze It Fast",
        "meta_description": "Clover Mini frozen in {city}? Get step-by-step instructions to unfreeze your device and get back to processing payments immediately.",
        "keywords": "clover mini frozen {city}, clover mini not responding {city}, clover mini stuck {city}, clover mini restart {city}, clover mini fix {city}",
        "empathy": "A frozen Clover Mini during the lunch rush? Every {city} restaurant owner's nightmare. When your device won't respond, customers get frustrated and sales walk out the door. Let's get you back up and running.",
        "steps": [
            (
                "Force Restart",
                "Press and hold the power button for 15-20 seconds until the screen goes black. Wait 10 seconds, then press power to restart.",
            ),
            (
                "Check for Overheating",
                "If the Mini is hot to the touch, let it cool down for 10 minutes before restarting. Overheating causes freezing.",
            ),
            (
                "Clear App Cache",
                "After restart, go to Settings > Apps > Clover and clear cache. Do the same for Register and any other frequently used apps.",
            ),
            (
                "Check for Updates",
                "Go to Settings > About > System Updates. Outdated software is a common cause of freezing issues.",
            ),
            (
                "Factory Reset if Needed",
                "If freezing persists, backup your data and perform a factory reset via Settings > Device > Factory Reset. This is a last resort.",
            ),
        ],
        "faqs": [
            (
                "Why does my Clover Mini keep freezing in {city}?",
                "Common causes include: memory overload from too many apps, overheating, software bugs, or aging hardware. {city}'s climate can contribute to overheating issues in summer months.",
            ),
            (
                "How do I hard reset a frozen Clover Mini?",
                "Press and hold the power button for 15-20 seconds. If that doesn't work, unplug the device, wait 30 seconds, and reconnect power.",
            ),
            (
                "Will I lose data if my Clover Mini freezes?",
                "Transactions that completed before the freeze are saved to Clover's cloud. Any transaction in progress may be lost. Check your batch report after recovery.",
            ),
            (
                "Should I replace my Clover Mini if it keeps freezing?",
                "If your Mini is older than 3 years and frequently freezes despite troubleshooting, replacement may be necessary. Consider this an opportunity to evaluate alternatives.",
            ),
        ],
    },
    "flex-not-working": {
        "h1": "Clover Flex Not Working in {city}? Troubleshoot Now",
        "meta_description": "Clover Flex not working in {city}? Get troubleshooting steps for connectivity issues, payment failures, and hardware problems.",
        "keywords": "clover flex not working {city}, clover flex problems {city}, clover flex troubleshooting {city}, clover flex issues {city}, clover flex fix {city}",
        "empathy": "Your Clover Flex should give you freedom to accept payments anywhere in {city}. When it stops working, that flexibility becomes a liability. Let's diagnose the problem and get you back in business.",
        "steps": [
            (
                "Check Battery Level",
                "Ensure your Flex has at least 20% battery. Low battery causes erratic behavior and failed connections.",
            ),
            (
                "Restart the Device",
                "Hold the power button for 10 seconds to force restart. Many issues resolve with a simple reboot.",
            ),
            (
                "Verify WiFi Connection",
                "Go to Settings > Network and ensure you're connected to a strong WiFi signal. Try moving closer to your router.",
            ),
            (
                "Test Cellular Connection",
                "If you have the LTE model, check cellular connectivity in Settings > Network. Toggle airplane mode on/off to reset.",
            ),
            (
                "Update Software",
                "Check Settings > About > System Updates. Running outdated software is a common cause of Flex issues.",
            ),
        ],
        "faqs": [
            (
                "Why isn't my Clover Flex working in {city}?",
                "Common causes include: low battery, weak WiFi signal, outdated software, hardware issues, or account problems. Start with basic troubleshooting to narrow down the cause.",
            ),
            (
                "How do I reset my Clover Flex?",
                "Soft reset: Hold power button for 10 seconds. Hard reset: Hold power + volume down for 20 seconds. Factory reset: Settings > Device > Factory Reset (last resort).",
            ),
            (
                "My Clover Flex won't connect to WiFi in {city}. What do I do?",
                "Forget the network and reconnect, restart your router, ensure you're within range, check if other devices connect. If issues persist, the Flex's WiFi chip may need service.",
            ),
            (
                "Should I switch from Clover Flex to another mobile reader?",
                "If your Flex has persistent issues and support can't help, Square Terminal and PayPal Zettle are reliable alternatives popular with {city} mobile merchants.",
            ),
        ],
    },
    "station-error": {
        "h1": "Clover Station Error in {city}? Solutions That Work",
        "meta_description": "Getting Clover Station errors in {city}? Troubleshoot error codes, connectivity issues, and hardware problems with our expert guide.",
        "keywords": "clover station error {city}, clover station problems {city}, clover station troubleshooting {city}, clover station fix {city}, clover station not working {city}",
        "empathy": "Your Clover Station is the hub of your {city} business operations. When errors disrupt it, everything grinds to a halt—printing, payments, inventory, all of it. Let's get your system stable again.",
        "steps": [
            (
                "Note the Error",
                "Write down or screenshot the exact error message and any codes. This information is crucial for troubleshooting.",
            ),
            (
                "Power Cycle Everything",
                "Unplug the Station for 30 seconds. Also restart your router. Reconnect in order: router first, then Station.",
            ),
            (
                "Disconnect Peripherals",
                "Unplug printer, cash drawer, and other accessories. Test the Station alone to isolate whether peripherals are causing the error.",
            ),
            (
                "Check Cables",
                "Inspect all cables for damage and ensure they're firmly connected. Loose connections cause intermittent errors.",
            ),
            (
                "Update System",
                "Go to Settings > About > System Updates. Many errors result from outdated software conflicting with Clover's servers.",
            ),
        ],
        "faqs": [
            (
                "What causes Clover Station errors in {city}?",
                "Common causes include: software bugs, network issues, peripheral conflicts, hardware failures, and server-side problems at Clover. Error codes help identify the specific cause.",
            ),
            (
                "How do I fix Clover Station error 400?",
                "Error 400 (Bad Request) often indicates data issues. Clear cache, restart the device, and retry. If persistent, there may be account or server issues requiring support.",
            ),
            (
                "My Clover Station keeps rebooting. What's wrong?",
                "Constant rebooting often indicates hardware failure or severe software corruption. Try factory reset as a last resort. If it continues, the hardware may need replacement.",
            ),
            (
                "Is it time to replace my Clover Station in {city}?",
                "If errors are frequent despite troubleshooting and your Station is over 3 years old, replacement is likely. Consider this an opportunity to evaluate whether Clover still meets your needs.",
            ),
        ],
    },
    "support-complaints": {
        "h1": "Fed Up With Clover Support in {city}? You're Not Alone",
        "meta_description": "Frustrated with Clover support complaints piling up in {city}? Learn how to escalate issues and discover alternatives with dedicated reps.",
        "keywords": "clover support complaints {city}, clover customer service complaints {city}, clover bad support {city}, clover support problems {city}, clover help complaints {city}",
        "empathy": "If you're fed up with Clover support, you're in good company. {city} business owners across the country report the same experience: long holds, scripted responses, and problems that never get resolved. You deserve better.",
        "steps": [
            (
                "Document Every Interaction",
                "Note the date, time, rep name, and case number for every call. This creates a paper trail for escalation.",
            ),
            (
                "Escalate Strategically",
                "Ask for a supervisor. If denied, request to escalate your case. Mention you're documenting for potential BBB complaints.",
            ),
            (
                "Try Alternative Channels",
                "Email, chat, and social media sometimes get faster responses than phone support. Tweet @Clover with your issue publicly.",
            ),
            (
                "Contact Your Processor",
                "If you have Clover through a bank or reseller, their support channel may be more responsive and have more authority to help.",
            ),
            (
                "Evaluate Your Options",
                "Chronic customer service issues indicate a systemic problem. Research alternatives that prioritize merchant support.",
            ),
        ],
        "faqs": [
            (
                "Why does Clover support have so many complaints in {city}?",
                "Clover uses outsourced call centers handling massive volumes nationwide. Representatives often lack the authority or technical knowledge to resolve complex issues. {city} doesn't have dedicated local support.",
            ),
            (
                "How do I file a formal complaint against Clover?",
                "File with the Better Business Bureau (BBB), leave reviews on Google and Trustpilot, and contact your state's Attorney General consumer protection office if you believe you've been wronged.",
            ),
            (
                "Can I get out of my Clover contract due to bad support?",
                "Possibly. If you can document that Clover failed to provide contracted services, you may have grounds to terminate. Consult the contract terms and consider legal advice.",
            ),
            (
                "What's a better alternative to Clover support?",
                "CapClover provides every client with their own dedicated representative's direct phone line. Skip the call center—reach your dedicated rep directly at {phone}.",
            ),
        ],
    },
    "pos-problems": {
        "h1": "Clover POS Problems Plaguing {city} Businesses? Solutions Here",
        "meta_description": "Having Clover POS problems in {city}? From payment failures to inventory glitches, get troubleshooting tips and alternative solutions.",
        "keywords": "clover pos problems {city}, clover point of sale issues {city}, clover register problems {city}, clover pos troubleshooting {city}, clover pos not working {city}",
        "empathy": "POS problems cost {city} businesses real money every day. Whether it's slow transactions, crashes, or inventory errors, you need a system that works—not one that creates more problems than it solves.",
        "steps": [
            (
                "Identify the Problem",
                "Is it payment processing, inventory, receipts, or reports? Different problems require different solutions. Be specific when seeking help.",
            ),
            (
                "Restart Everything",
                "Power off all Clover devices, restart your router, wait 2 minutes, then power everything back on. This clears many temporary issues.",
            ),
            (
                "Check App Updates",
                "Go to More > App Market > My Apps and update all installed apps. Outdated apps cause many POS problems.",
            ),
            (
                "Test Individual Functions",
                "Process a small test transaction, print a receipt, check inventory. This isolates which specific function is failing.",
            ),
            (
                "Review Recent Changes",
                "Did problems start after adding an app or changing settings? Rolling back recent changes often resolves new issues.",
            ),
        ],
        "faqs": [
            (
                "Why does my Clover POS have so many problems in {city}?",
                "Common causes include: network issues, outdated software, too many apps, insufficient memory, or hardware wear. {city}'s varying network quality can also affect cloud-dependent POS systems.",
            ),
            (
                "How do I speed up my slow Clover POS?",
                "Remove unused apps, clear cache regularly, ensure strong WiFi, and restart daily. If slowness persists, hardware may be aging and need replacement.",
            ),
            (
                "Are Clover POS problems normal?",
                "Some issues are common to all POS systems, but persistent problems indicate deeper issues. If you're constantly troubleshooting, the system isn't meeting your needs.",
            ),
            (
                "Should {city} businesses switch from Clover POS?",
                "If problems are frequent, support is unhelpful, and fees are high, switching makes business sense. CapClover offers business funding plus dedicated support.",
            ),
        ],
    },
    "billing-issues": {
        "h1": "Clover Billing Issues Affecting {city} Merchants",
        "meta_description": "Experiencing Clover billing issues in {city}? Learn how to dispute charges, understand your statement, and find transparent alternatives.",
        "keywords": "clover billing issues {city}, clover billing problems {city}, clover overcharge {city}, clover statement issues {city}, clover billing dispute {city}",
        "empathy": "Unexpected charges, rate increases, and mysterious fees frustrate {city} merchants daily. When your processor takes more than expected, it directly impacts your bottom line. You deserve transparent billing.",
        "steps": [
            (
                "Download All Statements",
                "Log into your Clover Dashboard and download the last 6 months of statements for thorough review.",
            ),
            (
                "Identify Discrepancies",
                "Compare each statement against your original contract. Highlight any charges that weren't disclosed or seem incorrect.",
            ),
            (
                "Calculate Effective Rate",
                "Divide total fees by total processed volume. This reveals your true processing cost, often higher than quoted rates.",
            ),
            (
                "Request Billing Review",
                "Contact Clover billing specifically (not general support) and request a formal review of disputed charges.",
            ),
            (
                "Consider Disputing",
                "For unauthorized charges, you may dispute through your bank. Document everything before initiating disputes.",
            ),
        ],
        "faqs": [
            (
                "Why is Clover billing me more than quoted in {city}?",
                "Quoted rates often exclude fees like PCI compliance, statements, batches, and regulatory charges. Your effective rate includes all fees, which is typically higher than advertised.",
            ),
            (
                "How do I dispute a Clover billing error?",
                "Document the error, call Clover billing at the number on your statement, request a formal investigation, and get a case number. Follow up in writing.",
            ),
            (
                "Can I get a refund for Clover overcharges?",
                "If you can prove unauthorized charges or billing errors, refunds are possible. Be persistent, escalate to supervisors, and threaten BBB complaints if necessary.",
            ),
            (
                "Are there processors with more transparent billing for {city} businesses?",
                "Yes. CapClover offers transparent pricing with all fees disclosed upfront. No hidden charges, plus access to business funding up to $500,000.",
            ),
        ],
    },
    "terminal-frozen": {
        "h1": "Clover Terminal Frozen in {city}? Fix It Fast",
        "meta_description": "Clover terminal frozen in {city}? Get immediate steps to unfreeze your device and prevent future freezing issues.",
        "keywords": "clover terminal frozen {city}, clover frozen screen {city}, clover unresponsive {city}, clover restart frozen {city}, clover terminal fix {city}",
        "empathy": "A frozen terminal during a busy period at your {city} business is more than an inconvenience—it's lost revenue and frustrated customers. Let's get your device responsive again quickly.",
        "steps": [
            (
                "Force Restart",
                "Press and hold the power button for 20+ seconds until the device shuts off completely. Wait 30 seconds before powering back on.",
            ),
            (
                "Unplug If Necessary",
                "If button restart doesn't work, physically unplug the power cable. Wait 30 seconds before reconnecting.",
            ),
            (
                "Check Temperature",
                "Feel the device. If it's hot, let it cool for 10 minutes before restarting. Overheating causes freezing.",
            ),
            (
                "Clear Memory",
                "After restart, close unused apps and clear cache via Settings > Apps. Low memory causes freezing.",
            ),
            (
                "Update Software",
                "Check for updates immediately after recovery. Outdated software is a leading cause of terminal freezing.",
            ),
        ],
        "faqs": [
            (
                "Why does my Clover terminal keep freezing in {city}?",
                "Common causes: memory overload, overheating, software bugs, failing hardware, or too many apps running. Regular maintenance prevents most freezing issues.",
            ),
            (
                "How do I prevent my Clover terminal from freezing?",
                "Restart daily, keep software updated, limit installed apps, ensure adequate ventilation, and clear cache weekly. These habits prevent most freezing issues.",
            ),
            (
                "Will freezing damage my transactions?",
                "Completed transactions are safe in Clover's cloud. Any transaction in progress during a freeze may be lost. Always check your batch report after recovery.",
            ),
            (
                "When should I replace a frequently freezing Clover terminal?",
                "If your terminal freezes more than once a week despite troubleshooting, it's likely failing. Terminals over 3 years old with persistent issues should be replaced.",
            ),
        ],
    },
    "payment-failed": {
        "h1": "Clover Payment Failed in {city}? Don't Lose That Sale",
        "meta_description": "Clover payment failed in {city}? Troubleshoot declined transactions, fix processing errors, and keep your sales flowing.",
        "keywords": "clover payment failed {city}, clover transaction failed {city}, clover card declined {city}, clover payment error {city}, clover processing failed {city}",
        "empathy": "Failed payments mean lost sales for your {city} business. Every declined transaction is awkward for you and frustrating for customers. Let's diagnose the problem and get your transactions processing again.",
        "steps": [
            (
                "Verify Card Details",
                "Double-check that the card number, expiration date, and CVV were entered correctly. Simple typos cause many failures.",
            ),
            (
                "Try Another Card",
                "If one card fails, try another. If multiple cards fail, the issue is with your terminal or connection, not the cards.",
            ),
            (
                "Check Connection",
                "Verify your internet connection is stable. Payment processing requires a reliable network connection.",
            ),
            (
                "Restart Terminal",
                "A quick restart often resolves payment processing issues. Hold power for 10 seconds, wait, then restart.",
            ),
            (
                "Check Account Status",
                "Log into your Clover Dashboard to ensure your account is active and in good standing. Holds or suspensions cause payment failures.",
            ),
        ],
        "faqs": [
            (
                "Why did a payment fail on my Clover in {city}?",
                "Common causes: declined card (insufficient funds, fraud block), network issues, terminal glitch, or account problems. The error message usually indicates the cause.",
            ),
            (
                "What does 'Card Declined' mean on Clover?",
                "The cardholder's bank rejected the transaction. Could be insufficient funds, fraud prevention, card restrictions, or expired card. Ask the customer to try another payment method.",
            ),
            (
                "Why do payments fail only sometimes on my Clover?",
                "Intermittent failures often indicate network instability or an overloaded terminal. Check your WiFi signal strength and consider restarting your router.",
            ),
            (
                "Is Clover blocking my payments?",
                "Clover may hold or delay payments for new merchants, large transactions, or flagged activity. Check your Dashboard for holds or contact support if you suspect account issues.",
            ),
        ],
    },
    "outage": {
        "h1": "Clover Outage Affecting {city}? Stay Operational",
        "meta_description": "Clover outage in {city}? Get emergency procedures, backup solutions, and real-time status updates to minimize business disruption.",
        "keywords": "clover outage {city}, clover system down {city}, clover service disruption {city}, clover server outage {city}, clover offline {city}",
        "empathy": "A Clover outage during business hours is every merchant's nightmare. {city} businesses can't afford to lose sales while waiting for systems to come back online. Here's how to survive an outage—and prevent future disasters.",
        "steps": [
            (
                "Confirm the Outage",
                "Check status.clover.com and downdetector.com. If confirmed, don't waste time troubleshooting—focus on backup solutions.",
            ),
            (
                "Activate Offline Mode",
                "If you enabled offline mode beforehand, you can still process cards. Transactions queue until service restores. Go to Settings > Offline Mode.",
            ),
            (
                "Use Backup Payment Methods",
                "Square, PayPal Here, or other mobile readers can process payments independently. Have a backup ready for emergencies.",
            ),
            (
                "Communicate with Customers",
                "Post a sign explaining the situation and payment options. Most customers are understanding during technical difficulties.",
            ),
            (
                "Document for Potential Credits",
                "Track lost sales during the outage. Major outages sometimes result in service credits—but you need documentation to request them.",
            ),
        ],
        "faqs": [
            (
                "How often does Clover have outages in {city}?",
                "Clover experiences periodic outages, with major ones occurring several times per year. {city} merchants report varying experiences depending on their internet provider and Clover server region.",
            ),
            (
                "Does Clover compensate for outage losses?",
                "Clover's terms typically limit their liability for outages. You can request service credits for extended outages, but compensation for lost sales is rarely provided.",
            ),
            (
                "How can I prepare for future Clover outages?",
                "Enable offline mode now (before an outage), maintain a backup payment solution, ensure your WiFi is reliable, and consider redundant internet (mobile hotspot backup).",
            ),
            (
                "Should I switch providers because of Clover outages?",
                "If outages are significantly impacting your {city} business revenue and Clover's reliability isn't meeting your needs, exploring alternatives makes business sense.",
            ),
        ],
    },
    "fees": {
        "h1": "Hidden Clover Fees Hitting {city} Businesses? Know Your Options",
        "meta_description": "Surprised by Clover fees in {city}? Understand PCI compliance fees, processing rates, and discover transparent alternatives for your business.",
        "keywords": "clover fees {city}, clover hidden fees {city}, clover charges {city}, clover processing fees {city}, clover monthly fees {city}",
        "empathy": "Nothing stings like unexpected fees eating into your hard-earned profits. {city} merchants are discovering charges they never agreed to—PCI fees, statement fees, and rate increases. You have options.",
        "steps": [
            (
                "Audit Your Statements",
                "Review the last 3 months of statements line by line. Note any fees you don't recognize or didn't expect.",
            ),
            (
                "Understand Your Contract",
                "Find your original agreement and compare quoted rates to actual charges. Note any terms about rate increases.",
            ),
            (
                "Request Fee Explanation",
                "Call and ask for a detailed breakdown of every fee. Get it in writing. Some fees can be negotiated or removed.",
            ),
            (
                "Calculate True Cost",
                "Add up all fees (not just processing rate) and calculate your effective rate. Many merchants find they're paying 4-5% when they were quoted 2.9%.",
            ),
            (
                "Compare Alternatives",
                "Get quotes from other processors. Transparent pricing exists—you don't have to accept hidden fees as normal.",
            ),
        ],
        "faqs": [
            (
                "What fees does Clover charge in {city}?",
                "Common fees include: monthly software fees ($0-90+), processing fees (2.3-3.5%+), PCI compliance ($99-149/year), statement fees, batch fees, and regulatory fees.",
            ),
            (
                "Can I negotiate Clover fees?",
                "Sometimes. If you have leverage (high volume, long tenure, credible switching threat), you may negotiate lower rates or fee waivers. Get any agreements in writing.",
            ),
            (
                "How do I cancel Clover without fees?",
                "Check your contract for early termination fees (ETF). Some contracts have $250-500 ETFs. If Clover breached terms, you may have grounds to dispute the ETF.",
            ),
            (
                "Are there Clover alternatives with transparent fees?",
                "Yes. CapClover offers transparent pricing with no hidden fees, plus business funding up to $500,000. Every cost is explained upfront.",
            ),
        ],
    },
    "not-working": {
        "h1": "Clover Not Working in {city}? Troubleshoot Fast",
        "meta_description": "Clover not working in {city}? Get immediate troubleshooting steps to restore your system and keep your business running.",
        "keywords": "clover not working {city}, clover down {city}, clover issues {city}, clover broken {city}, clover fix {city}",
        "empathy": "When your Clover stops working, your {city} business stops making money. Every minute without payment processing costs you sales and frustrates customers. Let's diagnose and fix the problem quickly.",
        "steps": [
            (
                "Check the Basics",
                "Verify power is connected, screen displays something, and internet is working. Test internet with another device.",
            ),
            (
                "Restart Everything",
                "Restart your Clover device and your router. Wait 2 minutes for full reboot before testing.",
            ),
            (
                "Check for Outages",
                "Visit status.clover.com. If there's a known outage, troubleshooting won't help—focus on backup solutions.",
            ),
            (
                "Test Specific Functions",
                "Is everything broken or just one feature? Isolating the problem helps identify the solution.",
            ),
            (
                "Clear Cache and Update",
                "Go to Settings > Apps and clear cache. Then check Settings > About > System Updates.",
            ),
        ],
        "faqs": [
            (
                "Why is my Clover not working in {city}?",
                "Common causes: network issues, power problems, software glitches, hardware failure, or Clover outages. Start with basic troubleshooting to identify the cause.",
            ),
            (
                "How do I fix a Clover that won't turn on?",
                "Check power connections, try a different outlet, inspect cable for damage. If still dead, the power supply or device may have failed—contact support for replacement.",
            ),
            (
                "My Clover has a black screen. What do I do?",
                "Black screen can mean power failure or frozen device. Hold power button for 20 seconds, unplug and replug power, and let any potential overheating subside.",
            ),
            (
                "Should I get a new Clover or switch providers?",
                "If your device has repeated failures and is out of warranty, consider this an opportunity to evaluate whether Clover still meets your {city} business needs.",
            ),
        ],
    },
    "help": {
        "h1": "Need Clover Help in {city}? Get Expert Assistance Now",
        "meta_description": "Looking for Clover help in {city}? Get step-by-step troubleshooting, expert tips, and discover better alternatives for your business.",
        "keywords": "clover help {city}, clover assistance {city}, clover troubleshooting {city}, clover guide {city}, clover tips {city}",
        "empathy": "When you need Clover help in {city}, you shouldn't have to navigate confusing menus and endless hold music. Your business deserves quick, competent assistance. Let's solve your problem together—or find you a better solution.",
        "steps": [
            (
                "Use Clover's Help Center",
                "Visit help.clover.com and search your specific issue. Many common problems have step-by-step solutions.",
            ),
            (
                "Check Video Tutorials",
                "Clover's YouTube channel has tutorials for setup, troubleshooting, and feature guides that can solve many issues faster than phone support.",
            ),
            (
                "Join Merchant Communities",
                "Facebook groups and Reddit have active Clover merchant communities where {city} business owners share solutions and workarounds.",
            ),
            (
                "Contact Your Reseller",
                "If you got Clover through a bank or reseller, their support is often more responsive than Clover directly.",
            ),
            (
                "Evaluate Your Needs",
                "If you're constantly seeking help, your POS system might not be the right fit. Consider solutions with better support and additional benefits like business funding.",
            ),
        ],
        "faqs": [
            (
                "Where can I get Clover help in {city}?",
                "Clover doesn't have local support centers in {city}. Your options are phone support (often long waits), online chat, the help center, or your payment processor/reseller if applicable.",
            ),
            (
                "Is there a Clover expert I can hire in {city}?",
                "Some IT consultants specialize in POS systems. However, this is an additional cost. Consider whether ongoing help needs indicate you'd be better served by a more user-friendly system.",
            ),
            (
                "What if Clover's help doesn't solve my problem?",
                "Escalate through your reseller, file a BBB complaint, or document everything for potential contract negotiation. Many merchants ultimately switch to providers with better support.",
            ),
            (
                "Is there a Clover alternative with better help in {city}?",
                "CapClover provides dedicated support—your own rep's direct line. Skip the call center and get real help when you need it, plus access to business funding.",
            ),
        ],
    },
    "error": {
        "h1": "Clover Error Codes in {city}? Troubleshooting Guide & Solutions",
        "meta_description": "Getting Clover errors in {city}? Decode error messages, find quick fixes, and learn when it's time to consider alternatives for your business.",
        "keywords": "clover error {city}, clover error code {city}, clover error message {city}, clover fix error {city}, clover troubleshooting {city}",
        "empathy": "Nothing stops business faster than a Clover error you don't understand. {city} merchants shouldn't need a computer science degree to run their POS. We'll help you decode these errors and get back to serving customers.",
        "steps": [
            (
                "Note the Exact Error",
                "Write down or screenshot the complete error message and any codes. Error 400, 401, 500, etc. each have different solutions.",
            ),
            (
                "Restart and Retry",
                "Many errors clear after a restart. Turn off your Clover, wait 30 seconds, and power back on. Try the action again.",
            ),
            (
                "Check Network Connection",
                "Errors 502, 503, and timeout errors often indicate network issues. Restart your router and ensure strong WiFi signal.",
            ),
            (
                "Update Your Device",
                "Outdated software causes many errors. Check Settings > About > System Updates for available updates.",
            ),
            (
                "Contact Support with Details",
                "When you call, provide the exact error code, when it started, and what you've tried. This speeds up resolution.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error 400 mean?",
                "Error 400 (Bad Request) usually means the system received invalid data. Try re-entering the transaction details, restart your device, or clear the app cache.",
            ),
            (
                "Why do I keep getting error 500 on Clover?",
                "Error 500 indicates a server problem on Clover's end, not yours. Check status.clover.com for outages. If persistent, contact support—this often requires them to fix something on the backend.",
            ),
            (
                "How do I fix Clover card declined errors?",
                "First, verify the card details are entered correctly. If the card should work, try a different card to rule out device issues. Persistent declines may indicate account holds or processing issues requiring support.",
            ),
            (
                "Are Clover errors common in {city}?",
                "Clover errors are reported nationwide, not just in {city}. Common triggers include peak transaction times, software updates, and network congestion. Frequency of errors is a key reason many merchants explore alternatives.",
            ),
        ],
    },
    "customer-service": {
        "h1": "Clover Customer Service Complaints in {city}? You're Not Alone",
        "meta_description": "Frustrated with Clover customer service in {city}? Join thousands of merchants seeking better support. Learn alternatives with dedicated reps.",
        "keywords": "clover customer service {city}, clover support complaints {city}, clover bad service {city}, clover help desk {city}, clover phone support {city}",
        "empathy": "If you're fed up with Clover customer service, you're in good company. {city} business owners across the country report the same experience: long holds, scripted responses, and problems that never get resolved. You deserve better.",
        "steps": [
            (
                "Document Every Interaction",
                "Note the date, time, rep name, and case number for every call. This creates a paper trail for escalation.",
            ),
            (
                "Escalate Strategically",
                "Ask for a supervisor. If denied, request to escalate your case. Mention you're documenting for potential BBB complaints.",
            ),
            (
                "Try Alternative Channels",
                "Email, chat, and social media sometimes get faster responses than phone support. Tweet @Clover with your issue publicly.",
            ),
            (
                "Contact Your Processor",
                "If you have Clover through a bank or reseller, their support channel may be more responsive and have more authority to help.",
            ),
            (
                "Evaluate Your Options",
                "Chronic customer service issues indicate a systemic problem. Research alternatives that prioritize merchant support.",
            ),
        ],
        "faqs": [
            (
                "Why is Clover customer service so bad?",
                "Clover uses outsourced call centers handling massive volumes nationwide. Representatives often lack the authority or technical knowledge to resolve complex issues. {city} doesn't have dedicated local support.",
            ),
            (
                "How do I file a complaint against Clover?",
                "File with the Better Business Bureau (BBB), leave reviews on Google and Trustpilot, and contact your state's Attorney General consumer protection office if you believe you've been wronged.",
            ),
            (
                "Can I get a dedicated rep at Clover?",
                "Standard Clover accounts don't include dedicated representatives. Only enterprise-level accounts may get dedicated support, and even then it varies.",
            ),
            (
                "What's the alternative to Clover's customer service?",
                "CapClover provides every client with their own dedicated representative's direct phone line. No call centers, no hold times—just real help when you need it.",
            ),
        ],
    },
    "problems": {
        "h1": "Clover Problems Affecting {city} Businesses? Solutions Inside",
        "meta_description": "Having Clover problems in {city}? From hardware issues to software glitches, find solutions and alternatives to keep your business running smoothly.",
        "keywords": "clover problems {city}, clover issues {city}, clover glitches {city}, clover troubleshooting {city}, clover not working {city}",
        "empathy": "Clover problems can bring your {city} business to a standstill. Whether it's a frozen screen, failed transactions, or mysterious errors, you need solutions—not excuses. We've helped thousands of frustrated merchants find relief.",
        "steps": [
            (
                "Identify the Problem Type",
                "Is it hardware (frozen screen, won't turn on), software (app crashes, errors), or connectivity (can't process cards)? Different problems need different solutions.",
            ),
            (
                "Clear Cache and Restart",
                "Go to Settings > Apps > Clover and clear cache. Then restart your device. This fixes many software glitches.",
            ),
            (
                "Check for Updates",
                "Outdated software causes many issues. Go to Settings > About > System Updates to ensure you're running the latest version.",
            ),
            (
                "Test With Another Device",
                "If possible, try processing on another Clover device or the web dashboard. This helps identify if it's device-specific.",
            ),
            (
                "Document and Report",
                "Take photos/screenshots of errors. Note when problems occur (time of day, after certain actions). This helps support diagnose faster—if you can reach them.",
            ),
        ],
        "faqs": [
            (
                "Why does my Clover keep having problems in {city}?",
                "Common causes include outdated software, poor WiFi signal, overloaded memory, or failing hardware. {city}'s network infrastructure can also affect connectivity-based issues.",
            ),
            (
                "Is it worth fixing my Clover or should I switch?",
                "If you're experiencing repeated problems and poor support, the cost of lost sales and frustration often exceeds switching costs. Many {city} merchants find better reliability with alternative solutions.",
            ),
            (
                "Can I get a replacement Clover device?",
                "If your device is under warranty and you can prove the defect, yes. However, many merchants report difficulty getting replacements approved. Document everything.",
            ),
            (
                "Are Clover problems common?",
                "Yes. Online forums and review sites show thousands of merchants reporting similar issues. {city} is not unique—these problems are widespread across the Clover network.",
            ),
        ],
    },
    "issues": {
        "h1": "Clover Issues Frustrating {city} Business Owners? We Can Help",
        "meta_description": "Experiencing Clover issues in {city}? From technical glitches to billing disputes, find solutions and discover alternatives with better support.",
        "keywords": "clover issues {city}, clover problems {city}, clover complaints {city}, clover frustrations {city}, clover troubles {city}",
        "empathy": "When Clover issues pile up, running your {city} business becomes harder than it should be. You shouldn't have to fight your point-of-sale system while trying to serve customers. Let's address your issues—or find you a better path forward.",
        "steps": [
            (
                "List Your Issues",
                "Write down every problem you're experiencing. Categorize them: hardware, software, billing, support. This helps prioritize solutions.",
            ),
            (
                "Tackle Quick Wins First",
                "Some issues (cache clearing, restarts, updates) take minutes to try. Knock these out first before spending hours on support calls.",
            ),
            (
                "Create a Support Log",
                "Track every support interaction: date, representative, case number, resolution status. Patterns reveal whether issues are actually being addressed.",
            ),
            (
                "Calculate the True Cost",
                "Add up time spent troubleshooting, lost sales, missed opportunities. What's the real price of these ongoing issues?",
            ),
            (
                "Research Alternatives",
                "If issues are chronic, explore other options. A fresh start might cost less than continuing to fight a broken system.",
            ),
        ],
        "faqs": [
            (
                "What are the most common Clover issues?",
                "Top complaints include: long support wait times, unexpected fee increases, hardware failures, software glitches, connectivity problems, and difficulty canceling service. {city} merchants report similar experiences.",
            ),
            (
                "Is it just me or does everyone have Clover issues?",
                "It's not just you. Online reviews, BBB complaints, and merchant forums show thousands of similar experiences. Clover's rapid expansion has outpaced their support infrastructure.",
            ),
            (
                "When should I give up on Clover?",
                "If you're spending more time troubleshooting than serving customers, if support can't resolve recurring issues, or if hidden fees are eating your profits—it's time to explore alternatives.",
            ),
            (
                "What's better than Clover for {city} businesses?",
                "It depends on your needs. CapClover offers business funding up to $500,000 with dedicated support—your own rep's direct line. For pure POS, Square, Toast, and others have stronger reliability reputations.",
            ),
        ],
    },
}

# Disclaimer text
DISCLAIMER = """CapClover is an independent business funding provider. We are not affiliated with, endorsed by, or connected to Clover Network, LLC, Fiserv, Inc., or any of their subsidiaries. Clover&reg; is a registered trademark of Clover Network, LLC. All trademarks, service marks, and company names are the property of their respective owners. The information provided on this page is for general informational purposes only and does not constitute professional advice. Results may vary based on individual circumstances."""


def generate_fix_steps_html(steps, city):
    """Generate HTML for fix steps."""
    html = ""
    for i, (title, description) in enumerate(steps, 1):
        desc = description.format(city=city)
        html += f"""            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{desc}</p>
                </div>
            </div>
"""
    return html.rstrip()


def generate_faq_html(faqs, city):
    """Generate HTML for FAQ section."""
    html = ""
    for question, answer in faqs:
        q = question.format(city=city)
        a = answer.format(city=city, phone=PHONE_NUMBER)
        html += f"""            <div class="faq-item">
                <div class="faq-question">{q}</div>
                <div class="faq-answer">{a}</div>
            </div>
"""
    return html.rstrip()


def generate_faq_schema(faqs, city):
    """Generate JSON-LD schema for FAQs."""
    schema_items = []
    for question, answer in faqs:
        q = question.format(city=city)
        a = answer.format(city=city, phone=PHONE_NUMBER)
        # Escape quotes for JSON
        q = q.replace('"', '\\"')
        a = a.replace('"', '\\"')
        schema_items.append(f'''{{
                "@type": "Question",
                "name": "{q}",
                "acceptedAnswer": {{
                    "@type": "Answer",
                    "text": "{a}"
                }}
            }}''')
    return ",\n            ".join(schema_items)


def generate_related_links(current_file, all_pages):
    """Generate related page links."""
    html = ""
    count = 0
    for filename, issue_type, city in all_pages:
        if filename != current_file and count < 6:
            title = f"Clover {issue_type.replace('-', ' ').title()} {city}"
            html += f'                <a href="{filename}" class="related-link">{title}</a>\n'
            count += 1
    return html.rstrip()


def generate_page(template, filename, issue_type, city, all_pages):
    """Generate a single page."""
    content = ISSUE_CONTENT[issue_type]
    slug = filename.replace(".html", "")

    # Format all content with city
    h1_title = content["h1"].format(city=city)
    meta_description = content["meta_description"].format(city=city)
    keywords = content["keywords"].format(city=city.lower().replace(" ", "-"))
    empathy_text = content["empathy"].format(city=city)

    # Generate components
    fix_steps_html = generate_fix_steps_html(content["steps"], city)
    faq_html = generate_faq_html(content["faqs"], city)
    faq_schema = generate_faq_schema(content["faqs"], city)
    related_links = generate_related_links(filename, all_pages)

    # Page title (different from H1)
    page_title = f"Clover {issue_type.replace('-', ' ').title()} in {city}"

    # Replace template variables
    page_content = template
    page_content = page_content.replace("{{page_title}}", page_title)
    page_content = page_content.replace("{{meta_description}}", meta_description)
    page_content = page_content.replace("{{keywords}}", keywords)
    page_content = page_content.replace("{{slug}}", slug)
    page_content = page_content.replace("{{h1_title}}", h1_title)
    page_content = page_content.replace("{{empathy_text}}", empathy_text)
    page_content = page_content.replace("{{fix_steps}}", fix_steps_html)
    page_content = page_content.replace("{{faq_html}}", faq_html)
    page_content = page_content.replace("{{faq_schema}}", faq_schema)
    page_content = page_content.replace("{{related_links}}", related_links)
    page_content = page_content.replace("{{phone_number}}", PHONE_NUMBER)
    page_content = page_content.replace("{{disclaimer}}", DISCLAIMER)
    page_content = page_content.replace("{{year}}", str(datetime.now().year))

    return page_content


def main():
    # Read template
    with open(TEMPLATE_PATH, "r") as f:
        template = f.read()

    # Generate each page
    for filename, issue_type, city in PAGES:
        print(f"Generating {filename}...")
        page_content = generate_page(template, filename, issue_type, city, PAGES)

        output_path = os.path.join(OUTPUT_DIR, filename)
        with open(output_path, "w") as f:
            f.write(page_content)

    print(f"\nGenerated {len(PAGES)} pages successfully!")


if __name__ == "__main__":
    main()
