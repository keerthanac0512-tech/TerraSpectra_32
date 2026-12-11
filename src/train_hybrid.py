import os
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split

from src.hybrid_model import HybridCNNViT


# Configuration
DATA_DIR = "data/processed"
CUBE_PATH = os.path.join(DATA_DIR, "synthetic_hyperspectral_cube.npy")
MASK_PATH = os.path.join(DATA_DIR, "synthetic_disease_mask.npy")

BATCH_SIZE = 4
EPOCHS = 3
LEARNING_RATE = 0.0001
MAX_SAMPLES = 500

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class HyperspectralDataset(Dataset):

    def __init__(self):
        cube = np.load(CUBE_PATH)
        mask = np.load(MASK_PATH)

        self.cube = cube.astype(np.float32)
        self.mask = mask.astype(np.int64)

        self.coordinates = [
            (r, c)
            for r in range(8, cube.shape[0] - 8)
            for c in range(8, cube.shape[1] - 8)
        ]

        # Limit samples to keep training manageable
        rng = np.random.default_rng(42)
        selected = rng.choice(
            len(self.coordinates),
            min(MAX_SAMPLES, len(self.coordinates)),
            replace=False
        )

        self.coordinates = [
            self.coordinates[i] for i in selected
        ]

    def __len__(self):
        return len(self.coordinates)

    def __getitem__(self, index):
        row, col = self.coordinates[index]

        patch = self.cube[
            row - 8:row + 8,
            col - 8:col + 8,
            :
        ]

        patch = np.transpose(patch, (2, 0, 1))
        patch = np.ascontiguousarray(patch)

        label = self.mask[row, col]

        return (
            torch.tensor(patch, dtype=torch.float32).unsqueeze(0),
            torch.tensor(label, dtype=torch.long)
        )


def train():

    print("Device:", DEVICE)

    dataset = HyperspectralDataset()

    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size

    train_data, val_data = random_split(
        dataset,
        [train_size, val_size],
        generator=torch.Generator().manual_seed(42)
    )

    train_loader = DataLoader(
        train_data,
        batch_size=BATCH_SIZE,
        shuffle=True
    )

    val_loader = DataLoader(
        val_data,
        batch_size=BATCH_SIZE
    )

    model = HybridCNNViT(num_classes=2).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE
    )

    for epoch in range(EPOCHS):

        model.train()
        total_loss = 0

        for inputs, labels in train_loader:

            inputs = inputs.to(DEVICE)
            labels = labels.to(DEVICE)

            optimizer.zero_grad()

            outputs = model(inputs)
            loss = criterion(outputs, labels)

            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        print(
            f"Epoch {epoch + 1}/{EPOCHS} "
            f"Training Loss: {total_loss / len(train_loader):.4f}"
        )

    # Validation
    model.eval()
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, labels in val_loader:

            inputs = inputs.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(inputs)
            predictions = outputs.argmax(dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

    accuracy = 100 * correct / total

    os.makedirs("models", exist_ok=True)

    torch.save(
        model.state_dict(),
        "models/hybrid_cnn_vit.pth"
    )

    print("\nHybrid model training completed!")
    print(f"Validation Accuracy: {accuracy:.2f}%")
    print("Model saved: models/hybrid_cnn_vit.pth")


if __name__ == "__main__":
    train()
