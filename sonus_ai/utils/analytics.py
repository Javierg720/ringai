"""
Analytics AI Module for Sonus AI
- Sentiment scoring
- Conversion prediction
- Call quality analysis
"""

import logging
import re
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
import os

log = logging.getLogger(__name__)

# Groq API for AI analysis
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")


@dataclass
class CallAnalytics:
    """Analytics results for a call."""

    sentiment_score: float  # -1.0 (negative) to 1.0 (positive)
    sentiment_label: str  # negative, neutral, positive
    conversion_score: float  # 0.0 to 1.0 probability
    conversion_label: str  # unlikely, possible, likely, converted
    key_phrases: list  # Important phrases detected
    objections: list  # Objections raised by prospect
    buying_signals: list  # Positive buying indicators
    call_quality_score: float  # 0.0 to 1.0
    summary: str  # Brief call summary


def analyze_sentiment_simple(transcript: str) -> Tuple[float, str]:
    """
    Simple rule-based sentiment analysis (fast, no API needed).

    Returns:
        Tuple of (score, label)
    """
    if not transcript:
        return 0.0, "neutral"

    text = transcript.lower()

    # Positive indicators
    positive_words = [
        "yes",
        "yeah",
        "sure",
        "okay",
        "sounds good",
        "interested",
        "tell me more",
        "send it",
        "let's do it",
        "perfect",
        "great",
        "love",
        "awesome",
        "definitely",
        "absolutely",
        "excited",
        "thank you",
        "thanks",
        "appreciate",
        "helpful",
        "amazing",
    ]

    # Negative indicators
    negative_words = [
        "no",
        "not interested",
        "don't call",
        "stop calling",
        "remove me",
        "scam",
        "fraud",
        "annoying",
        "busy",
        "hang up",
        "leave me alone",
        "do not call",
        "unsubscribe",
        "harassment",
        "reported",
        "block",
        "terrible",
        "horrible",
        "worst",
        "hate",
        "angry",
        "upset",
    ]

    # Objection indicators (neutral-negative)
    objection_words = [
        "too expensive",
        "can't afford",
        "no money",
        "bad credit",
        "already have",
        "not now",
        "maybe later",
        "think about it",
        "send info",
        "call back",
        "too many calls",
    ]

    positive_count = sum(1 for word in positive_words if word in text)
    negative_count = sum(1 for word in negative_words if word in text)
    objection_count = sum(1 for word in objection_words if word in text)

    # Calculate score
    total = (
        positive_count + negative_count + objection_count + 1
    )  # +1 to avoid division by zero
    score = (positive_count - negative_count - (objection_count * 0.5)) / total
    score = max(-1.0, min(1.0, score))  # Clamp to [-1, 1]

    # Determine label
    if score > 0.3:
        label = "positive"
    elif score < -0.3:
        label = "negative"
    else:
        label = "neutral"

    return score, label


def predict_conversion_simple(transcript: str, duration: int = 0) -> Tuple[float, str]:
    """
    Simple rule-based conversion prediction (fast, no API needed).

    Returns:
        Tuple of (probability, label)
    """
    if not transcript:
        return 0.0, "unlikely"

    text = transcript.lower()
    score = 0.0

    # Strong buying signals (+0.2 each)
    strong_signals = [
        "send it",
        "send the link",
        "text me",
        "email me",
        "how do i apply",
        "what do i need",
        "let's do it",
        "i'm interested",
        "sign me up",
        "sounds good",
        "when can i get",
        "how soon",
        "i need",
    ]

    # Moderate buying signals (+0.1 each)
    moderate_signals = [
        "tell me more",
        "how does it work",
        "what are the rates",
        "how much can i get",
        "what's the process",
        "okay",
        "sure",
        "yes",
        "yeah",
    ]

    # Negative signals (-0.15 each)
    negative_signals = [
        "not interested",
        "no thanks",
        "don't call",
        "stop",
        "remove me",
        "hang up",
        "busy",
        "can't talk",
    ]

    # Deal breakers (-0.3 each)
    deal_breakers = [
        "do not call",
        "scam",
        "fraud",
        "reported",
        "lawsuit",
        "harassment",
        "police",
        "attorney",
    ]

    for signal in strong_signals:
        if signal in text:
            score += 0.2

    for signal in moderate_signals:
        if signal in text:
            score += 0.1

    for signal in negative_signals:
        if signal in text:
            score -= 0.15

    for signal in deal_breakers:
        if signal in text:
            score -= 0.3

    # Duration bonus (longer calls = more engagement)
    if duration > 60:
        score += 0.1
    if duration > 120:
        score += 0.1
    if duration > 180:
        score += 0.1

    # Clamp to [0, 1]
    score = max(0.0, min(1.0, score))

    # Determine label
    if score >= 0.7:
        label = "likely"
    elif score >= 0.4:
        label = "possible"
    else:
        label = "unlikely"

    return score, label


