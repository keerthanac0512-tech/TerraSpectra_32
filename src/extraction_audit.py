
import numpy as np
import torch
import psutil
import os

from pathlib import Path
from torch.utils.data import Dataset, DataLoader


DATA_DIR = Path("data/processed")
BATCH_SIZE = 16
PATCH_SIZE = 16


class HyperspectralDataset(Dataset):

    def __init__(self, cube_path, mask_path):
        self.cube = np.load(cube_path)
        self.mask = np.load(mask_path)

        self.coordinates = [
            (row, col)
            for row in range(PATCH_SIZE // 2,
                             self.cube.shape[0] - PATCH_SIZE // 2)
            for col in range(PATCH_SIZE // 2,
                             self.cube.shape[1] - PATCH_SIZE // 2)
        ]

    def __len__(self):
        return len(self.coordinates)

    def __getitem__(self, index):
        row, col = self.coordinates[index]

        half = PATCH_SIZE // 2

        patch = self.cube[
            row-half:row+half,
            col-half:col+half,
            :
        ]

        patch = np.ascontiguousarray(
            patch.transpose(2, 0, 1),
            dtype=np.float32
        )

        label = int(self.mask[row, col])

        return torch.from_numpy(patch).unsqueeze(0), label


def main():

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

    process = psutil.Process(os.getpid())

    print("===== TERRASPECTRA EXTRACTION AUDIT =====")
    print("Total patches:", len(dataset))
    print("Batch size:", BATCH_SIZE)

    for batch_index, (images, labels) in enumerate(loader):

        print("\nBatch:", batch_index + 1)
        print("Tensor shape:", images.shape)
        print("Labels shape:", labels.shape)
        print("Tensor dtype:", images.dtype)
        print("Batch memory:",
              round(images.numel() * images.element_size()
                    / (1024 ** 2), 2), "MB")
        print("Process RAM:",
              round(process.memory_info().rss
                    / (1024 ** 2), 2), "MB")

        if batch_index == 2:
            break

    print("\nExtraction audit completed!")


if __name__ == "__main__":
    main()
