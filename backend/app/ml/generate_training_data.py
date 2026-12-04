"""
Synthetic training data generation for weekend trip recommendation model.

Generates:
- ~2,000 diverse trip profiles (user preferences)
- 10,000-30,000 user-destination pairs with features and weak labels
- Train/val/test splits by trip profile ID (prevents data leakage)
"""

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from functools import lru_cache

# Set seeds for reproducibility
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)


@lru_cache(maxsize=1)
def _load_destinations() -> List[Dict]:
    """Load destinations from expanded JSON file."""
    path = Path(__file__).resolve().parents[2] / "data" / "destinations_expanded.json"
    with open(path, "r") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_origin_cities() -> List[Dict]:
    """Load origin cities from JSON file."""
    path = Path(__file__).resolve().parents[2] / "data" / "origin_cities.json"
    with open(path, "r") as f:
        return json.load(f)


# Trip profile generation parameters
BUDGET_RANGES = {
    "solo": (5000, 25000),
    "couple": (10000, 40000),
    "friends": (15000, 50000),
    "family": (20000, 80000)
}

DAYS_OPTIONS = [1, 2, 3, 4, 5]
PEOPLE_RANGES = {
    "solo": (1, 1),
    "couple": (2, 2),
    "friends": (3, 6),
    "family": (3, 6)
}

MAX_TRAVEL_HOURS_OPTIONS = [3, 4, 5, 6, 7, 8, 10, 12]

# Interest combinations for different user types
INTEREST_POOLS = {
    "mountains": ["mountains", "trekking", "nature", "peaceful", "photography", "camping", "village_life"],
    "adventure": ["adventure", "trekking", "water_sports", "paragliding", "rafting", "skiing", "snow"],
    "spiritual": ["spiritual", "temples", "pilgrimage", "peaceful", "meditation", "ghats", "ganga_aarti"],
    "wildlife": ["wildlife", "safari", "nature", "photography", "bird_watching", "ecology"],
    "culture": ["culture", "history", "heritage", "colonial", "palace", "ancient_democracy", "monasteries"],
    "relaxation": ["peaceful", "cafe_culture", "shopping", "food", "hot_springs", "boating"],
    "water": ["water_sports", "rafting", "boating", "lakes", "waterfalls", "river"],
    "snow": ["snow", "skiing", "cable_car", "glacier", "mountains"]
}

SEASON_INTERESTS = {
    "spring": ["mountains", "nature", "trekking", "photography", "waterfalls", "tea_gardens"],
    "summer": ["adventure", "water_sports", "rafting", "camping", "trekking", "paragliding"],
    "autumn": ["mountains", "trekking", "nature", "photography", "village_life", "harvest"],
    "winter": ["snow", "skiing", "cable_car", "hot_springs", "peaceful", "spiritual"]
}

START_DATES_2026 = [
    "2026-01-15", "2026-02-15", "2026-03-15", "2026-04-15", "2026-05-15",
    "2026-06-15", "2026-07-15", "2026-08-15", "2026-09-15", "2026-10-15",
    "2026-11-15", "2026-12-15"
]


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
        return "summer"


