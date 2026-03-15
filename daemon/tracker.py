import time
import requests
import subprocess
from datetime import datetime

API_URL = "http://localhost:8000/ingest"

def get_active_window_info():
    """Uses Linux xdotool to grab the active window and process name."""
    try:
        # Get active window ID
        window_id = subprocess.check_output(["xdotool", "getactivewindow"]).decode("utf-8").strip()
        # Get window title
        window_title = subprocess.check_output(["xdotool", "getwindowname", window_id]).decode("utf-8").strip()
        # Get process ID
        pid = subprocess.check_output(["xdotool", "getwindowpid", window_id]).decode("utf-8").strip()
        # Get human-readable process name
        process_name = subprocess.check_output(["ps", "-p", pid, "-o", "comm="]).decode("utf-8").strip()
        
        return process_name, window_title
    except Exception:
        return "Desktop/System", "Workspace"

def send_event(process, window_title, duration):
    payload = {
        "timestamp": datetime.now().isoformat(),
        "process": process,
        "window_title": window_title,
        "event_type": "window_session",
        "duration_seconds": duration
    }
    try:
        requests.post(API_URL, json=payload)
        print(f"[TRACKER] Logged: {process} | {window_title} ({duration}s)")
    except Exception as e:
        print(f"[!] Failed to send event to API: {e}")

if __name__ == "__main__":
    print("Starting Linux OS Tracker Daemon...")
    current_process, current_title = get_active_window_info()
    session_start_time = time.time()
    
    while True:
        time.sleep(2)
        new_process, new_title = get_active_window_info()
        
        if new_title != current_title:
            duration = int(time.time() - session_start_time)
            if duration > 2:
                send_event(current_process, current_title, duration)
            current_process = new_process
            current_title = new_title
            session_start_time = time.time()