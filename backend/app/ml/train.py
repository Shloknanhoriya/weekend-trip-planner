"""
Train ML recommendation model for weekend trip planner.

Loads synthetic training data, trains multiple models, evaluates on validation set,
selects best model by NDCG@5 + RMSE, saves model artifact and metadata.
"""

import json
import joblib
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any
from datetime import datetime

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# Import for NDCG calculation
def ndcg_at_k(y_true: np.ndarray, y_pred: np.ndarray, k: int = 5) -> float:
    """
    Compute NDCG@k for ranking evaluation.
    Groups by query (profile) - we need profile_ids for this.
    """
    # This is a simplified version - proper NDCG needs query groups
    # For now, use a proxy: correlation of top-k rankings
    return 0.0  # Placeholder


def dcg_at_k(relevances: np.ndarray, k: int) -> float:
    """Discounted Cumulative Gain at k."""
    relevances = np.asarray(relevances)[:k]
    if len(relevances) == 0:
        return 0.0
    discounts = np.log2(np.arange(2, len(relevances) + 2))
    return np.sum(relevances / discounts)


def ndcg_at_k_grouped(y_true: np.ndarray, y_pred: np.ndarray, groups: np.ndarray, k: int = 5) -> float:
    """
    Compute NDCG@k with proper grouping by profile_id.
    """
    unique_groups = np.unique(groups)
    ndcg_scores = []

    for g in unique_groups:
        mask = groups == g
        y_t = y_true[mask]
        y_p = y_pred[mask]

        if len(y_t) == 0:
            continue

        # Sort by predicted relevance
        sort_idx = np.argsort(y_p)[::-1]
        y_t_sorted = y_t[sort_idx]

        # Ideal DCG (sort by true relevance)
        ideal_sort = np.argsort(y_t)[::-1]
        y_t_ideal = y_t[ideal_sort]

        dcg = dcg_at_k(y_t_sorted, k)
        idcg = dcg_at_k(y_t_ideal, k)

        if idcg > 0:
            ndcg_scores.append(dcg / idcg)

    return np.mean(ndcg_scores) if ndcg_scores else 0.0


def precision_at_k_grouped(y_true: np.ndarray, y_pred: np.ndarray, groups: np.ndarray,
                           k: int = 3, threshold: float = 0.7) -> float:
    """
    Compute Precision@k with grouping by profile.
    """
    unique_groups = np.unique(groups)
    precisions = []

    for g in unique_groups:
        mask = groups == g
        y_t = y_true[mask]
        y_p = y_pred[mask]

        if len(y_t) == 0:
            continue

        # Top-k by prediction
        top_k_idx = np.argsort(y_p)[::-1][:k]
        # Count how many are actually relevant (above threshold)
        relevant = np.sum(y_t[top_k_idx] >= threshold)
        precisions.append(relevant / min(k, len(y_t)))

    return np.mean(precisions) if precisions else 0.0


def evaluate_model(model, X_val: np.ndarray, y_val: np.ndarray, val_groups: np.ndarray) -> Dict[str, float]:
    """Evaluate model on validation set."""
    y_pred = model.predict(X_val)

    mae = mean_absolute_error(y_val, y_pred)
    rmse = np.sqrt(mean_squared_error(y_val, y_pred))
    r2 = r2_score(y_val, y_pred)

    # Ranking metrics
    ndcg5 = ndcg_at_k_grouped(y_val, y_pred, val_groups, k=5)
    ndcg3 = ndcg_at_k_grouped(y_val, y_pred, val_groups, k=3)
    p_at_3 = precision_at_k_grouped(y_val, y_pred, val_groups, k=3, threshold=0.7)

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": float(r2),
        "ndcg@5": float(ndcg5),
        "ndcg@3": float(ndcg3),
        "precision@3": float(p_at_3)
    }


def train_linear_regression(X_train: np.ndarray, y_train: np.ndarray) -> LinearRegression:
    """Train Linear Regression baseline."""
    model = LinearRegression()
    model.fit(X_train, y_train)
    return model


def train_random_forest(X_train: np.ndarray, y_train: np.ndarray) -> RandomForestRegressor:
    """Train Random Forest model."""
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)
    return model


