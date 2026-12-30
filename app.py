import io
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image
from detector import predict
from detector import predict, heatmap

app = FastAPI(title="AI Image Detector")

MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 60_000_000
ALLOWED = {"JPEG", "MPO", "PNG", "WEBP"}   # MPO is used by some phone cameras


@app.post("/predict")
def predict_image(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 25 MB.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ALLOWED:
                raise HTTPException(415, "Please upload a JPG, PNG or WEBP image.")
            if image.width * image.height > MAX_PIXELS:
                raise HTTPException(413, "The image has too many pixels.")
            image.load()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "This file could not be read as an image.")

    result, score = predict(data)
    return {"result": result, "score": round(score, 4),
            "note": "This is an estimate, not proof.", "heatmap": heatmap(data)}

from pathlib import Path
from fastapi.responses import FileResponse
from detector import CONFIG


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "index.html")


@app.get("/config")
def config():
    return {"t_real": CONFIG["t_real"], "t_ai": CONFIG["t_ai"]}