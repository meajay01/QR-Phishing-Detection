import json
from pathlib import Path

import torch
from torch import nn


def encode_url(url, config):
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL must be a non-empty string.")

    url = url.strip()
    max_length = config["max_length"]
    mapping = config["char_to_id"]

    ids = [
        mapping.get(char, config["unk_id"])
        for char in url[:max_length]
    ]

    ids += [config["pad_id"]] * (max_length - len(ids))
    return ids


class URLCharCNN(nn.Module):
    def __init__(self, vocab_size, pad_id=0):
        super().__init__()
        self.pad_id = pad_id

        self.embedding = nn.Embedding(
            num_embeddings=vocab_size,
            embedding_dim=32,
            padding_idx=pad_id,
        )

        self.conv = nn.Conv1d(
            in_channels=32,
            out_channels=64,
            kernel_size=5,
            padding=2,
        )

        self.classifier = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(32, 2),
        )

    def forward(self, tokens):
        # tokens: [batch, sequence_length]
        valid_positions = tokens.ne(self.pad_id).unsqueeze(1)

        embedded = self.embedding(tokens)
        embedded = embedded.transpose(1, 2)

        features = torch.relu(self.conv(embedded))

        # Exclude padding positions from max pooling.
        features = features.masked_fill(
            ~valid_positions, float("-inf")
        )
        pooled = features.amax(dim=2)

        # Defensive handling for an entirely padded input.
        has_characters = valid_positions.any(dim=2)
        pooled = torch.where(
            has_characters, pooled, torch.zeros_like(pooled)
        )

        # Raw logits: column 0 = phishing, column 1 = benign.
        return self.classifier(pooled)


def main():
    root = Path(__file__).resolve().parents[1]
    config_path = root / "models/deepurlbench_char_encoder_v1.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))

    torch.manual_seed(42)
    model = URLCharCNN(config["vocab_size"], config["pad_id"])
    model.eval()

    examples = [
        "https://example.com",
        "https://example.com/login?id=123",
    ]

    tokens = torch.tensor(
        [encode_url(url, config) for url in examples],
        dtype=torch.long,
    )

    with torch.no_grad():
        logits = model(tokens)

    assert tokens.shape == (2, config["max_length"])
    assert logits.shape == (2, 2)
    assert torch.isfinite(logits).all()

    print("Input shape:", tuple(tokens.shape))
    print("Output shape:", tuple(logits.shape))
    print("Trainable parameters:", sum(
        parameter.numel()
        for parameter in model.parameters()
        if parameter.requires_grad
    ))
    print("Architecture check passed.")
    print("Model is untrained; no predictions evaluated.")


if __name__ == "__main__":
    main()