def generate_trip_profile(profile_id: int) -> Dict[str, Any]:
    """Generate a single diverse trip profile."""
    # Choose origin city
    origins = _load_origin_cities()
    origin = random.choice(origins)
    starting_location = origin["name"]

    # Choose relationship/group type
    relationship = random.choice(["solo", "couple", "friends", "family"])

    # Determine people count based on relationship
    min_people, max_people = PEOPLE_RANGES[relationship]
    people = random.randint(min_people, max_people)

    # Determine budget based on relationship and people
    min_budget, max_budget = BUDGET_RANGES[relationship]
    # Adjust budget for people count
    budget = random.randint(min_budget, max_budget)

    # Days
    days = random.choice(DAYS_OPTIONS)

    # Max travel hours
    max_travel_hours = random.choice(MAX_TRAVEL_HOURS_OPTIONS)

    # Start date and season
    start_date = random.choice(START_DATES_2026)
    season = get_season_from_date(start_date)

    # Generate interests based on season and relationship
    # Base interests from season
    season_interests = SEASON_INTERESTS.get(season, SEASON_INTERESTS["summer"])

    # Add some random interests from pools
    all_interests = []
    for pool in INTEREST_POOLS.values():
        all_interests.extend(pool)
    all_interests = list(set(all_interests))

    # Number of interests: 1-5
    n_interests = random.randint(1, 5)
    # Bias towards seasonal interests
    interests = random.sample(season_interests + all_interests, min(n_interests, len(season_interests) + len(all_interests)))
    interests = list(set(interests))[:n_interests]

    return {
        "profile_id": profile_id,
        "starting_location": starting_location,
        "relationship": relationship,
        "people": people,
        "budget": budget,
        "days": days,
        "max_travel_hours": max_travel_hours,
        "start_date": start_date,
        "season": season,
        "interests": interests
    }


def calculate_weak_label(user_profile: Dict[str, Any], destination: Dict[str, Any],
                          travel_estimate: Dict[str, Any], cost_estimate: Dict[str, Any]) -> float:
    """
    Calculate weak relevance label (0-1) for a user-destination pair.

    Components (weights sum to 1.0):
    - Interest cosine similarity: 0.30
    - Budget alignment: 0.25
    - Group compatibility: 0.15
    - Seasonal compatibility: 0.15
    - Travel convenience: 0.15
    """
    # 1. Interest overlap - use simple Jaccard-like similarity
    user_interests = set(user_profile.get("interests", []))
    dest_activities = set(destination.get("activities", []))
    if len(user_interests) == 0:
        interest_score = 0.0
    else:
        overlap = len(user_interests & dest_activities)
        interest_score = overlap / len(user_interests)

    # 2. Budget alignment
    budget = user_profile.get("budget", 15000)
    total_cost = cost_estimate.get("total", budget)
    if budget > 0:
        cost_ratio = total_cost / budget
        # Score is high when cost is well within budget, drops as it approaches/exceeds budget
        if cost_ratio <= 0.5:
            budget_score = 1.0
        elif cost_ratio <= 1.0:
            budget_score = 1.0 - 0.5 * (cost_ratio - 0.5) / 0.5  # Linear from 1.0 to 0.5
        elif cost_ratio <= 1.5:
            budget_score = 0.5 - 0.4 * (cost_ratio - 1.0) / 0.5  # Linear from 0.5 to 0.1
        else:
            budget_score = 0.1 * max(0, 1 - (cost_ratio - 1.5) / 2.0)  # Decays to near 0
    else:
        budget_score = 0.5

    # 3. Group compatibility
    relationship = user_profile.get("relationship", "couple")
    group_suit = destination.get("group_suitability", ["couple"])
    group_map = {
        "solo": "solo",
        "couple": "couple",
        "friends": "friends",
        "family": "family",
        "partner": "couple",
        "spouse": "couple"
    }
    user_group = group_map.get(relationship.lower(), "couple")
    group_score = 1.0 if user_group in group_suit else 0.3

    # 4. Seasonal compatibility
    user_season = user_profile.get("season", "summer")
    season_suit = destination.get("seasonal_suitability", ["summer"])
    season_score = 1.0 if user_season in season_suit else 0.3

    # 5. Travel convenience
    max_hours = user_profile.get("max_travel_hours", 8)
    actual_hours = travel_estimate.get("estimated_travel_hours", max_hours)
    if max_hours > 0:
        travel_ratio = actual_hours / max_hours
        if travel_ratio <= 0.5:
            travel_score = 1.0
        elif travel_ratio <= 1.0:
            travel_score = 1.0 - 0.5 * (travel_ratio - 0.5) / 0.5
        else:
            travel_score = max(0.1, 1.0 - travel_ratio * 0.5)
    else:
        travel_score = 0.5

    # Combine with weights
    label = (
        0.30 * interest_score +
        0.25 * budget_score +
        0.15 * group_score +
        0.15 * season_score +
        0.15 * travel_score
    )

    # Add small noise for realism (±0.05)
    noise = np.random.normal(0, 0.02)
    label = np.clip(label + noise, 0.0, 1.0)

    return float(label)


