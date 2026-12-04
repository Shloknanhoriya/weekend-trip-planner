"""
Activity Agent - Suggests and filters activities based on destination, weather, group type, and interests.
"""

from typing import Dict, List, Any
from app.utils.weather import get_weather_condition


# Map destination interest tags to activity database keys
TAG_TO_ACTIVITY_MAP = {
    "mountains": ["trekking", "easy_walk", "camping", "paragliding", "skiing", "cable_car"],
    "trekking": ["trekking", "easy_walk"],
    "nature": ["easy_walk", "bird_watching", "camping", "stargazing", "cycling"],
    "peaceful": ["easy_walk", "stargazing", "yoga_meditation", "cafe_hopping", "village_walk"],
    "adventure": ["trekking", "paragliding", "rafting", "skiing", "cycling", "camping"],
    "spiritual": ["temple_visit", "monastery_visit", "ganga_aarti", "yoga_meditation"],
    "temples": ["temple_visit", "monastery_visit"],
    "water_sports": ["rafting", "boating"],
    "snow": ["skiing"],
    "wildlife": ["safari", "bird_watching"],
    "culture": ["village_walk", "cooking_class", "museum", "workshop", "local_food_tour"],
    "photography": ["easy_walk", "bird_watching", "safari", "village_walk", "stargazing"],
    "cafe_culture": ["cafe_hopping", "local_food_tour"],
    "shopping": ["shopping"],
    "food": ["local_food_tour", "cooking_class", "cafe_hopping"],
    "heritage": ["museum", "temple_visit", "monastery_visit", "village_walk"],
    "colonial": ["museum", "village_walk"],
    "relaxed": ["cafe_hopping", "stargazing", "yoga_meditation", "spa_wellness"],
    "wellness": ["spa_wellness", "yoga_meditation"],
    "camping": ["camping"],
    "cable_car": ["cable_car"],
    "lakes": ["boating", "easy_walk", "stargazing"],
    "confluence": ["temple_visit"],
    "village_life": ["village_walk", "local_food_tour"],
    "local_experience": ["village_walk", "cooking_class", "workshop"],
    "trees": ["easy_walk"],
    "waterfalls": ["easy_walk", "boating"],
    "river": ["rafting", "boating", "ganga_aarti"],
    "trees": ["easy_walk"],
    "gurudwara": ["temple_visit"],
    "hot_springs": ["spa_wellness"],
    "glacier": ["trekking"],
    "pilgrimage": ["temple_visit", "ganga_aarti"],
    "monasteries": ["monastery_visit"],
    "paragliding": ["paragliding"],
    "skiing": ["skiing"],
    "rafting": ["rafting"],
    "safari": ["safari"],
    "bird_watching": ["bird_watching"],
    "cycling": ["cycling"],
    "museum": ["museum"],
    "cooking_class": ["cooking_class"],
    "yoga_meditation": ["yoga_meditation"],
    "shopping": ["shopping"],
    "workshop": ["workshop"],
    "temple_visit": ["temple_visit"],
    "monastery_visit": ["monastery_visit"],
    "ganga_aarti": ["ganga_aarti"],
    "village_walk": ["village_walk"],
    "bonfire": ["bonfire"],
    "stargazing": ["stargazing"],
    "local_food_tour": ["local_food_tour"],
}

