import math
from pathlib import Path
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from PIL import Image, ImageOps

REPO = "Thermostatic/community-forensics-frontier-detector-2026-08"
print(Path(hf_hub_download(REPO, "config.json")).read_text())
session = ort.InferenceSession(hf_hub_download(REPO, "community_forensics_frontier_fp16.onnx"),
                               providers=["CPUExecutionProvider"])
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

def logit(path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    scale = 440 / min(im.size)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.BILINEAR)
    left, top = (im.width - 384) // 2, (im.height - 384) // 2
    x = np.asarray(im.crop((left, top, left + 384, top + 384)), dtype=np.float32) / 255
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None]
    out = session.run(None, {session.get_inputs()[0].name: x})[0]
    return float(np.ravel(out)[0])

for kind in ["ai", "real"]:
    total = called_ai = 0
    for path in sorted((Path(__file__).parent / "test_images" / kind).iterdir()):
        try:
            z = logit(path)
        except Exception as error:
            print("Skipped:", path.name, type(error).__name__)
            continue
        is_ai = z >= 1.359375          # the author's published cut-off
        total += 1
        called_ai += is_ai
        score = 1 / (1 + math.exp(-(z - 0.7403357915937764)))
        print(f"{kind:5} {'AI  ' if is_ai else 'real'} {score:.2f}  {path.name[:40]}")
    print(f"--> {kind}: {called_ai} of {total} called AI\n")