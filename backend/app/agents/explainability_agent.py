"""
Explainability Agent - Generates human-readable explanations for ML recommendations
and agent decisions.
"""

from typing import Dict, List, Any, Optional
from app.ml.model_service import explain_prediction, get_feature_importance


def generate_recommendation_explanation(destinations: List[Dict],
                                        profile: Dict[str, Any],
                                        top_n: int = 3) -> Dict[str, Any]:
    """
    Generate explanations for top recommended destinations.

    Args:
        destinations: Ranked destinations with scores
        profile: User profile
        top_n: Number of top destinations to explain

    Returns:
        Dict with explanations for each destination
    """
    explanations = []

    for i, dest in enumerate(destinations[:top_n]):
        if dest.get("score_source") != "ml_model":
            # Rule-based explanation
            exp = _explain_rule_based(dest, profile)
        else:
            # ML-based explanation
            travel = dest.get("travel_estimate")
            cost = dest.get("cost_estimate")
            if travel and cost:
                ml_exp = explain_prediction(profile, dest, travel, cost)
                exp = _format_ml_explanation(dest, ml_exp, profile)
            else:
                exp = _explain_rule_based(dest, profile)

        exp["rank"] = i + 1
        exp["destination_name"] = dest["name"]
        explanations.append(exp)

    return {
        "explained_count": len(explanations),
        "model_used": destinations[0].get("score_source", "unknown") if destinations else "none",
        "explanations": explanations,
        "global_feature_importance": get_feature_importance(10)
    }


def _explain_rule_based(dest: Dict, profile: Dict) -> Dict[str, Any]:
    """Generate explanation for rule-based scoring."""
    interest_match = dest.get("interest_match", 0)
    total_interests = len(profile.get("interests", []))
    rating = dest.get("rating", 4.0)
    travel_hours = dest.get("travel_hours", 6)
    max_hours = profile.get("max_travel_hours", 8)

    interest_pct = (interest_match / max(total_interests, 1)) * 100
    travel_pct = (1 - travel_hours / max(max_hours, 1)) * 100

    reasons = []
    if interest_match > 0:
        reasons.append(f"Matches {interest_match} of your {total_interests} interests ({interest_pct:.0f}%)")
    reasons.append(f"Rated {rating}/5.0 by travelers")
    reasons.append(f"{travel_hours}h travel from {profile.get('starting_location', 'your city')} ({travel_pct:.0f}% convenience)")

    if dest.get("group_suitability") and profile.get("relationship"):
        rel = profile["relationship"]
        if rel in dest["group_suitability"]:
            reasons.append(f"Great for {rel} trips")

    return {
        "method": "rule_based",
        "score": dest.get("score", 0),
        "score_breakdown": {
            "interest_match": f"{interest_match}/{total_interests}",
            "rating": f"{rating}/5.0",
            "travel_convenience": f"{travel_hours}h / {max_hours}h max"
        },
        "key_reasons": reasons,
        "summary": f"Recommended because it matches your interests ({interest_pct:.0f}%), has high ratings ({rating}/5), and is within your travel time limit."
    }


