"""
Accommodation Agent - Suggests accommodation options based on budget, group type, and destination.
"""

from typing import Dict, List, Any


# Accommodation options by cost tier
ACCOMMODATION_OPTIONS = {
    "budget": {
        "solo": [
            {"type": "hostel_dorm", "name": "Hostel Dormitory", "price_per_night": 500, "amenities": ["wifi", "shared_bathroom", "locker"]},
            {"type": "budget_hotel", "name": "Budget Hotel Room", "price_per_night": 1000, "amenities": ["wifi", "private_bathroom", "breakfast"]},
            {"type": "homestay", "name": "Local Homestay", "price_per_night": 800, "amenities": ["home_cooked_meals", "local_experience", "wifi"]}
        ],
        "couple": [
            {"type": "budget_hotel", "name": "Budget Hotel Room", "price_per_night": 1200, "amenities": ["wifi", "private_bathroom", "breakfast", "ac"]},
            {"type": "homestay", "name": "Private Homestay Room", "price_per_night": 1000, "amenities": ["home_cooked_meals", "local_experience", "wifi"]},
            {"type": "guesthouse", "name": "Guesthouse Room", "price_per_night": 900, "amenities": ["wifi", "private_bathroom", "mountain_view"]}
        ],
        "friends": [
            {"type": "hostel_private", "name": "Hostel Private Room (4-6 beds)", "price_per_night": 600, "amenities": ["wifi", "shared_bathroom", "locker"]},
            {"type": "budget_hotel", "name": "Budget Hotel (2 rooms)", "price_per_night": 2000, "amenities": ["wifi", "private_bathroom", "breakfast"]},
            {"type": "homestay", "name": "Group Homestay", "price_per_night": 1500, "amenities": ["home_cooked_meals", "common_area", "wifi"]}
        ],
        "family": [
            {"type": "budget_hotel", "name": "Family Budget Hotel", "price_per_night": 1800, "amenities": ["wifi", "private_bathroom", "breakfast", "extra_bed"]},
            {"type": "homestay", "name": "Family Homestay", "price_per_night": 1500, "amenities": ["home_cooked_meals", "kitchen_access", "wifi", "garden"]},
            {"type": "guesthouse", "name": "Guesthouse Suite", "price_per_night": 2000, "amenities": ["wifi", "private_bathroom", "kitchenette", "mountain_view"]}
        ]
    },
    "mid": {
        "solo": [
            {"type": "boutique_hotel", "name": "Boutique Hotel Room", "price_per_night": 2500, "amenities": ["wifi", "private_bathroom", "breakfast", "ac", "room_service"]},
            {"type": "resort", "name": "Mountain Resort Room", "price_per_night": 3000, "amenities": ["wifi", "private_bathroom", "breakfast", "spa_access", "view"]},
            {"type": "premium_homestay", "name": "Premium Homestay", "price_per_night": 2000, "amenities": ["home_cooked_meals", "private_bathroom", "wifi", "guided_tours"]}
        ],
        "couple": [
            {"type": "boutique_hotel", "name": "Romantic Boutique Hotel", "price_per_night": 3500, "amenities": ["wifi", "private_bathroom", "breakfast", "ac", "balcony", "candlelight_dinner"]},
            {"type": "resort", "name": "Couples Mountain Resort", "price_per_night": 4000, "amenities": ["wifi", "private_bathroom", "breakfast", "spa", "private_balcony", "view"]},
            {"type": "heritage", "name": "Heritage Property Room", "price_per_night": 3000, "amenities": ["wifi", "private_bathroom", "breakfast", "history_tour", "garden"]}
        ],
        "friends": [
            {"type": "boutique_hotel", "name": "Boutique Hotel (2 rooms)", "price_per_night": 5000, "amenities": ["wifi", "private_bathroom", "breakfast", "common_area"]},
            {"type": "resort", "name": "Group Resort Cottage", "price_per_night": 4500, "amenities": ["wifi", "private_bathroom", "breakfast", "bonfire", "games"]},
            {"type": "villa", "name": "Shared Villa", "price_per_night": 4000, "amenities": ["wifi", "kitchen", "common_area", "parking", "garden"]}
        ],
        "family": [
            {"type": "resort", "name": "Family Resort Suite", "price_per_night": 5000, "amenities": ["wifi", "private_bathroom", "breakfast", "kids_club", "pool", "activities"]},
            {"type": "villa", "name": "Private Villa", "price_per_night": 4500, "amenities": ["wifi", "kitchen", "multiple_rooms", "garden", "parking"]},
            {"type": "heritage", "name": "Heritage Family Suite", "price_per_night": 4000, "amenities": ["wifi", "private_bathroom", "breakfast", "history_tour", "large_rooms"]}
        ]
    },
    "premium": {
        "solo": [
            {"type": "luxury_hotel", "name": "Luxury Hotel Suite", "price_per_night": 8000, "amenities": ["wifi", "private_bathroom", "breakfast", "ac", "butler", "spa", "fine_dining"]},
            {"type": "luxury_resort", "name": "Luxury Mountain Resort", "price_per_night": 10000, "amenities": ["wifi", "private_bathroom", "breakfast", "spa", "guided_activities", "heli_tours", "fine_dining"]}
        ],
        "couple": [
            {"type": "luxury_hotel", "name": "Luxury Romantic Suite", "price_per_night": 12000, "amenities": ["wifi", "private_bathroom", "breakfast", "ac", "butler", "spa", "private_pool", "fine_dining"]},
            {"type": "luxury_resort", "name": "Luxury Couples Retreat", "price_per_night": 15000, "amenities": ["wifi", "private_bathroom", "breakfast", "spa", "private_villa", "personal_chef", "heli_tours"]}
        ],
        "friends": [
            {"type": "luxury_villa", "name": "Luxury Private Villa", "price_per_night": 18000, "amenities": ["wifi", "kitchen", "multiple_rooms", "pool", "chef", "butler", "activities"]},
            {"type": "luxury_resort", "name": "Luxury Group Resort", "price_per_night": 20000, "amenities": ["wifi", "private_cottages", "breakfast", "spa", "adventure_sports", "fine_dining"]}
        ],
        "family": [
            {"type": "luxury_villa", "name": "Luxury Family Estate", "price_per_night": 20000, "amenities": ["wifi", "kitchen", "multiple_suites", "pool", "nanny_service", "kids_activities", "chef"]},
            {"type": "luxury_resort", "name": "Luxury Family Resort", "price_per_night": 25000, "amenities": ["wifi", "private_villas", "breakfast", "spa", "kids_club", "adventure", "fine_dining"]}
        ]
    }
}


