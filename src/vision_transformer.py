import torch
import torch.nn as nn


class SpectralVisionTransformer(nn.Module):

    def __init__(
        self,
        num_bands=220,
        embed_dim=128,
        num_heads=4,
        num_layers=2,
        num_classes=2
    ):
        super().__init__()

        self.num_bands = num_bands

        self.embedding = nn.Linear(num_bands, embed_dim)

        self.cls_token = nn.Parameter(
            torch.zeros(1, 1, embed_dim)
        )

        self.pos_embedding = nn.Parameter(
            torch.zeros(1, 257, embed_dim)
        )

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=num_heads,
            dim_feedforward=256,
            dropout=0.1,
            batch_first=True,
            activation="gelu"
        )

        self.transformer = nn.TransformerEncoder(
            encoder_layer,
            num_layers=num_layers
        )

        self.classifier = nn.Sequential(
            nn.LayerNorm(embed_dim),
            nn.Linear(embed_dim, num_classes)
        )

    def forward_features(self, x):

        x = x.squeeze(1)
        x = x.permute(0, 2, 3, 1)

        batch_size, height, width, bands = x.shape

        if bands != self.num_bands or height * width != 256:
            raise ValueError("Expected input with 220 bands and 16x16 patches")

        x = x.reshape(batch_size, height * width, bands)
        x = self.embedding(x)

        cls_tokens = self.cls_token.expand(batch_size, -1, -1)
        x = torch.cat((cls_tokens, x), dim=1)

        x = x + self.pos_embedding

        x = self.transformer(x)

        return x[:, 0]

    def forward(self, x):

        features = self.forward_features(x)

        return self.classifier(features)


if __name__ == "__main__":

    model = SpectralVisionTransformer()
    sample = torch.randn(2, 1, 220, 16, 16)

    output = model(sample)

    print("ViT test successful")
    print("Output shape:", output.shape)