# Activity database with tags, weather suitability, group suitability, cost, duration
ACTIVITY_DATABASE = {
    # Outdoor activities
    "trekking": {
        "name": "Trekking/Hiking",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.8, "light_rain": 0.3, "heavy_rain": 0.0, "snow": 0.2},
        "group_suitability": {"solo": 0.9, "couple": 1.0, "friends": 1.0, "family": 0.6},
        "cost_per_person": 0,  # Free usually
        "duration_hours": 4,
        "difficulty": "moderate",
        "tags": ["adventure", "nature", "fitness"]
    },
    "easy_walk": {
        "name": "Nature Walk/Easy Trail",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.9, "light_rain": 0.5, "heavy_rain": 0.1, "snow": 0.3},
        "group_suitability": {"solo": 0.8, "couple": 1.0, "friends": 0.9, "family": 1.0},
        "cost_per_person": 0,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["nature", "peaceful", "photography"]
    },
    "camping": {
        "name": "Camping",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.7, "light_rain": 0.2, "heavy_rain": 0.0, "snow": 0.1},
        "group_suitability": {"solo": 0.6, "couple": 0.9, "friends": 1.0, "family": 0.7},
        "cost_per_person": 500,
        "duration_hours": 12,
        "difficulty": "moderate",
        "tags": ["adventure", "nature", "night_sky"]
    },
    "paragliding": {
        "name": "Paragliding",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.5, "light_rain": 0.0, "heavy_rain": 0.0, "snow": 0.0},
        "group_suitability": {"solo": 0.8, "couple": 0.9, "friends": 0.8, "family": 0.3},
        "cost_per_person": 3000,
        "duration_hours": 2,
        "difficulty": "hard",
        "tags": ["adventure", "thrill", "aerial_view"]
    },
    "rafting": {
        "name": "River Rafting",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.8, "light_rain": 0.6, "heavy_rain": 0.0, "snow": 0.0},
        "group_suitability": {"solo": 0.5, "couple": 0.8, "friends": 1.0, "family": 0.4},
        "cost_per_person": 1200,
        "duration_hours": 3,
        "difficulty": "moderate",
        "tags": ["adventure", "water_sports", "thrill"]
    },
    "skiing": {
        "name": "Skiing/Snowboarding",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.8, "light_rain": 0.0, "heavy_rain": 0.0, "snow": 1.0},
        "group_suitability": {"solo": 0.8, "couple": 0.9, "friends": 1.0, "family": 0.7},
        "cost_per_person": 2500,
        "duration_hours": 4,
        "difficulty": "hard",
        "tags": ["adventure", "snow", "winter_sports"]
    },
    "cable_car": {
        "name": "Cable Car/Ropeway",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.7, "light_rain": 0.3, "heavy_rain": 0.0, "snow": 0.8},
        "group_suitability": {"solo": 0.7, "couple": 1.0, "friends": 0.9, "family": 1.0},
        "cost_per_person": 500,
        "duration_hours": 1,
        "difficulty": "easy",
        "tags": ["scenic", "aerial_view", "relaxed"]
    },
    "boating": {
        "name": "Boating/Lake Ride",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.8, "light_rain": 0.2, "heavy_rain": 0.0, "snow": 0.0},
        "group_suitability": {"solo": 0.6, "couple": 1.0, "friends": 0.9, "family": 1.0},
        "cost_per_person": 300,
        "duration_hours": 1,
        "difficulty": "easy",
        "tags": ["water_sports", "peaceful", "scenic"]
    },
    "safari": {
        "name": "Wildlife Safari",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.9, "light_rain": 0.5, "heavy_rain": 0.1, "snow": 0.0},
        "group_suitability": {"solo": 0.7, "couple": 0.9, "friends": 0.8, "family": 1.0},
        "cost_per_person": 1500,
        "duration_hours": 3,
        "difficulty": "easy",
        "tags": ["wildlife", "nature", "photography"]
    },
    "bird_watching": {
        "name": "Bird Watching",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.9, "light_rain": 0.4, "heavy_rain": 0.0, "snow": 0.2},
        "group_suitability": {"solo": 1.0, "couple": 0.9, "friends": 0.6, "family": 0.7},
        "cost_per_person": 200,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["nature", "peaceful", "photography", "wildlife"]
    },
    "cycling": {
        "name": "Mountain Biking/Cycling",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.7, "light_rain": 0.2, "heavy_rain": 0.0, "snow": 0.0},
        "group_suitability": {"solo": 0.8, "couple": 0.8, "friends": 1.0, "family": 0.4},
        "cost_per_person": 400,
        "duration_hours": 3,
        "difficulty": "moderate",
        "tags": ["adventure", "fitness", "scenic"]
    },

    # Indoor activities
    "spa_wellness": {
        "name": "Spa & Wellness",
        "type": "indoor",
        "weather_suitability": {"clear": 0.6, "cloudy": 0.8, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.9},
        "group_suitability": {"solo": 1.0, "couple": 1.0, "friends": 0.7, "family": 0.5},
        "cost_per_person": 2000,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["relaxation", "wellness", "pampering"]
    },
    "museum": {
        "name": "Museum/Heritage Center",
        "type": "indoor",
        "weather_suitability": {"clear": 0.7, "cloudy": 0.9, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.8},
        "group_suitability": {"solo": 0.9, "couple": 0.8, "friends": 0.7, "family": 1.0},
        "cost_per_person": 100,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["culture", "history", "education"]
    },
    "cooking_class": {
        "name": "Local Cooking Class",
        "type": "indoor",
        "weather_suitability": {"clear": 0.7, "cloudy": 0.8, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.9},
        "group_suitability": {"solo": 0.8, "couple": 1.0, "friends": 0.9, "family": 0.8},
        "cost_per_person": 1500,
        "duration_hours": 3,
        "difficulty": "easy",
        "tags": ["culture", "food", "experience"]
    },
    "yoga_meditation": {
        "name": "Yoga & Meditation Session",
        "type": "indoor",
        "weather_suitability": {"clear": 0.8, "cloudy": 0.9, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.9},
        "group_suitability": {"solo": 1.0, "couple": 0.9, "friends": 0.7, "family": 0.6},
        "cost_per_person": 500,
        "duration_hours": 1.5,
        "difficulty": "easy",
        "tags": ["spiritual", "wellness", "peaceful"]
    },
    "cafe_hopping": {
        "name": "Cafe Hopping",
        "type": "indoor",
        "weather_suitability": {"clear": 0.8, "cloudy": 0.9, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.9},
        "group_suitability": {"solo": 0.9, "couple": 1.0, "friends": 1.0, "family": 0.7},
        "cost_per_person": 800,
        "duration_hours": 3,
        "difficulty": "easy",
        "tags": ["cafe_culture", "food", "relaxed", "social"]
    },
    "shopping": {
        "name": "Local Shopping/Markets",
        "type": "indoor",
        "weather_suitability": {"clear": 0.9, "cloudy": 0.9, "light_rain": 0.8, "heavy_rain": 0.5, "snow": 0.7},
        "group_suitability": {"solo": 0.7, "couple": 0.9, "friends": 0.8, "family": 0.9},
        "cost_per_person": 1000,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["shopping", "culture", "souvenirs"]
    },
    "workshop": {
        "name": "Local Craft Workshop",
        "type": "indoor",
        "weather_suitability": {"clear": 0.7, "cloudy": 0.8, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.9},
        "group_suitability": {"solo": 0.9, "couple": 0.8, "friends": 0.7, "family": 0.8},
        "cost_per_person": 1000,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["culture", "experience", "learning"]
    },

    # Spiritual/Cultural
    "temple_visit": {
        "name": "Temple/Spiritual Visit",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.9, "light_rain": 0.6, "heavy_rain": 0.3, "snow": 0.5},
        "group_suitability": {"solo": 0.9, "couple": 0.9, "friends": 0.6, "family": 1.0},
        "cost_per_person": 0,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["spiritual", "culture", "peaceful", "heritage"]
    },
    "monastery_visit": {
        "name": "Monastery Visit",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.9, "light_rain": 0.6, "heavy_rain": 0.3, "snow": 0.7},
        "group_suitability": {"solo": 1.0, "couple": 0.9, "friends": 0.7, "family": 0.8},
        "cost_per_person": 0,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["spiritual", "culture", "peaceful", "history"]
    },
    "ganga_aarti": {
        "name": "Ganga Aarti Ceremony",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.9, "light_rain": 0.4, "heavy_rain": 0.1, "snow": 0.3},
        "group_suitability": {"solo": 0.8, "couple": 1.0, "friends": 0.9, "family": 1.0},
        "cost_per_person": 0,
        "duration_hours": 1.5,
        "difficulty": "easy",
        "tags": ["spiritual", "culture", "ritual", "evening"]
    },
    "village_walk": {
        "name": "Village Walk/Homestay Experience",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.8, "light_rain": 0.4, "heavy_rain": 0.1, "snow": 0.5},
        "group_suitability": {"solo": 0.9, "couple": 1.0, "friends": 0.8, "family": 1.0},
        "cost_per_person": 300,
        "duration_hours": 3,
        "difficulty": "easy",
        "tags": ["culture", "village_life", "local_experience", "photography"]
    },

    # Food/Evening
    "bonfire": {
        "name": "Bonfire & Music",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.8, "light_rain": 0.0, "heavy_rain": 0.0, "snow": 0.9},
        "group_suitability": {"solo": 0.5, "couple": 0.9, "friends": 1.0, "family": 0.8},
        "cost_per_person": 300,
        "duration_hours": 3,
        "difficulty": "easy",
        "tags": ["social", "evening", "music", "warmth"]
    },
    "stargazing": {
        "name": "Stargazing",
        "type": "outdoor",
        "weather_suitability": {"clear": 1.0, "cloudy": 0.2, "light_rain": 0.0, "heavy_rain": 0.0, "snow": 0.5},
        "group_suitability": {"solo": 0.9, "couple": 1.0, "friends": 0.9, "family": 0.8},
        "cost_per_person": 0,
        "duration_hours": 2,
        "difficulty": "easy",
        "tags": ["nature", "night_sky", "peaceful", "romantic"]
    },
    "local_food_tour": {
        "name": "Local Food Tour",
        "type": "indoor",
        "weather_suitability": {"clear": 0.9, "cloudy": 0.9, "light_rain": 1.0, "heavy_rain": 1.0, "snow": 0.9},
        "group_suitability": {"solo": 0.8, "couple": 1.0, "friends": 1.0, "family": 0.9},
        "cost_per_person": 1200,
        "duration_hours": 3,
        "difficulty": "easy",
        "tags": ["food", "culture", "experience"]
    }
}


