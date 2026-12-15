import threading
import time
from datetime import datetime

def _send_notification_worker(message):
    time.sleep(2)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] ФОНОВОЕ УВЕДОМЛЕНИЕ: {message}", flush=True)

def send_notification_async(message):
    thread = threading.Thread(target=_send_notification_worker, args=(message,), daemon=True)
    thread.start()