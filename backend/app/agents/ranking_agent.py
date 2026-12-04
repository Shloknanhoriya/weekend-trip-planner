"""
Ranking Agent - Uses ML model for destination ranking with rule-based fallback.
"""

from app.utils.distance import calculate_travel_estimate, calculate_cost
from app.ml.model_service import predict_relevance, rule_based_score, is_model_available


def rank_destinations(destinations, profile):
    """
    Rank destinations using ML model with rule-based fallback.

    Args:
        destinations: List of destination dicts (with travel_estimate from destination_agent)
        profile: User profile dict

    Returns:
        Ranked destinations with ML scores
    """
    # Try ML-based ranking first
    if is_model_available():
        try:
            return _ml_rank_destinations(destinations, profile)
        except Exception as e:
            print(f"ML ranking failed, falling back to rule-based: {e}")
            return rule_based_score(destinations, profile)
    else:
        return rule_based_score(destinations, profile)


def _ml_rank_destinations(destinations, profile):
    """Rank using trained ML model."""
    ranked = []

    for dest in destinations:
        # Get travel estimate if not already present
        if "travel_estimate" not in dest:
            travel = calculate_travel_estimate(profile["starting_location"], dest)
        else:
            travel = dest["travel_estimate"]

        # Get cost estimate
        baseline = travel.get("routing_baseline_hours", dest.get("travel_hours", 6))
        cost = calculate_cost({**dest, "travel_hours": baseline}, profile)

        # Predict relevance using ML model
        ml_score = predict_relevance(profile, dest, travel, cost)

        # Create result with both scores
        result = dest.copy()
        result["ml_score"] = ml_score
        result["score"] = ml_score  # Use ML score as primary
        result["score_source"] = "ml_model"
        result["travel_estimate"] = travel
        result["cost_estimate"] = cost

        ranked.append(result)

    # Sort by ML score (descending)
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked


def rank_with_explanation(destinations, profile):
    """
    Rank destinations and include explanation for top results.
    """
    from app.ml.model_service import explain_prediction

    ranked = rank_destinations(destinations, profile)

    # Add explanations for top 5
    for i, dest in enumerate(ranked[:5]):
        if dest.get("score_source") == "ml_model":
            travel = dest.get("travel_estimate")
            cost = dest.get("cost_estimate")
            if travel and cost:
                explanation = explain_prediction(profile, dest, travel, cost)
                dest["explanation"] = explanation

    return ranked