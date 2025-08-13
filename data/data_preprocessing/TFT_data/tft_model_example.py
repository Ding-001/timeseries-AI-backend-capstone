"""
TFT model example
use preprocessed IAQ data to train Temporal Fusion Transformer model
"""

import pandas as pd
import numpy as np
import torch
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
from pytorch_forecasting.data import GroupNormalizer
from pytorch_forecasting.metrics import SMAPE, MAE, RMSE
from pytorch_lightning import Trainer
from pytorch_lightning.callbacks import EarlyStopping, LearningRateMonitor
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')


def create_tft_dataset(data_path, max_encoder_length=168, max_prediction_length=24):
    """
    create TFT dataset

    Args:
        data_path: data file path
        max_encoder_length: encoder maximum length (history data length for prediction)
        max_prediction_length: prediction length
    """

    print(f"read data: {data_path}")
    df = pd.read_csv(data_path)

    print(f"data shape: {df.shape}")
    print(f"column names: {df.columns.tolist()}")

    # dataset configuration
    training = TimeSeriesDataSet(
        df,
        time_idx="time_idx",
        target="Temp",
        group_ids=["entity_id"],
        min_encoder_length=max_encoder_length // 2,
        max_encoder_length=max_encoder_length,
        min_prediction_length=1,
        max_prediction_length=max_prediction_length,
        static_categoricals=["entity_id"],
        static_reals=[],
        time_varying_known_categoricals=[],
        time_varying_known_reals=[
            "hour_of_day",
            "day_of_week",
            "month",
            "is_weekend",
            "is_business_hour"
        ],
        time_varying_unknown_categoricals=[],
        time_varying_unknown_reals=[
            "Temp",  # target variable
            "CO2",
            "Humidity",
            "Occupancy"
        ],
        target_normalizer=GroupNormalizer(
            groups=["entity_id"],
            transformation="softplus"
        ),
        add_relative_time_idx=True,
        add_target_scales=True,
        add_encoder_length=True,
        allow_missing_timesteps=True,
    )

    return training


def create_tft_model(training_dataset, learning_rate=0.03):
    """
    create TFT model
    """

    tft = TemporalFusionTransformer.from_dataset(
        training_dataset,
        learning_rate=learning_rate,
        hidden_size=64,
        attention_head_size=4,
        dropout=0.1,
        hidden_continuous_size=32,
        output_size=7,  # 7 quantiles
        loss=SMAPE(),
        log_interval=10,
        reduce_on_plateau_patience=4,
    )

    return tft


def train_tft_model(train_path, val_path, test_path,
                    max_encoder_length=168, max_prediction_length=24,
                    max_epochs=50):
    """
    train TFT model
    """

    print("=== TFT model training starts ===")

    # 1. prepare training data
    print("\n1. prepare training data...")
    training_dataset = create_tft_dataset(
        train_path,
        max_encoder_length=max_encoder_length,
        max_prediction_length=max_prediction_length
    )

    # 2. prepare validation data
    print("\n2. prepare validation data...")
    val_df = pd.read_csv(val_path)
    validation_dataset = TimeSeriesDataSet.from_dataset(
        training_dataset,
        val_df,
        predict=True,
        stop_randomization=True
    )

    # 3. create data loader
    print("\n3. create data loader...")
    train_dataloader = training_dataset.to_dataloader(
        train=True,
        batch_size=64,
        num_workers=0
    )
    val_dataloader = validation_dataset.to_dataloader(
        train=False,
        batch_size=64,
        num_workers=0
    )

    # 4. create model
    print("\n4. create TFT model...")
    tft = create_tft_model(training_dataset)

    print(f"model parameters: {tft.size()}")

    # 5. configure trainer
    print("\n5. configure trainer...")
    early_stop_callback = EarlyStopping(
        monitor="val_loss",
        min_delta=1e-4,
        patience=10,
        verbose=False,
        mode="min"
    )

    lr_logger = LearningRateMonitor()

    trainer = Trainer(
        max_epochs=max_epochs,
        accelerator="auto",
        enable_model_summary=True,
        gradient_clip_val=0.1,
        callbacks=[early_stop_callback, lr_logger],
        limit_train_batches=0.3,  # limit training batches to speed up demo
        limit_val_batches=0.3,
    )

    # 6. start training
    print("\n6. start training...")
    trainer.fit(
        tft,
        train_dataloaders=train_dataloader,
        val_dataloaders=val_dataloader,
    )

    # 7. evaluate model
    print("\n7. evaluate model...")

    # evaluate on validation set
    val_predictions = tft.predict(val_dataloader, return_y=True)
    val_mae = MAE()(val_predictions.output, val_predictions.y)
    val_rmse = RMSE()(val_predictions.output, val_predictions.y)

    print(f"validation MAE: {val_mae:.4f}")
    print(f"validation RMSE: {val_rmse:.4f}")

    # 8. test set evaluation
    if test_path:
        print("\n8. test set evaluation...")
        test_df = pd.read_csv(test_path)
        test_dataset = TimeSeriesDataSet.from_dataset(
            training_dataset,
            test_df,
            predict=True,
            stop_randomization=True
        )
        test_dataloader = test_dataset.to_dataloader(
            train=False,
            batch_size=64,
            num_workers=0
        )

        test_predictions = tft.predict(test_dataloader, return_y=True)
        test_mae = MAE()(test_predictions.output, test_predictions.y)
        test_rmse = RMSE()(test_predictions.output, test_predictions.y)

        print(f"test MAE: {test_mae:.4f}")
        print(f"test RMSE: {test_rmse:.4f}")

    print("\n=== model training completed ===")

    return tft, trainer


