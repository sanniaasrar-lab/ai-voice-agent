"""Dialogue manager + VoiceAgent: the brain of the pipeline.

Flow per turn:
    speech -> STT -> intent detection -> dialogue manager
           -> (slot filling | tool call) -> reply text -> TTS

Slot filling: booking needs name + date + time, order status needs an
order id. If a slot is missing the agent asks for it and remembers the
pending intent across turns.
"""
from __future__ import annotations

from intents import detect_intent, extract_entities
from speech import ConsoleTTS, SpeechToText, TextInputSTT, TextToSpeech
from tools import book_appointment, check_order_status, faq_answer

BOOKING_SLOTS = ["name", "date", "time"]
SLOT_QUESTIONS = {
    "name": "Sure, I can book that. May I have your name?",
    "date": "Which day would you like the appointment?",
    "time": "What time suits you, for example 3 PM?",
    "order_id": "Please tell me your order number, for example ORD-1001.",
}


class VoiceAgent:
    def __init__(self, stt: SpeechToText | None = None,
                 tts: TextToSpeech | None = None):
        self.stt = stt or TextInputSTT()
        self.tts = tts or ConsoleTTS()
        self.pending_intent: str | None = None
        self.slots: dict = {}
        self.history: list[dict] = []

    # -- public API -------------------------------------------------
    def handle(self, source: str) -> dict:
        """One full turn: transcribe, understand, act, speak."""
        text = self.stt.transcribe(source)
        result = self._respond(text)
        self.tts.speak(result["reply"])
        self.history.append({"user": text, **result})
        return result

    # -- dialogue logic ---------------------------------------------
    def _respond(self, text: str) -> dict:
        intent = detect_intent(text)
        entities = extract_entities(text)

        # Continue a half-finished task first (slot filling).
        if self.pending_intent == "book_appointment":
            self.slots.update({k: v for k, v in entities.items()
                               if k in BOOKING_SLOTS})
            if "name" not in self.slots and intent.name == "unknown":
                # A bare reply like "Sannia" is the name we asked for.
                cleaned = text.strip().strip(".")
                if 1 <= len(cleaned.split()) <= 3:
                    self.slots["name"] = cleaned.title()
            return self._continue_booking(intent.name)

        if self.pending_intent == "check_order":
            if "order_id" in entities:
                self.pending_intent = None
                return self._order_reply(entities["order_id"], intent.name)
            return self._ask("order_id", "check_order")

        if intent.name == "book_appointment":
            self.pending_intent = "book_appointment"
            self.slots = {k: v for k, v in intent.entities.items()
                          if k in BOOKING_SLOTS}
            return self._continue_booking(intent.name)

        if intent.name == "check_order":
            if "order_id" in intent.entities:
                return self._order_reply(intent.entities["order_id"],
                                         intent.name)
            self.pending_intent = "check_order"
            return self._ask("order_id", intent.name)

        if intent.name == "faq":
            tool = faq_answer(text)
            if tool["ok"]:
                return {"intent": "faq", "reply": tool["answer"],
                        "tool_call": {"name": "faq_answer", "result": tool}}
            return {"intent": "faq", "tool_call": None,
                    "reply": "Sorry, I don't have that information yet. "
                             "You can ask about hours, refunds, location, "
                             "payment or discounts."}

        if intent.name == "greeting":
            return {"intent": "greeting", "tool_call": None,
                    "reply": "Hello! I can book an appointment, check your "
                             "order status, or answer questions. "
                             "How can I help?"}

        if intent.name == "goodbye":
            return {"intent": "goodbye", "tool_call": None,
                    "reply": "Thank you for calling NovaTech Support. "
                             "Goodbye!"}

        return {"intent": "unknown", "tool_call": None,
                "reply": "Sorry, I didn't understand. You can ask me to "
                         "book an appointment, check an order, or ask "
                         "about our hours, refunds or location."}

    def _ask(self, slot: str, intent_name: str) -> dict:
        return {"intent": intent_name, "tool_call": None,
                "reply": SLOT_QUESTIONS[slot]}

    def _continue_booking(self, intent_name: str) -> dict:
        for slot in BOOKING_SLOTS:
            if slot not in self.slots:
                return self._ask(slot, "book_appointment")
        tool = book_appointment(self.slots["name"], self.slots["date"],
                                self.slots["time"])
        self.pending_intent = None
        self.slots = {}
        reply = (f"Done, {tool['name']}. Your appointment is booked for "
                 f"{tool['date']} at {tool['time']}. Your confirmation "
                 f"number is {tool['confirmation_id']}.")
        return {"intent": "book_appointment", "reply": reply,
                "tool_call": {"name": "book_appointment", "result": tool}}

    def _order_reply(self, order_id: str, intent_name: str) -> dict:
        tool = check_order_status(order_id)
        if tool["ok"]:
            reply = (f"Order {tool['order_id']} ({tool['item']}) is "
                     f"{tool['status']}, expected {tool['eta']}.")
        else:
            reply = (f"Sorry, I could not find order {tool['order_id']}. "
                     "Please check the number and try again.")
        return {"intent": "check_order", "reply": reply,
                "tool_call": {"name": "check_order_status", "result": tool}}