def filter_activities_by_weather(activities: List[str], weather_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Filter and score activities based on weather conditions.
    """
    condition = get_weather_condition(weather_data)

    scored = []
    for act_key in activities:
        if act_key not in ACTIVITY_DATABASE:
            continue

        act = ACTIVITY_DATABASE[act_key]
        weather_score = act["weather_suitability"].get(condition, 0.5)

        if act["type"] == "outdoor" and condition in {"heavy_rain", "thunderstorm"}:
            continue
        if act_key == "stargazing" and condition not in {"clear", "unknown"}:
            continue
        if weather_score > 0.2:  # Only include if somewhat suitable
            scored.append({
                "key": act_key,
                "name": act["name"],
                "type": act["type"],
                "weather_score": weather_score,
                "cost_per_person": act["cost_per_person"],
                "duration_hours": act["duration_hours"],
                "difficulty": act["difficulty"],
                "tags": act["tags"],
                "group_suitability": act["group_suitability"]
            })

    # Sort by weather score descending
    scored.sort(key=lambda x: x["weather_score"], reverse=True)
    return scored


def suggest_activities(destination: Dict[str, Any],
                       profile: Dict[str, Any],
                       weather_data: Dict[str, Any] = None,
                       day_number: int = 1,
                       used_activity_keys: set = None,
                       *, include_all: bool = False) -> Dict[str, Any]:
    """
    Suggest activities for a destination based on profile, weather, and day.

    Args:
        destination: Destination dict with activities list
        profile: User profile with interests, relationship, people, budget
        weather_data: Weather forecast for the day (from weather_agent)
        day_number: Day of trip (1-indexed)
        used_activity_keys: Set of activity keys already used in previous days (to avoid duplicates)
        include_all: Return all ranked candidates for constraint-based scheduling

    Returns:
        Dict with suggested activities organized by type
    """
    user_interests = set(profile.get("interests", []))
    relationship = profile.get("relationship", "couple")
    people = profile.get("people", 2)
    budget = profile.get("budget", 15000)
    days = profile.get("days", 2)

    if used_activity_keys is None:
        used_activity_keys = set()

    group_map = {
        "solo": "solo", "couple": "couple", "friends": "friends", "family": "family",
        "partner": "couple", "spouse": "couple"
    }
    group_type = group_map.get(relationship.lower(), "couple")

    # Get destination's base activities (interest tags) and map to activity database keys
    dest_interest_tags = destination.get("activities", [])

    # Convert interest tags to activity keys using the mapping
    dest_activity_keys = set()
    for tag in dest_interest_tags:
        mapped = TAG_TO_ACTIVITY_MAP.get(tag.lower(), [])
        dest_activity_keys.update(mapped)

    # Also include direct matches if any tags happen to be activity keys
    for tag in dest_interest_tags:
        if tag in ACTIVITY_DATABASE:
            dest_activity_keys.add(tag)

    # Filter by weather if available
    if weather_data:
        weather_filtered = filter_activities_by_weather(list(dest_activity_keys), weather_data)
        # Use weather-filtered but also consider interest match
        candidates = weather_filtered
    else:
        # No weather data, use all mapped destination activities
        candidates = []
        for act_key in dest_activity_keys:
            if act_key in ACTIVITY_DATABASE:
                act = ACTIVITY_DATABASE[act_key]
                candidates.append({
                    "key": act_key,
                    "name": act["name"],
                    "type": act["type"],
                    "weather_score": 0.8,
                    "cost_per_person": act["cost_per_person"],
                    "duration_hours": act["duration_hours"],
                    "difficulty": act["difficulty"],
                    "tags": act["tags"],
                    "group_suitability": act["group_suitability"]
                })

    # Filter out already used activities
    candidates = [c for c in candidates if c["key"] not in used_activity_keys]

    # Score by interest match and group suitability
    for act in candidates:
        # Interest match score
        act_tags = set(act["tags"])
        interest_overlap = len(user_interests & act_tags)
        interest_score = interest_overlap / max(len(user_interests), 1) if user_interests else 0.5

        # Group suitability
        group_score = act["group_suitability"].get(group_type, 0.5)

        # Cost fit
        total_cost = act["cost_per_person"] * people
        budget_ratio = total_cost / max(budget * 0.15, 1)  # Max 15% of budget per activity
        cost_score = 1.0 if budget_ratio <= 1.0 else max(0.2, 1.0 / budget_ratio)

        # Combined score
        act["interest_score"] = round(interest_score, 2)
        act["group_score"] = round(group_score, 2)
        act["cost_score"] = round(cost_score, 2)
        act["total_cost"] = total_cost
        act["combined_score"] = round(
            act["weather_score"] * 0.3 +
            interest_score * 0.3 +
            group_score * 0.2 +
            cost_score * 0.2, 2
        )

    # Sort by combined score
    candidates.sort(key=lambda x: (-x["combined_score"], x["key"]))

    # Organize by type
    outdoor = [a for a in candidates if a["type"] == "outdoor"]
    indoor = [a for a in candidates if a["type"] == "indoor"]

    # Select top activities for the day (max 3-4)
    max_activities = 3 if day_number == 1 else 4
    selected = candidates if include_all else candidates[:max_activities]

    # Track used activities
    for act in selected:
        used_activity_keys.add(act["key"])

    # Calculate day budget
    day_budget = sum(a["total_cost"] for a in selected)

    return {
        "day": day_number,
        "destination": destination["name"],
        "weather_condition": get_weather_condition(weather_data) if weather_data else "unknown",
        "selected_activities": selected,
        "outdoor_options": outdoor[:5],
        "indoor_options": indoor[:5],
        "day_activity_budget": day_budget,
        "total_activities_considered": len(candidates),
        "used_activity_keys": used_activity_keys,
        "notes": f"Selected based on {group_type} preferences, {len(user_interests)} interests, and weather."
    }


def get_all_activities_for_destination(destination: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Get full activity details for all activities available at a destination."""
    dest_activities = destination.get("activities", [])
    result = []
    for act_key in dest_activities:
        if act_key in ACTIVITY_DATABASE:
            act = ACTIVITY_DATABASE[act_key].copy()
            act["key"] = act_key
            result.append(act)
    return result


def estimate_activity_cost(destination: Dict[str, Any], profile: Dict[str, Any], days: int) -> Dict[str, Any]:
    """Estimate total activity cost for the trip."""
    people = profile.get("people", 2)
    relationship = profile.get("relationship", "couple")
    group_map = {"solo": "solo", "couple": "couple", "friends": "friends", "family": "family"}
    group_type = group_map.get(relationship.lower(), "couple")

    dest_activities = destination.get("activities", [])
    total_cost = 0
    activity_details = []

    for act_key in dest_activities:
        if act_key not in ACTIVITY_DATABASE:
            continue
        act = ACTIVITY_DATABASE[act_key]
        group_score = act["group_suitability"].get(group_type, 0.5)
        if group_score >= 0.5:  # Only count suitable activities
            cost = act["cost_per_person"] * people
            total_cost += cost
            activity_details.append({
                "activity": act["name"],
                "cost_per_person": act["cost_per_person"],
                "total_cost": cost
            })

    # If no specific activities, use destination estimate
    if not activity_details:
        total_cost = destination.get("estimated_activity_cost", 300) * people

    return {
        "total_estimated": total_cost,
        "per_person": total_cost / max(people, 1),
        "breakdown": activity_details,
        "notes": "Based on group-suitable activities at destination"
    }