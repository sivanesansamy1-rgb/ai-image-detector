from pathlib import Path
import torch
from PIL import Image, ImageOps
from transformers import ViTForImageClassification, ViTImageProcessor

NAME = "buildborderless/CommunityForensics-DeepfakeDet-ViT"
model = ViTForImageClassification.from_pretrained(NAME).eval()
processor = ViTImageProcessor.from_pretrained(NAME)

for kind in ["ai", "real"]:
    total = called_ai = 0
    for path in sorted((Path(__file__).parent / "test_images" / kind).iterdir()):
        try:
            image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except Exception:
            print("Skipped:", path.name)
            continue
        with torch.no_grad():
            score = torch.sigmoid(model(**processor(image, return_tensors="pt")).logits).item()
        total += 1
        called_ai += score >= 0.5
        print(f"{kind:5} {score:.2f}  {path.name[:40]}")
    print(f"--> {kind}: {called_ai} of {total} called AI\n")