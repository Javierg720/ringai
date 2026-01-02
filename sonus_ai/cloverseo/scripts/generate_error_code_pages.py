#!/usr/bin/env python3
"""
Generate SEO landing pages for Clover error codes targeting CapClover.
"""

import os
from datetime import datetime

# Configuration
PHONE_NUMBER = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"
TEMPLATE_PATH = (
    "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/templates/page_template.html"
)
YEAR = datetime.now().year

# Error code definitions with meanings and fixes
ERROR_CODES = {
    "0": {
        "title": "Clover Error Code 0",
        "meaning": "Approved - Transaction Successful",
        "description": "Error code 0 typically indicates a successful transaction, but you may see it displayed unexpectedly due to system glitches or display errors on your Clover terminal.",
        "empathy": "Seeing error messages when transactions should be going through smoothly is incredibly frustrating. You're trying to run your business, not troubleshoot payment terminals. We understand this confusion can slow down your checkout process and frustrate your customers.",
        "fixes": [
            (
                "Check Transaction History",
                "Verify in your Clover dashboard if the transaction actually went through successfully. Error 0 usually means approval.",
            ),
            (
                "Restart Your Terminal",
                "Power cycle your Clover device by holding the power button for 10 seconds, then turn it back on.",
            ),
            (
                "Clear Terminal Cache",
                "Go to Settings > Apps > Payments > Clear Cache to refresh the payment app.",
            ),
            (
                "Check Receipt Printer",
                "Sometimes the error appears due to receipt printing issues. Verify printer connection and paper supply.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 0 mean?",
                "Error code 0 on Clover typically means the transaction was approved and successful. If you're seeing this as an error, it's usually a display glitch rather than an actual problem.",
            ),
            (
                "Why does my Clover show error 0 when transaction went through?",
                "This is usually a communication or display error. The transaction processed successfully, but the terminal displayed an error message. Check your transaction history to confirm.",
            ),
            (
                "How do I fix recurring error code 0 on Clover?",
                "If you're seeing this repeatedly, try restarting your terminal, updating firmware, or contacting support. Consider CapClover for dedicated support without call center wait times.",
            ),
        ],
    },
    "1": {
        "title": "Clover Error Code 1",
        "meaning": "Refer to Card Issuer",
        "description": "Error code 1 means the transaction requires the cardholder to contact their card issuing bank. This is typically due to unusual activity or security flags on the customer's account.",
        "empathy": "It's awkward explaining to a customer that their card was declined and they need to call their bank. This slows down your line and creates uncomfortable situations. You shouldn't have to play middleman between your customer and their bank.",
        "fixes": [
            (
                "Ask for Alternative Payment",
                "Politely request the customer use a different payment method while they sort out the issue with their bank.",
            ),
            (
                "Suggest Customer Call Bank",
                "Have the customer call the number on the back of their card to authorize the transaction.",
            ),
            (
                "Try the Transaction Again",
                "Sometimes after the customer authorizes with their bank, you can retry immediately.",
            ),
            (
                "Document the Incident",
                "Keep a record for your protection in case of disputes.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 1 mean?",
                "Error code 1 means 'Refer to Card Issuer.' The customer's bank needs to approve the transaction directly. This is often due to fraud prevention measures.",
            ),
            (
                "Why am I getting error code 1 on Clover?",
                "This error comes from the customer's bank, not your terminal. It could be due to unusual purchase patterns, travel, or high-value transactions.",
            ),
            (
                "Can I override Clover error code 1?",
                "No, this requires action from the cardholder and their bank. You cannot override bank-level security measures from your terminal.",
            ),
        ],
    },
    "2": {
        "title": "Clover Error Code 2",
        "meaning": "Refer to Card Issuer - Special Condition",
        "description": "Error code 2 indicates a special condition requiring the cardholder to contact their bank. This is similar to code 1 but may involve additional security verification.",
        "empathy": "Dealing with cryptic error codes while customers wait is stressful. You're left guessing what 'special condition' means and how to help your customer complete their purchase.",
        "fixes": [
            (
                "Request Different Card",
                "Ask if the customer has another payment method available.",
            ),
            (
                "Have Customer Contact Bank",
                "The cardholder needs to reach their bank to resolve the special condition flag.",
            ),
            (
                "Verify Card Details",
                "Ensure the card isn't expired and the chip/magnetic stripe is readable.",
            ),
            (
                "Try Manual Entry",
                "If the card reader fails, try manually entering the card number (if permitted by your merchant agreement).",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 2?",
                "Error code 2 means 'Refer to Card Issuer - Special Condition.' The bank has flagged the account and requires direct communication with the cardholder.",
            ),
            (
                "How do I resolve error code 2 on Clover?",
                "This cannot be resolved from your terminal. The customer must contact their bank directly to clear the special condition.",
            ),
            (
                "Is error code 2 on Clover a fraud indicator?",
                "It could be. Banks use this code when they need to verify the cardholder's identity or investigate unusual activity.",
            ),
        ],
    },
    "3": {
        "title": "Clover Error Code 3",
        "meaning": "Invalid Merchant",
        "description": "Error code 3 indicates your merchant account or terminal configuration is invalid. This is a serious issue that requires immediate attention to your merchant services.",
        "empathy": "Being told your merchant account is invalid is alarming. You might be losing sales while waiting on hold with Clover support for hours. This directly impacts your revenue and customer trust.",
        "fixes": [
            (
                "Verify Merchant ID",
                "Check that your Merchant ID (MID) is correctly configured in your Clover settings.",
            ),
            (
                "Contact Your Payment Processor",
                "Reach out to your acquiring bank or payment processor to verify your account status.",
            ),
            (
                "Check Terminal Registration",
                "Ensure your Clover device is properly registered and activated.",
            ),
            (
                "Review Recent Account Changes",
                "If you recently changed bank accounts or business information, this could cause the error.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 3 mean?",
                "Error code 3 means 'Invalid Merchant.' Your merchant account configuration may be incorrect, inactive, or not properly linked to your terminal.",
            ),
            (
                "Why is my Clover saying invalid merchant?",
                "This could be due to account suspension, incorrect setup, terminal not activated, or issues with your payment processor relationship.",
            ),
            (
                "How long does it take to fix Clover error 3?",
                "Resolution time varies. Simple configuration fixes may take minutes, but account issues could take days with traditional processors. CapClover offers same-day support.",
            ),
        ],
    },
    "05": {
        "title": "Clover Error Code 05",
        "meaning": "Do Not Honor",
        "description": "Error code 05 is one of the most common decline codes. The issuing bank has declined the transaction without providing a specific reason. This generic decline is frustrating for both merchants and customers.",
        "empathy": "The 'Do Not Honor' message gives you nothing to work with. Your customer is embarrassed, you can't explain why, and the sale might be lost. This vague error code creates awkward situations daily.",
        "fixes": [
            (
                "Try a Different Card",
                "The most reliable fix - ask the customer for an alternative payment method.",
            ),
            (
                "Retry the Transaction",
                "Sometimes a simple retry works, especially if it was a temporary communication issue.",
            ),
            (
                "Split the Transaction",
                "Try processing a smaller amount to see if there's a limit issue.",
            ),
            (
                "Customer Calls Bank",
                "Have the customer call their bank while in store to get real-time authorization.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 05 Do Not Honor?",
                "Error code 05 means the bank declined the transaction but won't specify why. It's a catch-all decline used for various reasons including fraud suspicion or account issues.",
            ),
            (
                "Why does my customer keep getting Do Not Honor?",
                "This usually indicates the bank has concerns about the transaction - it could be spending limits, unusual location, or fraud prevention. Only the cardholder can resolve this.",
            ),
            (
                "Can I force through a Do Not Honor decline?",
                "No. Attempting to force declined transactions can result in chargebacks and may violate your merchant agreement.",
            ),
        ],
    },
    "10": {
        "title": "Clover Error Code 10",
        "meaning": "Partial Approval",
        "description": "Error code 10 indicates a partial approval where only some of the transaction amount was approved. The customer needs to provide an additional payment method for the remaining balance.",
        "empathy": "Split payments create extra work at checkout. Explaining to customers that their card only covered part of the purchase can be awkward and time-consuming.",
        "fixes": [
            (
                "Accept Partial Payment",
                "Process the approved amount and collect the remaining balance with another payment method.",
            ),
            (
                "Void and Retry",
                "If the customer prefers, void the partial transaction and try a different card for the full amount.",
            ),
            ("Cash for Remainder", "Have the customer pay the difference in cash."),
            (
                "Check Gift Card Balance",
                "If it's a gift card, verify the remaining balance.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 10 mean?",
                "Error code 10 means 'Partial Approval.' The card was approved for less than the requested amount, usually due to insufficient funds or card limits.",
            ),
            (
                "How do I handle partial approvals on Clover?",
                "You can accept the partial amount and collect the rest via another method, or void the transaction and request full payment through an alternative.",
            ),
            (
                "Why did my customer get a partial approval?",
                "This typically happens with prepaid cards, debit cards near their limit, or cards with daily spending caps.",
            ),
        ],
    },
    "12": {
        "title": "Clover Error Code 12",
        "meaning": "Invalid Transaction",
        "description": "Error code 12 indicates the transaction type is invalid. This could mean the card doesn't support the transaction type you're attempting, or there's a configuration issue.",
        "empathy": "Invalid transaction errors stop your sales process cold. You're left wondering if it's your equipment, the card, or something else entirely. Meanwhile, customers are waiting.",
        "fixes": [
            (
                "Verify Transaction Type",
                "Ensure you're using the correct transaction type (sale, refund, void) for the situation.",
            ),
            (
                "Check Card Compatibility",
                "Confirm the card supports the transaction type - some cards have restrictions.",
            ),
            (
                "Restart the App",
                "Close and reopen the Clover Payments app to reset the transaction flow.",
            ),
            (
                "Try Different Entry Method",
                "Switch between chip, swipe, or manual entry.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 12?",
                "Error code 12 means 'Invalid Transaction.' The type of transaction attempted isn't supported by the card or your merchant account configuration.",
            ),
            (
                "Why am I getting invalid transaction on Clover?",
                "This can occur when attempting unsupported transaction types, using cards that don't work with certain operations, or terminal misconfiguration.",
            ),
            (
                "How do I fix error code 12 on Clover?",
                "Verify you're using the correct transaction type, ensure card compatibility, and if the problem persists, contact support.",
            ),
        ],
    },
    "14": {
        "title": "Clover Error Code 14",
        "meaning": "Invalid Card Number",
        "description": "Error code 14 means the card number entered or read is invalid. This could be a mistyped number, damaged card, or fraudulent card attempt.",
        "empathy": "Invalid card errors waste time and can embarrass customers. Whether it's a worn-out card or a keying error, you need to resolve it quickly to keep your line moving.",
        "fixes": [
            (
                "Re-swipe or Re-insert Card",
                "Try reading the card again, ensuring proper insertion or swipe technique.",
            ),
            (
                "Clean the Card",
                "Have the customer clean the chip or magnetic stripe with a cloth.",
            ),
            (
                "Manual Entry",
                "If the card reader can't read it, try entering the card number manually.",
            ),
            (
                "Request Different Card",
                "If the card is damaged, ask for an alternative payment method.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 14 mean?",
                "Error code 14 means 'Invalid Card Number.' The card number read or entered doesn't match valid card number formats.",
            ),
            (
                "Why is Clover saying invalid card number?",
                "This happens when the card is damaged, worn out, improperly entered, or potentially fraudulent.",
            ),
            (
                "Can a valid card show error 14?",
                "Yes, if the card is worn or damaged. The magnetic stripe or chip may be degraded even if the card is legitimate.",
            ),
        ],
    },
    "19": {
        "title": "Clover Error Code 19",
        "meaning": "Re-enter Transaction",
        "description": "Error code 19 is a communication error requesting you to re-enter the transaction. This usually indicates a temporary connection issue between your terminal and the payment processor.",
        "empathy": "Communication errors are maddening. Your internet seems fine, but the transaction won't go through. You're stuck retrying while customers grow impatient.",
        "fixes": [
            (
                "Retry the Transaction",
                "Simply re-enter the transaction - this usually works on the second attempt.",
            ),
            (
                "Check Internet Connection",
                "Verify your WiFi or ethernet connection is stable.",
            ),
            (
                "Restart Clover Terminal",
                "Power cycle the device to refresh network connections.",
            ),
            (
                "Check Clover System Status",
                "Verify there are no widespread Clover outages affecting processing.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 19?",
                "Error code 19 means 'Re-enter Transaction.' It's a request to try the transaction again due to a temporary communication issue.",
            ),
            (
                "Why does Clover keep asking me to re-enter transactions?",
                "Persistent error 19 indicates network instability. Check your internet connection, router, and consider contacting your ISP.",
            ),
            (
                "Is error code 19 on Clover a security issue?",
                "No, it's typically a communication problem. However, if it happens frequently, investigate your network setup.",
            ),
        ],
    },
    "41": {
        "title": "Clover Error Code 41",
        "meaning": "Lost Card - Pick Up",
        "description": "Error code 41 means the card has been reported lost. The bank is requesting you retain the card if possible. This is a fraud prevention measure.",
        "empathy": "Discovering a customer is using a lost card puts you in a difficult position. You want to protect your business from fraud while handling the situation professionally.",
        "fixes": [
            (
                "Do Not Accept the Card",
                "Politely decline the transaction and do not process the payment.",
            ),
            (
                "Retain Card If Safe",
                "If store policy allows and it's safe to do so, you may retain the card for the issuing bank.",
            ),
            (
                "Request Alternative Payment",
                "Ask for a different payment method without accusing the customer.",
            ),
            (
                "Document the Incident",
                "Note the time, attempted transaction, and any identifying information for your records.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 41 mean?",
                "Error code 41 means 'Lost Card - Pick Up.' The card has been reported lost to the issuing bank, and they're requesting the card be retained.",
            ),
            (
                "Should I take the card from the customer?",
                "Only if it's safe to do so and aligns with your store policy. Your safety comes first - never confront a potentially fraudulent customer aggressively.",
            ),
            (
                "Is error code 41 always fraud?",
                "Not necessarily. Sometimes cards are reported lost accidentally, or the cardholder forgot they found it. However, treat it as a potential fraud situation.",
            ),
        ],
    },
    "43": {
        "title": "Clover Error Code 43",
        "meaning": "Stolen Card - Pick Up",
        "description": "Error code 43 indicates the card has been reported stolen. The bank is flagging this as a potentially fraudulent transaction and requesting you retain the card.",
        "empathy": "Handling a potentially stolen card is stressful. You want to protect your business without creating a confrontation. This situation requires careful handling.",
        "fixes": [
            (
                "Decline the Transaction",
                "Do not process the payment under any circumstances.",
            ),
            (
                "Remain Calm",
                "Don't accuse the customer directly - the card could have been given to them by someone else.",
            ),
            (
                "Retain If Safe",
                "Only attempt to retain the card if it's safe to do so. Your safety is the priority.",
            ),
            (
                "Contact Authorities If Needed",
                "If the situation escalates, contact local authorities.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 43?",
                "Error code 43 means 'Stolen Card - Pick Up.' The card has been reported stolen and the bank flags all attempted transactions.",
            ),
            (
                "What should I do when I see error 43?",
                "Decline the transaction, don't confront the customer aggressively, and retain the card only if safe. Document everything for potential law enforcement.",
            ),
            (
                "Can I get in trouble for processing error 43?",
                "Yes. Processing a known stolen card can result in chargebacks, fines, and potential legal liability for your business.",
            ),
        ],
    },
    "51": {
        "title": "Clover Error Code 51",
        "meaning": "Insufficient Funds",
        "description": "Error code 51 is the classic 'Insufficient Funds' decline. The customer's account doesn't have enough money to cover the transaction amount.",
        "empathy": "Telling a customer they don't have enough money is one of the most awkward parts of retail. You want to help them while maintaining their dignity and completing the sale if possible.",
        "fixes": [
            (
                "Offer Split Payment",
                "Suggest splitting the purchase between two cards or methods.",
            ),
            (
                "Reduce Purchase Amount",
                "Help the customer remove items to bring the total within their available balance.",
            ),
            (
                "Try Debit vs Credit",
                "Sometimes running as credit vs debit (or vice versa) accesses different accounts.",
            ),
            (
                "Suggest Mobile Payment",
                "Apple Pay, Google Pay, or other digital wallets might have different funding sources.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 51?",
                "Error code 51 means 'Insufficient Funds.' The customer's account balance is lower than the transaction amount.",
            ),
            (
                "Is error 51 always about money?",
                "Usually, but sometimes it indicates daily limits reached rather than zero balance. The customer may have funds but hit their daily spending cap.",
            ),
            (
                "Can I retry error 51 for a lower amount?",
                "Yes, you can try processing a smaller amount if the customer agrees to reduce their purchase.",
            ),
        ],
    },
    "54": {
        "title": "Clover Error Code 54",
        "meaning": "Expired Card",
        "description": "Error code 54 indicates the card's expiration date has passed. The customer needs to use a valid, non-expired card for the transaction.",
        "empathy": "Expired cards happen to everyone - it's easy to forget when a card expires. Handling this tactfully helps your customer without embarrassment.",
        "fixes": [
            (
                "Request Current Card",
                "Politely ask if the customer has a newer card or replacement.",
            ),
            (
                "Verify Expiration Date",
                "Double-check the expiration date on the card - sometimes it's misread.",
            ),
            (
                "Try Alternative Payment",
                "Suggest another payment method like cash, debit, or digital wallet.",
            ),
            (
                "Check for Updated Card",
                "Sometimes customers have both old and new cards - they may have the updated version.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 54 mean?",
                "Error code 54 means 'Expired Card.' The card's expiration date has passed and it can no longer be used for transactions.",
            ),
            (
                "Can I override an expired card error?",
                "No. Expired cards cannot be processed regardless of whether the account is still active.",
            ),
            (
                "Why didn't my customer get a replacement card?",
                "Cards are typically mailed 30-60 days before expiration. The customer may need to contact their bank if they didn't receive one.",
            ),
        ],
    },
    "55": {
        "title": "Clover Error Code 55",
        "meaning": "Incorrect PIN",
        "description": "Error code 55 means the PIN entered for a debit transaction was incorrect. The customer needs to enter the correct PIN or use a different payment method.",
        "empathy": "PIN errors happen - customers forget, mistype, or confuse PINs between cards. Give them the chance to try again without making them feel rushed.",
        "fixes": [
            ("Allow PIN Retry", "Most systems allow 2-3 PIN attempts before locking."),
            (
                "Run as Credit",
                "If the debit card has a Visa/Mastercard logo, try running it as credit (no PIN required).",
            ),
            ("Try Different Card", "Suggest using a different card or payment method."),
            (
                "Customer Resets PIN",
                "If they truly forgot, they'll need to contact their bank to reset.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 55?",
                "Error code 55 means 'Incorrect PIN.' The Personal Identification Number entered doesn't match the one on file for the debit card.",
            ),
            (
                "How many PIN attempts before card locks?",
                "Typically 3 incorrect attempts will lock the card, requiring the customer to contact their bank.",
            ),
            (
                "Can I bypass PIN on debit cards?",
                "If the card has a credit network logo (Visa, Mastercard), you can often run it as credit, which doesn't require a PIN but may have different fees.",
            ),
        ],
    },
    "57": {
        "title": "Clover Error Code 57",
        "meaning": "Transaction Not Permitted - Card",
        "description": "Error code 57 indicates the card is not permitted to perform this type of transaction. This could be due to card restrictions or merchant category limitations.",
        "empathy": "It's confusing when a valid card is declined for 'not permitted' reasons. Your customer has money, wants to spend it, but something in the system says no.",
        "fixes": [
            (
                "Try Different Transaction Type",
                "If possible, try running as credit instead of debit or vice versa.",
            ),
            ("Use Alternative Payment", "Request a different card or payment method."),
            (
                "Check Card Restrictions",
                "Some cards have international restrictions, online-only settings, or category blocks.",
            ),
            (
                "Contact Card Issuer",
                "The customer may need to authorize this transaction type with their bank.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 57?",
                "Error code 57 means 'Transaction Not Permitted - Card.' The specific card has restrictions preventing this type of purchase.",
            ),
            (
                "Why would a card not permit a transaction?",
                "Reasons include: prepaid card limitations, restricted merchant categories, international transaction blocks, or cardholder-set spending controls.",
            ),
            (
                "Can the customer fix error 57 immediately?",
                "Sometimes. If they have mobile banking, they may be able to adjust card settings or authorize the merchant category.",
            ),
        ],
    },
    "61": {
        "title": "Clover Error Code 61",
        "meaning": "Exceeds Withdrawal Limit",
        "description": "Error code 61 means the transaction amount exceeds the cardholder's withdrawal or transaction limit. This is common with debit cards and daily spending limits.",
        "empathy": "Hitting spending limits frustrates customers who have the money but can't access it all at once. Help them find a workaround to complete their purchase.",
        "fixes": [
            (
                "Split the Transaction",
                "Break the purchase into smaller amounts across multiple transactions.",
            ),
            (
                "Try Running as Credit",
                "Credit transactions sometimes have different limits than debit.",
            ),
            (
                "Partial Payment Methods",
                "Combine card payment with cash or another card.",
            ),
            (
                "Customer Increases Limit",
                "They may be able to temporarily raise their limit via mobile banking.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 61?",
                "Error code 61 means 'Exceeds Withdrawal Limit.' The transaction amount is higher than the daily or per-transaction limit on the card.",
            ),
            (
                "What are typical daily limits?",
                "Limits vary by bank and account type. Common limits range from $500 to $5,000 per day for debit cards.",
            ),
            (
                "Can limits be raised immediately?",
                "Many banks allow temporary limit increases through mobile banking or a quick phone call.",
            ),
        ],
    },
    "62": {
        "title": "Clover Error Code 62",
        "meaning": "Restricted Card",
        "description": "Error code 62 indicates the card has restrictions that prevent the transaction. This could be geographic restrictions, merchant category restrictions, or account-level blocks.",
        "empathy": "Restricted card errors are vague and unhelpful. Neither you nor your customer knows exactly what restriction is causing the problem.",
        "fixes": [
            (
                "Request Different Card",
                "Ask the customer to try a different payment method.",
            ),
            (
                "Check for Travel Restrictions",
                "If the customer is traveling, their bank may be blocking out-of-area transactions.",
            ),
            (
                "Customer Contacts Bank",
                "They may need to authorize your merchant type or location with their bank.",
            ),
            (
                "Try Alternative Transaction Type",
                "Switching from debit to credit (or vice versa) may work.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 62 mean?",
                "Error code 62 means 'Restricted Card.' The card has limitations that prevent this specific transaction from processing.",
            ),
            (
                "What restrictions cause error 62?",
                "Common restrictions include geographic blocks, merchant category exclusions, international transaction blocks, or temporary holds.",
            ),
            (
                "How can my customer remove restrictions?",
                "They need to contact their card issuer to modify account restrictions or authorize the transaction.",
            ),
        ],
    },
    "63": {
        "title": "Clover Error Code 63",
        "meaning": "Security Violation",
        "description": "Error code 63 indicates a security violation was detected. This is a serious flag that could indicate attempted fraud or security concerns with the transaction.",
        "empathy": "Security violations sound scary and put you on high alert. You need to protect your business while handling the situation professionally.",
        "fixes": [
            (
                "Do Not Force Transaction",
                "Never try to force through a security violation decline.",
            ),
            (
                "Request Alternative Payment",
                "Ask for a different card or payment method.",
            ),
            (
                "Document Everything",
                "Note the transaction details, time, and any identifying information.",
            ),
            (
                "Contact Support If Needed",
                "If you see repeated security violations, contact your processor.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 63?",
                "Error code 63 means 'Security Violation.' The payment processor or bank detected something suspicious about the transaction.",
            ),
            (
                "Is error 63 always fraud?",
                "Not always, but it should be treated seriously. It could be triggered by unusual purchasing patterns, velocity limits, or CVV mismatches.",
            ),
            (
                "What should I do about security violations?",
                "Do not process the transaction. If you see patterns, report to your processor and consider additional fraud prevention measures.",
            ),
        ],
    },
    "65": {
        "title": "Clover Error Code 65",
        "meaning": "Activity Limit Exceeded",
        "description": "Error code 65 means the cardholder has exceeded their activity limit - either transaction count or total spending within a time period.",
        "empathy": "Activity limits catch customers off guard, especially during busy shopping days. They have the money but have hit an invisible wall.",
        "fixes": [
            ("Try Alternative Payment", "Use a different card or payment method."),
            (
                "Split Across Cards",
                "If the customer has multiple cards, split the purchase.",
            ),
            ("Wait and Retry", "Some limits reset at midnight or after 24 hours."),
            (
                "Customer Contacts Bank",
                "They may be able to get a temporary limit increase.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 65?",
                "Error code 65 means 'Activity Limit Exceeded.' The cardholder has hit their maximum number of transactions or total spending limit for the period.",
            ),
            (
                "When do activity limits reset?",
                "Most reset at midnight local time or after a rolling 24-hour period. Contact the bank for specific timing.",
            ),
            (
                "Why do banks have activity limits?",
                "Activity limits help prevent fraud by limiting exposure if a card is stolen or compromised.",
            ),
        ],
    },
    "75": {
        "title": "Clover Error Code 75",
        "meaning": "PIN Tries Exceeded",
        "description": "Error code 75 indicates too many incorrect PIN attempts have been made and the card is now locked. The cardholder must contact their bank to unlock.",
        "empathy": "Locked cards mean lost sales. Your customer is stuck, embarrassed, and can't complete their purchase until they call their bank.",
        "fixes": [
            (
                "Cannot Retry PIN",
                "The card is locked - no more PIN attempts will work.",
            ),
            (
                "Run as Credit",
                "If the card has a credit network logo, try running as credit (no PIN).",
            ),
            ("Use Different Card", "Request an alternative payment method."),
            (
                "Customer Calls Bank",
                "They need to contact their bank to unlock the card.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 75?",
                "Error code 75 means 'PIN Tries Exceeded.' Too many incorrect PIN entries have locked the card's PIN functionality.",
            ),
            (
                "How long is a card locked after error 75?",
                "The lock persists until the cardholder contacts their bank to reset. It doesn't automatically unlock.",
            ),
            (
                "Can I process the card as credit after error 75?",
                "Yes, if the card has a Visa/Mastercard/Discover logo, you can often run it as credit without a PIN.",
            ),
        ],
    },
    "76": {
        "title": "Clover Error Code 76",
        "meaning": "Unable to Locate Record",
        "description": "Error code 76 means the system cannot find the original transaction record. This typically occurs when trying to void or refund a transaction that doesn't exist in the system.",
        "empathy": "Missing transaction records make refunds and voids frustrating. Your customer wants their money back, but the system can't find the original charge.",
        "fixes": [
            (
                "Verify Transaction Details",
                "Double-check the transaction date, amount, and last 4 digits of the card.",
            ),
            (
                "Check Batched Transactions",
                "If the batch was closed, the void may not be possible - process as a refund instead.",
            ),
            (
                "Search Transaction History",
                "Look through your Clover dashboard for the original transaction.",
            ),
            (
                "Contact Support",
                "If the transaction is missing from all records, contact your processor.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 76 mean?",
                "Error code 76 means 'Unable to Locate Record.' The system can't find the transaction you're trying to reference for a void or refund.",
            ),
            (
                "Why can't Clover find my transaction?",
                "Common reasons: wrong transaction ID, batch already closed, transaction was already voided/refunded, or it was processed on a different terminal.",
            ),
            (
                "How do I refund if I get error 76?",
                "You may need to process as a new refund transaction rather than referencing the original. Check with your processor for proper procedure.",
            ),
        ],
    },
    "77": {
        "title": "Clover Error Code 77",
        "meaning": "No Action Taken / Inconsistent Data",
        "description": "Error code 77 indicates inconsistent data or that no action was taken on the transaction. This is often a data mismatch between the transaction request and stored records.",
        "empathy": "Inconsistent data errors are confusing and vague. You don't know what's wrong or how to fix it, and your sale is stuck in limbo.",
        "fixes": [
            (
                "Verify All Details",
                "Check that amount, card number, and transaction type are correct.",
            ),
            (
                "Start Fresh Transaction",
                "Cancel the current attempt and start a completely new transaction.",
            ),
            (
                "Restart Terminal",
                "Power cycle your Clover device to clear any cached data.",
            ),
            (
                "Contact Support",
                "If the error persists, there may be a system issue requiring investigation.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 77?",
                "Error code 77 means 'No Action Taken' or 'Inconsistent Data.' There's a mismatch in the transaction information that prevented processing.",
            ),
            (
                "What causes inconsistent data errors?",
                "This can happen from connection interruptions, data corruption during transmission, or attempting to modify transactions with incorrect reference data.",
            ),
            (
                "How do I prevent error 77?",
                "Ensure stable internet connection, don't interrupt transactions mid-process, and always verify transaction details before processing.",
            ),
        ],
    },
    "78": {
        "title": "Clover Error Code 78",
        "meaning": "No Account",
        "description": "Error code 78 indicates no account exists for the card number provided. This could mean the account was closed, the number was entered incorrectly, or the card is invalid.",
        "empathy": "When a card has 'no account,' customers are often as confused as you are. The card looks valid but the account behind it doesn't exist.",
        "fixes": [
            (
                "Verify Card Number",
                "Re-enter or re-swipe the card to ensure correct number capture.",
            ),
            (
                "Check Card Validity",
                "Look for obvious signs of counterfeit or invalid cards.",
            ),
            ("Request Different Card", "Ask for an alternative payment method."),
            (
                "Customer Contacts Issuer",
                "They may need to verify their account status with the bank.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 78?",
                "Error code 78 means 'No Account.' There is no valid account associated with the card number provided.",
            ),
            (
                "Why would a card have no account?",
                "The account may be closed, the card could be counterfeit, the number was mistyped, or it's a new card not yet activated.",
            ),
            (
                "Should I be concerned about error 78?",
                "It could indicate an attempted fraudulent transaction, especially if the physical card looks suspicious. Trust your instincts.",
            ),
        ],
    },
    "85": {
        "title": "Clover Error Code 85",
        "meaning": "Card OK - No Reason to Decline",
        "description": "Error code 85 typically appears during authorization checks where the card is validated but no transaction is processed. This is often seen with $0 authorizations.",
        "empathy": "Seeing an error when everything should be 'OK' is confusing. If the card is fine, why are you seeing an error code?",
        "fixes": [
            (
                "Proceed with Transaction",
                "Error 85 often means the card is valid - try processing the actual sale amount.",
            ),
            (
                "Verify Authorization Type",
                "Check if you accidentally ran an auth-only or zero-dollar check.",
            ),
            (
                "Process Full Transaction",
                "Enter the actual sale amount and complete the transaction.",
            ),
            (
                "Check Terminal Settings",
                "Ensure your terminal is set up for normal sales, not just authorizations.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 85?",
                "Error code 85 means 'Card OK - No Reason to Decline.' The card validated successfully but no transaction was processed because it was an auth check only.",
            ),
            (
                "Why did my Clover return error 85?",
                "This typically happens with $0 authorization checks or pre-auth validations. The card is valid - proceed with your actual transaction.",
            ),
            (
                "Is error 85 a problem?",
                "No, it's usually informational. It confirms the card is valid and can be used for transactions.",
            ),
        ],
    },
    "91": {
        "title": "Clover Error Code 91",
        "meaning": "Issuer or Switch Unavailable",
        "description": "Error code 91 means the card issuer's system or payment network switch is temporarily unavailable. This is a connectivity issue on the banking side, not your terminal.",
        "empathy": "Network outages are beyond your control but still impact your sales. You're stuck waiting for banks to get their systems back online.",
        "fixes": [
            (
                "Wait and Retry",
                "Network issues are often resolved within minutes - try again shortly.",
            ),
            (
                "Try Different Card",
                "A card from a different issuer may route through working networks.",
            ),
            ("Accept Cash", "Keep the sale by offering cash or alternative payment."),
            (
                "Check Clover Status",
                "Verify if there's a widespread outage affecting multiple merchants.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 91?",
                "Error code 91 means 'Issuer or Switch Unavailable.' The bank's system or payment network is temporarily down or unreachable.",
            ),
            (
                "How long do network outages last?",
                "Most are resolved within 5-30 minutes, though major outages can last longer. Check @AskClover on Twitter for updates.",
            ),
            (
                "Is error 91 my fault?",
                "No, this is an issue with the banking network or card issuer's systems. Your terminal and setup are fine.",
            ),
        ],
    },
    "96": {
        "title": "Clover Error Code 96",
        "meaning": "System Malfunction",
        "description": "Error code 96 indicates a system malfunction in the payment processing infrastructure. This is a technical issue that usually resolves itself but may require support intervention.",
        "empathy": "System malfunctions are frustrating because they're vague and unpredictable. Your business depends on these systems working reliably.",
        "fixes": [
            (
                "Retry the Transaction",
                "Often a simple retry works after a brief pause.",
            ),
            (
                "Restart Clover Terminal",
                "Power cycle your device to refresh all connections.",
            ),
            ("Check Internet Connection", "Verify your network is stable and working."),
            (
                "Contact Support",
                "If the issue persists, there may be a larger system problem.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 96?",
                "Error code 96 means 'System Malfunction.' There's a technical issue in the payment processing infrastructure preventing transactions.",
            ),
            (
                "Is error 96 a hardware problem?",
                "Usually not. It typically indicates software or network issues in the payment processing chain rather than your physical terminal.",
            ),
            (
                "How do I fix system malfunction errors?",
                "Retry the transaction, restart your terminal, and verify your internet connection. If it persists, contact support for system-level investigation.",
            ),
        ],
    },
    "do-not-honor": {
        "title": "Clover Decline Code: Do Not Honor",
        "meaning": "Do Not Honor",
        "description": "The 'Do Not Honor' decline is the most common and frustrating decline code. The bank refuses the transaction without explaining why, leaving merchants and customers in the dark.",
        "empathy": "Nothing is more frustrating than a 'Do Not Honor' decline. You can't explain it to your customer, they can't fix it on the spot, and you might lose the sale entirely. This catch-all decline creates awkward situations every day.",
        "fixes": [
            (
                "Try a Different Card",
                "The quickest solution - ask for an alternative payment method.",
            ),
            (
                "Retry the Transaction",
                "Sometimes simply trying again works, especially if it was a timeout or communication issue.",
            ),
            (
                "Split the Transaction",
                "Try a smaller amount to rule out spending limit issues.",
            ),
            (
                "Customer Calls Bank",
                "While in store, have them call the number on their card for real-time authorization.",
            ),
        ],
        "faqs": [
            (
                "What does 'Do Not Honor' mean on Clover?",
                "'Do Not Honor' is a generic decline where the bank refuses the transaction without specifying a reason. It's a catch-all code used for various issues.",
            ),
            (
                "Why do banks use 'Do Not Honor'?",
                "Banks use this generic code to protect cardholders' privacy. The specific reason could be fraud suspicion, spending patterns, or account issues they don't want to reveal.",
            ),
            (
                "Can I ever get a 'Do Not Honor' approved?",
                "The customer must contact their bank. You cannot override this decline from your terminal. Sometimes retrying after the customer authorizes with their bank works.",
            ),
        ],
    },
    "insufficient-funds": {
        "title": "Clover Decline Code: Insufficient Funds",
        "meaning": "Insufficient Funds",
        "description": "The Insufficient Funds decline means the customer's account doesn't have enough money to cover the transaction. While straightforward, it requires tactful handling.",
        "empathy": "Telling someone they don't have enough money is never comfortable. You want to help your customer complete their purchase while preserving their dignity. It's a delicate balance.",
        "fixes": [
            (
                "Offer Split Payment",
                "Suggest dividing the purchase between two payment methods.",
            ),
            ("Reduce the Order", "Help the customer remove items to lower the total."),
            (
                "Try Debit as Credit",
                "Sometimes running as credit accesses a different account or line of credit.",
            ),
            (
                "Mobile Payment Options",
                "Apple Pay or Google Pay might be linked to accounts with funds.",
            ),
        ],
        "faqs": [
            (
                "What does Insufficient Funds mean on Clover?",
                "Insufficient Funds means the customer's account balance is lower than the transaction amount. They don't have enough money for the purchase.",
            ),
            (
                "Is it always a zero balance?",
                "No. Sometimes the customer has money but has hit their daily spending limit. The available balance for transactions may be less than the actual account balance.",
            ),
            (
                "How should I handle insufficient funds?",
                "Be discreet and respectful. Offer alternatives like split payment, reduced purchase, or suggest they check their banking app for their actual available balance.",
            ),
        ],
    },
    "card-expired": {
        "title": "Clover Decline Code: Card Expired",
        "meaning": "Card Expired",
        "description": "The Card Expired decline indicates the card's expiration date has passed. The customer needs to use a current, valid card to complete the transaction.",
        "empathy": "Card expiration catches everyone off guard sometimes. It's easy to forget when your card expires, especially when you have multiple cards. Help your customer without making them feel embarrassed.",
        "fixes": [
            (
                "Check for Updated Card",
                "Ask if the customer has received their replacement card.",
            ),
            (
                "Verify Expiration Date",
                "Double-check the date - sometimes it's misread or the card reader is dirty.",
            ),
            ("Try Another Card", "Request a different payment method."),
            (
                "Digital Wallets",
                "Apple Pay and Google Pay may have updated card information even if the physical card is expired.",
            ),
        ],
        "faqs": [
            (
                "What does Card Expired mean on Clover?",
                "Card Expired means the card's expiration date has passed. The card is no longer valid for transactions until a replacement is activated.",
            ),
            (
                "Why didn't my customer get a new card?",
                "Banks typically mail replacement cards 30-60 days before expiration. If they didn't receive one, they should contact their bank immediately.",
            ),
            (
                "Can I process an expired card?",
                "No. Expired cards cannot be processed regardless of whether the account is still active. The customer needs their current card.",
            ),
        ],
    },
    "invalid-cvv": {
        "title": "Clover Decline Code: Invalid CVV",
        "meaning": "Invalid CVV / Security Code",
        "description": "The Invalid CVV decline means the Card Verification Value (the 3 or 4 digit security code) entered doesn't match the bank's records. This is a security measure for card-not-present transactions.",
        "empathy": "CVV errors are common with manual entry transactions. Small numbers are easy to mistype, and customers may not know where to find the CVV on their card. A little patience goes a long way.",
        "fixes": [
            (
                "Verify CVV Location",
                "Help the customer locate the CVV - it's on the back for most cards, front for Amex.",
            ),
            (
                "Re-enter Carefully",
                "Have the customer read the numbers aloud while you type them.",
            ),
            (
                "Use Chip or Swipe",
                "If the physical card is present, use chip or swipe to avoid CVV issues.",
            ),
            (
                "Try Alternative Card",
                "If problems persist, request a different payment method.",
            ),
        ],
        "faqs": [
            (
                "What does Invalid CVV mean on Clover?",
                "Invalid CVV means the 3-digit (or 4-digit for Amex) security code entered doesn't match what the bank has on file for that card.",
            ),
            (
                "Where is the CVV located?",
                "For Visa, Mastercard, and Discover, it's the 3 digits on the back. For American Express, it's the 4 digits on the front.",
            ),
            (
                "Why does CVV matter?",
                "CVV proves the customer has the physical card in hand. It helps prevent fraud in card-not-present transactions like phone orders or manual entry.",
            ),
        ],
    },
}

