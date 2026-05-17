import speech_recognition as sr
import ollama
import time

def listen_once(phrase_time_limit=4):
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("[Voice] Listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, phrase_time_limit=phrase_time_limit)
            text = recognizer.recognize_google(audio)
            print(f"[Voice] Heard: {text}")
            return text.lower()
        except sr.UnknownValueError:
            print("[Voice] Could not understand audio.")
            return ""
        except sr.RequestError as e:
            print(f"[Voice] Google STT error: {e}")
            return ""
        except Exception as e:
            print(f"[Voice] Unexpected error: {e}")
            return ""


def keyword_override(text):
    
    if not text:
        return None

    if any(k in text for k in ["screenshot", "screen shot", "capture screen", "take a screenshot"]):
        return "screenshot"

    if any(k in text for k in ["show guide", "guide", "help", "cheat sheet", "gestures"]):
        return "guide"

    if any(k in text for k in ["deactivate focus", "focus off", "unlock gestures", "disable focus", "stop focus", "deactivate"]):
        return "focus_off"

    if any(k in text for k in ["activate focus", "focus mode", "focus on", "lock gestures", "start focus"]):
        return "focus_on"

    if any(k in text for k in ["kill this", "kill app", "close app", "close this", "exit app",
                                 "terminate", "shut app", "close window", "kill window"]):
        return "kill"

    return None


def classify_with_llm(text):
    
    if not text:
        return "none"
    try:
        response = ollama.chat(
            model="phi3:mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a strict voice command classifier. "
                        "Reply with EXACTLY ONE word from this list and nothing else: "
                        "screenshot, guide, kill, focus_on, focus_off, none. "
                        "Do not add punctuation, explanations, or any other text."
                    )
                },
                {"role": "user", "content": text}
            ]
        )
        output = response["message"]["content"].strip().lower()
        print(f"[LLM] Raw output: '{output}'")

        allowed = ["screenshot", "guide", "kill", "focus_on", "focus_off"]
        for cmd in allowed:
            if cmd in output:
                return cmd

    except Exception as e:
        print(f"[LLM] Error: {e}")

    return "none"


def process_voice():
    """Main voice pipeline: listen → keyword check → LLM fallback."""
    text = listen_once()
    if not text:
        return "none"

    cmd = keyword_override(text)
    if cmd:
        print(f"[Voice] Keyword match: {cmd}")
        return cmd

    print("[Voice] No keyword match, falling back to LLM...")
    cmd = classify_with_llm(text)
    print(f"[Voice] LLM classified: {cmd}")
    return cmd


def listen_for_confirmation(timeout=6):
    
    time.sleep(1)  
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("[Voice] Confirmation listening...")
        try:
            audio = recognizer.listen(source, phrase_time_limit=timeout, timeout=timeout)
            text = recognizer.recognize_google(audio).lower()
            print(f"[Voice] Confirmation heard: '{text}'")
            return any(w in text for w in ["yes", "yeah", "yep", "yup", "confirm", "do it", "sure"])
        except sr.WaitTimeoutError:
            print("[Voice] Confirmation timed out.")
            return False
        except sr.UnknownValueError:
            print("[Voice] Could not understand confirmation.")
            return False
        except Exception as e:
            print(f"[Voice] Confirmation error: {e}")
            return False
