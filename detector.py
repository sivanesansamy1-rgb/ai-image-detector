import base64, io, math, sys
from pathlib import Path
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from PIL import Image, ImageOps

# Third-party model (MIT licence), not trained by this project
REPO = "Thermostatic/community-forensics-frontier-detector-2026-08"
SESSION = ort.InferenceSession(hf_hub_download(REPO, "community_forensics_frontier_fp16.onnx"),
                               providers=["CPUExecutionProvider"])
CONFIG = {"t_real": 0.10, "t_ai": 0.65}
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

def crop(data):
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    scale = 440 / min(im.size)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.BILINEAR)
    left, top = (im.width - 384) // 2, (im.height - 384) // 2
    return np.asarray(im.crop((left, top, left + 384, top + 384)), dtype=np.float32) / 255

def logit(pixels):
    x = ((pixels - MEAN) / STD).transpose(2, 0, 1)[None]
    out = SESSION.run(None, {SESSION.get_inputs()[0].name: x})[0]
    return float(np.ravel(out)[0])

def predict(data):
    score = 1 / (1 + math.exp(-(logit(crop(data)) - 0.7403357915937764)))
    if score >= CONFIG["t_ai"]:
        return "AI-GENERATED", score
    if score < CONFIG["t_real"]:
        return "REAL", score
    return "UNCERTAIN", score

def heatmap(data):
    """Hides one square at a time and measures how much the AI score drops."""
    pixels = crop(data)
    base, drop = logit(pixels), np.zeros((6, 6), dtype=np.float32)
    for r in range(6):
        for c in range(6):
            hidden = pixels.copy()
            hidden[r * 64:(r + 1) * 64, c * 64:(c + 1) * 64] = MEAN
            drop[r, c] = max(base - logit(hidden), 0)
    drop /= drop.max() + 1e-8
    cam = np.asarray(Image.fromarray((drop * 255).astype(np.uint8)).resize(
        (384, 384), Image.BILINEAR), dtype=np.float32)[..., None] / 255
    mixed = pixels * (1 - 0.6 * cam) + np.array([1, 0, 0], dtype=np.float32) * 0.6 * cam
    buffer = io.BytesIO()
    Image.fromarray((mixed * 255).astype(np.uint8)).save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()

if __name__ == "__main__":
    print(*predict(Path(sys.argv[1]).read_bytes()))