# AI Voice Agent

A voice-assistant pipeline for a customer-support line ("NovaTech Support"):
speech-to-text → intent detection → dialogue manager with slot filling →
tool calling → text-to-speech. It books appointments, checks order status,
and answers FAQs from a small knowledge base.

The demo and tests run **fully offline with no API key** (typed text stands
in for recognised speech, replies are printed as spoken text). Real voice
plugs in through the same interfaces using OpenAI Whisper (STT) and OpenAI
TTS when `OPENAI_API_KEY` is set.

## Architecture

```
Caller speech
    |
    v
[Speech-to-Text]   speech.py   TextInputSTT (offline) | WhisperSTT (OpenAI)
    |
    v
[Intent Detection] intents.py  keyword scoring + entity extraction
    |                          (order id, date, time, name)
    v
[Dialogue Manager] agent.py    slot filling across turns
    |                          (asks for missing name/date/time/order id)
    v
[Tool Calling]     tools.py    book_appointment | check_order_status
    |                          faq_answer (knowledge-base search)
    v
[Text-to-Speech]   speech.py   ConsoleTTS (offline) | OpenAITTS (OpenAI)
    |
    v
Spoken reply
```

## Features

- **Intent detection** for booking, order status, FAQ, greeting, goodbye,
  with task intents taking priority over greetings in the same sentence.
- **Entity extraction**: order IDs (`ORD-1001`), days, times (`3 PM`),
  and names (`my name is ...`) via regex.
- **Multi-turn slot filling**: the agent asks for missing details one at a
  time and remembers the pending task between turns; a complete request in
  one sentence books immediately.
- **Tool calling** with structured results: appointment booking with a
  confirmation ID, order lookup, and keyword search over an FAQ
  knowledge base.
- **Swappable speech layer**: offline text mode by default; Whisper + OpenAI
  TTS activate only when `OPENAI_API_KEY` is present. No key is hardcoded.

## Tech stack

- Python 3.10+ (standard library only for offline mode)
- Optional: `openai` package for Whisper STT / TTS
- `unittest` for tests

## How to run

```bash
python demo.py                              # scripted offline conversation
python -m unittest discover -s tests -v     # 12 unit tests
```

Optional real-voice mode:

```bash
pip install openai
export OPENAI_API_KEY=your_key_here   # see .env.example
```

Then construct the agent with `make_speech(online=True)` from `speech.py`;
`WhisperSTT.transcribe()` takes an audio file path and `OpenAITTS.speak()`
writes `reply.mp3`. The dialogue, intent, and tool layers are unchanged.

## Example conversation (real demo output)

```
Caller: Hello
Agent (voice): Hello! I can book an appointment, check your order status, or answer questions. How can I help?
  [intent=greeting]

Caller: I want to book an appointment
Agent (voice): Sure, I can book that. May I have your name?
  [intent=book_appointment]

Caller: My name is Sannia
Agent (voice): Which day would you like the appointment?
  [intent=book_appointment]

Caller: Tomorrow
Agent (voice): What time suits you, for example 3 PM?
  [intent=book_appointment]

Caller: 3 PM
Agent (voice): Done, Sannia. Your appointment is booked for Tomorrow at 3:00 PM. Your confirmation number is APT-EBE9E2.
  [intent=book_appointment]  [tool=book_appointment -> {...}]

Caller: What is the status of my order ORD-1001?
Agent (voice): Order ORD-1001 (Wireless Mouse) is shipped, expected tomorrow.
  [intent=check_order]  [tool=check_order_status -> {...}]

Caller: What are your opening hours?
Agent (voice): We are open Monday to Saturday, 9 AM to 9 PM.
  [intent=faq]  [tool=faq_answer -> {...}]

Caller: Thank you, goodbye
Agent (voice): Thank you for calling NovaTech Support. Goodbye!
  [intent=goodbye]
```

## Tests

12 unit tests cover intent detection, entity extraction, the three tools,
the full booking flow with slot filling, one-sentence booking, the order
flow, and the offline speech defaults. Verified run:

```
Ran 12 tests in 0.002s
OK
```

## Project structure

```
ai-voice-agent/
├── agent.py               # VoiceAgent + dialogue manager (slot filling)
├── intents.py             # intent detection + entity extraction
├── tools.py               # book_appointment, check_order_status, faq_answer
├── speech.py              # STT/TTS abstractions (offline + OpenAI)
├── demo.py                # scripted offline conversation
├── ai_voice_agent.ipynb   # Colab notebook, self-contained, no API key
├── tests/
│   └── test_agent.py      # 12 unit tests
├── requirements.txt
├── .env.example
└── README.md
```

## Future work

- LLM-based intent classification and entity extraction behind the same
  `detect_intent()` interface for messier real speech.
- Streaming STT/TTS and barge-in (caller interrupting the agent).
- Real backends for bookings/orders (database + REST APIs) instead of
  in-memory sample data.
- Urdu/Roman-Urdu intent keywords for local callers.
- Call logging and evaluation of intent accuracy on recorded transcripts.
