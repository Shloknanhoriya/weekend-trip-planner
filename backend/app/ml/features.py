"""
Feature engineering pipeline for ML recommendation model.
Shared between training and inference to ensure consistency.
"""

import json
import math
from pathlib import Path
from typing import Dict, List, Any, Optional
import numpy as np
from functools import lru_cache

# Load reference data
@lru_cache(maxsize=1)
def _load_destinations() -> List[Dict]:
    path = Path(__file__).resolve().parents[2] / "data" / "destinations_expanded.json"
    with open(path, "r") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_origin_cities() -> List[Dict]:
    path = Path(__file__).resolve().parents[2] / "data" / "origin_cities.json"
    with open(path, "r") as f:
        return json.load(f)


# All possible activity tags in the dataset
ALL_ACTIVITIES = [
    "mountains", "peaceful", "trekking", "nature", "spiritual", "adventure",
    "snow", "water_sports", "wildlife", "safari", "photography", "colonial",
    "shopping", "waterfalls", "lakes", "boating", "camping", "cafe_culture",
    "temples", "gurudwara", "river", "history", "culture", "tea_gardens",
    "paragliding", "skiing", "cable_car", "hot_springs", "glacier", "pilgrimage",
    "village_life", "apple_orchards", "bird_watching", "heritage", "trade",
    "trout_fishing", "homestays", "ancient_democracy", "monasteries", "border",
    "confluence", "ghats", "ganga_aarti", "education", "food", "caves",
    "palace", "ecology", "rafting"
]

# All destination categories
ALL_CATEGORIES = [
    "Hill Station", "Adventure & Spiritual", "Lake District", "Wildlife",
    "Spiritual", "Nature", "City", "Water Sports", "Ski Resort",
    "National Park", "Cold Desert", "Valley", "Village", "Trek", "Town"
]

# Group types
GROUP_TYPES = ["solo", "couple", "friends", "family"]

# Seasons
SEASONS = ["spring", "summer", "autumn", "winter"]

# Cost tiers
COST_TIERS = ["budget", "mid", "premium"]


def encode_activities(activities: List[str]) -> np.ndarray:
    """Multi-hot encode activity list."""
    encoding = np.zeros(len(ALL_ACTIVITIES), dtype=np.float32)
    for i, act in enumerate(ALL_ACTIVITIES):
        if act in activities:
            encoding[i] = 1.0
    return encoding


def encode_category(category: str) -> np.ndarray:
    """One-hot encode category."""
    encoding = np.zeros(len(ALL_CATEGORIES), dtype=np.float32)
    try:
        idx = ALL_CATEGORIES.index(category)
        encoding[idx] = 1.0
    except ValueError:
        pass
    return encoding


def encode_group_suitability(suitability: List[str]) -> np.ndarray:
    """Multi-hot encode group suitability."""
    encoding = np.zeros(len(GROUP_TYPES), dtype=np.float32)
    for i, gt in enumerate(GROUP_TYPES):
        if gt in suitability:
            encoding[i] = 1.0
    return encoding


def encode_seasonal_suitability(suitability: List[str]) -> np.ndarray:
    """Multi-hot encode seasonal suitability."""
    encoding = np.zeros(len(SEASONS), dtype=np.float32)
    for i, s in enumerate(SEASONS):
        if s in suitability:
            encoding[i] = 1.0
    return encoding


def encode_cost_tier(tier: str) -> np.ndarray:
    """Ordinal encode cost tier."""
    encoding = np.zeros(len(COST_TIERS), dtype=np.float32)
    try:
        idx = COST_TIERS.index(tier)
        encoding[idx] = 1.0
    except ValueError:
        pass
    return encoding


def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(np.dot(vec1, vec2) / (norm1 * norm2))


def get_season_from_date(date_str: str) -> str:
    """Extract season from ISO date string (YYYY-MM-DD)."""
    try:
        month = int(date_str.split("-")[1])
        if month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        elif month in [9, 10, 11]:
            return "autumn"
        else:
            return "winter"
    except (IndexError, ValueError):
        return "summer"  # default


