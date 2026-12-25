"""Intent detection: keyword scoring + simple entity extraction.

Offline and deterministic, so the demo and tests run anywhere with no
API key. In production this layer can be swapped for an LLM classifier
behind the same detect_intent() signature.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

INTENT_KEYWORDS = {
    "book_appointment": ["book", "appointment", "schedule", "reserve",
                         "meeting", "visit"],
    "check_order": ["order", "delivery", "parcel", "package", "shipped",
                    "tracking", "track"],
    "faq": ["hours", "open", "close", "price", "cost", "refund", "return",
            "location", "address", "payment", "pay", "discount", "offer"],
    "greeting": ["hello", "hi", "hey", "salam", "assalam"],
    "goodbye": ["bye", "goodbye", "thanks", "thank you", "shukriya"],
}

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday",
        "saturday", "sunday", "tomorrow", "today"]


@dataclass
class Intent:
    name: str
    confidence: float
    entities: dict = field(default_factory=dict)


def extract_entities(text: str) -> dict:
    lowered = text.lower()
    entities: dict = {}

    order = re.search(r"\bord[- ]?(\d{3,})\b", lowered)
    if order:
        entities["order_id"] = f"ORD-{order.group(1)}"

    for day in DAYS:
        if day in lowered:
            entities["date"] = day.capitalize()
            break

    time = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", lowered)
    if time:
        hour, minute, suffix = time.group(1), time.group(2) or "00", time.group(3)
        entities["time"] = f"{hour}:{minute} {suffix.upper()}"

    name = re.search(r"\bmy name is ([a-z]+(?: [a-z]+)?)", lowered)
    if name:
        entities["name"] = name.group(1).title()

    return entities


def detect_intent(text: str) -> Intent:
    lowered = text.lower()
    scores: dict[str, int] = {}
    for intent, keywords in INTENT_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in lowered)
        if score:
            scores[intent] = score

    if not scores:
        return Intent("unknown", 0.0, extract_entities(text))

    # Task intents beat greetings/goodbyes when both appear
    # ("hello, I want to book an appointment" -> book_appointment).
    priority = ["book_appointment", "check_order", "faq", "goodbye", "greeting"]
    best = max(scores, key=lambda i: (scores[i], -priority.index(i)))
    confidence = round(scores[best] / (scores[best] + 1), 2)
    return Intent(best, confidence, extract_entities(text))