def train_hist_gradient_boosting(X_train: np.ndarray, y_train: np.ndarray) -> HistGradientBoostingRegressor:
    """Train HistGradientBoostingRegressor model."""
    model = HistGradientBoostingRegressor(
        max_iter=300,
        max_depth=10,
        learning_rate=0.1,
        min_samples_leaf=10,
        l2_regularization=1.0,
        random_state=42,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=20
    )
    model.fit(X_train, y_train)
    return model


def get_feature_importance(model, feature_names: List[str], top_n: int = 30) -> List[Dict[str, Any]]:
    """Extract feature importance from model."""
    if hasattr(model, 'feature_importances_'):
        importances = model.feature_importances_
    elif hasattr(model, 'coef_'):
        importances = np.abs(model.coef_)
    else:
        return []

    # Get top N features
    indices = np.argsort(importances)[::-1][:top_n]
    return [
        {"feature": feature_names[i], "importance": float(importances[i])}
        for i in indices
    ]


def load_training_data(data_dir: Path) -> Tuple[Dict, List[str]]:
    """Load training data splits and feature names."""
    # Load splits
    splits = {}
    for split_name in ["train", "val", "test"]:
        splits[split_name] = {
            "features": np.load(data_dir / f"{split_name}_features.npy"),
            "labels": np.load(data_dir / f"{split_name}_labels.npy"),
            "profile_ids": np.load(data_dir / f"{split_name}_profile_ids.npy"),
            "metadata": json.load(open(data_dir / f"{split_name}_metadata.json"))
        }

    # Load feature names
    feature_names = json.load(open(data_dir / "feature_names.json"))

    # Load generation metadata
    gen_meta = json.load(open(data_dir / "generation_metadata.json"))

    print(f"Loaded data:")
    for split_name, split_data in splits.items():
        print(f"  {split_name}: {split_data['features'].shape[0]} samples, "
              f"{len(set(split_data['profile_ids']))} profiles")

    return splits, feature_names, gen_meta


