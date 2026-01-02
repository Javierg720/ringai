#!/usr/bin/env python3
"""
Generate 50 Clover Error Code SEO pages for CapClover
"""

import os

PHONE = "(971) 408-0163"
OUTPUT_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages"

# Error code definitions with meanings, fixes, and FAQs
ERROR_CODES = {
    "00": {
        "title": "Approved (Transaction Successful)",
        "meaning": "The transaction was approved successfully. This is a confirmation code, not an error.",
        "empathy": "Seeing code 00 means everything worked! If you're troubleshooting because something seems off despite an approval, let's figure out what's happening.",
        "fixes": [
            (
                "Verify Receipt Printed",
                "Check that the receipt printed correctly for your records and the customer.",
            ),
            (
                "Confirm Amount",
                "Double-check the approved amount matches what you intended to charge.",
            ),
            (
                "Check Settlement",
                "Ensure the transaction appears in your batch for settlement.",
            ),
            (
                "Review Reports",
                "Check your Clover dashboard to confirm the transaction logged properly.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 00 mean?",
                "Code 00 is actually an approval code, not an error. It means the transaction was successfully processed.",
            ),
            (
                "Why did I get code 00 but no receipt?",
                "This could be a printer issue. Check your receipt paper and printer connections.",
            ),
            (
                "Can code 00 still have problems?",
                "Rarely. If approved but funds don't settle, contact your processor to investigate.",
            ),
        ],
    },
    "01": {
        "title": "Refer to Card Issuer",
        "meaning": "The card-issuing bank wants the merchant to call them before proceeding with the transaction.",
        "empathy": "Getting a 'refer to issuer' message can slow down your checkout line. Here's how to handle it efficiently while keeping customers comfortable.",
        "fixes": [
            (
                "Call Authorization Center",
                "Use the voice authorization number provided by your processor to speak with the issuer.",
            ),
            (
                "Request Different Payment",
                "Ask the customer if they have an alternative payment method while you investigate.",
            ),
            (
                "Verify Card Details",
                "Ensure the card number, expiration, and CVV were entered correctly.",
            ),
            (
                "Check for Card Restrictions",
                "The issuer may have placed a hold or restriction requiring verification.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 01?",
                "Error 01 means 'Refer to Card Issuer' - the bank wants you to call them for authorization before completing the transaction.",
            ),
            (
                "Why does the bank want me to call?",
                "Usually for fraud prevention, unusual spending patterns, or account verification purposes.",
            ),
            (
                "How long does voice authorization take?",
                "Typically 2-5 minutes depending on hold times with the issuing bank.",
            ),
        ],
    },
    "04": {
        "title": "Pick Up Card (Capture Card)",
        "meaning": "The card has been reported lost/stolen or flagged for fraud. The issuer requests the merchant retain the card.",
        "empathy": "This is a delicate situation. You need to protect your business while handling the customer professionally, even if the situation is uncomfortable.",
        "fixes": [
            (
                "Stay Calm and Professional",
                "Don't accuse the customer - there may be a legitimate explanation or bank error.",
            ),
            (
                "Politely Decline Transaction",
                "Inform the customer the card cannot be processed and suggest contacting their bank.",
            ),
            (
                "Follow Store Policy",
                "Only attempt to retain the card if your store policy and local laws support this.",
            ),
            (
                "Document the Incident",
                "Note the time, transaction details, and any relevant information for your records.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 04 mean?",
                "Error 04 means 'Pick Up Card' - the issuing bank has flagged this card and requests it be captured by the merchant.",
            ),
            (
                "Should I actually take the customer's card?",
                "Follow your company policy and local laws. Many merchants simply decline and let the customer handle it with their bank.",
            ),
            (
                "Could this be a mistake?",
                "Yes, sometimes cards are flagged in error. The customer should contact their issuing bank to resolve it.",
            ),
        ],
    },
    "06": {
        "title": "Error (General Processing Error)",
        "meaning": "A general processing error occurred. This is often a communication or system issue rather than a card problem.",
        "empathy": "Generic error codes are frustrating because they don't tell you exactly what went wrong. Let's narrow down the issue systematically.",
        "fixes": [
            (
                "Retry the Transaction",
                "Wait 30 seconds and try processing the card again - it may be a temporary glitch.",
            ),
            (
                "Restart the Terminal",
                "Power cycle your Clover device to clear any temporary errors.",
            ),
            (
                "Check Internet Connection",
                "Verify your network connection is stable and working properly.",
            ),
            (
                "Try Manual Entry",
                "If swiping/inserting failed, try manually entering the card number.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 06?",
                "Error 06 is a general processing error indicating something went wrong during the transaction, but not specifying the exact cause.",
            ),
            (
                "Is error 06 the customer's fault?",
                "Usually not - it's typically a communication or system issue on the processing side.",
            ),
            (
                "How do I prevent error 06?",
                "Maintain stable internet, keep your terminal updated, and ensure clean card reader contacts.",
            ),
        ],
    },
    "07": {
        "title": "Pick Up Card - Special Condition",
        "meaning": "Similar to code 04, but indicates a special fraud condition. The issuer wants the card captured.",
        "empathy": "This code signals a serious issue with the card. Handle the situation carefully and professionally to protect both your business and maintain composure.",
        "fixes": [
            (
                "Do Not Process",
                "Under no circumstances should you attempt to override or retry this transaction.",
            ),
            (
                "Follow Company Protocol",
                "Refer to your store's policy on handling flagged cards.",
            ),
            (
                "Suggest Bank Contact",
                "Politely advise the customer to contact their card issuer immediately.",
            ),
            (
                "Request Alternative Payment",
                "Ask if the customer has another form of payment available.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 07 mean?",
                "Error 07 is 'Pick Up Card - Special Condition' indicating the card has been flagged for fraud or serious account issues.",
            ),
            (
                "Is code 07 worse than code 04?",
                "Both indicate card capture requests, but 07 often involves more serious fraud flags.",
            ),
            (
                "What should I tell the customer?",
                "Simply state the card cannot be processed and suggest they contact their bank.",
            ),
        ],
    },
    "08": {
        "title": "Honor with Identification",
        "meaning": "The transaction can proceed, but the merchant should verify the cardholder's identity with a valid ID.",
        "empathy": "This code is actually positive - you can complete the sale! Just take a moment to verify ID, protecting both your business and the legitimate cardholder.",
        "fixes": [
            (
                "Request Valid ID",
                "Ask the customer for a government-issued photo ID (driver's license, passport, etc.).",
            ),
            (
                "Compare Information",
                "Verify the name on the ID matches the name on the card.",
            ),
            (
                "Check Photo",
                "Ensure the photo on the ID matches the person presenting the card.",
            ),
            ("Proceed with Sale", "Once verified, complete the transaction normally."),
        ],
        "faqs": [
            (
                "What is Clover error code 08?",
                "Error 08 means 'Honor with Identification' - you can process the transaction after verifying the customer's ID.",
            ),
            (
                "Why does the bank want ID verification?",
                "This adds a layer of fraud protection, especially for larger purchases or unusual spending patterns.",
            ),
            (
                "What if the customer has no ID?",
                "You may need to decline the transaction as the issuer specifically requested identity verification.",
            ),
        ],
    },
    "13": {
        "title": "Invalid Amount",
        "meaning": "The transaction amount is invalid - either too small, too large, or formatted incorrectly.",
        "empathy": "Amount errors are usually quick fixes. Let's make sure the number you're entering is within acceptable limits and properly formatted.",
        "fixes": [
            (
                "Check Amount Format",
                "Ensure no extra digits, decimal errors, or formatting issues in the amount.",
            ),
            (
                "Verify Minimum Amount",
                "Some cards have minimum transaction amounts - try processing at least $1.00.",
            ),
            (
                "Check Maximum Limits",
                "The amount may exceed daily or per-transaction limits set by the issuer.",
            ),
            (
                "Re-enter Transaction",
                "Clear the current transaction and start fresh with the correct amount.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 13 mean?",
                "Error 13 indicates 'Invalid Amount' - the transaction amount doesn't meet the requirements set by the processor or card issuer.",
            ),
            (
                "What's the minimum I can charge?",
                "Typically $0.50-$1.00 for credit cards, though this varies by processor.",
            ),
            (
                "Can I charge $0.00?",
                "No, zero-dollar transactions are not valid for processing.",
            ),
        ],
    },
    "15": {
        "title": "No Such Issuer",
        "meaning": "The card number entered doesn't match any known card issuer in the payment network database.",
        "empathy": "This usually means a typo in the card number. It's an easy fix once you identify where the error occurred.",
        "fixes": [
            (
                "Verify Card Number",
                "Check that the card number was entered correctly - look for transposed or missing digits.",
            ),
            (
                "Re-swipe or Insert",
                "If using chip/swipe, clean the card and try again to get a clean read.",
            ),
            (
                "Manual Entry",
                "If automatic reading fails, try manually keying in the card number.",
            ),
            (
                "Check Card Validity",
                "Ensure the card hasn't been cancelled or is from a recognized network.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 15 mean?",
                "Error 15 means 'No Such Issuer' - the payment network doesn't recognize the card number's bank identification number (BIN).",
            ),
            (
                "Is this a fake card?",
                "Not necessarily - it's often just a misread or miskeyed number. Verify and retry before suspecting fraud.",
            ),
            (
                "Can old cards cause error 15?",
                "Yes, very old cards from defunct banks or expired card programs may trigger this error.",
            ),
        ],
    },
    "21": {
        "title": "No Action Taken",
        "meaning": "The card issuer received the request but took no action - often due to incomplete or invalid request data.",
        "empathy": "This vague response can be puzzling. It usually means something in the transaction request wasn't formatted correctly or was incomplete.",
        "fixes": [
            (
                "Retry Transaction",
                "Cancel and start a new transaction - temporary communication issues often cause this.",
            ),
            (
                "Check Card Reader",
                "Ensure the chip reader or magnetic stripe reader is functioning properly.",
            ),
            (
                "Restart Terminal",
                "Power cycle your Clover device to reset communication protocols.",
            ),
            (
                "Contact Support",
                "If the issue persists, contact your payment processor for assistance.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 21?",
                "Error 21 means 'No Action Taken' - the issuer received the transaction request but didn't process it, usually due to a technical issue.",
            ),
            (
                "Is this the customer's fault?",
                "No, this is typically a communication or system issue between your terminal and the processor.",
            ),
            (
                "Should I keep trying?",
                "Try 2-3 times, then ask for an alternative payment method if it persists.",
            ),
        ],
    },
    "25": {
        "title": "Unable to Locate Record",
        "meaning": "The system cannot find the original transaction record - common when trying to void or refund a transaction.",
        "empathy": "Looking for a transaction that seems to have vanished is frustrating. Let's track it down or find an alternative solution.",
        "fixes": [
            (
                "Verify Transaction ID",
                "Double-check you're using the correct transaction reference number.",
            ),
            (
                "Check Batch Status",
                "If the batch has already settled, you may need to process a refund instead of a void.",
            ),
            (
                "Search by Card Number",
                "Try looking up the transaction using the last 4 digits of the card.",
            ),
            (
                "Review Transaction History",
                "Check your Clover dashboard for the complete transaction history.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 25 mean?",
                "Error 25 means 'Unable to Locate Record' - the system can't find the transaction you're trying to void or refund.",
            ),
            (
                "Why can't I void yesterday's transaction?",
                "Transactions in settled batches cannot be voided - you'll need to process a refund instead.",
            ),
            (
                "How long can I void a transaction?",
                "Typically until the batch settles, usually end of business day.",
            ),
        ],
    },
    "28": {
        "title": "File Temporarily Unavailable",
        "meaning": "The issuer's authorization system is temporarily down or overloaded, preventing transaction processing.",
        "empathy": "When the bank's system is down, there's not much you can do but wait. Here's how to handle the situation while keeping your customer happy.",
        "fixes": [
            ("Wait and Retry", "Give it 2-3 minutes and try the transaction again."),
            (
                "Request Alternative Payment",
                "Ask the customer if they have another card or payment method.",
            ),
            (
                "Try Different Card Brand",
                "If Visa is down, try Mastercard - different networks may be functioning.",
            ),
            (
                "Contact Processor",
                "If issues persist, call your payment processor for status updates.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 28?",
                "Error 28 means 'File Temporarily Unavailable' - the card issuer's system is temporarily down or experiencing issues.",
            ),
            (
                "Is this my fault?",
                "No, this is an issue on the card issuer's end - nothing you did caused it.",
            ),
            (
                "How long will this last?",
                "Usually minutes to a few hours. Major outages are rare but can take longer.",
            ),
        ],
    },
    "30": {
        "title": "Format Error",
        "meaning": "The transaction data format is incorrect - the message sent to the processor doesn't meet required specifications.",
        "empathy": "Format errors typically indicate a terminal or software issue. Let's get your system communicating properly with the payment network.",
        "fixes": [
            (
                "Restart Terminal",
                "Power cycle your Clover device to reset all communication parameters.",
            ),
            (
                "Check for Updates",
                "Ensure your Clover software is up to date with the latest version.",
            ),
            ("Clear Transaction", "Cancel and start a completely new transaction."),
            (
                "Contact Support",
                "If persistent, contact Clover support - this may require a configuration fix.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 30 mean?",
                "Error 30 indicates 'Format Error' - the transaction data sent to the processor wasn't in the expected format.",
            ),
            (
                "Is this a common error?",
                "It's relatively uncommon and usually indicates a terminal software issue.",
            ),
            (
                "Can I fix this myself?",
                "Sometimes a restart fixes it, but persistent issues may need technical support.",
            ),
        ],
    },
    "33": {
        "title": "Expired Card - Pick Up",
        "meaning": "The card being used has expired. The issuer requests the merchant not process and potentially capture the card.",
        "empathy": "Expired cards are common - people forget to update their wallets. This is an easy fix for the customer once they get their new card.",
        "fixes": [
            (
                "Check Expiration Date",
                "Verify the card's expiration date - it may be past due.",
            ),
            (
                "Ask for New Card",
                "The customer likely has a replacement card at home or in another wallet.",
            ),
            (
                "Request Alternative Payment",
                "Ask if they have another valid card or payment method.",
            ),
            (
                "Suggest Mobile Wallet",
                "Apple Pay or Google Pay may have an updated card on file.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 33?",
                "Error 33 means 'Expired Card - Pick Up' - the card has passed its expiration date and can't be used.",
            ),
            (
                "Why does it say pick up?",
                "The issuer is flagging that an expired card is being used, which could indicate fraud if someone is knowingly using an invalid card.",
            ),
            (
                "Can expired cards ever work?",
                "Some issuers allow a brief grace period, but generally no - the customer needs their new card.",
            ),
        ],
    },
    "34": {
        "title": "Suspected Fraud",
        "meaning": "The transaction triggered fraud detection algorithms at the card issuer. The transaction is declined for security.",
        "empathy": "Fraud alerts protect everyone but can be embarrassing for legitimate customers. Handle this delicately - it's often a false positive.",
        "fixes": [
            (
                "Don't Accuse Customer",
                "Fraud flags are often triggered by legitimate purchases in unusual locations or amounts.",
            ),
            (
                "Suggest Contacting Bank",
                "Advise the customer to call their card issuer to verify the transaction.",
            ),
            (
                "Request Alternative Payment",
                "Ask for another form of payment while they sort out the issue.",
            ),
            (
                "Document the Decline",
                "Keep a record of the declined transaction for your records.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 34 mean?",
                "Error 34 indicates 'Suspected Fraud' - the card issuer's fraud detection system flagged this transaction as potentially fraudulent.",
            ),
            (
                "Is my customer a fraudster?",
                "Usually not - fraud systems often flag legitimate purchases, especially unusual amounts or locations.",
            ),
            (
                "What should the customer do?",
                "They should call the number on the back of their card to verify and clear the transaction.",
            ),
        ],
    },
    "35": {
        "title": "Contact Acquirer",
        "meaning": "There's an issue with the merchant account that requires contacting the payment processor.",
        "empathy": "This error points to something on the merchant side rather than the customer's card. Let's get your account sorted out quickly.",
        "fixes": [
            (
                "Contact Payment Processor",
                "Call your merchant services provider immediately to identify the issue.",
            ),
            (
                "Verify Account Status",
                "Ensure your merchant account is active and in good standing.",
            ),
            (
                "Check for Holds",
                "There may be a hold or review on your account requiring action.",
            ),
            (
                "Accept Alternative Payments",
                "While resolving, try to accept cash or other payment methods.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 35?",
                "Error 35 means 'Contact Acquirer' - there's an issue with your merchant account that needs attention from your payment processor.",
            ),
            (
                "Is my merchant account closed?",
                "Not necessarily - it could be a temporary hold, update required, or account review.",
            ),
            (
                "How quickly can this be resolved?",
                "Often same-day once you speak with your processor, depending on the issue.",
            ),
        ],
    },
    "36": {
        "title": "Restricted Card",
        "meaning": "The card has restrictions that prevent this type of transaction - could be geographic, merchant type, or usage limits.",
        "empathy": "Restricted cards have specific rules set by the issuer or cardholder. The customer may not even know about these limitations.",
        "fixes": [
            (
                "Inform the Customer",
                "Let them know their card has restrictions that prevent this purchase.",
            ),
            (
                "Suggest Contacting Issuer",
                "The customer can call their bank to understand or modify restrictions.",
            ),
            (
                "Request Alternative Payment",
                "Ask for a different card or payment method.",
            ),
            (
                "Check Card Type",
                "Some corporate or gift cards have merchant category restrictions.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 36 mean?",
                "Error 36 indicates 'Restricted Card' - the card has limitations that prevent it from being used for this transaction.",
            ),
            (
                "What kinds of restrictions exist?",
                "Geographic limits, merchant category blocks, spending caps, or international transaction blocks.",
            ),
            (
                "Can the customer remove restrictions?",
                "Yes, usually by contacting their card issuer and requesting the restriction be lifted.",
            ),
        ],
    },
    "37": {
        "title": "Contact Acquirer Security",
        "meaning": "A security issue has been flagged that requires immediate contact with your payment processor's security department.",
        "empathy": "Security flags need immediate attention. While concerning, addressing this quickly protects both your business and your customers.",
        "fixes": [
            (
                "Stop Processing",
                "Do not attempt additional transactions until the issue is resolved.",
            ),
            (
                "Call Security Department",
                "Contact your payment processor's security/fraud department immediately.",
            ),
            (
                "Document Everything",
                "Note the transaction details, time, and any relevant information.",
            ),
            (
                "Follow Instructions",
                "The security team will guide you through necessary steps.",
            ),
        ],
        "faqs": [
            (
                "What is Clover error code 37?",
                "Error 37 means 'Contact Acquirer Security' - a security concern requires immediate contact with your payment processor.",
            ),
            (
                "Is my business in trouble?",
                "Not necessarily - this could be triggered by unusual patterns or routine security verification.",
            ),
            (
                "How urgent is this?",
                "Very urgent - stop processing and call your processor's security line immediately.",
            ),
        ],
    },
    "38": {
        "title": "Allowable PIN Tries Exceeded",
        "meaning": "Too many incorrect PIN attempts have locked the card. The cardholder must contact their bank.",
        "empathy": "Forgetting a PIN is frustrating and embarrassing. Help your customer save face while explaining their options.",
        "fixes": [
            (
                "Explain the Situation",
                "Let the customer know their PIN has been locked due to too many incorrect attempts.",
            ),
            (
                "Try Credit Instead",
                "If it's a debit card, try running it as credit (no PIN required).",
            ),
            (
                "Suggest Bank Contact",
                "The customer will need to contact their bank to reset their PIN.",
            ),
            ("Request Alternative Payment", "Ask for another card or payment method."),
        ],
        "faqs": [
            (
                "What does Clover error code 38 mean?",
                "Error 38 indicates 'Allowable PIN Tries Exceeded' - too many wrong PIN entries have locked the card.",
            ),
            (
                "How many tries are allowed?",
                "Typically 3 incorrect attempts before the card locks.",
            ),
            (
                "How does the customer unlock it?",
                "They need to contact their bank - some allow reset via app, others require a call.",
            ),
        ],
    },
    "39": {
        "title": "No Credit Account",
        "meaning": "The card doesn't have a credit account associated with it, or you're trying to run a debit-only card as credit.",
        "empathy": "Card type confusion happens often. Let's figure out the right way to process this card.",
        "fixes": [
            (
                "Run as Debit",
                "If it's a debit card, process it as debit with PIN entry instead of credit.",
            ),
            (
                "Check Card Type",
                "Verify whether the card is debit-only, prepaid, or a credit card.",
            ),
            (
                "Request Different Card",
                "Ask the customer for a card that supports the transaction type you need.",
            ),
            (
                "Manual Selection",
                "Ensure your terminal is selecting the correct card type for processing.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 39 mean?",
                "Error 39 means 'No Credit Account' - the card being processed as credit doesn't have credit functionality.",
            ),
            (
                "Can all debit cards run as credit?",
                "No, some debit cards are PIN-only and cannot be processed as credit transactions.",
            ),
            (
                "How do I tell the difference?",
                "Cards with only a debit network logo (not Visa/MC) are typically PIN-only.",
            ),
        ],
    },
    "40": {
        "title": "Requested Function Not Supported",
        "meaning": "The card or issuer doesn't support the type of transaction you're attempting (refund, void, etc.).",
        "empathy": "Not all cards support all transaction types. Let's find the right approach for what you're trying to accomplish.",
        "fixes": [
            (
                "Verify Transaction Type",
                "Make sure you're selecting the correct function (sale, refund, void).",
            ),
            (
                "Check Card Capabilities",
                "Some prepaid or gift cards don't support refunds to the card.",
            ),
            (
                "Try Alternative Method",
                "For refunds, consider cash back if card refund isn't supported.",
            ),
            (
                "Contact Processor",
                "Your payment processor can advise on supported transaction types.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 40 mean?",
                "Error 40 indicates 'Requested Function Not Supported' - the card or issuer can't process this specific transaction type.",
            ),
            (
                "Why can't I refund to this card?",
                "Some prepaid, gift, and certain debit cards don't support credits/refunds.",
            ),
            (
                "What's the workaround?",
                "For unsupported refunds, you may need to provide cash or store credit instead.",
            ),
        ],
    },
    "42": {
        "title": "No Universal Account",
        "meaning": "The card doesn't have a universal account that can be accessed for this transaction type.",
        "empathy": "This technical error relates to how the card is configured. Let's find a workaround to complete your sale.",
        "fixes": [
            (
                "Try Different Transaction Type",
                "Attempt processing as a different card type (credit vs debit).",
            ),
            (
                "Re-insert Card",
                "Remove and reinsert the card to get a fresh read of the chip.",
            ),
            (
                "Manual Entry",
                "Try manually entering the card information instead of chip/swipe.",
            ),
            (
                "Request Alternative Card",
                "Ask the customer for a different payment method.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 42 mean?",
                "Error 42 means 'No Universal Account' - the card's account structure doesn't support this transaction.",
            ),
            (
                "Is this a rare error?",
                "Yes, it's uncommon and usually relates to specific card configurations.",
            ),
            (
                "What cards cause this?",
                "Typically specialized corporate cards or cards with unusual account structures.",
            ),
        ],
    },
    "44": {
        "title": "No Investment Account",
        "meaning": "The card is linked to an investment account that can't be accessed for this transaction.",
        "empathy": "Some cards are linked to special accounts with restricted access. The customer may need to use a different funding source.",
        "fixes": [
            (
                "Explain the Issue",
                "Let the customer know their card is linked to a restricted investment account.",
            ),
            (
                "Request Different Card",
                "Ask for a standard checking/savings linked debit or credit card.",
            ),
            (
                "Suggest Account Transfer",
                "The customer may need to move funds to an accessible account.",
            ),
            (
                "Try Credit Option",
                "If the card has credit functionality, try processing as credit.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 44 mean?",
                "Error 44 indicates 'No Investment Account' - the card is tied to an investment account that can't process retail transactions.",
            ),
            (
                "What kind of cards have this?",
                "Brokerage debit cards or cards linked to money market/investment accounts.",
            ),
            (
                "Can the customer fix this?",
                "They may need to transfer funds or use a different account's card.",
            ),
        ],
    },
    "46": {
        "title": "Closed Account",
        "meaning": "The account associated with this card has been closed by the cardholder or the issuing bank.",
        "empathy": "A closed account means this card simply won't work. The customer may not have realized their account was closed.",
        "fixes": [
            (
                "Inform the Customer",
                "Let them know their account appears to be closed.",
            ),
            (
                "Suggest Contacting Bank",
                "They should call their card issuer to understand why.",
            ),
            (
                "Request Alternative Payment",
                "Ask for a different card or payment method.",
            ),
            (
                "Do Not Retry",
                "This won't resolve by retrying - the account is definitively closed.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 46 mean?",
                "Error 46 means 'Closed Account' - the bank account linked to this card has been closed.",
            ),
            (
                "Why would an account be closed?",
                "Customer request, inactivity, overdrafts, fraud concerns, or bank policy violations.",
            ),
            (
                "Can this be reopened?",
                "The customer needs to contact their bank - sometimes accounts can be reinstated.",
            ),
        ],
    },
    "52": {
        "title": "No Checking Account",
        "meaning": "The debit card is being processed for a transaction type that requires a checking account, but none is linked.",
        "empathy": "This card may be savings-linked or a specialized account type. Let's find the right way to process it.",
        "fixes": [
            (
                "Select Savings Option",
                "If available, try selecting 'savings' instead of 'checking' for the account type.",
            ),
            (
                "Run as Credit",
                "Try processing the card as a credit transaction instead.",
            ),
            ("Request Different Card", "Ask for a card linked to a checking account."),
            (
                "Check Account Selection",
                "Ensure you're selecting the correct account type on the terminal.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 52 mean?",
                "Error 52 indicates 'No Checking Account' - the card doesn't have a checking account linked for this transaction type.",
            ),
            (
                "Can I use a savings-linked card?",
                "Yes, but you may need to select 'savings' as the account type during processing.",
            ),
            (
                "Why does account type matter?",
                "Different account types have different transaction capabilities and limits.",
            ),
        ],
    },
    "53": {
        "title": "No Savings Account",
        "meaning": "The transaction requires access to a savings account, but the card doesn't have one linked.",
        "empathy": "The card's account structure doesn't match what you're trying to do. A simple adjustment should fix this.",
        "fixes": [
            (
                "Select Checking Option",
                "Try selecting 'checking' instead of 'savings' for the account type.",
            ),
            (
                "Run as Credit",
                "Process the card as a credit transaction instead of debit.",
            ),
            (
                "Request Alternative Card",
                "Ask for a card with the appropriate account type linked.",
            ),
            (
                "Verify Transaction Type",
                "Make sure you're processing the correct type of transaction.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 53 mean?",
                "Error 53 means 'No Savings Account' - you selected savings, but the card doesn't have a savings account linked.",
            ),
            (
                "How do I know which account to select?",
                "Start with checking for most debit cards, or run as credit to bypass account selection.",
            ),
            (
                "Is this error common?",
                "It's fairly common when terminals default to the wrong account type.",
            ),
        ],
    },
    "56": {
        "title": "No Card Record",
        "meaning": "The card number cannot be found in the issuer's system - the card may not exist or has been completely removed.",
        "empathy": "This error suggests a serious issue with the card's validity. The customer needs to contact their bank directly.",
        "fixes": [
            (
                "Verify Card Number",
                "Check that the card number was read or entered correctly.",
            ),
            (
                "Try Re-reading Card",
                "Clean the card and try swiping or inserting again.",
            ),
            (
                "Request Alternative Payment",
                "Ask for a different card or payment method.",
            ),
            (
                "Advise Bank Contact",
                "The customer should contact their card issuer to investigate.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 56 mean?",
                "Error 56 indicates 'No Card Record' - the issuer's system has no record of this card number.",
            ),
            (
                "Could the card be fake?",
                "Possibly, but it could also be a data entry error or recently cancelled card.",
            ),
            (
                "What should the customer do?",
                "Contact their bank immediately to verify their card status.",
            ),
        ],
    },
    "58": {
        "title": "Transaction Not Permitted to Terminal",
        "meaning": "Your terminal isn't configured to process this type of transaction or card.",
        "empathy": "This is a terminal configuration issue, not a problem with the customer's card. Let's figure out how to enable what you need.",
        "fixes": [
            (
                "Check Terminal Settings",
                "Verify your terminal is configured for all necessary transaction types.",
            ),
            (
                "Contact Processor",
                "Call your payment processor to enable the required functionality.",
            ),
            (
                "Try Different Device",
                "If you have multiple terminals, try processing on another one.",
            ),
            (
                "Document the Need",
                "Note what transaction type failed for when you contact support.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 58 mean?",
                "Error 58 means 'Transaction Not Permitted to Terminal' - your terminal isn't set up to process this transaction type.",
            ),
            (
                "Why can't my terminal do this?",
                "Terminals must be specifically enabled for certain transaction types like refunds or international cards.",
            ),
            (
                "How do I fix this?",
                "Contact your payment processor to update your terminal configuration.",
            ),
        ],
    },
    "59": {
        "title": "Suspected Fraud (Enhanced)",
        "meaning": "Advanced fraud detection systems have flagged this transaction with high confidence of fraudulent activity.",
        "empathy": "This is a more serious fraud flag than standard alerts. Proceed with caution and follow your security protocols.",
        "fixes": [
            (
                "Do Not Process",
                "Under no circumstances should you force or retry this transaction.",
            ),
            (
                "Request ID Verification",
                "If proceeding with alternative payment, verify the customer's identity.",
            ),
            (
                "Document the Incident",
                "Record transaction details, time, and customer description for your records.",
            ),
            (
                "Follow Security Protocol",
                "Adhere to your store's policy for suspected fraud situations.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 59 mean?",
                "Error 59 indicates 'Suspected Fraud (Enhanced)' - the fraud detection system has high confidence this is fraudulent.",
            ),
            (
                "How is this different from error 34?",
                "Error 59 indicates higher confidence of fraud, typically from multiple risk factors.",
            ),
            (
                "Should I call the police?",
                "Follow your company policy - document the incident and report if required.",
            ),
        ],
    },
    "60": {
        "title": "Contact Acquirer",
        "meaning": "A general issue requires you to contact your payment processor for resolution.",
        "empathy": "This catch-all code means your processor needs to be involved. Let's get them on the line to sort this out.",
        "fixes": [
            (
                "Call Your Processor",
                "Contact your payment processor's merchant support line.",
            ),
            (
                "Have Details Ready",
                "Gather transaction details, error timing, and terminal ID before calling.",
            ),
            (
                "Check Account Status",
                "Ask about any holds, updates, or issues with your merchant account.",
            ),
            (
                "Follow Their Guidance",
                "Your processor will provide specific steps to resolve the issue.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 60 mean?",
                "Error 60 is a general 'Contact Acquirer' message indicating your payment processor needs to be contacted.",
            ),
            (
                "What causes error 60?",
                "Various issues from account problems to configuration needs to system updates required.",
            ),
            (
                "Is this urgent?",
                "It depends on whether you can process other transactions. If all cards are failing, call immediately.",
            ),
        ],
    },
    "64": {
        "title": "Unable to Route Transaction",
        "meaning": "The payment network couldn't find a path to route this transaction to the card issuer.",
        "empathy": "Network routing issues are technical problems on the payment infrastructure side. Usually temporary but frustrating.",
        "fixes": [
            (
                "Wait and Retry",
                "Give it 2-3 minutes and attempt the transaction again.",
            ),
            (
                "Try Different Card Network",
                "If Visa fails, try a Mastercard - routing issues may be network-specific.",
            ),
            ("Check Internet Connection", "Ensure your network connection is stable."),
            (
                "Contact Processor",
                "If persistent, call your processor to report the routing issue.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 64 mean?",
                "Error 64 indicates 'Unable to Route Transaction' - the payment network couldn't connect to the card issuer.",
            ),
            (
                "Is this my terminal's fault?",
                "No, this is a network infrastructure issue outside your control.",
            ),
            (
                "How long do routing issues last?",
                "Usually minutes, occasionally hours for major network problems.",
            ),
        ],
    },
    "66": {
        "title": "Acquirer System Error",
        "meaning": "Your payment processor's system is experiencing technical difficulties.",
        "empathy": "When your processor has issues, there's not much you can do but wait or use backup options. Let's minimize the impact on your business.",
        "fixes": [
            (
                "Wait and Retry",
                "Give it a few minutes and try again - many system issues are brief.",
            ),
            (
                "Call Processor",
                "Contact your payment processor to check system status.",
            ),
            (
                "Accept Backup Payment",
                "Have cash or manual processing as a backup during outages.",
            ),
            (
                "Document Failed Transactions",
                "Keep track of declined transactions for follow-up.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 66 mean?",
                "Error 66 indicates 'Acquirer System Error' - your payment processor is having technical difficulties.",
            ),
            (
                "Is everyone affected?",
                "Possibly - system errors can affect all merchants using that processor.",
            ),
            (
                "Can I switch processors temporarily?",
                "No, but you can accept alternative payment methods during the outage.",
            ),
        ],
    },
    "67": {
        "title": "Hard Capture",
        "meaning": "The card must be captured and retained. This is a serious flag typically indicating fraud or a blocked card.",
        "empathy": "This is one of the most serious response codes. Handle carefully and follow your established security procedures.",
        "fixes": [
            (
                "Follow Company Policy",
                "Refer to your store's policy on card capture situations.",
            ),
            (
                "Do Not Return Card",
                "If your policy supports it, retain the card - it has been flagged.",
            ),
            (
                "Stay Professional",
                "Handle the situation calmly without accusing the customer.",
            ),
            (
                "Document Everything",
                "Record all details of the incident for security purposes.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 67 mean?",
                "Error 67 is 'Hard Capture' - a serious flag requiring the merchant to retain the card.",
            ),
            (
                "Am I legally required to take the card?",
                "Laws vary by location. Follow your company policy and local regulations.",
            ),
            (
                "What if the customer gets angry?",
                "Stay calm, suggest they contact their bank, and call security if needed.",
            ),
        ],
    },
    "68": {
        "title": "Response Received Too Late",
        "meaning": "The authorization response came back after the timeout period - the transaction status is uncertain.",
        "empathy": "Timeout errors create uncertainty about whether the charge went through. Let's verify before retrying.",
        "fixes": [
            (
                "Check Transaction History",
                "Look in your Clover dashboard to see if the transaction actually processed.",
            ),
            (
                "Don't Immediately Retry",
                "Retrying could result in a duplicate charge if the first went through.",
            ),
            (
                "Verify with Processor",
                "Call your processor to confirm the transaction status.",
            ),
            (
                "Check Customer's Bank",
                "Ask the customer to check their app/account for pending charges.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 68 mean?",
                "Error 68 indicates 'Response Received Too Late' - the authorization timed out, creating uncertainty about the transaction status.",
            ),
            (
                "Did the charge go through?",
                "Unclear - you need to check your transaction history and/or contact your processor.",
            ),
            (
                "What if I charged them twice?",
                "If duplicate charges occurred, void the extra transaction or process a refund.",
            ),
        ],
    },
    "79": {
        "title": "Already Reversed",
        "meaning": "The transaction you're trying to void or reverse has already been reversed.",
        "empathy": "Good news - what you're trying to do has already been done. Let's just verify it's all squared away.",
        "fixes": [
            (
                "Check Transaction Status",
                "Review your transaction history to confirm the reversal.",
            ),
            (
                "Verify with Customer",
                "Ensure the customer sees the reversal reflected in their account.",
            ),
            (
                "Document for Records",
                "Note that the original transaction was already reversed.",
            ),
            (
                "No Further Action Needed",
                "If already reversed, you don't need to do anything else.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 79 mean?",
                "Error 79 means 'Already Reversed' - the transaction you're trying to reverse has already been undone.",
            ),
            (
                "How did it get reversed?",
                "Could be a previous void attempt, bank reversal, or automatic system correction.",
            ),
            (
                "Is the customer refunded?",
                "Yes, if it shows already reversed, the customer should see the credit.",
            ),
        ],
    },
    "80": {
        "title": "Invalid Date",
        "meaning": "The transaction contains an invalid date - either expiration date or transaction date formatting issue.",
        "empathy": "Date errors are usually simple fixes. Let's check the dates being used in this transaction.",
        "fixes": [
            (
                "Verify Expiration Date",
                "Double-check the card's expiration date was entered correctly (MM/YY format).",
            ),
            (
                "Check Terminal Date",
                "Ensure your Clover terminal has the correct date and time set.",
            ),
            (
                "Re-read Card",
                "Try re-inserting or re-swiping the card for a fresh read.",
            ),
            (
                "Manual Entry",
                "If automatic reading fails, try manually entering the card details.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 80 mean?",
                "Error 80 indicates 'Invalid Date' - there's a problem with date formatting in the transaction.",
            ),
            (
                "Is my terminal's clock wrong?",
                "Possibly - check that your Clover has the correct date and time.",
            ),
            (
                "Could it be the card's date?",
                "Yes, ensure the expiration date is being read/entered correctly.",
            ),
        ],
    },
    "81": {
        "title": "Cryptographic Error",
        "meaning": "There's a security/encryption error with the chip card or terminal's cryptographic functions.",
        "empathy": "Encryption errors are technical issues with the secure communication. Let's try some steps to resolve it.",
        "fixes": [
            (
                "Re-insert Chip Card",
                "Remove and reinsert the card, ensuring clean contact with the chip.",
            ),
            ("Clean Card Chip", "Gently clean the chip contacts with a soft cloth."),
            (
                "Try Swipe Instead",
                "If chip fails repeatedly, try the magnetic stripe (if terminal allows).",
            ),
            (
                "Restart Terminal",
                "Power cycle your Clover device to reset encryption modules.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 81 mean?",
                "Error 81 indicates 'Cryptographic Error' - the secure chip communication between card and terminal failed.",
            ),
            (
                "Is this a security breach?",
                "No, it's just a failed handshake - no data was compromised.",
            ),
            (
                "Should I try a different terminal?",
                "If one is available, yes - it could be a terminal-specific issue.",
            ),
        ],
    },
    "82": {
        "title": "CVV Validation Error",
        "meaning": "The CVV/security code entered doesn't match what's on file with the card issuer.",
        "empathy": "CVV mismatches are common with manual entry. Let's verify the security code is being entered correctly.",
        "fixes": [
            (
                "Verify CVV Entry",
                "Double-check the 3 or 4 digit security code on the card.",
            ),
            (
                "Check Card Back",
                "For most cards, the CVV is on the back. For Amex, it's on the front.",
            ),
            ("Re-enter Carefully", "Clear and re-enter the CVV, ensuring no typos."),
            (
                "Try Chip/Swipe",
                "If doing manual entry, try using the chip or swipe instead.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 82 mean?",
                "Error 82 indicates 'CVV Validation Error' - the security code entered doesn't match the card issuer's records.",
            ),
            (
                "Where is the CVV located?",
                "On Visa/MC/Discover, it's 3 digits on the back. On Amex, it's 4 digits on the front.",
            ),
            (
                "What if CVV keeps failing?",
                "The card may be damaged or the customer may have the wrong number memorized.",
            ),
        ],
    },
    "83": {
        "title": "Cannot Verify PIN",
        "meaning": "The system couldn't verify the PIN entered - could be a communication or encryption issue.",
        "empathy": "PIN verification problems prevent debit transactions. Let's troubleshoot and find an alternative.",
        "fixes": [
            (
                "Have Customer Re-enter PIN",
                "Ask them to try entering their PIN again carefully.",
            ),
            (
                "Run as Credit",
                "Try processing the debit card as a credit transaction (no PIN needed).",
            ),
            (
                "Check PIN Pad",
                "Ensure the PIN pad is properly connected and functioning.",
            ),
            (
                "Restart Terminal",
                "Power cycle the device if PIN verification continues to fail.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 83 mean?",
                "Error 83 means 'Cannot Verify PIN' - the system couldn't validate the entered PIN.",
            ),
            (
                "Is this the customer's fault?",
                "Not necessarily - it could be a terminal or network issue preventing verification.",
            ),
            (
                "Can I bypass the PIN?",
                "Yes, try running the card as credit instead of debit.",
            ),
        ],
    },
    "84": {
        "title": "Invalid Authorization Life Cycle",
        "meaning": "The authorization has expired or is being used outside its valid time window.",
        "empathy": "Authorizations have time limits. If you're trying to capture an old auth, it may have expired.",
        "fixes": [
            (
                "Check Authorization Age",
                "Verify when the original authorization was obtained.",
            ),
            (
                "Get New Authorization",
                "If the auth is expired, process a new transaction instead.",
            ),
            (
                "Review Capture Process",
                "Ensure you're capturing authorizations within the required timeframe.",
            ),
            (
                "Contact Processor",
                "Ask your processor about auth validity periods for your account.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 84 mean?",
                "Error 84 indicates 'Invalid Authorization Life Cycle' - the authorization has expired or is outside its valid period.",
            ),
            (
                "How long are authorizations valid?",
                "Typically 7 days, but this varies by card type and processor.",
            ),
            (
                "Can I extend an authorization?",
                "No, you'll need to obtain a new authorization if the original expired.",
            ),
        ],
    },
    "86": {
        "title": "Unable to Verify PIN",
        "meaning": "The PIN verification process failed - similar to error 83 but may indicate a different technical cause.",
        "empathy": "PIN issues block debit transactions. Let's work around this to complete the sale.",
        "fixes": [
            ("Try PIN Again", "Ask the customer to carefully re-enter their PIN."),
            (
                "Process as Credit",
                "Run the debit card as a credit transaction instead.",
            ),
            ("Check Terminal", "Ensure the PIN pad is working and connected properly."),
            (
                "Use Different Terminal",
                "If available, try processing on another device.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 86 mean?",
                "Error 86 means 'Unable to Verify PIN' - the system couldn't complete PIN verification.",
            ),
            (
                "Is this different from error 83?",
                "Similar issue, potentially different technical cause. Troubleshooting steps are the same.",
            ),
            (
                "Does the customer need a new PIN?",
                "Not necessarily - try bypassing PIN by running as credit first.",
            ),
        ],
    },
    "87": {
        "title": "PIN Decryption Error",
        "meaning": "The encrypted PIN couldn't be properly decrypted during verification.",
        "empathy": "This is a technical encryption issue. Don't worry - it doesn't mean anything is compromised.",
        "fixes": [
            (
                "Restart PIN Pad",
                "Disconnect and reconnect the PIN pad to reset encryption.",
            ),
            ("Restart Terminal", "Power cycle your Clover device completely."),
            ("Run as Credit", "Bypass PIN by processing the card as credit."),
            (
                "Contact Support",
                "If persistent, contact Clover support for PIN pad diagnostics.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 87 mean?",
                "Error 87 indicates 'PIN Decryption Error' - the system couldn't decrypt the PIN data.",
            ),
            (
                "Is customer data at risk?",
                "No, the encryption is working correctly - it's just having trouble decrypting.",
            ),
            (
                "Do I need a new PIN pad?",
                "Probably not - usually a restart resolves the issue.",
            ),
        ],
    },
    "88": {
        "title": "Unable to Process",
        "meaning": "A general error indicating the system cannot process this transaction for unspecified reasons.",
        "empathy": "Generic errors are frustrating because they don't tell you what's wrong. Let's try a systematic approach.",
        "fixes": [
            ("Retry Transaction", "Cancel and try processing the transaction again."),
            (
                "Try Different Card",
                "Ask the customer for an alternative payment method.",
            ),
            ("Restart Terminal", "Power cycle your Clover device to clear any issues."),
            (
                "Contact Support",
                "If it persists, contact your payment processor for diagnostics.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 88 mean?",
                "Error 88 is a general 'Unable to Process' message indicating the transaction failed without a specific reason.",
            ),
            (
                "Why isn't there more detail?",
                "Sometimes the exact cause isn't communicated by the issuer or network.",
            ),
            (
                "How do I troubleshoot?",
                "Try the transaction again, restart equipment, and contact support if it continues.",
            ),
        ],
    },
    "89": {
        "title": "Invalid Terminal ID",
        "meaning": "The terminal identification number isn't recognized or is invalid in the payment system.",
        "empathy": "Terminal ID issues need to be fixed by your processor. This isn't something you can resolve on your own.",
        "fixes": [
            (
                "Verify Terminal Registration",
                "Ensure your terminal is properly registered with your processor.",
            ),
            (
                "Contact Processor",
                "Call your payment processor to verify terminal configuration.",
            ),
            ("Check for Updates", "Your terminal may need a configuration update."),
            (
                "Document Terminal Info",
                "Have your terminal ID ready when you call support.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 89 mean?",
                "Error 89 indicates 'Invalid Terminal ID' - your terminal isn't properly recognized by the payment network.",
            ),
            (
                "How did this happen?",
                "Could be a configuration issue, recent changes to your account, or system error.",
            ),
            (
                "Can I fix this myself?",
                "No, you'll need to contact your payment processor to resolve it.",
            ),
        ],
    },
    "90": {
        "title": "Cutoff in Progress",
        "meaning": "The payment network is currently doing end-of-day processing and can't accept new transactions.",
        "empathy": "Daily cutoff processing is brief but can block transactions. Just need to wait a few minutes.",
        "fixes": [
            (
                "Wait 5-10 Minutes",
                "Network cutoff processing is usually quick. Wait and retry.",
            ),
            (
                "Accept Alternative Payment",
                "If urgent, accept cash or note to charge later.",
            ),
            (
                "Check Time",
                "Be aware of your processor's daily cutoff time to anticipate this.",
            ),
            (
                "Set Customer Expectations",
                "Let them know it's a temporary system maintenance issue.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 90 mean?",
                "Error 90 indicates 'Cutoff in Progress' - the payment network is doing daily settlement processing.",
            ),
            (
                "How long does cutoff take?",
                "Usually 5-15 minutes, typically late night.",
            ),
            (
                "Does this happen every day?",
                "Yes, payment networks perform daily cutoff processing, usually during low-activity hours.",
            ),
        ],
    },
    "92": {
        "title": "Unable to Route to Destination",
        "meaning": "The payment network can't find a valid path to send this transaction to the appropriate destination.",
        "empathy": "Routing failures are network issues outside your control. Let's try some alternatives.",
        "fixes": [
            ("Wait and Retry", "Give it a few minutes and try again."),
            (
                "Try Different Card Network",
                "If one card type fails, another network might work.",
            ),
            ("Check Internet", "Verify your network connection is stable."),
            (
                "Contact Processor",
                "Report the issue if it persists across multiple transactions.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 92 mean?",
                "Error 92 means 'Unable to Route to Destination' - the network can't connect this transaction to the right endpoint.",
            ),
            (
                "Is this happening to other merchants?",
                "Possibly - routing issues can affect multiple businesses during network problems.",
            ),
            (
                "Should I keep trying?",
                "Try a couple times, then use alternative payment if it continues to fail.",
            ),
        ],
    },
    "93": {
        "title": "Transaction Cannot Be Completed",
        "meaning": "The transaction violates some rule or law and cannot be processed.",
        "empathy": "Compliance blocks mean something about this transaction isn't allowed. Let's understand why.",
        "fixes": [
            (
                "Review Transaction Details",
                "Check if anything about this transaction is unusual or restricted.",
            ),
            (
                "Check Merchant Category",
                "Some cards can't be used at certain merchant types.",
            ),
            ("Verify Amount Limits", "The transaction may exceed allowed limits."),
            (
                "Contact Processor",
                "Get specific details on why the transaction was blocked.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 93 mean?",
                "Error 93 indicates the transaction violates a rule or regulation and cannot be completed.",
            ),
            (
                "What rules might block a transaction?",
                "Merchant category restrictions, spending limits, geographic blocks, or compliance requirements.",
            ),
            (
                "Can this be overridden?",
                "No, compliance blocks cannot be bypassed. The customer needs to resolve with their issuer.",
            ),
        ],
    },
    "94": {
        "title": "Duplicate Transaction",
        "meaning": "This appears to be a duplicate of a transaction that was just processed.",
        "empathy": "The system thinks you're trying to charge the same thing twice. Let's verify and prevent double-charging.",
        "fixes": [
            (
                "Check Recent Transactions",
                "Review your transaction history to see if the charge already went through.",
            ),
            (
                "Verify with Customer",
                "Ask the customer to check their account for pending charges.",
            ),
            (
                "Wait Before Retrying",
                "If you need to retry, wait a few minutes for the system to clear.",
            ),
            (
                "Change Amount Slightly",
                "If legitimate separate charges, try a slightly different amount.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 94 mean?",
                "Error 94 indicates 'Duplicate Transaction' - the system detected this may be a repeat of a recent charge.",
            ),
            (
                "How does it detect duplicates?",
                "Same card, same amount, within a short timeframe triggers duplicate detection.",
            ),
            (
                "What if it's two legitimate purchases?",
                "Wait a few minutes or use a slightly different amount to differentiate.",
            ),
        ],
    },
    "95": {
        "title": "Batch Not Found",
        "meaning": "The system can't find the batch you're trying to access for settlement or reporting.",
        "empathy": "Batch issues can affect your settlements. Let's find what happened to your transactions.",
        "fixes": [
            ("Check Batch Status", "Review your Clover dashboard for batch history."),
            (
                "Verify Batch Number",
                "Ensure you're referencing the correct batch identifier.",
            ),
            ("Check Settlement Time", "The batch may have already settled and closed."),
            ("Contact Processor", "Get help locating the batch from your processor."),
        ],
        "faqs": [
            (
                "What does Clover error code 95 mean?",
                "Error 95 means 'Batch Not Found' - the system can't locate the batch you're trying to access.",
            ),
            (
                "Where did my batch go?",
                "It may have already settled, or there could be a system issue. Check your history.",
            ),
            (
                "Will I still get paid?",
                "If transactions were approved, they should settle. Contact your processor if concerned.",
            ),
        ],
    },
    "97": {
        "title": "System Error",
        "meaning": "A general system malfunction is preventing transaction processing.",
        "empathy": "System errors are frustrating but usually temporary. Let's try to work around it or wait it out.",
        "fixes": [
            ("Wait and Retry", "Give the system a few minutes and try again."),
            (
                "Restart Terminal",
                "Power cycle your Clover device to clear any local issues.",
            ),
            (
                "Contact Processor",
                "If persistent, report the system error to your processor.",
            ),
            (
                "Accept Alternative Payment",
                "Use backup payment methods while troubleshooting.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 97 mean?",
                "Error 97 indicates a general 'System Error' - something in the payment system isn't working correctly.",
            ),
            (
                "Is this serious?",
                "Usually temporary - most system errors resolve within minutes to hours.",
            ),
            (
                "Who should I contact?",
                "Start with your payment processor. They can check system status.",
            ),
        ],
    },
    "98": {
        "title": "Invalid Merchant",
        "meaning": "Your merchant account isn't recognized or has an issue preventing transaction processing.",
        "empathy": "Merchant account issues need immediate attention. Your ability to accept cards depends on resolving this.",
        "fixes": [
            (
                "Contact Processor Immediately",
                "Call your payment processor to check account status.",
            ),
            (
                "Verify Account Standing",
                "Ensure your merchant account is active and in good standing.",
            ),
            (
                "Check for Required Actions",
                "There may be forms or verifications needed for your account.",
            ),
            (
                "Review Recent Communications",
                "Check for any notices from your processor you may have missed.",
            ),
        ],
        "faqs": [
            (
                "What does Clover error code 98 mean?",
                "Error 98 indicates 'Invalid Merchant' - there's a problem with your merchant account recognition.",
            ),
            (
                "Is my account closed?",
                "Not necessarily - could be a configuration issue or account review.",
            ),
            (
                "How quickly can this be fixed?",
                "Depends on the issue. Some resolve immediately, others may take 1-3 business days.",
            ),
        ],
    },
}

