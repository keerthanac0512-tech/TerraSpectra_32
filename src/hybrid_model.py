import torch
import torch.nn as nn

from src.vision_transformer import SpectralVisionTransformer


class HybridCNNViT(nn.Module):

    def __init__(self, num_classes=2):

        super().__init__()

        # CNN feature extraction branch
        self.cnn = nn.Sequential(
            nn.Conv3d(1, 8, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool3d(2),

            nn.Conv3d(8, 16, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool3d(2),

            nn.Conv3d(16, 32, kernel_size=3, padding=1),
            nn.ReLU(),

            nn.AdaptiveAvgPool3d((1, 1, 1)),
            nn.Flatten()
        )

        # Vision Transformer branch
        self.vit = SpectralVisionTransformer()

        # Feature fusion and classification
        self.fusion = nn.Sequential(
            nn.Linear(32 + 128, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, num_classes)
        )

    def forward(self, x):

        cnn_features = self.cnn(x)

        vit_features = self.vit.forward_features(x)

        combined_features = torch.cat(
            (cnn_features, vit_features),
            dim=1
        )

        return self.fusion(combined_features)


if __name__ == "__main__":

    model = HybridCNNViT()

    sample = torch.randn(2, 1, 220, 16, 16)

    output = model(sample)

    print("Hybrid CNN + ViT test successful!")
    print("Input shape:", sample.shape)
    print("Output shape:", output.shape)

    print(
        "Total parameters:",
        sum(p.numel() for p in model.parameters())
    )