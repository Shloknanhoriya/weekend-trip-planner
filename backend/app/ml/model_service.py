"""
ML Model Service for loading and running inference with the trained recommendation model.
"""

import joblib
import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Optional
from functools import lru_cache

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"


@lru_cache(maxsize=1)
def load_model():
    """Load the trained model from disk."""
    model_path = MODEL_DIR / "model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Model not found at {model_path}")
    return joblib.load(model_path)


@lru_cache(maxsize=1)
def load_model_metadata() -> Dict[str, Any]:
    """Load model metadata."""
    meta_path = MODEL_DIR / "model_metadata.json"
    if not meta_path.exists():
        return {}
    with open(meta_path, "r") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_feature_names() -> List[str]:
    """Load feature names."""
    meta = load_model_metadata()
    return meta.get("feature_names", [])


def predict_relevance(user_profile: Dict[str, Any],
                      destination: Dict[str, Any],
                      travel_estimate: Dict[str, Any],
                      cost_estimate: Dict[str, Any]) -> float:
    """
    Predict relevance score for a user-destination pair using the ML model.

    Returns:
        Predicted relevance score (0-1)
    """
    from app.ml.features import build_full_feature_vector

    # Build feature vector
    features = build_full_feature_vector(user_profile, destination, travel_estimate, cost_estimate)

    # Load model and predict
    model = load_model()
    score = model.predict(features.reshape(1, -1))[0]

    # Clip to valid range
    return float(np.clip(score, 0.0, 1.0))


def predict_batch(pairs: List[Dict[str, Any]]) -> List[float]:
    """
    Predict relevance scores for multiple user-destination pairs.

    Args:
        pairs: List of dicts with keys: user_profile, destination, travel_estimate, cost_estimate

    Returns:
        List of predicted scores
    """
    from app.ml.features import build_full_feature_vector

    features_list = []
    for pair in pairs:
        features = build_full_feature_vector(
            pair["user_profile"],
            pair["destination"],
            pair["travel_estimate"],
            pair["cost_estimate"]
        )
        features_list.append(features)

    X = np.array(features_list)
    model = load_model()
    scores = model.predict(X)

    return [float(np.clip(s, 0.0, 1.0)) for s in scores]


def get_feature_importance(top_n: int = 20) -> List[Dict[str, Any]]:
    """Get top N feature importances from the model.

    Uses permutation importance (calculated during training) which reflects
    actual feature contribution to model performance, not the built-in
    feature_importance which is all zeros for HistGradientBoosting.

    Returns normalized format with 'importance' field for compatibility.
    """
    meta = load_model_metadata()
    # Use permutation_importance which has actual calculated values
    importance = meta.get("permutation_importance", [])
    if not importance:
        # Fallback to feature_importance (may be zeros)
        importance = meta.get("feature_importance", [])

    # Normalize format: ensure each entry has 'feature' and 'importance' fields
    normalized = []
    for item in importance[:top_n]:
        if isinstance(item, dict):
            if "importance_mean" in item:
                # permutation_importance format
                normalized.append({
                    "feature": item.get("feature", ""),
                    "importance": item.get("importance_mean", 0),
                    "importance_std": item.get("importance_std", 0)
                })
            elif "importance" in item:
                # feature_importance format
                normalized.append(item)

    return normalized


def explain_prediction(user_profile: Dict[str, Any],
                       destination: Dict[str, Any],
                       travel_estimate: Dict[str, Any],
                       cost_estimate: Dict[str, Any],
                       top_k: int = 10) -> Dict[str, Any]:
    """
    Generate explanation for a prediction using feature importance.

    Returns:
        Dict with prediction score and top contributing features
    """
    score = predict_relevance(user_profile, destination, travel_estimate, cost_estimate)

    # Feature importance not available without permutation computation
    # The explainability agent will use fallback human-readable reasons
    return {
        "predicted_score": score,
        "top_features": [],
        "model_type": load_model_metadata().get("model_type", "unknown")
    }


def is_model_available() -> bool:
    """Check if model is loaded and available."""
    try:
        load_model()
        return True
    except Exception:
        return False


# For backward compatibility with rule-based scoring
def rule_based_score(destinations: List[Dict], profile: Dict) -> List[Dict]:
    """
    Original rule-based scoring as fallback.
    """
    for d in destinations:
        interest_score = d.get("interest_match", 0) / max(len(profile.get("interests", [])), 1)
        rating_score = d.get("rating", 4.0) / 5.0
        travel_score = 1 - (d.get("travel_hours", 6) / max(profile.get("max_travel_hours", 8), 1))

        d["score"] = (
            interest_score * 0.5 +
            rating_score * 0.3 +
            travel_score * 0.2
        )
        d["score_source"] = "rule_based"

    destinations.sort(key=lambda x: x["score"], reverse=True)
    return destinations