# Related pages for internal linking
RELATED_PAGES = [
    ("Clover Error Code 51 - Insufficient Funds", "clover-error-code-51.html"),
    ("Clover Error Code 05 - Do Not Honor", "clover-error-code-05.html"),
    ("Clover Decline Code: Card Expired", "clover-decline-code-card-expired.html"),
    ("Clover Error Code 91 - Network Issues", "clover-error-code-91.html"),
    ("Compare: Clover vs CapClover Support", "clover-alternatives-better-support.html"),
    ("Clover Hidden Fees Explained", "clover-hidden-fee-explained.html"),
]


def generate_faq_schema(faqs):
    """Generate JSON-LD FAQ schema markup."""
    items = []
    for q, a in faqs:
        items.append(f'''{{
            "@type": "Question",
            "name": "{q}",
            "acceptedAnswer": {{
                "@type": "Answer",
                "text": "{a}"
            }}
        }}''')
    return ",\n            ".join(items)


def generate_faq_html(faqs):
    """Generate HTML for FAQ section."""
    html = ""
    for q, a in faqs:
        html += f"""            <div class="faq-item">
                <div class="faq-question">{q}</div>
                <div class="faq-answer">{a}</div>
            </div>
"""
    return html


def generate_fix_steps(fixes):
    """Generate HTML for fix steps."""
    html = ""
    for i, (title, description) in enumerate(fixes, 1):
        html += f"""            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
            </div>
"""
    return html