def generate_training_data(n_profiles: int = 2000) -> Tuple[np.ndarray, np.ndarray, List[int], List[Dict]]:
    """
    Generate training data.

    Returns:
        features: (N, 185) feature matrix
        labels: (N,) relevance labels
        profile_ids: List of profile IDs for each sample (for splitting)
        metadata: List of dicts with user_profile, destination, travel_estimate, cost_estimate
    """
    from app.ml.features import build_full_feature_vector
    from app.utils.distance import calculate_travel_estimate, calculate_cost

    destinations = _load_destinations()
    print(f"Loaded {len(destinations)} destinations")

    all_features = []
    all_labels = []
    all_profile_ids = []
    all_metadata = []

    for profile_id in range(n_profiles):
        if profile_id % 200 == 0:
            print(f"Generating profile {profile_id}/{n_profiles}...")

        user_profile = generate_trip_profile(profile_id)

        # Get eligible destinations (within max travel hours)
        origin = user_profile["starting_location"]
        max_hours = user_profile["max_travel_hours"]

        for dest in destinations:
            travel = calculate_travel_estimate(origin, dest)
            if travel["estimated_travel_hours"] > max_hours:
                continue

            cost = calculate_cost(dest, user_profile)

            # Build feature vector
            features = build_full_feature_vector(user_profile, dest, travel, cost)

            # Generate weak label
            label = calculate_weak_label(user_profile, dest, travel, cost)

            all_features.append(features)
            all_labels.append(label)
            all_profile_ids.append(profile_id)
            all_metadata.append({
                "profile_id": profile_id,
                "user_profile": user_profile,
                "destination_id": dest["id"],
                "destination_name": dest["name"],
                "travel_estimate": travel,
                "cost_estimate": cost,
                "label": label
            })

    features_array = np.array(all_features, dtype=np.float32)
    labels_array = np.array(all_labels, dtype=np.float32)

    print(f"Generated {len(features_array)} training samples from {n_profiles} profiles")
    print(f"Feature shape: {features_array.shape}")
    print(f"Label range: [{labels_array.min():.4f}, {labels_array.max():.4f}], mean: {labels_array.mean():.4f}")

    return features_array, labels_array, all_profile_ids, all_metadata


def split_by_profile(features: np.ndarray, labels: np.ndarray, profile_ids: List[int],
                     metadata: List[Dict],
                     train_ratio: float = 0.8, val_ratio: float = 0.1, test_ratio: float = 0.1) -> Dict:
    """
    Split data by profile ID to prevent data leakage.

    Returns dict with train/val/test splits.
    """
    assert abs(train_ratio + val_ratio + test_ratio - 1.0) < 1e-6

    unique_profiles = list(set(profile_ids))
    n_profiles = len(unique_profiles)

    # Shuffle profiles
    np.random.shuffle(unique_profiles)

    n_train = int(n_profiles * train_ratio)
    n_val = int(n_profiles * val_ratio)

    train_profiles = set(unique_profiles[:n_train])
    val_profiles = set(unique_profiles[n_train:n_train + n_val])
    test_profiles = set(unique_profiles[n_train + n_val:])

    # Build indices for each split
    train_indices = [i for i, pid in enumerate(profile_ids) if pid in train_profiles]
    val_indices = [i for i, pid in enumerate(profile_ids) if pid in val_profiles]
    test_indices = [i for i, pid in enumerate(profile_ids) if pid in test_profiles]

    splits = {
        "train": {
            "features": features[train_indices],
            "labels": labels[train_indices],
            "profile_ids": [profile_ids[i] for i in train_indices],
            "metadata": [metadata[i] for i in train_indices]
        },
        "val": {
            "features": features[val_indices],
            "labels": labels[val_indices],
            "profile_ids": [profile_ids[i] for i in val_indices],
            "metadata": [metadata[i] for i in val_indices]
        },
        "test": {
            "features": features[test_indices],
            "labels": labels[test_indices],
            "profile_ids": [profile_ids[i] for i in test_indices],
            "metadata": [metadata[i] for i in test_indices]
        }
    }

    print(f"\nSplit sizes:")
    for split_name, split_data in splits.items():
        print(f"  {split_name}: {len(split_data['features'])} samples ({len(set(split_data['profile_ids']))} profiles)")

    return splits


