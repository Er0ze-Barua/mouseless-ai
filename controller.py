import pyautogui
import os
import time
import psutil
import threading
import webbrowser


_guide_server_started = False

def _start_guide_server():
    
    global _guide_server_started
    if _guide_server_started:
        return
    _guide_server_started = True

    def run():
        import http.server
        import socketserver

        serve_dir = os.path.dirname(os.path.abspath(__file__))

        class QuietHandler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=serve_dir, **kwargs)

            def log_message(self, format, *args):
                pass  
        try:
            with socketserver.TCPServer(("127.0.0.1", 5713), QuietHandler) as httpd:
                print("[Guide Server] Running at http://localhost:5713")
                httpd.serve_forever()
        except OSError:
            print("[Guide Server] Port 5713 already in use, skipping.")

    t = threading.Thread(target=run, daemon=True)
    t.start()
    time.sleep(0.5)



BLACKLIST = {
    "explorer.exe",
    "system",
    "idle",
    "wininit.exe",
    "csrss.exe",
    "services.exe",
    "lsass.exe",
    "smss.exe",
    "winlogon.exe",
    "svchost.exe",
    "python.exe",
    "python3.exe",
    "pythonw.exe",
    "obs64.exe",
    "obs32.exe",
    "dwm.exe",
    "taskmgr.exe",
}



def get_foreground_process():
   
    try:
        import win32gui
        import win32process

        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            print("[Kill] No foreground window found.")
            return None, None

        window_title = win32gui.GetWindowText(hwnd)
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        proc = psutil.Process(pid)
        name = proc.name().lower()

        print(f"[Kill] Target: '{window_title}' → {name} (PID {pid})")

        if name in BLACKLIST:
            print(f"[Kill] BLOCKED — {name} is on the safety blacklist.")
            return None, None

        try:
            user = proc.username().lower()
            if "nt authority" in user or "system" in user:
                print(f"[Kill] BLOCKED — {name} is a system-level process.")
                return None, None
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            pass

        display = window_title if window_title else name
        if len(display) > 40:
            display = display[:37] + "..."

        return proc, display

    except ImportError:
        print("[Kill] win32gui not available. Install pywin32.")
        return None, None
    except Exception as e:
        print(f"[Kill] Error identifying process: {e}")
        return None, None


def terminate_process(proc):
    
    try:
        name = proc.name()
        proc.terminate()
        time.sleep(1.5)
        if proc.is_running():
            print(f"[Kill] {name} did not close gracefully — force killing.")
            proc.kill()
        print(f"[Kill] Successfully terminated {name}.")
        return True
    except psutil.NoSuchProcess:
        print("[Kill] Process already closed.")
        return True
    except Exception as e:
        print(f"[Kill] Termination failed: {e}")
        return False




def execute(command, gesture_controller=None):
    """
    Execute a voice command.

    Parameters
    ----------
    command : str
        One of: screenshot, guide, kill, focus_on, focus_off, none
    gesture_controller : GestureController | None
        Reference to the main controller, needed for kill confirmation overlay.

    Returns
    -------
    str  — status string consumed by gesture.py
    """

    if command == "screenshot":
        filename = f"screenshot_{int(time.time())}.png"
        pyautogui.screenshot(filename)
        print(f"[Controller] Screenshot saved: {filename}")
        return "SUCCESS"

    elif command == "guide":
        _start_guide_server()
        webbrowser.open("http://localhost:5713/index.html")
        print("[Controller] Guide opened in browser.")
        return "SHOW_GUIDE"

    elif command == "focus_on":
        print("[Controller] Focus Mode ON")
        return "FOCUS_ON"

    elif command == "focus_off":
        print("[Controller] Focus Mode OFF")
        return "FOCUS_OFF"

    elif command == "kill":
        proc, display_name = get_foreground_process()

        if proc is None:
            print("[Controller] Kill aborted — no valid target.")
            if gesture_controller:
                gesture_controller.set_overlay_message(
                    "CLOSE: No valid target found", color=(100, 100, 255), duration=3
                )
            return "KILL_BLOCKED"

        if gesture_controller:
            gesture_controller.set_overlay_message(
                f"Say YES to close: {display_name}  (say yes/yeah/yep)", color=(0, 80, 255), duration=8
            )

        # Small delay so overlay is visible before mic thread opens
        from voice import listen_for_confirmation
        confirmed = listen_for_confirmation(timeout=6)

        if confirmed:
            success = terminate_process(proc)
            if gesture_controller:
                msg = f"Closed: {display_name}" if success else "Close FAILED"
                color = (0, 200, 80) if success else (0, 0, 255)
                gesture_controller.set_overlay_message(msg, color=color, duration=3)
            return "KILL_DONE" if success else "KILL_FAILED"
        else:
            print("[Controller] Kill cancelled — no confirmation.")
            if gesture_controller:
                gesture_controller.set_overlay_message("Close CANCELLED", color=(180, 180, 0), duration=3)
            return "KILL_CANCELLED"

    else:
        print(f"[Controller] Unknown command: {command}")
        return "NONE"
