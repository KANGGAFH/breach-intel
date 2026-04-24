#!/usr/bin/env python3
"""
scripts/train_model.py — CLI script to train (or retrain) the breach classifier.

Usage:
    python scripts/train_model.py
    python scripts/train_model.py --data data/training_data.json
    python scripts/train_model.py --data my_data.json --output data/my_model.joblib
"""

import argparse
import json
import sys
from pathlib import Path

# Make project root importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.models.classifier import BreachClassifier
from src.utils.logger import get_logger

logger = get_logger("train_model")


def main():
    parser = argparse.ArgumentParser(
        description="Train the BreachIntel NLP classifier",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/train_model.py
  python scripts/train_model.py --data data/training_data.json
  python scripts/train_model.py --data data/training_data.json --output data/my_model.joblib
        """,
    )
    parser.add_argument(
        "--data",
        default="data/training_data.json",
        help="Path to labeled training data JSON (default: data/training_data.json)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Path to save trained model (default: from MODEL_PATH env var or data/breach_classifier.joblib)",
    )
    args = parser.parse_args()

    # Validate input file
    data_path = Path(args.data)
    if not data_path.exists():
        logger.error(f"Training data not found: {data_path}")
        logger.info("Download or create labeled data and place it at the path above.")
        sys.exit(1)

    # Peek at sample count
    with open(data_path) as f:
        samples = json.load(f)
    logger.info(f"Found {len(samples)} samples in {data_path}")

    label_counts: dict = {}
    for s in samples:
        label_counts[s["label"]] = label_counts.get(s["label"], 0) + 1
    logger.info(f"Label distribution: {label_counts}")

    if len(samples) < 20:
        logger.warning(
            "Very small dataset — model may underfit. "
            "Add more labeled samples for production use."
        )

    # Train
    clf = BreachClassifier(model_path=args.output)
    logger.info("Starting training pipeline...")

    metrics = clf.train(training_data_path=str(data_path))

    print("\n" + "=" * 50)
    print("TRAINING COMPLETE")
    print("=" * 50)
    print(f"  Samples used     : {metrics['samples']}")
    print(f"  CV F1 (weighted) : {metrics['cv_f1_mean']:.4f} ± {metrics['cv_f1_std']:.4f}")
    print(f"  Test accuracy    : {metrics['test_accuracy']:.4f}")
    print(f"  Model saved to   : {clf.model_path}")
    print("=" * 50)
    print()
    print("Next steps:")
    print("  1. Run the web dashboard: python run.py")
    print("  2. Or trigger a scan:     python scripts/run_collector.py")
    print()


if __name__ == "__main__":
    main()
