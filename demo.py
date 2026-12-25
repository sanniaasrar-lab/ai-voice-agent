"""Offline demo: a scripted voice conversation, no API key needed.

Run:  python demo.py
Typed lines stand in for recognised speech; replies are printed as
spoken text. Swap in WhisperSTT/OpenAITTS (speech.py) for real voice.
"""
from agent import VoiceAgent

SCRIPT = [
    "Hello",
    "I want to book an appointment",
    "My name is Sannia",
    "Tomorrow",
    "3 PM",
    "What is the status of my order ORD-1001?",
    "What are your opening hours?",
    "Do you offer any discount?",
    "Thank you, goodbye",
]


def main() -> None:
    agent = VoiceAgent()
    print("=== AI Voice Agent demo (offline, NovaTech Support) ===\n")
    for line in SCRIPT:
        print(f"Caller: {line}")
        result = agent.handle(line)
        print(f"  [intent={result['intent']}]", end="")
        if result["tool_call"]:
            print(f"  [tool={result['tool_call']['name']} -> "
                  f"{result['tool_call']['result']}]", end="")
        print("\n")


if __name__ == "__main__":
    main()