def generate_related_links(current_slug):
    """Generate related links HTML."""
    html = ""
    count = 0
    for title, slug in RELATED_PAGES:
        if slug != current_slug and count < 4:
            html += f'''                <a href="{slug}" class="related-link">{title}</a>
'''
            count += 1
    return html


def generate_page(code, data, template):
    """Generate a single landing page."""

    # Determine the slug
    if (
        code.startswith("do-not-honor")
        or code.startswith("insufficient-funds")
        or code.startswith("card-expired")
        or code.startswith("invalid-cvv")
    ):
        slug = f"clover-decline-code-{code}.html"
    else:
        slug = f"clover-error-code-{code}.html"

    # Generate keywords
    keywords = f"Clover error {code}, Clover error code {code}, {data['meaning']}, Clover decline, Clover terminal error, Clover POS error, fix Clover error, CapClover"

    # Meta description
    meta_description = f"Getting Clover error code {code} ({data['meaning']})? Quick fixes, what it means, and how CapClover offers better support with dedicated reps. Call (971) 408-0163."

    # H1 title
    h1_title = f"{data['title']}: {data['meaning']} - Quick Fixes & Solutions"

    # Disclaimer
    disclaimer = "CapClover is an independent business funding provider and is not affiliated with, endorsed by, or sponsored by Clover Network, Inc. or Fiserv, Inc. Clover is a registered trademark of Clover Network, Inc. This page provides general troubleshooting information. For official Clover support, contact Clover directly. Business funding subject to approval. Terms and conditions apply."

    # Fill in template
    page = template
    page = page.replace("{{meta_description}}", meta_description)
    page = page.replace("{{keywords}}", keywords)
    page = page.replace("{{page_title}}", data["title"])
    page = page.replace("{{slug}}", slug)
    page = page.replace("{{faq_schema}}", generate_faq_schema(data["faqs"]))
    page = page.replace("{{phone_number}}", PHONE_NUMBER)
    page = page.replace("{{h1_title}}", h1_title)
    page = page.replace("{{empathy_text}}", data["empathy"])
    page = page.replace("{{fix_steps}}", generate_fix_steps(data["fixes"]))
    page = page.replace("{{faq_html}}", generate_faq_html(data["faqs"]))
    page = page.replace("{{related_links}}", generate_related_links(slug))
    page = page.replace("{{disclaimer}}", disclaimer)
    page = page.replace("{{year}}", str(YEAR))

    return slug, page


def main():
    # Read template
    with open(TEMPLATE_PATH, "r") as f:
        template = f.read()

    # Create output directory if needed
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Generate pages
    generated = []
    for code, data in ERROR_CODES.items():
        slug, page = generate_page(code, data, template)
        output_path = os.path.join(OUTPUT_DIR, slug)

        with open(output_path, "w") as f:
            f.write(page)

        generated.append(slug)
        print(f"Generated: {slug}")

    print(f"\nSuccessfully generated {len(generated)} pages in {OUTPUT_DIR}")
    return generated


if __name__ == "__main__":
    main()
