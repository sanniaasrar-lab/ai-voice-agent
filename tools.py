"""Tools the voice agent can call, plus a small FAQ knowledge base.

Each tool returns a plain dict so the dialogue manager can turn the
result into a spoken reply, and tests can assert on exact values.
"""
from __future__ import annotations

import hashlib

# --- Sample data (fictional demo business: "NovaTech Support") ---

ORDERS = {
    "ORD-1001": {"status": "shipped", "item": "Wireless Mouse",
                 "eta": "tomorrow"},
    "ORD-1002": {"status": "processing", "item": "Laptop Stand",
                 "eta": "in 3 days"},
    "ORD-1003": {"status": "delivered", "item": "USB-C Cable",
                 "eta": "delivered yesterday"},
}

FAQ_KNOWLEDGE_BASE = [
    {"keywords": ["hours", "open", "close", "timing"],
     "answer": "We are open Monday to Saturday, 9 AM to 9 PM."},
    {"keywords": ["refund", "return"],
     "answer": "You can return any item within 14 days for a full refund."},
    {"keywords": ["location", "address", "where"],
     "answer": "Our office is in Blue Area, Islamabad."},
    {"keywords": ["payment", "pay", "card", "cash"],
     "answer": "We accept cash, debit/credit cards and bank transfer."},
    {"keywords": ["discount", "offer", "price", "cost"],
     "answer": "Students get a 10 percent discount with a valid student card."},
]

_booked: list[dict] = []


def book_appointment(name: str, date: str, time: str) -> dict:
    """Book an appointment and return a deterministic confirmation id."""
    raw = f"{name}|{date}|{time}".lower()
    confirmation = "APT-" + hashlib.md5(raw.encode()).hexdigest()[:6].upper()
    record = {"confirmation_id": confirmation, "name": name,
              "date": date, "time": time}
    _booked.append(record)
    return {"ok": True, **record}


def check_order_status(order_id: str) -> dict:
    order = ORDERS.get(order_id.upper())
    if order is None:
        return {"ok": False, "order_id": order_id.upper(),
                "error": "order not found"}
    return {"ok": True, "order_id": order_id.upper(), **order}


def faq_answer(question: str) -> dict:
    """Keyword-overlap search over the small FAQ knowledge base."""
    words = set(question.lower().replace("?", " ").split())
    best, best_score = None, 0
    for entry in FAQ_KNOWLEDGE_BASE:
        score = len(words & set(entry["keywords"]))
        if score > best_score:
            best, best_score = entry, score
    if best is None:
        return {"ok": False, "answer": None}
    return {"ok": True, "answer": best["answer"]}
