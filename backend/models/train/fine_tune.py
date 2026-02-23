"""
models/train/fine_tune.py
──────────────────────────
Fine-tuning script for DistilBERT on TweetEval sentiment dataset.

This script is provided for reproducibility — the project works without
fine-tuning (uses pretrained weights) but this script shows the full
pipeline for judges and improves accuracy on tweet-specific text.

Usage:
    python -m models.train.fine_tune --output_dir ./models/checkpoints/sentiment

Requirements: ~4GB RAM (CPU training), ~30min on a basic laptop for 3 epochs.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from datasets import load_dataset
from loguru import logger
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    Trainer,
    TrainingArguments,
    EarlyStoppingCallback,
)
import numpy as np
from sklearn.metrics import accuracy_score, f1_score


# ── Config ─────────────────────────────────────────────────────────────────────
BASE_MODEL = "distilbert-base-uncased"
DATASET_NAME = "tweet_eval"
DATASET_SUBSET = "sentiment"   # 3-class: positive, negative, neutral
MAX_LENGTH = 128


def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        "accuracy": accuracy_score(labels, preds),
        "f1_macro": f1_score(labels, preds, average="macro"),
    }


def main(output_dir: str, epochs: int = 3, batch_size: int = 16) -> None:
    logger.info("Loading TweetEval sentiment dataset…")
    dataset = load_dataset(DATASET_NAME, DATASET_SUBSET)

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, max_length=MAX_LENGTH)

    tokenized = dataset.map(tokenize, batched=True, remove_columns=["text"])
    tokenized = tokenized.rename_column("label", "labels")
    tokenized.set_format("torch")

    model = AutoModelForSequenceClassification.from_pretrained(BASE_MODEL, num_labels=3)

    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size * 2,
        learning_rate=2e-5,
        weight_decay=0.01,
        warmup_ratio=0.1,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        logging_steps=50,
        report_to="none",   # disable wandb/mlflow for simplicity
        fp16=False,         # set True if CUDA available
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["validation"],
        tokenizer=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer),
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
    )

    logger.info("Starting fine-tuning on TweetEval…")
    trainer.train()

    results = trainer.evaluate(tokenized["test"])
    logger.info("Test results: {}", results)

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    trainer.save_model(output_dir)
    tokenizer.save_pretrained(output_dir)
    logger.info("Model saved to {} ✓", output_dir)
    logger.info(
        "To use: set SENTIMENT_MODEL_ID={} in .env", output_dir
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output_dir", default="./checkpoints/sentiment")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch_size", type=int, default=16)
    args = parser.parse_args()
    main(args.output_dir, args.epochs, args.batch_size)