def extract_key_phrases(transcript: str) -> Dict[str, list]:
    """
    Extract key phrases from transcript.

    Returns:
        Dict with objections, buying_signals, and key_phrases
    """
    if not transcript:
        return {"objections": [], "buying_signals": [], "key_phrases": []}

    text = transcript.lower()

    objections = []
    buying_signals = []
    key_phrases = []

    # Objection patterns
    objection_patterns = [
        (r"too (many|much) calls?", "Too many calls"),
        (r"already (have|got) (funding|money|loan)", "Already has funding"),
        (r"not interested", "Not interested"),
        (r"(bad|poor) credit", "Credit concerns"),
        (r"can'?t afford", "Affordability concern"),
        (r"(too|very) busy", "Too busy"),
        (r"send (me )?(some )?info", "Wants info first"),
        (r"call (me )?back", "Callback request"),
        (r"(what|how much).*(rate|cost|fee)", "Rate inquiry"),
        (r"think about it", "Needs time to decide"),
    ]

    # Buying signal patterns
    buying_patterns = [
        (r"send (it|the link|me)", "Ready for application"),
        (r"(text|email) (it|me)", "Ready for application"),
        (r"how (do i|can i) (apply|get started)", "Application interest"),
        (r"(sounds?|look) good", "Positive response"),
        (r"i('m| am) interested", "Expressed interest"),
        (
            r"(need|want|looking for) .*(money|capital|funding|loan)",
            "Funding need expressed",
        ),
        (r"how (much|soon|fast)", "Urgency indicators"),
        (r"let'?s do (it|this)", "Ready to proceed"),
        (r"sign me up", "Ready to proceed"),
    ]

    for pattern, phrase in objection_patterns:
        if re.search(pattern, text):
            objections.append(phrase)

    for pattern, phrase in buying_patterns:
        if re.search(pattern, text):
            buying_signals.append(phrase)

    # Extract dollar amounts mentioned
    dollar_amounts = re.findall(
        r"\$[\d,]+(?:\.\d{2})?|\d+(?:,\d{3})*(?:\s*(?:k|thousand|grand|hundred))", text
    )
    if dollar_amounts:
        key_phrases.extend([f"Amount: {amt}" for amt in dollar_amounts[:3]])

    # Extract timeline mentions
    timeline_patterns = [
        (r"(this|next) week", "Timeline: This/next week"),
        (r"(today|tomorrow|asap|right away)", "Timeline: Immediate"),
        (r"(this|next) month", "Timeline: This/next month"),
        (r"(\d+)\s*(days?|weeks?|months?)", "Timeline mentioned"),
    ]

    for pattern, phrase in timeline_patterns:
        if re.search(pattern, text):
            key_phrases.append(phrase)
            break

    return {
        "objections": list(set(objections)),
        "buying_signals": list(set(buying_signals)),
        "key_phrases": list(set(key_phrases)),
    }


def calculate_call_quality(transcript: str, duration: int) -> float:
    """
    Calculate call quality score based on various factors.

    Returns:
        Score from 0.0 to 1.0
    """
    if not transcript or duration < 5:
        return 0.0

    score = 0.5  # Start at neutral

    # Duration scoring
    if duration >= 30:
        score += 0.1
    if duration >= 60:
        score += 0.1
    if duration >= 120:
        score += 0.1

    # Engagement indicators
    text = transcript.lower()

    # Back-and-forth conversation
    turns = transcript.count("Customer:") + transcript.count("Agent:")
    if turns >= 4:
        score += 0.1
    if turns >= 8:
        score += 0.1

    # Questions asked by prospect (engagement)
    questions = len(re.findall(r"\?", transcript))
    if questions >= 2:
        score += 0.1

    # Negative quality indicators
    if "hang up" in text or "click" in text:
        score -= 0.2
    if duration < 15:
        score -= 0.2

    return max(0.0, min(1.0, score))


