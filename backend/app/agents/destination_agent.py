"""
Destination Agent - Finds eligible destinations using expanded dataset and origin-specific travel estimates.
"""

import json
from pathlib import Path
from functools import lru_cache
from app.utils.distance import filter_destinations_by_travel_time, calculate_travel_estimate


@lru_cache(maxsize=1)
def _load_destinations():
    """Load expanded destinations from JSON file."""
    path = Path(__file__).resolve().parents[2] / "data" / "destinations_expanded.json"
    with open(path, "r") as f:
        return json.load(f)


def find_destinations(profile):
    """
    Find destinations matching user profile.

    Args:
        profile: User profile with starting_location, max_travel_hours, interests, etc.

    Returns:
        List of destinations with travel estimates and interest match
    """
    destinations = _load_destinations()

    # Filter by travel time from user's origin
    origin = profile["starting_location"]
    max_hours = profile["max_travel_hours"]

    interests = set(profile.get("interests", []))
    candidates = []
    for dest in destinations:
        interest_match = len(interests.intersection(dest.get("activities", [])))
        if interest_match:
            candidates.append({**dest, "interest_match": interest_match})
    return filter_destinations_by_travel_time(candidates, origin, max_hours, profile=profile)


def get_all_destinations():
    """Get all destinations (for admin/debug)."""
    return _load_destinations()


def get_destination_by_id(dest_id: str):
    """Get a specific destination by ID."""
    destinations = _load_destinations()
    for dest in destinations:
        if dest["id"] == dest_id:
            return dest
    return None