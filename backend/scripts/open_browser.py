"""Open the browser as soon as the server answers (instead of guessing a delay). Used by start_cropscope.bat."""
import sys
import time
import urllib.request
import webbrowser

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8001"
for _ in range(300):
    try:
        urllib.request.urlopen(url + "/api/status", timeout=2)
        webbrowser.open(url)
        break
    except Exception:
        time.sleep(1)