def generate_summary_simple(transcript: str, sentiment: str, conversion: str) -> str:
    """Generate a brief call summary."""
    if not transcript:
        return "No transcript available."

    word_count = len(transcript.split())

    if word_count < 20:
        return f"Brief call. Sentiment: {sentiment}. Conversion: {conversion}."

    # Extract first meaningful exchange
    lines = transcript.split("\n")[:5]
    preview = " ".join(lines)[:200]

    return f"{sentiment.capitalize()} call with {conversion} conversion potential. Preview: {preview}..."


async def analyze_call_with_ai(
    transcript: str, duration: int = 0
) -> Optional[CallAnalytics]:
    """
    Full AI-powered call analysis using Groq.
    Falls back to simple analysis if API unavailable.
    """
    # First get simple analysis as baseline/fallback
    sentiment_score, sentiment_label = analyze_sentiment_simple(transcript)
    conversion_score, conversion_label = predict_conversion_simple(transcript, duration)
    phrases = extract_key_phrases(transcript)
    quality_score = calculate_call_quality(transcript, duration)
    summary = generate_summary_simple(transcript, sentiment_label, conversion_label)

    # Try AI enhancement if API key available
    if GROQ_API_KEY and len(transcript) > 50:
        try:
            from groq import AsyncGroq

            client = AsyncGroq(api_key=GROQ_API_KEY)

            prompt = f"""Analyze this sales call transcript and provide:
1. Sentiment score (-1 to 1, where -1 is very negative, 1 is very positive)
2. Conversion probability (0 to 1)
3. One-sentence summary

Transcript:
{transcript[:2000]}

Respond in this exact format:
SENTIMENT: [score]
CONVERSION: [score]
SUMMARY: [one sentence]"""

            response = await client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="meta-llama/llama-4-scout-17b-16e-instruct",
                temperature=0.3,
                max_tokens=200,
            )

            result = response.choices[0].message.content or ""

            # Parse AI response
            if "SENTIMENT:" in result:
                try:
                    sent_match = re.search(r"SENTIMENT:\s*([-\d.]+)", result)
                    if sent_match:
                        sentiment_score = float(sent_match.group(1))
                        sentiment_score = max(-1.0, min(1.0, sentiment_score))
                        if sentiment_score > 0.3:
                            sentiment_label = "positive"
                        elif sentiment_score < -0.3:
                            sentiment_label = "negative"
                        else:
                            sentiment_label = "neutral"
                except:
                    pass

            if "CONVERSION:" in result:
                try:
                    conv_match = re.search(r"CONVERSION:\s*([\d.]+)", result)
                    if conv_match:
                        conversion_score = float(conv_match.group(1))
                        conversion_score = max(0.0, min(1.0, conversion_score))
                        if conversion_score >= 0.7:
                            conversion_label = "likely"
                        elif conversion_score >= 0.4:
                            conversion_label = "possible"
                        else:
                            conversion_label = "unlikely"
                except:
                    pass

            if "SUMMARY:" in result:
                try:
                    sum_match = re.search(r"SUMMARY:\s*(.+?)(?:\n|$)", result)
                    if sum_match:
                        summary = sum_match.group(1).strip()
                except:
                    pass

        except Exception as e:
            log.warning(f"AI analysis failed, using simple analysis: {e}")

    return CallAnalytics(
        sentiment_score=sentiment_score,
        sentiment_label=sentiment_label,
        conversion_score=conversion_score,
        conversion_label=conversion_label,
        key_phrases=phrases["key_phrases"],
        objections=phrases["objections"],
        buying_signals=phrases["buying_signals"],
        call_quality_score=quality_score,
        summary=summary,
    )


def analyze_call_sync(transcript: str, duration: int = 0) -> CallAnalytics:
    """Synchronous version of call analysis (simple rules only)."""
    sentiment_score, sentiment_label = analyze_sentiment_simple(transcript)
    conversion_score, conversion_label = predict_conversion_simple(transcript, duration)
    phrases = extract_key_phrases(transcript)
    quality_score = calculate_call_quality(transcript, duration)
    summary = generate_summary_simple(transcript, sentiment_label, conversion_label)

    return CallAnalytics(
        sentiment_score=sentiment_score,
        sentiment_label=sentiment_label,
        conversion_score=conversion_score,
        conversion_label=conversion_label,
        key_phrases=phrases["key_phrases"],
        objections=phrases["objections"],
        buying_signals=phrases["buying_signals"],
        call_quality_score=quality_score,
        summary=summary,
    )
