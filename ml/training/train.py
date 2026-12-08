import os
import argparse
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from ml.models.tft_architecture import TemporalFusionGlucosePredictor
from ml.training.preprocess import CGMPreprocessor
from ml.training.config import ml_config
from ml.evaluation.metrics import evaluate_predictions

def pinball_loss(y_pred: torch.Tensor, y_true: torch.Tensor, quantiles=[0.1, 0.5, 0.9]) -> torch.Tensor:
    """Quantile regression loss function for prediction interval estimation"""
    losses = []
    # y_pred: (B, T, 3), y_true: (B, T)
    y_true_expanded = y_true.unsqueeze(-1)
    for i, q in enumerate(quantiles):
        errors = y_true_expanded - y_pred[:, :, i:i+1]
        loss = torch.max((q - 1) * errors, q * errors)
        losses.append(loss)
    return torch.mean(torch.cat(losses, dim=-1))

def train_model(data_path: str = None, save_path: str = "ml/models/tft_checkpoint.pth"):
    print("Initializing GLUCO ML Training Pipeline...")
    preprocessor = CGMPreprocessor()
    
    # Generate realistic synthetic training series if raw data file not provided
    if not data_path or not os.path.exists(data_path):
        print("Note: Research datasets (OhioT1DM / ShanghaiDM) not detected. Using physiological training simulation.")
        # Create 14 days of 5-min readings
        timestamps = 14 * 24 * 12
        time = np.linspace(0, 14 * 24, timestamps)
        base = 115 + 20 * np.sin(2 * np.pi * time / 24)
        noise = np.random.normal(0, 5, timestamps)
        series = np.clip(base + noise, 60, 240)
    else:
        df = pd.read_csv(data_path)
        cleaned = preprocessor.clean_and_resample(df)
        series = cleaned["glucose"].values

    X, y = preprocessor.create_sliding_windows(series)
    (X_train, y_train), (X_val, y_val), (X_test, y_test) = preprocessor.train_val_test_split(X, y)
    
    train_loader = DataLoader(TensorDataset(torch.from_numpy(X_train), torch.from_numpy(y_train)), batch_size=ml_config.BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(TensorDataset(torch.from_numpy(X_val), torch.from_numpy(y_val)), batch_size=ml_config.BATCH_SIZE)

    model = TemporalFusionGlucosePredictor(
        lookback_steps=ml_config.LOOKBACK_STEPS,
        forecast_steps=ml_config.FORECAST_STEPS,
        hidden_dim=ml_config.HIDDEN_DIM
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=ml_config.LEARNING_RATE)

    print(f"Training for {min(10, ml_config.EPOCHS)} epochs...")
    model.train()
    for epoch in range(1, min(10, ml_config.EPOCHS) + 1):
        total_loss = 0.0
        for bx, by in train_loader:
            optimizer.zero_grad()
            pred = model(bx)
            loss = pinball_loss(pred, by)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        if epoch % 2 == 0 or epoch == 1:
            print(f"Epoch {epoch}: Average Pinball Loss = {total_loss / len(train_loader):.4f}")

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    torch.save(model.state_dict(), save_path)
    print(f"Model saved successfully to {save_path}")

if __name__ == "__main__":
    train_model()
