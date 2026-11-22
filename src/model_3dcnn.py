
import torch
import torch.nn as nn


class Hyperspectral3DCNN(nn.Module):

    def __init__(self, num_classes=2):
        super(Hyperspectral3DCNN, self).__init__()

        self.conv_layers = nn.Sequential(

            # First 3D convolution layer
            nn.Conv3d(
                in_channels=1,
                out_channels=8,
                kernel_size=3,
                padding=1
            ),
            nn.ReLU(),
            nn.MaxPool3d(kernel_size=(2, 2, 2)),

            # Second 3D convolution layer
            nn.Conv3d(
                in_channels=8,
                out_channels=16,
                kernel_size=3,
                padding=1
            ),
            nn.ReLU(),
            nn.MaxPool3d(kernel_size=(2, 2, 2)),

            # Third 3D convolution layer
            nn.Conv3d(
                in_channels=16,
                out_channels=32,
                kernel_size=3,
                padding=1
            ),
            nn.ReLU(),

            nn.AdaptiveAvgPool3d((1, 1, 1))
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(32, num_classes)
        )

    def forward(self, x):
        features = self.conv_layers(x)
        output = self.classifier(features)
        return output


if __name__ == "__main__":

    model = Hyperspectral3DCNN(num_classes=2)

    # Test input: batch, channel, depth, height, width
    sample = torch.randn(2, 1, 220, 16, 16)

    output = model(sample)

    print("3D-CNN model created successfully!")
    print("Input shape:", sample.shape)
    print("Output shape:", output.shape)
    print("Model parameters:", sum(p.numel() for p in model.parameters()))
