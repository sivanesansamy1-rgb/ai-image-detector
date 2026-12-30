# How to Run the AI Image Detector

Follow these steps to start the AI Image Detector locally and expose it over HTTPS so it can be opened in Chrome from any device.

---

## First-Time Setup (Only Needed Once)

1. **Install Python dependencies** (inside `c:\ai_detector`):
   ```powershell
   python -m venv venv
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   *(Make sure the `model` folder is present in `c:\ai_detector`.)*

2. **Install and configure `ngrok`** (for public access from any device):
   ```powershell
   winget install --id Ngrok.Ngrok -e
   ```
   Close and reopen PowerShell, update `ngrok` if needed, and add your authtoken from [dashboard.ngrok.com](https://dashboard.ngrok.com):
   ```powershell
   ngrok update
   ngrok config add-authtoken YOUR_NGROK_AUTHTOKEN
   ```

---

## Every Time You Start the Website

You need **two PowerShell windows** running at the same time.

### Step 1: Start the AI Image Detector (PowerShell Window 1)
```powershell
cd c:\ai_detector
.\venv\Scripts\python.exe run.py
```
Wait until you see:
`Uvicorn running on http://127.0.0.1:8000`

*(Leave this window open.)*

### Step 2: Start the Public Domain Tunnel (PowerShell Window 2)
```powershell
ngrok http --domain=magnitude-uniformly-collage.ngrok-free.dev 8000
```
Wait until you see:
`Session Status   online`

*(Leave this window open too.)*

### Step 3: Open the Website in Chrome (Any Device)
- **From any phone, tablet, or laptop:** Open Chrome and go to:
  `https://magnitude-uniformly-collage.ngrok-free.dev`
  *(Click **Visit Site** if Ngrok shows its one-time preview screen.)*
- **On this PC only (without Ngrok):** Open `http://127.0.0.1:8000` in Chrome.

---

## How to Stop the Website

Press **`Ctrl + C`** in both PowerShell windows (or close both windows).

---

## Common Issues

- **`ModuleNotFoundError: No module named 'fastapi'`**: Use `.\venv\Scripts\python.exe run.py` instead of `python run.py`.
- **`WinError 10048` (port 8000 already in use)**: `run.py` is already running in another PowerShell window. Do not start it twice.
- **`ERR_NGROK_3200` (endpoint is offline)**: Make sure `ngrok http --domain=magnitude-uniformly-collage.ngrok-free.dev 8000` is running in Window 2 and check the exact URL spelling (`collage`, not `college`).
- **`ERR_NGROK_121` (agent version too old)**: Run `ngrok update` in PowerShell.
