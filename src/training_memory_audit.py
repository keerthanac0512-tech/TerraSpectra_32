
import torch
import torch.nn as nn
import psutil
import os

from src.model_3dcnn import Hyperspectral3DCNN
from src.extraction_audit import (
    HyperspectralDataset,
    DATA_DIR,
    BATCH_SIZE
)
from torch.utils.data import DataLoader


def get_memory_usage():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 ** 2)


def main():

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("===== TERRASPECTRA TRAINING MEMORY AUDIT =====")
    print("Device:", device)

    dataset = HyperspectralDataset(
        DATA_DIR / "synthetic_hyperspectral_cube.npy",
        DATA_DIR / "synthetic_disease_mask.npy"
    )

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0
    )

    model = Hyperspectral3DCNN(num_classes=2).to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(
        model.parameters(), lr=0.001
    )

    print("\nInitial RAM:", round(get_memory_usage(), 2), "MB")

    model.train()

    for batch_index, (images, labels) in enumerate(loader):

        images = images.to(device)
        labels = labels.to(device, dtype=torch.long)

        optimizer.zero_grad()

        outputs = model(images)
        loss = criterion(outputs, labels)

        loss.backward()
        optimizer.step()

        print(f"\nBatch {batch_index + 1}")
        print("Input shape:", images.shape)
        print("Output shape:", outputs.shape)
        print("Loss:", round(loss.item(), 4))
        print("RAM:", round(get_memory_usage(), 2), "MB")

        if device.type == "cuda":
            print(
                "GPU allocated memory:",
                round(torch.cuda.memory_allocated() / (1024 ** 2), 2),
                "MB"
            )

        if batch_index == 2:
            break

    print("\nTraining memory audit completed!")


if __name__ == "__main__":
    main()