# Related pages to link to
RELATED_PAGES = [
    ("clover-error-code-05.html", "Clover Error Code 05 - Do Not Honor"),
    ("clover-error-code-51.html", "Clover Error Code 51 - Insufficient Funds"),
    ("clover-error-code-91.html", "Clover Error Code 91 - Issuer Unavailable"),
    ("clover-alternatives-better-support.html", "Compare: Clover vs CapClover Support"),
    ("clover-support-wait-times.html", "Clover Support Wait Times"),
    ("clover-transaction-declined.html", "Clover Transaction Declined Help"),
]


def generate_fix_steps(fixes):
    """Generate HTML for fix steps"""
    html = ""
    for i, (title, desc) in enumerate(fixes, 1):
        html += f"""            <div class="fix-step">
                <div class="step-number">{i}</div>
                <div class="step-content">
                    <h3>{title}</h3>
                    <p>{desc}</p>
                </div>
            </div>
"""
    return html


def generate_faq_html(faqs):
    """Generate HTML for FAQ section"""
    html = ""
    for question, answer in faqs:
        html += f"""            <div class="faq-item">
                <div class="faq-question">{question}</div>
                <div class="faq-answer">{answer}</div>
            </div>
"""
    return html


def generate_faq_schema(faqs):
    """Generate JSON-LD schema for FAQs"""
    items = []
    for question, answer in faqs:
        items.append(f'''{{
            "@type": "Question",
            "name": "{question}",
            "acceptedAnswer": {{
                "@type": "Answer",
                "text": "{answer}"
            }}
        }}''')
    return ",\n            ".join(items)


