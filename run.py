import threading
import webbrowser

import uvicorn
from app import app

threading.Timer(2, webbrowser.open, ["http://127.0.0.1:8000"]).start()
uvicorn.run(app, host="127.0.0.1", port=8000)