def save_splits(splits: Dict, output_dir: Path):
    """Save train/val/test splits to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)

    for split_name, split_data in splits.items():
        np.save(output_dir / f"{split_name}_features.npy", split_data["features"])
        np.save(output_dir / f"{split_name}_labels.npy", split_data["labels"])
        np.save(output_dir / f"{split_name}_profile_ids.npy", np.array(split_data["profile_ids"]))

        # Save metadata as JSON
        with open(output_dir / f"{split_name}_metadata.json", "w") as f:
            json.dump(split_data["metadata"], f, indent=2, default=str)

    # Save feature names
    from app.ml.features import get_feature_names
    feature_names = get_feature_names()
    with open(output_dir / "feature_names.json", "w") as f:
        json.dump(feature_names, f, indent=2)

    # Save generation metadata
    gen_meta = {
        "n_profiles": len(set(splits["train"]["profile_ids"] + splits["val"]["profile_ids"] + splits["test"]["profile_ids"])),
        "n_samples_total": sum(len(s["features"]) for s in splits.values()),
        "feature_dim": splits["train"]["features"].shape[1],
        "label_formula": "0.30*interest + 0.25*budget + 0.15*group + 0.15*season + 0.15*travel + noise",
        "random_seed": RANDOM_SEED,
        "splits": {k: len(v["features"]) for k, v in splits.items()}
    }
    with open(output_dir / "generation_metadata.json", "w") as f:
        json.dump(gen_meta, f, indent=2)

    print(f"\nSaved all splits to {output_dir}")


def load_splits(data_dir: Path) -> Dict:
    """Load saved splits from disk."""
    splits = {}
    for split_name in ["train", "val", "test"]:
        splits[split_name] = {
            "features": np.load(data_dir / f"{split_name}_features.npy"),
            "labels": np.load(data_dir / f"{split_name}_labels.npy"),
            "profile_ids": np.load(data_dir / f"{split_name}_profile_ids.npy").tolist(),
            "metadata": json.load(open(data_dir / f"{split_name}_metadata.json"))
        }
    return splits


def main():
    """Main generation script."""
    print("=" * 60)
    print("SYNTHETIC TRAINING DATA GENERATION")
    print("=" * 60)

    # Output directory
    output_dir = Path(__file__).resolve().parents[2] / "data" / "ml_training"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate data
    print(f"\nGenerating ~2000 trip profiles...")
    features, labels, profile_ids, metadata = generate_training_data(n_profiles=2000)

    # Split by profile ID
    print(f"\nSplitting by profile ID (80/10/10)...")
    splits = split_by_profile(features, labels, profile_ids, metadata)

    # Save
    print(f"\nSaving to {output_dir}...")
    save_splits(splits, output_dir)

    print("\n" + "=" * 60)
    print("DATA GENERATION COMPLETE")
    print("=" * 60)
    print(f"Train: {len(splits['train']['features'])} samples")
    print(f"Val:   {len(splits['val']['features'])} samples")
    print(f"Test:  {len(splits['test']['features'])} samples")
    print(f"Total: {sum(len(s['features']) for s in splits.values())} samples")


if __name__ == "__main__":
    main()