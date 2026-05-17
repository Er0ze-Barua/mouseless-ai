import cv2
import mediapipe as mp
import pyautogui
import math
import time
import threading

from voice import process_voice
from controller import execute


class GestureController:
    def __init__(self):
        self.cap = cv2.VideoCapture(2)

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        self.mp_draw = mp.solutions.drawing_utils

        self.screen_w, self.screen_h = pyautogui.size()

        self.prev_x, self.prev_y = 0, 0
        self.smoothening = 5
        self.frame_reduction = 100

        self.clicking = False
        self.right_clicking = False

        self.prev_hand_y = 0

        self.voice_active = False
        self.voice_processing = False
        self.focus_mode = False

       
        self._overlay_msg = ""
        self._overlay_color = (0, 245, 196)
        self._overlay_until = 0.0
        self._overlay_lock = threading.Lock()


    def set_overlay_message(self, msg, color=(0, 245, 196), duration=3):
       
        with self._overlay_lock:
            self._overlay_msg = msg
            self._overlay_color = color
            self._overlay_until = time.time() + duration

    def _get_overlay(self):
        
        with self._overlay_lock:
            if time.time() < self._overlay_until:
                return self._overlay_msg, self._overlay_color
        return "", None


    def _voice_worker(self):
        
        try:
            cmd = process_voice()
            status = execute(cmd, gesture_controller=self)

            if status == "FOCUS_ON":
                self.focus_mode = True
            elif status == "FOCUS_OFF":
                self.focus_mode = False
            elif status == "SHOW_GUIDE":
                self.set_overlay_message("Guide opened in browser", duration=3)

        except Exception as e:
            print(f"[VoiceWorker] Error: {e}")
        finally:
            self.voice_processing = False
            self.voice_active = False

    def _start_voice_thread(self):
        if self.voice_processing:
            return
        self.voice_processing = True
        self.voice_active = True
        t = threading.Thread(target=self._voice_worker, daemon=True)
        t.start()


    @staticmethod
    def _pinch_dist(lm, a, b, frame_w, frame_h):
        return math.hypot(
            (lm[a].x - lm[b].x) * frame_w,
            (lm[a].y - lm[b].y) * frame_h
        )

    @staticmethod
    def _fingers_folded(lm):
        return (
            lm[8].y  > lm[6].y  and
            lm[12].y > lm[10].y and
            lm[16].y > lm[14].y and
            lm[20].y > lm[18].y
        )


    def run(self):
        while True:
            success, img = self.cap.read()
            if not success:
                continue

            img = cv2.flip(img, 1)
            frame_h, frame_w, _ = img.shape
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb)

            if results.multi_hand_landmarks:
                for hand in results.multi_hand_landmarks:
                    lm = hand.landmark

                    if self._fingers_folded(lm):
                        if not self.voice_active and not self.voice_processing:
                            print("[Gesture] Fist detected → starting voice thread")
                            self._start_voice_thread()
                    else:
                        if not self.voice_processing:
                            self.voice_active = False

                    if self.voice_processing:
                        self.mp_draw.draw_landmarks(img, hand, self.mp_hands.HAND_CONNECTIONS)
                        continue

                    if not self.focus_mode:

                        xmin = self.frame_reduction
                        xmax = frame_w - self.frame_reduction
                        ymin = self.frame_reduction
                        ymax = frame_h - self.frame_reduction

                        cx = max(xmin, min(int(lm[8].x * frame_w), xmax))
                        cy = max(ymin, min(int(lm[8].y * frame_h), ymax))

                        raw_x = (cx - xmin) * self.screen_w  / (xmax - xmin)
                        raw_y = (cy - ymin) * self.screen_h / (ymax - ymin)

                        x = self.prev_x + (raw_x - self.prev_x) / self.smoothening
                        y = self.prev_y + (raw_y - self.prev_y) / self.smoothening

                        pyautogui.moveTo(x, y)
                        self.prev_x, self.prev_y = x, y

                        if self._pinch_dist(lm, 4, 8, frame_w, frame_h) < 40:
                            if not self.clicking:
                                pyautogui.click()
                                self.clicking = True
                        else:
                            self.clicking = False

                        if self._pinch_dist(lm, 4, 12, frame_w, frame_h) < 40:
                            if not self.right_clicking:
                                pyautogui.rightClick()
                                self.right_clicking = True
                        else:
                            self.right_clicking = False

                        index_up  = lm[8].y  < lm[6].y
                        middle_up = lm[12].y < lm[10].y
                        ring_up   = lm[16].y < lm[14].y
                        pinky_down = lm[20].y > lm[18].y

                        if index_up and middle_up and ring_up and pinky_down:
                            delta_y = lm[8].y - self.prev_hand_y
                            if abs(delta_y) > 0.005:
                                pyautogui.scroll(int(delta_y * 800))

                        self.prev_hand_y = lm[8].y

                    self.mp_draw.draw_landmarks(img, hand, self.mp_hands.HAND_CONNECTIONS)


            if self.focus_mode:
                cv2.putText(
                    img, "FOCUS MODE — GESTURES LOCKED",
                    (10, 50), cv2.FONT_HERSHEY_SIMPLEX,
                    0.75, (0, 0, 255), 2
                )

            if self.voice_processing:
                cv2.putText(
                    img, "LISTENING...",
                    (10, frame_h - 60), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 245, 196), 2
                )

            msg, color = self._get_overlay()
            if msg:
                overlay = img.copy()
                cv2.rectangle(overlay, (0, frame_h - 45), (frame_w, frame_h), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.55, img, 0.45, 0, img)
                cv2.putText(
                    img, msg,
                    (10, frame_h - 15), cv2.FONT_HERSHEY_SIMPLEX,
                    0.65, color, 2
                )

            cv2.imshow("Mouseless AI", img)
            if cv2.waitKey(1) & 0xFF == 27:
                break

        self.cap.release()
        cv2.destroyAllWindows()
