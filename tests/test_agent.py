"""Unit tests. Run from project root:  python -m unittest discover -s tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import VoiceAgent
from intents import detect_intent, extract_entities
from speech import ConsoleTTS, TextInputSTT, make_speech
from tools import book_appointment, check_order_status, faq_answer


class QuietTTS(ConsoleTTS):
    def speak(self, text):
        return "quiet"


def fresh_agent():
    return VoiceAgent(stt=TextInputSTT(), tts=QuietTTS())


class TestIntents(unittest.TestCase):
    def test_booking_intent(self):
        self.assertEqual(detect_intent("I want to book an appointment").name,
                         "book_appointment")

    def test_task_intent_beats_greeting(self):
        self.assertEqual(
            detect_intent("Hello, please check my order delivery").name,
            "check_order")

    def test_unknown_intent(self):
        self.assertEqual(detect_intent("banana banana").name, "unknown")

    def test_entity_extraction(self):
        e = extract_entities("My name is Sannia, order ORD-1001, tomorrow 3 PM")
        self.assertEqual(e["order_id"], "ORD-1001")
        self.assertEqual(e["date"], "Tomorrow")
        self.assertEqual(e["time"], "3:00 PM")
        self.assertEqual(e["name"], "Sannia")


class TestTools(unittest.TestCase):
    def test_book_appointment_confirmation(self):
        r = book_appointment("Sannia", "Tomorrow", "3:00 PM")
        self.assertTrue(r["ok"])
        self.assertTrue(r["confirmation_id"].startswith("APT-"))

    def test_order_status_found_and_missing(self):
        self.assertEqual(check_order_status("ORD-1001")["status"], "shipped")
        self.assertFalse(check_order_status("ORD-9999")["ok"])

    def test_faq_answer(self):
        self.assertIn("9 AM", faq_answer("what are your hours?")["answer"])
        self.assertFalse(faq_answer("what is the weather?")["ok"])


class TestDialogue(unittest.TestCase):
    def test_full_booking_flow_with_slot_filling(self):
        agent = fresh_agent()
        self.assertIn("name", agent.handle("Book an appointment")["reply"])
        self.assertIn("day", agent.handle("My name is Sannia")["reply"].lower())
        self.assertIn("time", agent.handle("Tomorrow")["reply"].lower())
        final = agent.handle("3 PM")
        self.assertEqual(final["intent"], "book_appointment")
        self.assertEqual(final["tool_call"]["name"], "book_appointment")
        self.assertIn("APT-", final["reply"])

    def test_booking_in_one_sentence(self):
        agent = fresh_agent()
        r = agent.handle("Book an appointment tomorrow at 3 PM, "
                         "my name is Sannia")
        self.assertIn("booked", r["reply"])

    def test_order_flow_asks_then_answers(self):
        agent = fresh_agent()
        self.assertIn("order number",
                      agent.handle("Where is my order?")["reply"].lower())
        r = agent.handle("ORD-1002")
        self.assertIn("processing", r["reply"])

    def test_greeting_faq_goodbye(self):
        agent = fresh_agent()
        self.assertEqual(agent.handle("Hello")["intent"], "greeting")
        self.assertIn("refund", agent.handle("What is your refund policy?")
                      ["reply"].lower())
        self.assertEqual(agent.handle("Goodbye")["intent"], "goodbye")

    def test_offline_speech_default(self):
        stt, tts = make_speech(online=False)
        self.assertIsInstance(stt, TextInputSTT)
        self.assertIsInstance(tts, ConsoleTTS)


if __name__ == "__main__":
    unittest.main()
