# Mouseless AI

Control your computer without touching a mouse or keyboard. Move the cursor with your index finger, click with pinch gestures, scroll with three fingers, and trigger actions like screenshots or closing apps using voice commands — all in real time through your webcam.

---

## What it does

| Gesture / Command | Action |
|---|---|
| Index finger movement | Moves the cursor |
| Thumb + Index pinch | Left click |
| Thumb + Middle pinch | Right click |
| Three fingers up, move hand | Scroll |
| Fist | Activates voice mode |
| "Screenshot" | Captures and saves screen |
| "Close this" / "Kill app" | Closes the active window (with voice confirmation) |
| "Focus mode" | Locks gestures, disables accidental input |
| "Guide" | Opens gesture cheat sheet in browser |

---

## How it works

The system runs two parallel pipelines:

**Gesture pipeline** — MediaPipe tracks 21 hand landmarks per frame from the webcam feed. PyAutoGUI maps the index fingertip position to screen coordinates with smoothening applied to reduce jitter. Pinch distances between thumb and finger landmarks trigger clicks, and vertical hand movement with three fingers extended drives scrolling.

**Voice pipeline** — A fist gesture triggers a background thread that listens via Google Speech-to-Text. Commands go through a fast keyword matcher first to avoid LLM latency on common phrases. Ambiguous speech falls back to Phi-3 Mini running locally via Ollama for classification. The kill command requires a second voice confirmation before closing any process, with a safety blacklist protecting system processes.

Both pipelines run concurrently — gestures freeze during voice processing to prevent conflicts.

---

## Tech Stack

- **Computer Vision** — OpenCV, MediaPipe
- **System Control** — PyAutoGUI, psutil, pywin32
- **Voice** — SpeechRecognition (Google STT), Ollama (Phi-3 Mini)
- **Language** — Python 3.10

---

## Setup

**Requirements** — Python 3.10, a webcam, Ollama installed with Phi-3 Mini pulled

```bash
# Install dependencies
pip install opencv-python mediapipe pyautogui speechrecognition psutil pywin32 ollama

# Pull the local LLM
ollama pull phi3:mini

# Run
python main.py
```

> By default the app reads from camera index `2` (OBS Virtual Camera). Change `cv2.VideoCapture(2)` to `cv2.VideoCapture(0)` in `gesture.py` to use your default webcam.

Press `ESC` to exit.

---

## Notes

- Voice classification runs fully offline via Phi-3 Mini — no API keys needed
- The kill command will never terminate system processes (explorer, lsass, svchost, etc.)
- Focus mode disables all gesture input, useful when you need to type without accidental cursor movement