def build_user_features(profile: Dict[str, Any]) -> np.ndarray:
    """
    Build feature vector for user profile.

    Expected profile keys:
    - interests: List[str]
    - budget: float
    - days: int
    - people: int
    - relationship: str (maps to group type)
    - max_travel_hours: float
    - start_date: str (ISO format)
    - starting_location: str (city name)
    """
    features = []

    # Interest encoding (multi-hot)
    user_activities = profile.get("interests", [])
    user_act_vec = encode_activities(user_activities)
    features.extend(user_act_vec)

    # Budget per person per day
    budget = profile.get("budget", 15000)
    people = profile.get("people", 2)
    days = profile.get("days", 2)
    budget_per_person_per_day = budget / (people * days) if people * days > 0 else 0
    features.append(budget_per_person_per_day / 5000.0)  # normalize

    # Trip duration
    features.append(min(days, 7) / 7.0)  # normalize to max 7 days

    # Number of travelers
    features.append(min(people, 8) / 8.0)  # normalize to max 8

    # Group type encoding
    relationship = profile.get("relationship", "couple")
    # Map relationship to group type
    group_map = {
        "solo": "solo",
        "couple": "couple",
        "friends": "friends",
        "family": "family",
        "partner": "couple",
        "spouse": "couple"
    }
    group_type = group_map.get(relationship.lower(), "couple")
    group_vec = np.zeros(len(GROUP_TYPES))
    try:
        group_vec[GROUP_TYPES.index(group_type)] = 1.0
    except ValueError:
        group_vec[1] = 1.0  # default couple
    features.extend(group_vec)

    # Max travel hours (normalized)
    max_hours = profile.get("max_travel_hours", 8)
    features.append(min(max_hours, 12) / 12.0)

    # Season encoding
    start_date = profile.get("start_date", "2026-06-01")
    season = get_season_from_date(start_date)
    season_vec = np.zeros(len(SEASONS))
    try:
        season_vec[SEASONS.index(season)] = 1.0
    except ValueError:
        season_vec[1] = 1.0  # default summer
    features.extend(season_vec)

    # Origin city (simplified - could add encoding for major cities)
    # For now, just a placeholder
    features.append(0.0)

    return np.array(features, dtype=np.float32)


def build_destination_features(dest: Dict[str, Any]) -> np.ndarray:
    """Build feature vector for destination."""
    features = []

    # Activity encoding
    dest_activities = dest.get("activities", [])
    dest_act_vec = encode_activities(dest_activities)
    features.extend(dest_act_vec)

    # Category encoding
    category = dest.get("category", "Hill Station")
    cat_vec = encode_category(category)
    features.extend(cat_vec)

    # Rating (normalized 0-1)
    rating = dest.get("rating", 4.0)
    features.append(rating / 5.0)

    # Cost tier
    cost_tier = dest.get("cost_tier", "mid")
    cost_vec = encode_cost_tier(cost_tier)
    features.extend(cost_vec)

    # Group suitability
    group_suit = dest.get("group_suitability", ["couple"])
    group_vec = encode_group_suitability(group_suit)
    features.extend(group_vec)

    # Seasonal suitability
    season_suit = dest.get("seasonal_suitability", ["summer"])
    season_vec = encode_seasonal_suitability(season_suit)
    features.extend(season_vec)

    # Altitude (normalized)
    altitude = dest.get("altitude_m", 1000)
    features.append(min(altitude, 5000) / 5000.0)

    # Popularity
    is_popular = 1.0 if dest.get("is_popular", False) else 0.0
    features.append(is_popular)

    # Estimated costs (normalized)
    hotel = dest.get("estimated_hotel_per_night", 1200)
    food = dest.get("estimated_food_per_day", 500)
    activity = dest.get("estimated_activity_cost", 300)
    features.append(min(hotel, 5000) / 5000.0)
    features.append(min(food, 2000) / 2000.0)
    features.append(min(activity, 5000) / 5000.0)

    return np.array(features, dtype=np.float32)


def build_interaction_features(user_features: np.ndarray,
                                dest_features: np.ndarray,
                                user_profile: Dict[str, Any],
                                destination: Dict[str, Any]) -> np.ndarray:
    """
    Build interaction features between user and destination.
    These capture the relationship between user preferences and destination attributes.
    """
    features = []

    # Interest overlap (cosine similarity)
    n_acts = len(ALL_ACTIVITIES)
    user_acts = user_features[:n_acts]
    dest_acts = dest_features[:n_acts]
    interest_sim = cosine_similarity(user_acts, dest_acts)
    features.append(interest_sim)

    # Interest match count
    interest_match = int(np.sum((user_acts > 0) & (dest_acts > 0)))
    features.append(interest_match / max(len(ALL_ACTIVITIES), 1))

    # Budget compatibility
    budget_ppd = user_features[n_acts] * 5000  # denormalize
    dest_cost_tier_idx = np.argmax(dest_features[n_acts + len(ALL_CATEGORIES) + 1:
                                                  n_acts + len(ALL_CATEGORIES) + 1 + len(COST_TIERS)])
    # budget tier alignment: 0=budget, 1=mid, 2=premium
    budget_tier_estimate = min(int(budget_ppd / 2000), 2)
    budget_alignment = 1.0 - abs(budget_tier_estimate - dest_cost_tier_idx) / 2.0
    features.append(budget_alignment)

    # Group compatibility
    n_cat = len(ALL_CATEGORIES)
    user_group_start = n_acts + 1 + 1 + 1 + len(GROUP_TYPES)  # after acts, budget_ppd, days, people
    user_group = user_features[user_group_start:user_group_start + len(GROUP_TYPES)]
    dest_group_start = n_acts + n_cat + 1 + len(COST_TIERS)
    dest_group = dest_features[dest_group_start:dest_group_start + len(GROUP_TYPES)]
    group_compat = cosine_similarity(user_group, dest_group)
    features.append(group_compat)

    # Seasonal compatibility
    user_season_start = user_group_start + len(GROUP_TYPES) + 1  # +1 for max_hours
    user_season = user_features[user_season_start:user_season_start + len(SEASONS)]
    dest_season_start = dest_group_start + len(GROUP_TYPES)
    dest_season = dest_features[dest_season_start:dest_season_start + len(SEASONS)]
    season_compat = cosine_similarity(user_season, dest_season)
    features.append(season_compat)

    # Travel time constraint (will be filled in by caller with actual travel estimate)
    features.append(0.0)  # placeholder for travel_time_ratio

    # Cost ratio (estimated cost / budget)
    features.append(0.0)  # placeholder for cost_ratio

    return np.array(features, dtype=np.float32)