def analyze_model_results(tft, val_dataloader):
    """
    analyze model results
    """

    print("\n=== model results analysis ===")

    # 1. variable importance analysis
    print("\n1. variable importance analysis:")
    interpretation = tft.interpret_output(val_dataloader.dataset[:100])

    # encoder variable importance
    encoder_importance = interpretation["encoder_variables"]
    print("encoder variable importance:")
    for var, importance in encoder_importance.items():
        print(f"  {var}: {importance:.4f}")

    # decoder variable importance
    decoder_importance = interpretation["decoder_variables"]
    print("decoder variable importance:")
    for var, importance in decoder_importance.items():
        print(f"  {var}: {importance:.4f}")

    # 2. attention weights analysis
    print("\n2. attention weights analysis:")
    attention_weights = interpretation["attention"]
    print(f"attention weights shape: {attention_weights.shape}")

    return interpretation


def save_model_and_results(tft, trainer, output_dir="./tft_model_output"):
    """
    save model and results
    """

    import os
    os.makedirs(output_dir, exist_ok=True)

    # save model
    model_path = os.path.join(output_dir, "tft_model.ckpt")
    trainer.save_checkpoint(model_path)

    print(f"model saved to: {model_path}")


def main():
    """
    main function - run complete TFT training process
    """

    print("=== TFT Temperature Prediction Model Training ===")

    # file paths
    train_path = "tft_data_temp_train.csv"
    val_path = "tft_data_temp_val.csv"
    test_path = "tft_data_temp_test.csv"

    # check if files exist
    for path in [train_path, val_path, test_path]:
        if not os.path.exists(path):
            print(f"error: file {path} does not exist")
            return

    # training parameters
    max_encoder_length = 168  # 7 days data (24 hours * 7 days)
    max_prediction_length = 24  # predict future 24 hours
    max_epochs = 30

    try:
        # train model
        tft, trainer = train_tft_model(
            train_path=train_path,
            val_path=val_path,
            test_path=test_path,
            max_encoder_length=max_encoder_length,
            max_prediction_length=max_prediction_length,
            max_epochs=max_epochs
        )

        # analyze results
        val_df = pd.read_csv(val_path)
        training_dataset = create_tft_dataset(
            train_path, max_encoder_length, max_prediction_length)
        validation_dataset = TimeSeriesDataSet.from_dataset(
            training_dataset, val_df, predict=True, stop_randomization=True)
        val_dataloader = validation_dataset.to_dataloader(
            train=False, batch_size=64, num_workers=0)

        analyze_model_results(tft, val_dataloader)

        # save model
        save_model_and_results(tft, trainer)

        print("\n=== training completed ===")

    except Exception as e:
        print(f"error during training: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import os
    main()