def main():
    """Main training pipeline."""
    print("=" * 60)
    print("ML MODEL TRAINING")
    print("=" * 60)

    data_dir = Path(__file__).resolve().parents[2] / "data" / "ml_training"
    model_dir = Path(__file__).resolve().parents[2] / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    # Load data
    splits, feature_names, gen_meta = load_training_data(data_dir)

    X_train = splits["train"]["features"]
    y_train = splits["train"]["labels"]
    train_groups = splits["train"]["profile_ids"]

    X_val = splits["val"]["features"]
    y_val = splits["val"]["labels"]
    val_groups = splits["val"]["profile_ids"]

    X_test = splits["test"]["features"]
    y_test = splits["test"]["labels"]
    test_groups = splits["test"]["profile_ids"]

    print(f"\nFeature dimension: {X_train.shape[1]}")
    print(f"Train samples: {X_train.shape[0]}")
    print(f"Val samples: {X_val.shape[0]}")
    print(f"Test samples: {X_test.shape[0]}")

    # Train models
    models = {}
    results = {}

    print("\n" + "-" * 60)
    print("Training Linear Regression (baseline)...")
    print("-" * 60)
    lr_model = train_linear_regression(X_train, y_train)
    models["linear_regression"] = lr_model
    lr_val_metrics = evaluate_model(lr_model, X_val, y_val, val_groups)
    lr_test_metrics = evaluate_model(lr_model, X_test, y_test, test_groups)
    results["linear_regression"] = {"val": lr_val_metrics, "test": lr_test_metrics}
    print(f"Val:  MAE={lr_val_metrics['mae']:.4f}, RMSE={lr_val_metrics['rmse']:.4f}, "
          f"R²={lr_val_metrics['r2']:.4f}, NDCG@5={lr_val_metrics['ndcg@5']:.4f}")
    print(f"Test: MAE={lr_test_metrics['mae']:.4f}, RMSE={lr_test_metrics['rmse']:.4f}, "
          f"R²={lr_test_metrics['r2']:.4f}, NDCG@5={lr_test_metrics['ndcg@5']:.4f}")

    print("\n" + "-" * 60)
    print("Training Random Forest...")
    print("-" * 60)
    rf_model = train_random_forest(X_train, y_train)
    models["random_forest"] = rf_model
    rf_val_metrics = evaluate_model(rf_model, X_val, y_val, val_groups)
    rf_test_metrics = evaluate_model(rf_model, X_test, y_test, test_groups)
    results["random_forest"] = {"val": rf_val_metrics, "test": rf_test_metrics}
    print(f"Val:  MAE={rf_val_metrics['mae']:.4f}, RMSE={rf_val_metrics['rmse']:.4f}, "
          f"R²={rf_val_metrics['r2']:.4f}, NDCG@5={rf_val_metrics['ndcg@5']:.4f}")
    print(f"Test: MAE={rf_test_metrics['mae']:.4f}, RMSE={rf_test_metrics['rmse']:.4f}, "
          f"R²={rf_test_metrics['r2']:.4f}, NDCG@5={rf_test_metrics['ndcg@5']:.4f}")

    print("\n" + "-" * 60)
    print("Training HistGradientBoostingRegressor...")
    print("-" * 60)
    hgb_model = train_hist_gradient_boosting(X_train, y_train)
    models["hist_gradient_boosting"] = hgb_model
    hgb_val_metrics = evaluate_model(hgb_model, X_val, y_val, val_groups)
    hgb_test_metrics = evaluate_model(hgb_model, X_test, y_test, test_groups)
    results["hist_gradient_boosting"] = {"val": hgb_val_metrics, "test": hgb_test_metrics}
    print(f"Val:  MAE={hgb_val_metrics['mae']:.4f}, RMSE={hgb_val_metrics['rmse']:.4f}, "
          f"R²={hgb_val_metrics['r2']:.4f}, NDCG@5={hgb_val_metrics['ndcg@5']:.4f}")
    print(f"Test: MAE={hgb_test_metrics['mae']:.4f}, RMSE={hgb_test_metrics['rmse']:.4f}, "
          f"R²={hgb_test_metrics['r2']:.4f}, NDCG@5={hgb_test_metrics['ndcg@5']:.4f}")

    # Select best model based on validation NDCG@5 (primary) and RMSE (secondary)
    print("\n" + "=" * 60)
    print("MODEL SELECTION")
    print("=" * 60)

    model_scores = []
    for name, metrics in results.items():
        val = metrics["val"]
        score = (val["ndcg@5"], -val["rmse"])  # Higher NDCG, lower RMSE
        model_scores.append((name, score, val))
        print(f"{name}: NDCG@5={val['ndcg@5']:.4f}, RMSE={val['rmse']:.4f}")

    # Sort by score (NDCG@5 descending, RMSE ascending)
    model_scores.sort(key=lambda x: x[1], reverse=True)
    best_model_name = model_scores[0][0]
    best_model = models[best_model_name]

    print(f"\nSelected best model: {best_model_name}")
    print(f"  Val NDCG@5: {model_scores[0][2]['ndcg@5']:.4f}")
    print(f"  Val RMSE:   {model_scores[0][2]['rmse']:.4f}")
    print(f"  Test NDCG@5: {results[best_model_name]['test']['ndcg@5']:.4f}")
    print(f"  Test RMSE:   {results[best_model_name]['test']['rmse']:.4f}")

    # Get feature importance for best model
    feature_importance = get_feature_importance(best_model, feature_names, top_n=50)

    # Save best model
    model_path = model_dir / "model.joblib"
    joblib.dump(best_model, model_path)
    print(f"\nSaved model to {model_path}")

    # Save model metadata
    model_metadata = {
        "model_type": best_model_name,
        "feature_names": feature_names,
        "feature_dim": len(feature_names),
        "training_timestamp": datetime.now().isoformat(),
        "random_seed": 42,
        "generation_metadata": gen_meta,
        "validation_metrics": results[best_model_name]["val"],
        "test_metrics": results[best_model_name]["test"],
        "all_model_results": results,
        "feature_importance": feature_importance,
        "model_params": best_model.get_params() if hasattr(best_model, 'get_params') else {}
    }

    metadata_path = model_dir / "model_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(model_metadata, f, indent=2, default=str)
    print(f"Saved metadata to {metadata_path}")

    # Also save all models for comparison
    for name, model in models.items():
        joblib.dump(model, model_dir / f"{name}.joblib")

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)
    print(f"Best model: {best_model_name}")
    print(f"Model saved: {model_path}")
    print(f"Metadata saved: {metadata_path}")

    return best_model_name, results[best_model_name]["test"]


if __name__ == "__main__":
    main()