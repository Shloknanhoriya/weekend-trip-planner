"""
Geocoding and Routing Service
Uses local known-city data first, falls back to Nominatim/OSRM.
Caches results and respects provider usage policies.
"""

import json
import logging
import math
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from functools import lru_cache
from dataclasses import dataclass
import requests


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two points using Haversine formula."""
    EARTH_RADIUS_KM = 6371.0
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    return EARTH_RADIUS_KM * c

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# Nominatim configuration
NOMINATIM_BASE_URL = "https://nominatim.openstreetmap.org"
NOMINATIM_USER_AGENT = "WeekendTripPlanner/1.0 (contact@example.com)"

# OSRM configuration
OSRM_BASE_URL = "http://router.project-osrm.org"
OSRM_PROFILE = "driving"
OSRM_TIMEOUT = 5  # seconds

# Test mode - disable external API calls
import os
TEST_MODE = os.environ.get("TRIP_PLANNER_TEST_MODE", "false").lower() == "true"

# Cache settings
CACHE_DIR = DATA_DIR / "cache"
CACHE_DIR.mkdir(exist_ok=True)


@dataclass
class GeoResult:
    """Result from geocoding operation."""
    name: str
    latitude: float
    longitude: float
    state: Optional[str] = None
    country: Optional[str] = None
    source: str = "unknown"  # "local", "nominatim", "fallback"
    confidence: float = 1.0
    raw: Optional[Dict] = None


@dataclass
class RouteResult:
    """Result from routing operation."""
    origin: Tuple[float, float]
    destination: Tuple[float, float]
    distance_km: float
    duration_hours: float
    geometry: Optional[Dict] = None
    source: str = "estimated_fallback"  # "road_network", "estimated_fallback"
    raw: Optional[Dict] = None


class GeocodingService:
    """Geocoding service with local-first strategy and Nominatim fallback."""

    def __init__(self):
        self._origin_cache: Dict[str, GeoResult] = {}
        self._destination_cache: Dict[str, GeoResult] = {}
        self._nominatim_cache: Dict[str, GeoResult] = {}
        self._load_local_data()

    def _load_local_data(self):
        """Load local origin cities and destinations."""
        # Load origin cities
        origin_path = DATA_DIR / "origin_cities.json"
        with open(origin_path, "r") as f:
            self.origin_cities = json.load(f)

        # Load destinations
        dest_path = DATA_DIR / "destinations_expanded.json"
        with open(dest_path, "r") as f:
            self.destinations = json.load(f)

        # Build lookup dictionaries for fast matching
        self._origin_lookup = {}
        for city in self.origin_cities:
            name_lower = city["name"].lower()
            self._origin_lookup[name_lower] = city
            for alias in city.get("aliases", []):
                self._origin_lookup[alias.lower()] = city

        self._destination_lookup = {}
        for dest in self.destinations:
            name_lower = dest["name"].lower()
            self._destination_lookup[name_lower] = dest

    def _save_nominatim_cache(self):
        """Persist Nominatim cache to disk."""
        cache_path = CACHE_DIR / "nominatim_cache.json"
        serializable = {k: {
            "name": v.name,
            "latitude": v.latitude,
            "longitude": v.longitude,
            "state": v.state,
            "country": v.country,
            "source": v.source,
            "confidence": v.confidence,
            "raw": v.raw
        } for k, v in self._nominatim_cache.items()}
        with open(cache_path, "w") as f:
            json.dump(serializable, f)

    def _load_nominatim_cache(self):
        """Load Nominatim cache from disk."""
        cache_path = CACHE_DIR / "nominatim_cache.json"
        if cache_path.exists():
            with open(cache_path, "r") as f:
                data = json.load(f)
                for k, v in data.items():
                    self._nominatim_cache[k] = GeoResult(**v)

    def geocode_origin(self, location: str) -> GeoResult:
        """
        Geocode an origin location.
        Checks local data first, then Nominatim.
        """
        if not location or not location.strip():
            raise ValueError("Location cannot be empty")

        location_lower = location.strip().lower()

        # Check memory cache first
        if location_lower in self._origin_cache:
            return self._origin_cache[location_lower]

        # Check local origin cities (exact match + aliases)
        if location_lower in self._origin_lookup:
            city = self._origin_lookup[location_lower]
            result = GeoResult(
                name=city["name"],
                latitude=city["latitude"],
                longitude=city["longitude"],
                state=city.get("state"),
                country="India",
                source="local",
                confidence=1.0
            )
            self._origin_cache[location_lower] = result
            return result

        # Check if it's a known destination that can serve as origin
        if location_lower in self._destination_lookup:
            dest = self._destination_lookup[location_lower]
            result = GeoResult(
                name=dest["name"],
                latitude=dest["latitude"],
                longitude=dest["longitude"],
                state=dest.get("state"),
                country="India",
                source="local",
                confidence=0.9
            )
            self._origin_cache[location_lower] = result
            return result

        # Fallback to Nominatim
        return self._geocode_nominatim(location, "origin")

    def geocode_destination(self, location: str) -> GeoResult:
        """
        Geocode a destination location.
        Checks local data first, then Nominatim.
        """
        if not location or not location.strip():
            raise ValueError("Location cannot be empty")

        location_lower = location.strip().lower()

        # Check memory cache first
        if location_lower in self._destination_cache:
            return self._destination_cache[location_lower]

        # Check local destinations
        if location_lower in self._destination_lookup:
            dest = self._destination_lookup[location_lower]
            result = GeoResult(
                name=dest["name"],
                latitude=dest["latitude"],
                longitude=dest["longitude"],
                state=dest.get("state"),
                country="India",
                source="local",
                confidence=1.0
            )
            self._destination_cache[location_lower] = result
            return result

        # Check origin cities (some may be destinations too)
        if location_lower in self._origin_lookup:
            city = self._origin_lookup[location_lower]
            result = GeoResult(
                name=city["name"],
                latitude=city["latitude"],
                longitude=city["longitude"],
                state=city.get("state"),
                country="India",
                source="local",
                confidence=0.9
            )
            self._destination_cache[location_lower] = result
            return result

        # Fallback to Nominatim
        return self._geocode_nominatim(location, "destination")

    def _geocode_nominatim(self, location: str, context: str) -> GeoResult:
        """
        Geocode using Nominatim API.
        Respects usage policy: 1 request/second, caching, proper User-Agent.
        """
        cache_key = f"{context}:{location.lower()}"

        # Check cache (memory + disk)
        if cache_key in self._nominatim_cache:
            return self._nominatim_cache[cache_key]

        # Load disk cache if not already loaded
        if not self._nominatim_cache:
            self._load_nominatim_cache()
            if cache_key in self._nominatim_cache:
                return self._nominatim_cache[cache_key]

        # Rate limiting: respect 1 request/second
        time.sleep(1.1)

        try:
            params = {
                "q": f"{location}, India",
                "format": "json",
                "limit": 5,
                "countrycodes": "in",
                "addressdetails": 1
            }
            headers = {"User-Agent": NOMINATIM_USER_AGENT}

            response = requests.get(
                f"{NOMINATIM_BASE_URL}/search",
                params=params,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            results = response.json()

            if not results:
                raise ValueError(f"No results found for '{location}'")

            # Pick best result (first one with good confidence)
            best = results[0]
            lat = float(best["lat"])
            lon = float(best["lon"])

            # Extract state from address details
            address = best.get("address", {})
            state = address.get("state") or address.get("province")

            result = GeoResult(
                name=best.get("display_name", location).split(",")[0],
                latitude=lat,
                longitude=lon,
                state=state,
                country="India",
                source="nominatim",
                confidence=0.8,
                raw=best
            )

            # Cache the result
            self._nominatim_cache[cache_key] = result
            self._save_nominatim_cache()

            return result

        except requests.RequestException as e:
            logger.error(f"Nominatim request failed for '{location}': {e}")
            raise ValueError(f"Geocoding service unavailable: {e}")
        except (KeyError, ValueError, IndexError) as e:
            logger.error(f"Nominatim response parsing failed for '{location}': {e}")
            raise ValueError(f"Could not parse geocoding result: {e}")


class RoutingService:
    """Routing service using OSRM with fallback to estimated distances."""

    def __init__(self):
        self._route_cache: Dict[str, RouteResult] = {}
        self._load_route_cache()

    def _cache_key(self, origin: Tuple[float, float], dest: Tuple[float, float]) -> str:
        """Generate cache key for route."""
        return f"{origin[0]:.4f},{origin[1]:.4f}->{dest[0]:.4f},{dest[1]:.4f}"

    def _load_route_cache(self):
        """Load route cache from disk."""
        cache_path = CACHE_DIR / "route_cache.json"
        if cache_path.exists():
            with open(cache_path, "r") as f:
                data = json.load(f)
                for k, v in data.items():
                    self._route_cache[k] = RouteResult(
                        origin=tuple(v["origin"]),
                        destination=tuple(v["destination"]),
                        distance_km=v["distance_km"],
                        duration_hours=v["duration_hours"],
                        geometry=v.get("geometry"),
                        source=v["source"],
                        raw=v.get("raw")
                    )

    def _save_route_cache(self):
        """Save route cache to disk."""
        cache_path = CACHE_DIR / "route_cache.json"
        serializable = {k: {
            "origin": list(v.origin),
            "destination": list(v.destination),
            "distance_km": v.distance_km,
            "duration_hours": v.duration_hours,
            "geometry": v.geometry,
            "source": v.source,
            "raw": v.raw
        } for k, v in self._route_cache.items()}
        with open(cache_path, "w") as f:
            json.dump(serializable, f)

    def get_route(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        profile: str = OSRM_PROFILE
    ) -> RouteResult:
        """
        Get road route between two points.
        Uses OSRM first, falls back to Haversine-based estimation.
        """
        key = self._cache_key(origin, destination)

        if key in self._route_cache:
            return self._route_cache[key]

        # Try OSRM
        try:
            route = self._query_osrm(origin, destination, profile)
            self._route_cache[key] = route
            self._save_route_cache()
            return route
        except Exception as e:
            logger.warning(f"OSRM routing failed, using fallback: {e}")
            # Fallback to estimated distance
            route = self._estimate_route(origin, destination)
            self._route_cache[key] = route
            self._save_route_cache()
            return route

    def _query_osrm(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        profile: str
    ) -> RouteResult:
        """Query OSRM for actual road routing."""
        # Skip external calls in test mode
        if TEST_MODE:
            raise ValueError("Test mode: external API calls disabled")

        coords = f"{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
        url = f"{OSRM_BASE_URL}/route/v1/{profile}/{coords}"
        params = {
            "overview": "full",
            "geometries": "geojson",
            "steps": "false"
        }

        response = requests.get(url, params=params, timeout=OSRM_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        if data["code"] != "Ok" or not data.get("routes"):
            raise ValueError(f"OSRM returned error: {data.get('message', 'No route found')}")

        route = data["routes"][0]
        distance_km = route["distance"] / 1000.0
        duration_hours = route["duration"] / 3600.0
        geometry = route.get("geometry")

        # Validate: road distance should be significantly longer than aerial
        # If ratio < 1.1, OSRM likely has incomplete road data (e.g., mountain areas)
        aerial_km = haversine_distance(origin[0], origin[1], destination[0], destination[1])
        if aerial_km > 0:
            road_ratio = distance_km / aerial_km
            if road_ratio < 1.1:
                raise ValueError(f"OSRM road ratio {road_ratio:.2f} too low (incomplete road data), falling back to estimate")

        return RouteResult(
            origin=origin,
            destination=destination,
            distance_km=distance_km,
            duration_hours=duration_hours,
            geometry=geometry,
            source="road_network",
            raw=route
        )

    def _estimate_route(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float]
    ) -> RouteResult:
        """Fallback: estimate route using Haversine + road factor."""
        from app.utils.distance import haversine_distance, estimate_road_distance, estimate_travel_duration

        aerial_km = haversine_distance(origin[0], origin[1], destination[0], destination[1])
        # We don't have destination altitude here, use default road factor
        road_km = estimate_road_distance(aerial_km)
        duration_hours = estimate_travel_duration(road_km)

        return RouteResult(
            origin=origin,
            destination=destination,
            distance_km=road_km,
            duration_hours=duration_hours,
            geometry=None,
            source="estimated_fallback",
            raw={"aerial_km": aerial_km, "road_factor_used": True}
        )


# Singleton instances
_geocoding_service: Optional[GeocodingService] = None
_routing_service: Optional[RoutingService] = None


def get_geocoding_service() -> GeocodingService:
    """Get singleton geocoding service."""
    global _geocoding_service
    if _geocoding_service is None:
        _geocoding_service = GeocodingService()
    return _geocoding_service


def get_routing_service() -> RoutingService:
    """Get singleton routing service."""
    global _routing_service
    if _routing_service is None:
        _routing_service = RoutingService()
    return _routing_service


# Convenience functions
def geocode_origin(location: str) -> GeoResult:
    """Geocode an origin location."""
    return get_geocoding_service().geocode_origin(location)


def geocode_destination(location: str) -> GeoResult:
    """Geocode a destination location."""
    return get_geocoding_service().geocode_destination(location)


def get_route(
    origin: Tuple[float, float],
    destination: Tuple[float, float]
) -> RouteResult:
    """Get road route between two points."""
    return get_routing_service().get_route(origin, destination)