# AI Image Detector

A web app that checks whether an image is AI-generated. It shows REAL,
UNCERTAIN or AI-GENERATED, with a score, a heatmap and a downloadable report.

## Model used by the app
The app uses a third-party model (MIT licence), not trained by this project:
Thermostatic/community-forensics-frontier-detector-2026-08,
fine-tuned from OwensLab Community Forensics (ViT-S/16, 384 px).

Score 0.65 or higher: AI-GENERATED. Below 0.10: REAL. Otherwise: UNCERTAIN.
The 0.65 limit is the model author's. The 0.10 limit was chosen in this project.

## My experiments
I trained and compared ResNet-50 and DINOv2 models. My version 3 (ResNet-50)
did well on research test sets but struggled with images from newer AI tools.

## Final test
30 new AI images and 30 new real images, collected by me.

| Result | Public model | My version 3 |
|---|---|---|
| AI images called AI | 27/30 | 0/30 |
| AI images called real | 2/30 | 18/30 |
| Real images called real | 24/30 | 16/30 |
| Real images called AI | 3/30 | 4/30 |

## How to run (Windows)
First time only, in a terminal inside the project folder:

    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt

Every time:

    venv\Scripts\python run.py

The website opens at http://127.0.0.1:8000. The first run needs internet
to download the model. Press Ctrl+C to stop.

## Limitations
- Results are estimates, not proof.
- The final test set is small.
- Only the central square of an image is examined.
- The heatmap shows areas that affected the score, not proof of editing.