import csv
from pathlib import Path
import detector, detector_v3

here = Path(__file__).parent
rows = []
for name, module in [("public model", detector), ("my version 3", detector_v3)]:
    print("\n=====", name)
    for kind in ["ai", "real"]:
        counts = {"REAL": 0, "UNCERTAIN": 0, "AI-GENERATED": 0}
        for path in sorted((here / "test_final" / kind).iterdir()):
            try:
                result, score = module.predict(path.read_bytes())
            except Exception:
                print("Skipped:", path.name)
                continue
            counts[result] += 1
            rows.append([name, kind, path.name, result, round(score, 3)])
        print(kind, counts)

with open(here / "final_results.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([["model", "truth", "file", "result", "score"]] + rows)