import json
import numpy as np
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

CUBE_PATH = BASE_DIR / "data" / "processed" / "synthetic_hyperspectral_cube.npy"
MASK_PATH = BASE_DIR / "data" / "processed" / "synthetic_disease_mask.npy"
REPORT_PATH = BASE_DIR / "reports" / "terra_spectra_analytics.json"

# Demo farm area in acres
TOTAL_FARM_ACRES = 3491.14

# Anomaly detection thresholds
Z_SCORE_THRESHOLD = 3
ANOMALY_PIXEL_PERCENTAGE = 1.0


def load_data():
    """Load hyperspectral cube and disease mask."""

    if not CUBE_PATH.exists():
        raise FileNotFoundError(f"Hyperspectral cube not found: {CUBE_PATH}")

    if not MASK_PATH.exists():
        raise FileNotFoundError(f"Disease mask not found: {MASK_PATH}")

    cube = np.load(CUBE_PATH).astype(np.float32)
    mask = np.load(MASK_PATH)

    if cube.ndim != 3:
        raise ValueError("Hyperspectral cube must have shape (height, width, bands).")

    if mask.shape != cube.shape[:2]:
        raise ValueError("Disease mask dimensions must match the cube's height and width.")

    return cube, mask


def calculate_acreage_at_risk(mask):
    """Calculate healthy and stressed acreage."""

    total_pixels = mask.size

    healthy_pixels = int(np.sum(mask == 0))
    stressed_pixels = int(np.sum(mask == 1))

    healthy_percentage = (healthy_pixels / total_pixels) * 100
    stressed_percentage = (stressed_pixels / total_pixels) * 100

    healthy_acres = TOTAL_FARM_ACRES * healthy_pixels / total_pixels
    stressed_acres = TOTAL_FARM_ACRES * stressed_pixels / total_pixels

    return {
        "total_farm_acres": round(TOTAL_FARM_ACRES, 2),
        "total_pixels": int(total_pixels),
        "healthy_pixels": healthy_pixels,
        "stressed_pixels": stressed_pixels,
        "healthy_percentage": round(healthy_percentage, 2),
        "stressed_percentage": round(stressed_percentage, 2),
        "healthy_acres": round(healthy_acres, 2),
        "acreage_at_risk": round(stressed_acres, 2)
    }


def detect_spectral_anomalies(cube):
    """
    Identify spectral bands containing unusually high pixel-level
    deviations from the mean.

    This is statistical anomaly screening, not chemical identification.
    """

    mean = np.mean(cube, axis=(0, 1))
    std = np.std(cube, axis=(0, 1))

    # Avoid division by zero
    std[std == 0] = 1e-8

    z_scores = np.abs((cube - mean) / std)

    outlier_counts = np.sum(
        z_scores > Z_SCORE_THRESHOLD,
        axis=(0, 1)
    )

    total_pixels = cube.shape[0] * cube.shape[1]

    outlier_percentages = (
        outlier_counts / total_pixels
    ) * 100

    anomaly_bands = np.where(
        outlier_percentages > ANOMALY_PIXEL_PERCENTAGE
    )[0]

    return {
        "total_spectral_bands": int(cube.shape[2]),
        "anomalous_band_count": int(len(anomaly_bands)),
        "anomalous_bands": anomaly_bands.tolist(),
        "outlier_percentages": {
            str(int(band)): round(
                float(outlier_percentages[band]), 2
            )
            for band in anomaly_bands
        },
        "detection_method": "Pixel-level Z-score",
        "z_score_threshold": Z_SCORE_THRESHOLD,
        "minimum_outlier_percentage": ANOMALY_PIXEL_PERCENTAGE
    }


def generate_analytics():
    """Generate complete TerraSpectra analytics report."""

    print("Loading hyperspectral data...")

    cube, mask = load_data()

    print("Calculating acreage at risk...")

    acreage_data = calculate_acreage_at_risk(mask)

    print("Detecting spectral anomalies...")

    anomaly_data = detect_spectral_anomalies(cube)

    report = {
        "project": "TerraSpectra",
        "analysis_type": "Hyperspectral Crop Disease Analytics",
        "data_source": "Synthetic demonstration dataset",
        "farm_analytics": acreage_data,
        "spectral_analytics": anomaly_data
    }

    # Create reports directory if it doesn't exist
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Save report
    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n========== TERRASPECTRA ANALYTICS ==========")

    print("\nFARM ANALYTICS")
    print(f"Total farm area: {acreage_data['total_farm_acres']} acres")
    print(f"Healthy area: {acreage_data['healthy_acres']} acres")
    print(f"Area at risk: {acreage_data['acreage_at_risk']} acres")
    print(f"Healthy percentage: {acreage_data['healthy_percentage']}%")
    print(f"Stressed percentage: {acreage_data['stressed_percentage']}%")

    print("\nSPECTRAL ANALYTICS")
    print(f"Total bands: {anomaly_data['total_spectral_bands']}")
    print(f"Anomalous bands: {anomaly_data['anomalous_band_count']}")
    print(f"Band indices: {anomaly_data['anomalous_bands']}")

    print("\nAnalytics saved successfully!")
    print(f"Report location: {REPORT_PATH}")


if __name__ == "__main__":
    generate_analytics()