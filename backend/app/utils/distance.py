"""
Distance calculation utilities for travel time estimation.
Uses Haversine formula for aerial distance, then applies road factor for travel time estimates.
All estimates are clearly labeled as approximations.
Integrates with OSRM routing service for actual road network distances when available.
"""

import math
import json
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from functools import lru_cache

# Import routing service (lazy import to avoid circular dependencies)
def _get_routing_service():
    """Lazy import of routing service."""
    try:
        from app.services.maps_service import get_route, get_geocoding_service
        return get_route, get_geocoding_service
    except ImportError:
        return None, None


# Earth radius in kilometers
EARTH_RADIUS_KM = 6371.0

# Road distance factor (aerial to road distance multiplier)
# Typical mountain roads: 1.3-1.5x, plains: 1.1-1.2x
DEFAULT_ROAD_FACTOR = 1.35

# Average speed assumptions (km/h)
AVG_SPEED_PLAINS = 60
AVG_SPEED_HILLS = 35
AVG_SPEED_MOUNTAINS = 20

# Speed thresholds by altitude
ALTITUDE_PLAINS_MAX = 500
ALTITUDE_HILLS_MAX = 1500


@lru_cache(maxsize=1)
def _load_origin_cities() -> list[dict]:
    """Load origin cities from JSON file."""
    path = Path(__file__).resolve().parents[2] / "data" / "origin_cities.json"
    with open(path, "r") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_destinations() -> list[dict]:
    """Load destinations from expanded JSON file."""
    path = Path(__file__).resolve().parents[2] / "data" / "destinations_expanded.json"
    with open(path, "r") as f:
        return json.load(f)


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points using Haversine formula.

    Args:
        lat1, lon1: Latitude and longitude of point 1 (degrees)
        lat2, lon2: Latitude and longitude of point 2 (degrees)

    Returns:
        Distance in kilometers
    """
    # Convert to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    # Differences
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    # Haversine formula
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_KM * c


def estimate_road_distance(aerial_km: float, destination_altitude_m: float = 0,
                           road_factor: float = DEFAULT_ROAD_FACTOR) -> float:
    """
    Estimate road distance from aerial distance.

    Args:
        aerial_km: Straight-line distance in km
        destination_altitude_m: Destination altitude in meters (affects road factor)
        road_factor: Base multiplier from aerial to road distance

    Returns:
        Estimated road distance in km
    """
    # Adjust road factor based on terrain (higher altitude = more winding roads)
    if destination_altitude_m > 2500:
        adjusted_factor = road_factor * 1.30  # Very mountainous - much more winding
    elif destination_altitude_m > 1500:
        adjusted_factor = road_factor * 1.25  # Hills - more winding
    elif destination_altitude_m > 500:
        adjusted_factor = road_factor * 1.15  # Foothills
    else:
        adjusted_factor = road_factor * 0.95  # Plains/valleys

    # For long distances from plains, most of the journey is on highways
    # Only the final approach to hill stations is on mountain roads
    # Reduce the effective factor for long aerial distances
    if aerial_km > 200:
        # Blend highway factor (1.15) with mountain factor for the last ~100km
        highway_factor = 1.15
        mountain_portion_km = min(100, aerial_km * 0.2)  # Last ~20% or 100km
        highway_portion_km = aerial_km - mountain_portion_km
        # Weighted average
        adjusted_factor = (highway_portion_km * highway_factor + mountain_portion_km * adjusted_factor) / aerial_km
    elif aerial_km > 100:
        # Partial highway factor
        adjusted_factor = adjusted_factor * 0.85 + 1.15 * 0.15

    # For very short aerial distances to hill stations, apply a minimum road distance
    # to account for the fact that you can't drive "as the crow flies" in mountains
    road_km = aerial_km * adjusted_factor

    # Minimum road distance for hill stations: at least 25-50 km of actual road
    # to account for winding mountain roads from the plains
    if destination_altitude_m > 1000 and aerial_km < 30:
        min_road_km = 25.0 + (destination_altitude_m / 1000) * 15  # 25-65 km minimum
        road_km = max(road_km, min_road_km)

    return road_km


def estimate_travel_duration(road_distance_km: float, destination_altitude_m: float = 0,
                             aerial_distance_km: float = 0) -> float:
    """
    Estimate travel duration in hours based on road distance and terrain.

    Args:
        road_distance_km: Estimated road distance in km
        destination_altitude_m: Destination altitude in meters
        aerial_distance_km: Aerial distance (used for blended speed on long trips)

    Returns:
        Estimated travel time in hours
    """
    # For long trips from plains, most distance is on highways
    # Use blended speed: plains speed for highway portion, mountain speed for final approach
    if aerial_distance_km > 200:
        # Estimate highway portion (most of the trip) and mountain portion (last ~80-100km)
        mountain_road_km = min(120, road_distance_km * 0.25)  # Last ~25% or 120km
        highway_road_km = road_distance_km - mountain_road_km

        # Determine mountain speed based on destination altitude
        if destination_altitude_m > 2500:
            mountain_speed = AVG_SPEED_MOUNTAINS
        elif destination_altitude_m > ALTITUDE_PLAINS_MAX:
            mountain_speed = AVG_SPEED_HILLS
        else:
            mountain_speed = AVG_SPEED_PLAINS

        highway_speed = AVG_SPEED_PLAINS

        base_hours = (highway_road_km / highway_speed) + (mountain_road_km / mountain_speed)
    else:
        # Short trips - use destination terrain speed
        if destination_altitude_m > 2500:
            avg_speed = AVG_SPEED_MOUNTAINS
        elif destination_altitude_m > ALTITUDE_PLAINS_MAX:
            avg_speed = AVG_SPEED_HILLS
        else:
            avg_speed = AVG_SPEED_PLAINS

        base_hours = road_distance_km / avg_speed

    # Add buffer for breaks, traffic, etc.
    if base_hours > 4:
        base_hours += 0.75
    elif base_hours > 2:
        base_hours += 0.5
    elif base_hours > 1:
        base_hours += 0.25

    return round(base_hours, 1)


def get_origin_coordinates(city_name: str) -> Optional[Tuple[float, float]]:
    """
    Get latitude/longitude for a known origin city.

    Args:
        city_name: Name of the city (case-insensitive, supports aliases)

    Returns:
        Tuple of (latitude, longitude) or None if not found
    """
    city_lower = city_name.strip().lower()
    cities = _load_origin_cities()

    for city in cities:
        if city["name"].lower() == city_lower:
            return (city["latitude"], city["longitude"])
        for alias in city.get("aliases", []):
            if alias.lower() == city_lower:
                return (city["latitude"], city["longitude"])

    return None


def find_origin_city(city_name: str) -> Optional[Dict[str, Any]]:
    """
    Find full origin city info by name or alias.

    Args:
        city_name: Name of the city (case-insensitive, supports aliases)

    Returns:
        City dict or None if not found
    """
    city_lower = city_name.strip().lower()
    cities = _load_origin_cities()

    for city in cities:
        if city["name"].lower() == city_lower:
            return city
        for alias in city.get("aliases", []):
            if alias.lower() == city_lower:
                return city

    return None


def calculate_travel_estimate(origin_city: str, destination: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate complete travel estimate from origin city to destination.
    Uses OSRM routing service for actual road network distances when available,
    falls back to Haversine-based estimation.

    Args:
        origin_city: Name of origin city
        destination: Destination dict with latitude, longitude, altitude_m

    Returns:
        Dict with aerial_km, road_km, travel_hours, and metadata
    """
    origin_coords = get_origin_coordinates(origin_city)

    if origin_coords is None:
        # Unknown city - use Delhi as default with warning
        origin_coords = (28.7041, 77.1025)
        origin_used = "Delhi (default - unknown origin)"
        is_fallback = True
    else:
        origin_used = origin_city
        is_fallback = False

    lat1, lon1 = origin_coords
    lat2 = destination.get("latitude", 0)
    lon2 = destination.get("longitude", 0)
    altitude = destination.get("altitude_m", 0)

    # Calculate Haversine (aerial) distance - always needed for ML features
    aerial_km = haversine_distance(lat1, lon1, lat2, lon2)

    # Try OSRM routing for actual road network distance
    road_km = None
    travel_hours = None
    routing_source = "estimated_fallback"
    route_geometry = None
    route_raw = None
    raw_duration = None

    try:
        get_route, get_geocoding = _get_routing_service()
        if get_route:
            # Use routing service for actual road network
            route_result = get_route(origin_coords, (lat2, lon2))
            road_km = route_result.distance_km
            travel_hours = route_result.duration_hours
            routing_source = route_result.source
            route_geometry = route_result.geometry
            route_raw = route_result.raw
            if routing_source == "road_network":
                raw_duration = travel_hours * 60

            # Validate OSRM result: for high-altitude destinations with short aerial distance,
            # road distance should be significantly longer than aerial (altitude-adjusted)
            # If OSRM gives a distance too close to aerial, it likely has incomplete road data
            if routing_source == "road_network" and altitude > 1000 and aerial_km > 0:
                road_ratio = road_km / aerial_km
                estimated_road_km = estimate_road_distance(aerial_km, altitude)
                # If OSRM distance is less than 50% of altitude-adjusted estimate, it's unreliable
                if road_km < estimated_road_km * 0.5:
                    # Fall back to altitude-adjusted estimate
                    road_km = estimated_road_km
                    travel_hours = estimate_travel_duration(road_km, altitude, aerial_km)
                    routing_source = "estimated_fallback"
                    route_geometry = None
                    route_raw = {"fallback_reason": f"OSRM road ratio {road_ratio:.2f} too low for altitude {altitude}m"}
    except Exception as e:
        # Routing service failed, fall back to estimation
        pass

    # Fallback to Haversine-based estimation if routing unavailable
    # Also recalculate if routing service returned estimated_fallback (e.g., in TEST_MODE)
    # to ensure altitude-adjusted estimates are used
    if road_km is None or travel_hours is None or routing_source == "estimated_fallback":
        road_km = estimate_road_distance(aerial_km, altitude)
        travel_hours = estimate_travel_duration(road_km, altitude, aerial_km)
        routing_source = "estimated_fallback"
        route_geometry = None
        route_raw = None

    # Build result with both ML-compatible estimates and actual routing data
    result = {
        "origin_city": origin_used,
        "origin_fallback": is_fallback,
        "aerial_distance_km": round(aerial_km, 1),
        "estimated_road_distance_km": round(road_km, 1),
        "estimated_travel_hours": travel_hours,
        "routing_baseline_hours": travel_hours,
        "raw_routing_duration_minutes": raw_duration,
        "dominant_road_class": (route_raw or {}).get("dominant_road_class") if routing_source == "road_network" else None,
        "destination_altitude_m": altitude,
        "estimation_method": "haversine_with_road_factor" if routing_source == "estimated_fallback" else "osrm_road_network",
        "routing_source": routing_source,
        "notes": "All values are estimates. Road distance uses 1.35x aerial factor adjusted for altitude. Travel time assumes average speeds by terrain."
    }

    # Add routing-specific data when available
    if routing_source == "road_network":
        result["road_distance_km"] = round(road_km, 1)
        result["road_duration_hours"] = round(travel_hours, 1)
        result["route_geometry"] = route_geometry
        if route_raw:
            result["route_meta"] = {
                "source": "road_network",
                "provider": "OSRM",
                "profile": "driving"
            }
        result["notes"] = "Road distance and duration from actual road network routing (OSRM). Not a live traffic estimate."

    return result


