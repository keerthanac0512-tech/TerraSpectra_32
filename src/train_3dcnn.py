
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from pathlib import Path

from src.model_3dcnn import Hyperspectral3DCNN

# Paths
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Load synthetic data
cube = np.load(DATA_DIR / "synthetic_hyperspectral_cube.npy")
mask = np.load(DATA_DIR / "synthetic_disease_mask.npy")

print("Loaded cube:", cube.shape)
print("Loaded mask:", mask.shape)

# Extract balanced 8x8 patches
rng = np.random.default_rng(42)
patch_size = 8
padding = patch_size // 2

padded_cube = np.pad(
    cube,
    ((padding, padding), (padding, padding), (0, 0)),
    mode="reflect"
)

healthy = np.argwhere(mask == 0)
stressed = np.argwhere(mask == 1)

sample_count = min(500, len(healthy), len(stressed))

healthy_indices = rng.choice(
    len(healthy), sample_count, replace=False
)
stressed_indices = rng.choice(
    len(stressed), sample_count, replace=False
)

selected = np.concatenate([
    healthy[healthy_indices],
    stressed[stressed_indices]
])

rng.shuffle(selected)

patches = []
labels = []

for row, col in selected:
    patch = padded_cube[
        row:row + patch_size,
        col:col + patch_size,
        :
    ]

    # Convert H, W, Bands to Bands, H, W
    patch = np.transpose(patch, (2, 0, 1))

    patches.append(patch)
    labels.append(mask[row, col])

X = np.asarray(patches, dtype=np.float32)
y = np.asarray(labels, dtype=np.int64)

# Add channel dimension for Conv3D
X = X[:, np.newaxis, :, :, :]

# Train/test split
split = int(0.8 * len(X))

X_train = torch.tensor(X[:split])
y_train = torch.tensor(y[:split])

X_test = torch.tensor(X[split:])
y_test = torch.tensor(y[split:])

train_dataset = TensorDataset(X_train, y_train)
train_loader = DataLoader(
    train_dataset,
    batch_size=16,
    shuffle=True
)

# Initialize model
device = torch.device("cpu")
model = Hyperspectral3DCNN(num_classes=2).to(device)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

# Training
epochs = 5

for epoch in range(epochs):
    model.train()
    total_loss = 0

    for inputs, targets in train_loader:
        inputs = inputs.to(device)
        targets = targets.to(device)

        optimizer.zero_grad()

        outputs = model(inputs)
        loss = criterion(outputs, targets)

        loss.backward()
        optimizer.step()

        total_loss += loss.item()

    average_loss = total_loss / len(train_loader)

    print(
        f"Epoch [{epoch + 1}/{epochs}], "
        f"Loss: {average_loss:.4f}"
    )

# Evaluation
model.eval()
correct = 0
total = 0

with torch.no_grad():
    for start in range(0, len(X_test), 16):
        inputs = X_test[start:start + 16].to(device)
        targets = y_test[start:start + 16].to(device)

        outputs = model(inputs)
        predictions = torch.argmax(outputs, dim=1)

        correct += (predictions == targets).sum().item()
        total += targets.size(0)

accuracy = 100 * correct / total

# Save model weights
model_path = MODEL_DIR / "synthetic_3dcnn.pth"
torch.save(model.state_dict(), model_path)

print("\nTraining completed!")
print(f"Test accuracy: {accuracy:.2f}%")
print("Model saved at:", model_path)
print("Note: Results are based on simulated data.")
