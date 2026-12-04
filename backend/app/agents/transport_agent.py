"""Estimate point-to-point road options without claiming a scheduled service."""

from app.services.travel_duration import estimate_practical_duration

PRIVATE_MODES = {
    "self_drive": ("Self Drive (Car/SUV)", 600, 12),
    "taxi": ("Hired Taxi/Cab", 500, 15),
}


def suggest_transport(profile, destination, travel_estimate):
    people = profile.get("people", 2)
    budget = profile.get("budget", 15000)
    km = travel_estimate["estimated_road_distance_km"]
    limit = profile.get("max_travel_hours", 8) * 60
    suggestions = []
    if not travel_estimate.get("origin_fallback") and km > 0:
        for mode, (name, max_distance, rate) in PRIVATE_MODES.items():
            if km > max_distance:
                continue
            duration = estimate_practical_duration(travel_estimate, destination.get("altitude_m", 0), mode)
            if duration["estimated_minutes"] > limit:
                continue
            # One estimated vehicle per four travelers; no fare or availability lookup.
            total = round(km * rate) * ((people + 3) // 4)
            suitability = (0.9 if mode == "taxi" else 0.8) - min(total / max(budget, 1), 1) * 0.4
            suggestions.append({
                "mode": mode, "name": name, **duration,
                "estimated_cost_per_person": round(total / people), "estimated_total_cost": total,
                "suitability_score": round(suitability, 2), "availability": "not_verified",
                "notes": "Planning estimate only; confirm vehicle availability and fare.",
                "pros": ["Point-to-point road travel"],
            })
    suggestions.sort(key=lambda o: (-o["suitability_score"], o["estimated_minutes"], o["mode"]))
    return {"origin": travel_estimate.get("origin_city"), "destination": destination["name"],
            "road_distance_km": km, "people": people, "budget": budget, "suggestions": suggestions,
            "recommended": suggestions[0] if suggestions else None,
            "notes": "Private road estimates only; no verified scheduled services or live traffic."}