def suggest_accommodation(destination: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Suggest accommodation options based on destination cost tier and user profile.

    Args:
        destination: Destination dict with cost_tier
        profile: User profile with relationship, people, budget, days

    Returns:
        Dict with accommodation suggestions and cost estimate
    """
    cost_tier = destination.get("cost_tier", "mid")
    relationship = profile.get("relationship", "couple")
    people = profile.get("people", 2)
    days = profile.get("days", 2)
    nights = max(1, days - 1)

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

    # Get options for this tier and group
    tier_options = ACCOMMODATION_OPTIONS.get(cost_tier, ACCOMMODATION_OPTIONS["mid"])
    options = tier_options.get(group_type, tier_options["couple"])

    # Calculate costs
    for opt in options:
        opt["total_cost"] = opt["price_per_night"] * nights
        opt["cost_per_person"] = opt["total_cost"] / max(people, 1) if group_type in ["friends", "family"] else opt["total_cost"]

    # Add budget-friendly indicator
    budget = profile.get("budget", 15000)
    for opt in options:
        opt["budget_friendly"] = opt["total_cost"] <= budget * 0.4  # Max 40% of budget on accommodation

    return {
        "destination": destination["name"],
        "cost_tier": cost_tier,
        "group_type": group_type,
        "nights": nights,
        "suggestions": options,
        "recommended": options[0] if options else None,
        "notes": f"Based on {cost_tier} tier for {group_type}. Prices are estimates per night."
    }


def get_accommodation_cost_estimate(destination: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get a simple cost estimate for accommodation (used by cost_agent).
    """
    cost_tier = destination.get("cost_tier", "mid")
    relationship = profile.get("relationship", "couple")
    people = profile.get("people", 2)
    days = profile.get("days", 2)
    nights = max(1, days - 1)

    group_map = {
        "solo": "solo", "couple": "couple", "friends": "friends", "family": "family",
        "partner": "couple", "spouse": "couple"
    }
    group_type = group_map.get(relationship.lower(), "couple")

    tier_options = ACCOMMODATION_OPTIONS.get(cost_tier, ACCOMMODATION_OPTIONS["mid"])
    options = tier_options.get(group_type, tier_options["couple"])

    if options:
        base_price = options[0]["price_per_night"]
    else:
        base_price = destination.get("estimated_hotel_per_night", 1200)

    return {
        "hotel_per_night": base_price,
        "nights": nights,
        "total": base_price * people * nights if group_type in ["friends", "family"] else base_price * nights
    }