def _format_ml_explanation(dest: Dict, ml_exp: Dict, profile: Dict) -> Dict[str, Any]:
    """Format ML explanation into human-readable form."""
    top_features = ml_exp.get("top_features", [])[:5]

    # Translate technical feature names to human readable
    feature_translations = {
        "interact_interest_cosine": "Interest similarity with destination",
        "interact_budget_align": "Budget compatibility",
        "interact_group_compat": "Group type suitability",
        "interact_season_compat": "Seasonal suitability",
        "interact_travel_ratio": "Travel time convenience",
        "interact_cost_ratio": "Cost vs budget ratio",
        "user_budget_ppd": "Your budget per person per day",
        "user_days": "Trip duration",
        "user_people": "Group size",
        "dest_rating": "Destination rating",
        "dest_altitude": "Destination altitude",
        "dest_hotel_cost": "Hotel cost level",
        "dest_food_cost": "Food cost level"
    }

    reasons = []
    for feat in top_features:
        name = feat["feature"]
        contribution = feat["contribution"]
        if contribution > 0.01:  # Only meaningful contributions
            readable = feature_translations.get(name, name.replace("_", " ").title())
            reasons.append(f"{readable} (impact: {contribution:.3f})")

    # Add simple summary reasons
    simple_reasons = []
    if dest.get("interest_match", 0) > 0:
        simple_reasons.append(f"Matches {dest['interest_match']} of your interests")
    if dest.get("rating", 0) >= 4.5:
        simple_reasons.append("Highly rated destination (4.5+/5)")
    travel = dest.get("travel_estimate", {})
    if travel.get("estimated_travel_hours", 999) <= profile.get("max_travel_hours", 8):
        simple_reasons.append(f"Within your {profile.get('max_travel_hours', 8)}h travel limit")

    cost = dest.get("cost_estimate", {})
    if cost.get("status") == "within_budget":
        simple_reasons.append("Fits within your budget")

    # Build summary with fallback for empty reasons
    top_factor_names = [r.split(' (')[0] for r in reasons[:3]] if reasons else []
    if not top_factor_names and simple_reasons:
        top_factor_names = simple_reasons[:3]
    if not top_factor_names:
        top_factor_names = ["interest match", "rating", "travel convenience"]

    return {
        "method": "ml_model",
        "model_type": ml_exp.get("model_type", "gradient_boosting"),
        "predicted_score": ml_exp.get("predicted_score", 0),
        "top_contributing_features": [
            {"feature": f["feature"], "contribution": f["contribution"]}
            for f in top_features
        ],
        "key_reasons": simple_reasons if simple_reasons else reasons[:3],
        "technical_reasons": reasons,
        "summary": f"ML model predicts {ml_exp.get('predicted_score', 0):.1%} relevance. "
                   f"Top factors: {', '.join(top_factor_names)}."
    }


def generate_agent_trace(agent_name: str, input_summary: Dict, output_summary: Dict,
                         execution_time_ms: float, success: bool = True,
                         error: str = None) -> Dict[str, Any]:
    """
    Generate a trace entry for an agent execution.

    Args:
        agent_name: Name of the agent
        input_summary: Summary of inputs
        output_summary: Summary of outputs
        execution_time_ms: Execution time in milliseconds
        success: Whether execution succeeded
        error: Error message if failed

    Returns:
        Trace entry dict
    """
    trace = {
        "agent": agent_name,
        "timestamp": __import__("datetime").datetime.now().isoformat(),
        "execution_time_ms": round(execution_time_ms, 2),
        "success": success,
        "input_summary": input_summary,
        "output_summary": output_summary
    }

    if error:
        trace["error"] = error

    return trace


def format_agent_traces(traces: List[Dict]) -> Dict[str, Any]:
    """
    Format agent traces for API response.

    Returns:
        Dict with formatted traces and summary
    """
    total_time = sum(t.get("execution_time_ms", 0) for t in traces)
    successful = sum(1 for t in traces if t.get("success", False))
    failed = len(traces) - successful

    return {
        "total_agents": len(traces),
        "successful": successful,
        "failed": failed,
        "total_execution_time_ms": round(total_time, 2),
        "traces": traces,
        "summary": f"{successful}/{len(traces)} agents completed in {total_time:.0f}ms"
    }


def get_model_info() -> Dict[str, Any]:
    """Get information about the loaded ML model."""
    from app.ml.model_service import load_model_metadata, is_model_available

    if not is_model_available():
        return {"available": False, "message": "No ML model loaded"}

    meta = load_model_metadata()
    return {
        "available": True,
        "model_type": meta.get("model_type", "unknown"),
        "feature_count": meta.get("feature_dim", 0),
        "training_date": meta.get("training_timestamp", "unknown"),
        "validation_metrics": meta.get("validation_metrics", {}),
        "test_metrics": meta.get("test_metrics", {}),
        "top_features": get_feature_importance(10)
    }