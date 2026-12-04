"""Planning estimates, not traffic measurements or scheduled services."""

from math import ceil, isfinite

# Typical moving-speed ceilings (plains, foothills, mountain), followed by
# terminal/pickup allowance and a relative baseline adjustment by mode.
MODE_PARAMETERS = {
    "taxi": ((68, 55, 42), 15, 1.0),
    "self_drive": ((68, 55, 42), 5, 1.0),
    "bus": ((50, 44, 34), 30, 1.04),
}
ROAD_FACTORS = {"motorway": 1.12, "trunk": 1.05, "primary": 1.0,
                "secondary": 0.92, "tertiary": 0.85, "local": 0.75}


def estimate_practical_duration(route, altitude_m, mode):
    """Estimate a one-way leg; the returned total already includes breaks.

    Road class is optional provider metadata, not inferred from route geometry.
    Scheduled-mode estimates alone are not evidence that a service exists.
    """
    speeds, access, relative = MODE_PARAMETERS[mode]
    km = route["estimated_road_distance_km"]
    baseline = route.get("routing_baseline_hours", route.get("estimated_travel_hours"))
    if baseline is None or not isfinite(baseline) or baseline < 0 or not isfinite(km) or km <= 0:
        raise ValueError("Invalid route distance or baseline duration")
    terrain = 2 if altitude_m >= 1500 else 1 if altitude_m >= 600 else 0
    road_class = route.get("dominant_road_class")
    speed = speeds[terrain] * ROAD_FACTORS.get(road_class, 1.0)
    moving = ceil(max(km / speed * 60, baseline * relative * 60))
    # Fixed allowances avoid multiplying small trips by large arbitrary factors.
    congestion = 5 if km < 35 else 12 if km < 100 else 20 if km < 350 else 30
    breaks = 15 * (moving // 135) if mode != "bus" else 20 * (moving // 180)
    typical = moving + congestion + access + breaks
    spread = max(8, ceil(typical * (0.14 if route.get("routing_source") == "road_network" else 0.19)))
    return {
        "estimated_minutes": typical,
        "estimated_hours": typical / 60,
        "estimated_duration_range_minutes": {"low": max(moving + access + breaks, typical - spread),
                                             "high": typical + spread},
        "raw_routing_duration_minutes": route.get("raw_routing_duration_minutes"),
        "duration_estimation_source": ("calibrated_osrm_baseline" if route.get("routing_source") == "road_network"
                                       else "calibrated_distance_fallback"),
        "duration_components_minutes": {"moving": moving, "congestion_allowance": congestion,
                                        "pickup_or_boarding": access, "breaks": breaks},
        "live_traffic": False,
    }


def apply_selected_duration(destination, option):
    """Make the destination card use exactly the selected mode's estimate."""
    destination["travel_hours"] = option["estimated_hours"]
    destination["travel_estimate"] = {
        **destination["travel_estimate"],
        "estimated_travel_hours": option["estimated_hours"],
        "practical_duration_minutes": option["estimated_minutes"],
        "estimated_duration_range_minutes": option["estimated_duration_range_minutes"],
        "selected_transport_mode": option["mode"],
        "selected_transport_name": option["name"],
        "duration_estimation_source": option["duration_estimation_source"],
        "duration_components_minutes": option["duration_components_minutes"],
        "live_traffic": False,
    }
