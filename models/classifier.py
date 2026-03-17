import argparse
import pickle
from pathlib import Path

import pandas as pd
from sklearn.ensemble import (
    AdaBoostClassifier,
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "synthetic_defence_data.csv"
MODELS_DIR = BASE_DIR / "models"
FEATURES = ["rcs", "velocity", "altitude", "distance", "heading", "visual_conf"]
TARGET = "object_type"


def build_model(model_name: str):
    model_key = model_name.lower()

    model_factories = {
        "random_forest": lambda: RandomForestClassifier(
            n_estimators=200, max_depth=12, random_state=42
        ),
        "extra_trees": lambda: ExtraTreesClassifier(
            n_estimators=200, max_depth=12, random_state=42
        ),
        "gradient_boosting": lambda: GradientBoostingClassifier(random_state=42),
        "adaboost": lambda: AdaBoostClassifier(random_state=42),
    }

    if model_key == "xgboost":
        try:
            from xgboost import XGBClassifier
        except ImportError as exc:
            raise RuntimeError(
                "xgboost is not installed. Install it with `pip install xgboost` to use this model."
            ) from exc

        return XGBClassifier(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="multi:softprob",
            eval_metric="mlogloss",
            random_state=42,
        )

    if model_key not in model_factories:
        supported = ", ".join(sorted([*model_factories.keys(), "xgboost"]))
        raise ValueError(f"Unsupported model '{model_name}'. Choose from: {supported}")

    return model_factories[model_key]()


def load_dataset():
    print(f"Loading synthetic data from {DATASET_PATH}...")
    df = pd.read_csv(DATASET_PATH)
    X = df[FEATURES]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    return X_train, X_test, y_train, y_test


def evaluate_model(model_name: str, X_train, X_test, y_train, y_test):
    clf = build_model(model_name)
    print(f"Training classifier: {model_name}")
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)

    metrics = {
        "model": model_name,
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "macro_f1": float(f1_score(y_test, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_test, y_pred, average="weighted")),
    }
    return clf, y_pred, metrics


def train_model(model_name: str, output_path: Path | None = None) -> Path:
    X_train, X_test, y_train, y_test = load_dataset()
    clf, y_pred, _metrics = evaluate_model(model_name, X_train, X_test, y_train, y_test)

    print("Evaluating model...")
    print(classification_report(y_test, y_pred))

    MODELS_DIR.mkdir(exist_ok=True)
    save_path = output_path or MODELS_DIR / f"{model_name.lower()}.pkl"
    with open(save_path, "wb") as f:
        pickle.dump(clf, f)

    print(f"Saved model to {save_path}")
    return save_path


def compare_models(model_names: list[str], save_models: bool = False) -> Path:
    X_train, X_test, y_train, y_test = load_dataset()
    results = []
    saved_paths = []

    for model_name in model_names:
        try:
            clf, _y_pred, metrics = evaluate_model(
                model_name, X_train, X_test, y_train, y_test
            )
            results.append(metrics)

            if save_models:
                MODELS_DIR.mkdir(exist_ok=True)
                save_path = MODELS_DIR / f"{model_name.lower()}.pkl"
                with open(save_path, "wb") as f:
                    pickle.dump(clf, f)
                saved_paths.append(str(save_path))
        except Exception as exc:
            print(f"Skipping {model_name}: {exc}")

    if not results:
        raise RuntimeError("No models were successfully trained.")

    results_df = pd.DataFrame(results).sort_values(
        by=["accuracy", "macro_f1", "weighted_f1"], ascending=False
    )

    print("\nModel comparison:")
    print(results_df.to_string(index=False))

    if saved_paths:
        print("\nSaved model files:")
        for path in saved_paths:
            print(path)

    output_path = MODELS_DIR / "model_comparison.csv"
    MODELS_DIR.mkdir(exist_ok=True)
    results_df.to_csv(output_path, index=False)
    print(f"\nSaved comparison report to {output_path}")
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a defence object classifier.")
    parser.add_argument(
        "--model",
        default="random_forest",
        help="Model to train: random_forest, extra_trees, gradient_boosting, adaboost, xgboost",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Optional output .pkl path. Defaults to models/<model>.pkl",
    )
    parser.add_argument(
        "--compare-all",
        action="store_true",
        help="Train and compare all supported models and save metrics to models/model_comparison.csv",
    )
    parser.add_argument(
        "--save-models",
        action="store_true",
        help="When used with --compare-all, also save each trained model to models/<model>.pkl",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.compare_all:
        compare_models(
            [
                "random_forest",
                "extra_trees",
                "gradient_boosting",
                "adaboost",
                "xgboost",
            ],
            save_models=args.save_models,
        )
    else:
        output = Path(args.output) if args.output else None
        train_model(args.model, output)