def build_full_feature_vector(user_profile: Dict[str, Any],
                               destination: Dict[str, Any],
                               travel_estimate: Dict[str, Any],
                               cost_estimate: Dict[str, Any]) -> np.ndarray:
    """
    Build complete feature vector for a user-destination pair.
    This is the main function used for both training and inference.
    """
    user_feats = build_user_features(user_profile)
    dest_feats = build_destination_features(destination)
    interaction_feats = build_interaction_features(user_feats, dest_feats, user_profile, destination)

    # Fill in travel and cost interaction features
    # Travel time ratio
    max_hours = user_profile.get("max_travel_hours", 8)
    actual_hours = travel_estimate.get("routing_baseline_hours", travel_estimate.get("estimated_travel_hours", max_hours))
    travel_ratio = min(actual_hours / max_hours, 2.0) if max_hours > 0 else 1.0
    interaction_feats[-2] = travel_ratio

    # Cost ratio
    budget = user_profile.get("budget", 15000)
    actual_cost = cost_estimate.get("total", budget)
    cost_ratio = min(actual_cost / budget, 2.0) if budget > 0 else 1.0
    interaction_feats[-1] = cost_ratio

    # Concatenate all features
    full_vector = np.concatenate([user_feats, dest_feats, interaction_feats])

    return full_vector


def get_feature_names() -> List[str]:
    """Get human-readable names for all features in order."""
    names = []

    # User features
    names.extend([f"user_act_{act}" for act in ALL_ACTIVITIES])
    names.append("user_budget_ppd")
    names.append("user_days")
    names.append("user_people")
    names.extend([f"user_group_{gt}" for gt in GROUP_TYPES])
    names.append("user_max_hours")
    names.extend([f"user_season_{s}" for s in SEASONS])
    names.append("user_origin_placeholder")

    # Destination features
    names.extend([f"dest_act_{act}" for act in ALL_ACTIVITIES])
    names.extend([f"dest_cat_{cat}" for cat in ALL_CATEGORIES])
    names.append("dest_rating")
    names.extend([f"dest_cost_{tier}" for tier in COST_TIERS])
    names.extend([f"dest_group_{gt}" for gt in GROUP_TYPES])
    names.extend([f"dest_season_{s}" for s in SEASONS])
    names.append("dest_altitude")
    names.append("dest_popular")
    names.append("dest_hotel_cost")
    names.append("dest_food_cost")
    names.append("dest_activity_cost")

    # Interaction features
    names.append("interact_interest_cosine")
    names.append("interact_interest_match")
    names.append("interact_budget_align")
    names.append("interact_group_compat")
    names.append("interact_season_compat")
    names.append("interact_travel_ratio")
    names.append("interact_cost_ratio")

    return names


def get_feature_vector_dim() -> int:
    """Get total feature vector dimension."""
    return (len(ALL_ACTIVITIES) + 1 + 1 + 1 + len(GROUP_TYPES) + 1 + len(SEASONS) + 1 +  # user
            len(ALL_ACTIVITIES) + len(ALL_CATEGORIES) + 1 + len(COST_TIERS) + len(GROUP_TYPES) + len(SEASONS) + 4 +  # dest
            6)  # interaction


if __name__ == "__main__":
    # Test feature building
    print(f"Feature dimension: {get_feature_vector_dim()}")
    print(f"Feature names count: {len(get_feature_names())}")

    # Test with sample data
    profile = {
        "interests": ["mountains", "trekking", "nature"],
        "budget": 20000,
        "days": 3,
        "people": 2,
        "relationship": "couple",
        "max_travel_hours": 6,
        "start_date": "2026-06-15",
        "starting_location": "Delhi"
    }

    dest = _load_destinations()[0]  # Dharamshala

    from app.utils.distance import calculate_travel_estimate, calculate_cost
    travel = calculate_travel_estimate("Delhi", dest)
    cost = calculate_cost(dest, profile)

    vec = build_full_feature_vector(profile, dest, travel, cost)
    print(f"Feature vector shape: {vec.shape}")
    print(f"First 10 features: {vec[:10]}")
    print(f"Interest cosine: {vec[-6]}")
    print(f"Budget alignment: {vec[-4]}")
    print(f"Travel ratio: {vec[-2]}")
    print(f"Cost ratio: {vec[-1]}")