def generate_related_links(current_code):
    """Generate related links HTML, excluding current page"""
    html = ""
    count = 0
    for href, text in RELATED_PAGES:
        if current_code not in href and count < 4:
            html += f'''                <a href="{href}" class="related-link">{text}</a>
'''
            count += 1
    return html


def generate_page(code, data):
    """Generate a complete error code page"""
    slug = f"clover-error-code-{code}.html"
    title = f"Clover Error Code {code}: {data['title']}"

    meta_desc = f"Getting Clover error code {code} ({data['title']})? Quick fixes, what it means, and how CapClover offers better support with dedicated reps. Call {PHONE}."
    keywords = f"Clover error {code}, Clover error code {code}, {data['title']}, Clover decline, Clover terminal error, Clover POS error, fix Clover error, CapClover"

    fix_steps = generate_fix_steps(data["fixes"])
    faq_html = generate_faq_html(data["faqs"])
    faq_schema = generate_faq_schema(data["faqs"])
    related = generate_related_links(code)

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="{meta_desc}">
    <meta name="keywords" content="{keywords}">
    <title>{title} - Fast Fixes & Alternatives | CapClover</title>
    
    <!-- Open Graph -->
    <meta property="og:title" content="{title} - CapClover">
    <meta property="og:description" content="{meta_desc}">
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
        <a href="tel:{PHONE}" class="phone-btn">
            <svg width="20" height="20" fill="currentColor" viewBox="0 0 16 16">
                <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
            </svg>
            {PHONE}
        </a>
    </div>

    <div class="container">
        <!-- Hero Section -->
        <section class="hero">
            <h1>{title} - Quick Fixes & Solutions</h1>
            <p class="empathy">{data["empathy"]}</p>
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
                <a href="tel:{PHONE}" class="cta-btn primary">Call Now: {PHONE}</a>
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
{related}
            </div>
        </section>

        <!-- Disclaimer -->
        <footer class="disclaimer">
            <strong>Important Disclaimer</strong>
            CapClover is an independent business funding provider and is not affiliated with, endorsed by, or sponsored by Clover Network, Inc. or Fiserv, Inc. Clover is a registered trademark of Clover Network, Inc. This page provides general troubleshooting information. For official Clover support, contact Clover directly. Business funding subject to approval. Terms and conditions apply.
            <br><br>
            &copy; 2025 CapClover. All rights reserved. | <a href="https://capclover.com/privacy" style="color:#ccc;">Privacy Policy</a> | <a href="https://capclover.com/terms" style="color:#ccc;">Terms of Service</a>
        </footer>
    </div>

    <!-- Mobile Floating Call Button -->
    <a href="tel:{PHONE}" class="mobile-call-btn">
        <svg width="32" height="32" fill="currentColor" viewBox="0 0 16 16">
            <path d="M3.654 1.328a.678.678 0 0 0-1.015-.063L1.605 2.3c-.483.484-.661 1.169-.45 1.77a17.568 17.568 0 0 0 4.168 6.608 17.569 17.569 0 0 0 6.608 4.168c.601.211 1.286.033 1.77-.45l1.034-1.034a.678.678 0 0 0-.063-1.015l-2.307-1.794a.678.678 0 0 0-.58-.122l-2.19.547a1.745 1.745 0 0 1-1.657-.459L5.482 8.062a1.745 1.745 0 0 1-.46-1.657l.548-2.19a.678.678 0 0 0-.122-.58L3.654 1.328zM1.884.511a1.745 1.745 0 0 1 2.612.163L6.29 2.98c.329.423.445.974.315 1.494l-.547 2.19a.678.678 0 0 0 .178.643l2.457 2.457a.678.678 0 0 0 .644.178l2.189-.547a1.745 1.745 0 0 1 1.494.315l2.306 1.794c.829.645.905 1.87.163 2.611l-1.034 1.034c-.74.74-1.846 1.065-2.877.702a18.634 18.634 0 0 1-7.01-4.42 18.634 18.634 0 0 1-4.42-7.009c-.362-1.03-.037-2.137.703-2.877L1.885.511z"/>
        </svg>
    </a>
</body>
</html>
'''
    return html


def main():
    """Generate all 50 error code pages"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    generated = 0
    for code, data in ERROR_CODES.items():
        filename = f"clover-error-code-{code}.html"
        filepath = os.path.join(OUTPUT_DIR, filename)

        html = generate_page(code, data)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)

        print(f"Generated: {filename}")
        generated += 1

    print(f"\nTotal pages generated: {generated}")


if __name__ == "__main__":
    main()
