
import numpy as np
from pathlib import Path

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Reproducibility
rng = np.random.default_rng(42)

# Hyperspectral dimensions
HEIGHT = 100
WIDTH = 100
BANDS = 220

wavelengths = np.linspace(400, 1000, BANDS)

# Generate healthy vegetation spectral signature
blue_absorption = 0.04 * np.exp(-((wavelengths - 450) / 30) ** 2)
green_peak = 0.12 * np.exp(-((wavelengths - 550) / 35) ** 2)
red_absorption = 0.10 * np.exp(-((wavelengths - 670) / 25) ** 2)

red_edge = 0.42 / (
    1 + np.exp(-(wavelengths - 720) / 18)
)

healthy_spectrum = (
    0.08
    - blue_absorption
    + green_peak
    - red_absorption
    + red_edge
)

# Generate stressed vegetation signature
stressed_spectrum = (
    healthy_spectrum
    - 0.07 * np.exp(-((wavelengths - 720) / 65) ** 2)
    - 0.10 * np.exp(-((wavelengths - 850) / 100) ** 2)
)

# Create spatial disease mask
y, x = np.ogrid[:HEIGHT, :WIDTH]

center_y = 65
center_x = 65
radius = 18

disease_mask = (
    (x - center_x) ** 2 + (y - center_y) ** 2
    <= radius ** 2
).astype(np.uint8)

# Initialize hyperspectral cube
cube = np.zeros((HEIGHT, WIDTH, BANDS), dtype=np.float32)

for row in range(HEIGHT):
    for col in range(WIDTH):

        if disease_mask[row, col] == 1:
            spectrum = stressed_spectrum
        else:
            spectrum = healthy_spectrum

        # Add small natural variations and sensor noise
        variation = rng.normal(0, 0.008)
        noise = rng.normal(0, 0.005, BANDS)

        cube[row, col, :] = spectrum + variation + noise

# Keep reflectance values within a simulated range
cube = np.clip(cube, 0, 1)

# Save generated data
np.save(OUTPUT_DIR / "synthetic_hyperspectral_cube.npy", cube)
np.save(OUTPUT_DIR / "synthetic_disease_mask.npy", disease_mask)
np.save(OUTPUT_DIR / "synthetic_wavelengths.npy", wavelengths)

print("Synthetic hyperspectral data generated successfully!")
print("Cube shape:", cube.shape)
print("Disease mask shape:", disease_mask.shape)
print("Spectral bands:", BANDS)
print("Healthy pixels:", np.sum(disease_mask == 0))
print("Stressed pixels:", np.sum(disease_mask == 1))
print("Output directory:", OUTPUT_DIR)
