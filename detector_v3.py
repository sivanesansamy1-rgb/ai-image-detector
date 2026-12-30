import hashlib, json, sys, tempfile, zipfile
from pathlib import Path
import pandas as pd
import torch
from torchvision.models import resnet50

MODEL_DIR = Path(__file__).parent / "model"
sys.path.insert(0, str(MODEL_DIR))
from preprocessing import DetectorDataset

CONFIG = json.loads((MODEL_DIR / "model_config.json").read_text())


class Normalized(torch.nn.Module):
    def __init__(self, backbone):
        super().__init__()
        self.backbone = backbone
        self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def forward(self, x):
        return self.backbone((x - self.mean) / self.std)


net = resnet50()
net.fc = torch.nn.Linear(net.fc.in_features, 1)
MODEL = Normalized(net)
MODEL.load_state_dict(torch.load(MODEL_DIR / "model_state.pt", map_location="cpu", weights_only=True))
MODEL.eval()


def predict(data):
    """Takes the bytes of an image file and returns (result, score)."""
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(Path(folder) / "one.zip", "w") as z:
            z.writestr("image", data)
        frame = pd.DataFrame([{"shard_zip": "one.zip", "member": "image", "label": 0,
                               "split": "val", "sha256": hashlib.sha256(data).hexdigest()}])
        dataset = DetectorDataset(frame, folder, CONFIG["preprocessing"], training=False)
        try:
            image = dataset[0][0]
        finally:
            for archive in dataset._archives.values():
                archive.close()

    with torch.no_grad():
        logit = MODEL(image.unsqueeze(0)).double()
    score = torch.sigmoid(logit / CONFIG["temperature"]).item()

    if score >= CONFIG["t_ai"]:
        return "AI-GENERATED", score
    if score < CONFIG["t_real"]:
        return "REAL", score
    return "UNCERTAIN", score


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else MODEL_DIR / "sample_image"
    result, score = predict(path.read_bytes())
    print("Result:", result, "| score:", round(score, 4))
    if len(sys.argv) == 1:
        print("Colab score:", round(CONFIG["sample_expected_score"], 4))


def heatmap(data):
    """Grad-CAM picture of the area the model looked at."""
    import base64, io
    from PIL import Image

    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(Path(folder) / "one.zip", "w") as z:
            z.writestr("image", data)
        frame = pd.DataFrame([{"shard_zip": "one.zip", "member": "image", "label": 0,
                               "split": "val", "sha256": hashlib.sha256(data).hexdigest()}])
        dataset = DetectorDataset(frame, folder, CONFIG["preprocessing"], training=False)
        try:
            image = dataset[0][0].unsqueeze(0)
        finally:
            for archive in dataset._archives.values():
                archive.close()

    b = MODEL.backbone
    x = (image - MODEL.mean) / MODEL.std
    x = b.maxpool(b.relu(b.bn1(b.conv1(x))))
    x = b.layer4(b.layer3(b.layer2(b.layer1(x))))
    logit = b.fc(torch.flatten(b.avgpool(x), 1))
    grads = torch.autograd.grad(logit.sum(), x)[0]

    cam = torch.relu((grads.mean((2, 3), keepdim=True) * x).sum(1, keepdim=True))
    cam = torch.nn.functional.interpolate(cam, size=image.shape[-2:], mode="bilinear")
    cam = (cam / (cam.max() + 1e-8)).detach()
    red = torch.tensor([1.0, 0.0, 0.0]).view(1, 3, 1, 1)
    mixed = image * (1 - 0.6 * cam) + red * 0.6 * cam

    pixels = (mixed[0].permute(1, 2, 0).clamp(0, 1) * 255).byte().numpy()
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()