def filter_destinations_by_travel_time(destinations: list[dict], origin_city: str,
                                        max_travel_hours: float, *, profile=None) -> list[dict]:
    """
    Filter destinations by maximum travel time from origin.

    Args:
        destinations: List of destination dicts
        origin_city: Origin city name
        max_travel_hours: Maximum acceptable travel time in hours

    Returns:
        Filtered list of destinations with travel estimates added
    """
    from app.agents.transport_agent import suggest_transport
    from app.services.travel_duration import apply_selected_duration

    results = []
    options_profile = {**(profile or {}), "max_travel_hours": max_travel_hours}
    for dest in destinations:
        travel = calculate_travel_estimate(origin_city, dest)
        options = suggest_transport(options_profile, dest, travel)
        if options["recommended"] is not None:
            candidate = {**dest, "travel_estimate": travel}
            apply_selected_duration(candidate, options["recommended"])
            results.append(candidate)

    return results


def calculate_cost(destination: dict, profile: dict) -> dict:
    """
    Calculate estimated trip cost for a destination.
    This replaces the duplicate calculate_cost in utils/cost.py

    Args:
        destination: Destination dict with cost estimates
        profile: User profile with budget, days, people

    Returns:
        Cost breakdown dict
    """
    people = profile["people"]
    days = profile["days"]

    # Get destination-specific estimates or use defaults
    hotel_per_night = destination.get("estimated_hotel_per_night", 1200)
    food_per_day = destination.get("estimated_food_per_day", 500)

    # Activity-agent subtotals already include the whole group. Static dataset prices do not.
    activities = destination.get("estimated_activity_cost", 300) * people
    activity_cost_source = "destination_estimate"
    acts = destination.get("activities")
    if isinstance(acts, dict):
        if "day_plans" in acts:
            activities = sum(day.get("day_activity_budget", 0) for day in acts["day_plans"])
            activity_cost_source = "activity_agent"
        elif "day_activity_budget" in acts:
            activities = acts["day_activity_budget"] * days
            activity_cost_source = "activity_agent"

    # Transport cost based on travel estimate
    travel_hours = destination.get("travel_hours", 6)
    transport_cost_per_person = travel_hours * 200  # ₹200 per hour per person
    transport = transport_cost_per_person * people * 2  # round trip

    # Hotel: nights = days - 1 (minimum 1)
    nights = max(1, days - 1)
    hotel = hotel_per_night * people * nights

    # Food
    food = food_per_day * people * days

    total = transport + hotel + food + activities
    budget = profile["budget"]

    if total <= budget:
        status = "within_budget"
        difference = budget - total
    else:
        status = "over_budget"
        difference = total - budget

    return {
        "transport": round(transport),
        "hotel": round(hotel),
        "food": round(food),
        "activities": round(activities),
        "total": round(total),
        "budget": budget,
        "status": status,
        "difference": round(difference),
        "cost_tier": destination.get("cost_tier", "mid"),
        "activity_cost_source": activity_cost_source,
        "estimation_notes": "Costs are estimates based on destination tier averages. Actual costs may vary significantly. Activity costs from scheduled activities when available."
    }


# For backward compatibility with existing code
def get_travel_hours(origin_city: str, destination: dict) -> float:
    """Simple function to get travel hours for backward compatibility."""
    travel = calculate_travel_estimate(origin_city, destination)
    return travel["estimated_travel_hours"]


if __name__ == "__main__":
    # Quick test
    print("Testing distance calculations...")

    # Test Haversine
    dist = haversine_distance(28.7041, 77.1025, 32.219, 76.323)
    print(f"Delhi to Dharamshala aerial: {dist:.1f} km")

    # Test road distance
    road = estimate_road_distance(dist, 1457)
    print(f"Estimated road distance: {road:.1f} km")

    # Test travel time
    time = estimate_travel_duration(road, 1457)
    print(f"Estimated travel time: {time} hours")

    # Test origin lookup
    origin = find_origin_city("Chandigarh")
    print(f"Chandigarh coords: {origin['latitude']}, {origin['longitude']}")

    # Test full travel estimate
    dest = {"latitude": 32.219, "longitude": 76.323, "altitude_m": 1457}
    travel = calculate_travel_estimate("Delhi", dest)
    print(f"Full estimate: {travel}")