from pathlib import Path
import torch
import detector

def load(folder):
    net = detector.resnet50()
    net.fc = torch.nn.Linear(net.fc.in_features, 1)
    model = detector.Normalized(net)
    model.load_state_dict(torch.load(folder / "model_state.pt", map_location="cpu", weights_only=True))
    config = detector.json.loads((folder / "model_config.json").read_text())
    return model.eval(), config

here = Path(__file__).parent
for version, folder in [("v2", "model_v2"), ("v3", "model")]:
    detector.MODEL, detector.CONFIG = load(here / folder)
    print("\n=====", version, detector.CONFIG["version"])
    for kind in ["ai", "real"]:
        counts = {"REAL": 0, "UNCERTAIN": 0, "AI-GENERATED": 0}
        for path in sorted((here / "test_images" / kind).iterdir()):
            try:
                result, score = detector.predict(path.read_bytes())
            except Exception:
                print("Skipped:", path.name)
                continue
            counts[result] += 1
            print(f"{kind:5} {result:13} {score:.2f}  {path.name}")
        print(kind, counts)