from pydantic_settings import BaseSettings

class MLConfig(BaseSettings):
    LOOKBACK_STEPS: int = 24  # 120 minutes with 5-minute sampling
    FORECAST_STEPS: int = 12  # 60 minutes with 5-minute sampling
    SAMPLE_RATE_MINUTES: int = 5
    
    # Model architecture hyperparameters
    HIDDEN_DIM: int = 64
    NUM_HEADS: int = 4
    DROPOUT: float = 0.1
    NUM_LSTM_LAYERS: int = 2
    QUANTILES: list[float] = [0.1, 0.5, 0.9]
    
    # Training hyperparameters
    BATCH_SIZE: int = 32
    LEARNING_RATE: float = 0.001
    EPOCHS: int = 50
    PATIENCE: int = 10
    
    # Data scaling parameters
    MIN_GLUCOSE: float = 40.0
    MAX_GLUCOSE: float = 400.0

ml_config = MLConfig()
