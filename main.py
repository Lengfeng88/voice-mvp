import time
from asr import record_audio, transcribe
from intent import process_utterance
from actions import execute
from tts import speak

def run_voice_assistant():
    print("Voice MVP ready. Press Enter to speak, Ctrl+C to quit.\n")

    conversation_history = []

    while True:
        try:
            input("[ Press Enter to speak ]")
        except KeyboardInterrupt:
            print("\nGoodbye.")
            break

        # ── Layer 1: ASR ──────────────────────────────────
        audio = record_audio(duration=5.0)
        result = transcribe(audio)
        transcript = result["text"].strip()

        if not transcript:
            speak("I didn't hear anything. Please try again.")
            continue

        print(f"\nYou said: {transcript}")

        # ── Layer 2: Intent ───────────────────────────────
        state = process_utterance(transcript, conversation_history)

        if state["clarification_needed"]:
            question = state["clarification_question"] or "Could you clarify?"
            print(f"Assistant: {question}")
            speak(question)
            # append current turn to history but defer execution.
            conversation_history.append({"role": "user",      "content": transcript})
            conversation_history.append({"role": "assistant", "content": question})
            continue

        print(f"Intent: {state['intent']}  Slots: {state['slots']}")

        # ── Layer 3: Execute ──────────────────────────────
        if state["action"]:
            state["action"]["params"]["transcript"] = transcript
        response_text = execute(state["action"])
        print(f"Assistant: {response_text}\n")

        # ── Layer 4: TTS ──────────────────────────────────
        speak(response_text)

        # ── update dialogue history ──────────────────────────────────
        conversation_history.append({"role": "user",      "content": transcript})
        conversation_history.append({"role": "assistant", "content": response_text})

        # keep only last 10 turns
        if len(conversation_history) > 20:
            conversation_history = conversation_history[-20:]


if __name__ == "__main__":
    run_voice_assistant()