from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import json
import torch
import numpy as np

from src.hybrid_model import HybridCNNViT
from src.analytics import generate_analytics, REPORT_PATH


# --------------------------------------------------
# 1. INITIALIZE FASTAPI
# --------------------------------------------------

app = FastAPI(
    title="TerraSpectra API",
    description="Hyperspectral Crop Disease Forecasting API",
    version="1.0.0"
)


# --------------------------------------------------
# 2. CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# 3. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "models" / "hybrid_cnn_vit.pth"

CUBE_PATH = (
    BASE_DIR / "data" / "processed"
    / "synthetic_hyperspectral_cube.npy"
)

PREDICTION_PATH = (
    BASE_DIR / "data" / "processed"
    / "hybrid_prediction_map.npy"
)


# --------------------------------------------------
# 4. DEVICE CONFIGURATION AND MODEL LOADING
# --------------------------------------------------

device = torch.device("cpu")

model = None

if MODEL_PATH.exists():

    model = HybridCNNViT().to(device)

    model.load_state_dict(
        torch.load(MODEL_PATH, map_location=device)
    )

    model.eval()


# --------------------------------------------------
# 5. HOME ENDPOINT
# GET /
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "project": "TerraSpectra",
        "description": "Hyperspectral Crop Disease Forecasting",
        "status": "Running"
    }


# --------------------------------------------------
# 6. HEALTH ENDPOINT
# GET /health
# --------------------------------------------------

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "device": str(device)
    }


# --------------------------------------------------
# 7. ANALYTICS ENDPOINT
# GET /analytics
# --------------------------------------------------

@app.get("/analytics")
def analytics():

    try:

        generate_analytics()

        with open(
            REPORT_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# --------------------------------------------------
# 8. SAMPLE PATCH PREDICTION
# POST /predict
# --------------------------------------------------

@app.post("/predict")
def predict():

    if model is None:

        raise HTTPException(
            status_code=503,
            detail="Trained model not found."
        )

    if not CUBE_PATH.exists():

        raise HTTPException(
            status_code=404,
            detail="Hyperspectral dataset not found."
        )

    cube = np.load(CUBE_PATH).astype(np.float32)

    patch = cube[42:58, 42:58, :]

    if patch.shape != (16, 16, 220):

        raise HTTPException(
            status_code=400,
            detail="Invalid hyperspectral patch dimensions."
        )

    tensor = torch.from_numpy(
        patch.transpose(2, 0, 1)
    ).unsqueeze(0).unsqueeze(0)

    tensor = tensor.to(device)

    with torch.no_grad():

        output = model(tensor)

        probabilities = torch.softmax(output, dim=1)

        predicted_class = int(
            torch.argmax(probabilities, dim=1).item()
        )

    return {
        "predicted_class": predicted_class,
        "classification": (
            "Stressed/Diseased"
            if predicted_class == 1
            else "Healthy"
        ),
        "confidence": round(
            float(probabilities[0, predicted_class]) * 100,
            2
        )
    }


# --------------------------------------------------
# 9. TILE PREDICTION
# POST /tile-predict
# --------------------------------------------------

@app.post("/tile-predict")
def tile_predict():

    if model is None:

        raise HTTPException(
            status_code=503,
            detail="Trained model not loaded."
        )

    if not CUBE_PATH.exists():

        raise HTTPException(
            status_code=404,
            detail="Hyperspectral cube not found."
        )

    cube = np.load(CUBE_PATH).astype(np.float32)

    height, width, bands = cube.shape

    if bands != 220:

        raise HTTPException(
            status_code=400,
            detail="Expected 220 spectral bands."
        )

    tile_size = 16

    prediction_map = np.zeros(
        (height, width),
        dtype=np.uint8
    )

    tile_results = []

    model.eval()

    with torch.no_grad():

        for row in range(0, height, tile_size):

            for col in range(0, width, tile_size):

                tile = cube[
                    row:row + tile_size,
                    col:col + tile_size,
                    :
                ]

                actual_height, actual_width, _ = tile.shape

                padded_tile = np.zeros(
                    (tile_size, tile_size, bands),
                    dtype=np.float32
                )

                padded_tile[
                    :actual_height,
                    :actual_width,
                    :
                ] = tile

                tensor = torch.from_numpy(
                    padded_tile.transpose(2, 0, 1)
                ).unsqueeze(0).unsqueeze(0)

                tensor = tensor.to(device)

                output = model(tensor)

                predicted_class = int(
                    torch.argmax(output, dim=1).item()
                )

                prediction_map[
                    row:row + actual_height,
                    col:col + actual_width
                ] = predicted_class

                tile_results.append({
                    "row": row,
                    "column": col,
                    "prediction": predicted_class
                })

    PREDICTION_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    np.save(
        PREDICTION_PATH,
        prediction_map
    )

    healthy_pixels = int(
        np.sum(prediction_map == 0)
    )

    stressed_pixels = int(
        np.sum(prediction_map == 1)
    )

    return {
        "image_dimensions": [height, width],
        "tile_size": tile_size,
        "total_tiles": len(tile_results),
        "healthy_pixels": healthy_pixels,
        "stressed_pixels": stressed_pixels,
        "prediction_map_saved": str(PREDICTION_PATH),
        "prediction_map": prediction_map.tolist(),
        "tile_results": tile_results
    }


# --------------------------------------------------
# 10. HISTORICAL TIMELINE
# GET /timeline
# --------------------------------------------------

@app.get("/timeline")
def crop_health_timeline():

    return {
        "data_type": "Simulated demonstration data",

        "snapshots": [
            {
                "date": "2026-11-01",
                "healthy_percentage": 96.0,
                "stressed_percentage": 4.0
            },
            {
                "date": "2026-11-08",
                "healthy_percentage": 94.0,
                "stressed_percentage": 6.0
            },
            {
                "date": "2026-11-15",
                "healthy_percentage": 92.0,
                "stressed_percentage": 8.0
            },
            {
                "date": "2026-11-22",
                "healthy_percentage": 90.0,
                "stressed_percentage": 10.0
            },
            {
                "date": "2026-11-29",
                "healthy_percentage": 89.91,
                "stressed_percentage": 10.09
            }
        ]
    }